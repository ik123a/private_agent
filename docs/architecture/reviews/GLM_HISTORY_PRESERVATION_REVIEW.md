# GLM history-preservation review — independent verification of the M2 repairs

2026-11-11. GLM Flash tests-only worker. Scope: independent verification of the
history-preservation repairs reported in
`GEMINI_SUBAGENT_HISTORY.md` against the P1 blockers in
`COORDINATOR_M2_HISTORY_REVIEW.md`. Workspace: D:\Projects\private_agent
(C: junction verified before work).

## Ownership and files

- `tests/test_subagent_history_preservation_review.py` — new file, created this round.
- `docs/architecture/reviews/GLM_HISTORY_PRESERVATION_REVIEW.md` — this report.
- `backend/core/subagents.py` and `tests/test_subagent_history.py` were read
  only, never modified. The dirty tree, other agents' edits and the humanizer
  plugin are untouched.

## Exact commands and results

1. Existing history module (one run, as instructed):

```
python -m pytest tests/test_subagent_history.py -v
→ 14 passed in 0.64s        (before this round's fixes)
→ 14 passed in 0.54s        (after the shape fix — no regression)
→ 14 passed in 0.84s        (after the backup-verification fix — no regression)
```

Matches Gemini's reported Round 2 GREEN (14 passed).

2. New targeted review module:

```
python -m pytest tests/test_subagent_history_preservation_review.py -v
→ 3 failed, 6 passed in 1.58s   (round 1, before the shape fix: genuine defect)
→ 15 passed in 0.66s            (after the shape fix; 4 new cases added)
→ 2 failed, 16 passed in 3.50s  (round 2 RED: same-size wrong-byte backup
                                 accepted and original destroyed; no digest
                                 verification helper existed)
→ 18 passed in 0.79s            (after the backup-verification fix)
```

(The intermediate 4 failed / 5 passed run included one failure caused by my own
MagicMock `.await_count` mistake, corrected in the test file only.)

## Fix applied (this round, authorized ownership expansion)

`backend/core/subagents.py::_persist` — history persistence only. Smallest fix:

- The replacement condition now treats **any existing store file whose parsed
  JSON is not a list** like the corrupt case: `is_corrupt or (file exists and
  not isinstance(raw_data, list))` → `_backup_corrupt_store(store_path)` must
  produce a verified backup of the exact original bytes before any rewrite;
  failure keeps the original untouched (fail closed).
- A **missing** store file is distinguished from an existing file containing
  JSON `null` via the `os.path.exists(store_path)` check: only an existing
  file requires a backup. This matters because both parse to
  `(None, False)` in `_read_raw_store()`.
- Raw-list behavior, duplicate handling, active-merge behavior, the corrupt
  path and existing `.corrupted`/`.corrupted.<N>` backup semantics are
  unchanged; `_backup_corrupt_store` (the existing helper) is reused as-is.
- No changes to execution, providers, routing, permissions or public APIs;
  `runs.py`, frontend, other workers' files and humanizer untouched.

## Backup verification fix (coordinator-reproduced gap, round 2)

Gap: `_backup_corrupt_store()` verified a newly created backup by **file size
only**, so a backup containing same-size wrong bytes was accepted and the
original became unrecoverable after replacement.

Fix (backup helpers only, in `backend/core/subagents.py`):

- New `_file_digest(path)` helper: SHA-256 of a file's bytes, `None` on any
  read error.
- `_backup_corrupt_store()` now verifies the fresh backup by matching digest
  against the current original (size check removed in favor of content
  equality): mismatch, truncation, missing file or an unreadable copy returns
  `False` → `_persist()` fails closed and the original stays untouched.
- The pre-existing `.corrupted` short-circuit still uses exact byte equality;
  existing backups, raw cold records, duplicates and the missing-vs-null
  distinction are unchanged.

RED-first evidence (`TestBackupByteVerification`, all failures assert the
original bytes remain unchanged):

- `test_same_size_wrong_bytes_backup_fails_closed` — RED pre-fix: faulty
  same-size copy accepted, store overwritten, original destroyed. GREEN
  post-fix.
- `test_backup_verification_read_failure_fails_closed` — RED pre-fix
  (AttributeError: no verification helper). Simulates an unreadable backup
  during verification via a patched `_file_digest` (test seam disclosed);
  fails closed post-fix.
- `test_truncated_backup_fails_closed` — GREEN in both runs (the previous
  size check already rejected truncation); retained to pin the behavior under
  the new digest verification.

