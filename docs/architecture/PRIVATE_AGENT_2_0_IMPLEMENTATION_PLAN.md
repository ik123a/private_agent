# Private Agent 2.0 sequential implementation plan

2026-11-11. User master requirements copied unchanged to PRIVATE_AGENT_2_0_REQUIREMENTS.md. Work directly in resolved existing tree; never reset/clean/commit/push or discard inherited changes. Use existing architecture and complete milestone acceptance gates before advancing.

1. M0: record current Git/source/environment/test baseline; source-inspect new unsafe paths; create architecture/gaps/security/acceptance/progress/evidence. DONE with bounded tests, known failures/blocked unsafe checks retained.
2. M1 first bounded slice: RED terminal resurrection and unsafe host-exec/false-proof fixtures; make terminal run states absorbing transactionally; static-only AST verification; fail closed before uncontained sequential execution; restore targeted HTML contracts. Adapt new orchestration tests to synthetic network and truthful unavailable/static-only evidence. Do not silently skip tests or certify model quality.
3. Complete remaining M1: full validated transitions and typed receipts, approval deadlines/revocation, idempotency/restart reconciliation and central concurrency limits. Keep engine/store single trusted execution path.
4. M2: persist parent-child graph and ownership through existing RunStore/Engine, provider and permission/budget ceilings, cancellation and evidence aggregation; start without broad child tool authority. No parallel orchestration engine.
5. M3 -> M4 -> M5 -> M6 -> M7: bounded repository intelligence; approved optimistic patches/rollback; genuinely isolated execution; local/optional remote Git; seeded-bug coding autonomy gate. No unapproved dependency/sandbox installation or host opt-in.
6. M8 -> M9 -> M10: passage research/recovery; verified offline scoped memory; measurable provider contracts. Live suite optional and separately authorized; cancelled model benchmark is not a prerequisite.
7. M11 -> M12 -> M13: scoped computer use, separate full-app previews, independently verified MCP/skills/plugins. Authority changes require review; preserve restricted artifact VM.
8. M14 -> M15 -> M16: document/media/data workflows, proactive schedules, actual profile/backup isolation with backup-first disposable migration tests.
9. M17 -> M18 -> M19: evidence-based evaluation, real UI/a11y contracts, clean Windows packaging/release gates. Existing observability/UI/tests support earlier milestones continuously; these are not excuses to delay correctness.

Every slice: inspect current files -> failing regression where appropriate -> smallest implementation -> targeted/security/restart/concurrency checks -> bounded review -> regression checkpoint -> append progress and handoff. Full regressions at integrated checkpoints, no repeated unchanged baseline. Optional external/live facilities remain unavailable until authorized and genuinely testable. Do not mark M1 complete merely for the first safety slice; no later milestone is complete from architecture scaffolding.

Final M1 safety checkpoint: original 52-module Python 310 passed/1 skipped/5 warnings (382.72s); Node 76 passed; final 194 scoped hashes match. Concurrent new ad/persona/first-run tests excluded pending safety review. M1 full gate remains incomplete; next illegal nonterminal-transition RED test precedes one shared transition contract. Full evidence and limitations in PRIVATE_AGENT_2_0_VERIFICATION.json.

## Lifecycle follow-up checkpoint — 2026-11-11

The shared nonterminal/terminal transition contract is now implemented and verified: targeted52 pass; integrated315 pass/1 skip/5 warnings (492.09s);195 scoped source hashes match. Node76 evidence reused by unchanged58 frontend/Node hashes. Earlier missing-transition statements describe the baseline. M1 remains partial for approval expiry, typed receipts/structured failures and concurrency gates. User separately authorized bounded external development-worker probes; all current inference attempts failed/timed out, not a working integration or measured savings. Product local-only unchanged. See STEP_PA20_M1_LIFECYCLE_CHECKPOINT.md and DEVELOPMENT_WORKER_ROUTING.md for exact current scope, evidence, constraints and next action.

## Approval/admission disposition — 2026-11-11

Approval expiry and per-engine admission limits are now implemented/verified. Earlier pending statements are historical. Integrated326 passed/1 skipped/5 warnings, followed by final147 affected passes after3-file guard/native fixes;198 scoped source hashes, Node76 reused by58 unchanged hashes. M1 remains partial for typed receipts/structured failures and final acceptance audit. Detailed limits and next action: STEP_PA20_M1_APPROVAL_ADMISSION_CHECKPOINT.md.

## M1 final acceptance — 2026-11-11

M1 PASSED for the documented single-process contract:368 Python passed/1 skipped/5 warnings (302.54s),201 scoped hashes match; Node76 reused by58 unchanged hashes. See STEP_PA20_M1_CHECKPOINT.md and M1_ACCEPTANCE_AUDIT.md. Earlier M1-partial statements are historical. Plan gate count M0+M1=2/20 (10%); M2 next, later milestones not signed off. No live/OS/whole-tree certification.
