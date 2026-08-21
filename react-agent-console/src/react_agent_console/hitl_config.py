from __future__ import annotations

from langchain.agents.middleware import InterruptOnConfig
from langchain_core.tools import BaseTool

# The .NET MCP tools (Tools/ProductTools.cs, Tools/TodoTools.cs) are annotated
# with ReadOnly/Destructive/Idempotent hints. langchain-mcp-adapters carries the
# destructiveHint through onto each tool's `metadata` dict, so that's the
# primary signal; a name-prefix fallback (update_*/delete_*) covers tools with
# no metadata (e.g. in unit tests, or if an adapter version drops it).
_DESTRUCTIVE_NAME_PREFIXES = ("update_", "delete_")


def _is_destructive(tool: BaseTool) -> bool:
    metadata = getattr(tool, "metadata", None)
    if metadata and "destructiveHint" in metadata:
        return bool(metadata["destructiveHint"])
    return tool.name.startswith(_DESTRUCTIVE_NAME_PREFIXES)


def build_interrupt_on(tools: list[BaseTool]) -> dict[str, InterruptOnConfig]:
    """Builds the `interrupt_on` map consumed by HumanInTheLoopMiddleware.

    Every destructive tool gets an entry requiring an explicit approve/reject
    decision before it runs. Tools with no entry are auto-approved by
    HumanInTheLoopMiddleware itself - we don't need a `False` entry for them.
    """
    return {
        tool.name: InterruptOnConfig(allowed_decisions=["approve", "reject"])
        for tool in tools
        if _is_destructive(tool)
    }
