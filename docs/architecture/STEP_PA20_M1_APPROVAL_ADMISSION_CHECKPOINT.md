# M1 approval expiry and bounded admission

Verified composite checkpoint: integrated326 passed/1 skipped/5 warnings (378.57s), then final affected147 passed/5 warnings (33.36s). Full snapshot198, final snapshot198, with exactly3 later changed files covered by the affected gate; no claim of one full-current-tree pass. Node76 reused by58 unchanged hashes. M1 remains partial.

2026-11-11. M1 is PARTIAL. This round strengthens the existing RunStore/RunEngine; no competing scheduler or agent loop, cloud inference, dependency installs or product permission expansion.

## Behavior and files

- backend/core/approval_policy.py: shared 15-minute approval admission window. Missing, malformed, non-finite, future-issued and expired dates fail closed. The host wall clock is trusted; this is not protection against a hostile host changing time or stored records.
- backend/core/runs.py: stamp fresh proposals with server dates in update, model-turn and artifact-proposal writers. Saving the same proposal cannot renew its deadline. Retain legacy records, but require a fresh proposal if their deadline is absent/invalid. Expired acceptance records an audit event, clears pending approval and pauses transactionally before returning an error. Rejection remains supported after expiry.
- The engine claims an exact approved pending action atomically before new non-read dispatch, checking the persisted action, approval audit, deadline, budget and in-flight barrier. Concurrent claims of that pending action serialize. This is not a claim of distributed exactly-once execution; uncertain effects still block continuation.
- backend/core/artifact_service.py: mutating artifact commits independently check the deadline inside the existing transaction. Previously committed receipts reconcile after expiry without creating another version. The engine pauses and clears stale pending receipt work, avoiding a redispatch/reconciliation loop. Explicit user edits/restores and read-only tool paths keep their existing contracts.
- RunEngine defaults to four active runs and 64 waiting runs. Admission wraps the existing execution method with a semaphore. Extra work remains visibly QUEUED, without model/tool budget consumption until admitted. Excess admission is rejected while preserving the durable record for explicit resume. Cancellation/shutdown prevent queued dispatch. Limits are per engine in the supported single-process/event-loop deployment, not provider quotas or multi-worker leases. Completed task-map retention is unchanged.
- tests/test_approval_expiry.py: server dates/nonrenewal/restart, expired acceptance, legacy missing dates, backwards-before-issue clock, denial after expiry, expiry before dispatch/while queued, concurrent exact claiming, artifact commit expiry and old-receipt reconciliation.
- tests/test_run_capacity.py: active/queue bounds, cancellation, admission rejection, durable identities, visible resumed queueing and shutdown/restart with no queued model call.

The deadline admits a new action; it does not forcibly terminate an action already dispatched. It is checked on acceptance/dispatch, not by a new background expiry loop. The existing approval details show persisted metadata; automatic deadline countdown/status refresh remains a UI follow-up. Expired or legacy approval pauses require explicit resume and a fresh model proposal. No pending records or artifact drafts are deleted.

## Evidence and review

Expiry RED: six failed/one passed in 4.94s. Initial expiry integration: 78 passed, five existing warnings in 46.90s. Capacity RED: two failed in 1.85s. Final combined targeted set: 82 passed, five existing warnings in 43.86s (build/pa20-m1-admission-targeted.log/XML). Logs retain the authoritative RED sets; an earlier mistyped scheduler filename collected no tests and was corrected before the targeted result.

Scoped read-only reviews found no actionable issue in expiry/claim/receipt recovery or capacity/shutdown paths. Reviewer made no edits or test runs. Graph index/coverage tools were attempted but transport remained unavailable; current source was read directly, without a completeness claim.

Integrated original-scope Python/browser gate is recorded separately in build/pa20-m1-admission-full.log/XML. Concurrent ad/persona/first-run test modules remain outside the reviewed scope. Node 76-pass evidence is reused only after all 58 frontend/Node source hashes match. The initial full-run source snapshot is build/pa20-m1-admission-source.json (198 scoped files).

A post-freeze probe found an extremely large legacy integer timestamp raises OverflowError rather than cleanly returning invalid (build/pa20-m1-expiry-integer-red.log). It does not authorize dispatch. Repair and affected-scope verification must be recorded before claiming the final guard green; do not represent the earlier source snapshot as the repaired source.

## Next M1 work

Add strict typed, durable tool-call receipts and structured failure categories. Begin with deterministic malformed receipt regressions, including a string value for verified, and prove uncertain effects remain non-retriable. Preserve current artifact receipts, immutable storage, MCP exact approvals and scheduling associations. Audit all M1 acceptance gates before advancing to M2. Provider-specific quotas, multi-process leases, perfect natural-language verification, actual OS sandboxing and live-model readiness remain outside this slice.

## Final corrections

The legacy integer guard now catches overflow and returns invalid. Expiry also appends the matching native tool result with approval_expired/executed=false/verified=false before a fresh provider turn, including expiry between claim and artifact commit. RED2failed/9passed (2.38s), then final147 affected cases passed. Test SQLite connections close explicitly; the initially failed own temporary fixture was verified synthetic and removed after handles closed. Source correspondence, exact logs and scope limits are in PRIVATE_AGENT_2_0_VERIFICATION.json.
