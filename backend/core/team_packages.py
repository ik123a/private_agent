"""Curated Team Packages loader & idempotent installer built atop BotMRR v2 playbooks."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.core.maus_bot import MausBotStore, maus_store
from backend.core.paths import PROJECT_ROOT

PACKAGES_DIR = PROJECT_ROOT / "backend" / "bots" / "packages"


def list_team_packages(
    packages_dir: Path | None = None,
    *,
    store: MausBotStore | None = None,
) -> list[dict[str, Any]]:
    root = Path(packages_dir) if packages_dir else PACKAGES_DIR
    st = store or maus_store
    existing_slugs = {b["slug"].lower() for b in st.list_bots(include_hidden=True)}
    if not root.is_dir():
        return []
    packages: list[dict[str, Any]] = []
    for md in sorted(root.glob("*.md")):
        raw = md.read_text(encoding="utf-8")
        try:
            prev = st.preview_playbook_markdown(raw)
        except ValueError:
            continue
        bots = prev.get("bots") or []
        installed = bool(bots) and all(str(b.get("slug") or "").lower() in existing_slugs for b in bots)
        packages.append({
            "id": md.stem,
            "name": prev.get("name") or md.stem,
            "department": prev.get("department") or "Workspace",
            "chief": prev.get("chief") or "",
            "bot_count": len(bots),
            "routine_count": len(prev.get("routines") or []),
            "bots": bots,
            "routines": prev.get("routines") or [],
            "secrets_redacted": int(prev.get("secrets_redacted") or 0),
            "installed": installed,
            "markdown": raw,
        })
    return packages


def install_team_package(
    package_id: str,
    packages_dir: Path | None = None,
    *,
    store: MausBotStore | None = None,
) -> dict[str, Any]:
    root = Path(packages_dir) if packages_dir else PACKAGES_DIR
    st = store or maus_store
    safe_id = Path(str(package_id or "").strip()).name
    target = (root / f"{safe_id}.md").resolve()
    if target.parent != root.resolve() or not target.is_file():
        raise FileNotFoundError(f"Team package {package_id!r} not found.")
    raw = target.read_text(encoding="utf-8")
    existing_slugs = {b["slug"].lower() for b in st.list_bots(include_hidden=True)}
    preview = st.preview_playbook_markdown(raw)
    pkg_slugs = [str(b.get("slug") or "").lower() for b in (preview.get("bots") or [])]
    if pkg_slugs and all(s in existing_slugs for s in pkg_slugs):
        return {
            "package_id": safe_id,
            "already_installed": True,
            "preview": preview,
            "created_bots": [],
            "created_channel": None,
            "created_triggers": [],
        }
    res = st.import_playbook_markdown(raw)
    return {
        "package_id": safe_id,
        "already_installed": False,
        **res,
    }
