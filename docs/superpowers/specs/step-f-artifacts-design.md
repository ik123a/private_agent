# Step F: Interactive Artifacts Design

Status: F1 complete; latest continuous-development mission authorizes F2 onward.
Routine historical approval-stop wording below is superseded by attachment483e82d6.
The capability/security ceiling remains binding; material boundary changes require
approval. F2 probe/passive foundations are in progress, not a completed runtime.
Date: 2026-11-01. E is approved. The user accepts the restricted architecture in
principle, subject to explicit capabilities, complexity evidence and staged gates.
F1 implementation is recorded in docs/architecture/STEP_F1_CHECKPOINT.md. Runtime
dependency installation remains unauthorized. F1 requires checkpoint approval before
ANY F2 work; approval of the plan does not approve execution of all five phases.
D stays removed; unrelated harness work is excluded.

F1 implementation clarification: artifact-enabled runs withhold provisional answer
and reasoning events before action classification, preventing source-bearing
prose from entering generic logs. Legacy non-artifact streaming is unchanged.
No preview runtime, guest bridge or isolation test exists in F1.

## 1. Intent, Scope And Existing Contracts

Users can create genuinely interactive dashboards, small applications, algorithm
demonstrations, charts, diagrams, prototypes and document/code previews beside
chat, then modify them without losing their identity or immutable history.
Keep vanilla HTML/CSS/JS, Obsidian Atelier, the existing runner, routing, provider
adapters, budgets, permissions, cancellation, checkpoints and streaming channels.
Never infer executable artifacts by extracting code fences or scanning prose.
No cloud inference, commits, pushes, publishing or deletion is authorized here.

Source-grounded preflight:
- backend/core/runs.py: RunStore uses DATA_DIR/runs.sqlite3, runs snapshots and
  events with globally increasing integer IDs. RunEngine owns action approval,
  tool counters and execution. Its existing artifacts list describes verified
  write_file outputs, not an interactive-artifact repository. Preserve that list.
- backend/core/tool_registry.py: strict Pydantic tool schemas; current tools are
  read_file, list_files, write_file and git_status. Non-read actions require exact
  approval. Artifact operations must extend this dispatcher, not bypass it.
- action_protocol.py and providers.py: exactly one typed tool action or final
  answer; native batches are explicitly rejected. Limits include 220,000 action
  characters, 131,072 assembled argument bytes and 65,536-byte stream frames.
  Artifacts must fit the lower applicable bound; do not increase B's limits.
- backend/api/security.py: singleton-workspace sessions, Host/Origin and fetch-site
  checks, HttpOnly SameSite Strict host cookies; optional bearer token. This is
  not a multi-user authorization system. Current X-Frame-Options DENY and main
  CSP are correct for the app, not reusable preview response headers.
- backend/core/documents.py: .md/.txt document storage; do not repurpose it to
  serve HTML or weaken its extension/path protections.
- frontend/app.js and /api/conversations: existing browser conversation IDs,
  local HTML/history and JSON synchronization. No conversation SQL foreign key
  or transactional ownership model exists today. Do not migrate old history.
- shell.js: existing detailsPanel, resize handle, stored 280-560px context width,
  overlay/mobile policy and PrivateAgentShell.setInspectorWidth. Extend this
  inspector, rather than creating another app shell.
- activity-state.js/activity.js/workspace.js: bounded B/C event projection,
  run/attempt identities, cursor deduplication and recovery. Reuse these feeds.

Graph evidence: Verify-tier discovery attempted against private_agent generation
2026-10-31T15:47:32Z. Current run/security/UI modules are untracked or changed;
the graph cannot establish their current structure. Coverage checked for the
relevant paths; direct source supplied the contracts above. No negative claim
about the whole repository rests on an empty graph search.

Preflight verification: 151 passed, 1 skipped, 5 existing warnings in 76.66s.
Skip: Windows symlink unavailable. Warnings: FastAPI lifecycle and third-party
entry-point deprecations. This is existing-suite evidence, not artifact testing.
Git status recorded a dirty worktree; humanizer remains its pre-existing 1/1 edit.

## 2. Architectural Decision And Compatibility Envelope

Recommendation: a separate, cookie-free loopback preview origin plus a confined
JavaScript VM, a narrow DOM/canvas broker, iframe sandbox and restrictive CSP.
Generated JavaScript is data evaluated inside QuickJS/WASM in a terminable worker;
it is NEVER evaluated as browser JavaScript in either the app or renderer window.
Generated HTML/CSS is parsed, checked and rebuilt by trusted rendering code.

Alternatives considered:
- Same-origin srcdoc plus allow-scripts: rejected. It unnecessarily shares the
  app's serving boundary and relies too heavily on browser isolation/policies.
- Arbitrary browser JavaScript on a different origin plus CSP: better origin
  separation, but insufficient for the requested strict no-egress guarantee.
  Navigation, URL-bearing DOM/CSS, WebRTC and browser policy support need separate
  treatment. CORS is not an outbound-request firewall, and cookie scope is not
  separated by port. Do not claim CSP or an iframe alone solves these problems.
- A complete disposable browser/OS sandbox: potential later option, but adds a
  process-distribution, networking and host-isolation subsystem beyond this
  bounded milestone. It would need separate design/approval.

The selected design supports real interactions using a documented subset of
HTML/CSS/JavaScript. It is NOT arbitrary Chrome compatibility. No React/npm
runtime, external imports, arbitrary DOM APIs or network-dependent applications.
Unsupported APIs produce an explicit compatibility error and retain source view;
never silently fall back to executing source directly in an iframe.

The user has conditionally accepted this compatibility/security tradeoff. F2 cannot
ship if the VM, broker or browser-boundary tests fail; code-only retrieval remains
available. No unconfined preview is an acceptable fallback.

### 2A. Phase-Exact Capability Contract

These are planned acceptance contracts, NOT claims of currently working features.
Capabilities are cumulative after each separately approved checkpoint. F1 is a
foundation, not an interactive-preview release. The earliest meaningful interactive
release is F2; a static screenshot cannot satisfy F2 acceptance.

