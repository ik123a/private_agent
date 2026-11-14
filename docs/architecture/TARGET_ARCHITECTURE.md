# Private Agent V2: Incremental Architecture

## Scope and authorization
The user's V2 brief authorizes Phase 1 repairs and Phase 2 foundations in the
existing checkout. Retain FastAPI, vanilla JavaScript, Chroma, all user data,
Git history, and the dirty humanizer submodule. No publication or deletion.

## Design
Add a SQLite run/event/action store alongside existing JSON files. No migration
of user records is needed. A bounded asynchronous runner persists each model
decision before execution. Read tools are scoped to an approved workspace;
writes require durable approval. Interrupted side effects become blocked for
inspection, never automatically replayed. Interrupted model calls become paused.
Clients reconnect by reading sequenced events and current state.

Use Pydantic action envelopes and a small tool registry. A strict legacy XML
adapter supports read/write/command tags but unknown tools fail closed. Expose
only implemented tools. Model prose is a response, not proof of tool success.
Keep task state separate from Chroma semantic memory. No new agent framework
is needed for these foundations; Python sqlite3 is already available.

Local-only routing is enforced before provider dispatch. Cloud fallback requires
an explicit compatible list. Recovery is bounded and cancellation propagates.
Costs/tokens remain unknown unless a provider supplies trustworthy usage.

Protect the local service with Host/Origin checks and an HttpOnly same-origin
session cookie. A configured bearer token supports explicitly configured clients.
Keep credentials server-side, protected with Windows DPAPI when saved, and return
only configured-key flags to the browser. Never log prompts or credentials.

## Acceptance evidence
Offline mocked-provider tests must exercise real run execution, approval,
restart recovery, event replay, cancellation, budgets, invalid actions, path
escape, and failure loops. Live local/provider/MCP demonstrations are separate
release gates, never inferred from mocks. Preserve legacy routes while migrating.

## Deferred boundaries
Native provider tool calls, complete MCP transport integration, OS sandboxing,
full multi-agent harness workers, quantitative token/cost budgets, complete UI
redesign and empirical model evaluations require later verified increments.
