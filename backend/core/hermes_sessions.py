"""Hermes-style SQLite FTS5 cross-session search and token usage / insights analytics."""
from __future__ import annotations

import json
import re
import sqlite3
import time
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.core.paths import DATA_DIR

_RELATIVE_RE = re.compile(r"^(\d+)\s*(h|d|w)$", re.I)
_UNIT_SECONDS = {"h": 3600, "d": 86400, "w": 604800}


def parse_time_bound(value: str | None) -> float | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    m = _RELATIVE_RE.match(text)
    if m:
        return time.time() - int(m.group(1)) * _UNIT_SECONDS[m.group(2).lower()]
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return None


def estimate_tokens(text: str | None) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


class SessionSearchIndex:
    """FTS5-backed session transcript search + per-turn usage ledger."""

    def __init__(self, db_path: Path | None = None):
        self.db_path = Path(db_path) if db_path else (DATA_DIR / "hermes_sessions.sqlite3")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT '',
                    model TEXT NOT NULL DEFAULT '',
                    source TEXT NOT NULL DEFAULT 'chat',
                    started_at REAL NOT NULL DEFAULT 0,
                    updated_at REAL NOT NULL DEFAULT 0,
                    message_count INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS session_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    idx INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    model TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL DEFAULT 0,
                    UNIQUE(session_id, idx)
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS session_messages_fts USING fts5(
                    session_id UNINDEXED,
                    role,
                    content,
                    content='session_messages',
                    content_rowid='id'
                );
                CREATE TRIGGER IF NOT EXISTS session_messages_ai AFTER INSERT ON session_messages BEGIN
                    INSERT INTO session_messages_fts(rowid, session_id, role, content)
                    VALUES (new.id, new.session_id, new.role, new.content);
                END;
                CREATE TRIGGER IF NOT EXISTS session_messages_ad AFTER DELETE ON session_messages BEGIN
                    INSERT INTO session_messages_fts(session_messages_fts, rowid, session_id, role, content)
                    VALUES ('delete', old.id, old.session_id, old.role, old.content);
                END;
                CREATE TRIGGER IF NOT EXISTS session_messages_au AFTER UPDATE ON session_messages BEGIN
                    INSERT INTO session_messages_fts(session_messages_fts, rowid, session_id, role, content)
                    VALUES ('delete', old.id, old.session_id, old.role, old.content);
                    INSERT INTO session_messages_fts(rowid, session_id, role, content)
                    VALUES (new.id, new.session_id, new.role, new.content);
                END;
                CREATE TABLE IF NOT EXISTS usage_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL DEFAULT '',
                    model TEXT NOT NULL DEFAULT '',
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    completion_tokens INTEGER NOT NULL DEFAULT 0,
                    tool_calls INTEGER NOT NULL DEFAULT 0,
                    duration_ms INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS usage_events_created ON usage_events(created_at);
                CREATE TABLE IF NOT EXISTS memory_nudges (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    tool_call_count INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'triggered',
                    summary_md TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS memory_nudges_run ON memory_nudges(run_id, created_at);
                CREATE TABLE IF NOT EXISTS skill_patch_proposals (
                    id TEXT PRIMARY KEY,
                    skill_name TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'draft',
                    run_id TEXT NOT NULL DEFAULT '',
                    reason TEXT NOT NULL DEFAULT '',
                    old_text TEXT NOT NULL DEFAULT '',
                    new_text TEXT NOT NULL DEFAULT '',
                    diff_md TEXT NOT NULL DEFAULT '',
                    draft_md TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at REAL NOT NULL,
                    resolved_at REAL
                );
                CREATE INDEX IF NOT EXISTS skill_patch_status ON skill_patch_proposals(status, created_at);
                PRAGMA user_version = 1;
                """
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def index_session(
        self,
        session_id: str,
        *,
        title: str = "",
        model: str = "",
        source: str = "chat",
        messages: list[dict[str, Any]] | None = None,
        updated_at: float | None = None,
    ) -> None:
        now = float(updated_at or time.time())
        msgs = messages or []
        with closing(self._connect()) as db, db:
            existing = db.execute("SELECT started_at FROM sessions WHERE id=?", (session_id,)).fetchone()
            started = float(existing["started_at"]) if existing and existing["started_at"] else now
            db.execute(
                """
                INSERT INTO sessions(id, title, model, source, started_at, updated_at, message_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,
                    model=CASE WHEN excluded.model != '' THEN excluded.model ELSE sessions.model END,
                    source=excluded.source,
                    updated_at=excluded.updated_at,
                    message_count=excluded.message_count
                """,
                (session_id, title or session_id, model or "", source or "chat", started, now, len(msgs)),
            )
            db.execute("DELETE FROM session_messages WHERE session_id=?", (session_id,))
            for idx, msg in enumerate(msgs):
                role = str(msg.get("role") or "user")
                content = str(msg.get("content") or msg.get("text") or "")
                msg_model = str(msg.get("model") or model or "")
                ts = float(msg.get("timestamp") or now)
                if content.strip():
                    db.execute(
                        "INSERT INTO session_messages(session_id, idx, role, content, model, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (session_id, idx, role, content[:50_000], msg_model, ts),
                    )

    def sync_from_conversations_file(self, path: Path | None = None) -> int:
        conv_path = path or (DATA_DIR / "conversations.json")
        if not conv_path.is_file():
            return 0
        try:
            data = json.loads(conv_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return 0
        if not isinstance(data, list):
            return 0
        count = 0
        for conv in data:
            if not isinstance(conv, dict) or not conv.get("id"):
                continue
            self.index_session(
                str(conv["id"]),
                title=str(conv.get("title") or "Untitled"),
                model=str(conv.get("model") or ""),
                source="chat",
                messages=conv.get("messages") or [],
                updated_at=conv.get("updatedAt") or conv.get("updated_at"),
            )
            count += 1
        count += self.sync_from_channels_db()
        return count

    def sync_from_channels_db(self, db_path: Path | None = None) -> int:
        """Index Phase 1 channel_messages from mausbot.sqlite3 into FTS5 cross-session search."""
        maus_db = Path(db_path) if db_path else (self.db_path.parent / "mausbot.sqlite3")
        if not maus_db.is_file():
            return 0
        count = 0
        try:
            with closing(sqlite3.connect(str(maus_db), timeout=5)) as mdb:
                mdb.row_factory = sqlite3.Row
                tables = {r[0] for r in mdb.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                if "channels" not in tables or "channel_messages" not in tables:
                    return 0
                channels = mdb.execute("SELECT id, name FROM channels").fetchall()
                for ch in channels:
                    rows = mdb.execute(
                        "SELECT author_type, author_id, body_md, created_at FROM channel_messages WHERE channel_id=? ORDER BY created_at ASC, rowid ASC",
                        (ch["id"],),
                    ).fetchall()
                    if not rows:
                        continue
                    msgs = [
                        {
                            "role": "user" if r["author_type"] == "user" else ("system" if r["author_type"] == "system" else "assistant"),
                            "content": f"[@{r['author_id']}] {r['body_md']}" if r["author_type"] == "bot" else r["body_md"],
                            "timestamp": r["created_at"],
                        }
                        for r in rows
                    ]
                    self.index_session(
                        f"channel:{ch['id']}",
                        title=f"#{ch['name']} (channel)",
                        source="channel",
                        messages=msgs,
                        updated_at=rows[-1]["created_at"],
                    )
                    count += 1
        except (sqlite3.Error, OSError):
            return count
        return count

    def summarize_session(self, session_id: str, *, max_highlights: int = 8) -> dict[str, Any]:
        """Produce a bounded extractive summary of a session or channel transcript."""
        data = self.read_session(session_id, window=60)
        if not data.get("found"):
            return {"found": False, "session_id": session_id, "summary_md": "", "highlights": []}
        sess = data["session"]
        msgs = data["messages"]
        highlights: list[str] = []
        for m in msgs:
            text = " ".join(str(m.get("content") or "").split())
            if not text or m.get("role") == "system":
                continue
            prefix = "User" if m.get("role") == "user" else "Assistant"
            highlights.append(f"- **{prefix}**: {text[:220]}")
            if len(highlights) >= max(2, min(20, int(max_highlights))):
                break
        summary_md = (
            f"### Session Summary: {sess.get('title') or session_id}\n"
            f"Messages: {len(msgs)} · Source: `{sess.get('source', 'chat')}`\n\n"
            + ("\n".join(highlights) if highlights else "_No non-empty messages recorded._")
        )
        return {
            "found": True,
            "session_id": session_id,
            "title": sess.get("title") or session_id,
            "message_count": len(msgs),
            "highlights": highlights,
            "summary_md": summary_md,
        }

    def record_memory_nudge(self, run_id: str, tool_call_count: int, summary_md: str = "", *, status: str = "triggered") -> dict[str, Any]:
        row_id = f"nudge_{uuid.uuid4().hex[:10]}"
        now = time.time()
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO memory_nudges(id, run_id, tool_call_count, status, summary_md, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (row_id, run_id, int(tool_call_count), status, str(summary_md or "")[:2000], now),
            )
        return {"id": row_id, "run_id": run_id, "tool_call_count": int(tool_call_count), "status": status, "summary_md": summary_md, "created_at": now}

    def list_memory_nudges(self, run_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        with closing(self._connect()) as db:
            if run_id:
                rows = db.execute("SELECT * FROM memory_nudges WHERE run_id=? ORDER BY created_at DESC LIMIT ?", (run_id, int(limit))).fetchall()
            else:
                rows = db.execute("SELECT * FROM memory_nudges ORDER BY created_at DESC LIMIT ?", (int(limit),)).fetchall()
            return [dict(r) for r in rows]

    def create_skill_proposal(
        self,
        *,
        skill_name: str,
        kind: str = "draft",
        run_id: str = "",
        reason: str = "",
        old_text: str = "",
        new_text: str = "",
        diff_md: str = "",
        draft_md: str = "",
    ) -> dict[str, Any]:
        prop_id = f"sp_{uuid.uuid4().hex[:10]}"
        now = time.time()
        with closing(self._connect()) as db, db:
            db.execute(
                """
                INSERT INTO skill_patch_proposals(id, skill_name, kind, run_id, reason, old_text, new_text, diff_md, draft_md, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (prop_id, skill_name, kind, run_id, reason[:1000], old_text, new_text, diff_md, draft_md, now),
            )
            row = db.execute("SELECT * FROM skill_patch_proposals WHERE id=?", (prop_id,)).fetchone()
        return dict(row)

    def get_skill_proposal(self, proposal_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM skill_patch_proposals WHERE id=?", (proposal_id,)).fetchone()
        return dict(row) if row else None

    def list_skill_proposals(self, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        with closing(self._connect()) as db:
            if status and status != "all":
                rows = db.execute("SELECT * FROM skill_patch_proposals WHERE status=? ORDER BY created_at DESC LIMIT ?", (status, int(limit))).fetchall()
            else:
                rows = db.execute("SELECT * FROM skill_patch_proposals ORDER BY created_at DESC LIMIT ?", (int(limit),)).fetchall()
            return [dict(r) for r in rows]

    def resolve_skill_proposal(self, proposal_id: str, status: str) -> dict[str, Any] | None:
        now = time.time()
        with closing(self._connect()) as db, db:
            db.execute("UPDATE skill_patch_proposals SET status=?, resolved_at=? WHERE id=?", (status, now, proposal_id))
            row = db.execute("SELECT * FROM skill_patch_proposals WHERE id=?", (proposal_id,)).fetchone()
        return dict(row) if row else None

    def search(
        self,
        query: str,
        *,
        limit: int = 12,
        after: str | None = None,
        before: str | None = None,
        session_id: str | None = None,
    ) -> list[dict[str, Any]]:
        q = (query or "").strip()
        after_ts = parse_time_bound(after)
        before_ts = parse_time_bound(before)
        cap = max(1, min(50, int(limit)))

        with closing(self._connect()) as db:
            if not q:
                sql = "SELECT id, title, model, source, started_at, updated_at, message_count FROM sessions WHERE 1=1"
                params: list[Any] = []
                if after_ts is not None:
                    sql += " AND updated_at >= ?"
                    params.append(after_ts)
                if before_ts is not None:
                    sql += " AND updated_at < ?"
                    params.append(before_ts)
                sql += " ORDER BY updated_at DESC LIMIT ?"
                params.append(cap)
                return [dict(r) for r in db.execute(sql, params).fetchall()]

            tokens = [re.sub(r"[^\w\-]", "", t) for t in q.split()]
            fts_query = " AND ".join(f'"{t}"' for t in tokens if t)
            if not fts_query:
                return []

            sql = """
                SELECT m.session_id, m.idx, m.role, m.created_at,
                       s.title, s.model, s.source,
                       snippet(session_messages_fts, 2, '[', ']', '...', 24) AS snippet,
                       bm25(session_messages_fts) AS rank
                FROM session_messages_fts
                JOIN session_messages m ON m.id = session_messages_fts.rowid
                JOIN sessions s ON s.id = m.session_id
                WHERE session_messages_fts MATCH ?
            """
            params = [fts_query]
            if session_id:
                sql += " AND m.session_id = ?"
                params.append(session_id)
            if after_ts is not None:
                sql += " AND m.created_at >= ?"
                params.append(after_ts)
            if before_ts is not None:
                sql += " AND m.created_at < ?"
                params.append(before_ts)
            sql += " ORDER BY rank LIMIT ?"
            params.append(cap)
            try:
                rows = db.execute(sql, params).fetchall()
            except sqlite3.OperationalError:
                return []
            return [dict(r) for r in rows]

    def read_session(self, session_id: str, *, around_idx: int | None = None, window: int = 12) -> dict[str, Any]:
        with closing(self._connect()) as db:
            sess = db.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
            if not sess:
                return {"found": False, "session_id": session_id, "messages": []}
            if around_idx is not None:
                low = max(0, around_idx - window // 2)
                high = around_idx + window // 2
                rows = db.execute(
                    "SELECT idx, role, content, model, created_at FROM session_messages WHERE session_id=? AND idx BETWEEN ? AND ? ORDER BY idx",
                    (session_id, low, high),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT idx, role, content, model, created_at FROM session_messages WHERE session_id=? ORDER BY idx LIMIT 60",
                    (session_id,),
                ).fetchall()
            return {
                "found": True,
                "session": dict(sess),
                "messages": [{**dict(r), "content": r["content"][:2000]} for r in rows],
            }

    def record_usage(
        self,
        *,
        session_id: str = "",
        model: str = "",
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        tool_calls: int = 0,
        duration_ms: int = 0,
    ) -> None:
        with closing(self._connect()) as db, db:
            db.execute(
                """
                INSERT INTO usage_events(session_id, model, prompt_tokens, completion_tokens, tool_calls, duration_ms, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    model,
                    max(0, int(prompt_tokens)),
                    max(0, int(completion_tokens)),
                    max(0, int(tool_calls)),
                    max(0, int(duration_ms)),
                    time.time(),
                ),
            )

    def usage_insights(self, days: int = 30) -> dict[str, Any]:
        cutoff = time.time() - max(1, min(365, int(days))) * 86400
        with closing(self._connect()) as db:
            totals = db.execute(
                """
                SELECT COUNT(*) AS turns,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                       COALESCE(SUM(tool_calls), 0) AS tool_calls,
                       COALESCE(AVG(duration_ms), 0) AS avg_duration_ms
                FROM usage_events WHERE created_at >= ?
                """,
                (cutoff,),
            ).fetchone()
            by_model = db.execute(
                """
                SELECT model,
                       COUNT(*) AS turns,
                       COALESCE(SUM(prompt_tokens + completion_tokens), 0) AS total_tokens,
                       COALESCE(SUM(tool_calls), 0) AS tool_calls
                FROM usage_events
                WHERE created_at >= ? AND model != ''
                GROUP BY model
                ORDER BY total_tokens DESC
                """,
                (cutoff,),
            ).fetchall()
            session_count = db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
            message_count = db.execute("SELECT COUNT(*) FROM session_messages").fetchone()[0]
        return {
            "days": int(days),
            "sessions_indexed": session_count,
            "messages_indexed": message_count,
            "turns": totals["turns"],
            "prompt_tokens": totals["prompt_tokens"],
            "completion_tokens": totals["completion_tokens"],
            "total_tokens": totals["prompt_tokens"] + totals["completion_tokens"],
            "tool_calls": totals["tool_calls"],
            "avg_duration_ms": round(float(totals["avg_duration_ms"] or 0), 1),
            "by_model": [dict(r) for r in by_model],
        }


session_search_index = SessionSearchIndex()
