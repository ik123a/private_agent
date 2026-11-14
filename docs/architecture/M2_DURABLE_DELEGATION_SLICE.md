# M2 durable delegation — bounded first slice

M1 acceptance passed (368 Python cases, scoped source correspondence). M2 is IN PROGRESS; do not claim its full gate passed from this slice. Preserve the existing RunStore/RunEngine, UI, legacy worker JSON and all unrelated work.

## First slice

Create bounded report-only child runs through an authenticated existing-run API and the same RunStore/RunEngine. A paused root with no uncertain in-flight action may delegate. The server chooses a stable child UUID from parent/key; identical requests reuse the durable association, while changed specifications conflict. Parent/child metadata and budget reservation commit in one SQLite transaction.

Children inherit exactly the parent's selected model/routing, with no fallback escalation. They receive no tools, host execution, workspace or artifact access. Do not advertise tools or dispatch a forbidden proposal. The existing model/provider adapter and normal execution budgets still apply; no separate model loop. Initial children use the engine's existing final-JSON protocol and report-only acceptance, not a fabricated model success fallback.

Reserve each child's model-call cap by reducing the root's remaining own-call ceiling, conservatively without refund in this first slice; retain the original ceiling and reservation metadata for honest accounting. Leave at least one parent call for later aggregation. Child time cap must not exceed the parent's unused execution-time budget. Nesting is unavailable until its authority/budget invariants are implemented. Independent children use existing admission limits. No inference occurs merely from reconstructing stored relationships after restart.

An explicit parent resume must not run ahead of unfinished children. Parent cancellation propagates through the same engine controls. Existing cancelled/uncertain/restart protections remain; do not silently retry unknown effects. Child results are report drafts with explicit response-only verification; optional required JSON fields are structural checks, not semantic truth. Unsupported file/effect claims remain rejected by M1 acceptance.

Persist role, logical task key, parent ID, owned proposal paths and result contract. Declared overlapping ownership conflicts instead of silently merging edits. Report-only workers cannot edit anything; executable coding/worktree isolation requires later repository/edit/sandbox milestones. Full dependency orchestration, automatic aggregation, legacy UI routing and conflict-aware proposal merging remain later M2 work before its full acceptance gate.

## Compatibility work

The current legacy SubagentManager persists JSON but does not reload it, and a fresh process can overwrite old history when it saves a new worker. Reproduce and fix read-only history projection/non-destructive merge independently. Retain unknown fields and malformed/duplicate records safely. Saved old running work is historical/paused, never reported as still executing or automatically resumed. History-only controls must be honestly unavailable until a durable follow-up bridge exists. Do not delete records or rewrite the real user's state during tests.

Then route the existing subagent production controls through durable engine-backed workers, preserving API presentation and legacy records. Do not leave new work on a competing non-durable execution path when M2 is declared complete. Use synthetic providers, temporary state, targeted tests, scoped review and integrated checkpoints.

## Ownership and tests

Coordinator: RunStore child creation, RunEngine child scope/budget/control integration, run API and focused durable-child tests. Worker: legacy history projection/merge in subagents.py and its dedicated tests only. They must not revert or overlap each other's edits.

First RED cases: legacy history loss/overwrite; child identity/restart relationship; exact provider/permission narrowing; insufficient parent budget; duplicate/conflicting task key; disallowed child tool call; parent cancellation and required result rejection. No cloud inference, installs, commits/publishing, unrestricted JS/host execution or user-data migration.
