"""Phase 3 tests: REA evidence-first static inspection, binary/package/web analyzers, approvals, API & browser UI."""
from __future__ import annotations

from scripts.browser_test_support import launch_browser
import asyncio
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

import requests
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from backend.core.rea_tools import ReaStore, extract_strings, inspect_binary, inspect_package, inspect_web_capture
from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry

ROOT = Path(__file__).resolve().parents[1]


def _make_minimal_pe(path: Path, *, dotnet: bool = False) -> None:
    """Create a synthetic PE32+ executable header in workspace for safe static inspection."""
    buf = bytearray(0x400)
    buf[0:2] = b"MZ"
    struct.pack_into("<I", buf, 0x3C, 0x80)
    buf[0x80:0x84] = b"PE\x00\x00"
    # Machine=AMD64 (0x8664), Sections=1, OptSize=240
    struct.pack_into("<HHIIIHH", buf, 0x84, 0x8664, 1, 1700000000, 0, 0, 240, 0x0022)
    opt = 0x80 + 24
    struct.pack_into("<H", buf, opt, 0x20B)  # PE32+
    struct.pack_into("<I", buf, opt + 108, 16)
    if dotnet:
        struct.pack_into("<II", buf, opt + 112 + (14 * 8), 0x2000, 72)
    sec = opt + 240
    struct.pack_into("<8sIIII", buf, sec, b".text\x00\x00\x00", 0x100, 0x1000, 0x100, 0x280)
    buf[0x280:0x2A0] = b"KERNEL32.dll\x00HelloReaProbe\x00\x00"
    path.write_bytes(bytes(buf))


def _make_minimal_asar(path: Path) -> None:
    tree = json.dumps({"files": {"main.js": {"size": 42}, "renderer": {"files": {"index.html": {"size": 120}}}}}).encode("utf-8")
    pad = (4 - (len(tree) % 4)) % 4
    padded = tree + (b"\x00" * pad)
    header = struct.pack("<IIII", 4, len(padded) + 8, len(padded) + 4, len(tree)) + padded
    path.write_bytes(header + b"// dummy js body")


class Phase3ReaUnitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-p3-rea-", ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)
        self.ws = self.root / "ws"
        self.ws.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_pe_dotnet_elf_and_strings_offsets(self):
        pe_path = self.ws / "sample_clr.exe"
        _make_minimal_pe(pe_path, dotnet=True)
        res = inspect_binary(pe_path)
        self.assertTrue(res["verified"])
        self.assertIn("PE32+ (.NET CLR)", res["evidence"]["format"])
        self.assertEqual(res["evidence"]["machine"], "x64 (AMD64)")
        self.assertIn("KERNEL32.dll", res["evidence"]["imports"])
        self.assertTrue(len(res["limitations"]) >= 1)

        sres = extract_strings(pe_path, query="HelloRea")
        self.assertEqual(sres["evidence"]["count"], 1)
        self.assertEqual(sres["evidence"]["strings"][0]["offset"], "0x28d")

    def test_asar_apk_firmware_and_har_secret_redaction(self):
        asar_path = self.ws / "app.asar"
        _make_minimal_asar(asar_path)
        ares = inspect_package(asar_path)
        self.assertEqual(ares["evidence"]["format"], "Electron ASAR")
        self.assertIn("main.js", [e["path"] for e in ares["evidence"]["entries"]])

        apk_path = self.ws / "demo.apk"
        with zipfile.ZipFile(apk_path, "w") as zf:
            zf.writestr("AndroidManifest.xml", "<manifest/>")
            zf.writestr("classes.dex", b"dex\n035\x00")
            zf.writestr("lib/arm64-v8a/libcore.so", b"\x7fELF")
        apk_res = inspect_package(apk_path)
        self.assertEqual(apk_res["evidence"]["format"], "Android APK")
        self.assertTrue(apk_res["evidence"]["has_dex"])

        fw_path = self.ws / "firmware.bin"
        fw_path.write_bytes(b"\xff" * 64 + b"hsqs" + b"\x00" * 128)
        fw_res = inspect_package(fw_path)
        self.assertEqual(fw_res["evidence"]["embedded_signatures"][0]["kind"], "squashfs_le")

        har_path = self.ws / "trace.har"
        har_path.write_text(
            json.dumps({
                "log": {
                    "entries": [{
                        "request": {
                            "method": "GET",
                            "url": "https://api.example.test/v1/status",
                            "headers": [
                                {"name": "Authorization", "value": "Bearer SECRET_TOKEN_123"},
                                {"name": "Accept", "value": "application/json"},
                            ],
                        },
                        "response": {"status": 200, "content": {"mimeType": "application/json"}},
                    }]
                }
            }),
            encoding="utf-8",
        )
        hres = inspect_web_capture(har_path)
        self.assertEqual(hres["evidence"]["format"], "HAR Network Capture")
        hdrs = {h["name"]: h["value"] for h in hres["evidence"]["endpoints"][0]["headers_preview"]}
        self.assertEqual(hdrs["Authorization"], "[REDACTED]")
        self.assertEqual(hdrs["Accept"], "application/json")

    def test_cloud_disclosure_gate_and_save_finding_requires_approval(self):
        pe_path = self.ws / "app.exe"
        _make_minimal_pe(pe_path)
        store = RunStore(self.root / "runs.sqlite3")
        reg = ToolRegistry(self.ws, hermes_tools_enabled=True)

        async def cloud_model(*args, **kwargs):
            return '{"tool":"rea_inspect_binary","arguments":{"path":"app.exe"}}'

        engine = RunEngine(store, reg, cloud_model)
        run = store.create("Inspect cloud without consent", "openai/gpt-4o", routing_policy="balanced", allow_workspace_content=False)

        async def run_cloud():
            await engine.start(run["id"])
            await engine.wait(run["id"])
            return store.get(run["id"])

        blocked = asyncio.run(run_cloud())
        self.assertEqual(blocked["state"], "BLOCKED")
        self.assertIn("not authorized", blocked["blocker"].lower())

        # Local save_finding pauses for exact-action approval
        rea_store_local = ReaStore(self.root / "rea.sqlite3")
        case = rea_store_local.create_case(title="Local Case", target_path="app.exe")

        async def local_save_model(*args, **kwargs):
            return json.dumps({
                "tool": "rea_save_finding",
                "arguments": {"case_id": case["id"], "path": "app.exe", "kind": "binary"},
            })

        engine_local = RunEngine(store, reg, local_save_model)
        r_loc = store.create("Inspect and save", "ollama/qwen2.5:3b")

        async def wait_approval():
            await engine_local.start(r_loc["id"])
            await engine_local.wait(r_loc["id"])
            return store.get(r_loc["id"])

        waiting = asyncio.run(wait_approval())
        self.assertEqual(waiting["state"], "WAITING_FOR_APPROVAL")
        self.assertEqual(waiting["pending_action"]["tool"], "rea_save_finding")


