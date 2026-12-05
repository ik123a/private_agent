"""Hermes-style progressive-disclosure Skills Engine + Curator metadata."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import yaml

from backend.core.paths import DATA_DIR, PLUGINS_DIR

VALID_SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9._-]+", "-", str(name or "").strip().lower()).strip("-._")
    if not slug or not VALID_SKILL_NAME.match(slug):
        raise ValueError("Skill name must use lowercase letters, numbers, hyphens, dots, or underscores.")
    return slug


def _parse_skill_md(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}
    body = raw
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, re.DOTALL)
    if m:
        try:
            loaded = yaml.safe_load(m.group(1))
            if isinstance(loaded, dict):
                meta = loaded
        except yaml.YAMLError:
            meta = {}
        body = m.group(2)
    tags_raw = meta.get("tags", [])
    if isinstance(tags_raw, str):
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
    elif isinstance(tags_raw, list):
        tags = [str(t).strip() for t in tags_raw if str(t).strip()]
    else:
        tags = []
    return {
        "name": str(meta.get("name") or path.parent.name),
        "description": str(meta.get("description") or "").strip(),
        "when_to_use": str(meta.get("when_to_use") or "").strip(),
        "category": str(meta.get("category") or "general").strip(),
        "tags": tags,
        "body": body.strip(),
        "raw": raw,
    }


class HermesSkillEngine:
    """Manages bundled, draft (generated), and user/hermes skills with pin/archive/patch/usage."""

    def __init__(self, *, plugins_dir: Path | None = None, data_dir: Path | None = None):
        self.plugins_dir = Path(plugins_dir) if plugins_dir else (PLUGINS_DIR / "skills")
        base_data = Path(data_dir) if data_dir else DATA_DIR
        self.drafts_dir = base_data / "generated_skills"
        self.user_dir = base_data / "hermes_skills"
        self.meta_path = self.user_dir / "metadata.json"

    def _load_meta(self) -> dict[str, dict[str, Any]]:
        if not self.meta_path.is_file():
            return {}
        try:
            data = json.loads(self.meta_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_meta(self, meta: dict[str, dict[str, Any]]) -> None:
        self.user_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.meta_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        tmp.replace(self.meta_path)

    def _scan_root(self, root: Path, origin: str, status: str) -> list[dict[str, Any]]:
        if not root.is_dir():
            return []
        meta_map = self._load_meta()
        items: list[dict[str, Any]] = []
        for skill_md in sorted(root.rglob("SKILL.md")):
            try:
                parsed = _parse_skill_md(skill_md)
            except OSError:
                continue
            slug = parsed["name"]
            entry_meta = meta_map.get(slug, {})
            archived = bool(entry_meta.get("archived", False))
            items.append({
                "name": slug,
                "description": parsed["description"] or "No description provided.",
                "when_to_use": parsed["when_to_use"],
                "category": parsed["category"],
                "tags": parsed["tags"],
                "origin": origin,
                "status": "archived" if archived else status,
                "pinned": bool(entry_meta.get("pinned", False)),
                "archived": archived,
                "uses": int(entry_meta.get("uses", 0)),
                "last_used": entry_meta.get("last_used"),
                "path": str(skill_md),
            })
        return items

    def list_skills(self, *, status: str = "all", query: str = "") -> list[dict[str, Any]]:
        all_items: list[dict[str, Any]] = []
        seen: set[str] = set()
        for root, origin, default_status in (
            (self.user_dir, "hermes", "published"),
            (self.plugins_dir, "bundled", "published"),
            (self.drafts_dir, "draft", "draft"),
        ):
            for item in self._scan_root(root, origin, default_status):
                key = item["name"].lower()
                if key in seen:
                    continue
                seen.add(key)
                all_items.append(item)

        q = (query or "").strip().lower()
        filtered = []
        for item in all_items:
            if status != "all" and item["status"] != status:
                continue
            if status == "all" and item["archived"]:
                continue
            if q:
                hay = " ".join([item["name"], item["description"], item["when_to_use"], " ".join(item["tags"])]).lower()
                if q not in hay:
                    continue
            filtered.append(item)
        filtered.sort(key=lambda s: (not s["pinned"], -s["uses"], s["name"].lower()))
        return filtered

    def view_skill(self, name: str, *, record_use: bool = False) -> dict[str, Any]:
        target = (name or "").strip().lower()
        for item in self.list_skills(status="all") + self.list_skills(status="archived"):
            if item["name"].lower() == target:
                md_path = Path(item["path"])
                parsed = _parse_skill_md(md_path)
                skill_dir = md_path.parent
                support_files = [
                    str(p.relative_to(skill_dir)).replace("\\", "/")
                    for p in sorted(skill_dir.rglob("*"))
                    if p.is_file() and p.name != "SKILL.md"
                ][:50]
                if record_use:
                    meta = self._load_meta()
                    row = meta.setdefault(item["name"], {})
                    row["uses"] = int(row.get("uses", 0)) + 1
                    row["last_used"] = time.time()
                    self._save_meta(meta)
                return {**item, "content": parsed["raw"], "body": parsed["body"], "support_files": support_files}
        raise FileNotFoundError(f"Skill {name!r} not found.")

    def create_skill(
        self,
        *,
        name: str,
        description: str,
        how: str,
        when_to_use: str = "",
        tags: list[str] | None = None,
        category: str = "general",
        draft: bool = False,
    ) -> dict[str, Any]:
        slug = _slugify(name)
        base = self.drafts_dir if draft else self.user_dir
        skill_dir = base / slug
        skill_dir.mkdir(parents=True, exist_ok=True)
        skill_md = skill_dir / "SKILL.md"
        tag_str = ", ".join(tags or [])
        content = (
            "---\n"
            f"name: {slug}\n"
            f"description: {description.strip()}\n"
            f"when_to_use: {when_to_use.strip()}\n"
            f"category: {category.strip() or 'general'}\n"
            f"tags: {tag_str}\n"
            "---\n\n"
            f"# {slug}\n\n"
            f"## When to Use\n{when_to_use.strip() or description.strip()}\n\n"
            f"## Procedure\n{how.strip()}\n"
        )
        skill_md.write_text(content, encoding="utf-8")
        return self.view_skill(slug)

    def patch_skill(self, name: str, old_text: str, new_text: str) -> dict[str, Any]:
        info = self.view_skill(name)
        path = Path(info["path"])
        raw = path.read_text(encoding="utf-8")
        if old_text not in raw:
            raise ValueError(f"Text {old_text!r} not found in skill {name!r}.")
        updated = raw.replace(old_text, new_text, 1)
        path.write_text(updated, encoding="utf-8")
        return self.view_skill(name)

    def approve_draft(self, name: str) -> dict[str, Any]:
        slug = _slugify(name)
        src = self.drafts_dir / slug / "SKILL.md"
        if not src.is_file():
            raise FileNotFoundError(f"Draft skill {slug!r} not found.")
        dst_dir = self.user_dir / slug
        dst_dir.mkdir(parents=True, exist_ok=True)
        (dst_dir / "SKILL.md").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        src.unlink()
        try:
            src.parent.rmdir()
        except OSError:
            pass
        return self.view_skill(slug)

    def set_flag(self, name: str, *, pinned: bool | None = None, archived: bool | None = None) -> dict[str, Any]:
        info = self.view_skill(name)
        meta = self._load_meta()
        row = meta.setdefault(info["name"], {})
        if pinned is not None:
            row["pinned"] = bool(pinned)
        if archived is not None:
            row["archived"] = bool(archived)
        self._save_meta(meta)
        return self.view_skill(info["name"])

    def index_for_prompt(self, max_skills: int = 24) -> list[dict[str, str]]:
        """Compact progressive-disclosure index (name + description only)."""
        skills = self.list_skills(status="published")[:max_skills]
        return [{"name": s["name"], "description": s["description"][:160]} for s in skills]


hermes_skill_engine = HermesSkillEngine()
