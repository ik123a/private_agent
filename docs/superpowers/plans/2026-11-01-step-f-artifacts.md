# Step F Interactive Artifacts Implementation Plan

Current authorization: attachment483e82d6 approves continuous reversible execution
through remaining phases without routine checkpoint pauses. Historical phase-stop
text below is superseded; material security/authorization/retention/licensing
changes still require approval. F1 is complete, F2 probe/passive foundations in
progress. See architecture/REMAINING_DEVELOPMENT_LEDGER.md for actual execution.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking. Neither execution method is authorized until the user approves this plan.

**Goal:** Deliver durable, versioned interactive artifacts in five separately
approved milestones without weakening Private Agent's execution or privacy gates.

**Architecture:** Add strict artifact services to existing RunStore SQLite and
typed dispatch. After F1 approval, compare preview strategies in a bounded probe;
provisionally use a confined QuickJS worker and validated DOM/canvas bridge on an
isolated origin. Reuse the existing C feed and E context inspector.

**Tech Stack:** Existing Python/FastAPI/Pydantic/sqlite3 and vanilla JS/CSS. NO new
F1 dependency. Runtime/parser/chart packages require the later evidence gate.

**Spec:** `docs/superpowers/specs/step-f-artifacts-design.md`, including revised
sections 2A (exact capabilities) and 2B (complexity/evidence gate).

## Global Constraints

- F1-only implementation approved and executed inline. The original task steps
  below describe the approved sequence; the execution record immediately below
  records actual file consolidation and results. F2-F5 remain unstarted.
- After plan approval, execute F1 only, report its checkpoint and STOP. F2 cannot
  start until that checkpoint is approved. F3/F4/F5 each require their own gate.
- Work with existing dirty files; never revert unrelated work or humanizer.
- No commits, pushes, publishing, cloud inference, model benchmarking, user-data
  deletion, migration of legacy conversation history or framework replacement.
- Preserve local_only default, B/C transport/reasoning/replay, E design and all
  legacy paths. No transport-limit increases or silently widened tool permissions.
- Limits: 8 files; 16 KiB/file; 32 KiB/version; 48 KiB tool JSON; 96 KiB API body;
  depth 12; title 120 chars; path 96 bytes; 100 artifacts/conversation;
  50 versions/artifact; 1,000 artifacts/workspace; 256 MiB retained source/drafts;
  refuse artifact operations at shared DB >=2 GiB. Byte units mean powers of 1024.
- No generated code in the app window/browser JS engine, logs, generic event
  payloads or persisted conversation HTML. Preview source comes from immutable
  authenticated retrieval, never arbitrary model prose.
- A failed capability/limit/security test means fail closed. No direct-iframe or
  broad-polyfill fallback to make a fixture work. No sandbox guarantee before tests.
- Illustrative test filenames/signatures below were consolidated during F1;
  actual test inventory/results are in architecture/STEP_F1_CHECKPOINT.md.

## F1 Execution Record (2026-11-01)

- [x] Task 1: strict models, limits and default-off gates.
- [x] Task 2: additive schema and transaction-local repository.
- [x] Task 3: owned staging, exact approval, atomic receipts/recovery.
- [x] Task 4: typed dispatch, disclosure and ephemeral history resolution.
- [x] Task 5: private inert APIs and deterministic attachments.
- [x] Task 6: bounded metadata state and text-only source review.
- [x] Task 7: full suite/rollback/checkpoint:191 passed,1 skipped,5 existing warnings
  in145.58s; Node15/15 and original workspace/activity/shell browser smokes passed.

Tests live in test_artifact_models/store/dispatch/api/hardening/review/frontend/
browser.py and artifact-state.test.cjs. No new F1 dependency. Provider adapters
needed no changes: RunEngine owns rehydration. activity.css adds source contrast.
Non-executing feasibility comparison completed under the latest F1 authorization;
the actual F2 probe/runtime/dependency gates remain unchanged. For source privacy,
artifact-enabled runs withhold provisional token/reasoning events before action
classification. Legacy non-artifact streaming is preserved.

Original detailed checklist follows as the approved design history; do not infer
that unchecked historical red-phase commands or F2 tasks authorize more execution.

