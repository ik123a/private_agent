import os
import json
import asyncio
import shutil
from unittest.mock import patch, MagicMock, AsyncMock
import pytest

from backend.core.subagents import SubagentManager, SubagentInstance
import backend.core.subagents as subagents_module


@pytest.fixture(autouse=True)
def isolated_subagents_store(tmp_path, monkeypatch):
    """
    Ensure every test runs against a clean temporary subagents store.
    Keeps a session-level provider mock active until all spawned test tasks
    are cancelled and collected before restoring globals.
    """
    temp_store = tmp_path / "subagents.json"
    monkeypatch.setattr(subagents_module, "SUBAGENTS_STORE", str(temp_store))
    SubagentManager.STORE_PATH = str(temp_store)
    SubagentManager._agents.clear()
    SubagentManager._tasks.clear()

    # Process-wide guard: no background task can escape to real provider
    mock_call = AsyncMock(return_value="Protected offline mock response")
    monkeypatch.setattr("backend.core.router.router.call_model", mock_call)

    yield temp_store

    # Cancel and collect all running background tasks before removing mocks
    tasks = list(SubagentManager._tasks.values())
    for t in tasks:
        if not t.done():
            t.cancel()
    if tasks:
        try:
            loop = asyncio.get_event_loop_policy().get_event_loop()
            if not loop.is_closed():
                loop.run_until_complete(asyncio.gather(*tasks, return_exceptions=True))
        except Exception:
            pass
    SubagentManager._tasks.clear()
    SubagentManager._agents.clear()
    SubagentManager.STORE_PATH = None


