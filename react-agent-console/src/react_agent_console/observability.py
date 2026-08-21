from __future__ import annotations

import logging
import os

from langfuse.langchain import CallbackHandler

logger = logging.getLogger(__name__)


def build_langfuse_handler() -> CallbackHandler:
    """LangChain callback handler that sends every model/tool/chain run to
    Langfuse for tracing.

    `CallbackHandler()` lazily creates (or reuses) a global `Langfuse` client,
    which reads `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` / `LANGFUSE_HOST`
    directly from the environment - not modeled in config.py, same reasoning
    as the LangSmith env vars this replaces. With no public/secret key set,
    the underlying client degrades to a no-op tracer (nothing is sent, nothing
    raises), so wiring this in unconditionally is always safe.
    """
    if not os.environ.get("LANGFUSE_PUBLIC_KEY"):
        logger.info("LANGFUSE_PUBLIC_KEY not set - Langfuse tracing is disabled")
    return CallbackHandler()
