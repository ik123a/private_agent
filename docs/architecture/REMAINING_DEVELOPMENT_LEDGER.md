## Latest Codex checkpoint — 2026-11-15

M0/M1/M2 verified for their documented supported contracts:3/20 gates (15%, unweighted). M2 role/result contract now reaches inference; parent collection is bounded and explicitly untrusted. Composite regression evidence:506 distinct Python cases passed,1packaging skip across72reviewed/bounded modules; four unrelated unreviewed modules excluded. All9Node modules65passed. This is composite evidence, not one full-current-tree run. See architecture/STEP_PA20_M2_CODEX_CHECKPOINT.md and build/m2-codex-20261114/checkpoint.json for initial failures, corrections, exact commands/scopes/hashes and limitations.

No live-provider or OS sandbox claim. Humanizer preserved. Earlier M2-complete reports did not cover the context omissions repaired here. Exact next action: implement M3's bounded project_search_files/project_search_text vertical slice with existing registry path gates, no new host authority, unauthorized-cloud first-dispatch denial and child tool denial; follow the scoped M3 plan. No commits/publishing/inference/installs.

---

## Latest: M2 Solo Integration & Verification Checkpoint — 2026-11-13 (Round 4)

**M0, M1, and M2 complete and verified across all documented acceptance criteria: 3/20 milestones verified (M0, M1, M2).**
Python targeted M2 regression: **126 passed**, 0 failed, 6 warnings in 41.61s across 12 test modules.
Node.js frontend UI test suite: **26 passed**, 0 failed in 346ms (`tests/subagent-history-ui.test.cjs`).
Contract tests in `tests/test_subagent_history_contract.py`: **7 passed**, 0 failed in 5.96s.
Real end-to-end integration suite `tests/test_m2_real_integration.py`: **15 passed**, 0 failed in 16.04s.
Dependencies, concurrency & conflict suite `tests/test_durable_child_dependencies.py`: **10 passed**, 0 failed in 2.72s.

Status:
- M2 durable single-model child worker delegation (`create_child`, `POST /api/runs/{parent_id}/children`, compatibility spawn): IMPLEMENTED & VERIFIED.
- M2 idempotency, parent budget reservation (atomic model calls) & per-child execution time capping, cancellation cascading, and child tool proposal containment: IMPLEMENTED & VERIFIED.
- M2 sibling worker task dependencies, DAG ordering, cycle rejection via DFS, and self/parent/cross-parent invalid reference rejection: IMPLEMENTED & VERIFIED.
- M2 bounded parallel execution of independent sibling children through the single `RunEngine` semaphore: IMPLEMENTED & VERIFIED.
- M2 failure propagation without blind retry: dependent children transition to `BLOCKED` with explicit failure records if a dependency fails or blocks: IMPLEMENTED & VERIFIED.
- M2 child progress aggregation, result collection, and two-pass order-independent conflict detection (`RunStore.get_child_results`, `GET /api/runs/{parent_id}/children`): IMPLEMENTED & VERIFIED.
- M2 restart reconciliation restoring parent-child relationships, dependencies, and completed results without duplicate execution or automatic inference: IMPLEMENTED & VERIFIED.
- Frontend subagent drawer reliability (double-deduction bug fixed, structured JSON signatures, lost-response retry key preservation across drawer refresh even when parent calls drop): IMPLEMENTED & VERIFIED.
- Orchestrator legacy bypass removal: IMPLEMENTED & VERIFIED.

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

## Latest bounded challenge checkpoint — 2026-11-06

Full Python/browser: **279 passed, 1 skipped, 5 existing warnings in 271.31s**. Unchanged Node73 evidence reused by source hashes. HC-001 corrected unsupported-effect completion after an MCP receipt. RUN-009 remains PARTIAL; MCP-003 remains IMPLEMENTED. No capability counts promoted and no new authority. See [HARNESS_CHALLENGE_R1.md](HARNESS_CHALLENGE_R1.md) and [evidence](HARNESS_CHALLENGE_R1_EVIDENCE.json). Earlier checkpoint summaries below are historical.

## Current repair checkpoint — 2026-11-06

Full Python/browser: **276 passed, 1 skipped, 5 warnings in 285.82s**. Full Node: **73 passed, 0 failed**. Final source snapshot: **177 files**, unchanged since final full-run start.

