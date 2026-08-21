from __future__ import annotations

import asyncio
import logging
import uuid

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt

logger = logging.getLogger(__name__)
console = Console()


def _render_ai_message(message: AIMessage) -> None:
    if message.content:
        console.print(Panel(str(message.content), title="assistant", border_style="cyan"))


async def _resolve_interrupt(hitl_request: dict) -> dict:
    """Turns a HumanInTheLoopMiddleware `HITLRequest` into a `HITLResponse`.

    `hitl_request` is `{"action_requests": [...], "review_configs": [...]}` - one
    action per flagged tool call in that AIMessage, all batched into a single
    interrupt. We resolve every action with a plain approve/reject decision
    (the middleware also supports "edit"/"respond", not exposed by this console).
    """
    console.print(
        Panel(
            "One or more actions need your approval before they run.",
            title="confirmation needed",
            border_style="yellow",
        )
    )
    decisions = []
    for action in hitl_request.get("action_requests", []):
        prompt = f"Run {action['name']}({action['args']})?"
        approved = await asyncio.to_thread(Confirm.ask, prompt, default=False)
        decisions.append({"type": "approve"} if approved else {"type": "reject"})
    return {"decisions": decisions}


def _last_final_ai_message(messages: list) -> AIMessage | None:
    for message in reversed(messages):
        if isinstance(message, AIMessage) and message.content and not message.tool_calls:
            return message
    return None


async def run_console(graph, *, callbacks: list | None = None) -> None:
    thread_id = str(uuid.uuid4())
    # recursion_limit is defense in depth on top of the supervisor's own hop
    # cap (supervisor.py) and each agent's ModelCallLimitMiddleware - if
    # routing ever misbehaves, fail fast with a message instead of looping
    # through slow Bedrock calls for minutes.
    # callbacks carries the Langfuse handler (see observability.py) so every
    # model/tool/chain run in the graph - including inside subgraph nodes - is
    # traced; LangChain propagates config.callbacks down through the whole run.
    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": 15,
        "callbacks": callbacks or [],
    }

    console.print(
        Panel(
            "Type your request (products or todos). Commands: /new (reset conversation), /exit.",
            title="SimpleMCP multi-agent console (create_agent edition)",
            border_style="green",
        )
    )

    while True:
        user_input = await asyncio.to_thread(Prompt.ask, "[bold green]you[/bold green]")
        stripped = user_input.strip().lower()

        if stripped in {"/exit", "exit", "quit"}:
            break
        if stripped == "/new":
            thread_id = str(uuid.uuid4())
            config = {**config, "configurable": {"thread_id": thread_id}}
            console.print("[dim]started a new conversation thread[/dim]")
            continue
        if not stripped:
            continue

        try:
            with console.status("thinking...", spinner="dots"):
                result = await graph.ainvoke(
                    {"messages": [HumanMessage(content=user_input)]}, config=config
                )

            while "__interrupt__" in result:
                interrupt_obj = result["__interrupt__"][0]
                hitl_response = await _resolve_interrupt(interrupt_obj.value)
                with console.status("thinking...", spinner="dots"):
                    result = await graph.ainvoke(Command(resume=hitl_response), config=config)
        except Exception:
            logger.exception("Turn failed")
            console.print(Panel("Something went wrong handling that request - see logs.", border_style="red"))
            continue

        final_message = _last_final_ai_message(result.get("messages", []))
        if final_message is not None:
            _render_ai_message(final_message)
