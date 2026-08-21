# Concepts

A guided tour of every LangGraph/LangChain concept this project uses, in the
order you'd hit them reading the code, with the reasoning behind each choice
and where it differs from the sibling `agent-console` project.

## 1. `create_agent` - what it actually builds

`langchain.agents.create_agent(model, tools, system_prompt=..., middleware=[...], checkpointer=...)`
returns a compiled LangGraph `StateGraph`. Conceptually it's the same loop you'd
write by hand:

```
model node --(has tool_calls?)--> tools node --> model node --> ... --> END
```

- The **model node** calls the LLM with the system prompt + conversation and
  appends the resulting `AIMessage`.
- The **tools node** (a `ToolNode`) executes every tool call in the last
  `AIMessage` and appends one `ToolMessage` per call.
- This repeats until the model responds with no `tool_calls`.

The state schema is `langchain.agents.AgentState` - `{messages, jump_to,
structured_response}`. We only care about `messages`, which uses the exact
same `add_messages` reducer as our own `SupervisorState.messages`. That
shared key/reducer is what lets `graph.add_node("product_agent",
product_agent)` work directly in `graph.py` - LangGraph passes only the
overlapping keys between a parent graph and a subgraph node in each
direction, so the child's private keys (`jump_to`, etc.) never leak out and
the parent's (`next`, `hops`) never leak in.

Compare this to `agent-console/agents/domain_agent.py`, which builds the exact
same model→tools→model loop by hand with `StateGraph(AgentState)`,
`add_conditional_edges`, and a manual `call_tools` node. `create_agent` is
that loop, pre-built, with a **middleware system** bolted on for everything
you'd otherwise have to hand-code inside that loop.

## 2. Middleware - hooking into the loop without rewriting it

A middleware is an object with optional hook methods LangChain calls at fixed
points in the loop: `before_model`, `after_model`, `wrap_model_call`,
`wrap_tool_call`, `before_agent`, `after_agent`, etc. `create_agent(...,
middleware=[a, b])` splices these hooks into the compiled graph in order.

This project uses two:

### `ModelCallLimitMiddleware` (`domain_agent.py`)

Hooks the loop to count model calls and, once `run_limit` is hit, sets a
`jump_to="end"` signal (that private `AgentState.jump_to` field) instead of
letting the loop call the model again. With `exit_behavior="end"` the agent
returns a real final `AIMessage` explaining it stopped, rather than erroring
or hanging - so the console always has something to render even if a domain
agent gets stuck in a bad tool-calling loop.

This is the **per-agent** counterpart to the supervisor's hop-count circuit
breaker (§5): the supervisor bounds how many times control bounces *between*
agents; `ModelCallLimitMiddleware` bounds how many times one agent bounces
between its own model and tools nodes. Neither depends on the LLM
cooperating - both are deterministic code, not prompted behavior.

### `HumanInTheLoopMiddleware` (`hitl_config.py` + `domain_agent.py`)

This is the production-grade replacement for `agent-console`'s hand-rolled
`interrupt()` call. Configured with an `interrupt_on: dict[str, InterruptOnConfig]`
mapping tool name -> allowed decisions (we use `{"allowed_decisions": ["approve", "reject"]}`
for every destructive tool; tools with no entry are auto-approved).

It hooks `after_model`: once the model responds with `tool_calls`, it scans
them, and for every call whose tool name is in `interrupt_on`, it collects an
`ActionRequest` (`{name, args, description}`). **Critically, it batches every
flagged call from that one `AIMessage` into a single `interrupt()` call**,
before anything executes:

```python
hitl_request = HITLRequest(action_requests=[...], review_configs=[...])
decisions = interrupt(hitl_request)["decisions"]
```

### Why batch-before-execute matters (the replay hazard)

LangGraph's `interrupt()` works by re-running the *entire enclosing node*
from the top when the graph resumes, replaying earlier `interrupt()` calls
from a cache instead of re-prompting. If a node executed some tool calls,
*then* hit `interrupt()` for a later one, resuming would re-run the node from
the top and re-execute the earlier (already-completed) tool calls - a
duplicate `create_product`, a double-charged action, whatever it is. Putting
the interrupt **first**, before any tool runs, means the only thing that
happens before the pause is pure computation (scanning `tool_calls`, building
the request) - nothing to double-execute. `agent-console`'s hand-rolled
`call_tools` node uses this exact same shape for the same reason (see the
comment there); `HumanInTheLoopMiddleware` does it because the library
authors hit the identical problem.

