# Slice 2 C: Thinking And Activity Interface

## Checkpoint Scope

Step C only. Shared activity UI is integrated into Agent Workspace and Chat
using Step B's existing run API, SSE stream, durable IDs and event sequence.
No new orchestration, provider request path, permissions or backend settings.
No full redesign, artifact workspace, Hermes porting or Step D work. No cloud
requests, commits, pushes, publication or user-data deletion.

## Working Experience

The collapsible Execution summary shows actual run/model/tool state, live
provisional answer text, exact model/provider identity, routing policy, observed
attempt changes, reported token usage, checkpoint counts and verification.
Tool rows show real start timestamps, durations computed from completed event
timestamps, verified/failed outcomes, expandable redacted arguments and bounded
result previews. Activity timeline and detailed diagnostic events expose model
requests, retries, interruptions, provider backoff and permission requests.
No duration or token counts are estimated when absent.

Off hides activity detail but retains final response, mandatory approvals,
errors and critical controls. Compact shows minimal status/live output/recent
tool progress. Standard shows the tool timeline and expandable lifecycle
summary. Verbose adds bounded diagnostic events. The preference is stored as
privateAgent.activity.mode, independent of global model configuration.

Pause, Resume and Interrupt call the existing backend control endpoints.
Unsupported operations are hidden; resume is constrained by state, in-flight
uncertainty, provider deadline and remaining budgets. Approval uses the exact
pending action ID. Copy diagnostics uses a bounded sanitized projection that
omits private conversation history, answer deltas and provider reasoning.
Expansion state is persisted; reasoning visibility is not, and defaults off.

## Chat Compatibility

Run task in Chat opens the existing run form for explicit goal/model/privacy
review. Starting from there returns to Chat with a durable task monitor.
Open in chat on an existing workspace run attaches that same run, not a new
execution. The last selected task ID is restored on reload by replaying events.
Only the ID/preferences are stored in the browser, not activity contents.

The monitor is outside #messages, so legacy history/conversation serialization
cannot accidentally include diagnostics, tool output or provider reasoning.
The composer remains usable while tasks execute. Legacy Chat/Agent messages
keep their original /api/chat path; detailed durable telemetry is available
for run-backed tasks, not reconstructed for uninstrumented legacy requests.

Legacy draft fields and embedded think blocks are no longer automatically
shown as a thinking/process log on new responses. Final answers and existing
request paths are preserved. Stored historical conversations are not rewritten
or deleted. Do not claim old archived HTML records were retroactively cleaned.

## Reasoning Rules

Allow provider reasoning is an explicit per-task checkbox, disabled unless the
exact model record has evidence-backed provider_reasoning=supported AND
reasoning_display_allowed=true. Step B still enforces those gates at transport.
The panel additionally requires per-run opt-in and that same exact-model
metadata before it offers the Provider reasoning visibility checkbox.

The visibility checkbox defaults off for each new view and hides reasoning
from the DOM when off. Only actual model_reasoning_delta text is shown, under
the Provider reasoning label. It is never generated from the final answer,
raw action JSON, tool arguments or a simulated timer. Unauthorized reasoning
is not retained in the client projection. Otherwise the view is Execution
summary, based on observable events.

No effort selector is shown, even if a record claims reasoning_effort support:
Step B has no implemented effort-setting wire contract. This is deliberate
capability/backend gating, not an inert control. Native Anthropic and legacy
non-streaming limitations from B are unchanged. No live NVIDIA/Ollama reasoning
verification was performed or claimed.

## Replay And Resource Handling

activity-state.js is a pure reducer. It validates run IDs and monotonic event
IDs, groups attempt text by attempt_id, orders delta_index across channels,
rejects duplicates and prevents interrupted/tool attempts becoming final text.
An older snapshot cannot reverse a newer live state/control transition.
Historical events may rebuild buffers without rolling snapshot state backward.
Committed final_response replaces provisional text; it is never appended twice.

activity.js shares one SSE feed across views of the same run. It waits for the
existing same-origin session bootstrap and reconnects using the durable cursor.
Terminal runs stop reconnecting. Recoverable paused/blocked/approval/backoff
states use non-overlapping 1.5-second snapshot checks, with a refresh at the
recorded backoff deadline. Resumes/approvals from another tab are discovered
without changing display mode or reopening the panel. Subscriber disposal
closes requests, timers and SSE; it never cancels the durable producer itself.

