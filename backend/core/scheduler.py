"""One interval scheduler dispatching occurrences through the existing RunEngine.

SQLite claim + run creation + interval advancement commit together. Recovery never
auto-resumes an existing run, including a queued occurrence interrupted at dispatch.
"""
import asyncio
import json
import math
import time
import uuid
from contextlib import closing
from pathlib import Path

from backend.core.paths import DATA_DIR
from backend.core.runs import RunStore, TERMINAL

SCHEDULER_STORE = str(DATA_DIR / 'schedules.json')  # legacy input, never overwritten


class CronScheduler:
    def __init__(self, engine=None, legacy_path=None):
        self.legacy_path = Path(legacy_path or SCHEDULER_STORE)
        self.engine = engine
        self.store = engine.store if engine else RunStore(self.legacy_path.with_name('runs.sqlite3'))
        self._running = False
        self._task = None
        self.error = ''
        with closing(self.store.connect()) as db, db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS schedule_jobs(id TEXT PRIMARY KEY, snapshot TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS schedule_occurrences(
                    id TEXT PRIMARY KEY, job_id TEXT NOT NULL REFERENCES schedule_jobs(id),
                    due REAL NOT NULL, run_id TEXT NOT NULL UNIQUE REFERENCES runs(id),
                    created REAL NOT NULL, UNIQUE(job_id,due));
                CREATE INDEX IF NOT EXISTS schedule_occurrences_job ON schedule_occurrences(job_id,created);
                CREATE TABLE IF NOT EXISTS schedule_migrations(source TEXT PRIMARY KEY);
            ''')
        self._migrate()

    def bind(self, engine):
        if Path(engine.store.path).resolve() != Path(self.store.path).resolve():
            raise ValueError('Scheduler and engine must share the same run database.')
        self.engine = engine
        self.store = engine.store

    @staticmethod
    def _validate(job):
        if (not isinstance(job.get('name'), str) or not job['name'].strip() or len(job['name']) > 200
                or not isinstance(job.get('prompt'), str) or not job['prompt'].strip() or len(job['prompt']) > 20000):
            raise ValueError('A name and a prompt of 1-20000 characters are required.')
        if type(job.get('interval_seconds')) is not int or not 10 <= job['interval_seconds'] <= 604800:
            raise ValueError('Interval must be 10-604800 seconds.')
        if job.get('target', 'web') != 'web':
            raise ValueError('Only local web delivery is implemented.')
        model = job.get('model_id', 'ollama/llama3.2')
        if not isinstance(model, str) or not model.startswith('ollama/') or not 1 <= len(model[7:]) <= 200:
            raise ValueError('Scheduled tasks require an explicit local Ollama model.')
        for key, limit, default in [('max_model_calls',100,12),('max_tool_calls',100,10),('max_seconds',3600,300)]:
            value = job.get(key, default)
            if type(value) is not int or not 1 <= value <= limit:
                raise ValueError('Invalid scheduled execution budget.')

    def _migrate(self):
        if not self.legacy_path.exists():
            return
        source = str(self.legacy_path.resolve())
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT 1 FROM schedule_migrations WHERE source=?', (source,)).fetchone():
                return
            # Fail closed on malformed files; never silently overwrite or discard them.
            records = json.loads(self.legacy_path.read_text(encoding='utf-8'))
            if not isinstance(records, list):
                raise ValueError('Legacy schedule file must contain a list; original file retained.')
            for index, record in enumerate(records):
                job = dict(record) if isinstance(record, dict) else {'legacy_record':record}
                original_id = job.get('id')
                key = original_id if isinstance(original_id,str) and original_id else str(uuid.uuid5(uuid.NAMESPACE_URL, source+':'+str(index)))
                if db.execute('SELECT 1 FROM schedule_jobs WHERE id=?', (key,)).fetchone():
                    key = str(uuid.uuid5(uuid.NAMESPACE_URL, source+':duplicate:'+str(index)))
                job.update(id=key, enabled=False, archived=False, concurrency_policy='forbid',
                           migration_notice='Review and enable migrated schedule before durable tool execution.')
                job.setdefault('model_id', 'ollama/llama3.2')
                job.setdefault('next_run', time.time()+job.get('interval_seconds',3600) if type(job.get('interval_seconds',3600)) is int else time.time()+3600)
                try:
                    self._validate(job)
                    if not isinstance(job['next_run'], (int,float)) or not math.isfinite(job['next_run']):
                        raise ValueError('Invalid next occurrence time.')
                except ValueError as error:
                    job['migration_error'] = str(error)
                db.execute('INSERT INTO schedule_jobs VALUES (?,?)', (key,json.dumps(job)))
            db.execute('INSERT INTO schedule_migrations VALUES (?)', (source,))

    def add_job(self, name, prompt, interval_seconds=3600, target='web', model_id='ollama/llama3.2',
                max_model_calls=12, max_tool_calls=10, max_seconds=300):
        job = dict(id=str(uuid.uuid4()), name=name, prompt=prompt, interval_seconds=interval_seconds,
                   target=target, model_id=model_id, enabled=True, archived=False, concurrency_policy='forbid',
                   last_run=None, next_run=time.time()+interval_seconds, history=[],
                   max_model_calls=max_model_calls,max_tool_calls=max_tool_calls,max_seconds=max_seconds)
        self._validate(job)
        with closing(self.store.connect()) as db, db:
            db.execute('INSERT INTO schedule_jobs VALUES (?,?)', (job['id'],json.dumps(job)))
        return job

    def _change(self, job_id, **changes):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT snapshot FROM schedule_jobs WHERE id=?',(job_id,)).fetchone()
            if not row:
                raise ValueError('Schedule not found.')
            job = json.loads(row[0])
            if changes.get('enabled'):
                self._validate(job)
                if job.get('archived') or job.get('migration_error'):
                    raise ValueError('Archived or invalid migrated schedule cannot be enabled.')
            job.update(changes)
            db.execute('UPDATE schedule_jobs SET snapshot=? WHERE id=?',(json.dumps(job),job_id))

    def set_enabled(self, job_id, enabled):
        self._change(job_id, enabled=bool(enabled))

    def delete_job(self, job_id):
        # Archive instead of deleting user records or occurrence/run evidence.
        try:
            self._change(job_id, enabled=False, archived=True)
            return True
        except ValueError:
            return False

    def list_jobs(self):
        with closing(self.store.connect()) as db:
            jobs = [json.loads(row[0]) for row in db.execute('SELECT snapshot FROM schedule_jobs ORDER BY rowid')]
            for job in jobs:
                occurrences = []
                rows = db.execute('''SELECT o.id,o.due,o.run_id,r.snapshot FROM schedule_occurrences o
                    JOIN runs r ON r.id=o.run_id WHERE o.job_id=? ORDER BY o.created DESC,o.rowid DESC LIMIT 20''',(job['id'],))
                for identity,due,run_id,snapshot in rows:
                    run = json.loads(snapshot)
                    occurrences.append(dict(id=identity,due=due,run_id=run_id,state=run['state'],
                        blocker=run.get('blocker',''),summary=run.get('final_response','')[:200]))
                job['occurrences'] = occurrences
            return jobs

    def _claim(self, job_id, now):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT snapshot FROM schedule_jobs WHERE id=?',(job_id,)).fetchone()
            if not row:
                return None
            job = json.loads(row[0])
            if not job.get('enabled') or job.get('archived') or now < job['next_run']:
                return None
            unresolved = db.execute('''SELECT r.snapshot FROM schedule_occurrences o
                JOIN runs r ON r.id=o.run_id WHERE o.job_id=?''',(job_id,))
            if any(json.loads(r[0])['state'] not in TERMINAL for r in unresolved):
                return None
            self._validate(job)
            due = job['next_run']
            identity = str(uuid.uuid5(uuid.NAMESPACE_URL, 'private-agent-schedule:'+job_id+':'+repr(due)))
            run = self.store.create(job['prompt'],job['model_id'],
                max_model_calls=job.get('max_model_calls',12),max_tool_calls=job.get('max_tool_calls',10),
                max_seconds=job.get('max_seconds',300),routing_policy='local_only',
                _db=db,_run_id=identity,_schedule={'job_id':job_id,'occurrence_id':identity,'due':due})
            db.execute('INSERT INTO schedule_occurrences VALUES (?,?,?,?,?)',(identity,job_id,due,run['id'],now))
            # Coalesce missed intervals: one due occurrence, no catch-up storm.
            job.update(last_run=now,next_run=now+job['interval_seconds'],dispatch_error='')
            db.execute('UPDATE schedule_jobs SET snapshot=? WHERE id=?',(json.dumps(job),job_id))
            return run['id']

    async def tick(self, now=None):
        if not self.engine:
            raise ValueError('Scheduler must be bound to the durable engine.')
        now = time.time() if now is None else now
        if not isinstance(now,(int,float)) or not math.isfinite(now):
            raise ValueError('Invalid scheduler time.')
        for job in self.list_jobs():
            try:
                run_id = self._claim(job['id'],now)
            except Exception:
                # A failed claim is rolled back; isolate this job so others can run.
                self._change(job['id'],dispatch_error='Occurrence claim failed; no run dispatched. Retry on next tick.')
                continue
            if not run_id:
                continue
            try:
                await self.engine.start(run_id)
            except asyncio.CancelledError:
                raise  # Persisted QUEUED occurrence recovers PAUSED on restart.
            except Exception:
                self.store.update(run_id,state='PAUSED',blocker='Scheduled dispatch interrupted; resume explicitly.',event='schedule_dispatch_failed')

    async def control(self, job_id, occurrence_id, operation):
        with closing(self.store.connect()) as db:
            row = db.execute('SELECT run_id FROM schedule_occurrences WHERE id=? AND job_id=?',(occurrence_id,job_id)).fetchone()
        if not row or not self.engine:
            raise ValueError('Scheduled occurrence is unavailable.')
        if operation=='pause' and self.store.get(row[0])['state']=='WAITING_FOR_APPROVAL':
            raise ValueError('Review, reject or cancel the pending approval; pausing would invalidate its review state.')
        if operation == 'resume':
            await self.engine.start(row[0])
        elif operation in {'pause','cancel'}:
            await self.engine.stop(row[0], 'PAUSED' if operation=='pause' else 'CANCELLED')
        else:
            raise ValueError('Unsupported occurrence operation.')
        return self.store.public_snapshot(row[0])

    async def start(self):
        if self._running:
            return
        if not self.engine:
            raise ValueError('Scheduler must be bound to the durable engine.')
        self._running = True
        self._task = asyncio.create_task(self._loop())

    async def stop(self):
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            await asyncio.gather(self._task,return_exceptions=True)

    async def _loop(self):
        while self._running:
            try:
                await self.tick()
                self.error = ''
            except asyncio.CancelledError:
                raise
            except Exception:
                self.error = 'Scheduler tick failed; durable state retained.'
            await asyncio.sleep(5)


cron_scheduler = CronScheduler()
