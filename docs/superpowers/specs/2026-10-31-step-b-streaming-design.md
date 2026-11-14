# Step B: Cancellable Streaming And Durable Event Replay

Status: specification and plan approved; Step B implemented and verified offline.
See docs/architecture/SLICE_2_B.md for the checkpoint. No cloud inference was
authorized or performed. Step C and later milestones await explicit approval.

## Purpose And Scope

Make real model requests observable incrementally through Private Agent's
existing durable execution engine. Preserve typed actions, exact-action
approvals, disclosure permissions, bounded model/tool budgets and checkpoints.
Stream output, returned reasoning, tool arguments and execution status remain
four distinct kinds of data. No fabricated thinking or frontend progress.

Step B includes provider transport, assembly, redaction, lifecycle events,
cancellation, replay and offline tests. It excludes the Step C thinking panel,
display modes, reasoning-effort UI, Hermes porting and Step D evaluation.
Local-only remains the default. No commits, pushes, publication, cloud calls,
user-data deletion or changes to plugins/skills/humanizer.

## Existing State And Evidence

The preflight baseline was 114 passed, 1 skipped and 5 existing deprecation
warnings in 23.36s. The skip concerns Windows symlink creation. This is baseline
evidence, not verification of the proposed implementation.

RunEngine owns asynchronous execution and cancellation. RunStore atomically
stores snapshots and ordered events in SQLite. The run API already exposes
event pages and SSE with Last-Event-ID. ExecutionModel connects the generic
compatible/NVIDIA adapters to the same dispatcher; legacy providers use
HealingModule/ModelRouter. Native multi-call batches currently execute none and
return explicit per-ID errors, with bounded recovery. Preserve that policy.

The graph generation 2026-10-31T15:47:32Z does not track the new execution modules
and reports changed metadata for older router/healing files. Direct source
reads, rather than graph completeness assumptions, ground this design.

## Architectural Choice

Extend the existing provider-turn contract with an optional awaited event sink.
Transport-specific readers normalize streaming frames into one bounded turn
assembler. The completed result still passes existing action validation and
the same RunEngine dispatch path. The sink projects sanitized events into the
existing store; it is not another orchestration loop or execution queue.

A separate in-memory token bus would lose replay on restart. A second streaming
executor would duplicate authorization and dispatch ownership. Neither is used.
Existing callers without the optional sink retain non-streaming behavior.

Planned ownership:
- providers.py: compatible/NVIDIA request construction and shared validation.
- A focused streaming module: bounded framing, assembly and channel handling.
- A focused redaction module: cross-chunk and structured-payload redaction.
- execution_model.py: capability gating, explicit candidates and budget hooks.
- runs.py: attempt ownership, lifecycle, persistence and dispatch boundaries.
- run_routes.py: additive request options and backward-compatible SSE replay.
- router.py/healing.py: only compatibility wiring needed for streaming routes.
- Tests and checkpoint documentation; no Step C frontend implementation.

## Request And Provider Compatibility

Add a per-run streaming preference, default enabled, with old saved runs using
compatible defaults. Actual streaming requires supported capability evidence
for the exact provider/model; unknown or unsupported records use non-streaming.
Never seed fictional NVIDIA model capabilities or probe a cloud endpoint here.

Implement Ollama's /api/chat NDJSON and compatible /chat/completions SSE. Local
Ollama support is transport support, not proof that an arbitrary model supports
native tools. Use the capability record to choose native versus JSON actions.
Respect existing endpoint, credential-destination and local-only restrictions.
Do not let a provider identifier or model-family name change the destination.

Existing OpenAI-compatible OpenAI routes may reuse the compatible reader where
credential and endpoint policies match. Preserve native Anthropic and legacy
chat/agent non-streaming paths unless a narrowly scoped adapter is practical;
do not claim native Anthropic streaming without implementation and tests.

Unknown/unsupported streaming goes directly to non-streaming, without a failed
stream request. A recognized rejection of the stream option may permit one
budgeted non-streaming retry before any visible delta or tool dispatch. Generic
400/422, authentication failure, 429, server error, malformed frames, midstream
failure or an interrupted stream never silently become fallback success.
Each actual provider attempt is charged through the existing before_attempt
hook. Rate limits stop and honor backoff; fallback cannot evade quotas.

## Framing, Assembly And Output Semantics

Readers handle arbitrary byte boundaries, UTF-8 boundaries, CRLF, SSE comments,
multi-line data fields, usage-only frames and provider completion markers.
Use incremental decoding and bounded frame buffers, not unbounded aiter_lines.
Do not infer successful completion from EOF or [DONE] alone: require a valid
provider terminal reason; reject length/content_filter/error and incomplete
tool calls. Ollama requires its explicit done record and valid final assembly.

