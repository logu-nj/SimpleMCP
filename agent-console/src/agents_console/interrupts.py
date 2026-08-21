from __future__ import annotations

from langchain_core.tools import BaseTool

# The .NET MCP tools (Tools/ProductTools.cs, Tools/TodoTools.cs) are annotated with
# ReadOnly/Destructive/Idempotent hints. langchain-mcp-adapters carries the
# destructiveHint through onto each tool's `metadata` dict, so we gate the
# human-approval interrupt on that when present, and fall back to a name-prefix
# check (update_*/delete_*) if a tool has no metadata (e.g. in unit tests).
_DESTRUCTIVE_NAME_PREFIXES = ("update_", "delete_")


def is_destructive(tool_name: str, tools_by_name: dict[str, BaseTool]) -> bool:
    tool = tools_by_name.get(tool_name)
    metadata = getattr(tool, "metadata", None) if tool is not None else None
    if metadata and "destructiveHint" in metadata:
        return bool(metadata["destructiveHint"])
    return tool_name.startswith(_DESTRUCTIVE_NAME_PREFIXES)
