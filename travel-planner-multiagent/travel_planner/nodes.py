"""Graph nodes: orchestrator, Send dispatch, agent + tool nodes, routing conditions, synthesizer."""
import uuid

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    RemoveMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph.message import REMOVE_ALL_MESSAGES
from langgraph.types import Send, interrupt

from .agents import call_itinerary_research_agent
from .config import get_llm
from .prompts import (
    ROUTER_INSTRUCTIONS,
    SEARCH_GRAPH_INSTRUCTIONS,
    SYNTHESIS_PROMPT,
    TRAVEL_SCOUT_INSTRUCTIONS,
)
from .state import ClassificationResult, TravelPlannerState
from .tools import ask_user, internet_search, search_tools

llm = get_llm()

# Tools bound to each agent inside the graph
graph_search_tools = search_tools + [ask_user]
search_tools_by_name = {t.name: t for t in graph_search_tools}
search_model_with_tools = llm.bind_tools(graph_search_tools)

planner_tools = [internet_search, call_itinerary_research_agent]
planner_tools_by_name = {t.name: t for t in planner_tools}
planner_model_with_tools = llm.bind_tools(planner_tools)


# ---------------------------------------------------------------------------
# Orchestrator (router)
# ---------------------------------------------------------------------------
def classify_query_parallel(state: TravelPlannerState) -> dict:
    """Split the request into tasks for one or both agents."""
    structured_llm = llm.with_structured_output(ClassificationResult)

    # CONVERSATION MEMORY: show the router the recent turns so it can resolve
    # follow-ups like "there" / "this tour" into self-contained sub-queries.
    history = state.get("messages", [])[-6:]
    history_txt = "\n".join(
        f"{'User' if m.type == 'human' else 'Assistant'}: {m.content[:1500]}" for m in history
    )
    router_input = (
        f"Conversation so far:\n{history_txt}\n\nCurrent request: {state['user_query']}"
        if history else state["user_query"]
    )

    result = structured_llm.invoke([
        {"role": "system", "content": ROUTER_INSTRUCTIONS},
        {"role": "user", "content": router_input},
    ])

    # Safety net: each agent has ONE shared scratchpad channel, so two parallel tasks
    # for the same agent would corrupt it. Merge duplicate tasks per agent into one.
    merged = {}
    for t in result.tasks:
        if t.source in merged:
            merged[t.source].user_query += " ALSO: " + t.user_query
            merged[t.source].focus = ", ".join(f for f in [merged[t.source].focus, t.focus] if f)
        else:
            merged[t.source] = t
    tasks = list(merged.values())

    # Per-turn reset lives HERE: node return values go through the reducers
    # (values inside a Send payload do not - they reach the worker node raw).
    return {
        "tasks": [t.model_dump() for t in tasks],               # plain dicts -> clean checkpoints
        "requires_synthesis": len(tasks) > 1,                  # derived from the tasks, not guessed
        "messages": [HumanMessage(content=state["user_query"])],  # record the user turn (memory)
        "agent_results": ["__CLEAR__"],                         # wipe last turn's results
        "search_messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)],  # wipe last turn's scratchpads
        "planner_messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)],
    }


def dispatch_to_agents(state: TravelPlannerState):
    """Fan out: one Send per task, so the agents run in PARALLEL."""
    sends = []
    for task in state.get("tasks", []):
        # The router's "focus" hint is passed on to the worker as part of its query
        query = task["user_query"] + (f"\n\nFocus on: {task['focus']}" if task.get("focus") else "")
        worker_state = {
            "user_query": query,
            "tasks": state.get("tasks", []),
            "requires_synthesis": state.get("requires_synthesis", False),
            "agent_results": [],
            "final_answer": "",
            "search_messages": [],   # fresh scratchpad (orchestrator already cleared the channel)
            "planner_messages": [],
        }
        if task["source"] in ("search_agent_node", "planner_agent_node"):
            sends.append(Send(task["source"], worker_state))
    return sends


# ---------------------------------------------------------------------------
# Shared helper for the hand-written tool nodes
# ---------------------------------------------------------------------------
def _run_tool_calls(last_message, tools_by_name, allow_ask_user=False):
    results = []
    for tool_call in last_message.tool_calls:
        tool = tools_by_name.get(tool_call["name"])
        if allow_ask_user and tool_call["name"] == "ask_user":
            # HUMAN-IN-THE-LOOP: pause the whole graph until the traveler answers.
            # Resume with: graph.invoke(Command(resume="<answer>"), config)
            observation = interrupt({"agent": "search_agent", "question": tool_call["args"].get("question", "")})
        elif tool is None:
            # Every tool_call_id needs a reply, even for a tool name that doesn't exist
            observation = f"Error: unknown tool '{tool_call['name']}'"
        else:
            try:
                observation = tool.invoke(tool_call["args"])
            except Exception as e:
                observation = f"Error running {tool_call['name']}: {e}"
        results.append(ToolMessage(content=observation, tool_call_id=tool_call["id"]))
    return results


