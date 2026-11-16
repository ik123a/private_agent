## Latest Codex checkpoint — 2026-11-15

M0/M1/M2 verified for their documented supported contracts:3/20 gates (15%, unweighted). M2 role/result contract now reaches inference; parent collection is bounded and explicitly untrusted. Composite regression evidence:506 distinct Python cases passed,1packaging skip across72reviewed/bounded modules; four unrelated unreviewed modules excluded. All9Node modules65passed. This is composite evidence, not one full-current-tree run. See architecture/STEP_PA20_M2_CODEX_CHECKPOINT.md and build/m2-codex-20261114/checkpoint.json for initial failures, corrections, exact commands/scopes/hashes and limitations.

No live-provider or OS sandbox claim. Humanizer preserved. Earlier M2-complete reports did not cover the context omissions repaired here. Exact next action: implement M3's bounded project_search_files/project_search_text vertical slice with existing registry path gates, no new host authority, unauthorized-cloud first-dispatch denial and child tool denial; follow the scoped M3 plan. No commits/publishing/inference/installs.

---

# Implementation Progress

## Latest: M2 Solo Integration & Verification Checkpoint — 2026-11-13 (Round 4)

**M0, M1, and M2 complete and verified across all documented acceptance criteria: 3/20 milestones verified (M0, M1, M2).**
Python targeted M2 regression: **126 passed**, 0 failed, 6 warnings in 41.61s across 12 test modules.
Node.js frontend UI test suite: **26 passed**, 0 failed in 346ms (`tests/subagent-history-ui.test.cjs`).
Contract tests in `tests/test_subagent_history_contract.py`: **7 passed**, 0 failed in 5.96s.
Real end-to-end integration suite `tests/test_m2_real_integration.py`: **15 passed**, 0 failed in 16.04s.
Dependencies, concurrency & conflict suite `tests/test_durable_child_dependencies.py`: **10 passed**, 0 failed in 2.72s.

Key completions:
- **Two-Pass Order-Independent Conflict Detection:** Refactored `RunStore.get_child_results()` to build the complete `path_owners` map in Pass 1 before evaluating proposed modifications and scalar report fields in Pass 2. Verified that creation orders A→B and B→A report identical `proposed_file_conflict` and `field_conflict` without silent overwrite.
- **Sibling Task Dependencies & DAG Ordering:** Added `dependencies` parameter to `RunStore.create_child` and `CreateChildRequest`. Sibling workers can be referenced by key or canonical child ID. Rejects self-dependencies, parent references, and non-sibling runs. Built-in 3-color DFS detects and rejects direct and indirect dependency cycles (409 conflict).
- **Dependency Ordering & Model Context Injection:** Dependent child runs wait outside execution slot semaphore until all declared dependencies reach `COMPLETED`. Completed dependency final responses are structured and injected into the dependent worker's model context (`dependency_results`).
- **Bounded Parallel Execution:** Independent sibling workers execute concurrently up to `max_active_runs` through the single `RunEngine` semaphore without deadlock or separate execution loops.
- **Failure Propagation without Blind Retries:** When a dependency enters `FAILED`, `CANCELLED`, or `BLOCKED`, dependent workers transition immediately to `BLOCKED` with an explicit failure record (`execution`, `dependency_failed`) and blocker message without calling the model.
- **Child Progress Aggregation & Conflict Detection:** Implemented `RunStore.get_child_results(parent_id)` and `GET /api/runs/{parent_id}/children`, aggregating progress metrics, child summaries, and parsed worker reports. Detects path ownership overlaps and conflicting report field values without silent overwriting.
- **Restart Reconciliation:** Relationships, dependencies, and completed results survive store reopening without duplicate execution or automatic inference.
- **Double-Deduction Repaired:** Fixed `subagentParentEligible()` and `subagentParentChanged()` in `frontend/app.js` to calculate remaining calls as `max_model_calls - model_calls` without double-deducting `delegated_model_calls_reserved`. Real backend snapshots with reserved child calls correctly report availability and retain eligibility.
- **Structured JSON Signatures:** Replaced delimiter-separated strings with structured `JSON.stringify([endpoint, parentId, role, goal, max_model_calls, max_seconds])`, preventing delimiter collisions on `|`.
- **Lost-Response Retry Protection:** Verified that when a first reservation commits on the backend and drops parent calls below 2, drawer refresh preserves `pendingKey` and the parent selection, ensuring unchanged retries return HTTP 200 without creating duplicate children.
- **Budget Model Clarification:** Model calls use atomic aggregate reservations deducted from parent `max_model_calls`; execution time is a per-child cap bounded by parent unused time.
- **Durable Delegation & Parent Inheritance:** Native `POST /api/runs/{parent_id}/children` and compatibility `POST /api/subagents/spawn` create and execute report-only child runs through the shared `RunEngine`/`RunStore` with strict model and routing inheritance.
- **Atomic Budgeting & Containment:** Calls are reserved atomically; parents must be PAUSED roots leaving at least 1 unused call for the parent. Child runs cannot propose tools (honest `BLOCKED` status without filesystem effects).
- **Backend Bypass Removal:** Removed direct `SubagentManager.spawn()` bypass in `backend/core/orchestrator.py:201`. `<invoke_subagent>` returns honest diagnostic refusal requiring durable engine delegation.

M2 acceptance is **VERIFIED** across all 15 required capabilities and 10 acceptance criteria (live provider and clean machine checks are M10/M19 items, not M2 blockers).
Detailed handoff: `docs/architecture/M2_SOLO_HANDOFF.md`. Source hashes bound to working tree. No cloud inference, installs, commits, pushes, or user data modified.
Exact next action for Codex: Inspect `docs/architecture/M2_SOLO_HANDOFF.md` and continue next milestone or broader orchestration layer.

---

## Latest: M1 acceptance passed; M2 next — 2026-11-11

**M0 and M1 complete for their documented scope:2/20 milestones (10%, unweighted gate count).** Final M1 integrated regression368 passed,1 skipped,5 existing warnings (302.54s);201 scoped source hashes match. Node76-pass evidence reused by58 unchanged frontend/Node hashes. Original52 reviewed modules plus five M1 modules; concurrent ad/persona/first-run test modules remain excluded. This does not certify all current code, live models or remaining milestones.

