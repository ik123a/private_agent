"""Phase 6 tests: Curated Team Packages, end-to-end security/approval invariants sweep, and UI package install."""
from __future__ import annotations

import asyncio
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import requests
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from backend.core.connectors import list_connectors
from backend.core.credentials import SECRET_FIELDS
from backend.core.maus_bot import MausBotStore
from backend.core.rea_tools import ReaStore
from backend.core.runs import RunEngine, RunStore
from backend.core.team_packages import install_team_package, list_team_packages
from backend.core.tool_registry import ToolRegistry

ROOT = Path(__file__).resolve().parents[1]


class Phase6PackagesAndHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-p6-", ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_curated_team_packages_list_install_and_idempotency(self):
        maus = MausBotStore(self.root / "maus.sqlite3")
        pkgs = list_team_packages(store=maus)
        ids = {p["id"] for p in pkgs}
        self.assertTrue({"engineering-sprint", "reverse-engineering-lab", "research-desk"}.issubset(ids))
        for p in pkgs:
            self.assertFalse(p["installed"])
            self.assertEqual(p["secrets_redacted"], 0)
            for b in p["bots"]:
                self.assertTrue(str(b.get("model_id") or "").startswith("ollama/"))

        first = install_team_package("reverse-engineering-lab", store=maus)
        self.assertFalse(first["already_installed"])
        self.assertEqual(len(first["created_bots"]), 3)
        self.assertIsNotNone(first["created_channel"])

        # Re-installing is idempotent and does not duplicate bots
        second = install_team_package("reverse-engineering-lab", store=maus)
        self.assertTrue(second["already_installed"])
        self.assertEqual(len(second["created_bots"]), 0)

        after = {p["id"]: p for p in list_team_packages(store=maus)}
        self.assertTrue(after["reverse-engineering-lab"]["installed"])

    def test_every_non_read_tool_requires_exact_action_approval(self):
        """Invariant sweep: every mutating tool in ToolRegistry.definitions pauses in WAITING_FOR_APPROVAL."""
        store = RunStore(self.root / "runs.sqlite3")
        ws = self.root / "ws"
        ws.mkdir()
        (ws / "sample.txt").write_text("line1\n", encoding="utf-8")
        reg = ToolRegistry(ws, hermes_tools_enabled=True)
        reg.windows_desktop_enabled = True

        rea_store = ReaStore(self.root / "rea.sqlite3")
        case = rea_store.create_case(title="Invariant", target_path="sample.txt")

        sample_args = {
            "open_windows_app": {"app": "notepad"},
            "write_file": {"path": "new.txt", "content": "ok"},
            "patch_file": {"path": "sample.txt", "old_text": "line1", "new_text": "line2"},
            "memory_manage": {"action": "add", "target": "memory", "content": "Remember fact"},
            "skill_manage": {"action": "create", "name": "inv-skill", "description": "d", "how": "h"},
            "spawn_subagent": {"role": "worker", "prompt": "check", "model_id": "ollama/qwen2.5:3b"},
            "execute_code": {"code": "print(1)"},
            "run_terminal": {"command": "Write-Output 1", "backend": "powershell"},
            "create_automation": {"sentence": "Every Monday at 9am check logs"},
            "maus_delegate": {"target_bot": "coder", "task": "check"},
            "rea_save_finding": {"case_id": case["id"], "path": "sample.txt", "kind": "strings"},
        }

        async def verify_all():
            for tool_name, (_, perm, _) in ToolRegistry.definitions.items():
                if perm == "read" or tool_name.startswith(("artifact_", "mcp_")):
                    continue
                self.assertIn(tool_name, sample_args, f"Missing invariant fixture for write tool {tool_name}")

                async def propose_tool(*args, _tn=tool_name, _ta=sample_args[tool_name], **kwargs):
                    return json.dumps({"tool": _tn, "arguments": _ta})

                engine = RunEngine(store, reg, propose_tool)
                run = store.create(f"Approve {tool_name}", "ollama/qwen2.5:3b")
                await engine.start(run["id"])
                await engine.wait(run["id"])
                snap = store.get(run["id"])
                self.assertEqual(snap["state"], "WAITING_FOR_APPROVAL", f"{tool_name} bypassed WAITING_FOR_APPROVAL")
                self.assertEqual(snap["pending_action"]["tool"], tool_name)

        asyncio.run(verify_all())

    def test_loopback_binding_and_no_secret_leak_in_public_apis(self):
        main_src = (ROOT / "backend" / "api" / "main.py").read_text(encoding="utf-8")
        self.assertIn('host="127.0.0.1"', main_src)
        self.assertGreaterEqual(len(SECRET_FIELDS), 10)
        for c in list_connectors():
            self.assertNotIn("secret", json.dumps(c).lower().replace("requires_credential", ""))


class Phase6ApiAndBrowserTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-p6-api-", ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)
        from backend.api import main as main_mod
        from backend.core.maus_bot import maus_store

        self.maus_store = maus_store
        self.old_maus_path = maus_store._explicit_path
        maus_store._explicit_path = self.root / "mausbot.sqlite3"
        maus_store._initialized.clear()

        self.client = TestClient(main_mod.app, base_url="http://127.0.0.1")
        token = os.getenv("PRIVATE_AGENT_API_TOKEN", "integration-test-token")
        self.client.headers.update({"authorization": f"Bearer {token}"})
        self.assertEqual(self.client.post("/api/session").status_code, 200)

    def tearDown(self):
        self.maus_store._explicit_path = self.old_maus_path
        self.maus_store._initialized.clear()
        self.tmp.cleanup()

    def test_packages_api_and_browser_install(self):
        lst = self.client.get("/api/packages")
        self.assertEqual(lst.status_code, 200)
        self.assertGreaterEqual(len(lst.json()["packages"]), 3)
        inst = self.client.post("/api/packages/research-desk/install")
        self.assertEqual(inst.status_code, 200)
        self.assertEqual(len(inst.json()["created_bots"]), 3)

        # Headless Edge browser check: open Playbooks overlay -> install Engineering Sprint package
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]

        data = self.root / "ui_data"
        data.mkdir()
        ws = self.root / "ws"
        ws.mkdir()
        env = {
            **os.environ,
            "PRIVATE_AGENT_DATA_DIR": str(data),
            "PRIVATE_AGENT_MEMORY_DIR": str(self.root / "ui_mem"),
            "PRIVATE_AGENT_WORKSPACE": str(ws),
            "PRIVATE_AGENT_API_TOKEN": "",
            "PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS": "false",
            "ANONYMIZED_TELEMETRY": "False",
        }
        url = f"http://127.0.0.1:{port}"
        log = (self.root / "server.log").open("w", encoding="utf-8")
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
                    raise RuntimeError("Server exited: " + (self.root / "server.log").read_text())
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
                page.wait_for_function("() => Boolean(window.PrivateAgentMaus)")

                page.locator("#shellTeams > summary").click()
                page.locator("#mausTriggersOpenBtn").click()
                page.locator(".maus-overlay-tab[data-maus-tab='playbooks']").click()
                page.locator("[data-install-package='engineering-sprint']").click()
                page.wait_for_function("() => document.getElementById('mausRosterList').innerText.includes('System Architect')")
                self.assertEqual(errors, [])
                browser.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
            log.close()
