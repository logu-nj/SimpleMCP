from __future__ import annotations

import logging

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from .state import SupervisorState

logger = logging.getLogger(__name__)

_VALID_ROUTES = ("product_agent", "todo_agent", "general_agent", "FINISH")

# Hard cap on agent hand-offs per user turn. This is a deterministic circuit
# breaker, independent of the LLM ever saying FINISH: a router built on a
# smaller/less instructable model can and will fail to stop on its own (seen in
# practice - it kept re-picking product_agent for a plain "hey"), so we must not
# rely solely on prompt-following to terminate the loop.
_MAX_HOPS_PER_TURN = 3

_SUPERVISOR_PROMPT = """You are a routing supervisor for three agents:

- product_agent: handles the product catalog - list/get/create/update/delete products.
- todo_agent: handles the todo list - list/get/create/update/delete todos.
- general_agent: catch-all for anything that is NOT about products or todos
  (small talk, greetings, unrelated questions, unclear requests).

Given the conversation so far, reply with EXACTLY ONE of these words and nothing else:
PRODUCT_AGENT, TODO_AGENT, GENERAL_AGENT, or FINISH.

Choose FINISH only when a specialist (product_agent or todo_agent) has already replied
to the user's latest request in this turn and nothing further is needed. Choose
general_agent whenever the request doesn't clearly belong to product_agent or
todo_agent. Only pick a specialist again after one has already answered if the request
clearly also needs the other specialist (e.g. it touches both products and todos).
"""


def _parse_route(text: str) -> str:
    normalized = text.strip().upper()
    for route in _VALID_ROUTES:
        if route.upper() in normalized:
            return route
    # The model may ignore the single-word format; keyword heuristic keeps
    # routing resilient rather than failing the whole turn. Falling back to
    # general_agent (rather than FINISH) means an unparseable reply still
    # produces a visible response instead of silently ending the turn.
    lowered = text.lower()
    if "todo" in lowered:
        return "todo_agent"
    if "product" in lowered:
        return "product_agent"
    return "general_agent"


def build_supervisor_node(llm: BaseChatModel):
    async def supervisor(state: SupervisorState) -> dict:
        conversation = state["messages"]

        # The supervisor node is only ever re-entered once per completed agent
        # visit (all of an agent's internal tool<->model loops happen inside its
        # own subgraph without returning here), so "was the last message the
        # human's" cleanly distinguishes a fresh turn from a hand-off back to us.
        is_new_turn = bool(conversation) and isinstance(conversation[-1], HumanMessage)
        hops = 0 if is_new_turn else state.get("hops", 0) + 1

        if hops >= _MAX_HOPS_PER_TURN:
            logger.info("Supervisor hop limit (%d) reached, forcing FINISH", _MAX_HOPS_PER_TURN)
            return {"next": "FINISH", "hops": hops}

        messages = [SystemMessage(content=_SUPERVISOR_PROMPT), *conversation]
        response = await llm.ainvoke(messages)
        content = response.content if isinstance(response.content, str) else str(response.content)
        route = _parse_route(content)
        logger.info("Supervisor routed to %s (hop %d)", route, hops)
        return {"next": route, "hops": hops}

    return supervisor
