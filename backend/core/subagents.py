import os
import json
import uuid
import time
import asyncio
import hashlib
import shutil
from typing import Dict, Any, List, Optional
from backend.core.router import router
from backend.core.paths import DATA_DIR

SUBAGENTS_STORE = str(DATA_DIR / 'subagents.json')

class SubagentInstance:
    def __init__(self, role: str, prompt: str, model_id: str = "nvidia/deepseek-ai/deepseek-r1", parent_id: Optional[str] = None):
        self.id = str(uuid.uuid4())[:8]
        self.role = role
        self.prompt = prompt
        self.model_id = model_id
        self.parent_id = parent_id
        self.status = "running" # running, completed, failed, paused
        self.created_at = time.strftime("%Y-%m-%d %H:%M:%S")
        self.logs: List[str] = [f"Subagent '{role}' spawned with task."]
        self.messages: List[Dict[str, str]] = [{"role": "system", "content": f"You are a specialized subagent acting as '{role}'. Focus exclusively on executing your delegated task: {prompt}"}]
        self.result: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "role": self.role,
            "prompt": self.prompt,
            "model_id": self.model_id,
            "parent_id": self.parent_id,
            "status": self.status,
            "created_at": self.created_at,
            "logs": self.logs,
            "result": self.result,
            "history_only": False,
            "original_status": self.status
        }

    async def execute(self, prompt=None):
        try:
            self.logs.append(f"Sending task prompt to {self.model_id}...")
            response = await router.call_model(
                prompt=self.prompt if prompt is None else prompt,
                model_id=self.model_id,
                system_instruction=f"You are an autonomous subagent specialized in '{self.role}'. Complete the following task thoroughly and provide a structured, complete report."
            )
            self.result = response
            self.status = "completed"
            self.logs.append("Subagent completed task successfully.")
        except asyncio.CancelledError:
            self.status = 'killed'
            self.logs.append('Worker request cancelled.')
            raise
        except Exception as e:
            self.status = "failed"
            self.result = f"Subagent execution failed: {e}"
            self.logs.append(f"Error: {e}")
        finally:
            SubagentManager._persist()