## Review Focus

1. Old runs and malformed/stale browser IDs must not acquire artifact authority
   through missing defaults. Pin this in F1 tasks 1/4/5.
2. A crash/cancel between draft, approval and event delivery must not duplicate
   a version or execute an unapproved write. Pin in F1 tasks 2/3/6.
3. Source hidden in native tool-call history/read results must not bypass privacy
   checks or enter generic events. Pin in F1 tasks 3/4.
4. Mobile/tab reload or spoofed frame messages must not restart a guest or keep
   a stale privileged channel alive. Pin in F2 tasks 9/10 and F5 task14.
5. Unicode/encoded resource syntax and repeated small callbacks can evade naive
   size/CPU checks; pin in F1 task1 and F2 task10, not regex/API monkeypatches.

## File Boundaries

F1 new production files:
- `backend/core/artifact_models.py`: strict models, capabilities, limits, canonical
  digests, file/type validation and trusted-context value objects.
- `backend/core/artifact_schema.py`: additive, idempotent SQLite schema migration.
- `backend/core/artifact_store.py`: transaction-local SQL helpers; no autonomous
  commit, provider invocation or RunStore import (avoid circular ownership).
- `backend/core/artifact_service.py`: prepare/resolve actions, validate secrets,
  quotas, provenance and disclosure; deterministic attachment construction.
- `backend/api/artifact_routes.py`: authenticated private retrieval/capabilities/
  pending draft/download routes and bounded request decoding, no HTML serving.
- `frontend/artifact-state.js`: pure bounded artifact projection, no execution.
- `frontend/artifact-approval.js`: text-only exact draft review in the existing
  approval flow. Not a preview engine or new artifact composer.

F1 narrowly modified existing files:
- `backend/core/runs.py`: RunStore.connect, commit_model_turn, recover_interrupted;
  RunEngine._run, _execute, _context and before_attempt privacy checks.
- `backend/core/tool_registry.py`: strict create/read definitions and context-
  gated schemas/validate/dispatch; existing four tools unchanged.
- `backend/core/execution_model.py`, `backend/core/providers.py`: bounded provider
  history rehydration and schema validation using the same exposed dispatcher.
- `backend/api/run_routes.py`: opt-in RunRequest/context binding and source review.
- `backend/api/main.py`: register artifact router; no new preview mount in F1.
- `frontend/activity.js`, `frontend/index.html`, `frontend/sw.js`: source review
  wiring, metadata event handling and cache revision only where required.
- `docs/IMPLEMENTATION_PROGRESS.md`, `docs/SESSION_HANDOFF.md`, `docs/RUNNING.md`:
  accurate F1 capability/checkpoint docs; do not advertise F2 previews.

F2-F5 file owners are listed in their tasks. No broad app.js/RunStore rewrite,
new dependency manager or general browser-runtime abstraction is planned.

## Shared Interfaces

All DTOs below live in artifact_models.py, forbid unknown model fields and use
server-generated identities. ArtifactContext is backend-created, never parsed
from model arguments. Phase capabilities are explicit, not inferred from files.

- `ArtifactContext(run_id, conversation_id, attempt_id, action_id, provider,
  allow_artifacts, allow_artifact_source_disclosure, allowed_artifact_ids)`.
- `ArtifactCreateInput(type, title, entrypoint, files)`;
  `ArtifactReadInput(artifact_id, version, path, offset=0, limit=3000)`.
  Read offsets/limits are characters with an additional UTF-8 envelope cap;
  results explicitly expose offset_unit/next_offset/truncated and byte_count.
- `PreparedArtifactAction(context, operation, canonical_arguments, digest,
  expected_version)` and `ArtifactReceipt(artifact_id,version,digest,action_id)`.
- `ArtifactService.prepare(name,args,context) -> PreparedArtifactAction` is pure
  validation plus authorized reads; no source persistence or execution.
- `stage_in(db,run,prepared) -> PreparedArtifactRef`,
  `commit_in(db,run,ref) -> ArtifactReceipt`,
  `resolve_history(history,context) -> list[dict]` operate through the service.
  Stage/commit receive the RunStore-owned transaction. History resolution returns
  ephemeral original provider tool-call arguments/read pages only after permission
  checks; it never saves reconstructed source into run snapshots/events.
