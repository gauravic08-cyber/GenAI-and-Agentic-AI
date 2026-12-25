"""Stand-alone agents.

- itinerary_research_agent : Deep Agent that researches and writes day-by-day itineraries
- call_itinerary_research_agent : the deep agent wrapped as a tool (agent-as-a-tool)
- build_search_agent / build_travel_scout : prebuilt ReAct agents, handy for testing each agent alone
"""
from deepagents import create_deep_agent
from langchain.agents import create_agent
from langchain_core.tools import tool

from .config import get_deep_agent_model, get_llm
from .prompts import FLIGHT_HOTEL_SEARCH_INSTRUCTIONS, RESEARCH_INSTRUCTIONS, TRAVEL_SCOUT_INSTRUCTIONS
from .tools import internet_search, search_tools

# Deep research agent (planning + sub-agents + virtual file system come built in)
itinerary_research_agent = create_deep_agent(
    model=get_deep_agent_model(),
    system_prompt=RESEARCH_INSTRUCTIONS,
    tools=[internet_search],
)


@tool("itinerary_research_agent", description="plans travel itinerary")
def call_itinerary_research_agent(query: str):
    """Run the deep research agent and return its final answer."""
    result = itinerary_research_agent.invoke({"messages": [{"role": "user", "content": query}]})
    return result["messages"][-1].content


def build_search_agent():
    """Flight & hotel search agent on its own (prebuilt ReAct loop)."""
    return create_agent(model=get_llm(), tools=search_tools, system_prompt=FLIGHT_HOTEL_SEARCH_INSTRUCTIONS)


def build_travel_scout():
    """Travel Scout on its own: web search + the itinerary deep agent as a tool."""
    return create_agent(
        model=get_llm(),
        tools=[internet_search, call_itinerary_research_agent],
        system_prompt=TRAVEL_SCOUT_INSTRUCTIONS,
    )
