from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware, ModelCallLimitMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver

from ..hitl_config import build_interrupt_on

# Deterministic backstop on model calls within a single agent visit (i.e. one
# supervisor hand-off's worth of internal tool<->model looping), independent of
# the model ever deciding to stop calling tools on its own. exit_behavior="end"
# makes the agent return a real (if apologetic) final AIMessage instead of
# erroring, so the console still has something to render.
_MODEL_CALL_LIMIT_PER_VISIT = 6


def build_domain_agent(
    *,
    name: str,
    llm: BaseChatModel,
    tools: list[BaseTool],
    system_prompt: str,
    checkpointer: BaseCheckpointSaver | None = None,
):
    """Builds a domain agent with `create_agent`.

    This replaces the hand-rolled ReAct subgraph from the sibling `agent-console`
    project with LangChain's prebuilt agent + middleware stack:

    - `HumanInTheLoopMiddleware` gates destructive MCP tool calls
      (update_*/delete_*, see hitl_config.py) behind a human approve/reject
      decision. It hooks `after_model`, batches every flagged tool call from one
      AIMessage into a single `interrupt()`, and only tools that come back
      "approve" actually run - the same batched-before-any-side-effect shape our
      hand-rolled version used, now provided (and tested) by the library.
    - `ModelCallLimitMiddleware` is this project's circuit breaker, playing the
      same role the supervisor's hop counter plays one level up.

    `checkpointer` is left None when this agent will be added as a node inside a
    parent graph that already has one (it inherits that at run time); pass one
    explicitly only when compiling/running this agent standalone, e.g. in tests.
    """
    middleware = [
        ModelCallLimitMiddleware(run_limit=_MODEL_CALL_LIMIT_PER_VISIT, exit_behavior="end"),
    ]

    interrupt_on = build_interrupt_on(tools)
    if interrupt_on:
        middleware.append(HumanInTheLoopMiddleware(interrupt_on=interrupt_on))

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt,
        middleware=middleware,
        checkpointer=checkpointer,
        name=name,
    )