- `ArtifactStore.migrate(db)`, `get_metadata(db,id)`, `list_metadata(db,scope,cursor,
  limit)`, `get_version(db,id,version)`, `get_receipt(db,action_id)` are SQL helpers.
- RunStore gains optional `prepared_artifact=None` on commit_model_turn and
  `commit_artifact_action(run_id,ref) -> ArtifactReceipt`; old callers still work.
- `ToolRegistry.schemas(context=None)` and `validate(name,args,context=None)` keep
  default legacy behavior. Artifact source reads persist metadata/page references
  only; materialize their bytes solely into an authorized outbound model context.
- `ToolRegistry.execute(name,args,approved=False,*,context=None,prepared_ref=None)`
  preserves existing calls. A prepared_ref is a backend-only typed value, not a
  model argument schema. Validate its action/context/digest, load the owned draft
  and dispatch through the injected RunStore atomic-artifact executor. Ordinary
  tools use the existing path; model-supplied references are rejected. Never
  re-parse a backend reference as ArtifactCreateInput or bypass the dispatcher.

## F1: Foundation Only

### Task 1: Models, Limits And Feature Gating

**Files:** create artifact_models.py; modify RunRequest in run_routes.py;
test `tests/test_artifact_models.py`, `tests/test_artifact_feature_gate.py`.

**Interface:** `validate_manifest(input) -> ValidatedManifest` and
`canonical_digest(manifest) -> str`; F1 accepted_types=html_app/markdown/code,
preview_types=[]; artifact_update/chart/diagram not exposed.

- [ ] Write failing cases `test_utf8_and_wire_limits`, `test_windows_aliases`,
  `test_closed_types`, `test_missing_conversation_defaults_denied`:
  assert 8 valid files accepted, 9 rejected; 16*1024 file bytes accepted,
  +1 rejected; 32*1024 version cap; 48*1024 canonical argument cap; escaped JSON
  wire expansion and nesting 13 rejected; a/../b, C:, UNC, NUL, CON, x:y,
  percent encodings and case-fold duplicates rejected. Assert chart/diagram 422
  in F1; missing allow_artifacts is false and cannot expose new tools.
- [ ] Run `python -m pytest tests/test_artifact_models.py tests/test_artifact_feature_gate.py -q`;
  confirm the new contract is absent/failing before implementation.
- [ ] Implement the strict DTOs and pure canonicalization; keep IDs stable and
  source byte-exact (no line-ending normalization/truncation). Add an opt-in
  `PRIVATE_AGENT_ARTIFACTS_ENABLED=false` default; disabled capability endpoint
  returns enabled=false/empty types; operations reject before model execution.
- [ ] Re-run the focused tests; require zero failures and no new dependency.

### Task 2: Additive Schema And Repository Transactions

**Files:** artifact_schema.py, artifact_store.py, RunStore initialization/connect;
test `tests/test_artifact_store.py`, `tests/test_artifact_migration.py`.
**Interface:** implement SQL helpers above on existing runs.sqlite3 connections;
no second DB, hidden filesystem tree or repository-owned COMMIT.

- [ ] Write `test_migrate_existing_run_db_twice`, `test_foreign_keys_every_connection`,
  `test_reopen_preserves_exact_source`, `test_quota_counts_drafts`,
  `test_no_cascade_on_missing_legacy_conversation`. Assert old rows/snapshots/events
  remain byte-equivalent, migrations idempotent and FKs enforced on every connection.
- [ ] Run the two files; confirm failure before adding schema/helpers.
- [ ] Implement the section4 tables/indexes in a versioned atomic migration;
  use parameterized SQL, current journal/durability settings, no destructive DDL.
  Register an existing JSON conversation ID without migrating its history.
- [ ] Test exact quota boundaries and SQLite reopen/rollback. Two competing
  transaction writers cannot allocate the same (artifact_id,version).
- [ ] Re-run focused tests. Preserve legacy write_file artifacts field separately
  from the new `interactive_artifacts` snapshot references.