- HTML: F1 stores/retrieves validated UTF-8 source and supports exact draft review
  as TEXT only. F2 renders the checked subset listed below inside the isolated
  inspector preview. F3-F5 keep the same HTML subset; no automatic compatibility
  expansion. Markdown becomes sanitized static content in that same boundary in
  F2; code remains text, never a browser script insertion.
- CSS: F1 stores source only. F2 supports grid/flex responsive UI, box layout,
  typography and colors through the explicit CSS subset below. F3-F5 inherit it.
  No remote fonts, CSS resource fetching or arbitrary stylesheet injection.
- JavaScript: none executed in F1. F2 runs ECMAScript expressions/functions and
  guest Promise jobs in QuickJS, with only the specified DOM/timer facade. It is
  not the browser window environment. F3 adds data-only chart/diagram bridge calls;
  F4 changes source via immutable saves; F5 integrates these into chat. Browser
  eval/Function never run; dynamic code inside the guest stays in that same VM
  budget and gains no host capabilities.
- Buttons/inputs/forms: F2 provides text/number/range/checkbox/radio inputs,
  textarea, select/option, labels, button controls, and local form submit/reset.
  Events are click, input, change, keydown, keyup, submit, pointerdown, pointerup
  and pointermove. Native form navigation is always cancelled by the broker;
  submit means a local guest callback only. Event payloads expose bounded scalar
  fields (type, target node ID, value/checked, key, button and local coordinates),
  not native event/DOM/window objects. Drag-and-drop files and file/password
  inputs are not supported. No permission or backend action is attached to forms.
- Dynamic DOM: F2 supports root-scoped element creation/removal, child append,
  textContent, classList, value/checked, approved attributes/styles and the finite
  query operations below. No innerHTML, insertAdjacentHTML or host-object return.
  F3 chart/diagram updates are similarly validated data operations. No complete
  DOM polyfill, arbitrary browser prototype traversal or browser layout API.
- Charts: F1/F2 have no generic Chart.js API. F2 may draw a basic interactive
  canvas visualization using allowed primitives, but that is not claimed as F3
  chart support. F3 adds bar/line/scatter charts with tooltip/legend toggles,
  selection events and validated series replacement. In a dashboard, the guest
  can call artifact.charts.create(container, config), update(chart_id, data),
  onSelect(chart_id, callback) and destroy(chart_id). All configs/data use the
  chart schema; callback references remain VM handles, never host functions.
  A standalone chart artifact exposes those trusted interactions without guest
  JavaScript. No plugins, arbitrary options/callback source, zoom/pan or live feeds.
- SVG diagrams: no arbitrary SVG rendering in F1/F2. F3 translates bounded
  nodes/edges into sanitized SVG using a trusted renderer, with selection,
  keyboard focus and trusted fit-to-view controls. Dashboard integration uses
  artifact.diagrams.create(container, graph), update(diagram_id, graph),
  onSelect(diagram_id, callback) and destroy(diagram_id), with the same graph schema.
  No raw SVG import, foreignObject, linked content or model-supplied Mermaid syntax.
  F4 permits validated graph JSON editing, not an unimplemented visual graph editor.
- Responsive layout: F2 supports flex/grid, width constraints and bounded media
  queries against the actual inspector width. F5 completes application-level
  mobile Conversation/Artifact switching and accessibility polish. Earlier preview
  fixtures must still function at small widths; F5 is not permission to ship
  overlapping or inaccessible basic F2 controls.
- Timers/animation: F2 supports setTimeout/clearTimeout, setInterval/clearInterval,
  requestAnimationFrame/cancelAnimationFrame with the runtime budgets in section 7.
  Minimum interval 16ms; pause callbacks while hidden; reduced motion disables
  autoplay but permits explicit step controls. No background execution guarantee,
  Web Animations API, CSS keyframes or unbounded animation jobs. F3-F5 do not relax
  limits. Sorting demos must offer Start/Step/Reset and genuinely update state.
  Runtime form values, filters, selection and animation state are ephemeral:
  Refresh resets them to saved source/data. They do not silently create versions,
  enter diagnostics/conversation history or grant permission to send input to a
  provider. Durable state/editing uses explicit F4 commands, not guest storage.
- Libraries/imports: F1 adds NO dependency. F2 may vendor only the reviewed engine,
  inert HTML and CSS parsers after the F2 feasibility gate. Generated .js files run
  in manifest order as scripts in one guest context; .json is explicit local data.
  ES modules (import/export/import()), CommonJS require, npm installation, CDNs,
  remote scripts and external libraries supplied by an artifact are unsupported
  throughout F1-F5. F3's trusted Chart.js/Mermaid are renderer-owned adapters, not
  arbitrary libraries available to guest JavaScript. No React/browser polyfills.
- Preview/Code/Copy/Refresh/Download: F1 provides authenticated source APIs, exact
  pending-source review and deterministic attachments, no executable preview
  toolbar. F2 provides working inspector toolbar controls for committed versions.
  Refresh restarts only the selected immutable preview. F4 adds history selection,
  source editing, Save as new version, safe diff and confirmed restore. Initial
  immutable-version storage exists in F1, but iterative-edit UI is an F4 feature.
- Chat: F1 has opt-in bound durable API tasks and existing exact-action approvals;
  no prose parsing or automatic send rerouting. F2 has an explicit open-artifact
  action for committed run results. F5 supplies artifact-task composer mode,
  durable lifecycle cards, selected-artifact follow-ups and premium mobile layout.
  Ordinary legacy text responses never become executable artifacts.

Closed F2 HTML tag set: div, span, p, h1, h2, h3, section, article, header, footer,
main, nav, aside, ul, ol, li, table, thead, tbody, tr, th, td, button, label, input,
textarea, select, option, form, fieldset, legend, canvas, pre, code, blockquote,
strong, em, br, hr and img (validated PNG/JPEG data only). No custom elements,
links, embedded documents, media tags or native HTML execution sinks. Permit
id/class/title, relevant scalar form/label/table attributes, role and bounded
aria-* text, and renderer-generated node identifiers. Do not pass arbitrary
attributes, src URLs, tabindex escape policies or event attributes to the DOM.