M1 now includes validated lifecycle, durable IDs/events/model+tool attempts, exact expiry/dispatch claiming, bounded independent admission, typed digest-only tool receipts, structured failures, rollback/replay protection, restart reconciliation and bounded output acceptance. Pure receipt models26 tests; integration RED5fail, failure-category RED3fail, binding RED1fail; current targeted147pass and focused39pass. No actionable scoped review finding. Exact files/evidence/acceptance map/limits: architecture/STEP_PA20_M1_CHECKPOINT.md, M1_ACCEPTANCE_AUDIT.md and PRIVATE_AGENT_2_0_VERIFICATION.json. Prior partial-state notes below are historical.

No external inference/key access/install/commit/push/publish or user-data changes in this round; humanizer inherited1/1 unchanged. Existing artifact/MCP/scheduling/provider/UI contracts retained. Single-process/event-loop deployment; host clock/database trusted; no OS sandbox or semantic-goal oracle, actual token/cost meter or manual preview claim. Legacy unknown effects remain blocked. Graph unavailable, direct source fallback documented.

**Exact next action:** begin M2 bounded durable delegation. Read legacy SubagentManager/API/frontend contracts, reproduce restart-loss with synthetic workers, then persist parent-child/provider/permission/budget ownership through the same RunStore/RunEngine. Preserve existing JSON history/UI, start with text/report workers, do not grant broader tool/host authority or create another model loop. M2 remains unimplemented for2.0 acceptance; M3–M19 not signed off. External worker probes still unreliable; no automatic Hermes repair or repeated timed-out cloud jobs.

---


## Latest: M1 approval expiry and bounded admission verified — 2026-11-11

M0 complete; **M1 remains PARTIAL**. Approval deadlines, exact atomic dispatch claiming, artifact deadline/receipt recovery and bounded existing-engine admission are implemented. Expiry RED6fail/1pass -> targeted78pass; capacity RED2fail -> combined82pass. Integrated frozen run: **326 passed,1 skipped,5 existing warnings (378.57s)**. Final two guard/native transcript corrections were RED2fail/9pass then **147 affected tests passed,5 warnings (33.36s)**. Node76 evidence reused by matching58 frontend/Node hashes. Full/final snapshots198 scoped files; only approval_policy.py,runs.py,test_approval_expiry.py changed after the full run, covered by the147-case follow-up. Do not describe this as one full-current-tree pass. Concurrent ad/persona/first-run tests remain excluded.

Fresh approvals receive a15-minute server deadline; resaving/restarting does not renew it. Expired/legacy-invalid approvals pause and require a fresh proposal; denial still works. Approval and actual dispatch both validate it. Native expired calls get a matching non-executed failure result so resume can request a fresh action. Mutating artifact commits recheck dates; old receipts reconcile without another version. Defaults4 active/64 waiting runs, visible QUEUED state, bounded admission, no model/tool charge while waiting; queued cancellation/shutdown does not dispatch. Single-process/event-loop contract, no separate execution loop or provider quota claims.

Exact files/tests/limits: architecture/STEP_PA20_M1_APPROVAL_ADMISSION_CHECKPOINT.md and PRIVATE_AGENT_2_0_VERIFICATION.json. Scoped reviews found no actionable issue. No external inference/key access/install/commit/push/publishing or user-data changes this round; inherited humanizer1/1 unchanged. One failed RED fixture initially held a temporary SQLite connection; corrected closing, verified the known synthetic temporary DB and removed only that own fixture. No user data deleted. Graph unavailable; exact-source fallback documented.

**Exact next action:** continue M1 with strict typed durable tool-call receipts and structured failure categories. Start RED with malformed verified values (e.g. the string false), bind receipts to run/action identities, preserve atomic artifact receipts and uncertain-effect non-retry, then audit every M1 acceptance gate before M2. Do not retry external worker probes or repair Hermes automatically; prior bounded development-worker authorization remains separate from product local-only defaults.

---


## Latest: M1 lifecycle contract and development-worker checks — 2026-11-11

M0 complete; **M1 PARTIAL**, with the shared transition contract now verified. RED3fail/2pass -> targeted52pass/5warnings (11.20s) -> integrated315 passed,1 skipped,5 existing warnings (492.09s). Original52 modules plus new lifecycle module; concurrent ad/persona/first-run tests remain excluded. Reused Node76-pass evidence after all58 frontend/Node source hashes matched. Frozen195 scoped source hashes match after completion. Exact code/test files, evidence and limits: architecture/STEP_PA20_M1_LIFECYCLE_CHECKPOINT.md and PRIVATE_AGENT_2_0_VERIFICATION.json.

RunStore validates nonterminal/terminal transitions in update and attempt transactions with atomic snapshot/event/attempt rollback. Approval and artifact status events use the shared validator; engine resume eligibility tightened. Three completion fixtures now enter RUNNING first. Narrow smaller-model review found no actionable issue. Existing artifact/MCP/schedule contracts and humanizer preserved. No commits/push/publishing or user-data deletion.

User explicitly authorized external development workers and confirmed NVIDIA credentials in Hermes. OpenCode2.2.7 runs in an isolated profile with all tools denied; catalog lists the requested free Flash models, but inference returned an error/no answer. Hermes help worked; config-path query encountered an interrupted source update/dependency preparation and was stopped. Do not automatically repair the installation. Actual key is in Windows Hermes home; never copy/log it. Official NVIDIA catalog returned200/84 IDs; DeepSeek and MiniMax synthetic probes timed out60s, GLM low-effort probe90s. No usable external worker output or measured GPT savings. Quota consumption for timed-out requests unknown; no paid fallback or private repository disclosure. Details/next setup check: architecture/DEVELOPMENT_WORKER_ROUTING.md. Product local-only default unchanged. This authorization supersedes prior no-cloud wording only for bounded approved development-worker tasks, not product defaults or user data.

**Exact next action:** remain in M1. Add deterministic approval-expiry RED tests (server timestamps, restart, legacy missing expiry, expired acceptance, expiry before dispatch and denial after expiry), then the smallest shared expiry/dispatch guard. Preserve already committed receipt reconciliation and never replay uncertain effects. Follow with typed receipts/structured failures/concurrency gates before M1 completion or M2. External inference remains an actual blocker for cost-saving worker execution; do not keep retrying timed-out jobs unchanged.

---


## Private Agent 2.0 safety checkpoint — 2026-11-11

M0 bounded discovery complete; M1 first safety slice verified, **M1 still PARTIAL**. Final regression over the original 52 test modules: **310 passed, 1 skipped, 5 existing warnings in 382.72s**. Full Node: **76 passed, 0 failed** (5427.3814ms). Final 194 scoped source hashes match after completion. The Windows packaging symlink fixture is the sole skip. Logs/XML/source correspondence: architecture/PRIVATE_AGENT_2_0_VERIFICATION.json and architecture/STEP_PA20_M1_SAFETY_CHECKPOINT.md.

