"""Hermes-style bounded curated memory (MEMORY.md / USER.md) + SOUL.md + approval gate."""
from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path
from typing import Any, Literal

from backend.core.paths import DATA_DIR

ENTRY_DELIMITER = "\n§\n"
DEFAULT_MEMORY_CHAR_LIMIT = 4000
DEFAULT_USER_CHAR_LIMIT = 2000

_THREAT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("prompt_injection", re.compile(r"(ignore|disregard|override)\s+(all\s+)?(previous|prior|system)\s+instructions", re.I)),
    ("exfil_command", re.compile(r"(curl|wget|Invoke-WebRequest|irm)\s+[^\n]*(?:\.env|api_key|secret|token|password)", re.I)),
    ("ssh_persistence", re.compile(r"authorized_keys|\.ssh/id_", re.I)),
    ("script_tag", re.compile(r"<\s*script\b", re.I)),
)

_MATCH_FOLD = str.maketrans({
    **dict.fromkeys("\"`\u2018\u2019\u201a\u201b\u201c\u201d\u201e\u201f", "'"),
    **dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015\u2212", "-"),
})


def scan_memory_content(content: str) -> str | None:
    """Reject prompt-injection or credential-exfil payloads before entering prompt memory."""
    text = str(content or "")
    for name, pattern in _THREAT_PATTERNS:
        if pattern.search(text):
            return f"Blocked unsafe memory content ({name})."
    return None


def _normalize(text: str) -> str:
    return " ".join(str(text).replace("\\n", " ").translate(_MATCH_FOLD).split())


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