### The interrupt/resume contract

- **Pause**: `result["__interrupt__"][0].value` is a `HITLRequest`:
  `{"action_requests": [{"name", "args", "description"}, ...], "review_configs": [...]}`.
- **Resume**: `Command(resume=hitl_response)` where `hitl_response` is a
  `HITLResponse`: `{"decisions": [Decision, ...]}`, one decision per
  `action_request`, in the same order. A `Decision` is one of:
  - `{"type": "approve"}` - run the tool call as-is.
  - `{"type": "reject", "message": "..."}` (message optional) - skip
    execution, synthesize a `ToolMessage(status="error", ...)` explaining why.
  - `{"type": "edit", "edited_action": {"name", "args"}}` - run a modified
    version of the call. Not exposed by this console's UI, but available if
    you want a "edit the id before deleting" flow.
  - `{"type": "respond", "message": "..."}` - skip execution entirely and
    feed the model a synthetic success `ToolMessage` with your text, as if a
    human answered on the tool's behalf.

  This console only offers approve/reject (`console.py::_resolve_interrupt`),
  matching `hitl_config.py`'s `allowed_decisions`.

Compare to `agent-console`'s custom shapes: pause value
`{"agent", "calls": [{"id","tool","args"}], "message"}`, resume value
`{call_id: bool}`. Functionally equivalent, but hand-rolled and only
understood by this codebase - `HITLRequest`/`HITLResponse` is a shape any
LangChain-aware tool (e.g. a hosted approvals UI) already knows how to render.

## 3. MCP tools -> `destructiveHint` -> `interrupt_on`

