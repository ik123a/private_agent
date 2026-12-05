#!/usr/bin/env python3
"""Import memories, identity instructions, and skills from Claude Code, Codex, Cursor, Hermes, or OpenClaw."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Literal

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.hermes_memory import CuratedMemoryStore, curated_memory_store, scan_memory_content
from backend.core.hermes_runtime import load_soul_md, save_soul_md
from backend.core.hermes_skills import HermesSkillEngine, _parse_skill_md, _slugify, hermes_skill_engine

ImportSource = Literal["claude-code", "codex", "cursor", "hermes", "openclaw"]

_SECRET_LINE = re.compile(
    r"(?:API_KEY|SECRET|TOKEN|PASSWORD|sk-[A-Za-z0-9]{16,}|nvapi-[A-Za-z0-9\-_]{16,})",
    re.I,
)


def default_source_dir(source: ImportSource) -> Path:
    home = Path.home()
    mapping = {
        "claude-code": home / ".claude",
        "codex": home / ".codex",
        "cursor": home / ".cursor",
        "hermes": home / ".hermes",
        "openclaw": home / ".openclaw",
    }
    return mapping[source]


def _scrub_secret_lines(text: str) -> str:
    kept = []
    for line in str(text or "").splitlines():
        if _SECRET_LINE.search(line) and ("=" in line or ":" in line):
            continue
        kept.append(line)
    return "\n".join(kept).strip()


def _collect_memory_bullets(raw: str, max_items: int = 25) -> list[str]:
    clean = _scrub_secret_lines(raw)
    items: list[str] = []
    for block in clean.split("\n§\n"):
        for line in block.splitlines():
            s = line.strip().lstrip("-* ").strip()
            if len(s) < 6 or s.startswith("#"):
                continue
            if scan_memory_content(s):
                continue
            items.append(s[:400])
            if len(items) >= max_items:
                return items
    return items


def build_import_plan(
    source: ImportSource,
    source_dir: Path | None = None,
    *,
    memory_store: CuratedMemoryStore | None = None,
    skill_engine: HermesSkillEngine | None = None,
) -> dict[str, Any]:
    """Scan an external agent config directory and return a non-destructive diff plan."""
    src = Path(source_dir) if source_dir else default_source_dir(source)
    mem_store = memory_store or curated_memory_store
    sk_engine = skill_engine or hermes_skill_engine

    existing_mem = set(mem_store.read_entries("memory"))
    existing_usr = set(mem_store.read_entries("user"))
    existing_skills = {s["name"].lower() for s in sk_engine.list_skills(status="all")}

    memory_entries: list[str] = []
    user_entries: list[str] = []
    soul_updates: list[str] = []
    skills_to_import: list[dict[str, Any]] = []
    skipped_files: list[dict[str, str]] = []

    if not src.exists() or not src.is_dir():
        return {
            "source": source,
            "source_dir": str(src),
            "exists": False,
            "memory_additions": [],
            "user_additions": [],
            "soul_addition": "",
            "skills": [],
            "skipped": [{"path": str(src), "reason": "Source directory does not exist."}],
        }

    # 1. Instruction & memory files per agent tool layout
    inst_candidates = {
        "claude-code": ["CLAUDE.md", "MEMORY.md", "memory/MEMORY.md"],
        "codex": ["AGENTS.md", "instructions.md", "MEMORY.md"],
        "cursor": [".cursorrules", "rules.md", "AGENTS.md"],
        "hermes": ["SOUL.md", "MEMORY.md", "memories/MEMORY.md", "memories/USER.md", "USER.md"],
        "openclaw": ["SOUL.md", "MEMORY.md", "USER.md", "AGENTS.md"],
    }[source]

    for rel in inst_candidates:
        fp = src / rel
        if not fp.is_file() or fp.is_symlink():
            continue
        raw = _scrub_secret_lines(fp.read_text(encoding="utf-8", errors="replace"))
        if not raw:
            continue
        if scan_memory_content(raw):
            skipped_files.append({"path": str(fp), "reason": "Blocked by safety scanner."})
            continue
        name_low = fp.name.lower()
        if name_low == "user.md":
            for b in _collect_memory_bullets(raw):
                if b not in existing_usr and b not in user_entries:
                    user_entries.append(b)
        elif name_low == "soul.md":
            soul_updates.append(raw[:2000])
        elif name_low == "memory.md":
            for b in _collect_memory_bullets(raw):
                if b not in existing_mem and b not in memory_entries:
                    memory_entries.append(b)
        else:
            # CLAUDE.md / AGENTS.md / .cursorrules -> distill durable instructions as memory notes
            for b in _collect_memory_bullets(raw, max_items=15):
                tagged = f"[{source}:{fp.name}] {b}"
                if tagged not in existing_mem and tagged not in memory_entries:
                    memory_entries.append(tagged)

    # 2. Skills / commands / .mdc rule files
    skill_roots = [src / "skills", src / "commands", src / "rules"]
    for sroot in skill_roots:
        if not sroot.is_dir() or sroot.is_symlink():
            continue
        for md_file in sorted(sroot.rglob("*.md")) + sorted(sroot.rglob("*.mdc")):
            if md_file.is_symlink():
                continue
            raw = _scrub_secret_lines(md_file.read_text(encoding="utf-8", errors="replace"))
            if not raw or scan_memory_content(raw):
                skipped_files.append({"path": str(md_file), "reason": "Empty or blocked by safety scanner."})
                continue
            if md_file.name == "SKILL.md":
                parsed = _parse_skill_md(md_file)
                slug = _slugify(parsed["name"] or md_file.parent.name)
                desc = parsed["description"] or f"Imported from {source}"
                how = parsed["body"] or raw
                tags = parsed["tags"] or [source, "imported"]
            else:
                slug = _slugify(f"{source}-{md_file.stem}")
                desc = f"Imported {md_file.name} from {source}"
                how = raw[:12000]
                tags = [source, "imported"]
            if slug.lower() in existing_skills or any(s["name"] == slug for s in skills_to_import):
                skipped_files.append({"path": str(md_file), "reason": f"Skill '{slug}' already exists."})
                continue
            skills_to_import.append({
                "name": slug,
                "description": desc[:300],
                "how": how[:16000],
                "when_to_use": f"Imported {source} workflow from {md_file.name}",
                "tags": tags,
                "source_file": str(md_file),
            })

    soul_addition = "\n\n".join(soul_updates).strip()
    return {
        "source": source,
        "source_dir": str(src),
        "exists": True,
        "memory_additions": memory_entries,
        "user_additions": user_entries,
        "soul_addition": soul_addition,
        "skills": skills_to_import,
        "skipped": skipped_files,
    }


def apply_import_plan(
    plan: dict[str, Any],
    *,
    memory_store: CuratedMemoryStore | None = None,
    skill_engine: HermesSkillEngine | None = None,
    soul_data_dir: Path | None = None,
) -> dict[str, Any]:
    """Apply a validated import plan without overwriting existing memory entries or existing skills."""
    mem_store = memory_store or curated_memory_store
    sk_engine = skill_engine or hermes_skill_engine

    added_mem: list[str] = []
    added_usr: list[str] = []
    imported_skills: list[str] = []
    errors: list[str] = []

    for entry in plan.get("memory_additions") or []:
        res = mem_store.add("memory", entry)
        if res.get("success") and not res.get("deduplicated"):
            added_mem.append(entry)
        elif not res.get("success"):
            errors.append(f"memory: {res.get('error')}")

    for entry in plan.get("user_additions") or []:
        res = mem_store.add("user", entry)
        if res.get("success") and not res.get("deduplicated"):
            added_usr.append(entry)
        elif not res.get("success"):
            errors.append(f"user: {res.get('error')}")

    if plan.get("soul_addition"):
        current_soul = load_soul_md(soul_data_dir)
        addition = str(plan["soul_addition"]).strip()
        if addition and addition not in current_soul:
            merged = f"{current_soul.strip()}\n\n<!-- Imported from {plan.get('source')} -->\n{addition}"[:8000]
            save_soul_md(merged, soul_data_dir)

    for sk in plan.get("skills") or []:
        try:
            created = sk_engine.create_skill(
                name=sk["name"],
                description=sk.get("description") or f"Imported from {plan.get('source')}",
                when_to_use=sk.get("when_to_use") or "",
                how=sk.get("how") or "",
                tags=sk.get("tags") or ["imported"],
                category="imported",
                draft=True,
            )
            imported_skills.append(created["name"])
        except Exception as exc:
            errors.append(f"skill {sk.get('name')}: {exc}")

    return {
        "source": plan.get("source"),
        "added_memory": len(added_mem),
        "added_user": len(added_usr),
        "imported_skills": imported_skills,
        "soul_updated": bool(plan.get("soul_addition")),
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import config from Claude Code, Codex, Cursor, Hermes, or OpenClaw.")
    parser.add_argument("--from", dest="source", required=True, choices=["claude-code", "codex", "cursor", "hermes", "openclaw"])
    parser.add_argument("--source", dest="source_dir", default="", help="Override source directory path")
    parser.add_argument("--dry-run", action="store_true", help="Show planned changes without writing")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    src_path = Path(args.source_dir).expanduser() if args.source_dir else None
    plan = build_import_plan(args.source, src_path)
    if args.dry_run:
        if args.json:
            print(json.dumps(plan, indent=2))
        else:
            print(f"Dry run for {plan['source']} ({plan['source_dir']}, exists={plan['exists']}):")
            print(f"  MEMORY additions : {len(plan['memory_additions'])}")
            print(f"  USER additions   : {len(plan['user_additions'])}")
            print(f"  SOUL update      : {bool(plan['soul_addition'])}")
            print(f"  Draft skills     : {[s['name'] for s in plan['skills']]}")
            print(f"  Skipped          : {len(plan['skipped'])}")
        return 0 if plan["exists"] else 1

    result = apply_import_plan(plan)
    if args.json:
        print(json.dumps({"plan": plan, "result": result}, indent=2))
    else:
        print(
            f"Imported from {result['source']}: "
            f"+{result['added_memory']} MEMORY, +{result['added_user']} USER, "
            f"{len(result['imported_skills'])} draft skill(s), soul_updated={result['soul_updated']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