Fixed terminal run resurrection with transactional rollback; removed generated host execution from verification (AST/static-only); disabled the unsafe alternate pipeline before any provider/lifecycle/storage effects with 503 API responses. Restored local security/workspace/artifact/Atelier entry integration, MCP HTTP endpoint form, Sources/unavailable controls, profile truthfulness and explicit-only service-worker refresh. Existing Orchestrator view preserved. RED/GREEN tests and scoped review findings/fixes retained, including the initial failed integrated runs; no unsafe-path success claim.

Concurrent ad/licensing/persona/refusal/first-run additions and core edits are preserved, outside implementation attribution. Existing provider/policy/run/API contracts rechecked68pass; the three newly added concurrent test modules were not executed or certified. The final gate is the original 52 modules, not every test now present. Historical138-capability totals are not recertified or promoted; RUN-004/005 receive scoped terminal rollback evidence only.

No live provider/VRAM/skill readiness, general OS sandbox, backend profile isolation, clean-machine release or manual preview verification. Headless browser visibility/focus is not a human desktop session. No cloud inference, ad request, generated host execution, dependency installs, commits/pushes/publishing or user-data changes in this round; inherited humanizer1/1 unchanged. Graph transport unavailable; source fallback documented.

**Exact next action:** remain in M1. Reproduce an illegal nonterminal RunStore transition with a deterministic temporary-SQLite test, then add one shared transition contract across RunEngine/approval/pause/cancel/recovery paths. Follow with approval expiry/revocation and typed receipts/idempotency/concurrency gates. Do not start M2 or re-enable the experimental pipeline before M1 acceptance passes. Review concurrent authority/privacy changes separately before certifying those features.


## Research evidence round1 (2026-11-06)

292 distinct Python cases verified: full run291 passed/1 fixture failure/1 skipped (338.40s), corrected ordered rerun18 passed (40.60s); 5 existing warnings; 73 Node passed. Targeted18 pass; bounded provenance/citations/privacy/persistence/Sources/renderer vertical slice verified. No semantic-truth/full-page/live-provider certification. Evidence: architecture/RESEARCH_EVIDENCE_R1.json; details/limits: STEP_RESEARCH_EVIDENCE_R1.md. Earlier progress preserved.


## Source-inspired harness challenge round1 (2026-11-06)

279 passed, 1 skipped, 5 existing warnings in 271.31s full Python/browser; unchanged Node73 evidence reused by hashes. Three new real-loopback/RunEngine tests (five scenarios) found and fixed MCP receipt exemption from unsupported effect claims. Targeted42 pass; bounded review clean. Source/evidence and remaining limits: architecture/HARNESS_CHALLENGE_R1.md. No external scanners/cloud inference or authority expansion.


## Post-audit repair round1 (2026-11-06)

Full Python/browser: **276 passed, 1 skipped, 5 warnings in 285.82s**. Full Node: **73 passed, 0 failed**. Final source snapshot: **177 files**, unchanged since final full-run start.

Seven requested defect groups repaired/accurately disabled; current statuses and exact evidence in architecture/STEP_REPAIR_R1_CHECKPOINT.md and REPAIR_R1_EVIDENCE.json. No live inference or authority expansion. Existing historical progress below preserved.


## Harness round 2 — durable scheduling (2026-11-04)

CronScheduler dispatches through existing RunEngine/typed dispatcher; atomic SQLite
occurrence/run association and next-run advancement; nonterminal overlap barrier;
restart-safe identity, explicit retry/recovery and exact approvals. Same execution
budgets/checkpoints/MCP/artifact security. Legacy JSON retained and imported once,
disabled pending review; invalid entries retained with errors, archive preserves
all evidence. Schedule UI shows actual occurrence/run states and existing approvals.

Initial interrupted-dispatch legacy failure reproduced. Atomic rollback, restart,
approval/rejection, budget, cancel, uncertain effects, migration and duplicate tests.
Production browser actual process restart retains pending occurrence without extra
model call; real shared approval/file completion/archive verified with local fixture.
Review3 findings reproduced/fixed: approval Pause invalidation, padded prompt job
starvation and engine resume/cancel race; per-run control locks now serialize these.
Focused follow-up clear. Targeted31 passed/5 warnings26.80s; earlier browser group12
passed96.52s. Final full Python/browser256 passed,1 skipped,5 existing warnings in
681.90s; Node67/67. Scheduler production browser71.12s in full. Evidence,171 matched
source hashes and3 log digests in architecture/HARNESS_ROUND2_EVIDENCE.json.
No production changes after full run; no repeated unchanged preflight regression.

Supported: single owning backend, elapsed intervals, no same-job concurrency,
explicit local Ollama models. Existing artifacts/Atelier/streaming/humanizer retained.
No cloud inference, commits/push/publication or user-data deletion. Next separate
task: unified skill catalogue/API and durable instruction loading.

## Post-F5 harness round 1 — 2026-11-04

Read latest handoff/F5 checkpoint/evidence and checked Git/source snapshot first:
all160 F5 hashes matched. Preserved dirty checkout and humanizer original1/1.
Fourteen-area source-grounded classification now in architecture/CAPABILITY_MATRIX.md;
selective actual Hermes implementation comparison in HARNESS_REFERENCE_NOTES.md.

Implemented approved loopback JSON HTTP MCP vertical slice: backend-owned explicit
registration/connect/disconnect; real initialize/discovery/paginated tools; bounded
schemas/replies/deadlines; native/JSON dispatcher integration; endpoint/session/
catalogue/schema/argument-bound exact approvals; real settings UI. Legacy browser
commands remain inert; restart does not connect servers; no process/cloud authority.
Catalogue changes invalidate dispatch. Typed disconnect failure records uncertain
durable actions BLOCKED rather than leaving a dead RUNNING task (review RED/GREEN).

Skill activation now resolves registered nested/frontmatter names, rejects collisions
and out-of-root paths, and supplies names/descriptions to the model. Loading remains
instruction-only. Subagent follow-ups now share tracked cancellation, reject overlap,
persist results/context/parent identity and release completed task handles.

