# Step B Streaming Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add real cancellable, bounded, redacted model streaming to the existing
durable execution loop without changing tool authorization or building Step C.

**Architecture:** Existing provider adapters gain an optional attempt observer
and normalize SSE/NDJSON into the same validated ProviderTurn contract. RunStore
owns durable attempt identities, sanitized events and atomic turn checkpoints;
existing run SSE serves read-only replay without a separate token bus.

**Tech Stack:** Existing Python 3.10 environment, asyncio, HTTPX, SQLite,
Pydantic, FastAPI/Starlette, pytest/unittest and the existing Playwright smoke.
No new dependencies or frontend framework.

**Spec:** `docs/superpowers/specs/2026-10-31-step-b-streaming-design.md`

Status: approved and executed natively. Step B offline checkpoint reached.
Task checkboxes below are the original detailed planning checklist; the
execution ledger records actual red/green evidence, rulings and exact results:
`docs/architecture/STEP_B_EXECUTION_LEDGER.md`.

Milestone task status:
- [x] Task 1: streaming redaction.
- [x] Task 2: bounded framing and assembly.
- [x] Task 3: compatible/NVIDIA transport.
- [x] Task 4: Ollama transport and capability gating.
- [x] Task 5: durable attempts and atomic checkpoints.
- [x] Task 6: existing run-loop integration.
- [x] Task 7: SSE replay and bounded delivery.
- [x] Task 8: offline verification and checkpoint documentation.

Final tests: 149 passed, 1 skipped, 5 existing warnings in 33.09s. No cloud calls
or commits. Stop before C/E/F/D; see architecture/SLICE_2_B.md for limitations.

## Global Constraints

- Local-only remains the default.
- No commits, pushes, publication, cloud calls, user-data deletion or changes to plugins/skills/humanizer.
- Existing callers without the optional sink retain non-streaming behavior.
- 64 KiB per incoming frame, including an unterminated frame.
- 1 MiB cumulative decoded response per attempt across all channels.
- 128 KiB total assembled tool arguments per attempt and 32 call slots.
- 200 characters per call ID and 256 per function name; unique valid IDs.
- 2 KiB maximum text per persisted delta; coalesce small deltas for up to 50 ms when data arrives, flushing at terminal completion without waiting for more.
- 20,000 new streaming events or 8 MiB streaming payload per run, whichever comes first. Exhaustion stops the attempt safely; never silently discard.
- SSE serves bounded pages (at most 128 records and 256 KiB).
- Use finite connect/read/write/pool timeouts (10/30/10/10 seconds), plus the existing outer min(remaining run budget, 90 seconds) model-attempt deadline.
- Cleanup is bounded to two seconds and cannot record success.
- Bound retained state (16 KiB maximum known credential length; refuse unsafe stream publication above it, and suppress overlong credential-like fragments).
- Preserve all unrelated dirty/untracked files and existing settings/data. Work
  in the current workspace; do not create a clean checkout that loses A1/A2.
- No Step C frontend controls/panel or Step D evaluation. No live-model probes.

## Review Focus

1. A credential rotated during a run must not leak through final/checkpoint
   paths: test policy refresh at persistence and delivery boundaries (Task 1/5).
2. A model emits answer text then switches to tools: the provisional answer
   must not become final or bypass approval (Task 2/6).
3. Cancellation lands after assembly but before checkpoint commit: no completed
   attempt or pending dispatch may be recorded after interruption (Task 5/6).
4. An old checkpoint event exceeds the new SSE page byte limit: delivery must
   be bounded without silently skipping its cursor (Task 7).
5. Run-store persistence fails while HTTP is active: close the response, stop
   dispatch and retain no false completion (Task 3/6).

## Source Map And Verification Setup

Verify-tier graph discovery was attempted. Generation 2026-10-31T15:47:32Z is
stale for this task: new run/provider/test modules are not_tracked and the
router/healing sources have metadata_changed. Exact source reads are required;
do not trust the old call graph as exhaustive. Existing graph symbols include
private_agent.backend.core.router.ModelRouter.call_model and
private_agent.backend.core.healing.HealingModule.invoke_with_healing.

Before execution, reread the approved spec and current source, record git
status, humanizer numstat and full pytest baseline. Latest observed preflight:
114 passed, 1 skipped, 5 existing warnings in 23.36s; do not report this as a
new implementation verification result.

