## Latest Codex checkpoint — 2026-11-15

M0/M1/M2 verified for their documented supported contracts:3/20 gates (15%, unweighted). M2 role/result contract now reaches inference; parent collection is bounded and explicitly untrusted. Composite regression evidence:506 distinct Python cases passed,1packaging skip across72reviewed/bounded modules; four unrelated unreviewed modules excluded. All9Node modules65passed. This is composite evidence, not one full-current-tree run. See architecture/STEP_PA20_M2_CODEX_CHECKPOINT.md and build/m2-codex-20261114/checkpoint.json for initial failures, corrections, exact commands/scopes/hashes and limitations.

No live-provider or OS sandbox claim. Humanizer preserved. Earlier M2-complete reports did not cover the context omissions repaired here. Exact next action: implement M3's bounded project_search_files/project_search_text vertical slice with existing registry path gates, no new host authority, unauthorized-cloud first-dispatch denial and child tool denial; follow the scoped M3 plan. No commits/publishing/inference/installs.

---

## Latest: M2 Solo Integration & Verification Checkpoint — 2026-11-13 (Round 4)

**M0 and M1 complete; M2 (Durable Multi-Agent Orchestration & Subagent Reliability) contract fully implemented and verified across all 15 required capabilities and 10 acceptance criteria: 3/20 milestones verified (M0, M1, M2).**
Python targeted M2 regression: **126 passed**, 0 failed, 6 warnings in 41.61s across 12 test modules.
Node.js frontend UI test suite: **26 passed**, 0 failed in 346ms (`tests/subagent-history-ui.test.cjs`).
Contract tests in `tests/test_subagent_history_contract.py`: **7 passed**, 0 failed in 5.96s.
Real end-to-end integration suite `tests/test_m2_real_integration.py`: **15 passed**, 0 failed in 16.04s.
Dependencies, concurrency & conflict suite `tests/test_durable_child_dependencies.py`: **10 passed**, 0 failed in 2.72s.

Status:
- Durable child worker delegation (`RunStore.create_child`, `POST /api/runs/{parent_id}/children`, and compatibility `POST /api/subagents/spawn`) executing through shared `RunEngine`/`RunStore` with model and routing inheritance: IMPLEMENTED & VERIFIED.
- Non-negotiable atomic budget reservations (model calls) and per-child execution time capping, PAUSED root parent requirement, cancellation cascading, and child tool proposal containment (honest `BLOCKED` status): IMPLEMENTED & VERIFIED.
- Sibling worker task dependency graphs (`dependencies` in `RunStore.create_child` and `CreateChildRequest`), dependency ordering, cycle rejection via DFS, self/parent/cross-parent invalid reference rejection: IMPLEMENTED & VERIFIED.
- Bounded parallel execution of independent sibling children through the single `RunEngine` semaphore: IMPLEMENTED & VERIFIED.
- Failure propagation without blind retry: dependent children transition to `BLOCKED` with explicit failure records if a dependency fails or blocks: IMPLEMENTED & VERIFIED.
- Persisted child progress aggregation, result collection, and two-pass order-independent conflict detection (`RunStore.get_child_results`, `GET /api/runs/{parent_id}/children`): IMPLEMENTED & VERIFIED.
- Restart reconciliation restoring parent-child relationships, dependencies, and completed results without duplicate execution or automatic inference: IMPLEMENTED & VERIFIED.
- Subagent drawer reliability defects (double-deduction bug fixed, structured JSON signatures, lost-response retry key preservation across drawer refresh even with parent call drops): IMPLEMENTED & VERIFIED.
- Orchestrator legacy bypass removed: IMPLEMENTED & VERIFIED.

Exact handoff document: `docs/architecture/M2_SOLO_HANDOFF.md`. Source hashes bound to working tree. No cloud inference, installs, commits, pushes, or user data modified.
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

---

## Current research evidence checkpoint — 2026-11-06

**292 distinct Python cases verified: full run291 passed/1 fixture failure/1 skipped (338.40s), corrected ordered rerun18 passed (40.60s); 5 existing warnings; 73 Node passed.** Current138-capability registry: 98 IMPLEMENTED, 25 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 72 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 51 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. These are capability statuses, not test counts or a security certification.

