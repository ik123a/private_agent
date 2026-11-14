#!/usr/bin/env python3
"""Read-only, offline skill inventory. Never import or execute plugin code."""
import argparse
import ast
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re

import yaml


ROOT = Path(__file__).resolve().parents[1]
EXECUTABLE_SUFFIXES = {".py", ".js", ".ts", ".sh", ".bat", ".ps1", ".exe"}
MANIFEST_NAMES = {"pyproject.toml", "package.json", "setup.py", "setup.cfg",
                  "environment.yml", "environment.yaml", "Pipfile", "uv.lock",
                  "poetry.lock", "package-lock.json"}
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}
CREDENTIAL = re.compile(
    r"\b(?:[A-Z][A-Z0-9_]*(?:API_KEY|TOKEN|SECRET|PASSWORD)|API_KEY|TOKEN|SECRET|PASSWORD)\b"
    r"|\b(?:api[_-]?key|access[_-]?token|password|credential)s?\b", re.I)
LIMITATIONS = [
    "Static-only inventory, not full validation, security certification or runtime readiness.",
    "No plugin execution/import, dependency installation, network calls or credential validation.",
    "Never reads .env or .env.*; skips hidden files/directories, symlinks and dependency caches.",
    "Credential indicators are lexical matches; only file and line numbers are emitted, never values.",
    "Local Markdown links and explicit scripts/references/docs/lib/assets paths are heuristic; templates and host paths need manual review.",
    "Python scripts are parsed with ast only; other executable types are inventoried without syntax validation.",
    "Manifests are inventoried and hashed, not resolved; imported modules need not be installable packages.",
    "Snapshot includes local dirty skill content; no plugin or user data is modified.",
]


class UniqueSafeLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, (str, int, float, bool)) or key in mapping:
            raise ValueError("duplicate or unsupported YAML key")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueSafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def files_under(root):
    """Enumerate direct filesystem contents independently of gitignore."""
    if root.is_symlink() or not root.is_dir():
        return
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS
                         and not d.startswith(".")
                         and not (Path(directory) / d).is_symlink())
        for name in sorted(files):
            path = Path(directory) / name
            if not name.startswith(".") and not path.is_symlink():
                yield path


def frontmatter(text):
    lines = text.splitlines()
    issues = []
    metadata = {}
    if not lines or lines[0].strip() != "---":
        return metadata, ["missing YAML frontmatter"]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
        metadata = yaml.load("\n".join(lines[1:end]), Loader=UniqueSafeLoader)
        if not isinstance(metadata, dict):
            raise ValueError("frontmatter is not a mapping")
    except (StopIteration, yaml.YAMLError, ValueError, TypeError, RecursionError):
        return {}, ["invalid, unsafe, duplicate-key or unterminated YAML frontmatter"]
    for key in ("name", "description"):
        if not isinstance(metadata.get(key), str) or not metadata[key].strip():
            issues.append("missing or non-string " + key)
    return metadata, issues


def references(text, skill_dir, root):
    candidates = set(re.findall(r"\[[^\]]*\]\(([^\s)]+)(?:\s+[^)]*)?\)", text))
    candidates.update(re.findall(
        r"(?<![\w/])(?:scripts|references|docs|lib|assets)/[\w./{}<>$-]+", text))
    result = []
    for ref in sorted(candidates):
        ref = ref.strip("<>")
        if re.match(r"^[a-z][a-z0-9+.-]*://", ref, re.I) or ref.startswith("#"):
            continue
        local = ref.split("#", 1)[0].split("?", 1)[0]
        path = skill_dir / local
        if any(char in local for char in "{}<>$~*"):
            status = "template-or-host-path"
        elif Path(local).is_absolute() or re.match(r"^[A-Za-z]:", local):
            status = "host-path"
        else:
            try:
                path.resolve().relative_to(root)
                # Never follow a link to test a referenced path.
                if path.is_symlink() or any(p.is_symlink() for p in path.parents):
                    status = "symlink-not-followed"
                else:
                    status = "exists" if path.exists() else "missing"
            except ValueError:
                status = "outside-project"
        result.append({"reference": ref, "status": status})
    return result