### Task 3: Staging, Exact Approval And Atomic Receipts

**Files:** artifact_service.py; modify runs.py and stream-redaction call sites
only as needed; tests `tests/test_artifact_actions.py`,
`tests/test_artifact_recovery.py`, `tests/test_artifact_secrets.py`.
**Interface:** prepare/stage_in/commit_in/commit_artifact_action as specified.

- [ ] Write `test_approval_digest_and_head_bound`, `test_cancel_before_commit`,
  `test_commit_before_cancel_preserved`, `test_replay_returns_same_receipt`,
  `test_crash_at_each_write_boundary`, `test_source_absent_from_generic_events`.
  Assert unapproved/different/stale actions cannot commit; one action creates
  exactly one version/event receipt; an interrupted attempt stays interrupted.
- [ ] Write synthetic-secret tests: known credentials split across files/chunks,
  raw/JSON-escaped variants, source title/error injection. Assert rejected bytes
  never reach drafts, versions, snapshots, events, errors, logs or HTTP responses.
- [ ] Run these three test files and record their initial failure.
- [ ] Implement atomic draft staging during model-turn completion and atomic
  approved version/receipt/observation/event completion in a RunStore transaction.
  Persist prepared references, not source-bearing provider messages/actions.
  Retain rejected drafts inert; no automatic pruning or source mutation.
- [ ] Fault-inject after draft/version/head/event writes and before response;
  reopen the DB and assert all-or-nothing state and idempotent acknowledgement.
  Recover by receipt before generic uncertain-write handling; don't increment a
  reserved tool counter again. Re-run focused tests to zero failures.

### Task 4: Typed Dispatch And Disclosure Preservation

**Files:** tool_registry.py, runs.py, execution_model.py, providers.py;
tests `tests/test_artifact_dispatch.py`, `tests/test_artifact_disclosure.py`.
**Interface:** context-gated create/read tools; resolve_history materializes exact
original assistant arguments and read pages only in authorized in-memory requests.

- [ ] Write `test_legacy_schemas_stay_four`, `test_model_cannot_supply_context`,
  `test_source_read_is_selected_and_paged`, `test_native_history_rehydration`,
  `test_actual_provider_retry_checks_privacy`, `test_batch_rejection_unchanged`,
  `test_model_cannot_submit_prepared_refs`.
  Assert no artifacts from prose, no new tools without binding/opt-in, source never
  enters durable tool-completion payloads; truncated pages report next_offset.
- [ ] Write `test_legacy_workspace_gate_not_relaxed`: old/unclassified observations
  still require allow_workspace_content. Assert artifact-only receipts don't
  manufacture workspace access; cloud artifact-task mode without narrow source
  disclosure is 403 before any adapter call; local_only remains default.
- [ ] Run these test files and confirm red before making dispatch changes.
- [ ] Implement strict typed definitions/dispatch using trusted ArtifactContext;
  actual-provider permission checks run again before transport. Reuse the current
  approval, budget, fallback and one-action protocol; keep historical provider
  call IDs/content exact during bounded source rehydration. No adapter executes tools.
- [ ] Re-run focused tests plus `tests/test_provider_adapters.py`,
  `tests/test_streaming_providers.py`, `tests/test_router_policy.py`,
  `tests/test_runs.py` and `tests/test_security.py`. Run the full suite as well.

### Task 5: Authenticated APIs And Deterministic Download

**Files:** artifact_routes.py, main.py, run_routes.py;
tests `tests/test_artifact_api.py`, `tests/test_artifact_download.py`.
**Interface:** section5 capability/list/metadata/version/pending-source/download
routes only in F1; source always JSON/text attachments, no preview HTML endpoint.

- [ ] Write cases asserting unauthenticated 401, null/cross-origin 403,
  unknown ID 404, invalid type/path 422, body/quota 413, conflicting receipt 409.
  Prove a route cannot select arbitrary filesystem paths or another action's draft.
  Include streamed oversize/chunked body and compressed-body rejection BEFORE JSON
  allocation, safe cursor validation and bounded page count.