`mcp_tools.py` loads tools from the .NET server via
`langchain_mcp_adapters.client.MultiServerMCPClient` (streamable-http
transport, matching the server's `app.MapMcp("/mcp/v1")`). Each tool's
`[McpServerTool(Destructive = true)]` annotation (see `Tools/ProductTools.cs`,
`Tools/TodoTools.cs` in the .NET project) survives the MCP protocol as a
`destructiveHint` and lands in the LangChain tool's `.metadata` dict.

`hitl_config.py::build_interrupt_on` reads that metadata once, at agent
build time, to decide which tools need an entry in `HumanInTheLoopMiddleware`'s
`interrupt_on` map - falling back to an `update_*`/`delete_*` name-prefix
check if a tool has no metadata (defensive, and what the unit tests exercise
without a live MCP connection). This is a static, build-time decision, unlike
`agent-console`'s `is_destructive()` which is called at runtime inside the
tool-execution node - a direct consequence of `HumanInTheLoopMiddleware`
wanting its full policy up front rather than a per-call callback (though it
*does* also support a dynamic `when` predicate per tool if you needed one).

## 4. The supervisor - why it's still hand-rolled

`create_agent` is built for *one* agent's tool-calling loop; it has no concept
of "hand off to a different agent." Routing between `product_agent`,
`todo_agent`, and `general_agent` is a different kind of decision, so
`supervisor.py` stays a plain async function node, identical in spirit to
`agent-console`'s:

- Asks the router LLM for one of `PRODUCT_AGENT`/`TODO_AGENT`/`GENERAL_AGENT`/`FINISH`,
  parsed defensively (`_parse_route`) with a keyword fallback if the model
  ignores the format.
- **Hop-count circuit breaker**: `hops` resets to `0` whenever the last
  message is the human's (a fresh turn) and increments by exactly one each
  time control returns from a *completed* agent visit - never per internal
  tool call, since a domain agent's internal model↔tools looping never
  re-enters the supervisor node. After `_MAX_HOPS_PER_TURN` (3), the
  supervisor forces `FINISH` without even calling the LLM. This existed in
  `agent-console` because a real Bedrock model was observed re-routing to
  `product_agent` for a plain "hey" indefinitely - a prompt can't be trusted
  as the only stopping condition, so the code enforces one deterministically.

## 5. Graph assembly (`graph.py`) - subgraphs as nodes

```python
graph.add_node("product_agent", product_agent)   # product_agent is create_agent(...)'s return value
graph.add_edge("product_agent", "supervisor")     # specialists report back
graph.add_edge("general_agent", END)              # catch-all is a dead end
```

Each domain agent is compiled **without its own checkpointer** - `None` is
passed explicitly in `build_domain_agent`. As a node inside this parent graph,
it runs under the parent's single `MemorySaver` at invoke time, and any
`interrupt()` raised deep inside `HumanInTheLoopMiddleware`'s `after_model`
hook propagates up through the subgraph boundary and pauses the *whole* run -
the top-level `graph.ainvoke(...)` call returns with `__interrupt__` set, same
as if the interrupt had been raised in a top-level node.

`build_domain_agent` accepts an optional `checkpointer` parameter specifically
so tests can compile+run one agent standalone (`tests/test_domain_agent_interrupt.py`
passes `MemorySaver()` directly) without needing the full supervisor graph.

## 6. Checkpointer and `thread_id` - conversation memory, no database

`MemorySaver` is LangGraph's in-process checkpointer: it snapshots graph state
after every node and keys those snapshots by `thread_id` (see
`config = {"configurable": {"thread_id": ...}}`). This is what makes
interrupt/resume possible at all (the paused state has to live somewhere
between the pause and the resume), and incidentally gives you multi-turn
conversation memory for free - both properties this project needs, neither
requiring a real database. It's process-lifetime only: restart the console
and everything is gone, which matches the .NET server's own in-memory
`List<Product>`/`List<Todo>` stores - nothing in this stack persists past a
restart, by design.

`/new` in the console rotates to a fresh `thread_id`, which is indistinguishable
from starting a brand new conversation as far as the checkpointer is concerned.

## 7. The console loop (`console.py`)

```python
result = await graph.ainvoke({"messages": [HumanMessage(...)]}, config=config)
while "__interrupt__" in result:
    hitl_response = await _resolve_interrupt(result["__interrupt__"][0].value)
    result = await graph.ainvoke(Command(resume=hitl_response), config=config)
```

`graph.ainvoke` either runs to completion or returns early with
`__interrupt__` populated. The loop keeps resuming (each resume can itself
hit *another* interrupt, e.g. two destructive calls in sequence across
different agent turns) until a turn finishes cleanly. `recursion_limit: 15` on
the config is defense in depth alongside the supervisor's hop cap and each
agent's `ModelCallLimitMiddleware` - three independent, deterministic
backstops against a runaway turn, at three different scopes (whole graph,
one supervisor turn, one agent visit).

## 8. Observability with Langfuse (`observability.py`)

Tracing is wired in via a single LangChain `BaseCallbackHandler`
(`langfuse.langchain.CallbackHandler`), passed once through the graph
invocation config in `console.py`:

```python
config = {"configurable": {...}, "recursion_limit": 15, "callbacks": callbacks or []}
result = await graph.ainvoke({"messages": [...]}, config=config)
```

LangChain/LangGraph propagate `config.callbacks` down through **every** node
in the run, including inside subgraph nodes - so one handler traces the
supervisor's routing call, whichever domain agent runs, every model call
inside that agent's `create_agent` loop, and every MCP tool invocation, all
under one Langfuse trace per turn. This is the same mechanism LangSmith
tracing used to piggyback on (`LANGCHAIN_TRACING_V2=true` installed a global
callback under the hood); Langfuse just isn't global, so it has to be handed
in explicitly.

`build_langfuse_handler()` doesn't take config arguments - `CallbackHandler()`
calls `langfuse.get_client()`, which lazily constructs a singleton `Langfuse`
client that reads `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` / `LANGFUSE_HOST`
straight from `os.environ`. If the public/secret key is missing, that client
downgrades itself to a no-op OpenTelemetry tracer (logs a warning, sends
nothing, never raises) - so `main.py` can build and pass the handler
unconditionally, tracing or not, with no `if LANGFUSE_ENABLED:` branch needed
anywhere.

## 9. Testing without AWS or the .NET server

Every test uses `FakeMessagesListChatModel` (from `langchain_core`) subclassed
to make `bind_tools()` a no-op (`FakeToolCallingChatModel` in
`test_domain_agent_interrupt.py`) - since the fake model's canned responses
already carry hand-built `tool_calls`, there's nothing to bind. This is enough
to exercise the *real* `create_agent` graph, the *real*
`HumanInTheLoopMiddleware`, and a locally defined `@tool`-decorated function
end to end: interrupt fires, `Command(resume=...)` continues execution, the
right `ToolMessage` comes back - all without a network call. The supervisor's
hop-limit tests use the same fake model, calling the router function directly
rather than going through a compiled graph, since it's a plain function with
no graph machinery of its own to exercise.
