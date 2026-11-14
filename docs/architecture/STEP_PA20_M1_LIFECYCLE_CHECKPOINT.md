# M1 lifecycle contract checkpoint

2026-11-11. M1 remains PARTIAL. The shared state-transition slice is now verified; approval expiry, typed receipts and independent concurrency limits remain pending. No later milestone was declared complete.

## Changes

- backend/core/runs.py: one explicit transition map; validate update and attempt-transaction state changes atomically; retain terminal metadata updates; reject illegal state changes and roll back snapshots/events/attempt changes. Artifact completion uses its actual prior state. Approval decisions use the shared state-event validator. Engine resume accepts only queued, paused, blocked or external-resource-wait states, with the existing in-flight/backoff barriers.
- Trusted direct dispatch QUEUED->RUNNING and prepared artifact proposal QUEUED->WAITING_FOR_APPROVAL remain supported for existing store callers. State validity never grants tool permission or verifies a task goal.
- tests/test_run_lifecycle.py: illegal nonterminal transitions, raw attempt-transaction bypass, failed model commit/active attempt rollback, approved lifecycle and restart/cancellation coverage.
- tests/test_pa20_execution_safety.py, tests/test_streaming_store.py, tests/test_streaming_routes.py: completion fixtures now enter RUNNING first, rather than relying on the illegal QUEUED->COMPLETED shortcut. Existing assertions retained.

## Evidence

RED:3 failed/2 passed in1.39s (build/pa20-m1-lifecycle-red.log). Targeted gate:52 passed,5 existing warnings in11.20s (build/pa20-m1-lifecycle-targeted.log/XML). Final integrated original52 modules plus lifecycle:315 passed,1 skipped,5 existing warnings in492.09s (build/pa20-m1-lifecycle-full.log/XML). The skip remains Windows symlink availability.

Node76-pass evidence reused after all58 frontend/Node evidence-source hashes matched; no frontend/Node source changed. Frozen195 scoped source hashes match after completion (build/pa20-m1-lifecycle-source.json). Concurrent ad/persona/licensing/first-run tests remain excluded pending review. No fresh certification of those features.

A narrowly scoped smaller-model reviewer found no actionable issue in transitions, rollback, approval, artifact or recovery compatibility; reviewer ran no tests and made no edits. Graph index/coverage tools were attempted and transport remained closed, so direct source fallback was used without a graph-completeness claim.

## Authorization and limitations

User separately authorized external NVIDIA/OpenCode development workers and confirmed a Hermes-stored NVIDIA key. Only synthetic read-only probes were sent; all returned errors/timeouts, with no usable worker output. This new authorization does not change product local-only defaults. See DEVELOPMENT_WORKER_ROUTING.md for precise outcomes, the interrupted Hermes updater incident and remaining setup constraints. No secrets were copied into source or reports. No commits, pushes, publishing, user-data deletion or artifact/MCP permission expansion.

**Exact next M1 implementation action:** write deterministic RED tests for server-stamped approval deadlines, restart preservation, stale/expired acceptance, expiry between approval and dispatch, legacy missing-deadline fail-closed behavior and rejection after expiry. Add the smallest shared deadline check before any new tool dispatch; preserve reconciliation of already committed receipts and never retry uncertain effects. Then address typed receipts, structured failure categories and bounded independent concurrency before M1 acceptance review.