- [ ] Write `test_deterministic_zip_and_exact_bytes`: two exports match digest,
  fixed manifest/order/archive metadata, no absolute/traversal members, safe ASCII
  attachment name, no-store/nosniff/no-referrer and no executable response MIME.
  Assert the manifest identifies the runtime profile/execution risk and exports
  never auto-open. Source exports do not promise standalone browser compatibility.
- [ ] Run tests to red, then register the router before the frontend static mount.
  Read configuration/conversation binding through existing paths; do not widen
  main Host/Origin/cookie/CORS/CSP rules in F1. Return safe constant error codes.
- [ ] Re-run both files and existing API/security regressions. No DELETE/publish
  endpoint, no preview session creation, and no cloud calls in endpoint tests.

### Task 6: Bounded State And Exact Source Review

**Files:** artifact-state.js, artifact-approval.js, activity.js, index.html, sw.js;
tests `tests/artifact-state.test.cjs`, `tests/test_artifact_frontend.py`,
`scripts/smoke_artifact_foundation.py`, `tests/test_artifact_browser.py`.
**Interface:** pure `createState(scope)`, `applyEvent(state,event)`,
`selectVersion(state,id,version)`; source-review controller fetches only the owned
pending draft over authenticated APIs and displays text, never generated DOM.

- [ ] Add Node assertions for out-of-order/duplicate events, wrong conversation,
  missing IDs, pending-vs-created distinction and monotonic immutable heads.
  `assert.equal(state.previewRunning,false)` after replay/reload/selection.
  Retain <=100 artifact metadata items and <=200 diagnostic records; source is
  fetched only for selected review, not copied into localStorage or diagnostics.
- [ ] Run `node --test tests/artifact-state.test.cjs` and the new pytest wrappers;
  confirm initial failure. Build only metadata/source review and C approval wiring.
- [ ] Browser fixture: actual temporary FastAPI/RunStore plus synthetic loopback
  provider emits typed create action; review exact source as text, deny/approve,
  reload, retrieve/download, reject replay. No iframe/QuickJS/source execution.
  Test 1440/1024/768/390 dark/light, keyboard/focus, long source, XSS text, C errors/
  approval visibility in Off mode, original chat and no unexpected requests.
- [ ] Re-run focused Node/pytest/browser tests; require no JS errors, no source
  in saved conversation HTML and no double dispatch. Bump app SW/cache assets
  together; never cache private source/API responses.

### Task 7: F1 Checkpoint And Rollback Rehearsal

**Files:** docs/architecture/STEP_F1_CHECKPOINT.md, progress/handoff/running docs;
test additions `tests/test_artifact_feature_gate.py`, migration/recovery suites.

- [ ] Run the verification commands below with isolated fixtures; inspect actual
  source-review screenshots, receipts/event DB and failure-path evidence.
- [ ] Disable the artifact feature flag and assert legacy chat/agent/startup
  still work, new writes/tools are unavailable, and persisted artifact rows remain
  byte-identical. Re-enable and retrieve the same versions. Rehearse failed
  migration rollback on a disposable DB, not the user's database.
- [ ] Record exact results and all unresolved risks. F1 accepted only with no
  regressions, atomic/replay/privacy proofs, inert source review and deterministic
  downloads. No preview security claims, runtime packages or artifact execution.
- [ ] STOP. Request F1 checkpoint approval before Task8 or any F2 experiment.

## F2: Working HTML/CSS/JavaScript, Separately Approved

### Task 8: Bounded Runtime Feasibility Decision (No Product Vendoring)

**Files:** after explicit authorization, create temporary probe fixtures outside
user data and `docs/architecture/STEP_F2_RUNTIME_DECISION.md`. No production source
edit or package acquisition in the current plan-only pass.

- [ ] Reconfirm F1 checkpoint AND F2 probe authorization; inspect official engine/
  parser/browser APIs and exact candidate licenses/versions before acquisition.
- [ ] Compare conventional isolated-origin browser iframe with the restricted VM
  using the same calculator, filtering expense dashboard and sorting fixtures.
  Test strict no-localhost/no-egress, credential/parent access, message spoofing,
  callback exhaustion and termination. Use local DNS/UDP/TCP canaries or an
  explicitly isolated lab; inability to observe a channel means NOT VERIFIED.
