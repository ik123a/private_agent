# M1 acceptance audit

2026-11-11. Status: PASSED for the supported contract. Integrated368 passed/1 skipped/5 existing warnings (302.54s);201 scoped source hashes match after completion. This is the existing single-process/event-loop durable engine contract, not certification of live models, arbitrary goals, OS containment or all 2.0 milestones.

## Requirement evidence

1. State transitions: shared validated RunStore transition map; invalid update/model/attempt changes roll back snapshot/events. Terminal states remain absorbing; terminal metadata updates remain supported.
2. Durable identifiers: existing SQLite run IDs and schedule occurrence/run association retained. Every new tool proposal receives a server action UUID.
3. Ordered events: SQLite event sequence and bounded replay/SSE remain; receipt events commit with the associated snapshot checkpoint.
4. Attempt identifiers: existing model attempts plus a new tool-attempt UUID/count in each typed receipt. Earlier attempts remain in events.
5. Idempotency: action fingerprint/repetition checks, exact approvals, in-flight barriers, durable receipt binding and completed/uncertain action replay rejection. Artifact domain receipts retain their existing atomic idempotency.
6. Durable steps: current_step/milestones/observations and successful tool receipt share one transaction. A failed checkpoint after a real filesystem effect rolls back success metadata and records uncertainty.
7. Typed receipts: ToolReceipt and ToolFailure enforce outcome consistency, finite timestamps, literal booleans, canonical argument/output digests and exact run/action/tool binding. Receipts do not duplicate raw arguments/output or assert semantic factual truth.
8. Retry/cancel: uncertain effects are blocked/nonretryable; confirmed artifact rollback permits explicit retry under still-valid approval/budget, with a different attempt UUID. Queued cancellation/shutdown cannot dispatch. Completion that wins a cancellation race remains truthful.
9. Checkpoints: existing snapshots/events/attempts plus receipt/failure fields persist in the same SQLite database. New fields are additive; legacy records are retained.
10. Recovery: interrupted new dispatched receipts become UNCERTAIN; succeeded receipts reconcile without redispatch; invalid bindings block while retaining evidence. Legacy unknown in-flight identity stays blocked rather than receiving fabricated proof.
11. Independent execution: per-engine limits default to four active/64 waiting runs. Queued work is visible and consumes no model/tool calls until admitted. No distributed lease or provider-specific quota claim.
12. Deadlines/budgets: existing time/model/tool/stream limits retained; server approval deadlines add a15-minute admission window. Actual token/cost metering remains M10/M17 work, not inferred from call counts.
13. Failure categories: bounded validation/execution/interrupted/verification categories, fixed codes and strict uncertainty/retry flags. Raw exception messages are not copied into failure/receipt metadata.
14. Approval expiry: new proposal server stamps, nonrenewal on save/restart, acceptance/dispatch/artifact commit checks, legacy fail-closed behavior and denial after expiry. Native proposals receive a matching non-executed failure tool result before a fresh model turn.
15. Acceptance: existing file/hash/artifact checks and unsupported-effect claim rejection retained. Tool output must have literal verified=True and finite canonical JSON. Arbitrary natural-language goals are not perfectly verifiable.

## Required acceptance cases

- Restart survival: RunTests.test_restart_pauses_running_task; ToolReceiptTests.test_restart_reconciles_dispatched_receipt_as_uncertain; approval restart and scheduler tests.
- No cancelled-run resurrection: RunTests.test_cancel_propagates_to_model; terminal-state regression and RunCapacityTests queued cancellation.
- No double approval consumption: ApprovalExpiryTests.test_dispatch_claim_is_exact_and_at_most_once; ToolReceiptTests.test_completed_action_identity_cannot_be_claimed_again.
- No blind uncertain replay: ToolReceiptTests.test_uncertain_effect_receipt_survives_restart_and_blocks_retry; test_checkpoint_failure_rolls_back_success_receipt_and_blocks_replay.
- Distinct concurrent identities: RunCapacityTests.test_active_limit_queue_cancellation_and_durable_identities.
- Failed final verification does not become verified completion: existing test_repair_round1.py goal-acceptance cases, including missing requested file, final write recheck, hash mismatch and artifact absence.
- Invalid transitions rejected: LifecycleTests and ExecutionSafetyTests terminal rollback.
- Existing engine tests: original reviewed regression modules plus all new M1 tests in build/pa20-m1-complete.xml/log. Do not mark this item passed before the run completes.

## Scope and limits

Supported service remains one process/event loop; concurrent Uvicorn workers are unsupported. Host clock/database are trusted. A deadline cannot undo already dispatched work. Receipt success for MCP means a protocol result, not proof of a remote claim. Legacy in-flight records without sufficient identity/receipt remain blocked. Existing artifact domain receipts are preserved for older artifact work. Manual effect inspection, true power-loss testing, OS sandboxing, provider-specific resource quotas and live model quality are not certified here.

Concurrent ad/persona/licensing/first-run additions remain preserved but outside this reviewed test scope. Node evidence may be reused only with unchanged frontend/Node source hashes. Headless browser results are automated checks, not manual preview/desktop visibility verification. No external inference or installs occurred in this M1 round.

Exact current source freeze: build/pa20-m1-complete-source.json. Pure models:26 passed; initial integration RED5failed; failure-classification RED3failed/6passed; binding RED1failed/10passed; targeted integration147 passed (31.42s); latest model/engine-focused39 passed (3.30s). Integrated result and review disposition must be appended after completion.

Final acceptance: all eight conditions above passed in the integrated gate. Node76-pass evidence reused by58 unchanged frontend/Node hashes. Full evidence: STEP_PA20_M1_CHECKPOINT.md and PRIVATE_AGENT_2_0_VERIFICATION.json. Milestone-count progress is2/20 (10%); this is not a time-weighted estimate.
