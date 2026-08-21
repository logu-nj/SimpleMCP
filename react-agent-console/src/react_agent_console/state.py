from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class SupervisorState(TypedDict):
    """Top-level graph state.

    Shares the `messages` key (same type, same `add_messages` reducer) with
    langchain.agents.AgentState, which is what create_agent() uses internally
    for each domain agent - that overlap is what lets a compiled create_agent
    graph be added directly as a node here.
    """

    messages: Annotated[list[AnyMessage], add_messages]
    next: str
    # Number of agent hand-offs completed for the current user turn. Recomputed
    # from scratch each time the supervisor runs (see supervisor.py) - not a
    # counter that accumulates via a reducer.
    hops: int
