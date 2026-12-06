"""Startup preflight checks for Start_Agent.bat (Python, venv, port 8002, Ollama)."""
from __future__ import annotations

import json
import os
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_python_version(version_info=None) -> tuple[bool, str]:
    info = version_info or sys.version_info
    if tuple(info[:2]) >= (3, 10):
        return True, ""
    return False, f"FAIL: Python 3.10+ required (found {info[0]}.{info[1]})."


def check_venv_present(root: Path = ROOT) -> tuple[bool, str]:
    venv_python = Path(root) / ".venv" / "Scripts" / "python.exe"
    if venv_python.is_file():
        return True, ""
    return False, f"FAIL: Virtual environment missing ({venv_python}). Run: python -m venv .venv"


def check_port_free(host: str = "127.0.0.1", port: int = 8002) -> tuple[bool, str]:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        if probe.connect_ex((host, port)) == 0:
            return False, f"FAIL: Port {port} is already in use on {host}."
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as binder:
        try:
            binder.bind((host, port))
        except OSError:
            return False, f"FAIL: Port {port} is unavailable on {host}."
    return True, ""


def _settings(root: Path) -> dict:
    directory = os.getenv("PRIVATE_AGENT_DATA_DIR") if root == ROOT else None
    settings_path = (Path(directory) if directory else root / "data") / "settings.json"
    try:
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _ollama_url(settings: dict) -> str:
    base = str(settings.get("settingBaseOllama") or "http://127.0.0.1:11434").strip()
    return (base or "http://127.0.0.1:11434").rstrip("/") + "/api/tags"


def check_ollama_reachable(url: str | None = None, timeout: float = 2.0) -> tuple[bool, str]:
    target = url or _ollama_url(_settings(ROOT))
    try:
        with urllib.request.urlopen(target, timeout=timeout) as resp:
            if resp.status == 200:
                return True, ""
            return False, f"FAIL: Ollama returned HTTP {resp.status} at {target}."
    except (urllib.error.URLError, TimeoutError, OSError):
        return False, f"FAIL: Ollama is not reachable at {target} (local models unavailable)."


def run_preflight(root: Path = ROOT, port: int = 8002, ollama_url: str | None = None) -> tuple[int, list[str]]:
    failures: list[str] = []
    fatal = False

    ok_venv, msg_venv = check_venv_present(root)
    if not ok_venv:
        failures.append(msg_venv)
        fatal = True

    ok_py, msg_py = check_python_version()
    if not ok_py:
        failures.append(msg_py)
        fatal = True

    ok_port, msg_port = check_port_free("127.0.0.1", port)
    if not ok_port:
        failures.append(msg_port)
        fatal = True

    settings = _settings(Path(root))
    if settings.get("settingRoutingPolicy") != "nvidia_only":
        ok_ollama, msg_ollama = check_ollama_reachable(ollama_url or _ollama_url(settings))
        if not ok_ollama:
            failures.append(msg_ollama)

    return (1 if fatal else 0), failures


def main() -> int:
    code, failures = run_preflight()
    for line in failures:
        print(line, flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