def audit_skills(root=ROOT):
    root = Path(root).resolve()
    files = list(files_under(root / "plugins"))
    skills = sorted((p for p in files if p.name == "SKILL.md"),
                    key=lambda p: p.relative_to(root).as_posix())
    owners = {p.parent: p for p in skills}
    owned = defaultdict(list)
    unowned = []
    for path in files:
        owner = next((owners[p] for p in path.parents if p in owners), None)
        if owner:
            owned[owner].append(path)
        else:
            unowned.append(path.relative_to(root).as_posix())
    rows = []
    names, hashes = defaultdict(list), defaultdict(list)
    for skill in skills:
        relative = skill.relative_to(root).as_posix()
        row = {"path": relative, "status": "static-only", "issues": [],
               "executables": [], "dependency_manifests": [],
               "credential_indicators": [], "path_references": []}
        try:
            raw = skill.read_bytes()
            text = raw.decode("utf-8-sig")
        except (OSError, UnicodeError):
            row["issues"].append("SKILL.md unreadable or not UTF-8")
            row["kind"] = "unreadable"
            rows.append(row)
            continue
        metadata, issues = frontmatter(text)
        row["issues"].extend(issues)
        row["name"] = metadata.get("name") if isinstance(metadata.get("name"), str) else None
        row["sha256"] = hashlib.sha256(raw).hexdigest()
        hashes[row["sha256"]].append(relative)
        if row["name"]:
            names[row["name"].casefold()].append(relative)
        row["path_references"] = references(text, skill.parent, root)
        for path in owned[skill]:
            rel = path.relative_to(root).as_posix()
            executable = path.suffix.lower() in EXECUTABLE_SUFFIXES
            manifest = path.name in MANIFEST_NAMES or (
                path.name.startswith("requirements") and path.suffix == ".txt")
            if not (executable or manifest or path == skill):
                continue
            entry = {"path": rel}
            try:
                raw = path.read_bytes()
                entry["sha256"] = hashlib.sha256(raw).hexdigest()
                source = raw.decode("utf-8-sig") if path.suffix != ".exe" else ""
                hits = [i for i, line in enumerate(source.splitlines(), 1) if CREDENTIAL.search(line)]
                if hits:
                    row["credential_indicators"].append({"path": rel, "lines": hits})
                if executable:
                    entry["syntax"] = "not-checked"
                    if path.suffix == ".py":
                        try:
                            tree = ast.parse(source)
                            entry["syntax"] = "parsed-not-executed"
                            imports = set()
                            for node in ast.walk(tree):
                                if isinstance(node, ast.Import):
                                    imports.update(alias.name.split(".")[0] for alias in node.names)
                                elif isinstance(node, ast.ImportFrom) and node.module:
                                    imports.add(node.module.split(".")[0])
                            entry["imports"] = sorted(imports)
                        except (SyntaxError, ValueError, RecursionError):
                            entry["syntax"] = "invalid"
                            row["issues"].append("Python syntax check failed: " + rel)
            except (OSError, UnicodeError):
                entry["read_status"] = "unreadable-or-non-text"
                row["issues"].append("could not statically read: " + rel)
            if executable:
                row["executables"].append(entry)
            if manifest:
                row["dependency_manifests"].append(entry)
        row["kind"] = "instruction-with-executables" if row["executables"] else "instruction-only"
        rows.append(row)
    return {"schema_version": 1, "status": "static-only", "scope": "plugins/**/SKILL.md",
            "limitations": LIMITATIONS, "skill_count": len(rows), "skills": rows,
            "duplicate_names": {k: v for k, v in sorted(names.items()) if len(v) > 1},
            "duplicate_content": {k: v for k, v in sorted(hashes.items()) if len(v) > 1},
            "unowned_files": unowned}


def markdown(report):
    lines = ["# Skills Audit", "", "Status: **static-only**", "",
             "Skills inventoried: " + str(report["skill_count"]), "", "## Limitations", ""]
    lines += ["- " + item for item in report["limitations"]]
    lines += ["", "## Duplicates", "", "```json",
              json.dumps({k: report[k] for k in ("duplicate_names", "duplicate_content")}, indent=2),
              "```", "", "## Individual Skills", ""]
    for row in report["skills"]:
        lines += ["### " + row["path"], "", "- Kind: " + row["kind"],
                  "- Frontmatter/issues: " + ("; ".join(row["issues"]) or "no static issues recorded"),
                  "- Executable files: " + str(len(row["executables"])),
                  "- Dependency manifests: " + (", ".join(p["path"] for p in row["dependency_manifests"]) or "none local"),
                  "- Credential indicator files: " + str(len(row["credential_indicators"]))]
        unresolved = [r for r in row["path_references"] if r["status"] != "exists"]
        lines += ["- Reference review: " + ("; ".join(r["reference"] + " (" + r["status"] + ")"
                                                   for r in unresolved) or "no unresolved candidates"), ""]
    lines += ["Machine-readable JSON contains per-file hashes, imports, reference results and indicator line numbers.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    report = audit_skills(args.root)
    destination = args.output_dir or args.root / "docs/architecture"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "SKILLS_AUDIT.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    (destination / "SKILLS_AUDIT.md").write_text(markdown(report), encoding="utf-8")
    print("Static-only skill inventory: {} skills".format(report["skill_count"]))


if __name__ == "__main__":
    main()
