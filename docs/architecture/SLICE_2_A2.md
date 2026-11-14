# Slice 2 A2: Offline Adapter And Capability Probe

## Checkpoint

Offline A2 is implemented. Live validation remains deferred under the latest
user instruction. No NVIDIA listing was fetched; no small candidates verified;
no evaluation model selected. Live requests consumed: 0/20. Do not start B/C/D.

## Adapter And Dispatch

OpenAICompatibleAdapter shares transport, native/JSON validation and protocol
feedback with NvidiaAdapter. ExecutionModel registers nvidia and custom; legacy
OpenAI/Anthropic/Ollama still use their existing HealingModule path. All actions
enter the same typed ToolRegistry and durable RunEngine. No second executor.

Native tools require evidence-backed native_tool_calling support for the exact
provider/model record. Unknown models receive the existing JSON action contract,
with one budgeted repair. No unsupported sampling/reasoning/format parameters
are guessed. Custom endpoints require HTTPS, or explicit loopback HTTP; URL
credentials/query/fragment are rejected. Environment keys take precedence over
protected settings. Configured custom credential destinations need exact trust;
explicit constructor/CLI destinations constitute explicit destination selection.
Redirects and environment proxies are disabled.

### Multiple Calls: Exact Current Behavior

For a valid native response containing more than one call, execute NONE. Preserve
the assistant declaration and each original call ID. Emit a tool error result
for EVERY ID, with MULTIPLE_TOOL_CALLS_NOT_SUPPORTED, received_count and an
instruction to submit one call. Persist all feedback and enter recovery. The
next authorized, budgeted model request sends the complete batch feedback.
History trimming retains the entire assistant/tool-result group, even beyond
its normal eight-message window. It never silently selects the first call.

One automatic protocol-rejection retry is allowed per run. A repeated batch
blocks with its complete feedback checkpointed. Cancellation or exhausted
budget can stop before delivery; checkpointed feedback is not claimed delivered.
Malformed/unidentifiable calls fail closed locally without tool execution.
No sequential multi-call dispatch is implemented or implied by probe support.
Model-only feedback does not count as observed private workspace data; actual
workspace tool attempts still enforce the separate disclosure authorization.

## Probe Evidence

Explicit CLI only: scripts/probe_models.py. --allow-network is mandatory.
Listing uses GET /models and returns actual IDs without inferring capabilities.
Each explicit model uses up to four synthetic requests: native call, synthetic
tool-result roundtrip if calls exist, multiple-call prompt and SSE text check.
No workspace tool executes; probe_echo only echoes probe-a/probe-b tokens.

RequestBudget atomically charges a persistent SQLite counter before attempts.
Listing, failed requests and partial probes count. Across invocations the cap
is 20 and cannot be increased by reopening the counter. The CLI accepts at most
three model selections per invocation. No retry or quota-bypassing fallback.

Registry evidence records check, outcome, timestamp, observed_call_count,
HTTP status and cumulative requests consumed within that model probe. Raw
multiple-call counts survive malformed arguments as error evidence. The
multiple_tool_calls_observed flag describes whether any stored probe observed
multiple calls; a later no-call response cannot erase a prior positive.
multiple_tool_calling becomes supported only after a valid multi-call response
with both requested tokens. No observation remains unknown, not unsupported.
Truncated/filtered responses cannot establish native/roundtrip support, and
truncated SSE completion cannot establish streaming support.

Failures retain partial per-check evidence and stop that invocation. The label
verification_status=probed does NOT assert all capabilities passed; consult
each check. Old positive evidence remains timestamped, not a freshness guarantee.
The SSE checker is a capability probe only, not runtime streaming (Step B).

## Credentials And Fault Tests

NVIDIA CLI provenance is captured from inherited NVIDIA_API_KEY before backend
imports can load legacy dotenv configuration. Live provenance was not tested.
Runtime environment-first/protected-settings fallback is unchanged. The pasted
chat credential is not reused, written to source, or included in this report.

Mocked HTTP 401, 429 and 500 bodies contain a synthetic credential sentinel.
Tests assert it is absent from captured logs/stdout/stderr and durable UI-facing
run snapshots/events. Provider failures retain safe type/status information,
not body/headers/exception text. Rate limits preserve Retry-After and stop.
This is offline fault-path evidence, not a claim about real provider output.

## Verification

Full suite: 114 passed, 1 skipped, 5 existing deprecation warnings in 25.19s.
Command: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q, using the
existing py310 environment. The skip is Windows symlink creation unavailable.
Compilation of all changed A2 Python modules passed. git diff --check passed
(existing LF/CRLF conversion notices only). Legacy mocked provider regressions
were included. No real provider inference was used by these tests.
Offline Playwright smoke passed: actual app, simulated loopback provider, real
temporary-file read, durable write approval, verified write and reload recovery.
Desktop/mobile screenshot checks passed; no external browser requests or
JavaScript errors. It does not verify NVIDIA connectivity or live model quality.

Reviewer findings were reproduced with failing regression tests, then fixed:
batch history splitting, erased historical multiple-call observation, incomplete
native/roundtrip evidence, and incomplete SSE falsely accepted via DONE marker.
Graph coverage generation 2026-10-31T15:47:32Z reports new modules not_tracked;
exact source reads and executable tests supplied the verification evidence.

No dependency additions, commits, pushes, publication or deletion of user data.
Existing unrelated humanizer changes are preserved. Remaining risks: live
endpoint/authentication/model differences, timestamped capabilities becoming
stale, malformed provider responses failing closed, and runtime streaming still
pending. No candidate-model or evaluation-model decision is requested without
an actual NVIDIA listing and live verification.