class Phase3ReaApiAndBrowserTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-p3-api-", ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)
        self.ws = self.root / "ws"
        self.ws.mkdir()
        _make_minimal_pe(self.ws / "sample.exe", dotnet=True)
        from backend.api import main as main_mod
        from backend.api import rea_routes as rea_mod

        self.rea_mod = rea_mod
        self.old_store = rea_mod.rea_store
        self.old_ws_fn = rea_mod.workspace_root
        rea_mod.rea_store = ReaStore(self.root / "rea.sqlite3")
        rea_mod.workspace_root = lambda: self.ws

        self.client = TestClient(main_mod.app, base_url="http://127.0.0.1")
        token = os.getenv("PRIVATE_AGENT_API_TOKEN", "integration-test-token")
        self.client.headers.update({"authorization": f"Bearer {token}"})
        self.assertEqual(self.client.post("/api/session").status_code, 200)

    def tearDown(self):
        self.rea_mod.rea_store = self.old_store
        self.rea_mod.workspace_root = self.old_ws_fn
        self.tmp.cleanup()

    def test_rea_routes_case_inspect_and_traversal_blocked(self):
        self.assertEqual(self.client.get("/api/rea/status").status_code, 200)
        # Path outside workspace is blocked
        bad = self.client.post("/api/rea/cases", json={"title": "Escape", "target_path": "../secret.exe"})
        self.assertEqual(bad.status_code, 403)

        created = self.client.post("/api/rea/cases", json={"title": "PE Analysis", "target_path": "sample.exe"})
        self.assertEqual(created.status_code, 200)
        cid = created.json()["case"]["id"]

        insp = self.client.post(f"/api/rea/cases/{cid}/inspect", json={"path": "sample.exe", "kind": "binary"})
        self.assertEqual(insp.status_code, 200)
        body = insp.json()
        self.assertIn("PE32+ (.NET CLR)", body["inspection"]["evidence"]["format"])
        self.assertGreaterEqual(len(body["case"]["findings"]), 1)
        self.assertEqual(self.client.delete(f"/api/rea/cases/{cid}").status_code, 200)

    def test_rea_inspector_tab_browser(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]

        data = self.root / "ui_data"
        data.mkdir()
        env = {
            **os.environ,
            "PRIVATE_AGENT_DATA_DIR": str(data),
            "PRIVATE_AGENT_MEMORY_DIR": str(self.root / "ui_mem"),
            "PRIVATE_AGENT_WORKSPACE": str(self.ws),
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
                    raise RuntimeError("Server exited early: " + (self.root / "server.log").read_text())
                try:
                    if requests.get(url + "/health", timeout=1).ok:
                        break
                except requests.RequestException:
                    pass
                time.sleep(0.2)
            else:
                raise RuntimeError("Server startup timeout")

            with sync_playwright() as p:
                browser = launch_browser(p)
                page = browser.new_page(service_workers="block", viewport={"width": 1440, "height": 900})
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.goto(url, wait_until="domcontentloaded")
                page.evaluate("() => window.privateAgentReady")
                page.wait_for_function("() => Boolean(window.PrivateAgentRea)")

                if page.locator("#detailsPanel.collapsed").count() > 0:
                    page.locator("#shellInspectorToggle").click()
                page.locator("#detailsTabBtn-rea").click()
                page.locator("#reaNewTitle").fill("UI Binary Audit")
                page.locator("#reaNewTarget").fill("sample.exe")
                page.locator("#reaCreateCaseBtn").click()
                page.locator("#reaRunInspectBtn").click()
                page.wait_for_function("() => document.getElementById('reaCaseDetail').innerText.includes('PE32+ (.NET CLR)')")
                page.locator("[data-rea-sub='limitations']").click()
                page.wait_for_function("() => document.getElementById('reaCaseDetail').innerText.includes('No disassembly')")
                assert errors == [], f"Unexpected browser page errors: {errors}"
                browser.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
            log.close()
