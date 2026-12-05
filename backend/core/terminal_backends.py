"""Multi-backend terminal execution for Private Agent (Windows PowerShell default, Docker, WSL2, SSH)."""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Literal

from backend.core.credentials import SECRET_FIELDS, load_settings
from backend.core.paths import workspace_root

TerminalBackendKind = Literal["powershell", "local", "docker", "wsl", "ssh"]

_SCRUB_ENV_KEYS = {
    "PRIVATE_AGENT_API_TOKEN",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "NVIDIA_API_KEY",
    "TOGETHER_API_KEY",
    "CUSTOM_LLM_API_KEY",
    "GOOGLE_API_KEY",
    "ELEVENLABS_API_KEY",
    "PRIVATE_AGENT_RPC_TOKEN",
    *SECRET_FIELDS,
}


def _sanitized_env() -> dict[str, str]:
    env = dict(os.environ)
    for k in list(env.keys()):
        if k in _SCRUB_ENV_KEYS or any(marker in k.upper() for marker in ("API_KEY", "SECRET", "TOKEN", "PASSWORD")):
            env.pop(k, None)
    return env


def _to_wsl_path(win_path: Path) -> str:
    resolved = str(win_path.resolve())
    m = re.match(r"^([A-Za-z]):[\\/](.*)$", resolved)
    if not m:
        return resolved.replace("\\", "/")
    drive = m.group(1).lower()
    rest = m.group(2).replace("\\", "/")
    return f"/mnt/{drive}/{rest}"


def list_terminal_backends() -> list[dict[str, Any]]:
    """Report supported terminal backends honestly based on host tool presence & settings."""
    settings = load_settings()
    pwsh = shutil.which("pwsh") or shutil.which("powershell.exe") or shutil.which("powershell")
    docker = shutil.which("docker")
    wsl = shutil.which("wsl.exe") or shutil.which("wsl")
    ssh = shutil.which("ssh")
    ssh_host = str(settings.get("settingSshHost") or "").strip()
    docker_image = str(settings.get("settingDockerImage") or "python:3.11-slim").strip()
    return [
        {
            "id": "powershell",
            "name": "Windows PowerShell",
            "available": bool(pwsh or os.name == "nt"),
            "default": True,
            "binary": pwsh or "powershell.exe",
            "detail": "Primary native Windows shell (requires exact-action approval per run action).",
        },
        {
            "id": "docker",
            "name": "Docker Container",
            "available": bool(docker),
            "default": False,
            "binary": docker or "",
            "detail": f"Optional container sandbox ({docker_image})." if docker else "Docker CLI not found on PATH.",
        },
        {
            "id": "wsl",
            "name": "WSL2 Linux",
            "available": bool(wsl),
            "default": False,
            "binary": wsl or "",
            "detail": "Optional Windows Subsystem for Linux shell." if wsl else "wsl.exe not found on PATH.",
        },
        {
            "id": "ssh",
            "name": "Remote SSH Host",
            "available": bool(ssh and ssh_host),
            "default": False,
            "binary": ssh or "",
            "detail": f"Configured host: {ssh_host}" if (ssh and ssh_host) else "Optional SSH backend (configure settingSshHost & key).",
        },
    ]


async def execute_terminal_command(
    command: str,
    *,
    backend: TerminalBackendKind = "powershell",
    cwd: Path | str | None = None,
    timeout_seconds: int = 20,
    docker_image: str | None = None,
    ssh_host: str | None = None,
) -> dict[str, Any]:
    """Execute one approved shell command under the chosen terminal backend with bounded output."""
    cmd_text = str(command or "").strip()
    if not cmd_text:
        raise ValueError("Command cannot be empty.")
    work_dir = Path(cwd).resolve() if cwd else workspace_root()
    if not work_dir.exists() or not work_dir.is_dir():
        raise FileNotFoundError(f"Working directory does not exist: {work_dir}")
    timeout = max(2, min(60, int(timeout_seconds)))
    kind = "powershell" if backend in ("local", "powershell", "") else str(backend).lower()

    argv: list[str]
    run_cwd: str | None = str(work_dir)
    if kind == "powershell":
        exe = shutil.which("powershell.exe") or shutil.which("pwsh") or shutil.which("powershell")
        if not exe:
            raise RuntimeError("PowerShell executable not available on host.")
        argv = [exe, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", cmd_text]
    elif kind == "docker":
        docker = shutil.which("docker")
        if not docker:
            raise RuntimeError("Docker CLI is not installed on host.")
        settings = load_settings()
        image = str(docker_image or settings.get("settingDockerImage") or "python:3.11-slim").strip()
        argv = [
            docker, "run", "--rm",
            "-v", f"{work_dir}:/workspace",
            "-w", "/workspace",
            image,
            "sh", "-lc", cmd_text,
        ]
    elif kind == "wsl":
        wsl = shutil.which("wsl.exe") or shutil.which("wsl")
        if not wsl:
            raise RuntimeError("WSL2 executable (wsl.exe) is not available on host.")
        wsl_dir = _to_wsl_path(work_dir)
        argv = [wsl, "--cd", wsl_dir, "--", "sh", "-lc", cmd_text]
    elif kind == "ssh":
        ssh = shutil.which("ssh")
        settings = load_settings()
        host = str(ssh_host or settings.get("settingSshHost") or "").strip()
        if not ssh or not host:
            raise RuntimeError("SSH backend requires ssh CLI and configured settingSshHost.")
        argv = [ssh, "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", host, cmd_text]
        run_cwd = None
    else:
        raise ValueError(f"Unsupported terminal backend: {backend}")

    t0 = time.monotonic()
    proc = await asyncio.create_subprocess_exec(
        *argv,
        cwd=run_cwd,
        env=_sanitized_env(),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except BaseException:
        if proc.returncode is None:
            proc.kill()
        await proc.wait()
        raise

    return {
        "backend": kind,
        "cwd": str(work_dir),
        "returncode": int(proc.returncode or 0),
        "stdout": stdout_b.decode("utf-8", "replace")[:12000],
        "stderr": stderr_b.decode("utf-8", "replace")[:6000],
        "duration_ms": int((time.monotonic() - t0) * 1000),
        "verified": True,
    }