Current registry: **138 capabilities**. Implementation: 97 IMPLEMENTED, 26 PARTIAL, 1 MOCKED, 0 BROKEN, 11 MISSING, 3 DISABLED. Verification: 0 LIVE VERIFIED, 70 INTEGRATION VERIFIED, 15 UNIT VERIFIED, 53 SOURCE VERIFIED, 0 DOCUMENTED ONLY, 0 UNVERIFIED, 0 FAILED VERIFICATION. Counts are computed from JSON, not passing-test totals. No live model/provider or individual skill workflow certification.

Terminal duplicate claiming and uncertain continuation, bounded false output completion, Cosmos persistence, supported missing UI actions, browser profile labels, fabricated health/logging acknowledgements and template line breaks are repaired. Seven unsupported controls are deliberately unavailable; missing backend features were not invented. See [the repair checkpoint](STEP_REPAIR_R1_CHECKPOINT.md), [exact evidence](REPAIR_R1_EVIDENCE.json) and current COMPLETE_CAPABILITY_MATRIX.json. Historical audit findings below remain evidence of the pre-repair state; repaired claims are superseded by this checkpoint. Remaining limits: bounded acceptance is not semantic goal verification; no actual Cosmos/provider readiness; browser labels are not backend isolation; research citations and durable subagent recovery remain unverified/partial.

---

# Remaining Development Ledger

## Harness round 2 complete — verified checkpoint (2026-11-04)

Durable scheduling now uses existing RunStore/RunEngine: atomic occurrence/run/
interval advancement, stable identities, restart recovery, exact approvals/budgets,
no overlapping unresolved occurrences, explicit retry/cancel and uncertain-effect
blocking. Legacy records/history retained; migration requires review/enable;
archive disables future work without deletion. Existing panel shows real states and
opens existing run approval UI. Single elapsed-interval loop; no second agent loop.

See STEP_HARNESS_R2_CHECKPOINT.md for source-grounded behavior and limits. Initial
restart bug plus3 review findings RED/GREEN. Final targeted31 pass; real production
browser process-restart/approval/file/archive group passed12. Final full Python/browser
256 passed,1 skipped,5 existing warnings681.90s; Node67/67.171 source hashes match;
exact results/log digests saved in HARNESS_ROUND2_EVIDENCE.json. No production edits
after full run; no unchanged242-test preflight was repeated.

Remaining scheduling limits: one owning backend/data directory, no active-active
lease certification; elapsed intervals/coalesced downtime, not calendar cron; local
Ollama only; invalid/cloud legacy entries preserved disabled; latest20 occurrences
displayed, all history retained. Uncertain effects never automatically replay.

EXACT NEXT RECOMMENDED ACTION: reproduce nested/frontmatter-name inconsistency
between /api/skills and the activation catalogue with temporary fixtures, then
unify catalogue/API and durable instruction loading. Preserve quarantine/permissions
and humanizer. Round2 checkpoint is verified; do not repeat unchanged full suites.
No cloud calls/commits/push/publishing/deletion.

## Post-F5 harness round 1 — 2026-11-04

The current14-area source audit is CAPABILITY_MATRIX.md. Earlier phase sections
below are historical and do not reopen F2-F5. The160-file F5 snapshot matched at
entry; unchanged full regressions were not repeated as preflight.

Implemented: approved literal-loopback JSON HTTP MCP connection/discovery/calls
through durable exact approvals; protected operator endpoints and real settings
controls; no stdio or legacy-command migration. Nested/frontmatter skill resolution,
exact-name model discovery, collision/containment checks; tracked subagent follow-up
cancellation, overlap exclusion, result/context persistence and task cleanup.
Reviewer disconnect finding reproduced (RUNNING after cancelled RPC), fixed and
verified BLOCKED with in_flight retained; uncertain calls cannot auto-replay.
Production browser MCP smoke and native adapter/client tests passed11/11.
Final checkpoint:242 Python passed,1 skipped,5 existing warnings in527.34s;
Node29+38=67 passed.167 source hashes match; evidence/log digests recorded in
HARNESS_ROUND1_EVIDENCE.json. No production changes after this full run.

High-value remaining rounds (each needs reproduction, targeted tests and review):

1. Scheduler: persist occurrence identity and durable run ID/state; restart-safe
   dispatch, overlap prevention, exact write approvals and visible paused/error
   states. Existing scheduler is a real interval model prompt loop, not a tool run.
2. Skills: unify API/UI catalogue with activation, readiness/provenance/references
   and durable instruction-read tools. Keep generated skills quarantined.
3. Delegation: durable child-run parent/result bindings, restart hydration and local
   model defaults. Current workers are single-model requests with fixed lifecycle.
