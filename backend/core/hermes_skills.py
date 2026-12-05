"""Hermes-style progressive-disclosure Skills Engine + Curator metadata."""
from __future__ import annotations

import difflib
import json
import re
import time
from pathlib import Path
from typing import Any

import yaml

from backend.core.paths import DATA_DIR, PLUGINS_DIR, PROJECT_ROOT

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
        self.workspace_skills_dir = PROJECT_ROOT / "skills"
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
            (self.workspace_skills_dir, "workspace", "published"),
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
        src_path = Path(info["path"])
        raw = src_path.read_text(encoding="utf-8")
        if old_text not in raw:
            raise ValueError(f"Text {old_text!r} not found in skill {name!r}.")
        updated = raw.replace(old_text, new_text, 1)
        if info.get("origin") in {"bundled", "workspace"}:
            dst_dir = self.user_dir / info["name"]
            dst_dir.mkdir(parents=True, exist_ok=True)
            dst_path = dst_dir / "SKILL.md"
        else:
            dst_path = src_path
        dst_path.write_text(updated, encoding="utf-8")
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

    @staticmethod
    def unified_diff(old_text: str, new_text: str, filename: str = "SKILL.md") -> str:
        lines = difflib.unified_diff(
            (old_text or "").splitlines(keepends=True),
            (new_text or "").splitlines(keepends=True),
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
        )
        return "".join(lines)

    def propose_skill_from_run(
        self,
        run: dict[str, Any],
        *,
        sessions_index=None,
        min_tool_calls: int = 8,
        min_distinct_tools: int = 3,
    ) -> dict[str, Any] | None:
        """Draft a reusable SKILL.md when a durable run meets complexity thresholds."""
        observations = list(run.get("observations") or [])
        tool_names = [str(o.get("tool") or "").strip() for o in observations if o.get("tool")]
        distinct_tools = sorted(set(tool_names))
        total_calls = max(int(run.get("tool_calls") or 0), len(observations))
        if total_calls < min_tool_calls and len(distinct_tools) < min_distinct_tools:
            return None

        goal_words = re.findall(r"[a-z0-9]+", str(run.get("goal") or "").lower())[:5]
        raw_slug = "-".join(goal_words) or f"workflow-{str(run.get('id') or 'run')[:6]}"
        slug = _slugify(f"{raw_slug}-{str(run.get('id') or '')[:4]}".strip("-"))
        steps = [f"1. Call `{o.get('tool')}`" for o in observations[:12] if o.get("tool")]
        how = (
            f"Captured from durable run `{run.get('id', '')[:8]}` "
            f"({total_calls} tool calls across {len(distinct_tools)} tools: {', '.join(distinct_tools)}).\n\n"
            + ("\n".join(steps) if steps else "- Review workspace state and verify outputs before completion.")
        )
        draft = self.create_skill(
            name=slug,
            description=f"Reusable procedure learned from run: {str(run.get('goal') or '')[:120]}",
            when_to_use=f"Tasks similar to: {str(run.get('goal') or '')[:140]}",
            how=how,
            tags=["auto-learned", *distinct_tools[:4]],
            category="learned",
            draft=True,
        )
        diff_md = self.unified_diff("", draft["content"], f"skills/{slug}/SKILL.md")
        if sessions_index is None:
            from backend.core.hermes_sessions import session_search_index
            sessions_index = session_search_index
        return sessions_index.create_skill_proposal(
            skill_name=slug,
            kind="draft",
            run_id=str(run.get("id") or ""),
            reason=f"Complex workflow detected ({total_calls} tool calls, {len(distinct_tools)} distinct tools).",
            old_text="",
            new_text=draft["content"],
            diff_md=diff_md,
            draft_md=draft["content"],
        )

    def propose_skill_patch_from_failure(
        self,
        skill_name: str,
        error_text: str,
        *,
        run_id: str = "",
        sessions_index=None,
    ) -> dict[str, Any] | None:
        """Propose a self-improvement SKILL.md guardrail diff when an active skill hits tool errors."""
        try:
            info = self.view_skill(skill_name)
        except FileNotFoundError:
            return None
        raw = info["content"]
        note = f"- Failure seen in run `{run_id[:8]}`: {str(error_text).strip()[:240]}"
        if note in raw:
            return None
        lines = [ln for ln in raw.splitlines() if ln.strip()]
        anchor = lines[-1] if lines else raw.strip()
        if "## Troubleshooting" in raw:
            replacement = f"{anchor}\n{note}"
        else:
            replacement = f"{anchor}\n\n## Troubleshooting & Guardrails\n{note}"
        updated = raw.replace(anchor, replacement, 1) if anchor else f"{raw}\n\n{replacement}\n"
        diff_md = self.unified_diff(raw, updated, f"skills/{info['name']}/SKILL.md")
        if sessions_index is None:
            from backend.core.hermes_sessions import session_search_index
            sessions_index = session_search_index
        return sessions_index.create_skill_proposal(
            skill_name=info["name"],
            kind="patch",
            run_id=run_id,
            reason=f"Tool error during active skill '{info['name']}': {str(error_text)[:180]}",
            old_text=anchor,
            new_text=replacement,
            diff_md=diff_md,
            draft_md="",
        )

    def apply_skill_proposal(
        self,
        proposal_id: str,
        *,
        approve: bool,
        sessions_index=None,
    ) -> dict[str, Any]:
        if sessions_index is None:
            from backend.core.hermes_sessions import session_search_index
            sessions_index = session_search_index
        prop = sessions_index.get_skill_proposal(proposal_id)
        if not prop:
            raise FileNotFoundError("Skill proposal not found.")
        if prop["status"] != "pending":
            return {"proposal": prop, "already_resolved": True}
        if not approve:
            resolved = sessions_index.resolve_skill_proposal(proposal_id, "rejected")
            return {"proposal": resolved, "approved": False}
        if prop["kind"] == "patch":
            skill = self.patch_skill(prop["skill_name"], prop["old_text"], prop["new_text"])
        else:
            try:
                skill = self.approve_draft(prop["skill_name"])
            except FileNotFoundError:
                skill = self.create_skill(
                    name=prop["skill_name"],
                    description=prop["reason"] or prop["skill_name"],
                    how=prop["draft_md"] or prop["new_text"],
                    draft=False,
                )
        resolved = sessions_index.resolve_skill_proposal(proposal_id, "approved")
        return {"proposal": resolved, "skill": skill, "approved": True}


hermes_skill_engine = HermesSkillEngine()
