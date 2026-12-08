"""Headless Edge browser verification for OpenMausBot / MausBot UI integration."""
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


class MausBotBrowserTests(unittest.TestCase):
    def test_maus_roster_target_bar_inspector_triggers_and_playbooks(self):
        with tempfile.TemporaryDirectory(prefix="pa-maus-ui-", ignore_cleanup_errors=True) as tmp:
            state = Path(tmp)
            data = state / "data"
            data.mkdir()
            workspace = state / "workspace"
            workspace.mkdir()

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
                    page.route("**/api/models", lambda route: route.fulfill(json={"models": [
                        {"id": "ollama/llama3.2", "name": "Llama test model", "provider": "ollama"},
                    ]}))

                    page.goto(url, wait_until="domcontentloaded")
                    page.evaluate("() => window.privateAgentReady")
                    page.wait_for_function("() => Boolean(window.PrivateAgentMaus)")
                    page.locator("#shellTeams > summary").click()
                    page.wait_for_function("() => document.getElementById('mausRosterList').innerText.includes('Chief of Staff')")

                    # 1. Open bot thread from sidebar roster -> #mausTargetBar becomes visible
                    page.locator("[data-maus-bot='coder']").click()
                    page.locator("#mausTargetBar").wait_for(state="visible")
                    assert "Codex Builder" in page.locator("#mausTargetBar").inner_text()

                    # 2. Open Bot & Computer inspector tab, verify Voice & Connected Apps, and save memory notes
                    page.locator("#mausInspectBotBtn").click()
                    page.wait_for_function("() => Boolean(document.getElementById('inspBotMemory') && document.getElementById('inspBotVoice') && document.getElementById('inspConnectorsGrid'))")
                    page.locator("#inspBotVoice").select_option("sapi")
                    page.locator("#inspRefreshComputerBtn").click()
                    page.locator("#inspBotMemory").fill("Verified custom bot memory")
                    page.locator("#inspSaveBotBtn").click()

                    # 3. Open Triggers & Webhooks overlay and create a webhook trigger
                    page.locator("#mausTriggersOpenBtn").click()
                    page.locator("#mausOverlay").wait_for(state="visible")
                    page.locator("#trgNewName").fill("UI Webhook")
                    page.locator("#trgNewKind").select_option("webhook")
                    page.locator("#trgNewPrompt").fill("Inspect UI payload")
                    page.locator("#trgCreateBtn").click()
                    page.wait_for_function("() => document.getElementById('mausOverlayBody').innerText.includes('maus_wh_')")

                    # 4. Switch to Playbooks tab and import portable team markdown
                    page.locator(".maus-overlay-tab[data-maus-tab='playbooks']").click()
                    page.locator("#pbPreviewBtn").click()
                    page.wait_for_function("() => document.getElementById('pbPreviewBox').innerText.includes('Launch Ops')")
                    page.locator("#pbImportBtn").click()
                    page.locator("#mausOverlay").wait_for(state="hidden")
                    page.wait_for_function("() => document.getElementById('mausRosterList').innerText.includes('Launch Planner')")

                    # 5. Execute /bots slash command in composer
                    page.locator("#userInput").fill("/bots")
                    page.locator("#userInput").press("Enter")
                    page.wait_for_function("() => document.getElementById('messages').innerText.includes('MausBot Roster')")

                    # 6. Context filter pills filter channels in sidebar
                    page.locator(".maus-context-pill", has_text="Personal").click()
                    page.wait_for_function("() => !document.getElementById('mausRosterList').innerText.includes('#general')")
                    page.locator(".maus-context-pill", has_text="All").click()
                    page.wait_for_function("() => document.getElementById('mausRosterList').innerText.includes('#general')")

                    # 7. Bot context menu actions (Mark unread, Hide, Unhide) & mid-conversation model switch
                    page.locator("[data-maus-bot='researcher'] .maus-row-more").click()
                    menu_text = page.locator(".maus-context-menu").inner_text()
                    for expected_label in ("Pin bot", "Mark unread", "Edit profile & Computer", "Duplicate bot", "Copy conversation ID", "Hide bot", "Delete bot"):
                        assert expected_label in menu_text, f"Missing menu item {expected_label!r}"
                    page.locator(".maus-context-menu button", has_text="Mark unread").click()
                    page.locator("[data-maus-bot='researcher'] .maus-unread-badge").wait_for(state="visible")

                    page.locator("[data-maus-bot='researcher'] .maus-row-more").click()
                    page.locator(".maus-context-menu button", has_text="Hide bot").click()
                    page.wait_for_function("() => !document.querySelector(\"[data-maus-bot='researcher']\")")
                    page.locator("#mausToggleHiddenBtn").click()
                    page.locator("[data-maus-bot='researcher']").wait_for(state="visible")

                    page.locator("[data-maus-bot='coder']").click()
                    page.locator("#mausTargetModelSelect").select_option("ollama/llama3.2")
                    page.wait_for_function("() => document.getElementById('messages').innerText.includes('ollama/llama3.2')")

                    assert errors == [], f"Unexpected browser page errors: {errors}"
                    browser.close()
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                log.close()
