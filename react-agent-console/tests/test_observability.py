from langfuse.langchain import CallbackHandler

from react_agent_console.observability import build_langfuse_handler


def test_returns_a_callback_handler_when_no_keys_are_set(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)

    handler = build_langfuse_handler()

    assert isinstance(handler, CallbackHandler)


def test_returns_a_callback_handler_when_keys_are_set(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-test")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-test")

    handler = build_langfuse_handler()

    assert isinstance(handler, CallbackHandler)