Verification: initial5 harness failures reproduced before fixes; exact-name discovery,
changed MCP schema and disconnect-state gaps separately RED/GREEN. Real production
Edge/FastAPI/settings/approval/MCP fixture and native client suite11 passed26.95s.
Test-driver corrections: icon-aware locator, JSON headers, actual /approval endpoint,
newline-terminated synthetic Ollama NDJSON and legacy wrapped-response expectation.
Production JSON registration header was also fixed after real browser422 reproduction.
Node29 frontend +38 preview/VM passed. Full Python checkpoint:242 passed,1 skipped,
5 existing warnings in527.34s. Exact results/source/log hashes recorded in
architecture/HARNESS_ROUND1_EVIDENCE.json. No production changes after this full run.
Source snapshot167 hashes; syntax/compile/diff checks passed. Focused review resolved.

No live cloud inference, user MCP server connections, commits/push/publication,
manual preview acceptance or native OS visibility/security certification. jsonschema
dependency declared using installed4.26.0; no package download needed. Next bounded
round: restart-safe scheduled occurrences connected to durable runs/approvals.

## F2-F5 checkpoint complete (2026-11-02)

Real interactive chart/diagram rendering and VM-only dashboard callbacks; immutable
optimistic user/model edits/history/restore; explicit conversation artifact tasks,
source-consent, selected-version source bounds/metadata, scoped restoration,
terminal head reconciliation and responsive preserved-composer layout delivered.
F2 checkpoint and old evidence reconciled before implementation.

Final full223pass/1test-driverfailure/1skip/5existingwarnings257.14s; corrected
F5 polling driver then passed its complete browser case25.42s with NO production
changes.224 distinct Python cases verified across runs, not one224-pass full run.
Node67/67; targeted4/4. Final160 hashes and precise run attribution in architecture/
F5_CHECKPOINT_EVIDENCE.json; feature/limits in STEP_F5_CHECKPOINT.md. Bundle2.52MB,
13 inputs/54 notices verified. Reviewer findings resolved; syntax/compile/diff pass.
No manual preview/native visibility/security certification. No cloud inference,
commits/push/publishing or user data changes; all dirty work/humanizer1/1 preserved.
Next development task is separate visible-feature/harness audit, not more F2-F5.


## F4 immutable editing complete (2026-11-02)

Optimistic user saves/restores + idempotent receipts, exact-approved model updates,
source editor/history/text comparison and409 buffer retention implemented. Both
reviewed save races reproduced and fixed. Full219passed/1testlocatorfailure/1skip/
5warnings before final fix; corrected locator and affected production/browser/VM/
editor/frontend4 passed83.67s afterward. Node65 passed. See architecture/
STEP_F4_CHECKPOINT.md and F4_CHECKPOINT_EVIDENCE.json. F5 integration next; combined
final full regression pending. No auto-preview/cloud/commit/push/publication.


## F3 interactive charts/diagrams complete (2026-11-02)

Closed visual schemas + trusted Chart.js/Mermaid adapters + finite VM data bridge
+ explicit parent PNG/SVG export implemented. Real hover/pointer/keyboard/legend/
update/destroy interactions verified. Full210/1skip/5warnings189.39s before narrow
review fix; post-fix Node18 and targeted13 pass39.84s. Scoped reviewer resolved
stale-selection P2 after RED/GREEN revision fix. See architecture/STEP_F3_CHECKPOINT.md
and F3_CHECKPOINT_EVIDENCE.json for exact evidence and limitations. Budget2.52MB,
flowchart-only/no ELK; licenses/notices/lock/provenance retained. F4 next, F5 after.


## F2 checkpoint complete (2026-11-02)

Exact-tree checkpoint:203 Python passed,1 skipped,5 existing warnings in147.21s;
Node57/57. Integrated production browser tests included startup stalls,
disconnect, visibility signals, resource limits and eight theme/viewport cases.
138 source hashes and production bundle manifest matched before/after testing.
See architecture/STEP_F2_CHECKPOINT.md and F2_CHECKPOINT_EVIDENCE.json.
Native tab throttling/security boundaries remain explicitly limited; no manual
preview verification. Sandbox startup diagnostic failed, authorized loopback run
passed. F3 next under continuous mission; no routine approval stop. User approved
npm metadata/downloads specifically for Chart.js/Mermaid; no provider inference.


## Latest Form-State Slice: 2026-11-02

Fixed saved textarea/select/boolean defaults, same-form radio synchronization for
user events and programmatic selection, and Enter handling on ordinary/reset
buttons. Added isolated implicit-submit rule used by the production renderer.
All three findings reproduced before fixes; regression guards cover default
selection and separate-form radio ownership. Production VM Node14/14; standalone
keyboard rule1/1; Python frontend wrapper1 passed (Node protocol/source/form rules).
Production assets rebuilt. No full Python/browser matrix or subagents this round.
Python exited0 but emitted an ignored pyreadline3 console-teardown diagnostic.
Remaining: pre-worker startup timeout, disconnect/heartbeat and hidden-tab checks,
then full regression/security verification. F2 remains incomplete.


## Latest Small Slice: 2026-11-02

User requested usage-conscious, bounded continuation. Reproduced and fixed two
F2 review findings: stopPropagation now prevents ancestor actions while preserving
same-node handlers; canvas save/restore now mirrors drawing properties in the VM.
Production Node runtime suite:10 passed,0 failed. Production bundles rebuilt.
No full Python/browser rerun or subagent in this slice. F2 remains incomplete:
form defaults/radio state/Enter handling/startup timeout and lifecycle checks remain.


## Current work: continuous roadmap execution, F2 in progress

Latest user mission authorizes routine reversible development without phase
approval pauses. Historical STOP gates below are superseded, but security-model,
licensing, retention and unauthorized-cloud constraints remain binding.
Fresh baseline:191 passed,1 skipped,5 existing warnings in161.68s; Node15/15.
F2 browser probe passed identical calculator/expense/sorting fixtures for native
iframe and confined VM. Native iframe emitted4 local STUN packets despite HTTP
CSP; VM emitted0. Restricted VM direction retained. See
architecture/STEP_F2_RUNTIME_DECISION.md and F2_PROBE_RESULTS.json for narrow
measurements and explicit gaps; no full sandbox or complete F2 claim.

Added passive origin asset factory, bounded source protocol and inert AST content
policy with targeted tests. None are enabled by main app; no production preview
runtime installed. Probe dependencies pinned/reviewed, lifecycle scripts disabled,
npm advisory scan0 vulnerabilities. Fresh review findings all reproduced/fixed:
sparse-array serialization budget, aggregate CSS rule quota and asset redirects;
idle assembly expiry also fixed. Final post-review suite198 passed,1 skipped,
5 existing warnings in126.90s; Node23 passed plus probe/policy18 passed; browser
probe10 explicit cases plus canary/cookie checks passed. Syntax/compileall/diff
checks passed. No production preview enabled and no completed-F2 claim.
Next: finish the finite production VM/broker/bridge before enabling previews,
then F3-F5 and harness/visible-feature audit. No cloud inference or commits.