Assemble compatible tool calls by stable index, preserving original IDs and
names. Reject conflicting identifiers, invalid indices, malformed JSON and
unsupported shapes. Emit no tool argument delta as answer text. Dispatch only
after terminal completion, complete JSON parsing, schema validation and normal
authorization. A multiple-call turn keeps A2's all-rejected feedback policy.

Native content may be emitted as provisional model_token events. Content can
precede a later tool call, so model_completed classifies the attempt as answer
or tool; provisional content is never itself a final response or execution
instruction. A failed/interrupted attempt remains explicitly incomplete.

For JSON-action fallback, suppress action-envelope bytes. Incremental answer
publication is allowed only from a safely recognized top-level final string,
with correct JSON escape handling. Unknown/ambiguous envelopes remain buffered;
tool/action arguments never enter the answer channel. Full action validation
still gates completion. An invalid trailing envelope fails the provisional
attempt; it must not commit a final answer or dispatch a tool. Buffered output
must not be presented as simulated token-by-token live output after completion.

Finite initial limits, enforced by byte counts before concatenation:
- 64 KiB per incoming frame, including an unterminated frame.
- 1 MiB cumulative decoded response per attempt across all channels.
- 128 KiB total assembled tool arguments per attempt and 32 call slots.
- 200 characters per call ID and 256 per function name; unique valid IDs.
- 2 KiB maximum text per persisted delta; coalesce small deltas for up to 50 ms
  when data arrives, flushing at terminal completion without waiting for more.
- 20,000 new streaming events or 8 MiB streaming payload per run, whichever
  comes first. Exhaustion stops the attempt safely; never silently discard.

Limits are code constants and boundary-tested. They do not remove the existing
max_seconds, model-call or tool-call limits. No unbounded inter-task queue.
Backpressure from awaited local persistence pauses network consumption.

## Event Contract And Attempt Identity

Preserve existing underscore event names and the single durable event table.
Map the requested dot names to run_status, model_started, model_token,
model_reasoning_delta, model_completed, tool_requested, tool_started,
tool_completed, tool_failed, approval_required, checkpoint_saved, run_completed
and run_failed. Reuse existing matching types rather than emitting aliases.
Add model_failed/model_interrupted to make non-success terminal outcomes clear.
Provider-specific failure types may remain, with attempt terminalization too.

Every returned event has run_id, id, type, created_at and payload. The existing
SQLite AUTOINCREMENT id is the monotonic sequence/replay cursor: increasing,
not necessarily contiguous per run. No second sequence allocator. Add fields
without removing existing keys. Model events carry a persisted UUID attempt_id;
each emitted delta has a monotonically increasing attempt-local delta_index.
Provider/model and channel are explicit. Usage remains absent/null if absent.

Persist attempt start before sending HTTP. Register callbacks against that
attempt; reject emissions after it is terminal or superseded. Successful
completion is recorded once, after complete assembly and validation. Store the
validated turn and its next pending action/final result atomically with the
completion checkpoint so a crash cannot require re-dispatching a committed
turn. No later failure can turn an interrupted attempt into completed.

Replay is read-only: it cannot invoke a model or tool. Clients consume events
after their durable cursor and deduplicate by event id; delta_index provides
attempt-local validation. Final response replaces the provisional projection,
not appends to it. Interrupted/retried attempts are separate projections.
Reconnect does not resend prompts or automatically resume execution.
On restart, unfinished attempts become interrupted; existing uncertain-tool
recovery still blocks for inspection. Existing completed tool milestones and
approval identities remain authoritative; model streaming cannot replay them.

## Cancellation, Timeouts And Slow Clients

Use async HTTP streaming contexts owned by the existing model task. Cancellation
must propagate CancelledError through reader, assembler and ExecutionModel,
close the actual response/client and unwind RunEngine. Do not use an abandoned
background HTTP worker. Cleanup is bounded to two seconds and cannot record
success. Tests must observe response closure, not just a changed run state.

Use finite connect/read/write/pool timeouts (10/30/10/10 seconds), plus the
existing outer min(remaining run budget, 90 seconds) model-attempt deadline.
Heartbeats do not bypass the absolute attempt deadline. Invalid frames, size
limits and premature EOF stop safely with generic protocol errors.

Before dispatch, cancellation prevents tool execution. At a running tool,
preserve existing cancellation semantics and mark uncertain side effects
BLOCKED for inspection; do not claim OS-level rollback or exactly-once external
side effects after a process crash. No new dispatch after cancellation.

Browser disconnection only detaches the SSE subscriber. Durable execution may
continue within its budgets; reconnection reads persisted events. Explicit
pause/cancel terminates the producer. SSE serves bounded pages (at most 128
records and 256 KiB), has no per-client producer queue, checks disconnects and
uses finite send/idle handling. A slow client cannot hold provider execution
or create unbounded memory. Replay preserves earlier events without appending
duplicate state to a run. Retain current API authentication and request guards.

