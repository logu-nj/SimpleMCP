from types import SimpleNamespace

from agents_console.interrupts import is_destructive


def test_destructive_via_metadata():
    tool = SimpleNamespace(metadata={"destructiveHint": True})
    assert is_destructive("update_product", {"update_product": tool}) is True


def test_readonly_via_metadata():
    tool = SimpleNamespace(metadata={"destructiveHint": False})
    assert is_destructive("create_product", {"create_product": tool}) is False


def test_fallback_to_name_prefix_when_no_metadata():
    tool = SimpleNamespace(metadata=None)
    assert is_destructive("delete_todo", {"delete_todo": tool}) is True
    assert is_destructive("list_todos", {"list_todos": tool}) is False


def test_unknown_tool_falls_back_to_name_prefix():
    assert is_destructive("update_widget", {}) is True
    assert is_destructive("get_widget", {}) is False