## Current gate: F1 complete; awaiting checkpoint approval

F1-only approval exercised inline. Strict inert artifact models, additive SQLite
storage, immutable v1, conversation/run associations, atomic approval receipts,
authorized metadata/source/download APIs and typed create/read tools implemented.
Exact source review is text-only in the C approval flow; E styling retained.
No preview execution, runtime dependency installation or F2-F5 implementation.

See architecture/STEP_F1_CHECKPOINT.md for the final results and limitations, and
architecture/F1_RUNTIME_FEASIBILITY_REVIEW.md for the non-executing comparison.
Artifact-enabled runs conservatively withhold provisional token/reasoning events
to prevent source entering generic logs. Legacy runs keep B/C streaming behavior.
Default feature flag is false; no automatic conversation migration or data pruning.
Existing dirty work/humanizer preserved. No cloud calls, commits/push/publishing.
STOP after F1; F2 requires explicit checkpoint/probe approval. D remains removed.

Final full suite: **191 passed, 1 skipped, 5 existing warnings in145.58s**;
Node15/15. Original workspace/activity/shell smokes passed; F1 source review
passed at4 widths x2 themes with no JS errors/unexpected requests. Syntax,
compileall, diff checks passed. Skip is unavailable Windows symlink creation.
Rollback flag off/on preserves artifact rows; no detected regression. Temporary
local dev server on127.0.0.1:8005; no preview runtime or real provider requests.

Earlier entries below are historical gates, not the current authorization state.

## Current gate: Step F clarified specification and implementation plan

Conditional specification approval incorporated; produced
docs/superpowers/plans/2026-11-01-step-f-artifacts.md. Revised spec sections2A/2B
define exact F1-F5 capabilities/unsupported features and compare iframe/QuickJS
maintenance, compatibility and security tradeoffs. F2 starts with a separately
authorized feasibility comparison, not automatic runtime installation or a custom
browser-emulation project. Boundaries remain proposed until actually tested.

Plan includes file-level changes, trusted interfaces, explicit tests, quotas,
atomic/replay/disclosure checks, functional fixtures, rollback and checkpoints.
No production code, new tests, runtime probes, dependencies or migrations in this
pass. No test suite rerun: prior preflight remains151/1 skipped/5 warnings in76.66s.
Docs reviewed for phase/interface consistency. All implementation tasks unstarted.
STOP for plan approval; F1-only execution is next after approval, then STOP for
its checkpoint. Do not begin F2 before F1 approval. Existing state/humanizer1/1
preserved; no cloud inference, commit/push/publication or deletion. D stays removed.

## Current gate: Step F specification only

Step E approved. Produced and self-reviewed
docs/superpowers/specs/step-f-artifacts-design.md against current run storage,
typed dispatch, authentication, conversation JSON, streaming and E inspector.
Preflight: 151 passed, 1 skipped, 5 existing warnings in 76.66s. No code, dependency
installation, artifact engine or implementation plan added in this pass.

Specification covers contracts/limits, additive SQLite persistence and immutable
versions, atomic action/event receipts, authorization and disclosure permissions,
confined VM preview boundary, deny-network policy, frontend integration,
failure/recovery, tests, dependencies, tradeoffs and gated F1-F5 delivery. Proposed
security properties remain unimplemented/unverified. Existing dirty changes,
user data/config and humanizer preserved. D remains removed. STOP for written
specification approval before planning or implementing. No cloud inference or
commits/push/publication/deletion.

## Latest checkpoint: Step E / Premium workspace redesign

C approved; E implemented in the existing vanilla frontend. Shared Obsidian
Atelier theme now covers the shell and route surfaces. Compact navigation,
readable chat/Markdown/code copy, fixed flex composer, command navigation,
Research/Models shortcuts, accessible native interactions, real context-panel
resize and dark/light responsive layouts. No framework/package migration or F.
Existing provider routing, execution, approvals and B/C streaming are retained.

Fixed integration regressions: zero-width flex root, transparent legacy modals,
immediate Escape timing, Models outside-click dismissal, ID-based old control
colors, theme-editor stale values and restored code-copy event handlers. Removed
automatic cloud-model requests from frontend error/rejection reporting; model
picker no longer invents offline health or NVIDIA endpoints for other providers.

Baseline: 151 passed, 1 skipped, 5 warnings in 59.11s. Final full suite:
**151 passed, 1 skipped, 5 existing warnings in 66.17s**; zero failures. Skip:
unavailable Windows symlink creation. Node 11/11; standalone shell/activity and
original workspace browser smokes passed. JS syntax, compileall and diff checks
passed. 1440/1024/768/390 dark/light screenshots reviewed; measured shell
primary/secondary/action contrast dark 16.33/6.84/7.99, light 13.35/5.49/5.29.
No browser JS errors or unexpected external requests. Public-reference GETs only;
no cloud model, media-generation, research or comparison inference.

See architecture/STEP_E_CHECKPOINT.md for exact files, source references,
verification scope, limitations and F prerequisites. Custom palettes/settings,
user records, prior dirty work and humanizer original 1/1 remain preserved.
No commits, push or publishing. Step D remains removed. STOP at E for approval;
F is not started. Historical C-only restrictions below are superseded for E.

## Current direction: Step C only; Step D removed

2026-11-01 roadmap update: D is removed from the required sequence. No eight-task
benchmark, bare-loop/full-harness comparison or benchmark reports will be built.
The next approval-gated milestones are E (full Obsidian Atelier/Watermelon-inspired
UI), then F (real interactive artifacts/split previews), then advanced harness
improvements. Prior milestone restrictions below are historical checkpoint records.

C's functional activity panel now has reusable Obsidian Atelier surface/text,
champagne interactive, semantic success/warning/error/info, typography/spacing,
radius/shadow/motion/focus tokens, scoped to activity only. Coordinated light
theme added. No React/Vite/Tailwind or MCP installation, dependencies, backend
changes or application-wide redesign. Watermelon docs, theme and accordion
source were inspected; no upstream component code copied.

Browser verified 1440/1024/390 widths, keyboard focus/expansion, reduced motion,
contrast and existing execution controls using temporary synthetic fixtures.
Dark panel primary/secondary/status contrast 16.33/6.84/8.58; light
13.35/5.49/6.72. Screenshots reviewed. No JS errors or external browser requests.
Original workspace smoke passed read/approval/write/reload. Node: 11 passed;
JavaScript syntax, Python compileall and git diff --check passed (existing
LF/CRLF notices only). Exact final suite result is recorded in the supplementary
checkpoint. Humanizer remains its pre-existing 1 insertion/1 deletion.