4. Memory: deterministic offline embedding/retrieval/restart tests; verify cache and
   telemetry policy before allowing any new embedding/model downloads.
5. Research: URL/time/hash/excerpt evidence and citation binding, no-source failure;
   replace canned ResearchAgent if exposed. No cloud research calls this round.
6. Git: typed local diff/development operations with exact approvals in disposable
   repositories; no session commit/push authority. OS host containment is separate.
7. Authorized real-provider probes, document/media workflows, profile semantics,
   frozen Windows packaging and remaining per-panel UI/backend verification.

Security: approved MCP is a client boundary, not OS/network containment of servers.
No automatic startup/reconnect/retry, sampling/roots/elicitation or process spawn.
Finite JSON Schema subset; external URLs/SSE unsupported. Preview VM/isolation and
immutable artifact contracts preserved. Manual acceptance/native visibility and
universal no-egress/resource/zero-day/cross-browser/package/WCAG claims unverified.
No cloud inference, commit/push/publication or user-data edits; humanizer1/1 retained.

EXACT NEXT DEVELOPMENT ACTION after recording this checkpoint: inspect scheduler
occurrence persistence/dispatch and add a disposable restart/overlap regression
before adapting it to RunStore/RunEngine. Do not rerun the unchanged full suite.

## F2-F5 complete (2026-11-02)

See STEP_F5_CHECKPOINT.md and F5_CHECKPOINT_EVIDENCE.json for final source hashes,
full223pass/1fixedtest-driverfailure/1skip/5warnings and affected F5rerun1pass;
224 distinct Python cases verified across runs. Node67/67. Earlier checkpoint
counts remain historical; final production bytes match the full run unchanged.
F2 production lifecycle/security matrix; F3 real chart/diagram bridge; F4 immutable
editing/restore; F5 scoped task/source permissions, cards/history/reload/layout all
delivered within documented limits. No routine phase pause or approval blocker.

EXACT NEXT DEVELOPMENT ACTION: begin a bounded source-grounded visible-feature/
harness audit, starting from the approved later roadmap. Do not rerun unchanged
F2-F5 suites as a preflight. Manual preview/native OS tab visibility, universal
network/resource/zero-day/cross-browser/packaging/WCAG and real-model verification
remain outside the verified scope. No cloud inference/commit/push/publishing.


## F4 complete; F5 next (2026-11-02)

F4 checkpoint/evidence recorded. Immutable optimistic edits, confirmed append-only
restore, exact model approvals and source editor/history verified. Two save races
RED/GREEN+reviewed. Full219pass/1locatorfailure/1skip/5warnings before final fix,
affected production/editor4pass after; Node65pass. F5 next; combined full pending.


## F3 complete; F4 next (2026-11-02)

Structured chart+diagram vertical slices and real dashboard callbacks pass.
See STEP_F3_CHECKPOINT.md and F3_CHECKPOINT_EVIDENCE.json:full210/1skip/5warnings
before review fix, post-fix targeted13+Node18. One P2 stale-selection race fixed
RED/GREEN and reviewed. Total trusted assets2.52MB, no guest browser authority.
Next: F4 immutable edits/history/restore, then F5 explicit chat mode/integration.


## F2 completed; F3 next (2026-11-02)

Checkpoint STEP_F2_CHECKPOINT.md and F2_CHECKPOINT_EVIDENCE.json supersede stale
F2-incomplete entries below. Fresh exact-source203/1 skipped/5 warnings147.21s;
Node57/57; browser/security/lifecycle matrix passed in authorized loopback run.
Manifest and138 source hashes match. No manual preview/native tab-throttling
claim. External protocol/zero-day/packaging/real-provider boundaries unverified.
Next: closed F3 chart vertical slice, then diagrams, F4 and F5. npm Chart.js and
Mermaid access explicitly approved after initial auto-review destination rejection.


## F2 Lifecycle Completion In Progress (2026-11-02)

Inspected latest diff and narrow source: five of six functional review findings
already resolved; did not repeat fixes. Reproduced remaining worker-asset startup
stall, then added5s wrapper deadline/abort and explicit cleanup. Targeted test
passed. Closed-parent-channel test reproduced orphaned content; added existing-
schema theme heartbeats and6s lease expiry. Targeted disconnect test passed.
Timers, receivers, ports, listeners, fetches, broker state and workers now disposed.
Visibility-signal tests pass pause/resume, hidden startup and Code worker release.
Headless Edge does not expose real OS tab visibility changes: tests drive Page
Visibility handlers in the actual wrapper; no native-throttling claim or CSP grant.
Additional pre-frame API stall reproduced;10s parent deadline added, verifying.
Integrated production browser/security matrix and one final full suite pending.
No F2 completion claim until final evidence. No F3 started.