Client retention is bounded: 200 diagnostic events, 200 tools, 30 attempt
projections, 256 out-of-order delta slots per attempt and 262,144 retained text
characters. Preview values/arrays/depth are bounded before rendering. New DOM
updates are animation-frame batched; tool details remain mounted while status
changes. Full durable history remains server-side. Truncation is labeled.

## Security And Presentation

All new model/event/tool text is inserted with textContent, not innerHTML.
Step B remains the credential-redaction boundary; client masking adds a
conservative defense for recognizable patterns/sensitive keys. Diagnostics do
not include reasoning regardless of display preference. Unknown-secret
detection remains best-effort, not universal data-loss prevention.

Obsidian Atelier unframed surfaces, champagne interactive accents, separate
semantic status colors, accessible controls, reduced-motion support and
real-active-state animation are scoped to the new panel. On narrow
Chat viewports, existing navigation/details collapse and the toolbar wraps;
the activity host stays within the available width and above the composer.
Light/dark panel contrast is explicitly defined. Existing application-wide
styling inconsistencies are left for milestone E, not silently redesigned here.

## Verification

Fresh baseline: 149 passed, 1 skipped, 5 existing warnings in 36.03s.
Full Step C suite: 151 passed, 1 skipped, 5 existing warnings in 46.75s.
The single skip is Windows symlink creation unavailable. The full suite includes
both new pytest wrappers: the Node reducer contract and isolated browser run.
Node contract: 11 tests passed. JavaScript syntax checks passed for activity,
reducer, workspace and app modules. No new dependencies.

Browser verification uses real app/backend/RunStore with temporary state and
an explicitly synthetic loopback Ollama wire fixture, not live model output.
Checked live answer and separately returned reasoning, default-off visibility,
pause/resume/interrupt, expired backoff, external-tab resume, mandatory approval
in Off, verified write, diagnostics, reload restoration, keyboard expansion,
XSS payload rendering, bounded million-character tool output and legacy chat.
Desktop 1440x1000 and mobile 390x844, dark/light screenshots inspected. No JS
errors or unexpected external browser requests. The original workspace smoke
is run separately for read/approval/write/reload compatibility.

Reviewer findings were reproduced then fixed: stale live-state overwrite by a
delayed snapshot, missing backoff-expiry refresh and stale recoverable views
after external controls. Initial browser testing also caught a test locator
invalidated by its own aria-label change, and the mobile host clipping issue;
both corrected without weakening the app CSP. No unresolved review findings.

Graph coverage remains stale/untracked for new UI files and partial for HTML;
direct source and executable tests supplied evidence. Remaining limits: live
providers and production load unverified, bounded previews may omit older
detail, uninstrumented legacy requests cannot provide durable tool telemetry,
and reasoning effort remains unsupported by the backend.

## Files And Next Gate

New: frontend/activity-state.js, frontend/activity.js, frontend/activity.css,
frontend/atelier-tokens.css;
tests/activity-state.test.cjs, tests/test_activity_frontend.py,
tests/test_activity_browser.py; scripts/smoke_activity.py; this checkpoint and
the concise Step C plan.
Modified: frontend/workspace.js, frontend/index.html, frontend/sw.js,
frontend/app.js (legacy draft display only), progress/handoff/running docs.
Backend execution/provider modules are unchanged by Step C.

Final checks: original workspace browser smoke passed; JS syntax, Python
compileall and git diff --check passed (pre-existing LF/CRLF notices only).
Credential-shaped literal scan in the new C paths: zero. Humanizer remains
the original 1 insertion/1 deletion. Isolated loopback preview at
http://127.0.0.1:8004/ uses temporary empty data/workspace, not real user records;
PID16308. No provider requests were made by preview verification.

Stop for approval. E design-system improvements and F artifacts remain future
milestones. Step D has been removed from the required sequence by the latest
roadmap direction; do not build its benchmark suite or select an evaluation
model. See STEP_C_ATELIER_CHECKPOINT.md for the supplementary theme verification.