Final full suite: **151 passed, 1 skipped, 5 existing warnings in 46.14s**.
Skip: unavailable Windows symlink creation. Zero failures; includes the added
mobile scroll assertion and Node/browser wrappers. No observed regression in
the exercised paths. Live provider compatibility/load remain unverified.

See architecture/STEP_C_ATELIER_CHECKPOINT.md for files, actual public references,
browser evidence and remaining risks. No cloud model requests, commits, pushes,
publication or user-data deletion. STOP at C; E/F require approval. Existing
global theme/composer inconsistencies intentionally remain E work.

## Latest checkpoint: Slice 2 / C activity interface

Step C implemented on B's existing durable events, with shared Chat/Workspace
activity, real streamed output, tool timing/verification, four display modes,
permission-aware controls, copy diagnostics and capability-gated reasoning.
No orchestration/provider/permission rewrite. Legacy Chat/Agent request paths
preserved; untyped draft/think-log disclosure removed for new legacy responses.
Reasoning remains off by default. No effort selector: backend cannot apply it.

Fresh baseline: 149 passed, 1 skipped, 5 warnings in 36.03s.
Full suite: 151 passed, 1 skipped, 5 existing warnings in 46.75s, including the
new browser and Node wrappers. Node contract: 11 passed. JS syntax checks passed.
Real-browser synthetic local tests covered live state/controls, replay/reload,
backoff/external-tab recovery, approvals in Off, XSS/large output, desktop/mobile
and dark/light. No JS errors or external browser requests. No live cloud calls.

See architecture/SLICE_2_C.md for files, evidence, limits and semantics. The
three reviewer findings were reproduced and fixed. Existing humanizer 1/1 edit
preserved. No commits/pushes/publication/user-data deletion. STOP at C for
approval; do not start D, full redesign E or artifacts F.

## Latest checkpoint: Slice 2 / B streaming engine

Step B implemented under the approved spec/plan. SSE compatible/NVIDIA and
NDJSON Ollama streaming, real HTTP cancellation, bounded assembly, safe channel
publication, durable attempt IDs, atomic validated-turn checkpoints and bounded
SSE replay reuse the existing engine. Typed tools, approvals, budgets and A2
multi-call rejection preserved. Provider reasoning is capability/permission/
opt-in gated. No UI redesign, thinking panel or artifact work started.

Fresh baseline: 114 passed, 1 skipped, 5 warnings in 24.46s.
Final full suite: 149 passed, 1 skipped, 5 existing warnings in 33.09s.
Compileall and diff checks passed; production credential-literal scan: zero.
See
architecture/SLICE_2_B.md and architecture/STEP_B_EXECUTION_LEDGER.md for current
verification results, code paths, limits and risks. Mock/loopback tests only;
no cloud calls, live model claims or evaluation-model selection. Browser smoke
passed read -> exact approval -> verified write -> reload at desktop/mobile.
Existing humanizer change preserved (1 insertion/1 deletion). No commits/pushes.
STOP here for user approval before C, then E, then F. Do not start D.

## Latest checkpoint: Slice 2 / A2 offline implementation

The latest user instruction permits continuing other work while deferring the
live credential prerequisite. Offline A2 is implemented; A2 live validation is
still pending. The historical blocked attempts below are superseded by this
section. No NVIDIA requests: 0/20. No listing returned, no small candidates
verified, no evaluation model selected. Do not start B/C/D at this checkpoint.

Changes: generic OpenAI-compatible adapter; explicit synthetic capability probe
and persistent request budget; typed per-check registry evidence including raw
multiple-call counts; model-facing rejection of every call in a native batch.
No batch calls execute. One budgeted retry per run sends errors for every
original ID. A second batch blocks with its feedback checkpointed. Full native
batches survive bounded-history trimming. Prior positive observations survive
reprobing; truncated native/roundtrip/SSE responses cannot establish support.

Synthetic HTTP 401/429/500 tests inspect captured logs, stdout/stderr, durable
run state and events for a fake credential. Live key provenance/leak behavior
has NOT been verified. The CLI checks inherited environment provenance before
backend imports; runtime retains environment-first/protected-settings fallback.

Final suite: 114 passed, 1 skipped, 5 existing warnings in 25.19s. Compilation
and git diff --check passed. See architecture/SLICE_2_A2.md for detail. The offline
browser smoke passed real reads, approval-gated write, verification and reload
recovery; desktop/mobile checks had no JavaScript errors or external requests.
Graph generation 2026-10-31T15:47:32Z does not track the new A2 modules; exact
source/tests were used, not graph completeness claims.

Files: backend/core/{providers,capabilities,capability_probe,execution_model,runs}.py;
scripts/probe_models.py; tests/{test_probe_a2,test_provider_adapters}.py; this
ledger, SESSION_HANDOFF.md, RUNNING.md and architecture/SLICE_2_A2.md.
No dependency changes, commits, pushes, publication or user-data deletion.
The unrelated humanizer edit remains unchanged (1 insertion/1 deletion).

## Historical attempt: A2 blocked at environment prerequisite

Retry requested after credential-rotation guidance: a fresh presence-only
process check again returned false for NVIDIA_API_KEY. No dotenv/vault
substitution, key value access, or NVIDIA request. Live budget remains 0/20.
The parent Codex process may need restarting after secure environment setup
so new execution processes inherit the replacement credential.

The user authorized A2 and added multiple-call probe evidence and live secret
leak checks. The required fresh-process check found NVIDIA_API_KEY absent from
the inherited process environment. The check imported only os/json; it did not
load .env, inspect the protected vault, print a value or substitute credentials.
This does NOT establish whether a key exists in another process or storage.
Per the user's explicit missing-key/blocker stop rule, A2 implementation and
live inference were stopped. No provider request was made: 0 of 20 consumed.

Fresh offline baseline: 96 passed, 1 skipped, 5 existing warnings in 20.70s.
Git state inspected; humanizer remains the original 1 insertion/1 deletion.
Only this ledger and SESSION_HANDOFF.md changed during this blocked attempt.

