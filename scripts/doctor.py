"""Private Agent diagnostic checker (modeled on `hermes doctor`)."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@dataclass
class CheckResult:
    name: str
    status: str  # PASS | WARN | FAIL
    detail: str


def check_python(version_info=None) -> CheckResult:
    info = version_info or sys.version_info
    ver = f"{info[0]}.{info[1]}.{info[2]}"
    if tuple(info[:2]) >= (3, 10):
        return CheckResult("python_version", "PASS", f"Python {ver} ({sys.executable})")
    return CheckResult("python_version", "FAIL", f"Python 3.10+ required (found {ver})")


def check_venv(root: Path = ROOT) -> CheckResult:
    venv_py = Path(root) / ".venv" / "Scripts" / "python.exe"
    if venv_py.is_file():
        active = Path(sys.prefix).resolve() == (Path(root) / ".venv").resolve()
        note = "active" if active else "present"
        return CheckResult("virtualenv", "PASS", f".venv {note} ({venv_py})")
    if os.name != "nt" and (Path(root) / ".venv" / "bin" / "python").is_file():
        return CheckResult("virtualenv", "PASS", ".venv present (.venv/bin/python)")
    return CheckResult("virtualenv", "WARN", f".venv missing at {venv_py}; using {sys.executable}")


def _req_names(req_path: Path) -> list[str]:
    names: list[str] = []
    for raw in req_path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        match = re.match(r"^([A-Za-z0-9_.-]+)", line)
        if match:
            names.append(match.group(1))
    return names


def check_requirements(root: Path = ROOT) -> CheckResult:
    req_path = Path(root) / "requirements.txt"
    if not req_path.is_file():
        return CheckResult("requirements", "FAIL", f"Missing {req_path}")
    digest = hashlib.sha256(req_path.read_bytes()).hexdigest()[:12]
    missing: list[str] = []
    names = _req_names(req_path)
    for pkg in names:
        try:
            importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            missing.append(pkg)
    if missing:
        return CheckResult(
            "requirements",
            "FAIL",
            f"sha256={digest}; missing {len(missing)} package(s): {', '.join(missing[:8])}",
        )
    return CheckResult("requirements", "PASS", f"sha256={digest}; all {len(names)} packages installed")


def check_node(runner=subprocess.run) -> CheckResult:
    node_bin = shutil.which("node")
    if not node_bin:
        return CheckResult("node", "WARN", "node not found on PATH (needed for frontend tests and REA CLI)")
    try:
        proc = runner([node_bin, "--version"], capture_output=True, text=True, timeout=4)
        ver = (proc.stdout or proc.stderr or "").strip()
        if proc.returncode == 0 and ver:
            return CheckResult("node", "PASS", f"Node {ver} ({node_bin})")
        return CheckResult("node", "WARN", f"node exited with {proc.returncode}")
    except (OSError, subprocess.SubprocessError) as exc:
        return CheckResult("node", "WARN", f"node check error: {exc}")


def _resolve_ollama_tags_url(data_dir: Path) -> str:
    settings_path = data_dir / "settings.json"
    if settings_path.is_file():
        try:
            cfg = json.loads(settings_path.read_text(encoding="utf-8"))
            base = str(cfg.get("settingBaseOllama") or "").strip()
            if base:
                return base.rstrip("/") + "/api/tags"
        except (OSError, ValueError):
            pass
    return "http://127.0.0.1:11434/api/tags"


def check_ollama(data_dir: Path, url: str | None = None, timeout: float = 2.0) -> CheckResult:
    target = url or _resolve_ollama_tags_url(data_dir)
    try:
        with urllib.request.urlopen(target, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8", errors="replace") or "{}")
            models = body.get("models") if isinstance(body, dict) else []
            count = len(models) if isinstance(models, list) else 0
            return CheckResult("ollama", "PASS", f"Reachable at {target} ({count} installed model(s))")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return CheckResult("ollama", "WARN", f"Not reachable at {target} (local Ollama models offline)")


def check_sqlite_schemas(data_dir: Path) -> CheckResult:
    if not data_dir.exists():
        return CheckResult("sqlite_schemas", "WARN", f"Data dir does not exist yet: {data_dir}")
    expected = {
        "runs.sqlite3": ("runs", "events"),
        "hermes_sessions.sqlite3": ("session_messages_fts", "usage_events"),
        "hermes_kanban.sqlite3": ("kanban_tasks",),
        "mausbot.sqlite3": ("bots", "channels", "maus_messages", "maus_triggers"),
        "rea.sqlite3": ("rea_cases", "rea_artifacts", "rea_findings"),
    }
    checked: list[str] = []
    for filename, required_tables in expected.items():
        db_file = data_dir / filename
        if not db_file.is_file():
            continue
        try:
            conn = sqlite3.connect(db_file.resolve().as_uri() + '?mode=ro', uri=True, timeout=3)
            try:
                integrity = conn.execute("PRAGMA quick_check").fetchone()
                if not integrity or integrity[0] != "ok":
                    return CheckResult("sqlite_schemas", "FAIL", f"{filename} failed quick_check: {integrity}")
                user_ver = conn.execute("PRAGMA user_version").fetchone()[0]
                tables = {
                    r[0]
                    for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
                }
                req = list(required_tables)
                if filename == "mausbot.sqlite3" and user_ver >= 2:
                    req.extend(["contexts", "channel_members", "channel_messages"])
                missing = [t for t in req if t not in tables]
                if missing:
                    return CheckResult(
                        "sqlite_schemas",
                        "FAIL",
                        f"{filename} missing table(s): {', '.join(missing)}",
                    )
                checked.append(f"{filename}(v{user_ver})")
            finally:
                conn.close()
        except (sqlite3.Error, OSError) as exc:
            return CheckResult("sqlite_schemas", "FAIL", f"{filename} unreadable: {exc}")
    if not checked:
        return CheckResult("sqlite_schemas", "PASS", f"{data_dir} ready (no SQLite stores created yet)")
    return CheckResult("sqlite_schemas", "PASS", f"Verified {', '.join(checked)}")


def check_port(host: str = "127.0.0.1", port: int = 8002) -> CheckResult:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.4)
        if probe.connect_ex((host, port)) == 0:
            return CheckResult("port_8002", "FAIL", f"{host}:{port} already in use")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as binder:
        try:
            binder.bind((host, port))
        except OSError as exc:
            return CheckResult("port_8002", "FAIL", f"{host}:{port} unavailable ({exc})")
    return CheckResult("port_8002", "PASS", f"{host}:{port} is free")


def check_protected_storage(data_dir: Path) -> CheckResult:
    cred_file = data_dir / "credentials.dat"
    if not cred_file.exists():
        return CheckResult("protected_storage", "PASS", f"{cred_file.name} not initialized yet (ok)")
    try:
        from backend.core.credentials import CredentialStore

        records = CredentialStore(cred_file)._read()
        keys_count = len(records) if isinstance(records, dict) else 0
        return CheckResult("protected_storage", "PASS", f"DPAPI readable ({keys_count} stored secret key(s))")
    except Exception as exc:
        return CheckResult("protected_storage", "FAIL", f"{cred_file.name} unreadable: {exc}")


def run_doctor(
    root: Path = ROOT,
    data_dir: Path | None = None,
    port: int = 8002,
    ollama_url: str | None = None,
) -> tuple[int, list[CheckResult]]:
    resolved_root = Path(root).resolve()
    resolved_data = Path(data_dir).resolve() if data_dir else (resolved_root / "data")
    if data_dir is None:
        try:
            from backend.core.paths import DATA_DIR

            resolved_data = DATA_DIR
        except ImportError:
            resolved_data = Path(os.getenv("PRIVATE_AGENT_DATA_DIR", str(resolved_root / "data"))).resolve()

    results: list[CheckResult] = [
        check_python(),
        check_venv(resolved_root),
        check_requirements(resolved_root),
        check_node(),
        check_ollama(resolved_data, url=ollama_url),
        check_sqlite_schemas(resolved_data),
        check_port("127.0.0.1", port),
        check_protected_storage(resolved_data),
    ]
    failed = any(r.status == "FAIL" for r in results)
    return (1 if failed else 0), results


def format_table(results: Iterable[CheckResult]) -> str:
    rows = list(results)
    w_name = max(len("Check"), *(len(r.name) for r in rows))
    w_stat = 6
    lines = [
        f"{'Check':<{w_name}}  {'Status':<{w_stat}}  Detail",
        f"{'-' * w_name}  {'-' * w_stat}  {'-' * 40}",
    ]
    for r in rows:
        lines.append(f"{r.name:<{w_name}}  {r.status:<{w_stat}}  {r.detail}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Private Agent environment doctor")
    parser.add_argument("--doctor", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--port", type=int, default=8002, help="Expected server port (default: 8002)")
    args = parser.parse_args(argv)

    code, results = run_doctor(port=args.port)
    if args.json:
        print(json.dumps({"ok": code == 0, "checks": [asdict(r) for r in results]}, indent=2))
    else:
        print(format_table(results))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
