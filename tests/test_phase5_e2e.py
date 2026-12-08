"""Phase 5 E2E tests: Windows SAPI local TTS, headless CLI outputs, and responsive desktop/mobile E2E UI."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import requests
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from backend.core.maus_bot import MausBotStore
from scripts import cli as pa_cli

ROOT = Path(__file__).resolve().parents[1]


class Phase5VoiceAndCliTests(unittest.TestCase):
    def setUp(self):
        from backend.api import main as main_mod
        self.client = TestClient(main_mod.app, base_url="http://127.0.0.1")
        token = os.getenv("PRIVATE_AGENT_API_TOKEN", "integration-test-token")
        self.client.headers.update({"authorization": f"Bearer {token}"})
        self.assertEqual(self.client.post("/api/session").status_code, 200)

    def test_sapi_voice_synthesis_endpoint_and_validation(self):
        bad = self.client.post("/api/connectors/voice/synthesize", json={"text": "   "})
        self.assertEqual(bad.status_code, 400)
        res = self.client.post("/api/connectors/voice/synthesize", json={"text": "System check passed.", "rate": 1})
        if os.name == "nt":
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.headers.get("content-type"), "audio/wav")
            self.assertEqual(res.content[:4], b"RIFF")
        else:
            self.assertEqual(res.status_code, 501)

    def test_cli_direct_json_commands(self):
        for argv, expected_key in (
            (["--direct", "--json", "bots"], "bots"),
            (["--direct", "--json", "channels"], "channels"),
            (["--direct", "--json", "connectors"], "connectors"),
            (["automations", "parse", "--sentence", "Every Friday at 5pm archive notes", "--json"], "cron_expr"),
        ):
            buf = StringIO()
            with redirect_stdout(buf):
                rc = pa_cli.main(argv)
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertIn(expected_key, parsed)


class Phase5ResponsiveE2ETests(unittest.TestCase):
    def test_desktop_and_mobile_full_surface_no_overflow(self):
        with tempfile.TemporaryDirectory(prefix="pa-p5-e2e-", ignore_cleanup_errors=True) as tmp:
            state = Path(tmp)
            data = state / "data"
            data.mkdir()
            ws = state / "ws"
            ws.mkdir()
            (ws / "hello.txt").write_text("e2e workspace", encoding="utf-8")

            ms = MausBotStore(data / "mausbot.sqlite3")
            ms.add_message(
                "channel:general",
                role="assistant",
                bot_id="chief",
                sender_name="Chief of Staff",
                sender_color="#818cf8",
                model_id="ollama/qwen2.5:3b",
                content="Coordinated release check.\n\n### Who did what\n- **@coder**: Passed\n- **@researcher**: Verified",
            )

            env = {
                **os.environ,
                "PRIVATE_AGENT_DATA_DIR": str(data),
                "PRIVATE_AGENT_MEMORY_DIR": str(state / "memory"),
                "PRIVATE_AGENT_WORKSPACE": str(ws),
                "PRIVATE_AGENT_API_TOKEN": "",
                "PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS": "false",
                "ANONYMIZED_TELEMETRY": "False",
            }
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            url = f"http://127.0.0.1:{port}"
            log = (state / "server.log").open("w", encoding="utf-8")
            proc = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "backend.api.main:app", "--host", "127.0.0.1", "--port", str(port)],
                cwd=ROOT,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            try:
                for _ in range(150):
                    if proc.poll() is not None:
                        raise RuntimeError("Server exited: " + (state / "server.log").read_text())
                    try:
                        if requests.get(url + "/health", timeout=1).ok:
                            break
                    except requests.RequestException:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError("Startup timeout")

                with sync_playwright() as p:
                    browser = p.chromium.launch(channel="msedge", headless=True)
                    page = browser.new_page(service_workers="block", viewport={"width": 1440, "height": 900})
                    errors = []
                    page.on("pageerror", lambda err: errors.append(str(err)))

                    page.goto(url, wait_until="domcontentloaded")
                    page.evaluate("() => window.privateAgentReady")
                    page.wait_for_function("() => Boolean(window.PrivateAgentMaus && window.PrivateAgentRea)")

                    # 1. Open #general -> verify collapsible Who did what block renders cleanly
                    page.locator("#shellTeams > summary").click()
                    page.locator("[data-maus-channel='general']").click()
                    page.locator(".maus-who-did-what summary").wait_for(state="visible")
                    page.locator(".maus-who-did-what summary").click()
                    page.wait_for_function("() => document.querySelector('.maus-who-body')?.innerText.includes('@coder')")

                    # 2. Switch viewport to mobile (390x844), collapse sidebar -> zero horizontal overflow
                    page.set_viewport_size({"width": 390, "height": 844})
                    if page.locator(".sidebar:not(.collapsed)").count() > 0:
                        page.locator("#sidebarCollapseBtn").click()
                    overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    self.assertLessEqual(overflow, 1, f"Mobile horizontal overflow detected: {overflow}px")
                    self.assertEqual(errors, [])
                    browser.close()
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                log.close()
