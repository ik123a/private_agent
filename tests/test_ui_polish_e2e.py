"""Comprehensive black-box E2E, dual-theme, contrast, SW, and responsive overflow tests."""
from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import requests
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]

VIEWS = [
    ("chat", "chatView"),
    ("media-studio", "mediaStudioView"),
    ("compare", "compareView"),
    ("orchestrator", "orchestratorView"),
    ("documents", "documentsView"),
    ("notes-tasks", "notesTasksView"),
    ("memory-skills", "memorySkillsView"),
]

SETTINGS_TABS = [
    "general",
    "credentials",
    "models",
    "tools",
    "schedules",
    "memory",
    "gateway",
    "mcp",
]

DETAILS_TABS = [
    ("overview", "detailsTabContent-overview"),
    ("tasks", "detailsTabContent-tasks"),
    ("memory", "detailsTabContent-memory"),
    ("files", "detailsTabContent-files"),
    ("mausbot", "detailsTabContent-mausbot"),
    ("rea", "detailsTabContent-rea"),
]

CONTRAST_SCRIPT = """() => {
    const parseColor = (str) => {
        if (!str || str === 'transparent') return [0, 0, 0, 0];
        const m = str.match(/rgba?\\(([^)]+)\\)/i);
        if (!m) return [0, 0, 0, 0];
        const parts = m[1].split(',').map(s => Number(s.trim()));
        return [parts[0] || 0, parts[1] || 0, parts[2] || 0, parts.length > 3 ? parts[3] : 1];
    };
    const composite = (fg, bg) => {
        const a = fg[3];
        if (a >= 0.999) return [fg[0], fg[1], fg[2], 1];
        return [
            fg[0] * a + bg[0] * (1 - a),
            fg[1] * a + bg[1] * (1 - a),
            fg[2] * a + bg[2] * (1 - a),
            1,
        ];
    };
    const effectiveBg = (el) => {
        const chain = [];
        let cur = el;
        while (cur && cur.nodeType === 1) {
            chain.push(parseColor(getComputedStyle(cur).backgroundColor));
            cur = cur.parentElement;
        }
        let bg = parseColor(getComputedStyle(document.body).backgroundColor);
        if (bg[3] < 0.999) bg = [0, 0, 0, 1];
        for (let i = chain.length - 1; i >= 0; i--) {
            if (chain[i][3] > 0) bg = composite(chain[i], bg);
        }
        return bg;
    };
    const luminance = ([r, g, b]) => {
        const lin = [r, g, b].map(v => {
            v /= 255;
            return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
    };
    const ratioFor = (el, overrideColor) => {
        if (!el) return null;
        const bg = effectiveBg(el);
        const fgRaw = overrideColor || parseColor(getComputedStyle(el).color);
        const fg = composite(fgRaw, bg);
        const l1 = luminance(fg);
        const l2 = luminance(bg);
        return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    };

    const probe = document.createElement('span');
    probe.style.color = 'var(--pa-text-secondary)';
    document.body.appendChild(probe);
    const secondaryColor = parseColor(getComputedStyle(probe).color);
    probe.remove();

    const results = {};
    results.body = ratioFor(document.body);
    results.secondary = ratioFor(document.body, secondaryColor);
    results.sendBtn = ratioFor(document.getElementById('sendBtn'));

    const detailsPre = document.getElementById('detailsFilePreview');
    if (detailsPre) results.detailsFilePreview = ratioFor(detailsPre);

    const chatPre = document.querySelector('#messages pre');
    if (chatPre) results.chatPre = ratioFor(chatPre);

    const inlineCode = document.querySelector('#messages code:not(pre code)');
    if (inlineCode) results.inlineCode = ratioFor(inlineCode);

    const sticky = document.querySelector('.sticky-note');
    if (sticky) {
        const title = sticky.querySelector('.sticky-note-title');
        const content = sticky.querySelector('.sticky-note-content');
        results.stickyNote = ratioFor(content || title || sticky);
    }

    const mediaPlaceholder = document.querySelector('#mediaPlaceholder > div');
    if (mediaPlaceholder) results.mediaPlaceholder = ratioFor(mediaPlaceholder);

    const primaryBtn = document.querySelector('.primary-btn, .btn-primary');
    if (primaryBtn) results.primaryBtn = ratioFor(primaryBtn);

    return results;
}"""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _start_disposable_server():
    tmp = tempfile.TemporaryDirectory(prefix="pa-polish-e2e-", ignore_cleanup_errors=True)
    state = Path(tmp.name)
    data = state / "data"
    data.mkdir()
    workspace = state / "workspace"
    workspace.mkdir()
    (workspace / "sample.txt").write_text("Line 1: Hello Workspace\nLine 2: Audit Check\n", encoding="utf-8")

    env = {
        **os.environ,
        "PRIVATE_AGENT_DATA_DIR": str(data),
        "PRIVATE_AGENT_MEMORY_DIR": str(state / "memory"),
        "PRIVATE_AGENT_WORKSPACE": str(workspace),
        "PRIVATE_AGENT_API_TOKEN": "",
        "PRIVATE_AGENT_ALLOW_HOST_COMMANDS": "false",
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
    for _ in range(150):
        if proc.poll() is not None:
            log.close()
            raise RuntimeError("Server exited early: " + (state / "server.log").read_text(encoding="utf-8"))
        try:
            if requests.get(url + "/health", timeout=1).ok:
                return tmp, state, data, workspace, url, proc, log
        except requests.RequestException:
            pass
        time.sleep(0.2)
    proc.terminate()
    log.close()
    tmp.cleanup()
    raise RuntimeError("Server startup timeout")


def _stop_disposable_server(tmp, proc, log):
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    log.close()
    tmp.cleanup()


def _attach_diagnostics(page, base_url: str, allowed_error_urls: tuple[str, ...] = ()):
    console_errors: list[str] = []
    page_errors: list[str] = []
    http_errors: list[str] = []
    external_requests: list[str] = []

    def on_console(msg):
        if msg.type == "error":
            console_errors.append(msg.text)

    def on_pageerror(err):
        page_errors.append(str(err))

    def on_response(resp):
        if resp.status >= 400:
            if any(token in resp.url for token in allowed_error_urls):
                return
            http_errors.append(f"{resp.status} {resp.request.method} {resp.url}")

    def route_handler(route):
        req_url = route.request.url
        if not req_url.startswith(base_url + "/") and not req_url.startswith("data:") and not req_url.startswith("blob:"):
            external_requests.append(req_url)
            route.abort()
        else:
            route.continue_()

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("response", on_response)
    page.route("**/*", route_handler)
    return console_errors, page_errors, http_errors, external_requests


def _mock_models_route(page):
    page.route(
        "**/api/models",
        lambda route: route.fulfill(
            json={
                "models": [
                    {"id": "ollama/llama3.2", "name": "Llama 3.2 Local", "provider": "ollama"},
                    {"id": "nvidia/nemotron-3.5", "name": "Nemotron 3.5", "provider": "nvidia"},
                ]
            }
        ),
    )


class UiPolishE2ETests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp, cls.state, cls.data, cls.workspace, cls.url, cls.proc, cls.log = _start_disposable_server()

    @classmethod
    def tearDownClass(cls):
        _stop_disposable_server(cls.tmp, cls.proc, cls.log)

    def test_theme_boot_toggle_persistence_presets_and_custom_editor(self):
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(service_workers="block", viewport={"width": 1440, "height": 900})
            page = context.new_page()
            console_errors, page_errors, http_errors, external_reqs = _attach_diagnostics(page, self.url)
            _mock_models_route(page)

            page.goto(self.url, wait_until="domcontentloaded")
            page.evaluate("() => window.privateAgentReady")
            page.wait_for_function("() => typeof window.toggleTheme === 'function'")

            # 1. Default Dark load with empty localStorage
            assert page.evaluate("() => localStorage.getItem('private-agent-theme')") is None
            assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
            assert page.locator("body").evaluate("n => getComputedStyle(n).backgroundColor") == "rgb(22, 19, 15)"
            assert page.locator("#themeAccent").input_value() == "#bba780"

            # 2. #themeToggleBtn switches Dark -> Light, updates icon/label/aria-pressed, persists across reload
            toggle_btn = page.locator("#themeToggleBtn")
            expect(toggle_btn).to_be_visible()
            initial_pressed = toggle_btn.get_attribute("aria-pressed")
            initial_text = toggle_btn.inner_text().strip()
            toggle_btn.click()

            assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
            assert page.locator("body").evaluate("n => getComputedStyle(n).backgroundColor") == "rgb(247, 243, 234)"
            assert page.locator("#themeAccent").input_value() == "#806638"
            assert toggle_btn.get_attribute("aria-pressed") != initial_pressed
            assert toggle_btn.inner_text().strip() != initial_text

            page.reload(wait_until="domcontentloaded")
            page.evaluate("() => window.privateAgentReady")
            assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
            assert page.locator("body").evaluate("n => getComputedStyle(n).backgroundColor") == "rgb(247, 243, 234)"

            # Switch Light -> Dark and reload
            toggle_btn.click()
            assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
            assert page.locator("body").evaluate("n => getComputedStyle(n).backgroundColor") == "rgb(22, 19, 15)"
            page.reload(wait_until="domcontentloaded")
            page.evaluate("() => window.privateAgentReady")
            assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"

            # 3. applyThemeToCSS(theme, null) applies tokens without mutating localStorage
            stored_before = page.evaluate("() => localStorage.getItem('private-agent-theme')")
            page.evaluate(
                """() => applyThemeToCSS({
                    bg: '#222222', panel: '#333333', text: '#eeeeee', accent: '#aabbcc',
                    border: '#555555', success: '#88bb99', warning: '#ddbb77', error: '#dd9999'
                }, null)"""
            )
            assert page.locator("body").evaluate("n => getComputedStyle(n).backgroundColor") == "rgb(34, 34, 34)"
            assert page.evaluate("() => localStorage.getItem('private-agent-theme')") == stored_before

            # 4. Settings Modal: all 6 presets + updateCustomTheme() + hex readouts
            page.locator("#settingsOpenBtn").click()
            expect(page.locator("#settingsModal")).to_be_visible()

            for preset in ("light", "espresso", "bronze", "sand", "ember", "dark"):
                btn = page.locator(f".preset-btn[data-theme='{preset}']")
                expect(btn).to_be_visible()
                btn.click()
                assert page_errors == [], f"Preset {preset} triggered pageerror: {page_errors}"

            # Exercise custom color pickers & updateCustomTheme()
            for hex_id in ("themeBgHex", "themePanelHex", "themeTextHex", "themeAccentHex", "themeBorderHex", "themeSuccessHex"):
                expect(page.locator(f"#{hex_id}")).to_be_attached()
            page.locator("#themeBg").fill("#1a2026")
            page.locator("#themeBg").dispatch_event("change")
            page.locator("#themeAccent").fill("#4f86c6")
            page.locator("#themeAccent").dispatch_event("change")
            assert page.locator("#themeBgHex").inner_text().strip().lower() == "#1a2026"
            assert page.locator("#themeAccentHex").inner_text().strip().lower() == "#4f86c6"

            # Reset back to dark
            page.locator(".preset-btn[data-theme='dark']").click()
            page.keyboard.press("Escape")
            expect(page.locator("#settingsModal")).to_be_hidden()

            assert console_errors == [], f"Console errors: {console_errors}"
            assert page_errors == [], f"Page errors: {page_errors}"
            assert http_errors == [], f"HTTP errors: {http_errors}"
            assert external_reqs == [], f"External requests: {external_reqs}"
            browser.close()

    def test_service_worker_v22_activation_and_asset_parity(self):
        # Verify sw.js and index.html version parity statically and via live SW activation
        sw_text = (ROOT / "frontend" / "sw.js").read_text(encoding="utf-8")
        html_text = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
        assert "private-agent-workspace-v23" in sw_text, "Expected sw.js CACHE_NAME bumped to v23"
        for required_asset in ("/hermes.css", "/hermes.js", "/maus.css", "/rea.css", "/rea.js"):
            assert required_asset in sw_text, f"{required_asset} missing from sw.js STATIC_ASSETS"

        versioned_html = re.findall(r'(?:src|href)="([^"?]+\?v=\d+)"', html_text)
        assert versioned_html, "Expected versioned assets in index.html"
        for asset in versioned_html:
            assert f"'/{asset}'" in sw_text or f'"/{asset}"' in sw_text, f"Version mismatch: /{asset} not in sw.js"

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(service_workers="allow", viewport={"width": 1440, "height": 900})
            page = context.new_page()
            console_errors, page_errors, http_errors, external_reqs = _attach_diagnostics(page, self.url)

            page.goto(self.url, wait_until="load")
            page.evaluate("() => window.privateAgentReady")
            page.wait_for_function(
                """async () => {
                    if (!('serviceWorker' in navigator)) return false;
                    const reg = await navigator.serviceWorker.ready;
                    if (!reg || !reg.active) return false;
                    const keys = await caches.keys();
                    return keys.includes('private-agent-workspace-v23');
                }""",
                timeout=15000,
            )
            cache_keys = page.evaluate("async () => await caches.keys()")
            assert "private-agent-workspace-v23" in cache_keys
            assert "private-agent-workspace-v22" not in cache_keys

            # Reload under active SW and confirm default dark & no errors
            page.reload(wait_until="domcontentloaded")
            page.evaluate("() => window.privateAgentReady")
            assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
            assert page.locator("body").evaluate("n => getComputedStyle(n).backgroundColor") == "rgb(22, 19, 15)"

            assert console_errors == [], f"Console errors: {console_errors}"
            assert page_errors == [], f"Page errors: {page_errors}"
            assert http_errors == [], f"HTTP errors: {http_errors}"
            assert external_reqs == [], f"External requests: {external_reqs}"
            browser.close()

    def test_preservation_contrast_and_responsive_overflow(self):
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(service_workers="block", viewport={"width": 1440, "height": 900})
            page = context.new_page()
            console_errors, page_errors, http_errors, external_reqs = _attach_diagnostics(page, self.url)
            _mock_models_route(page)

            page.goto(self.url, wait_until="domcontentloaded")
            page.evaluate("() => window.privateAgentReady")

            # 1. Preservation: disabled & audit-unavailable invariants
            unavailable = page.locator("[data-audit-unavailable]")
            assert unavailable.count() == 7
            assert unavailable.evaluate_all("(nodes) => nodes.every(n => n.disabled && n.title && !n.hasAttribute('onclick'))")
            for disabled_id in ("orchRunPipelineBtn", "orchExecuteRouteBtn", "memoriesEnabledToggle", "skillsEnabledToggle"):
                loc = page.locator(f"#{disabled_id}")
                expect(loc).to_be_disabled()
                assert loc.get_attribute("title")
                assert loc.get_attribute("onclick") is None

            # 2. Preservation: Prompt Templates modal open -> Escape -> reopen
            page.locator("#creativeToolsBtn").click()
            expect(page.locator("#creativeDropdown")).to_be_visible()
            page.locator("#creativeDropdown button", has_text="Prompt templates").click()
            expect(page.locator("#promptModal")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.locator("#promptModal")).to_be_hidden()
            page.evaluate("() => openPromptTemplates()")
            expect(page.locator("#promptModal")).to_be_visible()
            page.locator("#promptModal .prompt-template-card").first.click()
            expect(page.locator("#promptModal")).to_be_hidden()
            assert "\n" in page.locator("#userInput").input_value()
            page.locator("#userInput").fill("")

            # 3. Preservation: Settings modal 8 tabs
            page.locator("#settingsOpenBtn").click()
            expect(page.locator("#settingsModal")).to_be_visible()
            for tab in SETTINGS_TABS:
                page.locator(f".settings-menu-item[data-settings-tab='{tab}']").click()
                expect(page.locator(f"#settings-{tab}")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.locator("#settingsModal")).to_be_hidden()

            # 4. Preservation: Details inspector 6 tabs + sync across views
            if page.locator("#detailsPanel.collapsed").count() > 0:
                page.locator("#shellInspectorToggle").click()
            expect(page.locator("#detailsPanel")).not_to_have_class(re.compile(r"\bcollapsed\b"))
            for tab_name, content_id in DETAILS_TABS:
                page.locator(f"#detailsTabBtn-{tab_name}").click()
                expect(page.locator(f"#{content_id}")).to_be_visible()
            page.locator("#detailsTabBtn-files").click()
            page.wait_for_function("() => document.getElementById('detailsFilesList').innerText.includes('sample.txt')")
            page.locator("#detailsFilesList").get_by_text("sample.txt").click()
            page.wait_for_function("() => document.getElementById('detailsFilePreview').innerText.includes('Hello Workspace')")
            page.locator("#shellInspectorToggle").click()
            expect(page.locator("#detailsPanel")).to_have_class(re.compile(r"\bcollapsed\b"))

            # 5. Preservation: Subagent drawer
            page.locator("#subagentDrawerToggle").click()
            expect(page.locator("#subagentDrawer")).to_be_visible()
            delegate_btn = page.locator("#subagentDelegateBtn")
            expect(delegate_btn).to_be_visible()
            assert delegate_btn.inner_text().strip() == "Create child"
            assert delegate_btn.get_attribute("onclick") == "submitSubagentChild()"
            page.locator("#subagentDrawer .drawer-header button").click()
            expect(page.locator("#subagentDrawer")).to_be_hidden()

            # 6. Preservation: Agent Workspace, Hermes overlays, MausBot overlay
            page.locator("button.nav-item", has_text="Agent Workspace").click()
            expect(page.locator("#agentWorkspace")).to_be_visible()
            page.locator("#agentWorkspace header button", has_text="Close workspace").click()
            expect(page.locator("#agentWorkspace")).to_be_hidden()

            page.locator("#shellMoreNav > summary").click()
            page.locator("#shellCommandCenterButton").click()
            expect(page.locator("#hermesOverlay")).to_be_visible()
            page.locator("#hermesOverlayClose").click()
            expect(page.locator("#hermesOverlay")).to_be_hidden()

            page.locator("#shellTeams > summary").click()
            page.locator("#mausNewBotBtn").click()
            expect(page.locator("#mausOverlay")).to_be_visible()
            page.locator("#mausOverlayClose").click()
            expect(page.locator("#mausOverlay")).to_be_hidden()

            # Seed chat code block + sticky note for contrast audit
            page.evaluate(
                """() => {
                    appendMessage(marked.parse('Inline `token_check` and:\\n\\n```js\\nconst contrastOk = true;\\n```'), 'agent', true);
                }"""
            )
            page.evaluate("() => switchTab('notes-tasks')")
            page.locator("#noteTitle").fill("Contrast Note")
            page.locator("#noteContent").fill("Verify luminance ratio in both themes.")
            page.locator("button[onclick='addNote()']").click()
            page.wait_for_function("() => document.querySelectorAll('.sticky-note').length >= 1")

            # 7. Contrast audit (>= 4.5:1) & Responsive overflow across all 7 views in BOTH Dark and Light
            for theme in ("dark", "light"):
                page.evaluate("(t) => applyPresetTheme(t)", theme)
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == theme

                # Check contrast on Chat + Notes + Details preview
                page.evaluate("() => switchTab('chat')")
                ratios = page.evaluate(CONTRAST_SCRIPT)
                for key, val in ratios.items():
                    if val is not None:
                        assert val >= 4.5, f"{theme} contrast failure on {key}: {val:.2f} < 4.5 ({ratios})"

                page.evaluate("() => switchTab('notes-tasks')")
                note_ratios = page.evaluate(CONTRAST_SCRIPT)
                assert note_ratios["stickyNote"] is not None and note_ratios["stickyNote"] >= 4.5, (
                    f"{theme} sticky note contrast failure: {note_ratios}"
                )

                # Responsive overflow at Desktop (1440x900) and Mobile (390x844) across all 7 views
                for width, height in ((1440, 900), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    for route_slug, view_id in VIEWS:
                        page.evaluate("(r) => switchTab(r)", route_slug)
                        expect(page.locator(f"#{view_id}")).to_be_visible()
                        overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
                        assert not overflow, f"Horizontal overflow detected in theme={theme}, viewport={width}x{height}, view={route_slug}"

            assert console_errors == [], f"Console errors: {console_errors}"
            assert page_errors == [], f"Page errors: {page_errors}"
            assert http_errors == [], f"HTTP errors: {http_errors}"
            assert external_reqs == [], f"External requests: {external_reqs}"
            browser.close()

    def test_interactive_e2e_all_views_and_controls(self):
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(service_workers="block", viewport={"width": 1440, "height": 900})
            page = context.new_page()
            console_errors, page_errors, http_errors, external_reqs = _attach_diagnostics(page, self.url)
            page.on("dialog", lambda d: d.accept())
            _mock_models_route(page)

            # Mock /api/compare and SSE /api/chat for deterministic Model Compare + Synthesis E2E
            page.route(
                "**/api/compare",
                lambda route: route.fulfill(
                    json={
                        "id": "cmp-e2e-1",
                        "prompt": "Compare two approaches",
                        "model_a": "ollama/llama3.2",
                        "model_b": "nvidia/nemotron-3.5",
                        "response_a": "Response A: concise and accurate.",
                        "response_b": "Response B: detailed breakdown.",
                    }
                ),
            )
            page.route(
                "**/api/chat",
                lambda route: route.fulfill(
                    status=200,
                    content_type="text/event-stream",
                    body=(
                        'data: {"content":"VERDICT: MODEL_A\\n","done":false}\n\n'
                        'data: {"final_response":"VERDICT: MODEL_A\\nREASONS:\\n- Concise and accurate","done":true}\n\n'
                    ),
                ),
            )

            research_payloads = []

            def handle_research_start(route):
                research_payloads.append(route.request.post_data_json)
                route.fulfill(json={"task_id": "res-e2e-1", "status": "running"})

            page.route("**/api/research/start", handle_research_start)
            page.route(
                "**/api/research/status/res-e2e-1",
                lambda route: route.fulfill(
                    json={
                        "id": "res-e2e-1",
                        "query": "E2E topic",
                        "status": "completed",
                        "report": "# E2E Report\n\nComplete.",
                        "progress": ["Done"],
                    }
                ),
            )

            page.goto(self.url, wait_until="domcontentloaded")
            page.evaluate("() => window.privateAgentReady")

            # 1. Chat View: Model picker, Tools dropdown, Mode toggle, Personality menu, Slash /context
            page.locator(".active-model-indicator").click()
            expect(page.locator("#modelDropdown")).to_be_visible()
            page.locator("#modelSearchInput").fill("Llama")
            page.locator("#modelRefresh").click()
            page.locator(".model-item-row", has_text="Llama 3.2").first.click()
            assert "llama3.2" in page.evaluate("() => window.selectedModelId")

            page.locator("#creativeToolsBtn").click()
            page.locator("#webSearchToggle").click()
            assert page.locator("#webSearchToggle").get_attribute("aria-pressed") == "true"
            page.keyboard.press("Escape")

            page.locator("#chatModeBtn").click()
            assert page.locator("#chatModeBtn").get_attribute("aria-pressed") == "true"
            page.locator("#agentModeBtn").click()
            assert page.locator("#agentModeBtn").get_attribute("aria-pressed") == "true"

            page.locator("#hermesPersonalityBtn").click()
            expect(page.locator("#hermesPersonalityMenu")).to_be_visible()
            page.locator("#userInput").fill("/context")
            page.locator("#userInput").press("Enter")
            # Selected mock model is ollama/llama3.2; backend context window for ollama ids is 32,768.
            page.wait_for_function("() => document.getElementById('messages').innerText.includes('32,768')")

            # Send icon stays fa-arrow-up even when #userInput is empty
            assert "fa-arrow-up" in (page.locator("#sendIcon").get_attribute("class") or "")

            # 2. Media Studio View: modes, select, aspect chips, inputs, gallery refresh
            page.evaluate("() => switchTab('media-studio')")
            page.locator("#modeVideoBtn").click()
            page.locator("#modeImageBtn").click()
            page.locator("#mediaModelSelect").select_option("black-forest-labs/flux.1-schnell")
            page.locator(".aspect-chip[data-ratio='1:1']").click()
            page.locator("#mediaPromptInput").fill("Warm parchment studio desk")
            page.locator("#mediaNegativePromptInput").fill("blurry")
            page.locator("button[onclick='loadMediaGallery()']").click()

            # 3. Model Compare View: blind + synthesis SSE parsing + vote + reset
            page.evaluate("() => switchTab('compare')")
            page.locator("#compareModelA").select_option("ollama/llama3.2")
            page.locator("#compareModelB").select_option("nvidia/nemotron-3.5")
            if not page.locator("#compareSynthesisMode").is_checked():
                page.locator("#compareSynthesisMode").locator("..").click()
            page.locator("#comparePrompt").fill("Compare two approaches")
            page.locator("button[onclick='runComparison()']").click()
            expect(page.locator("#compareGrid")).to_be_visible()
            expect(page.locator("#synthesisResult")).to_be_visible()
            page.wait_for_function(
                "() => document.getElementById('synthesisContent').innerText.includes('Model A Wins')"
            )
            page.locator("button[onclick=\"submitVote('left')\"]").click()
            expect(page.locator("#revealedBanner")).to_be_visible()
            page.locator("button[onclick='resetComparison()']").click()
            expect(page.locator("#compareGrid")).to_be_hidden()

            # 4. Orchestration & Models View
            page.evaluate("() => switchTab('orchestrator')")
            page.locator("button[onclick='refreshModelCatalogUI()']").click()
            page.locator("#orchTabRouterBtn").click()
            page.locator("#orchTaskInput").fill("Write a Python JSON parser")
            page.locator("button[onclick='testTaskRoutingUI()']").click()
            expect(page.locator("#orchRoutingResultCard")).to_be_visible()
            page.locator("#orchTabPipelineBtn").click()
            expect(page.locator("#orchRunPipelineBtn")).to_be_disabled()
            page.locator("button[onclick='unloadActiveModelUI()']").click()

            # 5. Documents View: Files CRUD + Sessions + Research depth
            page.evaluate("() => switchTab('documents')")
            page.locator("button[onclick='createNewDocument()']").click()
            page.locator("#docTitle").fill("E2E Doc")
            page.locator("#docEditor").fill("Initial E2E body")
            with page.expect_response(lambda r: r.url.endswith("/api/documents") and r.request.method == "POST"):
                page.locator("button[onclick='saveDocument()']").click()
            page.locator("button[onclick='duplicateDocument()']").click()
            expect(page.locator("#docTitle")).to_have_value("E2E Doc copy")
            with page.expect_response(lambda r: r.url.endswith("/api/documents") and r.request.method == "POST"):
                page.locator("button[onclick='saveDocument()']").click()
            page.locator("#deleteDocBtn").click()

            page.locator("#docTabsBar .tab[data-tab='sessions']").click()
            page.locator("#sessionSearchInput").fill("test")
            page.locator("#sessionDateFilter").select_option("week")
            page.locator("#sessionModelFilter").select_option("nvidia")
            page.locator("button[onclick='clearSessionSearch()']").click()

            page.locator("#docTabsBar .tab[data-tab='research']").click()
            page.locator("button[onclick='startNewResearch()']").click()
            page.locator("#researchQueryInput").fill("E2E topic")
            page.locator("#researchDepth").select_option("deep")
            page.locator("button[onclick='startResearch()']").click()
            expect(page.locator("#researchReportPanel")).to_be_visible(timeout=10000)
            assert research_payloads and research_payloads[0].get("depth") == "deep"

            # 6. Notes & Tasks View: CRUD
            page.evaluate("() => switchTab('notes-tasks')")
            page.locator(".color-dot.blue").click()
            page.locator("#noteTitle").fill("E2E Note")
            page.locator("#noteContent").fill("Saved via E2E")
            page.locator("button[onclick='addNote()']").click()
            page.wait_for_function("() => document.getElementById('notesGrid').innerText.includes('E2E Note')")
            page.locator(".sticky-note button[title='Delete note']").first.click()

            page.locator("#taskInput").fill("E2E Task")
            page.locator("#taskPriority").select_option("high")
            page.locator("button[onclick='addTask()']").click()
            page.wait_for_function("() => document.getElementById('tasksList').innerText.includes('E2E Task')")
            page.locator("#tasksList input[type='checkbox']").first.click()
            page.locator("#tasksList .delete-task-btn, #tasksList button").last.click()

            # 7. Memory & Skills View: Add, Search, Select mode, Tidy, Audit, Settings slider, Profile & Env
            page.evaluate("() => switchTab('memory-skills')")
            page.locator(".brain-tab[data-brain-tab='add']").click()
            page.locator("#manualMemoryInput").fill("E2E remembers dark mode")
            page.locator("#manualMemoryInput").press("Enter")
            page.wait_for_function("() => document.getElementById('brainMemoriesListContainer').innerText.includes('E2E remembers dark mode')")

            page.locator("#memorySearchInput").fill("E2E")
            page.locator("#memorySortSelect").select_option("oldest")
            page.locator("#brainMemoriesPanel .select-btn-action").click()
            page.locator("button[onclick='tidyMemories()']").click()
            page.locator("#memorySearchInput").fill("")

            page.locator(".brain-tab[data-brain-tab='add']").click()
            page.locator("#manualSkillTitle").fill("e2e-skill")
            page.locator("#manualSkillWhen").fill("When running E2E")
            page.locator("#manualSkillHow").fill("Run pytest")
            page.locator("#manualSkillTags").fill("e2e,qa")
            page.locator("button[onclick='submitManualSkill()']").click()
            page.wait_for_function("() => document.getElementById('brainSkillsListContainer').innerText.includes('e2e-skill')")

            page.locator("#skillsSearchInput").fill("e2e")
            page.locator("#skillsCategorySelect").select_option("all")
            page.locator("#brainSkillsPanel .select-btn-action").click()
            page.locator("button[onclick='auditAllSkills()']").click()
            assert "optimal health" not in page.locator("body").inner_text().lower()

            page.locator(".brain-tab[data-brain-tab='settings']").click()
            page.locator("#settingMaxSkillsPerRequest").fill("5")
            page.locator("#settingMinConfidence").fill("75")
            page.locator("#settingMinConfidence").dispatch_event("input")
            assert "75" in page.locator("#settingConfidenceLabel").inner_text()

            page.locator(".brain-tab[data-brain-tab='systemFiles']").click()
            expect(page.locator("#userMdPreview")).to_be_visible()
            expect(page.locator("#memoryMdPreview")).to_be_visible()

            # 8. Details Inspector: switchTab('memory-skills') fix + Tasks/Curated memory
            page.evaluate("() => switchTab('chat')")
            if page.locator("#detailsPanel.collapsed").count() > 0:
                page.locator("#shellInspectorToggle").click()
            page.locator("#detailsTabBtn-memory").click()
            page.locator("button.details-view-all-btn").click()
            expect(page.locator("#memorySkillsView")).to_be_visible()
            expect(page.locator(".nav-item[data-tab='memory-skills']")).to_have_class(re.compile(r"\bactive\b"))

            page.locator("#detailsTabBtn-tasks").click()
            page.locator("#detailsTaskInput").fill("Inspector Task")
            page.locator("#detailsTaskInput").press("Enter")
            page.wait_for_function("() => document.getElementById('detailsTasksList').innerText.includes('Inspector Task')")
            # Each view has its own synced .details-panel-toggle-btn; #shellInspectorToggle
            # lives in the (now hidden) chat header, so use this view's toggle.
            page.locator("#memorySkillsView .details-panel-toggle-btn").click()

            # 9. Settings Modal: logs path cleanup + toolset sync + schedules
            page.locator("#settingsOpenBtn").click()
            page.locator(".settings-menu-item[data-settings-tab='credentials']").click()
            assert "C:/Users/SKV/" not in page.locator("#settings-credentials").inner_text()
            page.locator(".settings-menu-item[data-settings-tab='tools']").click()
            page.locator("#toolSet_tts").locator("..").click()
            page.keyboard.press("Escape")

            # 10. Subagent Drawer inputs (drawer toggle lives in the chat header)
            page.evaluate("() => switchTab('chat')")
            page.locator("#subagentDrawerToggle").click()
            page.locator("#subagentRoleInput").fill("qa-helper")
            page.locator("#subagentGoalInput").fill("Inspect logs")
            page.locator("#subagentCallsInput").fill("3")
            page.locator("#subagentSecondsInput").fill("45")
            page.locator("#subagentDrawer .drawer-header button").click()

            assert console_errors == [], f"Console errors: {console_errors}"
            assert page_errors == [], f"Page errors: {page_errors}"
            assert http_errors == [], f"HTTP errors: {http_errors}"
            assert external_reqs == [], f"External requests: {external_reqs}"
            browser.close()
