from __future__ import annotations

import logging

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, StateGraph
from langgraph.types import interrupt

from ..interrupts import is_destructive
from ..state import AgentState

logger = logging.getLogger(__name__)


def build_domain_agent(
    *,
    name: str,
    llm: BaseChatModel,
    tools: list[BaseTool],
    system_prompt: str,
    checkpointer: BaseCheckpointSaver | None = None,
):
    """Builds a small ReAct-style subgraph bound to `tools`.

    Unlike langgraph.prebuilt.create_agent, tool execution is a hand-rolled
    node so destructive calls (update_*/delete_*) pause on interrupt() for a human
    yes/no before anything runs, while read-only/create calls execute immediately.

    `checkpointer` is left None when this agent will be added as a node inside a
    parent graph that already has a checkpointer (it inherits that one at run
    time); pass one explicitly only when compiling/running this subgraph on its
    own, e.g. in tests.
    """

    tools_by_name = {t.name: t for t in tools}
    bound_llm = llm.bind_tools(tools) if tools else llm

    async def call_model(state: AgentState) -> dict:
        messages = state["messages"]
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=system_prompt), *messages]
        response = await bound_llm.ainvoke(messages)
        return {"messages": [response]}

    async def call_tools(state: AgentState) -> dict:
        last = state["messages"][-1]
        assert isinstance(last, AIMessage)
        calls = last.tool_calls

        # Ask for approval of every destructive call in this batch BEFORE any
        # tool actually runs. interrupt() replays this node from the top on
        # resume, so any side effect placed before the interrupt would fire
        # twice; keeping this call first (and the only interrupt in the node)
        # means every tool below executes exactly once, only after resume.
        destructive_ids = {c["id"] for c in calls if is_destructive(c["name"], tools_by_name)}
        approvals: dict[str, bool] = {}
        if destructive_ids:
            approvals = interrupt(
                {
                    "agent": name,
                    "calls": [
                        {"id": c["id"], "tool": c["name"], "args": c["args"]}
                        for c in calls
                        if c["id"] in destructive_ids
                    ],
                    "message": (
                        f"{name} wants to run {len(destructive_ids)} destructive "
                        "action(s). Approve each below."
                    ),
                }
            )

        tool_messages: list[ToolMessage] = []
        for call in calls:
            tool = tools_by_name.get(call["name"])
            if tool is None:
                tool_messages.append(
                    ToolMessage(content=f"Unknown tool: {call['name']}", tool_call_id=call["id"])
                )
                continue

            if call["id"] in destructive_ids and not approvals.get(call["id"], False):
                tool_messages.append(
                    ToolMessage(
                        content=f"Cancelled by user: {call['name']} was not executed.",
                        tool_call_id=call["id"],
                    )
                )
                continue

            try:
                result = await tool.ainvoke(call["args"])
            except Exception as exc:
                logger.exception("Tool %s failed", call["name"])
                result = f"Tool error: {exc}"

            tool_messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))

        return {"messages": tool_messages}

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", call_tools)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile(name=name, checkpointer=checkpointer)