- [ ] Measure shipped bytes, cold start/event latency, required facade operations
  and dependency/update burden. Initial target: <=4 MiB total F2 shipped assets,
  usable preview <=2s and event p95<=100ms on the recorded reference machine.
  These are acceptance targets, not claims or a new model benchmark.
- [ ] Reject a candidate needing APIs outside spec2A or weakening isolation.
  A working screenshot without functional assertions or absence of HTTP logs
  without network canaries is not success. Keep QuickJS only if its benefit is
  demonstrated and bounded; otherwise narrow scope/propose a separately reviewed
  equally enforcing solution. Do not build a general DOM/browser compatibility layer.
- [ ] STOP with measurements, failed tests and chosen dependency hashes/licenses.
  Obtain the user's decision before permanent packages or Tasks9-10. No silent
  conventional-iframe fallback if the VM cannot support a fixture.

### Task 9: Preview Asset Origin And Session Bridge

**Files:** new `backend/api/preview_assets.py`, `backend/core/preview_sessions.py`,
`frontend/preview/renderer.html`, `frontend/preview/renderer.js`,
`frontend/preview-bridge.js`; modify artifact_routes.py/security.py lifecycle hooks
only after approval; tests `tests/test_preview_origin.py`,
`tests/preview-bridge.test.cjs`, `tests/test_preview_messages.py`.

**Interface:** `PreviewSessions.open(id,version)->SessionDescriptor`,
`stop(session_id)->None`; `PreviewBridge.mount(container,descriptor)` exposes
start/stop/resize, no backend/network/clipboard/download RPC to guest content.

- [ ] Red tests: distinct host cookie scope, exact asset allowlist, no source/API
  route on preview origin, failed loopback binding, no credential/referrer/URL
  leaks, spoofed/null-origin sibling frames, old ports/nonces/generations and
  huge/deep/flooded messages. Assert preview source never enters URLs or SW cache.
- [ ] Bind a minimal static-only service on a different loopback host; do NOT
  reuse main app middleware or relax main anti-framing/auth. Apply exact preview
  CSP/parent origin/permissions and sandbox allow-scripts only. Use transferred
  MessageChannel, schema/nonce/source/sequence validation and explicit start.
- [ ] Enforce 16 KiB chunks/32 KiB messages/96 KiB assembly/5s deadline, digest
  verification and one live preview. Close/refresh/version switch kills workers
  and ports. Re-run the three test groups; failure means code-only availability.

### Task 10: Confined Runtime, Broker And Inspector Toolbar

**Files:** new `frontend/preview/runtime-worker.js`, `frontend/preview/dom-broker.js`,
`frontend/preview/content-policy.js`, `frontend/artifact-panel.js`,
`frontend/artifact.css`, `frontend/vendor/artifacts/manifest.json` and approved
assets/licenses; modify shell.js/index.html/sw.js, PrivateAgent.spec/build.py only
for required packaging; tests `tests/test_preview_isolation.py`,
`tests/preview-broker.test.cjs`, `scripts/smoke_artifacts.py`.

**Interface:** worker run/stop/event messages, scalar node IDs only;
`ArtifactPanel.open(id,version)`, `close()`, `setView('preview'|'code')` reuse the
existing inspector; do not change Context's stored width. F2 source view is read-only.

- [ ] Write failing capability/negative tests for EVERY spec2A supported tag,
  property, selector, form/event, dynamic update, timer and unsupported API.
  Add prototype/constructor/host-handle escapes, AST encoded URL/Raw nodes,
  raw DOMParser side effects, loopback/WebRTC/DNS canaries and CPU/heap abuse.
- [ ] Only after Task8 approval, vendor pinned QuickJS/parser assets with license,
  upstream version/hash/build recipe and no runtime CDN. Parse inert HTML/CSS
  before DOM creation; callbacks stay VM handles, never native object references.