class SubagentManager:
    """
    Manages isolated subagent lifecycle, parallel task dispatching, and supervisor aggregation.
    """
    STORE_PATH: Optional[str] = None
    _agents: Dict[str, SubagentInstance] = {}
    _tasks: Dict[str, asyncio.Task] = {}

    @classmethod
    def _get_store_path(cls) -> str:
        return cls.STORE_PATH or globals().get("SUBAGENTS_STORE") or SUBAGENTS_STORE

    @classmethod
    def _read_raw_store(cls) -> tuple:
        """
        Reads the store file returning (data, is_corrupt).
        - (None, False) if file does not exist.
        - ([], False) if file is 0 bytes.
        - (parsed_json, False) if valid JSON.
        - (None, True) if file exists, non-empty, and fails to parse.
        """
        store_path = cls._get_store_path()
        if not os.path.exists(store_path):
            return None, False
        if os.path.getsize(store_path) == 0:
            return [], False
        try:
            with open(store_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data, False
        except Exception:
            return None, True

    @staticmethod
    def _file_digest(path: str) -> Optional[str]:
        """SHA-256 of a file's bytes, or None if it cannot be read."""
        digest = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    digest.update(chunk)
            return digest.hexdigest()
        except Exception:
            return None

    @classmethod
    def _backup_corrupt_store(cls, store_path: str) -> bool:
        """
        Safely backs up a corrupt store file without substituting an older
        unrelated .corrupted file. The backup is verified by matching
        cryptographic digest (exact original bytes) before it may count;
        mismatch, truncation or verification read failures fail closed.
        """
        try:
            backup_target = store_path + ".corrupted"
            if os.path.exists(backup_target):
                try:
                    with open(store_path, "rb") as f1, open(backup_target, "rb") as f2:
                        if f1.read() == f2.read():
                            return True
                except Exception:
                    pass

                counter = 1
                while os.path.exists(f"{store_path}.corrupted.{counter}"):
                    counter += 1
                backup_target = f"{store_path}.corrupted.{counter}"

            shutil.copy2(store_path, backup_target)
            if not os.path.exists(backup_target):
                return False
            original_digest = cls._file_digest(store_path)
            backup_digest = cls._file_digest(backup_target)
            if (original_digest is None or backup_digest is None
                    or original_digest != backup_digest):
                # Same-size wrong bytes, truncation or an unreadable copy
                # never count as a verified backup.
                return False
            return True
        except Exception:
            return False

    @classmethod
    def _project_cold_record(cls, raw: Dict[str, Any]) -> Dict[str, Any]:
        projected = dict(raw)
        raw_status = raw.get("status")
        original_status = raw.get("original_status") or raw_status
        projected["original_status"] = original_status
        if raw_status == "running":
            projected["status"] = "paused"
        elif raw_status is None:
            projected["status"] = "unknown"
        else:
            status_str = str(raw_status).strip()
            projected["status"] = status_str if status_str else "unknown"
        projected["history_only"] = True
        return projected

    @classmethod
    def _load_history(cls) -> Dict[str, Dict[str, Any]]:
        raw_data, is_corrupt = cls._read_raw_store()
        if not isinstance(raw_data, list):
            return {}

        records: Dict[str, Dict[str, Any]] = {}
        for item in raw_data:
            if not isinstance(item, dict):
                continue
            item_id = item.get("id")
            if not item_id or not isinstance(item_id, str):
                continue
            if item_id in records:
                merged = dict(records[item_id])
                merged.update(item)
                records[item_id] = merged
            else:
                records[item_id] = dict(item)
        return records

    @classmethod
    def spawn(cls, role: str, prompt: str, model_id: str = "nvidia/deepseek-ai/deepseek-r1", parent_id: Optional[str] = None) -> SubagentInstance:
        agent = SubagentInstance(role=role, prompt=prompt, model_id=model_id, parent_id=parent_id)
        cls._agents[agent.id] = agent
        # Launch asynchronous execution task
        cls._track(agent, agent.execute())
        cls._persist()
        return agent

    @classmethod
    def _track(cls, agent, execution):
        task = asyncio.create_task(execution)
        cls._tasks[agent.id] = task

        def finished(completed):
            if cls._tasks.get(agent.id) is completed:
                cls._tasks.pop(agent.id, None)

        task.add_done_callback(finished)
        return task

    @classmethod
    def get(cls, agent_id: str) -> Optional[SubagentInstance]:
        return cls._agents.get(agent_id)

    @classmethod
    def list_all(cls) -> List[Dict[str, Any]]:
        history = cls._load_history()
        result: List[Dict[str, Any]] = []
        seen_ids = set()

        for agent_id, raw_record in history.items():
            if agent_id in cls._agents:
                active_agent = cls._agents[agent_id]
                rec = active_agent.to_dict()
                for k, v in raw_record.items():
                    if k not in rec:
                        rec[k] = v
                result.append(rec)
            else:
                result.append(cls._project_cold_record(raw_record))
            seen_ids.add(agent_id)

        for agent_id, active_agent in cls._agents.items():
            if agent_id not in seen_ids:
                result.append(active_agent.to_dict())
                seen_ids.add(agent_id)

        # Durable children live in the shared run store; project them after
        # legacy history so saved records stay available and distinguishable.
        try:
            store, _engine = cls._durable_runtime()
            runs = store.list()
        except Exception:
            runs = []
        listed_ids = {entry['id'] for entry in result}
        for run in runs:
            if not cls._is_durable_run(run) or run['id'] in listed_ids:
                continue
            result.append(cls.project_durable_run(run))
            listed_ids.add(run['id'])

        return result

    @classmethod
    def get_record(cls, agent_id: str) -> Optional[Dict[str, Any]]:
        if agent_id in cls._agents:
            active = cls._agents[agent_id]
            rec = active.to_dict()
            history = cls._load_history()
            if agent_id in history:
                for k, v in history[agent_id].items():
                    if k not in rec:
                        rec[k] = v
            return rec
        history = cls._load_history()
        if agent_id in history:
            return cls._project_cold_record(history[agent_id])
        try:
            store, _engine = cls._durable_runtime()
            run = store.get(agent_id)
        except Exception:
            return None
        if cls._is_durable_run(run):
            return cls.project_durable_run(run)
        return None

    @classmethod
    def kill(cls, agent_id: str) -> bool:
        if agent_id in cls._agents:
            task = cls._tasks.get(agent_id)
            if not task or task.done():
                return False
            task.cancel()
            cls._agents[agent_id].status = "killed"
            cls._agents[agent_id].logs.append("Subagent terminated by user/system.")
            cls._persist()
            return True
        return False

    @classmethod
    async def send_message(cls, agent_id: str, message: str) -> Dict[str, Any]:
        agent = cls._agents.get(agent_id)
        if not agent:
            raise ValueError(f"Subagent {agent_id} not found.")
        current = cls._tasks.get(agent_id)
        if current is not None and not current.done():
            raise ValueError('Subagent already has a running request.')
        agent.logs.append(f"Received instruction: {message}")
        prompt = (f"Previous Task Context: {agent.prompt}\n\n"
                  f"Previous Result: {agent.result or ''}\n\nNew Instruction: {message}")
        agent.status = 'running'
        task = cls._track(agent, agent.execute(prompt))
        cls._persist()
        try:
            await task
        except asyncio.CancelledError:
            if agent.status != 'killed':
                raise
            return {'agent_id': agent_id, 'response': None, 'status': 'killed'}
        return {'agent_id': agent_id, 'response': agent.result, 'status': agent.status}

    # ------------------------------------------------------------------
    # Durable bridge: legacy subagent controls over the shared RunStore /
    # RunEngine owned by backend.api.run_routes. No second store, engine or
    # execution loop is created here.
    # ------------------------------------------------------------------

    _DURABLE_STATE_STATUS = {
        'QUEUED': 'queued', 'PLANNING': 'running', 'RUNNING': 'running',
        'WAITING_FOR_APPROVAL': 'paused', 'WAITING_FOR_EXTERNAL_RESOURCE': 'paused',
        'VERIFYING': 'running', 'RECOVERING': 'running', 'PAUSED': 'paused',
        'BLOCKED': 'blocked', 'COMPLETED': 'completed', 'FAILED': 'failed',
        'CANCELLED': 'cancelled',
    }
    _TERMINAL_STATES = {'COMPLETED', 'FAILED', 'CANCELLED'}

    @classmethod
    def _durable_runtime(cls):
        """Resolve the single production store/engine pair at call time."""
        from backend.api import run_routes
        return run_routes.store, run_routes.engine

    @classmethod
    def _is_durable_run(cls, run: Any) -> bool:
        return (isinstance(run, dict) and bool(run.get('parent_id'))
                and isinstance(run.get('worker'), dict))

    @classmethod
    def project_durable_run(cls, run: Dict[str, Any]) -> Dict[str, Any]:
        """Project a durable child run into the legacy subagent envelope."""
        worker = run.get('worker') or {}
        state = run.get('state')
        created = run.get('created_at')
        try:
            created_at = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(created)) if created else ''
        except (ValueError, OverflowError, OSError):
            created_at = ''
        logs: List[str] = []
        if run.get('blocker'):
            logs.append(f"Blocker: {run['blocker']}")
        failure = run.get('failure')
        if failure:
            logs.append(f"Failure: {failure.get('code') or 'unknown'}")
        return {
            'id': run['id'],
            'run_id': run['id'],
            'parent_id': run.get('parent_id'),
            'key': worker.get('key', ''),
            'role': worker.get('role', ''),
            'prompt': run.get('goal', ''),
            'model_id': run.get('model', ''),
            'status': cls._DURABLE_STATE_STATUS.get(state, 'unknown'),
            'durable': True,
            'history_only': False,
            'logs': logs,
            'result': run.get('final_response') if state == 'COMPLETED' else None,
            'created_at': created_at,
        }

    @classmethod
    async def spawn_durable(cls, parent_id: str, *, key: str, role: str,
                            prompt: str, max_model_calls: int = 2,
                            max_seconds: int = 60, owned_paths: Optional[List[str]] = None,
                            required_fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """Compatibility spawn entry point.

        Creates a report-only durable child through the frozen
        RunStore.create_child contract and starts it once through the existing
        RunEngine. Identical retries return the existing child without
        restarting or duplicating execution.
        """
        store, engine = cls._durable_runtime()
        child, created = store.create_child(
            parent_id, key=key, role=role, goal=prompt,
            max_model_calls=max_model_calls, max_seconds=max_seconds,
            owned_paths=owned_paths, required_fields=required_fields)
        status = 'existing'
        if created:
            status = 'spawned'
            try:
                await engine.start(child['id'])
            except ValueError:
                # Execution capacity (or a resumption guard) refused the
                # start: the child stays durably saved and is reported
                # accurately instead of claiming execution.
                status = 'queued'
        snapshot = store.public_snapshot(child['id'])
        return {'child': snapshot, 'created': created, 'status': status}

    @classmethod
    async def cancel(cls, agent_id: str) -> Dict[str, Any]:
        """Cancel a worker through its execution engine.

        Terminal and historical records are reported truthfully instead of
        claiming a successful cancellation.
        """
        if agent_id in cls._agents:
            cancelled = cls.kill(agent_id)
            return {'cancelled': bool(cancelled),
                    'status': 'killed' if cancelled else 'not_running',
                    'durable': False}
        store, engine = cls._durable_runtime()
        try:
            run = store.get(agent_id)
        except (KeyError, ValueError, OSError):
            run = None
        if cls._is_durable_run(run):
            if run['state'] in cls._TERMINAL_STATES:
                return {'cancelled': False, 'durable': True,
                        'status': cls._DURABLE_STATE_STATUS.get(run['state'], 'unknown'),
                        'run_state': run['state']}
            await engine.stop(agent_id, 'CANCELLED')
            after = store.get(agent_id)
            return {'cancelled': after['state'] == 'CANCELLED', 'durable': True,
                    'status': cls._DURABLE_STATE_STATUS.get(after['state'], 'unknown'),
                    'run_state': after['state']}
        if agent_id in cls._load_history():
            return {'cancelled': False, 'status': 'historical', 'durable': False}
        raise KeyError('Subagent not found.')

    @classmethod
    def _persist(cls):
        try:
            store_path = cls._get_store_path()
            raw_data, is_corrupt = cls._read_raw_store()

            if is_corrupt or (os.path.exists(store_path)
                              and not isinstance(raw_data, list)):
                # Any existing non-list original (corrupt bytes, or valid JSON
                # with an unexpected top-level shape such as dict/string/number/
                # boolean/null) must have a verified backup of its exact bytes
                # before it can be replaced. Fail closed without one. A missing
                # file is not backed up (there is nothing to lose).
                backed_up = cls._backup_corrupt_store(store_path)
                if not backed_up:
                    # Fail closed: never overwrite without a verified backup
                    return
                raw_entries = []
            elif isinstance(raw_data, list):
                raw_entries = list(raw_data)
            else:
                # Store file does not exist yet; nothing to preserve.
                raw_entries = []

            # Preserve all raw cold records (malformed, non-dicts, duplicates)
            # while updating or appending active in-memory agents
            updated_active_ids = set()
            output_entries: List[Any] = []

            for item in raw_entries:
                if isinstance(item, dict) and isinstance(item.get("id"), str):
                    item_id = item["id"]
                    if item_id in cls._agents:
                        if item_id not in updated_active_ids:
                            active_dict = cls._agents[item_id].to_dict()
                            merged = dict(item)
                            merged.update(active_dict)
                            output_entries.append(merged)
                            updated_active_ids.add(item_id)
                        else:
                            output_entries.append(item)
                    else:
                        output_entries.append(item)
                else:
                    output_entries.append(item)

            for agent_id, active_agent in cls._agents.items():
                if agent_id not in updated_active_ids:
                    output_entries.append(active_agent.to_dict())
                    updated_active_ids.add(agent_id)

            os.makedirs(os.path.dirname(os.path.abspath(store_path)), exist_ok=True)
            tmp_path = store_path + '.tmp'
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(output_entries, f, indent=2)
            os.replace(tmp_path, store_path)
        except Exception:
            pass

subagent_manager = SubagentManager()