Closed F2 CSS property set: display, box-sizing, width, height, min-width,
max-width, min-height, max-height, margin and margin-{top,right,bottom,left},
padding and padding-{top,right,bottom,left}, gap, row-gap, column-gap, flex-direction,
flex-wrap, flex-grow, flex-shrink, flex-basis, align-items, align-self,
justify-content, grid-template-columns, grid-template-rows, grid-column, grid-row,
position (static/relative/absolute), top, right, bottom, left, overflow, overflow-x,
overflow-y, color, background-color, border, border-color, border-width,
border-style, border-radius, font-family (system stacks only), font-size,
font-weight, font-style, line-height, text-align, text-decoration, white-space,
overflow-wrap, opacity and cursor (auto/default/pointer/text only). Enumerated
values/units are schema-checked; sizing supports bounded px/rem/em/%/fr/auto and
minmax(). No raw custom properties, var(), URL/expression functions or unknown
declarations. Selectors: tags, IDs, classes, child/descendant combinations and
:hover/:focus-visible/:checked within existing complexity limits. Queries are
min/max-width, prefers-color-scheme and prefers-reduced-motion; at most one media
nesting level. Reject unsupported syntax, do not silently drop it and claim parity.

F2 DOM query contract: getElementById, querySelector and querySelectorAll accept
only an ID, class or tag selector and search the artifact root. No computed-style,
geometry, browser history, storage, messaging, service workers, arbitrary workers,
navigation, filesystem pickers, permissions prompts, network/localhost APIs,
WebRTC, WebSocket, WebTransport, WebGL/WebGPU, audio/video, clipboard, popups,
downloads or native dialogs. Guest Date/Math/JSON/arrays/strings are language
features, not access to the application. Limit every bridge input/output and
pending callback handle; wrapper/host prototypes are never guest values.

The F2 canvas facade supports getContext('2d'), fillRect, strokeRect, clearRect,
beginPath, moveTo, lineTo, closePath, arc, stroke, fill, fillText, save and restore
(state depth <=16). Allow only fillStyle/strokeStyle as validated colors,
lineWidth as a bounded number, font as a validated system-font specification,
and textAlign/textBaseline enums. Canvas size <=2048 per dimension and <=2 million
pixels; arguments/text count toward bridge/mutation budgets. No drawImage,
getImageData, toDataURL, arbitrary context method/property or native object return.
The generation context receives the current compact runtime capability profile;
unsupported-content errors identify the rejected API/property without source echo.

Intended but incompatible features get UNSUPPORTED_API or UNSUPPORTED_CONTENT,
source retention and a named compatibility explanation. A separately reviewed
solution may propose one additional broker operation, a trusted data adapter,
or a disposable browser environment with independently enforced network/resource
isolation. It requires new tests, a spec amendment and user approval; no automatic
iframe fallback or network exception. No general-purpose browser-runtime project.

### 2B. Complexity Comparison And Evidence Gate

A conventional isolated-origin iframe has excellent native DOM/CSS/library
compatibility and lower application maintenance: the browser implements its own
DOM, events, layout and timers. It still needs distinct cookie scope, strict CSP,
sandbox flags, messages, downloads and lifecycle controls. Arbitrary browser code
also brings ambient network/navigation APIs and weaker resource preemption.
Removing APIs with JS monkeypatches is not an enforceable security boundary.
For this project's explicit no-unapproved-egress and sensitive-localhost policy,
a plain iframe has not yet demonstrated sufficient enforcement. This is an
evidence gap, not a claim that every browser iframe configuration is exploitable.

QuickJS provides an explicit guest capability surface and execution/memory
controls, and a worker can be terminated. Its COST is maintaining a small DOM
facade, callback lifetime/serialization, worker/WASM packaging, and parser/VM
updates. It offers substantially LESS compatibility; a DOM facade or VM bug can
weaken the intended boundary. It is preferable here only while that bounded
capability set proves useful and the tested security benefit justifies its cost.
Neither option is a complete or proven sandbox in this documentation pass.

F1 has no runtime dependency and needs neither option to persist artifacts. After
F1 checkpoint approval, the FIRST separately reviewed F2 task is a bounded
feasibility comparison, before product integration or permanent vendoring:
- Compare the two designs against identical calculator, expense-dashboard and
  Start/Step/Reset sorting fixtures; input/events/dynamic DOM/canvas must work.
- Exercise parent/credential access, navigation, external and localhost canaries,
  WebRTC/DNS-adjacent paths, hostile messages, CPU/memory exhaustion and restart.
  Use controlled local listeners/markers only, with networking evidence beyond
  HTTP logs. Record test/environment limitations rather than assuming isolation.
- Measure actual asset bytes, startup/event latency and bound-enforcement results;
  enumerate the exact facade methods the fixtures require. No polyfills or broad
  web-compatibility expansion to make tests pass.
- Stop and present results before selecting/installing product runtime packages.
  Keep QuickJS provisionally selected unless the evidence supports a simpler
  equally enforcing alternative. Any boundary/strategy change needs approval.
- Abandon or narrow the runtime if it needs APIs beyond section 2A or cannot
  meet section 7. Keep F1 source retrieval; do not deliver static F2 substitutes.

Documentation/library API review supports this proposal; it is NOT feasibility,
escape-resistance or performance evidence. No comparison probe runs in this
plan-only pass. F2 implementation approval must explicitly include the comparison
probe and its dependency acquisition; do not treat F1 approval as that authority.

## 3. Artifact Data Model And Validation

All request models forbid unknown fields. IDs and timestamps are server-generated.
Types: html_app, chart, diagram, markdown, code. Capabilities distinguish
accepted_types from preview_types: F1 accepts html_app/markdown/code for inert
storage/source view with preview_types empty; F2 enables their safe previews;
F3 adds chart/diagram acceptance and previews. Future types fail explicitly until
their validator/subphase exists; renderer unavailability never implies execution.

