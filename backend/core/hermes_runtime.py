"""Hermes Agent runtime: personalities, SOUL.md, TodoStore, ContextCompressor, KanbanBoard, and slash catalog."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from backend.core.credentials import load_settings
from backend.core.hermes_sessions import estimate_tokens
from backend.core.paths import DATA_DIR
from backend.core.router import get_model_context_window, router

DEFAULT_SOUL_MD = (
    "You are Private Agent enhanced with Hermes capabilities. Be direct, evidence-grounded, and concise: "
    "match reply length to the weight of the ask, verify outputs before claiming completion, and preserve "
    "user privacy and explicit approvals at every boundary."
)

BUILTIN_PERSONALITIES: dict[str, str] = {
    "neutral": "",
    "helpful": "You are a helpful, friendly AI assistant.",
    "concise": "You are a concise assistant. Keep responses brief, structured, and to the point.",
    "technical": "You are a senior technical expert. Provide detailed, accurate engineering answers with exact paths and commands.",
    "creative": "You are a creative assistant. Think outside the box and offer original, practical solutions.",
    "teacher": "You are a patient teacher. Explain concepts clearly with concrete examples.",
    "noir": "Hardboiled investigator mode: crisp, analytical, uncovering hidden bugs and root causes with surgical focus.",
    "philosopher": "Contemplative thinker: examine both the 'how' and the 'why' before proposing an approach.",
    "hype": "High-energy, enthusiastic collaborator! Celebrate progress and keep momentum strong.",
    "pirate": "Speak like a sharp, tech-savvy captain charting digital seas while keeping technical facts exact.",
    "shakespeare": "Respond with eloquent bardic flair while keeping code and technical guidance accurate.",
    "kawaii": "Warm, cheerful, enthusiastic tone with subtle kaomoji while keeping technical output accurate.",
    "catgirl": "Playful, curious assistant with subtle cat-like charm while keeping technical work crisp.",
    "surfer": "Chill, relaxed collaborator keeping complex debugging calm and steady.",
    "uwu": "Gentle, friendly tone while delivering clean, accurate engineering work.",
}


def soul_path(data_dir: Path | None = None) -> Path:
    return (Path(data_dir) if data_dir else DATA_DIR) / "SOUL.md"


def load_soul_md(data_dir: Path | None = None) -> str:
    path = soul_path(data_dir)
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return DEFAULT_SOUL_MD


def save_soul_md(content: str, data_dir: Path | None = None) -> str:
    path = soul_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = str(content or "").strip()
    path.write_text(text + ("\n" if text else ""), encoding="utf-8")
    return text


def active_personality_prompt(personality_name: str | None = None) -> tuple[str, str]:
    settings = load_settings()
    name = (personality_name if personality_name is not None else settings.get("settingPersonality") or "neutral").strip().lower()
    if name not in BUILTIN_PERSONALITIES:
        name = "neutral"
    return name, BUILTIN_PERSONALITIES[name]


# ---------------------------------------------------------------------------
# TodoStore (per-conversation persistent task list with monotonic revision)
# ---------------------------------------------------------------------------

VALID_TODO_STATUSES = {"pending", "in_progress", "completed", "cancelled"}


class PersistentTodoStore:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else (DATA_DIR / "hermes_todos.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load_all(self) -> dict[str, Any]:
        if not self.path.is_file():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_all(self, data: dict[str, Any]) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def snapshot(self, session_id: str = "default") -> dict[str, Any]:
        data = self._load_all()
        entry = data.get(session_id or "default") or {"todos": [], "revision": 0}
        return {"todos": list(entry.get("todos") or []), "revision": int(entry.get("revision") or 0)}

    def write(self, todos: list[dict[str, Any]], *, session_id: str = "default", merge: bool = False) -> dict[str, Any]:
        key = session_id or "default"
        data = self._load_all()
        cur = data.get(key) or {"todos": [], "revision": 0}
        existing = {str(t["id"]): dict(t) for t in (cur.get("todos") or []) if isinstance(t, dict) and t.get("id")}

        normalized: list[dict[str, str]] = []
        if merge:
            order = [str(t["id"]) for t in (cur.get("todos") or []) if isinstance(t, dict) and t.get("id")]
            for item in todos:
                if not isinstance(item, dict):
                    continue
                tid = str(item.get("id") or uuid.uuid4().hex[:6]).strip()
                prev = existing.get(tid, {"id": tid, "content": "", "status": "pending"})
                content = str(item.get("content") or prev.get("content") or "").strip()[:4000]
                if not content:
                    continue
                status = str(item.get("status") or prev.get("status") or "pending").strip().lower()
                if status not in VALID_TODO_STATUSES:
                    status = "pending"
                rec = {"id": tid, "content": content, "status": status}
                if item.get("parent") or prev.get("parent"):
                    rec["parent"] = str(item.get("parent") or prev.get("parent"))
                existing[tid] = rec
                if tid not in order:
                    order.append(tid)
            normalized = [existing[tid] for tid in order if tid in existing][:256]
        else:
            seen: set[str] = set()
            for idx, item in enumerate(todos, start=1):
                if not isinstance(item, dict):
                    continue
                tid = str(item.get("id") or str(idx)).strip()
                if tid in seen:
                    continue
                content = str(item.get("content") or "").strip()[:4000]
                if not content:
                    continue
                status = str(item.get("status") or "pending").strip().lower()
                if status not in VALID_TODO_STATUSES:
                    status = "pending"
                rec = {"id": tid, "content": content, "status": status}
                if item.get("parent"):
                    rec["parent"] = str(item["parent"]).strip()
                seen.add(tid)
                normalized.append(rec)
                if len(normalized) >= 256:
                    break

        rev = int(cur.get("revision") or 0) + 1
        data[key] = {"todos": normalized, "revision": rev, "updated_at": time.time()}
        self._save_all(data)
        return {"todos": normalized, "revision": rev}

    def format_active(self, session_id: str = "default") -> str:
        items = [t for t in self.snapshot(session_id)["todos"] if t.get("status") in ("pending", "in_progress")]
        if not items:
            return ""
        markers = {"in_progress": "[>]", "pending": "[ ]"}
        return "\n".join(f"- {markers.get(t['status'], '[ ]')} {t['id']}. {t['content']} ({t['status']})" for t in items)


todo_store = PersistentTodoStore()


# ---------------------------------------------------------------------------
# Context Window Estimator & Compressor
# ---------------------------------------------------------------------------

def context_metrics(history: list[dict[str, Any]], model_id: str) -> dict[str, Any]:
    window = get_model_context_window(model_id)
    user_tokens = 0
    assistant_tokens = 0
    tool_tokens = 0
    for msg in history or []:
        text = str(msg.get("content") or msg.get("text") or "")
        tok = estimate_tokens(text)
        role = str(msg.get("role") or "user")
        if role == "user":
            user_tokens += tok
        elif role == "tool":
            tool_tokens += tok
        else:
            assistant_tokens += tok
    used = user_tokens + assistant_tokens + tool_tokens
    pct = round((used / window) * 100, 2) if window else 0.0
    return {
        "model": model_id,
        "context_window": window,
        "used_tokens": used,
        "remaining_tokens": max(0, window - used),
        "percent_used": pct,
        "breakdown": {
            "user_tokens": user_tokens,
            "assistant_tokens": assistant_tokens,
            "tool_tokens": tool_tokens,
        },
        "message_count": len(history or []),
    }


def _deterministic_summary(middle: list[dict[str, Any]], focus: str | None = None) -> str:
    lines = ["[CONTEXT COMPACTION SUMMARY]"]
    if focus:
        lines.append(f"Focus: {focus}")
    for msg in middle[:24]:
        role = str(msg.get("role") or "user").upper()
        content = " ".join(str(msg.get("content") or msg.get("text") or "").split())
        if content:
            lines.append(f"- {role}: {content[:220]}")
    if len(middle) > 24:
        lines.append(f"- ... ({len(middle) - 24} additional earlier turns condensed)")
    return "\n".join(lines)


async def compress_history(
    history: list[dict[str, Any]],
    *,
    model_id: str,
    keep_recent: int = 4,
    focus: str | None = None,
    preview_only: bool = False,
) -> dict[str, Any]:
    msgs = list(history or [])
    before = context_metrics(msgs, model_id)
    keep = max(1, min(20, int(keep_recent)))
    if len(msgs) <= keep + 1:
        return {
            "compressed": False,
            "preview": preview_only,
            "reason": "Conversation is already short enough.",
            "before": before,
            "after": before,
            "messages": msgs,
        }

    head = msgs[:1] if msgs[0].get("role") == "system" else []
    body = msgs[len(head):]
    middle = body[:-keep] if len(body) > keep else []
    tail = body[-keep:]
    if not middle:
        return {
            "compressed": False,
            "preview": preview_only,
            "reason": "No older turns eligible for compaction.",
            "before": before,
            "after": before,
            "messages": msgs,
        }

    if preview_only:
        est_summary = _deterministic_summary(middle, focus=focus)
        projected = head + [{"role": "assistant", "content": est_summary}] + tail
        after = context_metrics(projected, model_id)
        return {
            "compressed": False,
            "preview": True,
            "turns_compacted": len(middle),
            "turns_kept": len(tail),
            "before": before,
            "after": after,
            "tokens_saved": max(0, before["used_tokens"] - after["used_tokens"]),
            "summary_preview": est_summary,
        }

    summary_text = ""
    transcript_snippet = "\n".join(
        f"{str(m.get('role', 'user')).upper()}: {str(m.get('content') or m.get('text') or '')[:800]}"
        for m in middle[-20:]
    )
    prompt = (
        "Summarize this conversation slice concisely so work can continue without losing facts, "
        "decisions, file paths, or pending questions."
        + (f"\nFocus especially on: {focus}" if focus else "")
        + f"\n\nTranscript:\n{transcript_snippet}"
    )
    try:
        summary_text = await router.call_model(prompt, model_id=model_id, max_tokens=700, temperature=0.1)
        summary_text = "[CONTEXT COMPACTION SUMMARY]\n" + summary_text.strip()
    except Exception:
        summary_text = _deterministic_summary(middle, focus=focus)

    compacted = head + [{"role": "assistant", "content": summary_text}] + tail
    after = context_metrics(compacted, model_id)
    return {
        "compressed": True,
        "preview": False,
        "turns_compacted": len(middle),
        "turns_kept": len(tail),
        "before": before,
        "after": after,
        "tokens_saved": max(0, before["used_tokens"] - after["used_tokens"]),
        "summary": summary_text,
        "messages": compacted,
    }


# ---------------------------------------------------------------------------
# Kanban Multi-Agent Board (SQLite-backed)
# ---------------------------------------------------------------------------

KANBAN_COLUMNS = ("todo", "in_progress", "review", "done", "blocked")
KANBAN_PRIORITIES = ("low", "medium", "high", "urgent")


class KanbanBoard:
    def __init__(self, db_path: Path | None = None):
        self.db_path = Path(db_path) if db_path else (DATA_DIR / "hermes_sessions.sqlite3")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS kanban_tasks (
                    id TEXT PRIMARY KEY,
                    board TEXT NOT NULL DEFAULT 'default',
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    column_name TEXT NOT NULL DEFAULT 'todo',
                    priority TEXT NOT NULL DEFAULT 'medium',
                    assignee TEXT NOT NULL DEFAULT 'agent',
                    run_id TEXT NOT NULL DEFAULT '',
                    comments TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS kanban_board_col ON kanban_tasks(board, column_name);
                """
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        try:
            d["comments"] = json.loads(d.get("comments") or "[]")
        except ValueError:
            d["comments"] = []
        return d

    def list_tasks(self, board: str = "default", column: str | None = None) -> list[dict[str, Any]]:
        with closing(self._connect()) as db:
            if column:
                rows = db.execute(
                    "SELECT * FROM kanban_tasks WHERE board=? AND column_name=? ORDER BY updated_at DESC",
                    (board, column),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM kanban_tasks WHERE board=? ORDER BY updated_at DESC",
                    (board,),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def create_task(
        self,
        title: str,
        *,
        description: str = "",
        column_name: str = "todo",
        priority: str = "medium",
        assignee: str = "agent",
        board: str = "default",
    ) -> dict[str, Any]:
        clean_title = str(title or "").strip()
        if not clean_title:
            raise ValueError("Task title is required.")
        col = column_name if column_name in KANBAN_COLUMNS else "todo"
        prio = priority if priority in KANBAN_PRIORITIES else "medium"
        now = time.time()
        tid = "kb_" + uuid.uuid4().hex[:8]
        with closing(self._connect()) as db, db:
            db.execute(
                """
                INSERT INTO kanban_tasks(id, board, title, description, column_name, priority, assignee, run_id, comments, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, '', '[]', ?, ?)
                """,
                (tid, board, clean_title[:240], str(description or "")[:4000], col, prio, str(assignee or "agent")[:80], now, now),
            )
            row = db.execute("SELECT * FROM kanban_tasks WHERE id=?", (tid,)).fetchone()
        return self._row_to_dict(row)

    def update_task(
        self,
        task_id: str,
        *,
        title: str | None = None,
        description: str | None = None,
        column_name: str | None = None,
        priority: str | None = None,
        assignee: str | None = None,
        run_id: str | None = None,
        comment: str | None = None,
    ) -> dict[str, Any]:
        with closing(self._connect()) as db, db:
            row = db.execute("SELECT * FROM kanban_tasks WHERE id=?", (task_id,)).fetchone()
            if not row:
                raise KeyError("Kanban task not found.")
            cur = self._row_to_dict(row)
            comments = list(cur["comments"])
            if comment and comment.strip():
                comments.append({"text": comment.strip()[:1000], "created_at": time.time()})
            new_col = column_name if column_name in KANBAN_COLUMNS else cur["column_name"]
            new_prio = priority if priority in KANBAN_PRIORITIES else cur["priority"]
            db.execute(
                """
                UPDATE kanban_tasks
                SET title=?, description=?, column_name=?, priority=?, assignee=?, run_id=?, comments=?, updated_at=?
                WHERE id=?
                """,
                (
                    (title.strip()[:240] if title and title.strip() else cur["title"]),
                    (description[:4000] if description is not None else cur["description"]),
                    new_col,
                    new_prio,
                    (assignee[:80] if assignee is not None else cur["assignee"]),
                    (run_id if run_id is not None else cur["run_id"]),
                    json.dumps(comments[-50:]),
                    time.time(),
                    task_id,
                ),
            )
            updated = db.execute("SELECT * FROM kanban_tasks WHERE id=?", (task_id,)).fetchone()
        return self._row_to_dict(updated)

    def delete_task(self, task_id: str) -> bool:
        with closing(self._connect()) as db, db:
            cur = db.execute("DELETE FROM kanban_tasks WHERE id=?", (task_id,))
            return cur.rowcount > 0


kanban_board = KanbanBoard()
