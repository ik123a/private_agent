# F5 conversation/artifact integration — checkpoint complete

2026-11-02. Existing vanilla Obsidian Atelier workspace and F1-F4 contracts retained.
This milestone adds explicit task/metadata integration, not new guest authority.

## Implemented

- Per-conversation Artifact task opt-in, separate cloud source consent and actual
  durable runs/approvals. Ordinary prose keeps its legacy path. Text-only composer
  mode rejects attachments rather than silently discarding them. Source is not
  copied into saved chat HTML/localStorage; only mode/run/selection metadata is.
- Selected immutable version references persist with the task. Server validates
  conversation/ID/version binding before dispatch, and bounds read access to those
  versions plus versions created by that run. Entrypoint metadata and bounded
  artifact reads expose type/title/file names so real models need not guess a
  full replacement manifest. Current known secrets are rechecked at binding/read.
- Real metadata cards reconcile heads on focus/state changes, including terminal
  run user edits. Replay/restoration does not start previews or resume paused runs.
  No fabricated terminal SSE reconnection. Scope changes immediately clear cards,
  selection/consent and the old monitor; late source/metadata/task responses cannot
  replace newer scope/task choices.
- Task model/consent/selection are captured before asynchronous settings reads.
  Same-browser legacy and artifact conversation writes share a FIFO queue so an
  old HTML save cannot overwrite newer mode/run/reference metadata. This does not
  claim multi-tab/multi-process conflict protection for legacy conversation JSON.
- Artifact width has its own preference (360–960px) and leaves at least360px chat
  on split layouts. Narrow Conversation/Artifact tabs retain the composer DOM and
  draft; Conversation disposes the preview. Overlay background is inert. Keyboard
  resizing, frame title, focus restoration and dark/light layouts are exercised.
  Context's existing width/preferences remain separate.

## Verification so far

The real FastAPI/SQLite/browser fixture uses a disposable loopback synthetic
provider. It exercises ordinary chat, explicit task creation, review/approval,
chart preview, eight theme/viewport cases, terminal-run user editing, focus head
reconciliation, selected-version read/update with approval, reload and wrong-
conversation suppression. No configured provider or cloud inference was called.

RED/GREEN evidence includes stale visual selections (F3), save snapshot/view races
(F4), version-reference validation, Python3.10 stalled-body asyncio timeout,
source-card accessibility-name conflict with the existing shell, close focus after
opener refresh, task-snapshot conversation switching, late task GET restoration,
and overlapping legacy/artifact conversation persistence. Scoped reviewer resolved
the task-navigation finding; no other concrete finding in that review/follow-up.

Final targeted F5/reference/editor checks: **4 passed in56.91s**. Combined full
regression: **223 passed,1 failed,1 skipped,5 existing warnings in257.14s**. The
sole failure was in the new F5 test driver: this installed Playwright immediately
accepts an async polling predicate's Promise, including one resolving to false.
A blank-page experiment confirmed this. Replaced the two async predicates with
bounded polling of settled HTTP responses; the affected complete F5 browser case
then **passed in25.42s**. No production source changed. The other223 passing cases
were not needlessly rerun. Thus224 distinct Python cases are verified across the
full run and corrected-case rerun; do not describe this as one clean224-pass run.

Standalone Node: **67 passed,0 failed**. Skip: unavailable Windows symlink creation.
Warnings: existing FastAPI lifecycle and third-party entry-point deprecations.
Syntax, backend compileall and git diff --check passed. All160 source/config hashes
were checked; only scripts/smoke_artifact_chat.py changed after the full run.
F5_CHECKPOINT_EVIDENCE.json records final hashes, exact counts/timings, test IDs,
log digests and that sole test-driver difference. F2/F3/F4 evidence stays separate.

Production manifest/lock/input/asset/notice hashes verified:13 build inputs,
54 dependency notices, **2,524,633 total asset bytes**, below4MiB, no ELK shipped.
Dark desktop and light mobile screenshots inspected; eight F5 theme/width cases
asserted. Same-browser persistence overlap, late previous-task restore and late
explicit task GET all have held-response browser regressions. No manual preview.
humanizer retains its original1 insertion/1 deletion; no user data/config changes,
real cloud inference, commits, pushes or publication.

F2-F5 are complete within this documented scope. No required F2-F5 implementation
remains for this round. Next development action: begin the separate source-grounded
visible-feature/harness audit in REMAINING_DEVELOPMENT_LEDGER.md; do not rerun these
unchanged full suites first. For manual acceptance, restart a loopback backend
with the two explicit opt-in flags; that manual acceptance has not been performed.

## Explicit limits

Headless Page Visibility signals are synthetic; OS tab throttling/suspend/discard
is not verified. External DNS/IPv6/every network protocol, browser/VM/dependency
zero-days, universal renderer CPU/memory guarantees, cross-browser behavior,
frozen packaging, full WCAG, multi-process deployment/power-loss and real model
compatibility remain unverified. No manual preview verification is claimed.

Draft editor text is memory-only until Save; closing/reload discards unsaved text.
Type/title identity is fixed. There is no drag graph editor, guest library import,
runtime storage/network, background feed, publishing, delete/prune or unrestricted
browser-JavaScript fallback. Image export chooses the first live dashboard visual.
Source quotas and selected model/source/workspace permissions remain enforced.
No commits/push/publishing; existing dirty work, data and humanizer preserved.