Artifact metadata:
- artifact_id: UUID; stable for the lifetime of the artifact.
- conversation_id: existing bounded conversation ID, 1-128 characters. Reject
  controls/separators; legacy chat_<timestamp> remains valid.
- parent_run_id: creation run UUID; immutable provenance, not an authorization key.
- type and title: type enum; title 1-120 characters, plain text only.
- current_version: positive server-assigned integer.
- created_at / updated_at: UTC server timestamps; revision creation times immutable.
- source_digest: SHA-256 over canonical ordered file names, media types and bytes.
- provenance: producing run_id, attempt_id, action_id or explicit user-edit marker;
  original provider/model from the trusted run, never inferred from source text.

Version metadata/content:
- artifact_id, version, base_version, created_at, source_digest, byte_count.
- files: ordered list of {path, media_type, content}; UTF-8 strings only initially.
- entrypoint: html_app requires index.html; documents/code specify one main file.
- change_summary: at most 500 characters of untrusted plain text.
- origin: model_action, user_edit or restore; restored_from_version where relevant.
- producing_run_id / attempt_id / action_id, nullable for explicit user edits.
- validation_status: validated or rejected; only validated content can commit.

Separate preview state, keyed by artifact/version/session:
- render_status: not_started, loading, ready, failed, stopped or interrupted.
- error_state: null or {code, safe_message, optional file, line, column}.
- renderer_build and policy_version; ready means renderer acknowledgement, not
  that the application is correct. It must never be called verified execution.
- session heartbeat/lease is transient; last safe failure/status may be persisted.
  A past ready value is never replayed as proof a new preview is running.

Initial hard limits (server authoritative; client duplicates for useful feedback):
- 8 source files; 96-byte normalized path; no nested directories in F1/F2.
- 16 KiB per file, 32 KiB total UTF-8 source per version; 48 KiB canonical tool
  argument JSON. Provider frame/body limits can impose a smaller effective bound.
- File extensions: .html, .css, .js, .json, .md, .txt, as appropriate to type.
  Reject absolute/drive/UNC paths, slash/backslash, dotfiles, dot segments, ADS
  colons, percent-encoded aliases, reserved device names and case-fold collisions.
- 100 artifacts per conversation; 50 immutable versions per artifact; 1,000
  artifacts and 256 MiB total source across versions and retained drafts per
  workspace. New artifact operations refuse when the shared DB is >=2 GiB;
  this does not imply the unrelated legacy run/event store has a global quota.
- API body 96 KiB streamed byte cap before JSON decoding; nesting depth 12.
  Count decoded UTF-8 bytes as well as wire bytes; compressed bodies rejected.
- Lists: default 25/max 100 metadata records per cursor page; version list max 50.
- Chart: bar/line/scatter; <=8 series, <=1,000 finite points combined, <=120-char
  labels, no functions, plugins, HTML labels, image URLs or callbacks in JSON.
- Diagram: structured nodes/edges; <=100 nodes, <=200 edges, <=120-char labels.
  No embedded HTML, directives, click handlers, links or arbitrary SVG source.

Quota failure does not discard old user data. No automatic pruning, deletion,
overwrite, source truncation or background cleanup of retained drafts/versions.
Expose an actionable quota error; any later cleanup UI requires explicit consent.

## 4. Persistence, Concurrency And Versioning

Use additive, migration-versioned tables in the EXISTING runs.sqlite3 so artifact
commit, action completion and durable events can share one SQLite transaction.
No new Chroma collection, arbitrary workspace file tree or second JSON history.
Use parameterized SQL, foreign_keys on every connection and BEGIN IMMEDIATE for
mutations; preserve existing run/event tables and historical artifacts fields.
Do not opportunistically change journal mode or existing durability settings.

Logical schema:
- artifact_conversations(conversation_id PK, created_at): a workspace-local
  artifact namespace registered only for an existing synchronized conversation.
- artifacts(id PK, conversation_id FK, parent_run_id FK, type, title,
  current_version, created_at, updated_at).
- artifact_versions(artifact_id FK, version, base_version, digest, source_bytes,
  created_at, origin, producing_run_id, attempt_id, action_id, restore_from,
  change_summary); PK(artifact_id,version).
- artifact_files(artifact_id,version,path,media_type,content_utf8,sha256);
  composite FK to artifact_versions, PK(artifact_id,version,path).
- artifact_drafts(id PK, run_id FK, attempt_id, action_id UNIQUE, digest,
  canonical_arguments, state, created_at): validated but not approved content.
- artifact_mutations(workspace_scope,request_id UNIQUE,request_digest,
  artifact_id,version): direct user-edit idempotency receipts.
- artifact_render_results(artifact_id,version,preview_session_id,policy_version,
  status,error_code,safe_message,updated_at): no source, stack dump or capability.

Add nullable conversation_id and artifact permission/context fields to NEW run
snapshots; old runs deserialize with defaults. Existing conversations remain JSON.
Register the legacy ID after its normal save/sync succeeds; do not treat an ID
as a user identity. Conversation deletion never cascades-delete artifact data;
retain an orphaned namespace for explicit recovery/export. No history migration.

Version numbers and current_version update in one transaction. expected_version
is mandatory for updates/restores; a stale revision returns 409 without merging
or overwriting. Restore creates a NEW version containing the selected prior
content after confirmation, rather than rewinding/deleting history. Creation
request replay with the same operation identity/digest returns the same result;
same identity with different content is 409. IDs are not derived from titles.

Artifact source must not be duplicated into durable token events, generic tool
observations, diagnostics or serialized conversation HTML. During validated
model-turn commit, stage approved-to-inspect bytes atomically in artifact_drafts
and persist a backend-only typed reference/digest in the pending action and
provider-history projection. The approval view retrieves that exact draft through
an authenticated read endpoint; it cannot execute it. The original model-facing
tool schema still accepts source files, not backend reference IDs. Rehydrate
original bounded assistant tool arguments from the owned draft only when forming
the next authorized provider request; never send internal reference objects as
if they were a provider tool call. Existing tools retain their original shape.