Background reports now retain bounded search-snippet provenance, validate references mechanically and expose a text-safe Sources view. No-source/invalid-reference drafts cannot claim completed research. Only search endpoints were accessed in the implementation; no target-page fetch was added. All tests intercepted external search/model traffic. Source pages, semantic claims, contradiction analysis, real-model quality and restart-resumable background research remain unverified/partial. Inline chat research is unchanged. Legacy reports retain data and receive an unverified notice; unretained links and embedded media are disabled in research display.

Exact evidence/source/test files/limits: [STEP_RESEARCH_EVIDENCE_R1.md](STEP_RESEARCH_EVIDENCE_R1.md) and [RESEARCH_EVIDENCE_R1.json](RESEARCH_EVIDENCE_R1.json). Earlier audit/checkpoint statements below remain historical and are superseded only for RES-001/002/003/008.

## Current repair checkpoint — 2026-11-06

Full Python/browser: **276 passed, 1 skipped, 5 warnings in 285.82s**. Full Node: **73 passed, 0 failed**. Final source snapshot: **177 files**, unchanged since final full-run start.

Current registry: **138 capabilities**. Implementation: 97 IMPLEMENTED, 26 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 70 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 53 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. Counts are computed from JSON, not passing-test totals. No live model/provider or individual skill workflow certification.

Terminal duplicate claiming and uncertain continuation, bounded false output completion, Cosmos persistence, supported missing UI actions, browser profile labels, fabricated health/logging acknowledgements and template line breaks are repaired. Seven unsupported controls are deliberately unavailable; missing backend features were not invented. See [the repair checkpoint](STEP_REPAIR_R1_CHECKPOINT.md), [exact evidence](REPAIR_R1_EVIDENCE.json) and current COMPLETE_CAPABILITY_MATRIX.json. Historical audit findings below remain evidence of the pre-repair state; repaired claims are superseded by this checkpoint. Remaining limits: bounded acceptance is not semantic goal verification; no actual Cosmos/provider readiness; browser labels are not backend isolation; research citations and durable subagent recovery remain unverified/partial.

---

# Visible capability and harness audit

Round2 scheduling update2026-11-04: scheduler now dispatches through durable runs;
see STEP_HARNESS_R2_CHECKPOINT.md and HARNESS_ROUND2_EVIDENCE.json for behavior,
targeted/full test attribution and limitations. Other round1 classifications below
remain scoped to their original evidence. No unrelated capability expansion.

2026-11-04, post-F5 bounded round 1. This supersedes the older baseline matrix.
Working and tested means a specified fixture/offline workflow passed; it does not
imply live-provider verification. P1 = security/data integrity; P2 = material
functionality; P3 = polish. Tests use disposable state and synthetic providers.

Graph private_agent generation2026-10-31T15:47:32Z is stale. Searches, traces and
coverage guided discovery; changed/untracked source and reported HTML parse gaps
were read directly. This is a breadth audit with deeper verification of MCP,
skills and subagents, not an exhaustive security audit. Entry verification matched
the160-file F5 source snapshot. See HARNESS_ROUND1_EVIDENCE.json for this round's
commands/results; F5_CHECKPOINT_EVIDENCE.json preserves earlier artifact evidence.

