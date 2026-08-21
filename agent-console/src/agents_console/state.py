from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """State shared by each domain agent subgraph."""

    messages: Annotated[list[AnyMessage], add_messages]


class SupervisorState(TypedDict):
    """Top-level graph state. Shares the `messages` key with AgentState so the
    domain-agent subgraphs can be added as nodes directly."""

    messages: Annotated[list[AnyMessage], add_messages]
    next: str
    # Number of agent hand-offs completed for the current user turn. Recomputed
    # from scratch each time the supervisor runs (see supervisor.py) - not a
    # counter that accumulates via a reducer.
    hops: int
