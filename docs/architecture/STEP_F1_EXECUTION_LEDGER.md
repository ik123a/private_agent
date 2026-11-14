# F1 Execution Ledger

Scope: approved F1 tasks 1-7, inline execution in the existing dirty checkout.
No commits, cloud calls, user-data deletion, runtime installation or F2 probe.
The latest request permits a documentation/source-based feasibility comparison
now; actual runtime performance/isolation evidence remains an F2 gate.

Graph Verify discovery/coverage reconfirmed: generation 2026-10-31T15:47:32Z,
new run/tool/API/UI files untracked; changed main/partial HTML. Direct source used.
Humanizer pre-existing change: 1 insertion / 1 deletion.

- [x] Baseline:151 passed,1 skipped,5 existing warnings in66.08s.
- [x] Task 1: models and feature gates (6 tests red then green).
- [x] Task 2: schema/repository (8 tests red then green).
- [x] Task 3: atomic staging/approval/recovery (fault/corruption/concurrency tests).
- [x] Task 4: dispatch/disclosure (native and JSON paths; source-reference history).
- [x] Task 5: private APIs/download (auth/Origin, byte caps, inert JSON/ZIP).
- [x] Task 6: bounded state/exact text review/browser (4 widths x 2 themes).
- [x] Task 7: full verification/rollback/checkpoint.

Ruling: artifact_update and user version mutation APIs remain F4-only per the
approved plan; F1 supplies immutable v1 plus version listing/storage foundations.
Ruling: preserve existing checkout and all dirty files; no worktree/commit/reset.

Ruling: retained committed drafts also count toward source quota; their source
copy is kept for exact native-history reconstruction, not silently deleted.
Ruling: reserve manifest.json for the deterministic export manifest; reject a
source-name collision instead of creating duplicate ambiguous ZIP entries.
Ruling: cap run-creation wire bodies at96 KiB before JSON parsing; this protects
the artifact opt-in route without source-bearing validation errors. Oversized
legacy JSON-escaped goals can now return413 even inside the20,000-character bound.
Ruling: invalid multi-call artifact payloads are not retained in run history or
events; all original call IDs/names and explicit rejection results remain. The
rejection states that arguments were not retained; no artifact/batch executes.
Ruling: use the permitted Windows async/process execution path for test fixtures;
two sandboxed pytest processes stalled and were stopped by exact test command
match, then rerun. No user application process was stopped.

Review: five newly reproduced cases fixed native source/prose publication, JSON
history source references, reused call IDs, changed-secret revalidation and
explicit resume after transaction rollback. Source-review light contrast fixed
with browser threshold coverage. Artifact-enabled provisional token/reasoning
events are withheld before classification; legacy streaming is unchanged.
Final rollback rehearsal compares all artifact rows before/after flag off/on and
confirms legacy run creation remains available while disabled.

Test file names were consolidated into models/store/dispatch/API/hardening/review
and frontend/browser suites rather than creating every illustrative plan filename.
Provider files were not changed: RunEngine materializes private history before
the existing transport. Existing activity.css owns exact-source dialog colors.

Final:191 passed,1 skipped,5 existing warnings in145.58s; Node15/15. Original
workspace/activity/shell smokes passed. Syntax/compileall/diff checks passed;
humanizer unchanged1/1. Source-review screenshots checked. F1 checkpoint written.
STOP before F2; no runtime dependency, cloud call, commit/push/publish or deletion.
