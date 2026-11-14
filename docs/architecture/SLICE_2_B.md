# Slice 2 B: Real Streaming Engine

## Scope

Step B only, implemented in the existing execution engine. No thinking panel,
UI redesign or artifact workspace. The two supplied screenshots remain future
milestone references. No cloud requests, model selection, commits or publishing.
Local-only remains the default. Existing settings and unrelated edits preserved.

## Implementation

Compatible/NVIDIA SSE and Ollama NDJSON use cancellable HTTPX streams with
bounded byte framing and turn assembly. Completed turns pass the existing
typed action validation and RunEngine dispatcher. No partial tool executes.
A2's multiple-call policy remains: reject the whole batch, execute none and
queue an explicit tool error for every original call ID.

Transport/parser/redaction modules are focused helpers, not another agent loop:
- stream_redaction.py: known-credential and pattern redaction, cross-chunk cuts.
- streaming.py: SSE/NDJSON framing, channel separation, final-string projection.
- stream_transport.py: HTTP lifetime, safe channel publication and completion.
- ollama_adapter.py: local Ollama wire normalization into shared validation.

providers.py adds optional observer/streaming arguments while preserving old
call signatures. execution_model.py applies exact-model capability gates and
retains legacy chat/OpenAI/Anthropic paths. capabilities.py adds a conservative
reasoning_display_allowed flag, default false and requiring evidence if true.
runs.py owns all attempt state, budget accounting, event persistence and
atomic completion. run_routes.py supplies additive options and bounded replay.

## Configuration And Compatibility

The run API accepts streaming=true (default) and allow_provider_reasoning=false
(default). Actual streaming additionally requires streaming=supported with
supporting evidence in the exact provider/model capability record. Unknown or
unsupported streaming uses the existing non-streaming path. No model records
were seeded as live-verified, and no automatic probe was added.

Ollama's durable streaming path uses /api/chat at a validated loopback base.
Unknown-capability Ollama and direct legacy chat retain the old router. Native
Ollama calls without a wire ID receive attempt/slot-derived IDs. Compatible
tool IDs are preserved. OpenAI-compatible custom endpoints use their existing
explicit destination/credential trust rules. No native Anthropic streaming
claim is made: its existing non-streaming behavior is preserved.

Only a bounded structured error explicitly naming stream with code
unsupported_parameter/unsupported_value permits one budgeted pre-delta
non-streaming retry. Ordinary stream HTTP failures, malformed frames,
midstream failures and cancellation cannot become fallback success. 429 stops
with existing provider backoff. Legacy non-streaming explicit candidate chains
remain compatible. Every attempted request uses the existing budget hook.

## Events And Replay

Existing underscore names and the same RunStore event table are retained.
Events now include run_id, id (the global monotonic SQLite replay sequence),
type, created_at and payload. Sequences may have gaps for a particular run.
Model events include stable attempt_id, exact model and explicit provider;
deltas also carry attempt-local delta_index, channel, text and provisional=true.

Types include run_status, model_started, model_token, model_reasoning_delta,
model_completed, model_failed, model_interrupted, tool_requested, tool_started,
tool_completed, tool_failed, approval_required, checkpoint_saved, run_completed
and run_failed, alongside existing specialized events.

An attempt begins durably before HTTP. Its terminal ownership is checked inside
SQLite transactions. Completion and the validated next action/final state
commit atomically. Late deltas/duplicate completion are rejected. Read actions
are checkpointed as approved internal pending actions before dispatch; writes
still require their exact user approval. Restart interrupts active attempts and
retains existing uncertain-tool inspection rules. No exactly-once external
side-effect guarantee is claimed after a process crash.

SSE Last-Event-ID/query cursors replay stored events only; replay cannot invoke
a provider or tool. Consumers deduplicate by event id and group by attempt_id;
the committed final response replaces provisional text, never appends to it.
Step C will implement the richer client projection; the current UI is unchanged.
Oversized historical event payloads receive an explicit payload_truncated
summary with the same cursor, not silent skipping or historical-row mutation.

## Safety Limits

- Frames: 64 KiB; cumulative response: 1 MiB per attempt.
- Tool arguments: 128 KiB total; 32 slots; IDs 200/name 256 characters.
- Persisted text deltas: at most 2 KiB, with up to 50 ms coalescing while data
  arrives. A bounded redaction lookbehind can delay short text until completion.
- Run stream budget: 20,000 records/8 MiB, reserving lifecycle record/byte space
  when each attempt begins so exhausting deltas cannot hide termination.
- SSE pages: at most 128 records/256 KiB; send timeout 10 seconds.
- Connect/read/write/pool: 10/30/10/10 seconds; outer model deadline remains
  min(remaining run budget, 90 seconds). Cleanup has two one-second close bounds.

No unbounded subscriber queue. A slow subscriber times out independently;
browser disconnect detaches observation, not the durable run. Explicit pause/
cancel cancels the actual async provider task and closes its response/client.
Interrupted attempts cannot emit model_completed. Existing uncertain tool
side effects remain BLOCKED for inspection rather than claimed rolled back.

Reasoning is a separate returned field, not reconstructed from answers. It is
published only with supported capability, explicit display permission and
per-run opt-in. Unauthorized reasoning is dropped before durable publication.
Tool/action JSON never enters the answer channel. JSON fallback can expose a
recognized final string provisionally, but full validation gates commitment.

Known credentials and recognizable secret patterns are redacted before streamed
delivery, events, new snapshots and public reads. Possible prefixes survive
chunk boundaries; repeated secrets crossing publication cuts are covered.
Credential-bearing executable actions are rejected, not silently rewritten.
Provider error bodies/headers do not enter errors or diagnostics. Old records
are redacted on delivery, not rewritten. Unknown-secret detection remains
best-effort; this is not a universal data-loss prevention system.

## Verification

Fresh unchanged baseline: 114 passed, 1 skipped, 5 warnings in 24.46s.
Final full suite: 149 passed, 1 skipped, 5 existing warnings in 33.09s.
The skip remains Windows symlink creation unavailable. Compileall passed;
git diff --check passed with pre-existing LF/CRLF notices. The production-file
credential-literal scan found zero credential-shaped literals. No regression
failures remain in the full suite. Tests use synthetic data, not live models.
Focused red/green tests cover real and mock HTTP cancellation, EOF/error paths,
UTF-8/CRLF splits, final-string escapes, fragmented tool names/arguments,
reasoning gates, narrow fallback, caps, durable attempts, approval/resume,
replay cursors, secret rotation and repeated split-secret redaction.

Real loopback socket test proves cancellation closes the connection; replay
does not reconnect. Browser smoke passed real temporary-file read, exact-action
write approval, verified write and reload recovery. Desktop 1440x1000 and mobile
390x844 screenshots inspected; no external browser requests or JS errors.
The mobile workspace remains stacked and requires scrolling; no redesign is
claimed. Browser fixtures are simulated local inference, not model-quality tests.

Independent review findings were reproduced and fixed with regression tests:
repeated credentials across cuts, and ordinary stream errors advancing to a
fallback candidate. No unaddressed reviewer findings. Real NVIDIA/Ollama model
behavior, live credential provenance, vendor-specific quirks and production
load have not been verified. No cloud calls were authorized or performed.

## Next Gate

Stop at Step B. Wait for approval before Step C activity/thinking UI, then E
design-system improvements, then F sandboxed artifacts. Do not start Step D.
