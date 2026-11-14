# F4 versioned editing — checkpoint complete

2026-11-02. Uses existing RunStore, artifact quotas, authentication, disclosure
policy and exact typed approvals. No user-data migration/deletion or host-code
permission is introduced. Artifact schema2 is additive: a separate direct-user
request receipt table; schema1 rows/versions remain readable, future unknown
schema versions fail closed. Retention stays unchanged.

## Delivered

Authenticated POST versions/restore commands require request UUIDs and an expected
head. BEGIN IMMEDIATE serializes append/head/receipt/event commits. Identical
request replay returns its receipt, changed replay/stale head409; one competing
writer wins. Restore requires explicit confirmation and creates a new version
with provenance, never rewinds/deletes history. Source/type schemas, secrets,
50-version cap and storage/body limits are rechecked before writes. Fixed type/
title identity is retained in this bounded source editor.

artifact_update is a typed write tool, scoped to selected IDs/conversation and
the actual head, with exact-source approval, inert drafts and source-reference
history. Commit revalidates head/permissions/secrets; stale approval cannot write.
Model and direct-user versions record their own origins/provenance. User edits
to terminal-run artifacts emit metadata events without changing terminal state
or copying source into events/conversation HTML. Existing create/read preserved.

The workspace offers version selection, in-memory plain-text/file/JSON editing,
Save new version, full-file text comparison, and confirmed Restore version.
Save/restore/history/reload stay in Code; Preview is always an explicit action.
Conflicts keep the draft and expose the current version list. Save request IDs
stay stable across retries of unchanged buffers. No automatic rebase/merge,
filesystem path, drag graph editor, raw SVG or guest download authority.

## Evidence and pending review fix

New transaction/API tests9 passed, including 50-version/storage limits. Broader
artifact regression40 passed before the added version-limit case. Editor Node2
passed; whole Node checkpoint65 passed. Real browser verifies save, source-safe
comparison, immutable history, restore,409 draft retention, reload without preview
and structured chart JSON edits. Expected409 logs are intentionally observed.

Reviewer found a save snapshot race. Real-browser held-request RED reproduced
that the editor remained mutable; edit controls now lock while saving and that
regression passes. Follow-up review found preview generation changes (e.g. Compare
during Save) can bypass the control-reset guard and strand the same draft disabled.
This follow-up also reproduced RED in the held-request browser test. Save outcome
and cleanup now bind to the same draft/artifact identity independently of preview
generation; navigating to another source changes that identity. Reviewer confirms
both findings resolved. No remaining finding in the bounded review.

Full regression before follow-up fix: **219 passed,1 failed,1 skipped,5 existing
warnings in207.45s** (build/f4-checkpoint.xml). The sole failure was a now-ambiguous
test source locator matching both saved source and comparison pre, corrected to
select the saved-source pre. Post-fix affected production browser/VM, held-save
editor flow and frontend contracts: **4 passed in83.67s** (build/f4-postreview.xml).
This includes the whole F2 production security/lifecycle matrix. No unchanged
full suite repeated; the final F5 milestone will run the combined regression.
F4_CHECKPOINT_EVIDENCE.json retains final hashes and changed-since-full paths.
F3/F2 evidence remains separate. F4 complete within these stated verification
limits. Next: F5 explicit conversation-scoped artifact mode/references and layout.
No manual preview claim or cloud inference/commit/push/publication; humanizer and
all prior dirty work preserved.