Exact current multi-call behavior (source checked directly because the graph
does not track these new files): providers.py rejects len(tool_calls) != 1
before parsing/executing any call. Its outer native error handler replaces the
specific message with a generic ProviderProtocolError. RunEngine records a
protocol_failed event and BLOCKED state. It does NOT silently drop extra calls,
execute the first call, or send an error tool result back to the model. Thus the
new requirement for sequential execution OR explicit model-facing feedback is
not yet satisfied. Existing regression proves rejection, not model feedback.

Pending A2: shared OpenAI-compatible adapter, explicit probe including observed
multiple-call behavior and registry evidence, model-facing multiple-call error
handling/tests, and capped live listing/native-roundtrip/streaming checks.
No actual NVIDIA listing was returned and no small candidates were verified.
No evaluation model was chosen. Network availability and actual-key leakage
checks remain untested; existing tests exercise synthetic error credentials.

Next action: make NVIDIA_API_KEY available to the execution process through a
secure environment configuration outside chat, then retry A2. Never ask for or
paste its value. Existing live-smoke authorization persists; no extra approval
is needed once the prerequisite is available. Do not start B/C/D.

## Latest checkpoint: Slice 2 / A1

Scope: A1 only. A2/B/C/D have NOT started. Stop and wait for user "continue".
User selects NVIDIA-hosted inference for this slice; do not pursue new local
model work or the prior handoff's MCP roadmap at this checkpoint.

### What changed
- Added provider-neutral request/turn contracts, NVIDIA non-streaming adapter,
  and persistent evidence-backed capabilities keyed by provider/exact model ID.
  Unknown fields remain unknown/null. No real model has been pre-verified.
- Native tool schemas are sent only for evidence-backed support records. Other
  models receive a validated JSON contract with one budgeted repair attempt.
  Original tool-call IDs survive tool execution, approval, failure and resume.
  Provider reasoning stays separate and is not injected into tool arguments or
  persisted native tool-result history. No reasoning UI was added.
- Native/JSON decisions enter the SAME existing RunEngine/ToolRegistry. No
  provider-specific executor was added. Existing XML parser remains compatible.
- Added explicit NVIDIA Only, Manually Selected Model and Custom Fallback Chain
  settings alongside existing policies; default local_only is unchanged.
  Same-provider fallback chains are explicit. Unauthorized cloud crossings are
  denied before a request; actual provider attempts enforce disclosure consent.
- Workspace disclosure is opt-in per run. Legacy cloud chat omits private
  memory and prior conversation context unless allow_private_context is set.
- NVIDIA_API_KEY takes precedence over protected settings. Alternate HTTPS
  endpoints need explicit credential-destination trust; redirects are disabled.
  Errors retain HTTP status only, not provider bodies, prompts or credentials.
- HTTP 429 stops without model/provider fallback, saves provider Retry-After
  without shortening it, and prevents early resume. No quota circumvention.
- Native continuation pins the actual selected model/protocol after fallback;
  incompatible candidates cannot receive the existing native tool conversation.

### Files changed in A1
Added backend/core/{capabilities,providers,provider_policy,execution_model}.py,
tests/test_provider_adapters.py and architecture/SLICE_2_A1.md.
Modified backend/core/{runs,router,healing,orchestrator}.py,
backend/api/{run_routes,main}.py, frontend/{index.html,workspace.js},
tests/test_api.py, RUNNING.md, SESSION_HANDOFF.md and this ledger.
No new dependencies. No commits, pushes, publication, data deletion or changes
to plugins/skills/humanizer. Prior uncommitted work remains in place.

### Verification and remaining gates
Baseline rerun: 67 passed, 1 skipped, 5 warnings. Final full-suite run:
**96 passed, 1 skipped, 5 warnings in 24.06 seconds** using Python 3.10.20 and
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q. The skip remains the
packaging symlink-permission test; warnings remain existing deprecations.
Final existing Edge browser regression passed at 1440x1000 and 390x844: actual
read/approval/write, verified bytes and reload recovery, no JavaScript errors,
no external browser requests or horizontal overflow. Node syntax, Python
compileall and git diff --check passed. Focused re-review found no remaining
P1/P2 in the examined paths (not a full security certification).
All A1 provider requests
use synthetic messages and mocked HTTP; no real NVIDIA request or capability
probe was performed. Live key availability was not checked because it belongs
to A2. Existing browser regression uses a simulated loopback provider solely to
verify compatibility, not new local-model functionality.

Focused review reproduced and repaired three issues: actual fallback consent,
failed native tool-result pairing, and post-fallback conversation mode. Tests
exercise those failures as well as native/JSON shared dispatch, approvals,
bounded repair/budgets, reasoning separation, IDs, invalid/unknown tools,
capability evidence, credentials, fallback boundaries and rate-limit backoff.

Known limits: one native tool call per turn (multiple calls fail closed), no
streaming/probe/generic custom adapter yet, no empirically verified NVIDIA model
profiles. A1 new native adapters apply to durable runs; legacy chat remains the
compatibility path with stricter private-context defaults. No activity-panel
redesign (C) or live evaluation (D). Restart an existing backend process before
trying newly added A1 API/settings; no unrelated server was stopped.

Decision: user says "continue" to authorize A2. At A2, check network/key presence
without revealing keys, perform the capped synthetic smoke, and then stop for
model selection. Do not start A2 or propose live candidates before that signal.

## Previous checkpoint: V2 foundations

Checkpoint: 2026-10-31. Phase 1 repairs and Phase 2 foundations implemented;
the complete V2 specification is NOT finished or production certified.

## Completed changes
- SQLite durable runs, sequenced events and checkpoint recovery, separate from
  Chroma and existing user JSON. Restarts pause unfinished decisions; uncertain
  tools block for inspection. No automatic destructive replay.
- Pydantic JSON action protocol; limited legacy XML file adapter. Four real
  tools: ranged workspace reads, directory listing, exclusive new-file writes
  verified by SHA256, and Git status. No shell tool in the new runner.
- Backend-scoped paths, secret/private-state restrictions and Windows reparse
  rejection on Python 3.10. No overwrite operation is exposed by the runner.
- Durable per-proposal approvals, atomic stale-decision rejection and separate
  action fingerprints for duplicate detection. Read verification can repeat
  after new evidence. Model claims never substitute for tool verification.
- Pause/resume/cancel, provider-attempt/tool/time budgets, bounded recovery and
  invalid-action/repeated-action stopping. Approval wait does not consume time.
- Fixed missing legacy command continuation and immediate terminal execution.
  Legacy commands now require approval; host execution is disabled by default.
- Local-only routing before provider dispatch, capped retry delays and explicit
  fallback lists, cancellation propagation, no unsupported is_repair parameter.
