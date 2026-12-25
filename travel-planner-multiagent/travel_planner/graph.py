"""Builds the multi-agent travel planner graph.

    START -> orchestrator --Send--> search_agent_node  <-> search_tool_node  --+
                          \\-Send--> planner_agent_node <-> planner_tool_node --+--> synthesizer -> END
"""
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from .nodes import (
    classify_query_parallel,
    dispatch_to_agents,
    planner_agent_node,
    planner_tool_node,
    search_agent_node,
    search_tool_node,
    should_continue_for_planner_agent,
    should_continue_for_search_agent,
    synthesizer_node,
)
from .state import TravelPlannerState


def build_graph(checkpointer=None):
    """Compile the graph.

    Pass a checkpointer (default: in-memory) to enable conversation memory across
    turns and human-in-the-loop pauses. Pass checkpointer=False for a stateless graph.
    """
    builder = StateGraph(TravelPlannerState)

    builder.add_node("orchestrator", classify_query_parallel)
    builder.add_node("search_agent_node", search_agent_node)
    builder.add_node("planner_agent_node", planner_agent_node)
    builder.add_node("search_tool_node", search_tool_node)
    builder.add_node("planner_tool_node", planner_tool_node)
    builder.add_node("synthesizer", synthesizer_node, defer=True)  # defer: wait for ALL branches, run once

    builder.add_edge(START, "orchestrator")

    # Router dispatches to agents via the Send API (parallel execution)
    builder.add_conditional_edges("orchestrator", dispatch_to_agents, ["search_agent_node", "planner_agent_node"])

    # Each agent's tool loop
    builder.add_conditional_edges("search_agent_node", should_continue_for_search_agent, ["search_tool_node", "synthesizer"])
    builder.add_edge("search_tool_node", "search_agent_node")
    builder.add_conditional_edges("planner_agent_node", should_continue_for_planner_agent, ["planner_tool_node", "synthesizer"])
    builder.add_edge("planner_tool_node", "planner_agent_node")

    builder.add_edge("synthesizer", END)

    if checkpointer is None:
        checkpointer = InMemorySaver()
    elif checkpointer is False:
        checkpointer = None
    return builder.compile(checkpointer=checkpointer)


def new_turn(user_query: str) -> dict:
    """Input for one conversation turn."""
    return {"user_query": user_query, "messages": []}
