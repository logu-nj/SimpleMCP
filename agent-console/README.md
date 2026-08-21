# agents-console

Multi-agent console app that drives the .NET SimpleMCP server (products + todos)
through MCP, using LangGraph for orchestration and AWS Bedrock for the LLM. No
database - the .NET server already owns the in-memory `List<Product>` /
`List<Todo>` stores; this app just calls their MCP tools. Conversation state
lives in a LangGraph `MemorySaver` (in-memory checkpointer) and is lost on exit.

## Architecture

```
supervisor (LLM router)
   |-- product_agent  -> list/get/create/update/delete product MCP tools -> back to supervisor
   |-- todo_agent      -> list/get/create/update/delete todo MCP tools   -> back to supervisor
   |-- general_agent   -> no tools, catch-all reply                     -> END (dead end)
```

- `supervisor` reads the conversation and decides whether `product_agent`,
  `todo_agent`, `general_agent`, or neither (`FINISH`) should take the next
  turn. A hard hop-count cap (see `supervisor.py`) forces `FINISH` after a few
  hand-offs regardless of what the model says, so a router built on a less
  reliable model can't loop forever.
- `general_agent` is the fallback for anything that isn't a product or todo
  request (greetings, small talk, unrelated/unclear questions). It has no
  tools and, unlike the two specialists, goes straight to `END` instead of
  back through the supervisor - a catch-all reply is always the final word for
  that turn.
- Each domain agent is a small hand-rolled ReAct loop (not
  `create_react_agent`) so its tool node can gate `update_*`/`delete_*` calls
  behind a human approval step, using LangGraph's `interrupt()`. Approval is
  requested once per batch, before any tool in that batch runs, so resuming
  never re-executes an already-completed side effect.
- The whole graph is compiled with a single `MemorySaver` checkpointer, keyed
  by a per-conversation `thread_id`; interrupts raised inside either subgraph
  propagate up and pause the whole run until the console resumes it with
  `Command(resume=...)`.

## Prerequisites

- The SimpleMCP .NET server running and reachable (`dotnet run` from the repo
  root), exposing MCP at `http://localhost:5100/mcp/v1`.
- AWS credentials with Bedrock access to the configured model, resolved via the
  standard AWS provider chain (env vars, shared credentials file, SSO, etc.).
- `uv` installed.

## Setup

```bash
cd agent-console
cp .env.example .env   # edit AWS region / model id / MCP URL as needed
uv sync
```

## Run

```bash
uv run agents-console
```

Console commands: `/new` starts a fresh conversation thread, `/exit` quits.

When the model requests an `update_*` or `delete_*` tool call, the console
prints the pending call(s) and asks for a per-call yes/no before anything is
sent to the MCP server.

## Tests

```bash
uv run pytest
```

Tests cover the destructive-call detection, the supervisor's route parsing,
and the interrupt/resume cycle of a domain agent (using a fake chat model and
a fake tool - no live AWS/MCP calls).

## Configuration

See `.env.example`. Notably:

- `BEDROCK_MODEL_ID` - defaults to `openai.gpt-oss-120b-1:0`. The model must
  support tool-use via the Bedrock Converse API for the domain agents to be
  able to call MCP tools.
- `MCP_SERVER_URL` / `MCP_TRANSPORT` - point at the .NET server's `MapMcp`
  endpoint (streamable-http transport).
- `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` / `LANGCHAIN_PROJECT` - optional
  LangSmith tracing, read directly from the environment by langchain.