On approval, atomically create version/files, update the head and run reference,
append the observation/verification record, clear in_flight and append artifact
and tool-completion events. Unique action_id is the replay receipt. A crash after
commit but before HTTP/UI delivery returns the committed receipt on recovery;
it cannot execute/create a second version. A pre-commit crash creates no artifact.
Rejected/interrupted drafts stay inert and retained, count toward quota, and
cannot be promoted without a fresh valid approval/state check.

## 5. APIs And Authorization

All private artifact routes reuse LocalSecurityMiddleware on the MAIN origin.
No wildcard CORS, null-origin exception, URL bearer tokens or preview cookie
session. Existing workspace sessions authorize the same local workspace; there
is no implied user-to-user isolation. Multi-user hosting is out of scope.

F1 read/capability APIs:
- GET /api/artifacts/capabilities: implemented types, limits, renderer availability.
- GET /api/artifacts?conversation_id=...&cursor=...&limit=...: metadata only.
- GET /api/artifacts/{id}: metadata/current version reference.
- GET /api/artifacts/{id}/versions and /versions/{version}: immutable metadata
  and JSON-encoded source files; content is never served as executable HTML.
- GET /api/runs/{run_id}/pending-artifact: exact owned draft for approval UI.
  No arbitrary draft lookup across unrelated runs/actions.
- GET /api/artifacts/{id}/versions/{version}/download: user-initiated attachment.
  Standard-library ZIP with manifest.json and validated relative source names,
  fixed archive metadata/order and digest of exact stored bytes; text-only types
  may offer one UTF-8 text attachment. No server filesystem export/path parameter.

Creation is via existing POST /api/runs plus the approved artifact_create tool,
NOT an unprotected second creation path. F4 adds authenticated user-edit
POST /api/artifacts/{id}/versions and /restore with expected_version and a
request ID; restore requires explicit confirmation. These are trusted app UI
commands using the same service/quota/validation transaction, not permissions
granted to model output. Audit origin=user_edit/restore; parent_run_id remains
creation provenance. Model updates always use the approved typed tool path.

F2 POST /api/artifacts/{id}/preview-sessions creates a transient session bound to
an immutable version; DELETE of this transient session stops workers/revokes the
channel only, never deletes persisted artifacts. POST /preview-sessions/{id}/status
accepts bounded renderer telemetry through the trusted parent only. Status is
untrusted advisory information, never authorization or tool verification.

JSON/source/export responses: no-store, nosniff, no-referrer; use safe attachment
filenames, never response headers constructed from raw titles. Unknown IDs 404;
missing auth 401, denied origin/permission 403, malformed/unsupported 422,
oversized/quota 413, stale/conflicting receipt 409, renderer unavailable 503.
Do not echo raw source, credentials, paths or exception text in errors/logs.
No artifact DELETE API or publish endpoint is introduced.

Download is a source/data export, not a claim of a self-contained deployable app.
Include the required runtime profile and an execution warning in the manifest;
opening exported HTML/JS outside Private Agent is outside this isolation boundary.
Never auto-open/run downloads. Chart/diagram image exports are separately available
in F3; importing arbitrary third-party bundles or generating installers is excluded.

## 6. Agent Loop, Permissions And Streaming

Add strict artifact_create and artifact_read schemas in F1, then artifact_update
in F4, to the existing ToolRegistry. New tool exposure is gated by phase capability,
a valid conversation binding
and explicit allow_artifacts on the task (default false for legacy paths).
Creation accepts type/title/files/entrypoint; update accepts stable artifact_id,
expected_version and a FULL bounded replacement manifest. No regex patch engine
or arbitrary source prose parser. Read returns only explicitly selected/approved
artifact source under existing context budgets, with truncation clearly labeled.

Run/action/attempt/conversation IDs, permissions and provenance are supplied by
trusted execution context, never accepted as model-provided ownership claims.
ArtifactService prepares strict inputs; RunStore owns atomic action completion.
Specialize artifact action handling without moving generic tools off the existing
dispatcher or adding provider-specific execution. Keep native multi-call rejection,
rate-limit behavior, fallback policies and model selection unchanged.

Model writes retain the existing exact-action approval gate and consume tool-call
and elapsed-time budgets. Approval binds the canonical digest AND expected head;
if either changes, do not execute. Artifact creation persists inert data; preview
execution is a separate explicit user action after commit. No auto-preview of
new or regenerated code, even after a previously trusted artifact was open.

Known secrets are rejected BEFORE draft persistence or approval/event delivery,
using the existing redaction policy over the complete bounded manifest, including
cross-file concatenation checks for known credential fragments. Never silently
redact executable source and then claim the original version was saved. Existing
split-chunk redaction still guards streaming publication. Detection is best-effort;
do not claim it identifies every unknown secret or encoded private data.

Cloud regeneration/read-back of selected artifact source requires explicit task
permission (separate allow_artifact_source_disclosure, default false). Broaden the
runner's cloud private-context checks for artifact reads/reconstructed tool history;
the current hard-coded read_file/list_files/git_status check is not sufficient.
Ordinary public goal generation is not permission to send stored artifact data,
conversation history, workspace files or provider reasoning to a cloud model.

The present _run and before_attempt also gate ANY observation on workspace
consent, and _execute sets workspace_content_observed even for writes. F1 must
account for this explicitly: trusted artifact receipts/source get a separate
disclosure classification; artifact-only execution does not set the workspace
flag. Existing/unclassified observations and any legacy workspace flag KEEP the
existing workspace-consent requirement. Both pre-call checks and actual-provider
retry hooks evaluate the union of required permissions; a model cannot supply or
change the classification. For cloud artifact-task mode, require explicit bounded
artifact-source disclosure permission before enabling source-bearing tools/history
rehydration, otherwise return 403 before model execution. This permission covers
only the selected artifact and this task's drafts, not other artifacts, workspace
files or conversation history. Local artifact tasks need no cloud-disclosure grant.
Do not relax legacy gates or silently enable allow_workspace_content to compensate.

