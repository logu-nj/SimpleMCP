from __future__ import annotations

import logging

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from .config import settings

logger = logging.getLogger(__name__)

PRODUCT_TOOL_NAMES = {
    "list_products",
    "get_product",
    "create_product",
    "update_product",
    "delete_product",
}
TODO_TOOL_NAMES = {
    "list_todos",
    "get_todo",
    "create_todo",
    "update_todo",
    "delete_todo",
}


async def load_mcp_tools() -> list[BaseTool]:
    """Connects to the .NET SimpleMCP server and loads its registered tools."""
    client = MultiServerMCPClient(
        {
            "simplemcp": {
                "url": settings.mcp_server_url,
                "transport": settings.mcp_transport,
            }
        }
    )
    tools = await client.get_tools()
    logger.info("Loaded %d MCP tools: %s", len(tools), [t.name for t in tools])
    return tools


def split_tools(tools: list[BaseTool]) -> tuple[list[BaseTool], list[BaseTool]]:
    """Splits the flat tool list into the product_* and todo_* subsets."""
    product_tools = [t for t in tools if t.name in PRODUCT_TOOL_NAMES]
    todo_tools = [t for t in tools if t.name in TODO_TOOL_NAMES]

    missing = (PRODUCT_TOOL_NAMES | TODO_TOOL_NAMES) - {t.name for t in tools}
    if missing:
        logger.warning("MCP server did not expose expected tools: %s", sorted(missing))

    return product_tools, todo_tools
