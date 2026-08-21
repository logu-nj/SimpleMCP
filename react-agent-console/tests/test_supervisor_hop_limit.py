import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage

from react_agent_console.supervisor import build_supervisor_node


@pytest.mark.asyncio
async def test_forces_finish_after_hop_limit_even_if_llm_never_says_finish():
    # A model that keeps picking a specialist and never says FINISH must not be
    # able to loop forever - this deterministic cap is what prevents that.
    llm = FakeMessagesListChatModel(responses=[AIMessage(content="PRODUCT_AGENT")] * 10)
    supervisor = build_supervisor_node(llm)

    state = {"messages": [HumanMessage(content="hey")], "hops": 0}
    result = await supervisor(state)
    assert result["next"] == "product_agent"
    assert result["hops"] == 0

    for _ in range(4):
        state = {
            "messages": [HumanMessage(content="hey"), AIMessage(content="ok")],
            "hops": result["hops"],
        }
        result = await supervisor(state)

    assert result["next"] == "FINISH"


@pytest.mark.asyncio
async def test_new_human_turn_resets_hop_count():
    llm = FakeMessagesListChatModel(responses=[AIMessage(content="TODO_AGENT")])
    supervisor = build_supervisor_node(llm)

    state = {"messages": [HumanMessage(content="hi")], "hops": 99}
    result = await supervisor(state)

    assert result["next"] == "todo_agent"
    assert result["hops"] == 0