Artifact events share existing run SSE/cursors: artifact_pending,
artifact_created, artifact_version_created, artifact_failed. Emit metadata only
(run_id, action_id, attempt_id, artifact_id, version, digest, safe status/code).
artifact_pending carries draft_id, with artifact_id/version absent until commit;
it must not be represented as an already-created artifact.
Creation/version event and content commit are atomic. Client fetches source only
on explicit selection. Keep answer, authorized reasoning, tool assembly and
artifact lifecycle channels separate. No executable partial stream rendering.
Replay reduces state by event ID/version; it never reruns a tool or opens a preview.
Terminal-run user edits are reconciled by artifact head/version reads on focus,
selection and successful mutation, not by assuming the stopped C feed will reopen.

## 7. Preview Origin, Runtime And External Network Boundary

### Origin And Trusted Assets

Run a minimal preview asset app on a different loopback HOST, e.g. 127.0.0.2 and
an ephemeral port, not merely a different port on localhost/127.0.0.1. Cookies
are host-scoped, not port-scoped. Validate actual binding/site behavior in tests.
Bind loopback only; accept exact configured Host/parent origin; no public listener,
redirects, user source, private APIs, session endpoint or arbitrary static directory.
Allow only a fixed integrity-manifest set of trusted renderer/worker/WASM assets.
Public asset CORS may be wildcard with credentials omitted; never add this policy
to artifact/private routes. No cookies, service worker or session credentials.

Preview URLs contain only trusted build/asset identifiers, no artifact content,
conversation IDs, capabilities, API keys or session tokens. Source arrives over
a private transferred MessagePort after trusted-parent initialization. Disable
referrers and access-body/header logging. Preview service restart does not lose
content; if binding/assets are unavailable, show code and a safe availability error.
Remote hosting is unsupported in this loopback design; fail closed, not localhost
access from a remote user's browser. A hosted preview requires separate approval.

### Browser And VM Isolation

Use sandbox="allow-scripts" ONLY; omit allow-same-origin, allow-forms,
allow-popups, allow-downloads, allow-top-navigation, allow-modals and other grants.
Deny camera/microphone/geolocation/clipboard/fullscreen/payment/USB/serial through
Permissions Policy as supported. An iframe is defense in depth, not the boundary.
Main CSP adds only the exact preview origin to frame-src, never a wildcard, while
retaining the main app's anti-framing/auth rules. Exclude preview/source responses
from the app service-worker cache. No changes allowing the app itself to be framed.

Trusted preview wrapper CSP: default-src 'none'; script-src only exact immutable
renderer assets plus 'wasm-unsafe-eval' where required (not 'unsafe-eval');
style-src 'unsafe-inline' for validated artifact CSS; worker-src blob: for a
trusted, integrity-checked worker bundle; connect-src only the exact trusted
bootstrap asset URLs needed to load that bundle/WASM, with credentials omitted;
img-src data: for validated raster images only; font-src 'none'; media-src 'none';
frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none';
frame-ancestors exact parent origin. No report endpoint sending source/URLs out.
Set no-store, nosniff, no-referrer and DNS-prefetch off. New CSP WebRTC restrictions
may add defense but are not assumed universally supported.

Only trusted wrapper code can create the blob worker from pinned asset bytes.
The QuickJS guest gets NO fetch/XHR/WebSocket/EventSource/WebTransport/WebRTC,
location/navigation, browser window/parent, postMessage/MessagePort, native Worker,
storage, filesystem, process, imports or host object handles. Emscripten filesystem
and networking bindings are not exported to the guest. Never inject main app
globals or serialize host functions/prototypes into its realm. No dynamic imports
or generated script tags run in the wrapper. HTML script tags and inline handler
code are extracted as inert source for the VM, removed from rendered HTML, and
must pass the same execution approval/policy as external .js source files.

A bounded DOM facade provides createElement, getElementById, simple selectors,
textContent, safe append/remove, classList, approved property/style assignment,
form value reads and click/input/change/keyboard event listeners. Transport only
primitive values and node IDs. No real host DOM objects are exposed. Support a
small allowlisted 2D canvas operation set for algorithm animation; no WebGL,
readback of host images, capture, URLs, arbitrary context properties or callbacks
crossing realms. requestAnimationFrame/timers are host-scheduled bounded guest
callbacks. Missing API access raises UNSUPPORTED_API, rather than being ignored.

Broker selectors and node IDs are confined to that session's artifact root;
they cannot name wrapper/worker bootstrap nodes, other versions or parent nodes.
Node capabilities never survive a generation switch.

Trusted broker validates EVERY mutation against a closed tag/attribute/property
and CSS AST allowlist. No innerHTML sink for guest strings, custom elements,
iframes, SVG foreignObject, embedded objects, link/base/meta tags, navigation/form
attributes, style imports, URL-bearing CSS values, expression-like legacy CSS,
event-handler DOM attributes or new scripts. Use existing DOMPurify for inert
HTML defense plus a reviewed CSS parser; reject parser Raw/error nodes and unknown
syntax rather than relying on regex stripping. Dynamic changes use the same rules.
Only explicitly validated small PNG/JPEG data images, not arbitrary data URLs.
Parse raw HTML into an inert parse5 AST in the bounded worker BEFORE constructing
browser DOM; do not feed unchecked strings to DOMParser/innerHTML and hope resource
loads wait for sanitization. Extract scripts/handlers from the AST for the VM and
build only the checked tree. CSS permits <=256 rules, <=8 selectors per rule and
selector depth <=4; no :has(), @font-face, @import or CSS animation/keyframes.
Animations use the budgeted VM callback API. Bound parsed CSS function depth to 4.

This VM capability boundary is what prevents guest-initiated networking, including
loopback services; CSP/sandbox additionally limit broker/wrapper mistakes. Trusted
wrapper/VM/parser bugs and browser/WASM vulnerabilities remain residual risk.
Do not market this as protection against browser zero-days or an OS sandbox.

### Message Protocol And Runtime Limits