## Reproduced defect — checklist item 5 (RED, now FIXED)

**`SubagentManager._persist()` silently destroyed valid JSON whose top level is
not a list.** Originally reproduced for dict-root, string-root and number-root
payloads (RED, 3 failed):

```
FAILED TestUnexpectedTopLevelShape::test_non_list_valid_json_is_not_silently_destroyed[dict-root]
FAILED ...[string-root]
FAILED ...[number-root]
Failed: Original data was silently destroyed: neither the store nor any
.corrupted backup holds the original bytes
```

Mechanism (exact source, `backend/core/subagents.py`): `_read_raw_store()`
returns the parsed payload with `is_corrupt=False` for any valid JSON. In
`_persist()`, only `isinstance(raw_data, list)` fed `raw_entries`; every other
valid shape fell into the bare `else: raw_entries = []` branch. The store was
rewritten with active-agent dicts only — with **no backup**, because the
corrupt-store backup path was keyed on `is_corrupt`. This was the same loss
family as coordinator P1 blocker 1 (persistence must preserve the original
cold records or retain a complete verified backup before any transformation).

**Fix applied this round (see "Fix applied" above); all 15 review tests now
pass, including dict, string, number, boolean (`true`/`false`) and JSON
`null` roots, the missing-file/null distinction, and a backup-failure
regression for unexpected valid JSON.**

## Verified GREEN (focused regressions, no duplication of Gemini's 14 cases)

1. **Raw cold stream preservation (item 1)** — `_persist()` with no active
   agents reproduces the raw list exactly (None, numbers, bare strings, empty
   and non-string ids, both conflicting duplicates). A duplicate id that also
   matches an injected active worker merges once with the active record
   (`history_only: False`) while the second duplicate survives verbatim and
   malformed neighbours stay untouched.
2. **Required-backup failure (item 2)** — with an existing unrelated
   `.corrupted` backup present AND `shutil.copy2` patched to raise OSError,
   `_persist()` fails closed: original corrupt bytes unchanged, old backup
   unchanged, no new numbered backup, no `.tmp` residue. (Extends Gemini's
   basic no-existing-backup case to the combined scenario.)
3. **Unrelated backups never overwritten (item 3)** — covered inside the
   same-size test below: pre-existing `.corrupted` and `.corrupted.1` are
   byte-identical after persist; a distinct new backup holds the current
   original.
4. **Same-size different-content backup (item 4)** — a same-length but
   different-byte `.corrupted` file does not count as a valid backup; a
   distinct numbered backup of the current original is created and the
   original corrupt bytes are recoverable from it.
5. **No inference on load (item 6)** — repeated `list_all()` /
   `get_record()` / `_load_history()` with a counting provider mock and
   `asyncio.create_task` patched: zero calls, zero tasks created,
   `SubagentManager._tasks == {}`; running-status cold records still project
   as paused/history_only.
6. **Task teardown lifetime (item 7)** — spawned workers against a hanging
   synthetic provider are cancelled, gathered with
   `return_exceptions=True`, all report `cancelled()`, `_tasks` empties, and
   no non-done task leaks past the baseline task set. The fixture cancels and
   collects before mocks/globals restore (monkeypatch finalizes after the
   fixture's teardown because the fixture depends on it), mirroring the
   repaired pattern Gemini reports.

## Graph-tool disclosure

`codebase-memory-mcp` was reachable in earlier rounds but holds **no index for
D:\Projects\private_agent**; this round's verification used bounded exact-source
fallback (direct reads of `subagents.py`, `test_subagent_history.py`, the two
review docs, and targeted pytest runs). No exhaustive impact or security
certification is implied.

## Verification limits

- Only the two targeted modules were run; no full regression suite was repeated.
- No real providers/network, no cloud inference, no installs, commits, pushes,
  publishing, user-data or permission changes.
- This round's fix is scoped to `_persist()` in `backend/core/subagents.py`
  under the explicitly expanded history-persistence ownership; execution,
  provider, routing and permission paths are unchanged, as are `runs.py`,
  the frontend, other workers' files and the humanizer plugin.
- Checklist item 7 is verified behaviorally inside my own fixture; the
  existing module's fixture teardown was additionally confirmed by source
  inspection and by its passing run.
- Graph/codebase-memory tools hold no index for this repo (bounded
  exact-source fallback used, as in prior rounds).