Use this command in PowerShell for each named test target below:

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
& 'C:\Users\SKV\.conda\envs\py310\python.exe' -m pytest -q TEST_TARGET
```

Windows asyncio requires loopback socket initialization outside the restricted
sandbox. Request escalation for that test execution when necessary; tests use
mock transports/temporary loopback fixtures only, never real provider endpoints.
For every task: write assertions, record the expected failure, implement, run
the focused target, inspect actual output, then review the scoped diff. Do not
commit; user instructions override skill commit examples.

## Task 1: Cross-Chunk Redaction And Safe Persistence Policy

**Files:** Create `backend/core/stream_redaction.py` and
`tests/test_stream_redaction.py`; read existing `backend/core/credentials.py`.

**Interfaces:** `RedactionPolicy(secrets: tuple[str, ...])` exposes
`text(value: str) -> str`, `project(value: object) -> object`,
`contains_secret(value: object) -> bool` and `stream() -> StreamRedactor`.
`StreamRedactor.feed(text: str) -> str` returns only safe text;
`finish() -> str` finalizes safely; `discard() -> None` drops held fragments.
`load_redaction_policy() -> RedactionPolicy` reads only supported provider
credential sources, never enumerates unrelated environment secrets or logs
values. Use independent stream instances per answer/reasoning channel.

- [ ] Write tests splitting each known synthetic credential at every index,
  including spaces/newlines, JSON escapes, Unicode boundaries, Bearer headers,
  API-key/password dictionary keys and recognizable unknown-key patterns.
  Assert concatenated published output contains no credential or raw sensitive
  value, and retained state remains bounded for long unterminated fragments.
- [ ] Add boundary tests at 16 KiB and 16 KiB+1 known credential length;
  oversized policy fails closed before any publication. Test finish/discard of
  partial secret prefixes and rotation before final persistence/delivery.
- [ ] Run `tests/test_stream_redaction.py`; record failing assertions/import.
- [ ] Implement structured and incremental redaction. Retain possible exact
  secret prefixes and unsafe lexical fragments across chunks; suppress an
  overlong unsafe fragment until a boundary rather than releasing its suffix.
  Use bounded matching state and no raw-text diagnostics.
- [ ] Run the target and confirm every assertion passes. Inspect that no
  real credential, provider request, dotenv content or user fixture is added.

## Task 2: Bounded Framing, Turn Assembly And Channel Projection

**Files:** Create `backend/core/streaming.py`,
`tests/test_streaming_frames.py` and `tests/test_streaming_assembly.py`.

**Interfaces:** `StreamFailure(code: str)` carries a safe category, not raw
frames. `iter_frames(chunks: AsyncIterable[bytes], wire: str) -> AsyncIterator[str]`
handles wire values `sse`/`ndjson`. `TurnAssembler(wire: str, native: bool,
allow_reasoning: bool)` exposes `feed(frame: str) -> list[tuple[str, str]]` and
`finish() -> AssembledTurn`. `AssembledTurn` holds content, normalized tool_calls,
authorized reasoning, terminal reason and optional reported usage.
`FinalStringProjector.feed(fragment: str) -> str` emits only a recognized
top-level JSON final string; full validation remains outside this projector.

- [ ] Write framing tests for every-byte UTF-8 splits, CRLF, blank/comment
  frames, multiline SSE data, NDJSON records, invalid UTF-8 and missing terminal
  frames. Assert 64 KiB is accepted and 64 KiB+1 fails before buffer growth.
- [ ] Write assembly tests for index-interleaved arguments/IDs/names, missing
  IDs, duplicate IDs, conflicting metadata, invalid types/indices and all exact
  byte/call/name limits. Assert premature EOF, length/content_filter/error and
  DONE without a valid terminal reason cannot finish successfully.
- [ ] Test native text followed by a tool call, reasoning-only frames, usage-only
  frames, and JSON final escape/surrogate boundaries. Tool arguments and action
  envelopes must never appear among emitted answer fragments. A trailing
  contradictory JSON envelope fails full validation despite provisional text.
- [ ] Run both test files and record failures; implement constants, incremental
  framing/decoding, bounded per-index assembly and final-string projection.
  No HTTP, RunStore or tool dispatch belongs in this module.
- [ ] Run both targets; confirm exact boundary assertions and terminal behavior.

## Task 3: Compatible/NVIDIA Streaming Transport And Narrow Fallback

**Files:** Modify `backend/core/providers.py`; create
`tests/test_streaming_providers.py` and mock fixtures in that test module.

**Interfaces:** Add optional `observer=None, streaming=False,
allow_reasoning=False` parameters to `ProviderAdapter.complete` and compatible
implementations without changing existing positional arguments.
Define `AttemptObserver` in `streaming.py` with awaited
`begin(model_id: str, streaming: bool) -> str`,
`emit(attempt_id: str, kind: str, payload: dict) -> None` and
`abort(attempt_id: str, reason: str) -> None`.
The observer is supplied by RunEngine (Task 6); adapter tests use a recorder.
Extend ProviderTurn with optional usage/attempt_id fields using defaults.

- [ ] Write HTTPX AsyncByteStream fixtures exposing `aclose` observation and
  barriers before headers/deltas/EOF. Assert actual incremental events before
  request completion, closure on cancellation, and no completion on interruption.
- [ ] Add tests for malformed/error SSE, unsupported content types, persistence
  sink failure and timeout closure. Assert error bodies/headers are not logged,
  emitted or wrapped into exception text. Assert no tool execution in adapters.
- [ ] Test non-streaming capability selection and one pre-delta fallback only
  for structured rejection naming `stream` with an unsupported-option code.
  Inspect at most 64 KiB of a rejection body ephemerally; unknown/plain-text or
  generic 400/422 stays an error. 401/429/500 and midstream errors never retry as
  non-streaming success. Each HTTP attempt invokes the budget hook separately.
- [ ] Run `tests/test_streaming_providers.py` to record failures. Extract shared
  response-to-ProviderTurn validation from existing complete without changing
  JSON repair count, schema checks, original IDs or A2 multi-call rejection.
- [ ] Implement stream transport: await budget hook, begin attempt before HTTP,
  capture its ID for all callbacks, read bounded frames, redact channel fragments
  before observer delivery, coalesce up to 50 ms/2 KiB, and finalize through the
  shared validator. No fabricated replay of buffered text as live tokens.
- [ ] Propagate cancellation, use specified HTTP timeouts, bound response/client
  cleanup to two seconds, and call abort for unfinished attempts. The run-store
  commit, not the HTTP reader, owns successful model_completed publication.
- [ ] Run the new target plus `tests/test_provider_adapters.py` and
  `tests/test_probe_a2.py`; inspect no extra default request parameters or
  unverified capability changes. Old calls without observer remain compatible.

## Task 4: Ollama NDJSON Transport And Capability Gating

**Files:** Create `backend/core/ollama_adapter.py` and
`tests/test_streaming_ollama.py`; modify `backend/core/execution_model.py`
and `backend/core/capabilities.py`.

**Interfaces:** `OllamaAdapter(config_loader=load_settings, transport=None)` uses
the same complete signature, observer and ProviderTurn contract as Task 3.
It targets `/api/chat`, never a compatible SSE path by name inference.
Add `reasoning_display_allowed: bool = False` to ModelCapabilities and include
true values in evidence validation. No permission is seeded or inferred.
Add keyword-only streaming/allow_provider_reasoning/observer options to
ExecutionModel.__call__, with existing callers defaulting non-streaming.

- [ ] Write mocked NDJSON tests for content/thinking separation, done handling,
  tool objects, error records, malformed/incomplete JSON, cancellation and limits.
  Native Ollama tool records without wire IDs receive deterministic IDs from
  attempt ID and slot; compatible responses must retain their original IDs.
- [ ] Test exact-model streaming/native-tool capability gates and three-way
  reasoning gates: capability, display permission, per-run opt-in. Any missing
  gate means no reasoning in events or persisted ProviderTurn. Test old records
  load defaults and unauthorized effort parameters are never introduced.
- [ ] Run `tests/test_streaming_ollama.py` to record failures. Implement Ollama
  normalization through Task 2 and the same validation/permission-free adapter
  contract, preserving current local endpoint routing restrictions.
- [ ] Wire ExecutionModel to select the local adapter for observed durable
  turns; direct legacy chat remains on its old router. Unknown/unsupported
  streaming chooses an honest non-streaming request, not fake token replay.
  Keep explicit candidate chains and pinned native history behavior.
- [ ] Run the new target and existing provider/run tests. Inspect old OpenAI
  and Anthropic paths: retain non-streaming compatibility rather than claiming
  native Anthropic streaming or expanding scope to a second dialect.

## Task 5: Durable Attempts And Atomic Turn Commit

**Files:** Modify `backend/core/runs.py`; create
`tests/test_streaming_store.py`. No separate event database.

**Interfaces:** Add `RunStore.begin_attempt(run_id, model_id, streaming) -> str`,
`append_model_event(run_id, attempt_id, kind, payload) -> dict`,
`end_attempt(run_id, attempt_id, outcome, reason='') -> None`, and
`commit_model_turn(run_id, attempt_id, *, changes: dict) -> dict`.
Add `public_snapshot(run_id) -> dict` for sanitized read projection.
Retain update/get/events compatibility and add run_id to event envelopes.

- [ ] Write tests for UUID attempt identity, durable increasing event ids,
  delta_index order, exactly one terminal outcome, late/superseded callback
  rejection, and 20,000-event/8 MiB run limits. Test run defaults on old snapshots.
- [ ] Test atomic model completion plus pending validated action/final state:
  crash/reopen before commit cannot show completion; after commit does not need
  a model reissue or duplicate tool dispatch. Simulate cancellation just before
  commit and restart with active attempts; interrupted cannot become completed.
- [ ] Inspect SQLite directly for synthetic secrets in new events AND snapshots,
  including provider_messages, final_response, observations and approval data.
  Credential-bearing executable actions must be rejected, not silently altered.
  Test read-time sanitization of an old raw event without modifying its row.
- [ ] Run `tests/test_streaming_store.py`; implement transactional attempt state,
  counters and atomic completion using the existing BEGIN IMMEDIATE pattern.
  Enforce terminal ownership inside the transaction, not only in Python memory.
- [ ] Sanitize new persistence values and event projections through Task 1;
  preserve structured execution state that does not contain credentials. Do not
  publish full raw model history in checkpoint payloads. Refresh known-secret
  policy at persistence/public delivery boundaries without logging it.
- [ ] Run the target and existing `tests/test_runs.py`; inspect migration is
  additive and does not rewrite/delete historical user records.

## Task 6: RunEngine Integration, Budgets And Interruption Boundaries

**Files:** Modify `backend/core/runs.py` and
`backend/core/execution_model.py`; create `tests/test_streaming_runs.py`.
Modify router.py/healing.py only if needed for backward-compatible option
forwarding; do not reroute legacy chat or replace its orchestration.

**Interfaces:** RunStore.create gains `streaming=True` and
`allow_provider_reasoning=False` with backward-compatible saved-run defaults.
RunEngine supplies one per-run AttemptObserver whose methods delegate Task 5;
emit captures immutable attempt_id rather than reading a mutable current ID.
Existing model mocks lacking supports_turns receive no new required arguments.

- [ ] Write tests for real streamed model -> validated read -> approval-gated
  write -> next model turn, using temporary files. Assert tool_requested,
  tool_started/completed/failed, approval_required and run status come from real
  engine transitions with no duplicate alias events or repeated tool execution.
- [ ] Add cancellation barriers before headers, midstream, after assembly and
  at tool dispatch. Assert response closed, no interrupted model_completed,
  no new dispatch after cancellation and uncertain writes BLOCKED for inspection.
- [ ] Test retry/fallback attempt IDs, per-request model budgets, max_seconds,
  stream-count/byte exhaustion, persistence failure during HTTP and late callback
  injection. No recovery loop may relabel an aborted attempt as successful.
- [ ] Test JSON final projection, native text preceding tools and repeated
  multi-call feedback: provisional text is never final_response before commit;
  a tool turn cannot bypass approval; all batch IDs retain explicit errors.
- [ ] Run `tests/test_streaming_runs.py` to record failures. Pass observer/options
  only through the existing structured path, finalize validated turns atomically
  via Task 5, then execute pending actions through the same _execute method.
- [ ] Ensure pause/cancel awaits actual model task cleanup and preserves current
  uncertain-tool semantics. Close active attempts on timeout, protocol failure,
  rate limit, permission denial, restart and normal completion exactly once.
- [ ] Run the target and existing run/provider/disclosure regressions. Confirm
  local_only, cloud authorization and exact-action approval checks are unchanged.

## Task 7: Bounded SSE Delivery And Replay Projection

**Files:** Modify `backend/api/run_routes.py` and `backend/core/runs.py`;
create `tests/test_streaming_routes.py`. No frontend panel implementation.

**Interfaces:** RunRequest gains streaming/allow_provider_reasoning with Task 6
defaults. `RunStore.event_page(run_id, after=0, *, limit=128,
max_bytes=262144) -> list[dict]` is a sanitized bounded projection. Preserve
existing events(after) API and use event_page for SSE. A focused
`RunEventResponse(StreamingResponse)` applies a 10-second ASGI send timeout.

- [ ] Write route tests for Last-Event-ID/query cursors, run_id envelopes,
  stable sequence/delta indices, replay pagination, duplicate cursor requests,
  multiple attempts, terminal drain and restart/reconnect without provider calls.
- [ ] Test a disconnected subscriber and an ASGI send blocked beyond timeout;
  producer continues within budgets without a per-client queue. Confirm stopping
  the subscriber cannot cancel the durable run or start a duplicate action.
- [ ] Test <=128 records/256 KiB per page including framing. For an oversized
  historical event, return a bounded sanitized summary with the SAME event id,
  type/timestamp and payload_truncated=true; never silently skip its cursor or
  claim its full original payload was delivered. Never truncate new token text
  silently: Task 5 already enforces its limits. An impossible envelope fails safe.
- [ ] Run `tests/test_streaming_routes.py`; implement sanitized create/list/read/
  events/SSE responses, explicit subscriber cleanup and no duplicate final-text
  appending. Model events identify provisional content versus committed result.
- [ ] Run the target and existing API/authentication regressions. SSE replay
  stays a read-only projection; HTTP disconnect is distinct from explicit cancel.

## Task 8: End-To-End Offline Verification And Step B Checkpoint

**Files:** Create `tests/test_streaming_integration.py`; modify
`docs/IMPLEMENTATION_PROGRESS.md`, `docs/SESSION_HANDOFF.md`, `docs/RUNNING.md`;
create `docs/architecture/SLICE_2_B.md`. Reuse `scripts/smoke_workspace.py`.

- [ ] Add a real loopback fixture testing delayed SSE/NDJSON transport, socket
  closure on cancellation, slow reader isolation, final commit and reconnect.
  Keep mocked unit tests too: a transport fixture alone does not prove real HTTP
  cancellation. Deny outbound provider destinations in every fixture.
- [ ] Run the integration target and all new focused targets. Resolve failing
  tests before proceeding. Use independent read-only review of cancellation,
  redaction, attempt ownership and permission paths; address verified findings.
- [ ] Run full pytest with the command above (no TEST_TARGET). Record exact
  pass/fail/skip/warning counts and duration, not expected totals. Regressions or
  uncompleted acceptance checks must be reported, never hidden by deselection.
- [ ] Run `python -m compileall -q` on changed Python modules and tests,
  `git diff --check`, then the existing `python scripts/smoke_workspace.py` in
  the existing py310 environment with temporary data and simulated local provider.
  Inspect browser results; do not claim Step C UI checks or live NVIDIA results.
- [ ] Check changed/untracked source for accidental secrets/placeholders using
  local assertions that print only counts/locations, not matched credential
  values. Confirm humanizer numstat remains its pre-existing 1 insertion and
  1 deletion, inspect scoped diffs and leave all unrelated changes untouched.
- [ ] Update checkpoint documents with exact files/results, event/capability
  contracts, cancellation/replay/redaction guarantees and limitations. Include
  non-streaming legacy paths, unverified live endpoints and unknown-secret
  redaction limits. Do not label new capabilities as live-probed.
- [ ] Stop all test-owned processes, leave existing unrelated preview servers
  untouched, and report the requested eight-item checkpoint. No commit/push,
  cloud API call, Step C or Step D. Leave no required test session running.

## Plan Review And Handoff

Self-review maps each approved spec section to Tasks 1-8: Task 1 owns secret
boundaries; Task 2 owns byte limits/channel assembly; Tasks 3-4 own real provider
transport and capability gating; Tasks 5-6 own durable execution; Task 7 owns
replay/backpressure; Task 8 owns regression evidence and checkpoint documents.
All five Review Focus conditions have explicit owning tests above.

Preferred execution method: native implementation in this session, followed by
one independent reviewer. Tasks are tightly coupled through the observer,
ProviderTurn and RunStore interfaces, so a single implementer reduces interface
drift. Subagent-driven sequential execution with per-task review is also valid.
The user must review this plan and select/confirm the execution method before
any task is started. This plan itself is not a Step B completion checkpoint.