Opaque sandbox frame messages have origin "null"; that string is NOT sufficient
authentication. Parent checks event.source===the selected iframe.contentWindow,
the fresh frame generation, a cryptographic session nonce, exact schema and size.
Trusted wrapper checks the configured parent origin AND event.source===parent.
Transfer one private MessageChannel; subsequent traffic uses that port and a
monotonic message sequence. Opaque-origin initialization may need targetOrigin
"*"; it targets only that just-created trusted frame and transfers no app secrets.
Never retain a global wildcard message listener that dispatches application APIs.

Allow only init/source-chunk/start/stop/resize/theme and ready/status/error replies.
Source chunks <=16 KiB, messages <=32 KiB, total assembly <=96 KiB, 5-second
assembly deadline; verify manifest digest before loading any guest code. No
message requesting network/files, tool invocation, clipboard, download or auth.
Parent uses textContent for reported text and ignores old ports/generations.
Close ports and terminate worker on refresh, version switch, close or timeout.

One live preview per app tab. QuickJS heap <=32 MiB, stack <=512 KiB;
initialization <=2s CPU/5s wall time; event callback <=100ms CPU and all callbacks
together <=250ms CPU per second; pending jobs
bounded with interrupt checks; worker heartbeat timeout 3s. At most 100 pending
timers, minimum timer interval 16ms, 5,000 nodes, DOM depth 32, 200 KiB rendered
text and 10,000 accepted mutations/second. Throttle DOM batches to animation frames.
Destroy runtime on limit failure; keep source/version and show a restartable error.
Worker termination is the hard UI-liveness fallback, not JS monkeypatching alone.

## 8. Frontend Workspace And Chat Integration

Add artifact-state.js (pure bounded reducer), artifact-panel.js (inspector
adapter/controller) and preview-bridge.js (trusted protocol) alongside C/E modules.
Do not place iframe DOM/source or diagnostics inside #messages or serialize it in
conversation HTML. Store only validated artifact references for message links;
recheck IDs/conversation association through authenticated APIs on activation.
Selection persistence contains {conversation_id,artifact_id,version,view}, not
source, session nonces, render success or executable HTML.

Reuse detailsPanel with Context / Artifact modes when an artifact exists. Preserve
system/task/memory controls. Desktop uses chat/preview split with a separately
stored artifact width, 360-960px and at least 360px remaining for chat. Do not change
the existing 280-560px context width preference. Below the usable split width,
use full-width Conversation / Artifact tabs; the hidden conversation stays mounted
so composer/history are preserved. No duplicate preview workers for mobile tabs.

Working toolbar: Preview starts selected immutable version after explicit action;
Code uses text nodes with file tabs, Copy copies selected source; Download invokes
the trusted attachment endpoint; Refresh disposes/restarts this version, not
generation; Version chooses immutable history in F4 (hide it for a sole v1 before
then); Close stops the preview. Failed preview retains source/retry and, where
supported, version selection. F4 shows Save and Diff
only when supported; Save validates a new version, never executes edits on typing.
Restore confirmation describes the new version it will create. No publish control.

Explicit artifact-task mode in chat routes requests through the existing durable
run form/API with conversation binding and allow_artifacts opt-in. In that mode,
the model may use the typed artifact tool for appropriate requests or return text.
Ordinary legacy /api/chat remains unchanged and cannot create artifacts by prose.
An ordinary-chat user can explicitly choose Run as artifact task; never apply
regex intent routing or silently grant tools/preview execution to all messages.
Follow-up tasks receive selected artifact ID/version metadata. Sending its source
to a model is separately permissioned and bounded. Model updates keep the same ID.

## 9. Rendering Technologies And Dependencies

F1: existing Python sqlite3/Pydantic/FastAPI only. Backend storage has no executable
HTML route. Main-origin source views are text only. F2 uses existing marked and
DOMPurify for document rendering inside the same isolated preview, with the same
no-network HTML/CSS policy; no generated Markdown HTML is inserted into the app.

F2 proposal: pinned, self-hosted QuickJS/WASM through quickjs-emscripten and a
targeted css-tree build and parse5 for inert HTML AST parsing; no framework
migration or runtime CDN. VM is an
established language engine, not a handwritten JavaScript parser/interpreter.
Pin exact versions, integrity hashes, licenses and generated asset provenance in
the post-approval implementation plan. Do not install or download packages now.
Dedicated worker bundle is trusted application code; generated imports disabled.
Modern Chromium/Edge is the first tested browser target; no untested cross-browser
or frozen-package claim. Unavailable WASM/worker policy means code-only failure.

F3: a narrow chart schema translated by trusted code into self-hosted Chart.js
bar/line/scatter configuration; no raw arbitrary Chart.js options/functions.
Use Mermaid for diagrams only through a trusted structured nodes/edges translator,
forced strict security configuration, no raw directives/config/clicks/HTML labels,
size bounds and DOMPurify of resulting SVG. No arbitrary model SVG is accepted.
Render these inside the isolated preview surface, not the main app. Export chart
PNG from the trusted canvas and sanitized diagram SVG via the parent, after an
explicit user command. No guest-initiated downloads or backend conversion service.
Runtime errors never trigger CDN or provider retries.

## 10. Failure, Cancellation And Recovery

Invalid or oversized model actions create no committed artifact; send bounded
schema/error feedback using the existing recovery/model budgets, without source
echoes. Partial/interrupted tool JSON cannot become a draft or ready preview.
Model failure and render failure are different states; a failed render does not
rewrite the immutable saved version or mark a provider attempt completed.

Pause/cancel propagates through B's existing transport. If an artifact action
has not committed, keep its draft inert; if it committed atomically before cancel,
retain the version and report committed-before-cancel. Never delete it or claim
cancellation undid persistence. Preview stop is separate from run cancellation;
stopping a preview cannot resume/cancel a run, and run completion cannot start JS.

