from types import SimpleNamespace

from react_agent_console.hitl_config import build_interrupt_on


def _tool(name: str, metadata=None):
    return SimpleNamespace(name=name, metadata=metadata)


def test_destructive_via_metadata_gets_an_entry():
    tools = [_tool("update_product", metadata={"destructiveHint": True})]
    config = build_interrupt_on(tools)
    assert config["update_product"]["allowed_decisions"] == ["approve", "reject"]


def test_readonly_via_metadata_gets_no_entry():
    tools = [_tool("create_product", metadata={"destructiveHint": False})]
    assert build_interrupt_on(tools) == {}


def test_fallback_to_name_prefix_when_no_metadata():
    tools = [_tool("delete_todo"), _tool("list_todos")]
    config = build_interrupt_on(tools)
    assert "delete_todo" in config
    assert "list_todos" not in config
