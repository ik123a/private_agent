"""Cron scheduler + one-sentence natural-language automation builder backed by RunEngine."""
from __future__ import annotations

import asyncio
import json
import math
import re
import time
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]
    ZoneInfoNotFoundError = Exception  # type: ignore[assignment]

from backend.core.paths import DATA_DIR
from backend.core.runs import RunStore, TERMINAL

_CRON_MACROS: dict[str, str] = {
    "@hourly": "0 * * * *",
    "@daily": "0 9 * * *",
    "@midnight": "0 0 * * *",
    "@weekly": "0 9 * * 1",
    "@monthly": "0 9 1 * *",
}

_DOW_NAMES: dict[str, int] = {
    "sunday": 0, "sun": 0,
    "monday": 1, "mon": 1,
    "tuesday": 2, "tue": 2, "tues": 2,
    "wednesday": 3, "wed": 3,
    "thursday": 4, "thu": 4, "thurs": 4,
    "friday": 5, "fri": 5,
    "saturday": 6, "sat": 6,
}


def _resolve_tz(tz_name: str | None) -> Any:
    name = (tz_name or "UTC").strip() or "UTC"
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except ZoneInfoNotFoundError:
            pass
    return timezone.utc


def _parse_field(token: str, low: int, high: int) -> set[int]:
    values: set[int] = set()
    for part in token.split(","):
        part = part.strip()
        if not part:
            raise ValueError(f"Empty cron token in {token!r}")
        step = 1
        if "/" in part:
            base, step_s = part.split("/", 1)
            step = int(step_s)
            if step < 1:
                raise ValueError(f"Invalid cron step {step}")
        else:
            base = part
        if base == "*":
            start, end = low, high
        elif "-" in base:
            a, b = base.split("-", 1)
            start, end = int(a), int(b)
        else:
            start = end = int(base)
        if start < low or end > high or start > end:
            raise ValueError(f"Cron value out of range [{low}-{high}]: {part!r}")
        values.update(range(start, end + 1, step))
    if not values:
        raise ValueError(f"Empty cron field {token!r}")
    return values


def parse_cron_expr(expr: str) -> dict[str, set[int]]:
    """Parse standard 5-field cron string (minute hour dom month dow, Sunday=0 or 7)."""
    raw = str(expr or "").strip().lower()
    raw = _CRON_MACROS.get(raw, raw)
    parts = raw.split()
    if len(parts) != 5:
        raise ValueError("Cron expression must contain 5 fields: minute hour dom month dow.")
    minutes = _parse_field(parts[0], 0, 59)
    hours = _parse_field(parts[1], 0, 23)
    dom = _parse_field(parts[2], 1, 31)
    month = _parse_field(parts[3], 1, 12)
    raw_dow = _parse_field(parts[4], 0, 7)
    dow = {(0 if d == 7 else d) for d in raw_dow}
    return {"minute": minutes, "hour": hours, "dom": dom, "month": month, "dow": dow}


def next_cron_timestamp(expr: str, after_ts: float | None = None, tz_name: str = "UTC") -> float:
    """Compute the next UTC Unix timestamp matching a 5-field cron expression."""
    spec = parse_cron_expr(expr)
    tz = _resolve_tz(tz_name)
    base_dt = datetime.fromtimestamp(float(after_ts if after_ts is not None else time.time()), tz=tz)
    candidate = base_dt.replace(second=0, microsecond=0) + timedelta(minutes=1)
    # Bounded 366-day scan (1440 * 366 minutes max, skipping whole days when month/dom/dow mismatch)
    limit = candidate + timedelta(days=366)
    while candidate <= limit:
        # Python weekday(): Monday=0..Sunday=6; standard cron dow: Sunday=0, Monday=1..Saturday=6
        cron_dow = (candidate.weekday() + 1) % 7
        if (
            candidate.month not in spec["month"]
            or candidate.day not in spec["dom"]
            or cron_dow not in spec["dow"]
        ):
            candidate = (candidate + timedelta(days=1)).replace(hour=0, minute=0)
            continue
        if candidate.hour not in spec["hour"]:
            candidate = (candidate + timedelta(hours=1)).replace(minute=0)
            continue
        if candidate.minute not in spec["minute"]:
            candidate += timedelta(minutes=1)
            continue
        return candidate.timestamp()
    raise ValueError(f"No matching cron run within 366 days for {expr!r}")


