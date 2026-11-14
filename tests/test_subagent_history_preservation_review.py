"""Independent GLM review of M2 subagent history preservation repairs.

Focused regressions for behaviors NOT already covered by
tests/test_subagent_history.py (owned by Gemini; not modified here).
Temporary store files and synthetic providers only; no product code changes.

Checklist (coordinator round task):
1. Malformed cold records and conflicting duplicates survive persistence.
2. A required backup failure leaves the original bytes unchanged.
3. An unrelated existing backup is never overwritten or substituted.
4. Same-size but different backup contents cannot count as a valid backup.
5. Valid JSON with an unexpected top-level shape is handled without
   silently destroying the original data.
6. History loading triggers no inference.
7. Test tasks are cancelled and collected before mocks/globals restore.
"""
import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from backend.core.subagents import SubagentManager, SubagentInstance
import backend.core.subagents as subagents_module


@pytest.fixture
def isolated_history_store(tmp_path, monkeypatch):
    """Temporary store plus a process-wide synthetic provider guard.

    Teardown cancels and collects every spawned manager task BEFORE the
    provider mock and globals are restored (monkeypatch finalizes only after
    this fixture's post-yield code, because this fixture depends on it).
    """
    store_path = tmp_path / "subagents.json"
    monkeypatch.setattr(subagents_module, "SUBAGENTS_STORE", str(store_path))
    SubagentManager.STORE_PATH = str(store_path)
    SubagentManager._agents.clear()
    SubagentManager._tasks.clear()

    provider_calls = []
    mock_call = AsyncMock(side_effect=lambda **kwargs: provider_calls.append(1)
                          or "Offline synthetic response")
    monkeypatch.setattr("backend.core.router.router.call_model", mock_call)
    mock_call.provider_calls = provider_calls

    yield store_path

    # Cancel and collect all spawned tasks before mocks/globals are restored.
    tasks = [t for t in SubagentManager._tasks.values() if not t.done()]
    for task in tasks:
        task.cancel()
    if tasks:
        try:
            loop = asyncio.get_event_loop_policy().get_event_loop()
            if not loop.is_closed():
                loop.run_until_complete(
                    asyncio.gather(*tasks, return_exceptions=True))
        except Exception:
            pass
    SubagentManager._tasks.clear()
    SubagentManager._agents.clear()
    SubagentManager.STORE_PATH = None


def _backup_files(store_path):
    return sorted(store_path.parent.glob(store_path.name + ".corrupted*"))


def _assert_original_recoverable(store_path, original_bytes):
    """Original data must survive in the store itself or a complete backup."""
    if store_path.exists() and store_path.read_bytes() == original_bytes:
        return
    for backup in _backup_files(store_path):
        if backup.read_bytes() == original_bytes:
            return
    pytest.fail("Original data was silently destroyed: neither the store nor "
                f"any .corrupted backup holds the original bytes "
                f"({original_bytes!r}).")


def _inject_active(agent_id, role):
    """Place an active in-memory worker without spawning any task."""
    instance = SubagentInstance(role=role, prompt="synthetic active task")
    instance.id = agent_id
    SubagentManager._agents[agent_id] = instance
    return instance


class TestColdRecordPreservation:
    """Checklist item 1 — the raw cold stream survives persistence exactly."""

    def test_persist_without_active_agents_preserves_raw_stream_exactly(self, isolated_history_store):
        raw = [
            {"id": "keep-1", "role": "lead", "status": "completed"},
            None,
            12345,
            "bare string entry",
            {"role": "no-id-worker", "note": "missing id"},
            {"id": "", "role": "empty id"},
            {"id": 404, "role": "non-string id"},
            {"id": "dup-1", "note": "first duplicate", "status": "running"},
            {"id": "dup-1", "note": "second duplicate", "status": "running"},
        ]
        isolated_history_store.write_text(json.dumps(raw), encoding="utf-8")

        SubagentManager._persist()

        saved = json.loads(isolated_history_store.read_text(encoding="utf-8"))
        assert saved == raw, ("Persistence must keep every raw cold record, "
                              "including malformed entries and both duplicates.")

    def test_active_worker_matching_duplicate_id_merges_once_keeps_other_duplicate(self, isolated_history_store):
        raw = [
            {"id": "dup-1", "note": "first duplicate", "status": "running"},
            {"id": "dup-1", "note": "second duplicate", "status": "running"},
            None,
            {"id": 404, "role": "non-string id"},
        ]
        isolated_history_store.write_text(json.dumps(raw), encoding="utf-8")
        active = _inject_active("dup-1", "revived-worker")

        SubagentManager._persist()

        saved = json.loads(isolated_history_store.read_text(encoding="utf-8"))
        dup_entries = [r for r in saved if isinstance(r, dict) and r.get("id") == "dup-1"]
        assert len(dup_entries) == 2
        notes = {r.get("note") for r in dup_entries}
        assert notes == {"first duplicate", "second duplicate"}
        merged = next(r for r in dup_entries if r.get("role") == "revived-worker")
        assert merged["history_only"] is False
        verbatim = next(r for r in dup_entries if r.get("role") != "revived-worker")
        assert "history_only" not in verbatim
        # Malformed neighbours survive untouched beside the active merge.
        assert None in saved
        assert {"id": 404, "role": "non-string id"} in saved
        assert active.to_dict()["id"] == "dup-1"