Restart replays metadata/source references only; old previews become stopped or
interrupted, ports/leases invalidated. User must explicitly restart. Recovery
checks a committed action receipt before considering replay; do not blindly clear
uncertain in_flight artifact actions as if they were generic filesystem effects.
Other uncertain writes retain their existing blocked/review behavior.
409 preserves both editor buffer and current head; no automatic merge. Corrupt
digest/schema blocks preview with safe error, preserving bytes for explicit export.
Missing renderer/assets or failed policy self-test disables execution, not storage.

## 11. Test Strategy And Acceptance Gates

F1 unit/API tests: strict types/unknown fields, UTF-8/JSON wire boundaries, file
name aliases/Windows paths/duplicate cases, depth, quotas, authorization/Origin,
conversation/run association, approval digest, secret fragments across files and
stream chunks, immutable retrieval/reload, parameterized queries and safe errors.
Crash injection before/after staging, version insertion, head update, event write
and HTTP response must prove atomicity and action/request idempotency. Concurrent
updates allow one head change and return 409 for stale competing changes.

F2 security tests use synthetic local canary servers/cookie/storage markers only:
- parent DOM/storage/cookie access, prototype/constructor escapes, guest host-object
  leakage, eval/Function/import attempts, worker/service-worker creation and loops.
- fetch/XHR/beacon/WebSocket/EventSource/WebTransport/WebRTC, external/loopback/
  IPv4/IPv6/private/DNS targets; assert ZERO guest-triggered network at canary
  servers, not just inaccessible responses or Playwright HTTP request logs.
- window/top/self navigation, forms, redirects, anchors, images, @import/url(),
  encoded CSS, data/blob URLs, nested frames, popups, downloads and SVG payloads.
- message spoofing from sibling/null-origin frames, wrong source/nonce/version,
  malformed/deep/large/flooded messages, stale worker ports and resize abuse.
- known secrets must never reach draft/version/event logs, URLs, diagnostics,
  browser telemetry or renderer bootstrap payloads through unauthorized paths.
- body/heap/stack/DOM/timer/job/time limits, slow clients, missing heartbeats,
  malformed source assembly, close/reload/restart and fail-closed unsupported APIs.

Use real interactive fixtures: calculator inputs update results, sortable expense
table filters/totals, start/step/reset sorting visualization and responsive form.
No static screenshot may stand in for interaction assertions. Verify deterministic
ZIP bytes/manifest, source copy, download names/headers and no traversal entries.
Charts change with approved structured data; diagrams export sanitized SVG. F4
tests identity, edit conflict, immutable history, confirmed restore and safe diff.

F5 browser matrix: 1440/1024/768/390, dark/light, keyboard/focus/accessible frame
titles, reduced motion, drag/keyboard resize, mobile tab/composer preservation,
long chat/tool output, worker disposal, selection/reload, reconnect/event dedup,
no repeated dispatch/preview execution, source disclosure denial and legacy chat.
Run full Python suite, Node reducers, original workspace and C/E smokes at each
checkpoint. Record exact counts/screenshots; no real-provider inference without
fresh authorization. New artifact security tests do not exist yet in this pass.

## 12. Phases, Risks And Approval Gates

F1 Foundation: additive migration, strict models/limits, service and typed tools,
draft/approval/atomic receipts, source APIs, source-only state reducer, test suite.
Checkpoint: persistence/replay/permissions pass; no generated code execution.

F2 HTML/CSS/JS: cookie-free origin, trusted wrapper, VM/DOM broker, runtime budgets,
explicit preview execution, source/copy/refresh/download/errors and isolation tests.
Checkpoint: working interactive fixtures plus zero-egress and fail-closed proofs.

F3 Charts/Diagrams: structured schemas, trusted live data updates and renderers/
export. Durable source editing belongs to F4. No widening of preview host/browser
capabilities.

F4 Iterative Editing: model/tool stable references, user source editor, optimistic
version creation, history selector, text-safe diff, confirmed restore and audits.

F5 Integration/Polish: durable chat task mode/lifecycle cards, selection/replay,
context-panel coexistence, responsive/accessibility work and full regression matrix.
Every subphase retains previous gates and gets an exact checkpoint report. Stop
for checkpoint approval before expanding to the next subphase. In particular,
plan approval is not F1 checkpoint approval and never authorizes starting F2.

Principal risks/tradeoffs: VM/DOM facade is substantial engineering and limits
browser API compatibility; small initial source budgets deliberately fit B's
transport rather than admitting arbitrary bundles; three-way SQLite action/draft/
version coordination must be crash-tested; old conversations are nontransactional
JSON; known-secret detection is incomplete; custom CSS/VM/library and browser bugs
remain possible. No automatic source networking, unrestricted-browser mode,
deployment/publishing, imported binary bundles, global user-data migrations or
multi-user security claims. Dependency license/size review and packaging/browser
qualification occur after approval, before installing/shipping runtime assets.

Consistency review completed against the inspected source: preserve singleton
auth, existing write approvals, multi-call rejection, current stream caps, stable
event identities, terminal feed behavior, C reasoning separation, E context width
preferences, legacy paths and no-delete policy. Proposed new code/modules above
are design targets, not implemented features. No implementation plan written.

Primary references used for narrow platform/library facts (design choices and
limits above are project proposals, not guarantees from these references):
- https://html.spec.whatwg.org/multipage/iframe-embed-object.html#attr-iframe-sandbox
- https://www.w3.org/TR/CSP3/ (including draft WebRTC policy; support not assumed)
- https://w3c.github.io/webrtc-pc/
- https://github.com/justjake/quickjs-emscripten (VM memory/stack/interrupt APIs)
- https://github.com/csstree/csstree (CSS AST parser/validator, including Raw nodes)
- https://github.com/inikulin/parse5 (HTML AST parsing without browser DOM execution)
- https://www.chartjs.org/docs/latest/configuration/
- https://mermaid.js.org/config/schema-docs/config.html#securitylevel

STOP: the clarified specification and detailed implementation plan are ready for
approval. Do not begin F1, a runtime probe, or dependency installation in this pass.
Plan approval can authorize F1 only; F2 requires a separately approved F1 checkpoint
and explicit authorization of the F2 feasibility comparison before product work.