@pytest.mark.asyncio
async def test_saved_records_survive_manager_recreation(isolated_subagents_store):
    """
    1. Saved records must survive when SubagentManager is recreated in a fresh state.
    """
    initial_records = [
        {
            "id": "hist-1",
            "role": "historian",
            "prompt": "study the past",
            "model_id": "test-model",
            "status": "completed",
            "created_at": "2026-11-11 10:00:00",
            "logs": ["Init", "Finished"],
            "result": "Historic insight",
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    # Manager starts with empty _agents (simulating fresh process startup)
    assert len(SubagentManager._agents) == 0

    all_agents = SubagentManager.list_all()
    assert len(all_agents) == 1
    rec = all_agents[0]
    assert rec["id"] == "hist-1"
    assert rec["role"] == "historian"
    assert rec["status"] == "completed"
    assert rec["result"] == "Historic insight"


@pytest.mark.asyncio
async def test_saved_records_survive_subsequent_saves(isolated_subagents_store):
    """
    1. Saved historical records must not be lost or overwritten when a fresh
    manager saves new active workers.
    """
    initial_records = [
        {
            "id": "hist-cold",
            "role": "archivist",
            "prompt": "preserve records",
            "model_id": "test-model",
            "status": "completed",
            "created_at": "2026-11-11 09:00:00",
            "logs": ["Archived"],
            "result": "Safe",
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    # Fresh manager spawns a new worker
    active = SubagentManager.spawn(role="scout", prompt="explore new area")
    SubagentManager._persist()

    # Verify both records exist on disk
    saved_disk = json.loads(isolated_subagents_store.read_text(encoding="utf-8"))
    saved_ids = {r["id"] for r in saved_disk if isinstance(r, dict) and "id" in r}
    assert "hist-cold" in saved_ids
    assert active.id in saved_ids

    # Verify list_all includes both
    all_records = SubagentManager.list_all()
    listed_ids = {r["id"] for r in all_records}
    assert "hist-cold" in listed_ids
    assert active.id in listed_ids


@pytest.mark.asyncio
async def test_cold_records_are_history_only(isolated_subagents_store):
    """
    2. Cold records absent from active in-memory agents must have history_only=True.
    """
    initial_records = [
        {
            "id": "cold-1",
            "role": "reader",
            "prompt": "read data",
            "model_id": "test-model",
            "status": "completed",
            "created_at": "2026-11-11 11:00:00",
            "logs": [],
            "result": "Read",
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    listed = SubagentManager.list_all()
    assert len(listed) == 1
    assert listed[0]["history_only"] is True


@pytest.mark.asyncio
async def test_previously_running_cold_records_project_as_paused(isolated_subagents_store):
    """
    3. Previously running cold records must display with status="paused",
    while retaining original_status="running".
    """
    initial_records = [
        {
            "id": "interrupted-1",
            "role": "worker",
            "prompt": "long running task",
            "model_id": "test-model",
            "status": "running",
            "created_at": "2026-11-11 11:30:00",
            "logs": ["Started step 1"],
            "result": None,
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    listed = SubagentManager.list_all()
    assert len(listed) == 1
    rec = listed[0]
    assert rec["history_only"] is True
    assert rec["status"] == "paused"
    assert rec["original_status"] == "running"


@pytest.mark.asyncio
async def test_completed_cold_records_retain_original_status(isolated_subagents_store):
    """
    3. Non-running records (e.g. completed, failed, killed) retain their status
    and original_status.
    """
    initial_records = [
        {
            "id": "comp-1",
            "role": "builder",
            "prompt": "build project",
            "model_id": "test-model",
            "status": "completed",
            "created_at": "2026-11-11 08:00:00",
            "logs": ["Done"],
            "result": "Built",
        },
        {
            "id": "fail-1",
            "role": "tester",
            "prompt": "test project",
            "model_id": "test-model",
            "status": "failed",
            "created_at": "2026-11-11 08:10:00",
            "logs": ["Error"],
            "result": "Failed",
        },
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    listed = {r["id"]: r for r in SubagentManager.list_all()}
    assert listed["comp-1"]["status"] == "completed"
    assert listed["comp-1"]["original_status"] == "completed"
    assert listed["fail-1"]["status"] == "failed"
    assert listed["fail-1"]["original_status"] == "failed"


@pytest.mark.asyncio
async def test_active_workers_distinguishable_from_historical(isolated_subagents_store):
    """
    4. Active in-memory workers remain clearly distinguishable (history_only=False)
    from historical records (history_only=True).
    """
    initial_records = [
        {
            "id": "hist-worker",
            "role": "cold worker",
            "prompt": "past work",
            "model_id": "test-model",
            "status": "completed",
            "created_at": "2026-11-11 07:00:00",
            "logs": [],
            "result": "ok",
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    active = SubagentManager.spawn(role="live worker", prompt="current work")

    listed = {r["id"]: r for r in SubagentManager.list_all()}
    assert listed["hist-worker"]["history_only"] is True
    assert listed[active.id]["history_only"] is False


@pytest.mark.asyncio
async def test_unknown_fields_survive_persistence(isolated_subagents_store):
    """
    5. Unknown and custom fields must survive persistence across manager
    recreation and subsequent saves.
    """
    initial_records = [
        {
            "id": "ext-1",
            "role": "analyzer",
            "prompt": "analyze data",
            "model_id": "test-model",
            "status": "completed",
            "created_at": "2026-11-11 06:00:00",
            "logs": [],
            "result": "Analyzed",
            "custom_metadata": {"score": 98.6, "verified": True},
            "tags": ["deep-dive", "m2"],
            "extra_metric": 42,
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    # Manager starts fresh, spawns another worker, and persists
    SubagentManager.spawn(role="newbie", prompt="new task")
    SubagentManager._persist()

    saved_disk = json.loads(isolated_subagents_store.read_text(encoding="utf-8"))
    ext_saved = next(r for r in saved_disk if isinstance(r, dict) and r.get("id") == "ext-1")
    assert ext_saved["custom_metadata"] == {"score": 98.6, "verified": True}
    assert ext_saved["tags"] == ["deep-dive", "m2"]
    assert ext_saved["extra_metric"] == 42


@pytest.mark.asyncio
async def test_malformed_and_duplicate_records_handled_safely(isolated_subagents_store):
    """
    6. Malformed and duplicate records must be handled without crashing list_all.
    """
    raw_mixed = [
        {"id": "valid-1", "role": "lead", "prompt": "p1", "status": "completed"},
        None,
        "invalid string entry",
        12345,
        {"no_id_field": True, "role": "nameless"},
        {"id": "", "role": "empty id"},
        {"id": 404, "role": "non-string id"},
        {"id": "valid-2", "role": "support", "prompt": "p2", "status": "failed"},
        {"id": "valid-1", "extra_field": "from duplicate", "status": "completed"},
    ]
    isolated_subagents_store.write_text(json.dumps(raw_mixed), encoding="utf-8")

    listed = SubagentManager.list_all()
    listed_ids = [r["id"] for r in listed]
    assert "valid-1" in listed_ids
    assert "valid-2" in listed_ids


@pytest.mark.asyncio
async def test_malformed_and_duplicate_cold_records_fully_preserved_on_save(isolated_subagents_store):
    """
    P1 Regression 1:
    Persistence must preserve original cold records (including objects without IDs,
    non-dict entries, and duplicates with conflicting values) rather than silently
    reducing them or losing conflicting values.
    """
    raw_input = [
        {"id": "normal-1", "role": "normal", "status": "completed"},
        {"role": "no-id-worker", "note": "missing id"},
        "bare string entry",
        {"id": "dup-1", "note": "first duplicate", "status": "running"},
        {"id": "dup-1", "note": "second duplicate", "status": "running"},
    ]
    isolated_subagents_store.write_text(json.dumps(raw_input), encoding="utf-8")

    # Spawn new active worker and persist
    active = SubagentManager.spawn(role="fresh-scout", prompt="scout area")
    SubagentManager._persist()

    saved_disk = json.loads(isolated_subagents_store.read_text(encoding="utf-8"))
    assert isinstance(saved_disk, list)
    # Must preserve all 5 original records plus the 1 new active worker = 6 total
    assert len(saved_disk) == 6

    # 1. Normal record preserved
    assert any(isinstance(r, dict) and r.get("id") == "normal-1" for r in saved_disk)
    # 2. No-id object preserved
    assert any(isinstance(r, dict) and r.get("role") == "no-id-worker" and r.get("note") == "missing id" for r in saved_disk)
    # 3. Bare string entry preserved
    assert "bare string entry" in saved_disk
    # 4 & 5. Both duplicate records preserved with their respective notes
    dup_entries = [r for r in saved_disk if isinstance(r, dict) and r.get("id") == "dup-1"]
    assert len(dup_entries) == 2
    dup_notes = {r.get("note") for r in dup_entries}
    assert "first duplicate" in dup_notes
    assert "second duplicate" in dup_notes
    # 6. Fresh active worker present
    assert any(isinstance(r, dict) and r.get("id") == active.id for r in saved_disk)


@pytest.mark.asyncio
async def test_persist_fails_closed_when_corrupt_backup_fails(isolated_subagents_store):
    """
    P1 Regression 2:
    When subagents.json contains corrupt input and a required backup fails
    (e.g. shutil.copy2 raises OSError), _persist must fail closed without
    overwriting or destroying the original data.
    """
    corrupt_content = "{ corrupt unparseable JSON !!!"
    isolated_subagents_store.write_text(corrupt_content, encoding="utf-8")

    # Patch shutil.copy2 to raise OSError simulating backup failure
    with patch("shutil.copy2", side_effect=OSError("Disk full or permission denied")):
        SubagentManager._persist()

    # Original corrupt file MUST NOT have been overwritten or destroyed!
    assert isolated_subagents_store.exists()
    assert isolated_subagents_store.read_text(encoding="utf-8") == corrupt_content


@pytest.mark.asyncio
async def test_persist_does_not_substitute_existing_unrelated_corrupted_backup(isolated_subagents_store):
    """
    P1 Regression 3:
    An older .corrupted backup file must not substitute for backing up a different
    current original. Both the older backup and a new backup of current corrupt data
    must be preserved.
    """
    # Pre-existing unrelated .corrupted file from an earlier run
    old_corrupt_file = isolated_subagents_store.parent / (isolated_subagents_store.name + ".corrupted")
    old_corrupt_content = "OLD_CORRUPT_BACKUP_FROM_YESTERDAY"
    old_corrupt_file.write_text(old_corrupt_content, encoding="utf-8")

    # Current corrupt data in subagents.json
    new_corrupt_content = "{ NEW_CURRENT_CORRUPT_DATA !!!"
    isolated_subagents_store.write_text(new_corrupt_content, encoding="utf-8")

    SubagentManager._persist()

    # 1. The old backup must not have been overwritten
    assert old_corrupt_file.exists()
    assert old_corrupt_file.read_text(encoding="utf-8") == old_corrupt_content

    # 2. A distinct backup for the new corrupt data must exist
    candidate_backups = [
        f for f in isolated_subagents_store.parent.glob(isolated_subagents_store.name + ".corrupted*")
        if f != old_corrupt_file
    ]
    assert len(candidate_backups) >= 1
    new_backup = candidate_backups[0]
    assert new_backup.read_text(encoding="utf-8") == new_corrupt_content


@pytest.mark.asyncio
async def test_loading_history_never_resumes_inference_or_execution(isolated_subagents_store):
    """
    7. Loading history must never resume inference or execute tasks.
    """
    initial_records = [
        {
            "id": "cold-running",
            "role": "heavy-task",
            "prompt": "run simulation",
            "model_id": "huge-model",
            "status": "running",
            "created_at": "2026-11-11 05:00:00",
            "logs": ["Running..."],
            "result": None,
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    with patch("backend.core.router.router.call_model") as mock_call, \
         patch("asyncio.create_task") as mock_create_task:
        listed = SubagentManager.list_all()
        assert len(listed) == 1
        assert listed[0]["status"] == "paused"
        # No model call or background task creation
        mock_call.assert_not_called()
        mock_create_task.assert_not_called()


@pytest.mark.asyncio
async def test_corrupt_json_file_handled_gracefully(isolated_subagents_store):
    """
    6. Corrupt JSON syntax on disk must not crash list_all() or _persist(),
    and an unparseable non-empty file is safely backed up before replacement.
    """
    corrupt_content = "{ this is invalid json syntax !!!"
    isolated_subagents_store.write_text(corrupt_content, encoding="utf-8")

    # list_all does not crash, returns empty list
    listed = SubagentManager.list_all()
    assert listed == []

    # _persist does not crash and preserves corrupt file as .corrupted backup
    SubagentManager._persist()
    backup_file = isolated_subagents_store.parent / (isolated_subagents_store.name + ".corrupted")
    assert backup_file.exists()
    assert backup_file.read_text(encoding="utf-8") == corrupt_content


@pytest.mark.asyncio
async def test_get_record_projects_cold_and_active(isolated_subagents_store):
    """
    SubagentManager.get_record returns properly projected dicts for both active
    and cold records, and None for missing records.
    """
    initial_records = [
        {
            "id": "cold-rec",
            "role": "cold-scout",
            "prompt": "scout ahead",
            "model_id": "test-model",
            "status": "running",
            "created_at": "2026-11-11 04:00:00",
            "logs": ["Scouting"],
            "result": None,
            "extra_info": "preserved",
        }
    ]
    isolated_subagents_store.write_text(json.dumps(initial_records), encoding="utf-8")

    active = SubagentManager.spawn(role="live-worker", prompt="live work")

    # Cold record lookup
    cold = SubagentManager.get_record("cold-rec")
    assert cold is not None
    assert cold["history_only"] is True
    assert cold["status"] == "paused"
    assert cold["original_status"] == "running"
    assert cold["extra_info"] == "preserved"

    # Active worker lookup
    live = SubagentManager.get_record(active.id)
    assert live is not None
    assert live["history_only"] is False
    assert live["status"] == "running"

    # Missing record lookup
    missing = SubagentManager.get_record("nonexistent-id")
    assert missing is None
