# react-agent-console

Sibling project to `agent-console`: same job (drive the .NET SimpleMCP server's
product/todo MCP tools from a multi-agent console app), same orchestration
shape (supervisor + product_agent + todo_agent + general_agent), same
guarantees (no database, in-memory checkpointer only, human approval before
any destructive MCP call) - but the domain agents are built with LangChain's
prebuilt `create_agent` and its middleware system instead of a hand-rolled
LangGraph ReAct loop.

Read `docs/CONCEPTS.md` for a guided walkthrough of every concept used here -
`create_agent`, middleware hooks, the human-in-the-loop interrupt contract,
subgraphs-as-nodes, the supervisor's circuit breaker, and how this compares to
`agent-console`'s hand-rolled version line by line.

## Architecture

```
supervisor (LLM router, hand-rolled node)
   |-- product_agent  = create_agent(tools=product_*, middleware=[HITL, ModelCallLimit]) -> back to supervisor
   |-- todo_agent      = create_agent(tools=todo_*,    middleware=[HITL, ModelCallLimit]) -> back to supervisor
   |-- general_agent   = create_agent(tools=[],        middleware=[ModelCallLimit])       -> END (dead end)
```

- `supervisor` is a plain function node (not a `create_agent`) - routing
  between specialists is a deterministic/LLM-assisted decision, not something
  `create_agent`'s tool-calling loop is built for. It reads the conversation
  and decides `product_agent`, `todo_agent`, `general_agent`, or `FINISH`. A
  hard hop-count cap (`supervisor.py`) forces `FINISH` after a few hand-offs
  regardless of what the model says.
- Each domain agent is a `create_agent(...)` call (`agents/domain_agent.py`)
  wrapped with two middlewares:
  - `HumanInTheLoopMiddleware` - LangChain's built-in tool-approval gate.
    Configured (`hitl_config.py`) so every `update_*`/`delete_*` MCP tool
    (per the destructiveHint metadata carried over from the .NET server's
    `[McpServerTool(Destructive = true)]` annotations, or a name-prefix
    fallback) requires an explicit approve/reject before it runs.
  - `ModelCallLimitMiddleware` - a deterministic cap on model calls within one
    agent visit, so a runaway tool-calling loop inside a single agent ends
    gracefully (`exit_behavior="end"`) instead of hanging or erroring.
- `general_agent` is the fallback for anything that isn't a product or todo
  request. It has no tools and goes straight to `END` instead of back through
  the supervisor.
- The whole graph is compiled with one `MemorySaver` (in-memory checkpointer,
  no DB) keyed by a per-conversation `thread_id`. Interrupts raised inside a
  domain agent's `HumanInTheLoopMiddleware` propagate up through the subgraph
  boundary and pause the entire run until the console resumes it.

## Prerequisites

- The SimpleMCP .NET server running and reachable (`dotnet run` from the repo
  root), exposing MCP at `http://localhost:5100/mcp/v1`.
- AWS credentials with Bedrock access to the configured model, resolved via the
  standard AWS provider chain (env vars, shared credentials file, SSO, etc.).
- `uv` installed.

## Setup

```bash
cd react-agent-console
cp .env.example .env   # edit AWS region / model id / MCP URL as needed
uv sync
```

## Run

```bash
uv run react-agent-console
```

Console commands: `/new` starts a fresh conversation thread, `/exit` quits.

When the model requests an `update_*` or `delete_*` tool call,
`HumanInTheLoopMiddleware` pauses the graph; the console prints the pending
action(s) and asks for a per-action yes/no before anything is sent to the MCP
server.

## Tests

```bash
uv run pytest
```

Covers: destructive-tool detection (`hitl_config.py`), the supervisor's route
parsing and hop-limit circuit breaker, and a full `create_agent` +
`HumanInTheLoopMiddleware` interrupt/approve/reject/read-only cycle - using a
fake chat model and fake tools, no live AWS/MCP calls.

## Configuration

See `.env.example`. Notably:

- `BEDROCK_MODEL_ID` - defaults to `openai.gpt-oss-120b-1:0`. The model must
  support tool-use via the Bedrock Converse API for the domain agents to be
  able to call MCP tools.
- `MCP_SERVER_URL` / `MCP_TRANSPORT` - point at the .NET server's `MapMcp`
  endpoint (streamable-http transport).
- `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` / `LANGFUSE_HOST` - optional
  Langfuse tracing (`observability.py`), read directly from the environment by
  the langfuse SDK. Leave the keys blank to run with tracing disabled - the
  callback handler degrades to a no-op rather than failing.

## How this differs from `agent-console`

| | `agent-console` | `react-agent-console` |
|---|---|---|
| Domain agent | Hand-rolled `StateGraph` (agent/tools nodes) | `langchain.agents.create_agent(...)` |
| Destructive-call gate | Custom tool node calling `interrupt()` directly | `HumanInTheLoopMiddleware` (`after_model` hook) |
| Runaway-loop guard (per agent) | N/A (relied on supervisor's hop cap only) | `ModelCallLimitMiddleware` |
| Interrupt payload shape | Custom dict (`{agent, calls, message}`) | Library `HITLRequest` (`{action_requests, review_configs}`) |
| Resume payload shape | Custom dict (`{call_id: bool}`) | Library `HITLResponse` (`{"decisions": [...]}`) |
| Supervisor / hop-limit circuit breaker | Same hand-rolled node and logic | Same hand-rolled node and logic |
| MCP loading, checkpointer, console UX | Same | Same |

Both are legitimate production choices: the hand-rolled version gives full
control over the exact interrupt/execution shape; `create_agent` trades a
little of that control for a shorter, library-maintained implementation of the
same guarantees.