# ---------------------------------------------------------------------------
# Search agent (flights & hotels)
# ---------------------------------------------------------------------------
def search_agent_node(state: TravelPlannerState):
    """Search agent with its own message history."""
    search_msgs = state.get("search_messages", [])
    new_msgs = []

    # First call this turn: seed + persist the user's question
    if not search_msgs:
        human_msg = HumanMessage(content=state.get("user_query", ""))
        messages = [SystemMessage(content=SEARCH_GRAPH_INSTRUCTIONS), human_msg]
        new_msgs.append(human_msg)
    else:
        messages = [SystemMessage(content=SEARCH_GRAPH_INSTRUCTIONS)] + search_msgs

    response = search_model_with_tools.invoke(messages)

    # HITL safety net: LLMs don't always obey "use ask_user". A plain-text reply BEFORE any
    # search can only be a request for missing details (often a numbered list without a "?"),
    # so convert it into an ask_user call and the graph reliably pauses for the traveler.
    searched = any(isinstance(m, ToolMessage) for m in search_msgs)
    if not response.tool_calls and not searched:
        response = AIMessage(content="", tool_calls=[{
            "name": "ask_user", "args": {"question": response.content},
            "id": f"call_ask_{uuid.uuid4().hex[:12]}", "type": "tool_call",
        }])

    new_msgs.append(response)
    return {
        "search_messages": new_msgs,
        "agent_results": [{
            "agent": "search_agent",
            "focus": "flights and hotels",
            "result": response.content,
        }] if not response.tool_calls else [],
    }


def search_tool_node(state: TravelPlannerState):
    """Execute the search agent's tool calls (incl. ask_user -> interrupt)."""
    search_msgs = state.get("search_messages", [])
    if not search_msgs or not getattr(search_msgs[-1], "tool_calls", None):
        return {"search_messages": []}
    return {"search_messages": _run_tool_calls(search_msgs[-1], search_tools_by_name, allow_ask_user=True)}


# ---------------------------------------------------------------------------
# Planner agent (Travel Scout + itinerary deep agent)
# ---------------------------------------------------------------------------
def planner_agent_node(state: TravelPlannerState):
    """Planner agent with its own message history."""
    planner_msgs = state.get("planner_messages", [])
    new_msgs = []

    if not planner_msgs:
        human_msg = HumanMessage(content=state.get("user_query", ""))
        messages = [SystemMessage(content=TRAVEL_SCOUT_INSTRUCTIONS), human_msg]
        new_msgs.append(human_msg)
    else:
        messages = [SystemMessage(content=TRAVEL_SCOUT_INSTRUCTIONS)] + planner_msgs

    response = planner_model_with_tools.invoke(messages)
    new_msgs.append(response)
    return {
        "planner_messages": new_msgs,
        "agent_results": [{
            "agent": "planner_agent",
            "focus": "travel planning and itinerary",
            "result": response.content,
        }] if not response.tool_calls else [],
    }


def planner_tool_node(state: TravelPlannerState):
    """Execute the planner agent's tool calls."""
    planner_msgs = state.get("planner_messages", [])
    if not planner_msgs or not getattr(planner_msgs[-1], "tool_calls", None):
        return {"planner_messages": []}
    return {"planner_messages": _run_tool_calls(planner_msgs[-1], planner_tools_by_name)}


# ---------------------------------------------------------------------------
# Conditional edges
# ---------------------------------------------------------------------------
def should_continue_for_search_agent(state: TravelPlannerState):
    msgs = state.get("search_messages", [])
    return "search_tool_node" if msgs and getattr(msgs[-1], "tool_calls", None) else "synthesizer"


def should_continue_for_planner_agent(state: TravelPlannerState):
    msgs = state.get("planner_messages", [])
    return "planner_tool_node" if msgs and getattr(msgs[-1], "tool_calls", None) else "synthesizer"


# ---------------------------------------------------------------------------
# Synthesizer
# ---------------------------------------------------------------------------
def synthesizer_node(state: TravelPlannerState) -> dict:
    """Combine the parallel agents' results into one answer."""
    agent_results = state.get("agent_results", [])

    if not agent_results:
        msg = "I couldn't process your request."
        return {"final_answer": msg, "messages": [AIMessage(content=msg)]}

    # Single agent (requires_synthesis is False) -> return its answer as-is, no extra LLM call
    if not state.get("requires_synthesis") or len(agent_results) == 1:
        result = agent_results[0]["result"]
        return {"final_answer": result, "messages": [AIMessage(content=result)]}

    results_formatted = "\n\n" + "=" * 50 + "\n\n".join(
        f"**{r['agent'].upper()}**\nFocus: {r.get('focus', 'N/A')}\n\n{r['result']}" for r in agent_results
    )
    response = llm.invoke([
        HumanMessage(content=SYNTHESIS_PROMPT.format(query=state["user_query"], results=results_formatted))
    ])
    return {"final_answer": response.content, "messages": [AIMessage(content=response.content)]}
