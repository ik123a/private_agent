import os
import json
import time
import uuid
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime

SCHEDULER_STORE = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "schedules.json"))

class CronScheduler:
    """
    24/7 In-Process Background Task and Cron Job Scheduler.
    Runs periodic prompts, repo health checks, or automated tasks.
    """
    def __init__(self):
        self.jobs: List[Dict[str, Any]] = self._load_jobs()
        self._running = False
        self._task: Optional[asyncio.Task] = None

    def _load_jobs(self) -> List[Dict[str, Any]]:
        if os.path.exists(SCHEDULER_STORE):
            try:
                with open(SCHEDULER_STORE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def _save_jobs(self):
        try:
            with open(SCHEDULER_STORE, "w", encoding="utf-8") as f:
                json.dump(self.jobs, f, indent=2)
        except Exception:
            pass

    def add_job(self, name: str, prompt: str, interval_seconds: int = 3600, target: str = "web") -> Dict[str, Any]:
        job_id = str(uuid.uuid4())[:8]
        job = {
            "id": job_id,
            "name": name,
            "prompt": prompt,
            "interval_seconds": max(10, interval_seconds),
            "target": target,
            "enabled": True,
            "last_run": None,
            "next_run": time.time() + interval_seconds,
            "history": []
        }
        self.jobs.append(job)
        self._save_jobs()
        return job

    def delete_job(self, job_id: str) -> bool:
        initial_len = len(self.jobs)
        self.jobs = [j for j in self.jobs if j.get("id") != job_id]
        if len(self.jobs) != initial_len:
            self._save_jobs()
            return True
        return False

    def list_jobs(self) -> List[Dict[str, Any]]:
        return self.jobs

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())

    async def _loop(self):
        from backend.core.router import router
        while self._running:
            now = time.time()
            for job in self.jobs:
                if job.get("enabled", True) and now >= job.get("next_run", 0):
                    job["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    job["next_run"] = now + job.get("interval_seconds", 3600)
                    try:
                        res = await router.call_model(
                            prompt=job["prompt"],
                            model_id="nvidia/meta/llama-3.3-70b-instruct"
                        )
                        job.setdefault("history", []).insert(0, {
                            "time": job["last_run"],
                            "status": "success",
                            "summary": res[:200]
                        })
                    except Exception as e:
                        job.setdefault("history", []).insert(0, {
                            "time": job["last_run"],
                            "status": "error",
                            "summary": str(e)
                        })
                    self._save_jobs()
            await asyncio.sleep(5)

cron_scheduler = CronScheduler()