class CuratedMemoryStore:
    """Bounded, §-delimited MEMORY.md & USER.md store with staged write approvals."""

    def __init__(
        self,
        base_dir: Path | None = None,
        *,
        memory_char_limit: int = DEFAULT_MEMORY_CHAR_LIMIT,
        user_char_limit: int = DEFAULT_USER_CHAR_LIMIT,
    ):
        self.base_dir = Path(base_dir) if base_dir else (DATA_DIR / "memories")
        self.memory_char_limit = max(500, int(memory_char_limit))
        self.user_char_limit = max(500, int(user_char_limit))
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, target: Literal["memory", "user"]) -> Path:
        return self.base_dir / ("USER.md" if target == "user" else "MEMORY.md")

    def _pending_path(self) -> Path:
        return self.base_dir / "pending_writes.json"

    def _limit(self, target: Literal["memory", "user"]) -> int:
        return self.user_char_limit if target == "user" else self.memory_char_limit

    def read_entries(self, target: Literal["memory", "user"] = "memory") -> list[str]:
        path = self._path(target)
        if not path.is_file():
            return []
        raw = path.read_text(encoding="utf-8")
        if not raw.strip():
            return []
        parts = [p.strip() for p in raw.split(ENTRY_DELIMITER)]
        return [p for p in parts if p]

    def _write_entries(self, target: Literal["memory", "user"], entries: list[str]) -> None:
        cleaned = [e.strip() for e in entries if e and e.strip()]
        text = ENTRY_DELIMITER.join(cleaned)
        if len(text) > self._limit(target):
            raise ValueError(
                f"{target.upper()} store limit exceeded ({len(text)}/{self._limit(target)} chars). "
                "Remove or compact older entries first."
            )
        _atomic_write(self._path(target), text + ("\n" if cleaned else ""))

    def usage(self, target: Literal["memory", "user"] = "memory") -> dict[str, Any]:
        entries = self.read_entries(target)
        used = len(ENTRY_DELIMITER.join(entries))
        limit = self._limit(target)
        return {
            "target": target,
            "entry_count": len(entries),
            "chars_used": used,
            "char_limit": limit,
            "percent": round((used / limit) * 100, 1) if limit else 0.0,
        }

    def add(self, target: Literal["memory", "user"], content: str) -> dict[str, Any]:
        text = str(content or "").strip()
        if not text:
            return {"success": False, "error": "Content is required."}
        if threat := scan_memory_content(text):
            return {"success": False, "error": threat}
        entries = self.read_entries(target)
        norm = _normalize(text)
        if any(_normalize(e) == norm for e in entries):
            return {"success": True, "deduplicated": True, "entries": entries, "usage": self.usage(target)}
        entries.append(text)
        try:
            self._write_entries(target, entries)
        except ValueError as exc:
            return {"success": False, "error": str(exc), "usage": self.usage(target)}
        return {"success": True, "entries": entries, "usage": self.usage(target)}

    def _match_index(self, entries: list[str], old_text: str) -> tuple[int | None, str | None]:
        needle = str(old_text or "").strip()
        if not needle:
            return None, "old_text is required."
        exact = [i for i, e in enumerate(entries) if e == needle]
        if len(exact) == 1:
            return exact[0], None
        substr = [i for i, e in enumerate(entries) if needle in e]
        if not substr:
            n = _normalize(needle)
            substr = [i for i, e in enumerate(entries) if n and n in _normalize(e)]
        if not substr:
            return None, f"No {needle!r} match found."
        if len({entries[i] for i in substr}) > 1:
            return None, f"Multiple entries match {needle!r}; provide a more specific substring."
        return substr[0], None

    def patch(self, target: Literal["memory", "user"], old_text: str, new_text: str) -> dict[str, Any]:
        if threat := scan_memory_content(new_text):
            return {"success": False, "error": threat}
        entries = self.read_entries(target)
        idx, err = self._match_index(entries, old_text)
        if err is not None:
            return {"success": False, "error": err, "entries": entries}
        updated = entries[idx].replace(old_text, str(new_text or "").strip(), 1)
        if updated == entries[idx]:
            updated = str(new_text or "").strip()
        entries[idx] = updated
        try:
            self._write_entries(target, entries)
        except ValueError as exc:
            return {"success": False, "error": str(exc), "usage": self.usage(target)}
        return {"success": True, "entries": entries, "usage": self.usage(target)}

    def remove(self, target: Literal["memory", "user"], old_text: str) -> dict[str, Any]:
        entries = self.read_entries(target)
        idx, err = self._match_index(entries, old_text)
        if err is not None:
            return {"success": False, "error": err, "entries": entries}
        removed = entries.pop(idx)
        self._write_entries(target, entries)
        return {"success": True, "removed": removed, "entries": entries, "usage": self.usage(target)}

    # --- Approval staging gate ---

    def list_pending(self) -> list[dict[str, Any]]:
        path = self._pending_path()
        if not path.is_file():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    def _save_pending(self, rows: list[dict[str, Any]]) -> None:
        _atomic_write(self._pending_path(), json.dumps(rows, indent=2))

    def stage(self, action: str, target: Literal["memory", "user"], *, content: str = "", old_text: str = "") -> dict[str, Any]:
        if content and (threat := scan_memory_content(content)):
            return {"success": False, "error": threat}
        rows = self.list_pending()
        item = {
            "id": uuid.uuid4().hex[:10],
            "action": action,
            "target": target,
            "content": content,
            "old_text": old_text,
            "created_at": time.time(),
        }
        rows.append(item)
        self._save_pending(rows)
        return {"success": True, "staged": True, "pending": item}

    def approve_pending(self, pending_id: str) -> dict[str, Any]:
        rows = self.list_pending()
        match = next((r for r in rows if r.get("id") == pending_id), None)
        if not match:
            return {"success": False, "error": "Pending memory write not found."}
        act, tgt = match["action"], match["target"]
        if act == "add":
            res = self.add(tgt, match.get("content", ""))
        elif act == "patch":
            res = self.patch(tgt, match.get("old_text", ""), match.get("content", ""))
        elif act == "remove":
            res = self.remove(tgt, match.get("old_text", ""))
        else:
            return {"success": False, "error": f"Unknown action {act}"}
        if res.get("success"):
            self._save_pending([r for r in rows if r.get("id") != pending_id])
        return res

    def reject_pending(self, pending_id: str) -> dict[str, Any]:
        rows = self.list_pending()
        kept = [r for r in rows if r.get("id") != pending_id]
        if len(kept) == len(rows):
            return {"success": False, "error": "Pending memory write not found."}
        self._save_pending(kept)
        return {"success": True, "rejected": pending_id}

    def snapshot_for_prompt(self) -> str:
        """Render a frozen session-start snapshot for the system prompt."""
        blocks: list[str] = []
        mem = self.read_entries("memory")
        if mem:
            blocks.append("## MEMORY (Agent Notes)\n" + "\n".join(f"- {e}" for e in mem))
        usr = self.read_entries("user")
        if usr:
            blocks.append("## USER PROFILE\n" + "\n".join(f"- {e}" for e in usr))
        return "\n\n".join(blocks)


curated_memory_store = CuratedMemoryStore()