class TestBackupIntegrity:
    """Checklist items 2-4 — fail-closed backups and no substitution."""

    CORRUPT = "{ CURRENT_CORRUPT_STORE_BYTES !!!"

    def test_same_size_different_content_backup_is_not_substituted(self, isolated_history_store):
        isolated_history_store.write_text(self.CORRUPT, encoding="utf-8")
        same_size_old = "O" * len(self.CORRUPT)  # same length, different bytes
        old_backup = isolated_history_store.parent / (
            isolated_history_store.name + ".corrupted")
        old_backup.write_text(same_size_old, encoding="utf-8")
        older_numbered = isolated_history_store.parent / (
            isolated_history_store.name + ".corrupted.1")
        older_numbered.write_text("EVEN_OLDER_UNRELATED_BACKUP", encoding="utf-8")

        _inject_active("active-1", "scout")
        SubagentManager._persist()

        # Old backups never overwritten or substituted.
        assert old_backup.read_text(encoding="utf-8") == same_size_old
        assert older_numbered.read_text(encoding="utf-8") == "EVEN_OLDER_UNRELATED_BACKUP"
        # A distinct verified backup of the CURRENT corrupt original exists.
        new_backups = [p for p in _backup_files(isolated_history_store)
                       if p not in (old_backup, older_numbered)]
        assert len(new_backups) >= 1
        assert new_backups[0].read_text(encoding="utf-8") == self.CORRUPT
        # With a verified backup in place the store may be rewritten safely.
        saved = json.loads(isolated_history_store.read_text(encoding="utf-8"))
        assert any(r.get("id") == "active-1" for r in saved)

    def test_backup_failure_fails_closed_even_with_existing_unrelated_backup(self, isolated_history_store):
        isolated_history_store.write_text(self.CORRUPT, encoding="utf-8")
        old_backup = isolated_history_store.parent / (
            isolated_history_store.name + ".corrupted")
        old_backup.write_text("OLD_UNRELATED_BACKUP", encoding="utf-8")
        original_bytes = isolated_history_store.read_bytes()

        with patch("shutil.copy2", side_effect=OSError("Disk full")):
            SubagentManager._persist()

        assert isolated_history_store.read_bytes() == original_bytes
        assert old_backup.read_text(encoding="utf-8") == "OLD_UNRELATED_BACKUP"
        assert len(_backup_files(isolated_history_store)) == 1
        assert not list(isolated_history_store.parent.glob("*.tmp"))


class TestUnexpectedTopLevelShape:
    """Checklist item 5 — valid JSON with an unexpected shape is not silently
    destroyed: the original bytes must remain in the store or a complete
    verified backup (preservation-or-backup per the coordinator review)."""

    @pytest.mark.parametrize("payload", [
        {"history": [{"id": "w1"}], "version": 3},
        "just a legacy string store",
        20261111,
        True,
        False,
        None,
    ], ids=["dict-root", "string-root", "number-root", "bool-true-root",
            "bool-false-root", "null-root"])
    def test_non_list_valid_json_is_not_silently_destroyed(self, payload, isolated_history_store):
        encoded = json.dumps(payload)
        isolated_history_store.write_text(encoded, encoding="utf-8")
        original_bytes = isolated_history_store.read_bytes()

        _inject_active("active-shape", "scout")
        SubagentManager._persist()

        _assert_original_recoverable(isolated_history_store, original_bytes)

    def test_backup_failure_for_unexpected_valid_json_fails_closed(self, isolated_history_store):
        payload = {"history": [{"id": "w1"}], "version": 3}
        encoded = json.dumps(payload)
        isolated_history_store.write_text(encoded, encoding="utf-8")
        original_bytes = isolated_history_store.read_bytes()

        with patch("shutil.copy2", side_effect=OSError("Disk full")):
            SubagentManager._persist()

        # Original valid-but-unexpected JSON must be preserved unchanged.
        assert isolated_history_store.read_bytes() == original_bytes
        assert not _backup_files(isolated_history_store)
        assert not list(isolated_history_store.parent.glob("*.tmp"))

    def test_missing_store_file_is_not_backed_up_and_persists_normally(self, isolated_history_store):
        # No store file exists: nothing to preserve, so no .corrupted backup
        # may be created (this distinguishes "missing" from "JSON null").
        _inject_active("fresh-active", "scout")
        SubagentManager._persist()

        assert not _backup_files(isolated_history_store)
        saved = json.loads(isolated_history_store.read_text(encoding="utf-8"))
        assert [r.get("id") for r in saved] == ["fresh-active"]

    def test_existing_file_containing_json_null_is_backed_up_before_replacement(self, isolated_history_store):
        isolated_history_store.write_text("null", encoding="utf-8")

        _inject_active("after-null", "scout")
        SubagentManager._persist()

        # The literal "null" file is an existing original, not a missing file.
        backups = _backup_files(isolated_history_store)
        assert len(backups) >= 1
        assert backups[0].read_bytes() == b"null"