def _extract_time_hm(text: str, default_hour: int = 9, default_minute: int = 0) -> tuple[int, int]:
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", text, re.I)
    if not m:
        if "noon" in text.lower():
            return 12, 0
        if "midnight" in text.lower():
            return 0, 0
        return default_hour, default_minute
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = (m.group(3) or "").lower()
    if ampm == "pm" and hour < 12:
        hour += 12
    elif ampm == "am" and hour == 12:
        hour = 0
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        return default_hour, default_minute
    return hour, minute


def parse_nl_schedule(sentence: str, *, default_tz: str = "UTC") -> dict[str, Any]:
    """Convert a one-sentence automation request into a structured cron schedule & prompt."""
    text = " ".join(str(sentence or "").split())
    if not text:
        raise ValueError("Automation instruction cannot be empty.")
    low = text.lower()
    cron_expr = "0 9 * * *"
    confidence = "heuristic"

    # Explicit interval: "every N minutes" / "every N hours"
    m_min = re.search(r"\bevery\s+(\d{1,2})\s*(?:min|minute|minutes|m)\b", low)
    m_hr = re.search(r"\bevery\s+(\d{1,2})\s*(?:hr|hour|hours|h)\b", low)
    if m_min:
        n = max(1, min(59, int(m_min.group(1))))
        cron_expr = f"*/{n} * * * *"
        confidence = "exact_interval"
    elif m_hr:
        n = max(1, min(23, int(m_hr.group(1))))
        cron_expr = f"0 */{n} * * *"
        confidence = "exact_interval"
    elif "every hour" in low or "hourly" in low:
        cron_expr = "0 * * * *"
        confidence = "exact_interval"
    elif "weekday" in low or "weekdays" in low or "mon-fri" in low:
        hr, mn = _extract_time_hm(text)
        cron_expr = f"{mn} {hr} * * 1-5"
        confidence = "weekday"
    else:
        matched_days: list[int] = []
        for word, dow in _DOW_NAMES.items():
            if re.search(rf"\b{word}s?\b", low) and dow not in matched_days:
                matched_days.append(dow)
        if matched_days:
            hr, mn = _extract_time_hm(text)
            dow_str = ",".join(str(d) for d in sorted(matched_days))
            cron_expr = f"{mn} {hr} * * {dow_str}"
            confidence = "day_of_week"
        elif any(k in low for k in ("every day", "daily", "each morning", "each evening", "every morning", "every night", "at ")):
            default_hr = 20 if ("evening" in low or "night" in low) else 9
            hr, mn = _extract_time_hm(text, default_hour=default_hr)
            cron_expr = f"{mn} {hr} * * *"
            confidence = "daily"

    parse_cron_expr(cron_expr)
    clean_name = re.sub(r"^(?:every\s+[^,]+(?:am|pm|hours?|minutes?|day|weekdays?|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s*[,:-]*\s*)", "", text, flags=re.I).strip()
    name = (clean_name or text)[:72]
    prompt = clean_name or text
    return {
        "name": name,
        "nl_prompt": text,
        "prompt": prompt,
        "cron_expr": cron_expr,
        "timezone": default_tz,
        "confidence": confidence,
        "next_run_at": next_cron_timestamp(cron_expr, time.time(), default_tz),
    }


