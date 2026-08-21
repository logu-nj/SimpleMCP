import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from agents_console.agents.domain_agent import build_domain_agent


class FakeToolCallingChatModel(FakeMessagesListChatModel):
    """FakeMessagesListChatModel has no real bind_tools formatting; since the
    canned responses already carry tool_calls, binding is a no-op here."""

    def bind_tools(self, tools, **kwargs):
        return self


@tool
def delete_thing(id: int) -> str:
    """Deletes a thing."""
    return f"deleted {id}"


delete_thing.metadata = {"destructiveHint": True}


def _make_agent(responses):
    llm = FakeToolCallingChatModel(responses=responses)
    return build_domain_agent(
        name="test_agent",
        llm=llm,
        tools=[delete_thing],
        system_prompt="test",
        checkpointer=MemorySaver(),
    )


@pytest.mark.asyncio
async def test_destructive_tool_call_pauses_then_runs_on_approval():
    tool_call = {"name": "delete_thing", "args": {"id": 1}, "id": "call_1", "type": "tool_call"}
    agent = _make_agent(
        responses=[
            AIMessage(content="", tool_calls=[tool_call]),
            AIMessage(content="Done."),
        ]
    )

    config = {"configurable": {"thread_id": "t1"}}
    result = await agent.ainvoke({"messages": [HumanMessage(content="delete 1")]}, config=config)

    assert "__interrupt__" in result
    payload = result["__interrupt__"][0].value
    assert payload["calls"][0]["tool"] == "delete_thing"

    result = await agent.ainvoke(Command(resume={"call_1": True}), config=config)
    tool_messages = [m for m in result["messages"] if type(m).__name__ == "ToolMessage"]
    assert any("deleted 1" in m.content for m in tool_messages)


@pytest.mark.asyncio
async def test_destructive_tool_call_cancelled_on_rejection():
    tool_call = {"name": "delete_thing", "args": {"id": 2}, "id": "call_2", "type": "tool_call"}
    agent = _make_agent(
        responses=[
            AIMessage(content="", tool_calls=[tool_call]),
            AIMessage(content="Okay, cancelled."),
        ]
    )

    config = {"configurable": {"thread_id": "t2"}}
    result = await agent.ainvoke({"messages": [HumanMessage(content="delete 2")]}, config=config)
    assert "__interrupt__" in result

    result = await agent.ainvoke(Command(resume={"call_2": False}), config=config)
    tool_messages = [m for m in result["messages"] if type(m).__name__ == "ToolMessage"]
    assert any("Cancelled by user" in m.content for m in tool_messages)