class TestBackupByteVerification:
    """Coordinator-reproduced gap: a newly created backup must be verified
    byte-for-byte (or by digest) against the current original before the
    store may be replaced. Same-size wrong bytes, truncation and verification
    read failures must all fail closed with the original unchanged."""

    CORRUPT = "{ CURRENT_CORRUPT_STORE_BYTES !!!"

    def _write_corrupt_store(self, isolated_history_store):
        isolated_history_store.write_text(self.CORRUPT, encoding="utf-8")
        return isolated_history_store.read_bytes()

    def _persist_with_faulty_copy(self, isolated_history_store, agent_id, fake_copy):
        _inject_active(agent_id, "scout")
        with patch("shutil.copy2", side_effect=fake_copy):
            SubagentManager._persist()

    def test_same_size_wrong_bytes_backup_fails_closed(self, isolated_history_store):
        original = self._write_corrupt_store(isolated_history_store)

        def same_size_wrong_bytes(src, dst, **kwargs):
            data = Path(src).read_bytes()
            # Same length, provably different bytes.
            Path(dst).write_bytes(bytes((b + 1) % 256 for b in data))

        self._persist_with_faulty_copy(isolated_history_store, "verify-size",
                                       same_size_wrong_bytes)
        assert isolated_history_store.read_bytes() == original, \
            "Same-size wrong-byte backup was accepted; original destroyed."

    def test_truncated_backup_fails_closed(self, isolated_history_store):
        original = self._write_corrupt_store(isolated_history_store)

        def truncated_copy(src, dst, **kwargs):
            data = Path(src).read_bytes()
            Path(dst).write_bytes(data[:max(1, len(data) // 2)])

        self._persist_with_faulty_copy(isolated_history_store, "verify-trunc",
                                       truncated_copy)
        assert isolated_history_store.read_bytes() == original

    def test_backup_verification_read_failure_fails_closed(self, isolated_history_store):
        original = self._write_corrupt_store(isolated_history_store)
        real_digest = SubagentManager._file_digest

        def digest_with_read_failure(path):
            if ".corrupted" in str(path):
                return None  # simulated read failure while verifying the copy
            return real_digest(path)

        _inject_active("verify-readfail", "scout")
        with patch.object(SubagentManager, "_file_digest",
                          side_effect=digest_with_read_failure):
            SubagentManager._persist()
        assert isolated_history_store.read_bytes() == original


class TestNoInferenceOnLoad:
    """Checklist item 6 — history loading is purely data-driven."""

    @pytest.mark.asyncio
    async def test_repeated_history_loading_never_calls_provider_or_spawns_tasks(self, isolated_history_store):
        raw = [
            {"id": "cold-running", "role": "heavy", "status": "running"},
            {"id": "cold-done", "role": "done", "status": "completed"},
        ]
        isolated_history_store.write_text(json.dumps(raw), encoding="utf-8")
        mock_call = AsyncMock(return_value="should never be reached")
        with patch("backend.core.router.router.call_model", mock_call), \
             patch("asyncio.create_task") as mock_create_task:
            for _ in range(3):
                SubagentManager.list_all()
                SubagentManager.get_record("cold-running")
                SubagentManager.get_record("missing-id")
                SubagentManager._load_history()
            assert mock_call.await_count == 0
            assert mock_create_task.call_count == 0
            assert SubagentManager._tasks == {}
            listed = {r["id"]: r for r in SubagentManager.list_all()}
            assert listed["cold-running"]["status"] == "paused"
            assert listed["cold-running"]["history_only"] is True


class TestTaskTeardownLifetime:
    """Checklist item 7 — spawned tasks are cancelled and collected before
    mocks and globals are restored (fixture demonstrated end to end)."""

    @pytest.mark.asyncio
    async def test_spawned_tasks_are_cancelled_and_collected(self, isolated_history_store):
        release = asyncio.Event()

        async def hanging_call(**kwargs):
            await release.wait()
            return "unreachable"

        baseline_tasks = {t for t in asyncio.all_tasks() if not t.done()}
        with patch("backend.core.router.router.call_model",
                   AsyncMock(side_effect=hanging_call)):
            first = SubagentManager.spawn(role="hang-1", prompt="task one")
            second = SubagentManager.spawn(role="hang-2", prompt="task two")
            await asyncio.sleep(0)
            tracked = [SubagentManager._tasks[first.id],
                       SubagentManager._tasks[second.id]]
            assert not any(t.done() for t in tracked)

            for task in tracked:
                task.cancel()
            results = await asyncio.gather(*tracked, return_exceptions=True)
            assert all(isinstance(r, asyncio.CancelledError) for r in results)
            assert all(t.done() and t.cancelled() for t in tracked)
            assert SubagentManager._tasks == {}
            leaked = {t for t in asyncio.all_tasks()
                      if t not in baseline_tasks and not t.done()}
            assert not leaked, "Spawned worker tasks leaked past cancellation."
        release.set()