| Capability | Classification / actual behavior | Source / evidence | Severity / smallest remaining fix |
|---|---|---|---|
| 1. Orchestration and autonomy | **Working and tested** bounded SQLite runs, events, exact approvals, budgets, cancellation, restart pause and uncertain-effect block. **Partially functional** general agent: ordinary chat retains a separate six-turn XML loop. | `backend/core/runs.py`, `action_protocol.py`, `tool_registry.py`, `execution_model.py`, `orchestrator.py`; `test_runs.py`, `test_run_review.py`, new MCP browser. | P2: adapt skills/delegation/scheduler to durable runs. No indefinite autonomous-pursuit claim. |
| 2. Provider integrations | **Working and tested** routing/wire protocols against fixtures; **implemented but unverified** with real models. NVIDIA/custom structured adapters and local Ollama streaming exist; OpenAI/Anthropic retain legacy text paths. | `router.py`, `providers.py`, `ollama_adapter.py`, `healing.py`; `test_router_policy.py`, `test_provider_adapters.py`, streaming tests, new native Ollama/MCP contract test. | P2: explicitly authorized bounded real-model probes; then structured OpenAI/Anthropic adapters if needed. No cloud inference performed. |
| 3. Capability registry/routing | **Working and tested** evidence-backed SQLite records, unknown/configured/probed distinction, provider identity, explicit fallback chains and bounded retry/backoff. | `capabilities.py`, `capability_probe.py`, `provider_policy.py`, `execution_model.py`; `test_probe_a2.py`, `test_router_policy.py`, `test_healing.py`. | P2: live capability coverage unverified; preserve unknown until evidence exists. |
| 4. MCP connections/tools | Previously **missing** backend with configuration-only UI. Now **working and tested within approved subset**: explicit literal-loopback JSON HTTP, handshake, paginated discovery, schema validation, exact durable approval, real calls/results and disconnect. Legacy commands stay inert. | New `backend/core/mcp_client.py`, `backend/api/mcp_routes.py`; registry/main/run and settings integration; `test_mcp_client.py`, `test_mcp_api.py`, `test_mcp_browser.py`, `scripts/smoke_mcp.py`. | P2: stdio, remote endpoints, SSE, broader schemas and server notifications are **missing by deliberate boundary**. Approved MCP_BOUNDARY_PROPOSAL.md governs authority; no server process launch. |
| 5. Skills | **Working and tested** legacy instruction selection/loading after fixes: exact names provided to model, nested/frontmatter paths resolved through catalogue, normalized-name collisions excluded, registered-root containment checked. **Partially functional** execution: loading instructions does not execute scripts. | `tools.py`, `orchestrator.py`; `test_harness_round1.py` includes real orchestration with mocked model/memory and temporary skills. Humanizer preserved. | P2: unify `/api/skills`' separate top-level scanner with catalogue; add readiness/provenance/reference support and durable instruction-read tools. Generated skills remain quarantined. |
| 6. Subagents/delegation | **Working and tested** durable single-model child runs under PAUSED root runs (`RunStore.create_child`, `POST /api/runs/{parent_id}/children`, and compatibility `POST /api/subagents/spawn`), exact model/routing inheritance, atomic call & time budget reservation, sibling worker task dependencies and DAG ordering (`dependencies`), cycle rejection via DFS, bounded parallel execution through `RunEngine`, failure propagation without blind retry, persisted progress aggregation and two-pass order-independent conflict detection (`get_child_results`, `GET /api/runs/{parent_id}/children`), idempotent retry handling, child tool proposal containment (honest `BLOCKED`), parent cancellation cascading, drawer reliability (Defects A, B, C fixed), and real E2E loopback browser flow. All 10 original M2 acceptance criteria verified. | `backend/core/runs.py`, `backend/core/subagents.py`, `backend/api/run_routes.py`, `backend/core/orchestrator.py`, `frontend/app.js`; `tests/test_durable_children.py`, `tests/test_durable_child_creation_api.py`, `tests/test_subagent_durable_bridge.py`, `tests/test_durable_child_dependencies.py`, `tests/test_m2_real_integration.py`, `tests/subagent-history-ui.test.cjs`. | Limits: child runs are strictly report-only with no tool execution or workspace mutation; subagent reservations are non-refundable in the current slice. |
| 7. Persistent memory/context | **Implemented but unverified** real semantic memory retrieval. Chroma persistent lessons and USER/MEMORY documents are connected to MemoryAgent; durable run replay/context tested separately. | `backend/memory/local_store.py`, `vector_store.py`, `backend/agents/base.py`, document/memory APIs; source inspection and privacy tests. | P1 boundary to verify: default embedding cache/download and telemetry do not establish offline operation. No empty-cache embedding download attempted/authorized. P2: offline retrieval/restart fixture with deterministic embedding provider. |
| 8. Research/citations | **Partially functional** real Wikipedia/DDG snippet HTTP searches under balanced policy, persisted reports/model synthesis. **Simulated or mocked** `ResearchAgent.run` returns a canned string. Citation verification **missing**: snippets lack URL/digest evidence; zero-source synthesis proceeds. | `research.py`, `orchestrator.py`, `backend/agents/base.py`; source inspection, `test_privacy.py` default denial; no live research execution. | P2: persist bounded URL/title/time/hash/excerpt records, fail clearly on no evidence and bind citations to records; replace canned adapter before exposing it. |
| 9. Scheduling | **Working and tested within supported local deployment**: existing interval loop dispatches through RunEngine; atomic persistent occurrence/run/next-time transaction, stable identities, nonterminal overlap barrier, exact approvals/budgets, explicit retry/restart recovery/cancellation and uncertain-effect block. Legacy JSON/history retained, review required before enabling; archive preserves evidence. UI reflects actual run states and opens shared approval controls. | `scheduler.py`, `runs.py`, main schedule/startup/shutdown API, `frontend/app.js`, `workspace.js`; `test_scheduler_durable.py`, `test_scheduler_api.py`, `test_scheduler_browser.py`, `scripts/smoke_scheduler.py`; STEP_HARNESS_R2_CHECKPOINT.md and HARNESS_ROUND2_EVIDENCE.json. | Limits: one owning backend/data directory; no active-active lease certification; elapsed intervals/coalesced downtime, not calendar cron; local Ollama only; invalid/cloud legacy jobs retained disabled; latest20 occurrences shown. Uncertain effects require inspection and never auto-replay. |
| 10. Git/development | **Working and tested** dispatcher workspace Git status, approved exclusive new-file writes and bounded reads. **Partially functional** legacy status/diff endpoints use process cwd and ignore Git return codes; host execution disabled by default. GitHub clone/PR adapter explicitly **missing/unavailable**. | `tool_registry.py`, `command_manager.py`, main `/api/git/status` and `/api/git/diff`, `backend/agents/github_agent.py`; `test_runs.py`, `test_run_review.py`, `test_api.py`. | P2: align legacy endpoints with approved workspace, bound output/check failures; typed diff/branch/stage/commit with exact approvals in disposable repos. No commit/push authorized this session. P1: regex checks and filtered environment are not OS containment. |
| 11. Documents/media | **Implemented but unverified** broader Markdown/text CRUD/AI edits and live NVIDIA media generation. F1-F5 artifacts **working and tested**: immutable versions, restricted QuickJS, validated interactive rendering/editing. Video fallback may be still animation; method metadata distinguishes it. | `documents.py`, `media.py`, document/media routes; artifact modules/UI and F5 checkpoint/evidence; privacy tests. | P2: focused document failure/CRUD tests and authorized media fixtures/live verification. No native Cosmos claim for still animation; Office/PDF/general media coverage uncertified. |
| 12. Permissions/sandboxing | **Working and tested** local-only default, auth/Host/Origin guards, credential protection, workspace paths, exact approvals, restricted artifact VM/preview. All MCP tools require approval irrespective of read-only hints; results are untrusted. | `backend/api/security.py`, `credentials.py`, `tool_registry.py`, `runs.py`, preview/VM; security/privacy/run/artifact tests. | P1 limitation: host commands and MCP server effects are not OS-contained. Endpoint trust does not constrain the server's own host/network authority. No universal no-egress/resource/zero-day certification. |
| 13. Windows/packaging | **Working and tested** portable launcher/build resource enumeration; **implemented but unverified** frozen executable installation/startup/upgrade. | `Start_Agent.bat`, `build.py`, `PrivateAgent.spec`, `paths.py`; `test_packaging.py`; Python backend/browser fixtures run locally. | P2: build/install in clean Windows test environment and verify VM/assets/DPAPI/new jsonschema dependency. Spec tests do not certify a frozen package. |
| 14. Frontend/backend integration | **Working and tested** Atelier shell, streaming/thinking/activity, F5 artifacts and new MCP settings -> actual backend. **Partially functional** wider panels: profiles change localStorage/show alert without backend isolation; Slack/Discord execution is explicitly unavailable. | `frontend/app.js`, `index.html`, `security.js`, activity/artifact/workspace modules, `backend/gateway/*_connector.py`; prior browser evidence, API501 checks and MCP production smoke. | P2: focused per-form persistence/error/restart verification; profiles need backend semantics or honest label. Manual preview/native OS visibility unverified. |

Core file names without a directory above refer to `backend/core/`; test names to
`tests/`. Matrix statuses are scoped to named behavior; untouched live integrations
remain unverified even when a related protocol test passes.

## Security and verification limits

MCP `verified:true` records a validated protocol receipt, not factual correctness
or containment of effects. Protocol2025-03-26 JSON HTTP only;16 configured servers,
100 tools/8 pages,8KiB/schema,60KiB/catalogue,64KiB/RPC reply,8-second RPC deadlines.
Finite schemas reject refs/regex/formats/combinators. No automatic connect/retry/
reconnect. Reconnect changes generation; dispatch rechecks catalogue. Every call
binds endpoint/server/session/schema/arguments to durable approval. Uncertain
effects, including disconnect, block replay. Servers may act after transport
cancellation; approval is not a remote rollback guarantee.

No complete native OS tab-throttling, all-protocol network containment, renderer
resource isolation, zero-day, cross-browser, multi-process/multi-tab, full-WCAG,
frozen-package or real-provider certification. No manual preview acceptance.