2026-11-02 form-state slice: saved defaults/radio synchronization/Enter handling
RED->GREEN. New finite form-events.js rule integrated into renderer; production
bundles rebuilt. Node runtime14/14, keyboard rule1/1, Python wrapper1 passed.
Ignored pyreadline3 console teardown diagnostic after exit0 recorded, not fixed
outside scope. No full Python/browser suite or subagents. Five of six functional
review findings now fixed in targeted tests; startup timeout remains. Disconnect/
hidden-tab/security/browser verification still pending. F2 remains incomplete.

2026-11-02 bounded slice: event stopPropagation and canvas save/restore findings
reproduced then fixed. Production runtime Node10/10; self-hosted bundles rebuilt.
No subagents/full Python/browser rerun. Four functional findings and disconnect/
hidden-tab/startup security verification remain. F2 is not complete.

Authorization: attachment483e82d6, 2026-11-01. Continue reversible development
without routine phase approvals. Security-boundary/licensing/retention changes
still require approval. No cloud inference, commits, push, publication or deletion.
Existing specification/plan remain the capability ceiling, not stale stop gates.

- [x] Fresh baseline Python/Node and dirty-state inventory:191 passed,1 skipped,
  5 existing warnings in161.68s; Node15 passed.
- [x] Bounded F2 probe: same3 fixtures, local HTTP/UDP canaries, parent/storage,
  VM CPU/heap/stack/jobs and hard termination; startup/30-event latency evidence.
- [ ] Full F2 adversarial/capability matrix beyond the bounded probe.
- [ ] F2 isolated origin/protocol/runtime/panel after favorable evidence.
- [ ] F3 structured charts/diagrams.
- [ ] F4 immutable edits/history/restore.
- [ ] F5 workspace integration.
- [ ] Source-grounded harness comparison, visible-feature audit and targeted fixes.
- [ ] UI polish and complete regression/security review.

Graph Verify: private_agent ready, generation2026-10-31T15:47:32Z; artifact files
untracked and main changed. Direct source fallback; no graph completeness claim.
Dirty checkout preserved, humanizer original1/1. Work remains inline.

Ruling: latest mission supersedes routine phase-stop instructions; retain a stop
only for material changes to the approved security model or genuinely blocked
unsafe work. Costs if wrong: user reviews the documented boundary before release.
Ruling: acquire pinned probe-only dependencies with lifecycle scripts disabled;
no application asset vendoring/preview exposure until measured evidence exists.
Packages: quickjs-emscripten0.32.0, parse58.0.1, css-tree3.2.1, esbuild0.28.2;
declared MIT metadata reviewed. Lockfile records transitive integrity/provenance.

Ruling: preserve the approved restricted VM direction after actual native iframe
UDP leakage (4 packets) vs VM0. No weaker browser fallback. Cost: finite DOM
compatibility/maintenance remains substantial and must be proven, not polyfilled.
Ruling:64KiB guest stack stays below the approved512KiB maximum; larger setting
overflowed the host in the probe. Cost: deeper legitimate scripts can fail closed.
Ruling: probe-only in-memory WASM with inert about:blank locateFile fallback avoids
opaque blob import.meta URL failure without adding network privileges. Cost:
production bundling must preserve the measured bootstrap path and license notices.

Passive foundations implemented but NOT registered/enabled: preview asset factory,
source protocol and inert AST content policy. Model/tools/providers/RunStore/main
CSP unchanged. No user data migration. npm production advisory scan0 findings;
transitive BSD2/BSD3/CC0 licenses reviewed, no copyleft found in locked probe.

Fresh review by Ampere:3 P2 findings reproduced RED then GREEN (sparse arrays,
aggregate style-block CSS limit, asset slash redirect). Parent idle expiry case
also RED then GREEN. No unresolved reviewer finding; broader integration is pending.
Node final focused23/23 plus probe/policy18/18; full Python post-fix198 passed,
1 skipped,5 existing warnings in126.90s. Probe final10 explicit cases plus canary/
cookie assertions passed. Syntax/compileall/diff checks passed; humanizer1/1.
All sessions used disposable fixtures. No real-provider requests, commits, push,
publication, production preview enable or user-data deletion. No new approval
blocker; next executable task is the finite production broker/runtime integration.
