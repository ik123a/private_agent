# Harness round 2 — durable scheduling

2026-11-04. Verified: full Python/browser256 passed,1 skipped,5 existing warnings
in681.90s; Node67/67.171 source hashes match; no production edits after full run.
Exact results/log hashes in HARNESS_ROUND2_EVIDENCE.json. Round1's unchanged242-test
suite was not rerun as preflight. Scheduler production browser71.12s in full run.

## Implementation and invariants

The existing CronScheduler retains its single5-second interval loop. It now dispatches
through the existing RunEngine instead of calling router.call_model itself. There
is no second agent loop. RunStore/RunEngine still validate tools, enforce budgets,
persist checkpoints, require exact approvals and block uncertain side effects.

Schedule jobs, occurrence identities and run associations live in the same SQLite
database as durable runs. A BEGIN IMMEDIATE transaction atomically creates a stable
UUID occurrence/run, inserts its association and advances next_run. A crash before
commit rolls back all of these; a crash after commit retains the same identity.
Only the successful claimant dispatches the new run. A repeated tick never starts
an existing occurrence. Concurrent claims serialize through SQLite and uniqueness
constraints. Per-run engine control locks serialize resume/cancel transitions.

Every nonterminal occurrence blocks later occurrences of its job, including paused,
blocked, waiting for approval/external resources and an undispatched queued run.
Other jobs can dispatch independently. A failed claim rolls back, records a visible
job error and does not starve other jobs. A failed post-commit start preserves the
run as PAUSED for explicit retry; retry retains its identity and consumed budgets.

On startup existing RunStore recovery turns interrupted queued/running work into
PAUSED, or BLOCKED when effects are uncertain. Pending exact approvals retain their
action IDs and WAITING_FOR_APPROVAL state. No automatic resume, approval or replay.
Transport/process cancellation does not establish remote rollback. A blocked
in-flight action cannot resume or release the overlap barrier through scheduling.
Waiting-for-approval occurrences can be reviewed/rejected/cancelled; Pause is
rejected so it cannot invalidate the exact approval's review state.

Missed intervals are coalesced into one due occurrence, then next_run is scheduled
from dispatch time; no catch-up storm. Interval is elapsed seconds, not calendar
cron/timezone/DST logic. Concurrent occurrences of the same job are unsupported.
Scheduled models must be explicit local Ollama identifiers; cloud tasks are refused.
Defaults remain12 model calls,10 tool calls and300 seconds, configurable within
the existing run limits. No artifact/conversation/source-disclosure grants are added.

## Migration and UI

Legacy schedules.json remains byte-for-byte intact. Its records and history import
once into SQLite, including duplicate-ID/invalid records with preserved data. Valid
jobs retain intervals/prompts/models/next times but start disabled for review: the
old executor could only prompt a model; enabling tool-capable tasks is explicit.
Unsupported/invalid migrated records remain disabled with a migration error; create
a valid local replacement rather than silently changing their provider/meaning.
Malformed non-list/unreadable legacy JSON fails closed and is never overwritten.

Archive replaces destructive schedule deletion: it disables future occurrences,
retains job/history/run evidence and does not silently cancel active work. Disable
also affects only future occurrences; occurrence cancellation is separate.

Existing schedules panel displays actual run states, occurrence/run IDs, summaries,
blockers and migration/dispatch errors. It polls while visible and avoids replacing
unchanged DOM. Review run opens the existing activity/approval UI; pause/resume/cancel
delegate to RunEngine. UI lists latest20 occurrences per job; durable history remains
in SQLite. There is no new parallel execution or approval system.

## Verification and limits

Initial legacy regression reproduced next_run still due after interrupted dispatch.
New tests exercise atomic rollback/retry, interrupted post-commit dispatch, restart
association, no overlap, independent claim failure, exact approval/rejection, budget
pause, cancellation, uncertain effects and byte-preserving legacy migration.

Production Edge/FastAPI test creates a schedule through existing controls, makes
only the disposable database due, waits for real background dispatch, restarts the
actual backend process, checks the same pending occurrence/run and no extra model
request, approves through the real activity UI, verifies the file/result and archives
without deleting evidence. Uses a synthetic local Ollama fixture, never a real model.

Review found approval-pause invalidation, padded prompt starvation and a concurrent
resume/cancel race. All were reproduced RED and fixed; focused follow-up found no
remaining actionable scoped issue. Final targeted engine/scheduler/API checks31 passed.

Supported deployment remains one owning backend/RunEngine process per data directory.
SQLite serializes occurrence claims, but this is not a distributed worker lease or
active-active backend certification. No OS/provider/MCP rollback guarantee, real
cloud inference, native OS tab visibility, frozen-package or manual preview claim.
