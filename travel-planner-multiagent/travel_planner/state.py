"""Graph state for the multi-agent travel planner."""
import operator
from typing import Annotated, List, Literal, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


def add_agent_results(existing: list, new: list) -> list:
    """Reducer for parallel agent results.

    Parallel agents append their results. The "__CLEAR__" sentinel (sent by the
    orchestrator at the start of every turn) wipes the previous turn's results.
    """
    if new and new[0] == "__CLEAR__":
        return new[1:]
    return existing + new


class AgentTask(BaseModel):
    """A single agent task with a targeted query (router output)."""

    source: Literal["search_agent_node", "planner_agent_node"]
    user_query: str
    focus: str = ""  # What aspect this agent should focus on


class ClassificationResult(BaseModel):
    """Router output - supports MULTIPLE parallel tasks."""

    tasks: List[AgentTask] = Field(description="List of agents to invoke with their targeted queries")
    requires_synthesis: bool = Field(
        default=False, description="Whether multiple agents are being used and synthesis is needed"
    )


class TravelPlannerState(TypedDict):
    """State shared by all nodes of the graph."""

    # Conversation history (user questions + final answers) - read by the router for memory
    messages: Annotated[List[AnyMessage], operator.add]

    # Current user query
    user_query: str

    # Tasks from the router, stored as plain dicts so checkpoints serialize cleanly
    tasks: List[dict]

    # True when more than one agent ran and their answers must be merged
    requires_synthesis: bool

    # Parallel agent results (custom reducer allows a per-turn reset)
    agent_results: Annotated[List[dict], add_agent_results]

    # Final synthesized answer
    final_answer: str

    # Each agent's private scratchpad for its tool loop (add_messages supports RemoveMessage)
    search_messages: Annotated[List[AnyMessage], add_messages]
    planner_messages: Annotated[List[AnyMessage], add_messages]