- [ ] Implement only the finite facade/2D canvas surface. Enforce heap32 MiB,
  stack512 KiB, init2s CPU/5s wall, callback100ms and total250ms CPU/s,
  heartbeat3s, 100 timers, interval16ms, 5,000 nodes/depth32/text200 KiB,
  10,000 mutations/s, CSS256 rules/8 selectors/depth4/functions4.
  Canvas uses the closed spec2A operation/property set, <=2048 per dimension,
  <=2 million pixels and state stack16; no readback/arbitrary context methods.
  Worker termination must stop overruns without marking the attempt successful.
- [ ] Assert calculator changes results, expense inputs filter/totals, sorting
  Start/Step/Reset updates real state/canvas and responsive form submit remains
  local. Implement working Preview/Code/Copy/Download/Refresh/Close only; unsupported
  APIs keep source with compatibility error. No static F2 substitute or module loader.
- [ ] Test missing assets, slow messages, hidden timers/reduced motion and restart,
  inspector resize/mobile preview use. Ship only after F2 security/interaction/
  limits and B/C/E regressions pass. Record known limits and STOP for F2 approval.

## F3: Interactive Charts And SVG Diagrams

### Task 11: Validated Data Renderers And Export

**Files:** new `frontend/preview/charts.js`, `frontend/preview/diagrams.js`,
approved vendor assets; extend artifact_models.py/content-policy.js/renderer.js;
tests `tests/test_artifact_visual_schemas.py`, `tests/artifact-visuals.test.cjs`,
chart/diagram fixtures in smoke_artifacts.py.

- [ ] Red tests: >8 series/>1,000 points/non-finite numbers, >100 nodes/>200 edges,
  HTML/link/directive/handler/config injection and unsafe SVG rejected. Assert
  chart/diagram types remain rejected before F3 enablement.
- [ ] After dependency review/approval, add only trusted Chart.js/Mermaid adapters
  behind spec2A create/update/onSelect/destroy JSON interfaces. No guest library
  imports/plugins, arbitrary configs or raw model SVG/Mermaid execution.
- [ ] Assert tooltip/legend/selection/data update actually work; diagram node
  selection/keyboard focus/fit-to-view work. Validate labels, sanitize SVG and
  export exact chart PNG/diagram SVG through explicit trusted UI actions.
- [ ] Re-run security/runtime/browser regressions, capture responsive evidence and
  document limitations. STOP at F3; never expand the host API silently.

## F4: Iterative Edits And Immutable History

### Task 12: Optimistic Version Commands And Typed Updates

**Files:** artifact_models.py/artifact_store.py/artifact_service.py/artifact_routes.py,
tool_registry.py/runs.py; tests `tests/test_artifact_versions.py`,
`tests/test_artifact_version_api.py`.

- [ ] Red tests assert competing expected_version updates yield one new head and
  one409, same request/action receipt is idempotent, altered replay409, restore
  without confirmation denied, restore creates a new head without deleting rows.
- [ ] Enable artifact_update only in F4. Add authenticated direct-user version/
  restore APIs with request IDs, expected head, confirmation and origin audit;
  model updates retain exact typed write approval and disclosure scopes.
- [ ] Re-run crash/quota/auth/privacy tests for every new mutation. No broad patch
  language, user-selected filesystem path, automatic merge or source execution.

### Task 13: Source Editor, Diff And History Controls

**Files:** new `frontend/artifact-editor.js`; extend artifact-state.js/panel.js/css;
tests `tests/artifact-editor.test.cjs`, smoke_artifacts.py.

- [ ] Red tests for version selection/retained selection, text-safe diff/XSS,
  editor buffer surviving409, confirmed restore, download-by-selected-version,
  preview termination on switch and no auto-execution on Save/reload.
- [ ] Add plain text file/JSON editor, explicit Save as new version, Version/Diff
  and Restore controls only now. Shared IDs persist across user/model edits.
  Preview remains bound to immutable version/digest; restart requires user action.
- [ ] Verify chart graph JSON validation/editing; do not claim a visual drag graph
  editor. Run full regression, report F4 and STOP for approval.

## F5: Chat Integration And Premium Polish

### Task 14: Durable Composer Mode, Reconnect And Responsive Inspector

**Files:** app.js/workspace.js/activity.js/shell.js/index.html/artifact-panel.js/css,
plus existing event/schema helpers; tests `tests/artifact-integration.test.cjs`,
`tests/test_artifact_chat.py`, smoke_artifacts.py, existing smoke_shell.py.