## Reasoning And Security

Answer, reasoning and tool argument assembly use separate buffers. Recognize
only documented string fields actually present on supported routes (for
example reasoning_content/reasoning or Ollama thinking). Do not extract hidden
reasoning from answer text, fabricate it or publish opaque reasoning carriers.

Reasoning publication requires all three: provider_reasoning=supported with
evidence, explicit documented permission to display for that route/model, and
an opt-in per-run visibility flag defaulting false. Add a conservative
reasoning_display_allowed record field default false; it is not inferred by
the existing probe. Drop unauthorized reasoning before events or snapshots;
never inject it into action arguments or generic conversation feedback.
Step B adds transport/policy only, not a selector or panel.

Redact before the first persistence or delivery boundary, not just in the UI.
Use known configured provider credentials plus conservative credential patterns
and sensitive-key masking. Never enumerate or print unrelated environment
secrets. Cross-chunk redactors retain possible credential prefixes and unsafe
lexical fragments across deltas; flush cannot release an incomplete secret.
Bound retained state (16 KiB maximum known credential length; refuse unsafe
stream publication above it, and suppress overlong credential-like fragments).
Keep answer and reasoning redaction states separate. Do not rely on regex
matching isolated deltas. Provider error bodies and headers are not retained.

Sanitize event projections recursively, including existing checkpoint events
that currently copy provider_messages or raw tool observations. Do not copy
whole private model history into a token event. Final responses and public
snapshots use the same policy. Credential-bearing model text must not enter
durable snapshots unsanitized. Reject credential-bearing executable actions
before persistence/dispatch instead of silently modifying their arguments.
Do not rewrite or delete historical user records; this boundary applies to
new records, and read projections sanitize old records when delivered.
Pattern redaction is best-effort for unknown secrets, not a universal detector.

## Acceptance And Verification

Use synthetic prompts, mock transports, temporary stores/workspaces and an
isolated loopback HTTP fixture. No external provider requests or dependencies
are required to validate this step. Tests must include:
- Ordered text deltas, split UTF-8/SSE/NDJSON frames and terminal markers.
- Fragmented/index-interleaved tool assembly, original IDs, malformed/conflicting
  fragments, bounds, premature EOF and no dispatch before validation.
- JSON final-string escapes and partial envelopes; action JSON never published.
- Cancellation before headers/midstream, observed HTTP closure, no successful
  terminal event and no tool dispatch after interrupt.
- Slow/stalled providers, oversized lines, cancellation during backpressure,
  client disconnect, bounded pagination and slow subscriber isolation.
- Same-run reconnect, cursor reuse, event id monotonicity, multiple attempts,
  restart recovery, incomplete projections and no duplicate tool execution.
- Non-streaming capability fallback, narrowly recognized stream rejection,
  ordinary 400/401/422/429/500 and midstream error paths without false success.
- Reasoning/content/arguments separation and each missing authorization gate.
- Credentials split at every possible boundary in answer/reasoning/error/tool
  data, inspected in SQLite snapshots/events, API replay and captured logs.
- Existing permissions, exact-action approvals, model/tool budgets, disclosure
  gating, multi-call rejection and legacy chat/provider regressions.

Run focused red/green tests, full pytest, compile checks, diff checks and the
existing isolated browser smoke. Record exact results, skipped checks and
untested real-provider behavior. Update IMPLEMENTATION_PROGRESS.md,
SESSION_HANDOFF.md and RUNNING.md with the Step B checkpoint, then stop.
No Step B completion claim until verification; no Step C or D work.

## Official Reference Study

References inform callback separation, not branding or wholesale code reuse:
- https://github.com/NousResearch/hermes-agent
- https://hermes-agent.nousresearch.com/docs/user-guide/configuration/
- https://hermes-agent.nousresearch.com/docs/developer-guide/agent-loop/
- https://hermes-agent.nousresearch.com/docs/user-guide/cli/
- https://github.com/NousResearch/hermes-agent/blob/main/agent/agent_init_params.py
- https://github.com/NousResearch/hermes-agent/blob/main/agent/turn_api_call.py
- https://github.com/NousResearch/hermes-agent/blob/main/agent/chat_completion_helpers.py
- https://github.com/NousResearch/hermes-agent/blob/main/agent/tool_executor.py

Hermes separates stream, reasoning, tool-progress and status callbacks, and
normalizes provider turns before execution. Private Agent retains its own
async cancellation, stricter evidence gates, quota behavior and dispatcher.
Reasoning effort and verbosity controls remain Step C decisions, not Step B
parameters inferred from Hermes model-family defaults.
