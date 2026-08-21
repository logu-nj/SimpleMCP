from __future__ import annotations

import asyncio
import logging

from dotenv import load_dotenv

from .console import run_console
from .graph import build_graph
from .logging_setup import configure_logging
from .mcp_tools import load_mcp_tools
from .observability import build_langfuse_handler

logger = logging.getLogger(__name__)

async def _main() -> None:
    load_dotenv()
    configure_logging()
    langfuse_handler = build_langfuse_handler()
    logger.info("Connecting to MCP server...")
    tools = await load_mcp_tools()
    graph = build_graph(tools)
    await run_console(graph, callbacks=[langfuse_handler])

def main() -> None:
    asyncio.run(_main())

if __name__ == "__main__":
    main()