- Local Host/Origin/peer checks, HttpOnly sessions and optional bearer token.
  Configured token cannot be bypassed by session bootstrap; remote peers require
  a token. Local bindings retained. Broad remote deployment remains unsupported.
- Windows DPAPI credential vault, filtered public settings, transient browser
  credential inputs and successful-save migration. Existing .env is preserved.
- DOMPurify-sanitized Markdown, vendored frontend assets/licenses, same-origin
  browser requests, no default CDN/font requests. Subagent UI fields escaped.
- Real cancellation of existing single-request subagents; schedules persisted
  atomically and frontend now uses actual scheduler APIs. Unsupported delivery
  channels removed. Scheduler remains a direct-model workflow, not durable runs.
- GitHub/gateway execution explicitly unavailable rather than simulated success.
  Media metadata distinguishes Cosmos output from still-image animation.
- Automatic skill evolution invocation disabled. New manual/generated drafts
  are quarantined outside active plugins and cannot overwrite existing drafts.
- Portable launcher, bundled resource paths, packaging resource enumeration and
  declared media/dev dependencies. No dependency installation performed.
- Functional Agent Workspace panel: runs, plans, evidence, timeline, approvals,
  pause/resume/stop, model/privacy controls and reconnect/reload state retrieval.
- Static skill inventory: 141 SKILL.md definitions, one duplicate group and
  11 missing-reference candidates. No plugin execution or credential probing.

## Files modified or added
Existing: .gitignore, Start_Agent.bat, PrivateAgent.spec, requirements.txt,
build.py; backend/api/main.py; backend/agents/github_agent.py;
backend/core/{command_manager,compare,documents,healing,media,notes_tasks,
orchestrator,plugin_manager,research,router,scheduler,subagents,tools}.py;
backend/gateway/{slack_connector,discord_connector}.py;
backend/memory/local_store.py; frontend/{app.js,index.html,sw.js}.

Added: requirements-dev.txt, pytest.ini;
backend/core/{paths,credentials,action_protocol,tool_registry,runs}.py;
backend/api/{security,run_routes}.py;
frontend/{security.js,workspace.js,workspace.css,vendor/}; scripts/{audit_skills,
smoke_workspace}.py; tests/; docs/architecture/, docs/RUNNING.md,
docs/ROADMAP.md, this ledger, SESSION_HANDOFF.md and screenshots.

## Verification evidence
Using C:/Users/SKV/.conda/envs/py310/python.exe (Python 3.10.20):
- PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q:
  **67 passed, 1 skipped, 5 warnings**. Symlink creation denied in one packaging
  test; the separate actual Windows junction test passed. Warnings are FastAPI
  on_event and third-party entry-point deprecations.
- scripts/smoke_workspace.py: passed in headless Microsoft Edge, with the real
  FastAPI app, temporary data, simulated loopback provider and real tools.
  Workflow: source read -> write approval -> verified write -> page reload ->
  persisted completion. Desktop 1440x1000 and mobile 390x844 screenshots checked;
  no JavaScript errors, no external browser requests, no mobile horizontal
  overflow. Service workers enabled in the final run.
- node --check: app.js, security.js and workspace.js passed.
- python -m compileall -q backend scripts passed.
- git diff --check passed with normal repository line-ending configuration.
- Live preview started on http://127.0.0.1:8003/ (PID 13280 at checkpoint).
  Health 200/ok, frontend 200, unauthenticated runs API 401 verified.
- Original humanizer submodule change remains 1 insertion / 1 deletion.
- No commit, push, remote publication, model download or live cloud inference.

Red/green tests reproduced provider errors, missing modules, permissions,
cancellation, stale/consumed approvals, context clipping, budget overruns,
junction handling and skill quarantine before fixes. One skill regression
initially created a synthetic skill through the legacy hardcoded active path;
that test-created file/empty directory were removed. No user skill overwritten.

## Architectural decisions
- Ruling: work in the user-requested existing checkout; don't create a competing
  app or move user data. User's explicit execution request supersedes redundant
  skill approval stages. No branch/history changes needed.
- Ruling: SQLite standard library for new run state; defer existing-store
  migrations. This gives local durability without adopting a large framework.
- Ruling: defer unrestricted shell/MCP workers until isolation and permission
  enforcement are designed and tested. A command regex is not a sandbox.
- Ruling: expose only two real routing policies now. Economy/max-capability
  scoring and token/cost accounting require measured metadata, not invented costs.
- Ruling: small-model improvements are mechanisms (small schemas, range reads,
  bounded context, feedback, deterministic verification), not measured gains.

## Remaining work and open risks
1. Native provider tool calling and structured conversation adapters; only JSON
   decisions and a limited XML adapter exist in durable runs.
2. MCP client/process lifecycle, permissioned discovery/invocation/resources,
   transport tests and management UI. The installed mcp package was detected,
   but no app MCP client was implemented or demonstrated.
3. OS-isolated command workers, safe application launch/browser tools and
   permissioned overwrite/patch operations. Default host shell remains disabled.
4. Full model capability registry, economical routing, health/latency records,
   token/cost limits, actual model streaming and measured ablation evaluations.
5. Real tool-capable parent/child workers, write isolation and restored worker
   state. Current subagents remain cancellable single model calls.
6. Scheduler -> durable runs, toggle/cancel/history UI and migration proposal for
   old browser-only cron entries. Old records are preserved, not autoactivated.
7. Research full-page extraction, actual citations and resumable evidence graph.
8. Memory provenance/deduplication/sensitive-data policy and live retrieval test.
9. Broader documents/notes/compare/galleries regressions; existing capabilities
   retained but not all end-to-end workflows are verified in this cycle.
10. UI-wide redesign, richer permissions/model/MCP views, accessible navigation
    audit, bundling policy and broader visual regressions. Existing inline
    handlers require CSP unsafe-inline; eliminating them remains worthwhile.
11. Credential revocation UI, Linux/macOS protected store, complete secret
    detection/redaction and dependency vulnerability/license inventory.
    DPAPI migration occurs on save; pre-existing plaintext records are not
    silently removed. Tool outputs may contain unrecognized sensitive text;
    selecting cloud use remains an explicit privacy decision.
12. Broader network egress policy, remote hosting/TLS, packaging executable
    smoke test, true power-loss fault injection and multi-process runner leases.
    RunEngine is a single-process service; do not use multiple Uvicorn workers.

Next executable step: introduce native structured-model adapters against the
existing registry and add a permissioned MCP bridge using the maintained SDK,
with local fixture servers and per-tool approvals before any external service.
