from __future__ import annotations

from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from .agents.domain_agent import build_domain_agent
from .llm import build_llm
from .mcp_tools import split_tools
from .state import SupervisorState
from .supervisor import build_supervisor_node

PRODUCT_SYSTEM_PROMPT = (
    "You are the product agent for an inventory system. Use the available tools "
    "to list, look up, create, update, or delete products. Always state the id "
    "you are operating on. Be concise."
)

TODO_SYSTEM_PROMPT = (
    "You are the todo agent for a task list. Use the available tools to list, "
    "look up, create, update, or delete todos. Always state the id you are "
    "operating on. Be concise."
)

GENERAL_SYSTEM_PROMPT = (
    "You are a general-purpose assistant standing in for a product/todo system. "
    "You handle anything that isn't a product or todo request: greetings, small "
    "talk, or unrelated/unclear questions. If the user seems to want product or "
    "todo help but was ambiguous, briefly say what you can help with there. Be "
    "concise and have no tools available."
)


def build_graph(tools: list[BaseTool]):
    """Assembles the supervisor + product_agent + todo_agent + general_agent graph.

    Each domain agent is a `create_agent()`-compiled graph (see agents/domain_agent.py)
    added as a node here. All three share the `messages` key/reducer with this
    parent's `SupervisorState`, which is what lets a compiled subgraph with a
    different (but overlapping) state schema be used directly as a node -
    LangGraph passes through only the shared keys in each direction.

    None of the domain agents are compiled with their own checkpointer: as nodes
    inside this parent graph they run under the parent's MemorySaver, and any
    interrupt()/Command(resume=...) issued inside a subgraph (by
    HumanInTheLoopMiddleware) transparently pauses/resumes the whole run.

    product_agent/todo_agent hand control back to the supervisor (so a request
    that needs both can be routed twice, bounded by the supervisor's hop cap).
    general_agent is a dead-end catch-all for anything that didn't match a
    specialist, so it goes straight to END instead of back through the
    supervisor.
    """
    product_tools, todo_tools = split_tools(tools)

    agent_llm = build_llm()
    supervisor_llm = build_llm(temperature=0.0)

    product_agent = build_domain_agent(
        name="product_agent",
        llm=agent_llm,
        tools=product_tools,
        system_prompt=PRODUCT_SYSTEM_PROMPT,
    )
    todo_agent = build_domain_agent(
        name="todo_agent",
        llm=agent_llm,
        tools=todo_tools,
        system_prompt=TODO_SYSTEM_PROMPT,
    )
    general_agent = build_domain_agent(
        name="general_agent",
        llm=agent_llm,
        tools=[],
        system_prompt=GENERAL_SYSTEM_PROMPT,
    )
    supervisor = build_supervisor_node(supervisor_llm)

    graph = StateGraph(SupervisorState)
    graph.add_node("supervisor", supervisor)
    graph.add_node("product_agent", product_agent)
    graph.add_node("todo_agent", todo_agent)
    graph.add_node("general_agent", general_agent)

    graph.set_entry_point("supervisor")
    graph.add_conditional_edges(
        "supervisor",
        lambda state: state["next"],
        {
            "product_agent": "product_agent",
            "todo_agent": "todo_agent",
            "general_agent": "general_agent",
            "FINISH": END,
        },
    )
    graph.add_edge("product_agent", "supervisor")
    graph.add_edge("todo_agent", "supervisor")
    graph.add_edge("general_agent", END)

    return graph.compile(checkpointer=MemorySaver())
