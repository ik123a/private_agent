"""Headless Edge browser verification for the Hermes Desktop-inspired Obsidian Atelier UI."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class HermesBrowserTests(unittest.TestCase):
    def test_hermes_ui_slash_popover_overlays_and_inspector(self):
        with tempfile.TemporaryDirectory(prefix="pa-hermes-ui-", ignore_cleanup_errors=True) as tmp:
            state = Path(tmp)
            data = state / "data"
            data.mkdir()
            workspace = state / "workspace"
            workspace.mkdir()
            (workspace / "hello_hermes.txt").write_text("Hermes workspace content\n", encoding="utf-8")
            (workspace / "AGENTS.md").write_text("Browser context discovery check.\n", encoding="utf-8")

            env = {
                **os.environ,
                "PRIVATE_AGENT_DATA_DIR": str(data),
                "PRIVATE_AGENT_MEMORY_DIR": str(state / "memory"),
                "PRIVATE_AGENT_WORKSPACE": str(workspace),
                "PRIVATE_AGENT_API_TOKEN": "",
                "PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS": "false",
                "ANONYMIZED_TELEMETRY": "False",
            }
            port = _free_port()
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
                        raise RuntimeError("Server exited early: " + (state / "server.log").read_text())
                    try:
                        if requests.get(url + "/health", timeout=1).ok:
                            break
                    except requests.RequestException:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError("Server startup timeout")

                with sync_playwright() as p:
                    browser = p.chromium.launch(channel="msedge", headless=True)
                    page = browser.new_page(service_workers="block", viewport={"width": 1440, "height": 900})
                    errors = []
                    page.on("pageerror", lambda err: errors.append(str(err)))

                    page.goto(url, wait_until="domcontentloaded")
                    page.evaluate("() => window.privateAgentReady")
                    page.wait_for_function("() => Boolean(window.PrivateAgentHermes)")

                    # 1. Verify 1M CTX badge & personality pill visible
                    assert page.locator("#hermesCtxBadge").inner_text().strip() == "1M CTX"
                    assert page.locator("#hermesPersonalityBtn").is_visible()

                    # 2. Typing '/' triggers slash command popover
                    page.locator("#userInput").fill("/sta")
                    page.locator("#hermesSlashPopover").wait_for(state="visible")
                    assert "status" in page.locator("#hermesSlashPopover").inner_text().lower()

                    # 3. Execute /context via Enter -> renders Hermes reply card with 1,048,576 context
                    page.locator("#userInput").fill("/context")
                    page.locator("#userInput").press("Enter")
                    page.wait_for_function("() => document.getElementById('messages').innerText.includes('1,048,576')")

                    # 4. Open Command Center overlay
                    page.locator("#shellMoreNav > summary").click()
                    page.locator("#shellCommandCenterButton").click()
                    page.locator("#hermesOverlay").wait_for(state="visible")
                    assert "Command Center" in page.locator("#hermesOverlay").inner_text()
                    page.locator("#hermesOverlayClose").click()
                    page.locator("#hermesOverlay").wait_for(state="hidden")

                    # 5. Open Kanban & Cron overlay and create a card
                    page.locator("#shellKanbanButton").click()
                    page.locator("#kbNewTitle").fill("Verify browser kanban")
                    page.locator("#kbAddBtn").click()
                    page.wait_for_function("() => Boolean(document.getElementById('kbGrid')?.innerText.includes('Verify browser kanban'))")
                    page.locator("#hermesOverlayClose").click()

                    # 6. Open Right Inspector Files tab and view workspace file
                    if page.locator("#detailsPanel.collapsed").count() > 0:
                        page.locator("#shellInspectorToggle").click()
                    page.locator("#detailsTabBtn-files").click()
                    page.wait_for_function("() => document.getElementById('detailsFilesList').innerText.includes('hello_hermes.txt')")

                    # 7. Phase 2: One-sentence Automation + 7-day calendar strip
                    page.locator("#shellKanbanButton").click()
                    page.locator(".hermes-overlay-tab[data-otab='cron']").click()
                    page.locator("#autoSentenceInput").fill("Every Monday at 9 AM summarize weekend errors")
                    page.locator("#autoPreviewBtn").click()
                    page.wait_for_function("() => document.getElementById('autoParsePreview').innerText.includes('0 9 * * 1')")
                    page.locator("#autoCreateBtn").click()
                    page.wait_for_function("() => document.getElementById('cronOverlayList').innerText.includes('summarize weekend errors')")
                    page.locator("#autoCalendarStrip").wait_for(state="visible")
                    page.locator("#hermesOverlayClose").click()

                    # 8. Phase 2: Memory & SOUL.md editor + AGENTS.md detection + Import tab
                    page.locator("#shellSkillsHubButton").click()
                    page.locator(".hermes-overlay-tab[data-otab='soul']").click()
                    page.wait_for_function("() => document.getElementById('hermesOverlayBody').innerText.includes('AGENTS.md')")
                    page.locator(".hermes-overlay-tab[data-otab='import']").click()
                    page.locator("#impPreviewBtn").click()
                    page.wait_for_function("() => document.getElementById('impResultBox').innerText.includes('claude-code')")
                    page.locator("#hermesOverlayClose").click()

                    assert errors == [], f"Unexpected browser page errors: {errors}"
                    browser.close()
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                log.close()