class AutomationService:
    """Cron expression & natural-language automation store dispatching durable runs."""

    def __init__(self, db_path: Path | None = None, *, tick_seconds: float = 30.0):
        self.db_path = Path(db_path) if db_path else (DATA_DIR / "runs.sqlite3")
        self.tick_seconds = max(0.05, float(tick_seconds))
        self.store = RunStore(self.db_path)
        self.engine = None
        self._running = False
        self._task: asyncio.Task | None = None
        self.error = ""
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        with closing(self.store.connect()) as db, db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS automations (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    nl_prompt TEXT NOT NULL DEFAULT '',
                    prompt TEXT NOT NULL,
                    cron_expr TEXT NOT NULL,
                    timezone TEXT NOT NULL DEFAULT 'UTC',
                    bot_id TEXT NOT NULL DEFAULT 'chief',
                    channel_id TEXT NOT NULL DEFAULT '',
                    delivery_target TEXT NOT NULL DEFAULT 'local',
                    model_id TEXT NOT NULL DEFAULT 'ollama/qwen2.5:3b',
                    routing_policy TEXT NOT NULL DEFAULT 'local_only',
                    catchup_policy TEXT NOT NULL DEFAULT 'coalesce',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    next_run_at REAL NOT NULL DEFAULT 0,
                    last_run_at REAL,
                    created_at REAL NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS automations_due ON automations(enabled, next_run_at);
                CREATE TABLE IF NOT EXISTS automation_runs (
                    id TEXT PRIMARY KEY,
                    automation_id TEXT NOT NULL REFERENCES automations(id) ON DELETE CASCADE,
                    run_id TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'queued',
                    summary TEXT NOT NULL DEFAULT '',
                    started_at REAL NOT NULL DEFAULT 0,
                    finished_at REAL
                );
                CREATE INDEX IF NOT EXISTS automation_runs_auto ON automation_runs(automation_id, started_at);
                """
            )

    def bind(self, engine) -> None:
        if Path(engine.store.path).resolve() != Path(self.db_path).resolve():
            self.db_path = Path(engine.store.path)
            self.store = engine.store
            self._ensure_tables()
        self.engine = engine

    def list_automations(self) -> list[dict[str, Any]]:
        with closing(self.store.connect()) as db:
            db.row_factory = None
            cols = [d[0] for d in db.execute("SELECT * FROM automations LIMIT 0").description or []]
            rows = db.execute("SELECT * FROM automations ORDER BY created_at DESC").fetchall()
        items = [dict(zip(cols, r)) for r in rows]
        for item in items:
            item["enabled"] = bool(item["enabled"])
        return items

    def get_automation(self, automation_id: str) -> dict[str, Any] | None:
        with closing(self.store.connect()) as db:
            cur = db.execute("SELECT * FROM automations WHERE id=?", (automation_id,))
            row = cur.fetchone()
            if not row:
                return None
            item = dict(zip([d[0] for d in cur.description], row))
            item["enabled"] = bool(item["enabled"])
            return item

    def create_automation(
        self,
        *,
        name: str = "",
        prompt: str = "",
        nl_prompt: str = "",
        cron_expr: str = "",
        timezone_name: str = "UTC",
        bot_id: str = "chief",
        channel_id: str = "",
        delivery_target: str = "local",
        model_id: str = "ollama/qwen2.5:3b",
        routing_policy: str = "local_only",
        catchup_policy: str = "coalesce",
        enabled: bool = True,
        now: float | None = None,
    ) -> dict[str, Any]:
        ts = float(now if now is not None else time.time())
        if nl_prompt and not cron_expr:
            parsed = parse_nl_schedule(nl_prompt, default_tz=timezone_name)
            cron_expr = parsed["cron_expr"]
            prompt = prompt or parsed["prompt"]
            name = name or parsed["name"]
        parse_cron_expr(cron_expr or "0 9 * * *")
        clean_cron = _CRON_MACROS.get((cron_expr or "0 9 * * *").strip().lower(), (cron_expr or "0 9 * * *").strip())
        clean_prompt = str(prompt or nl_prompt or "").strip()
        if not clean_prompt:
            raise ValueError("Automation prompt is required.")
        clean_name = str(name or clean_prompt[:72]).strip()
        next_at = next_cron_timestamp(clean_cron, ts, timezone_name)
        aid = f"auto_{uuid.uuid4().hex[:10]}"
        with closing(self.store.connect()) as db, db:
            db.execute(
                """
                INSERT INTO automations(
                    id, name, nl_prompt, prompt, cron_expr, timezone, bot_id, channel_id,
                    delivery_target, model_id, routing_policy, catchup_policy, enabled,
                    next_run_at, last_run_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
                """,
                (
                    aid, clean_name[:120], nl_prompt[:500], clean_prompt[:4000], clean_cron, timezone_name,
                    bot_id, channel_id, delivery_target, model_id, routing_policy, catchup_policy,
                    1 if enabled else 0, next_at, ts,
                ),
            )
        return self.get_automation(aid)  # type: ignore[return-value]

    def update_automation(self, automation_id: str, patch: dict[str, Any]) -> dict[str, Any]:
        cur = self.get_automation(automation_id)
        if not cur:
            raise FileNotFoundError("Automation not found.")
        allowed = {"name", "prompt", "cron_expr", "timezone", "bot_id", "channel_id", "delivery_target", "model_id", "routing_policy", "enabled"}
        updates = {k: v for k, v in patch.items() if k in allowed and v is not None}
        if "cron_expr" in updates or "timezone" in updates:
            expr = str(updates.get("cron_expr", cur["cron_expr"]))
            tz = str(updates.get("timezone", cur["timezone"]))
            parse_cron_expr(expr)
            updates["next_run_at"] = next_cron_timestamp(expr, time.time(), tz)
        if "enabled" in updates:
            updates["enabled"] = 1 if updates["enabled"] else 0
        if not updates:
            return cur
        sets = ", ".join(f"{k}=?" for k in updates.keys())
        with closing(self.store.connect()) as db, db:
            db.execute(f"UPDATE automations SET {sets} WHERE id=?", (*updates.values(), automation_id))
        return self.get_automation(automation_id)  # type: ignore[return-value]

    def delete_automation(self, automation_id: str) -> bool:
        with closing(self.store.connect()) as db, db:
            cur = db.execute("DELETE FROM automations WHERE id=?", (automation_id,))
            return cur.rowcount > 0

    def list_history(self, automation_id: str, limit: int = 30) -> list[dict[str, Any]]:
        with closing(self.store.connect()) as db:
            cur = db.execute(
                "SELECT * FROM automation_runs WHERE automation_id=? ORDER BY started_at DESC LIMIT ?",
                (automation_id, int(limit)),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]

    async def trigger_now(self, automation_id: str, *, wait: bool = False, now: float | None = None) -> dict[str, Any]:
        auto = self.get_automation(automation_id)
        if not auto:
            raise FileNotFoundError("Automation not found.")
        ts = float(now if now is not None else time.time())
        run = self.store.create(
            auto["prompt"],
            auto["model_id"],
            routing_policy=auto["routing_policy"] if auto["model_id"].startswith("ollama/") is False else "local_only",
            max_model_calls=12,
            max_tool_calls=12,
            max_seconds=300,
        )
        rec_id = f"ar_{uuid.uuid4().hex[:10]}"
        with closing(self.store.connect()) as db, db:
            db.execute(
                "INSERT INTO automation_runs(id, automation_id, run_id, status, summary, started_at) VALUES (?, ?, ?, 'dispatched', '', ?)",
                (rec_id, automation_id, run["id"], ts),
            )
            next_at = next_cron_timestamp(auto["cron_expr"], ts, auto["timezone"])
            db.execute("UPDATE automations SET last_run_at=?, next_run_at=? WHERE id=?", (ts, next_at, automation_id))

        if self.engine is not None:
            await self.engine.start(run["id"])
            if wait:
                await self.engine.wait(run["id"])
                snap = self.store.get(run["id"])
                summary = (snap.get("final_response") or snap.get("blocker") or snap["state"])[:500]
                with closing(self.store.connect()) as db, db:
                    db.execute(
                        "UPDATE automation_runs SET status=?, summary=?, finished_at=? WHERE id=?",
                        (snap["state"].lower(), summary, time.time(), rec_id),
                    )
                if auto.get("channel_id"):
                    try:
                        from backend.core.maus_bot import maus_store
                        maus_store.add_channel_message(
                            channel_id=auto["channel_id"],
                            author_type="bot",
                            author_id=auto["bot_id"],
                            run_id=run["id"],
                            body_md=f"**[Automation: {auto['name']}]**\n\n{snap.get('final_response') or snap.get('blocker') or snap['state']}",
                        )
                    except Exception:
                        pass
        return {"automation_run_id": rec_id, "run_id": run["id"], "automation_id": automation_id}

    async def tick(self, *, now: float | None = None, wait: bool = False) -> list[dict[str, Any]]:
        """Dispatch at most one coalesced execution per overdue enabled automation (no catch-up storm)."""
        ts = float(now if now is not None else time.time())
        if not math.isfinite(ts):
            raise ValueError("Invalid timestamp.")
        dispatched: list[dict[str, Any]] = []
        for auto in self.list_automations():
            if not auto["enabled"]:
                continue
            if ts < float(auto["next_run_at"] or 0):
                continue
            # Coalesce missed runs by advancing next_run_at strictly past `ts` inside trigger_now
            res = await self.trigger_now(auto["id"], wait=wait, now=ts)
            dispatched.append(res)
        return dispatched

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)

    async def _loop(self) -> None:
        while self._running:
            try:
                await self.tick()
                self.error = ""
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.error = f"Automation tick failed: {type(exc).__name__}"
            await asyncio.sleep(self.tick_seconds)


automation_service = AutomationService()
