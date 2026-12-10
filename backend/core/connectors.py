"""Connected Apps & Gateway Connector registry backed by DPAPI write-only CredentialStore."""
from __future__ import annotations

import asyncio
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from backend.core.credentials import CredentialStore, load_settings

CONNECTOR_CATALOG: list[dict[str, Any]] = [
    {
        "id": "github",
        "name": "GitHub",
        "category": "Developer",
        "secret_field": "githubToken",
        "env_var": "GITHUB_TOKEN",
        "description": "Scoped repository & PR context connector for bots.",
    },
    {
        "id": "slack",
        "name": "Slack Gateway",
        "category": "Messaging",
        "secret_field": "slackSigningSecret",
        "env_var": "SLACK_SIGNING_SECRET",
        "description": "Signed Slack Events API webhook bridge (/webhook/slack).",
    },
    {
        "id": "discord",
        "name": "Discord Gateway",
        "category": "Messaging",
        "secret_field": "discordBotToken",
        "env_var": "DISCORD_GATEWAY_SECRET",
        "description": "Authenticated Discord webhook bridge (/webhook/discord).",
    },
    {
        "id": "linear",
        "name": "Linear",
        "category": "Productivity",
        "secret_field": "linearToken",
        "env_var": "LINEAR_API_KEY",
        "description": "Issue tracking connector metadata for team workflows.",
    },
    {
        "id": "composio",
        "name": "Composio Apps",
        "category": "Integrations",
        "secret_field": "composioApiKey",
        "env_var": "COMPOSIO_API_KEY",
        "description": "External SaaS toolset bridge (write-only API key in DPAPI).",
    },
    {
        "id": "elevenlabs",
        "name": "ElevenLabs Voice",
        "category": "Voice",
        "secret_field": "elevenlabsApiKey",
        "env_var": "ELEVENLABS_API_KEY",
        "description": "Optional cloud TTS voice synthesis profile key.",
    },
    {
        "id": "rea",
        "name": "REA Static Analyzer",
        "category": "Inspection",
        "secret_field": "",
        "env_var": "",
        "description": "Built-in local workspace binary, package, strings, and HAR analyzer.",
    },
]


def _by_id(connector_id: str) -> dict[str, Any]:
    cid = str(connector_id or "").strip().lower()
    for item in CONNECTOR_CATALOG:
        if item["id"] == cid:
            return item
    raise KeyError(f"Unknown connector: {connector_id}")


def list_connectors() -> list[dict[str, Any]]:
    """Return public connector inventory with `configured` booleans only (never secrets)."""
    settings = load_settings()
    items: list[dict[str, Any]] = []
    for entry in CONNECTOR_CATALOG:
        field = entry["secret_field"]
        env_var = entry["env_var"]
        if not field:
            configured = True
        else:
            configured = bool(settings.get(field) or (env_var and os.getenv(env_var)))
        items.append({
            "id": entry["id"],
            "name": entry["name"],
            "category": entry["category"],
            "description": entry["description"],
            "requires_credential": bool(field),
            "configured": configured,
        })
    return items


def configure_connector(connector_id: str, credential: str, *, store: CredentialStore | None = None) -> dict[str, Any]:
    """Store a write-only connector secret in DPAPI storage cleanly."""
    entry = _by_id(connector_id)
    field = entry["secret_field"]
    if not field:
        return {"id": entry["id"], "configured": True}
    val = str(credential or "").strip()
    if not val:
        raise ValueError("Credential value cannot be empty.")
    vault = store or CredentialStore()
    vault.set_many({field: val})
    return {"id": entry["id"], "configured": True}


async def synthesize_local_sapi_wav(text: str, *, rate: int = 0) -> bytes:
    """Synthesize bounded speech locally using Windows SAPI SpeechSynthesizer (offline WAV)."""
    clean = " ".join(str(text or "").split())[:1200]
    if not clean:
        raise ValueError("Text to synthesize cannot be empty.")

    if os.name != "nt":
        raise RuntimeError("Windows SAPI TTS is only supported on Windows hosts.")
    exe = shutil.which("powershell.exe") or shutil.which("powershell")
    if not exe:
        raise RuntimeError("PowerShell executable not available for SAPI synthesis.")

    bounded_rate = max(-5, min(5, int(rate)))
    fd, tmp_wav = tempfile.mkstemp(prefix="pa-sapi-", suffix=".wav")
    os.close(fd)
    try:
        from backend.core.terminal_backends import _sanitized_env

        env = _sanitized_env()
        env["PRIVATE_AGENT_TTS_TEXT"] = clean
        env["PRIVATE_AGENT_TTS_OUT"] = tmp_wav
        env["PRIVATE_AGENT_TTS_RATE"] = str(bounded_rate)
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Rate = [int]$env:PRIVATE_AGENT_TTS_RATE; "
            "$s.SetOutputToWaveFile($env:PRIVATE_AGENT_TTS_OUT); "
            "$s.Speak($env:PRIVATE_AGENT_TTS_TEXT); "
            "$s.Dispose()"
        )
        proc = await asyncio.create_subprocess_exec(
            exe, "-NoProfile", "-NonInteractive", "-Command", ps_script,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=15)
        if proc.returncode != 0:
            raise RuntimeError(f"SAPI synthesis failed: {stderr_b.decode('utf-8', 'replace')[:200]}")
        data = Path(tmp_wav).read_bytes()
        if len(data) < 12 or data[:4] != b"RIFF":
            raise RuntimeError("SAPI produced empty or invalid WAV output.")
        return data
    finally:
        try:
            Path(tmp_wav).unlink(missing_ok=True)
        except OSError:
            pass