- [ ] Red tests for ordinary prose not generating artifacts, explicit task mode,
  source-disclosure denial, wrong-conversation links, selected version follow-up,
  duplicate/reordered SSE, terminal-run external edits and reload without execution.
- [ ] Add composer opt-in routed through existing durable runs, real metadata
  cards and explicit Open/Preview. Keep source/iframe outside #messages and legacy
  history HTML. Reconcile terminal heads on focus/read, not fake C reconnections.
- [ ] Extend existing inspector Context/Artifact modes, independent artifact width
  360-960px with >=360px remaining chat; use Conversation/Artifact tabs when split
  does not fit. Preserve mounted conversation/composer, context width and focus.
- [ ] Verify 1440/1024/768/390 dark/light, keyboard/focus/accessible frame title,
  reduced motion, resizing, long chats/outputs, single worker disposal and no
  layout shift from streaming. Inspect actual interactive screenshots and record
  limits; don't claim complete WCAG/security/production-load certification.
- [ ] Run all existing/new tests and checkpoint documentation. STOP at F5;
  advanced harness work, publishing and runtime compatibility expansions need
  separate authorization.

## Verification Commands And Evidence

Use the known Python environment from docs/RUNNING.md (currently
`C:/Users/SKV/.conda/envs/py310/python.exe`) and existing Node/Edge/Playwright.
For every implementation task, prove the new test fails for the missing behavior,
then passes after the change. New test files above must exist before invoking them.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
& 'C:/Users/SKV/.conda/envs/py310/python.exe' -m pytest -q
node --test tests/activity-state.test.cjs tests/artifact-state.test.cjs
node --check frontend/app.js
node --check frontend/shell.js
python -m compileall -q backend scripts
python scripts/smoke_workspace.py
python scripts/smoke_activity.py
git diff --check
git diff --numstat -- plugins/skills/humanizer
```

Run additional phase-specific Node/browser/isolation files after they exist.
Use temporary local fixtures/DBs; no inference at configured real providers.
Report counts/failures/skips/warnings, exact browser/platform versions, model/API
request count (zero real inference unless separately authorized), screenshots,
canary instrumentation coverage and residual risk. Numbers from E/F preflight
are not substituted for F1-F5 results. No F2 security tests have run yet.

## Rollback And Failure Containment

- During a failing migration, SQLite rolls back the additive transaction; old
  tables remain intact. A failed migration disables artifact capability and
  surfaces a safe startup error for that feature, not partial schema use.
- Operational rollback: disable PRIVATE_AGENT_ARTIFACTS_ENABLED, stop preview
  sessions/workers, close/revoke ports and remove tool exposure. Keep all DB rows,
  versions, drafts, conversations and user files. Do not reset the worktree.
- Roll back frontend integration as a reviewed minimal patch limited to these
  task-owned changes; preserve C/E and unrelated edits. Coordinate SW asset
  version changes so the disabled runtime is not silently resurrected by cache.
- No automatic downgrade to an old binary against a newer DB. Use a tested
  compatible disabled-feature build or a separately authorized restore from a
  user-approved SQLite backup; never overwrite/delete current data automatically.
- A renderer/library regression disables preview, retaining source/history and
  authenticated downloads. Rollback NEVER switches to less isolated execution.

## Acceptance And Review State

Coverage reviewed: spec1-6 -> F1 tasks1-7; spec2A/2B/7/9 -> F2 tasks8-10;
visual schemas -> F3 task11; versions/restore -> F4 tasks12-13;
chat/premium/accessibility/replay -> F5 task14. All tasks inherit quotas,
authentication, privacy, lifecycle, tests and rollback requirements. Spec2A is
the capability ceiling; implementation must not invent missing browser features.

F1-only execution is recorded above and in its checkpoint. Dependency versions/
hashes are intentionally selected ONLY in a separately approved F2 evidence decision,
not guessed or installed in F1. No runtime maintenance cost or sandbox property
has been experimentally proven. STOP at F1; its checkpoint approval is mandatory
before the F2 comparison itself.
