r"""Headless E2E, Glassmorphism, Transition & Codex Harness Verification Suite.

Launches an isolated FastAPI backend (with temporary PRIVATE_AGENT_DATA_DIR so
user data/ is untouched) + Vite preview proxy, verifies real API integration,
always-visible chat composer geometry across 1440x900, 900x800 (side pane),
and 390x844 (mobile), computed glassmorphism, compositor-only transitions,
prefers-reduced-motion, and real backend interactive workflows.

Run from repo root:
    .\.venv\Scripts\python.exe web-ui\tests\e2e_verify.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
SCREENSHOT_DIR = Path(__file__).resolve().parent / "screenshots"

DESKTOP_VP = {"width": 1440, "height": 900}
SIDEPANE_VP = {"width": 978, "height": 901}
MOBILE_VP = {"width": 390, "height": 844}


def log(msg: str) -> None:
    print(f"[e2e_verify] {msg}", flush=True)


def allocate_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def resolve_npm() -> str:
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        raise RuntimeError("Could not find npm or npm.cmd")
    return npm_cmd


def wait_for_url(url: str, proc: subprocess.Popen[str], timeout_s: float = 25.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"Process exited prematurely ({proc.returncode}):\n{out}")
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def terminate_tree(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is None:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                text=True,
                check=False,
            )
        else:
            proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    if proc.stdout:
        try:
            proc.stdout.close()
        except OSError:
            pass


def launch_browser(p: Any) -> Browser:
    for ch in ("chrome", "msedge", None):
        try:
            kw: dict[str, Any] = {"headless": True}
            if ch:
                kw["channel"] = ch
            return p.chromium.launch(**kw)
        except Exception:
            continue
    raise RuntimeError("No Chromium browser available")


def assert_composer_always_visible(page: Page, label: str) -> None:
    metrics = page.evaluate(
        """() => {
            const c = document.querySelector('.codex-composer');
            const ta = document.querySelector('textarea.codex-composer__textarea');
            const send = document.querySelector('.codex-composer__send');
            if (!c || !ta || !send) return { missing: true };
            const cr = c.getBoundingClientRect();
            const tr = ta.getBoundingClientRect();
            const sr = send.getBoundingClientRect();
            return {
                missing: false,
                ih: window.innerHeight,
                iw: window.innerWidth,
                sw: document.documentElement.scrollWidth,
                composerTop: cr.top,
                composerBottom: cr.bottom,
                taHeight: tr.height,
                sendHeight: sr.height,
                sendBottom: sr.bottom
            };
        }"""
    )
    assert not metrics["missing"], f"[{label}] Composer elements missing"
    assert metrics["sw"] <= metrics["iw"], (
        f"[{label}] Horizontal overflow: scrollWidth={metrics['sw']} > innerWidth={metrics['iw']}"
    )
    assert metrics["composerTop"] >= 0, f"[{label}] Composer clipped above viewport: {metrics}"
    assert metrics["composerBottom"] <= metrics["ih"] + 1, (
        f"[{label}] Composer pushed below viewport ({metrics['composerBottom']} > {metrics['ih']})"
    )
    assert metrics["sendBottom"] <= metrics["ih"] + 1, (
        f"[{label}] Send button pushed below viewport ({metrics['sendBottom']} > {metrics['ih']})"
    )
    assert metrics["taHeight"] >= 40, f"[{label}] Textarea too small: {metrics['taHeight']}"


def run_geometry_audit(page: Page, label: str) -> None:
    issues = page.evaluate(
        """() => {
            const issues = [];
            if (document.documentElement.scrollWidth > window.innerWidth) {
                issues.push(`Horizontal overflow: scrollWidth=${document.documentElement.scrollWidth} > innerWidth=${window.innerWidth}`);
            }

            const hasHiddenAncestor = (el) => {
                let cur = el;
                while (cur && cur !== document.body && cur !== document.documentElement) {
                    const cs = window.getComputedStyle(cur);
                    if (cs.display === 'none' || cs.visibility === 'hidden') return true;
                    cur = cur.parentElement;
                }
                return false;
            };

            const visible = (el) => {
                if (hasHiddenAncestor(el)) return false;
                const cs = window.getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            };

            const getClippedRect = (el) => {
                const r = el.getBoundingClientRect();
                let left = r.left, top = r.top, right = r.right, bottom = r.bottom;
                let parent = el.parentElement;
                while (parent && parent !== document.body && parent !== document.documentElement) {
                    const ps = window.getComputedStyle(parent);
                    const ox = ps.overflowX, oy = ps.overflowY;
                    if (ox === 'hidden' || ox === 'clip' || ox === 'auto' || ox === 'scroll' ||
                        oy === 'hidden' || oy === 'clip' || oy === 'auto' || oy === 'scroll') {
                        const pr = parent.getBoundingClientRect();
                        left = Math.max(left, pr.left);
                        top = Math.max(top, pr.top);
                        right = Math.min(right, pr.right);
                        bottom = Math.min(bottom, pr.bottom);
                    }
                    parent = parent.parentElement;
                }
                if (right - left < 2 || bottom - top < 2) return null;
                return { left, top, right, bottom };
            };

            const openDialogs = Array.from(document.querySelectorAll('[role="dialog"]')).filter(visible);
            const scope = openDialogs.length ? openDialogs[openDialogs.length - 1] : document.body;

            const interactive = Array.from(scope.querySelectorAll('button, input, textarea, select')).filter((el) => {
                if (!visible(el)) return false;
                const c = getClippedRect(el);
                if (!c) return false;
                return c.right > 0 && c.left < window.innerWidth && c.bottom > 0 && c.top < window.innerHeight;
            }).map((el) => ({
                el,
                r: getClippedRect(el),
                name: `<${el.tagName.toLowerCase()}> "${(el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 32)}"`
            }));

            for (let i = 0; i < interactive.length; i++) {
                for (let j = i + 1; j < interactive.length; j++) {
                    const a = interactive[i], b = interactive[j];
                    if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
                    const ix = Math.max(0, Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left));
                    const iy = Math.max(0, Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top));
                    if (ix > 4 && iy > 4 && ix * iy > 20) {
                        issues.push(`Overlap (${Math.round(ix)}x${Math.round(iy)}): ${a.name} vs ${b.name}`);
                    }
                }
            }
            return issues;
        }"""
    )
    assert not issues, f"[{label}] Geometry audit failed:\n  - " + "\n  - ".join(issues)


def inspect_glass_and_transitions(page: Page, theme_name: str) -> None:
    actual = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    assert actual == theme_name, f"Expected data-theme={theme_name!r}, got {actual!r}"

    samples = page.evaluate(
        """() => {
            const results = [];
            const glassEls = Array.from(document.querySelectorAll('.glass-surface')).filter((el) => {
                const s = window.getComputedStyle(el);
                const r = el.getBoundingClientRect();
                return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0;
            }).slice(0, 5);
            for (const el of glassEls) {
                const s = window.getComputedStyle(el);
                results.push({
                    kind: 'glass',
                    cls: String(el.className),
                    bg: s.backgroundColor,
                    blur: s.backdropFilter || s.webkitBackdropFilter || '',
                    tp: s.transitionProperty,
                    td: s.transitionDuration
                });
            }
            for (const sel of ['.btn-primary', '.btn-ghost', '.codex-mode-btn', '.codex-thread-item']) {
                const el = document.querySelector(sel);
                if (!el) continue;
                const s = window.getComputedStyle(el);
                results.push({
                    kind: 'transition',
                    cls: sel,
                    tp: s.transitionProperty,
                    td: s.transitionDuration
                });
            }
            return results;
        }"""
    )

    glass = [r for r in samples if r["kind"] == "glass"]
    assert glass, "No visible .glass-surface elements sampled"
    for g in glass:
        assert "rgba(" in g["bg"], f"Expected translucent rgba bg on {g['cls']}, got {g['bg']}"
        m = re.search(r"blur\(([\d.]+)px\)", g["blur"])
        assert m and float(m.group(1)) >= 10.0, f"Expected blur >= 10px on {g['cls']}, got {g['blur']}"

    trans = [r for r in samples if r["kind"] == "transition"]
    assert trans, "No transition elements sampled"
    for t in trans:
        assert t["tp"] not in ("all", "none", ""), f"Invalid transition-property on {t['cls']}: {t['tp']}"
        dur = max(float(x.strip().rstrip("s")) for x in t["td"].split(","))
        assert 0.1 <= dur <= 0.5, f"Unexpected transition duration on {t['cls']}: {t['td']}"


def inspect_reduced_motion(page: Page) -> None:
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_timeout(100)
    td = page.evaluate("() => window.getComputedStyle(document.querySelector('.codex-composer')).transitionDuration")
    dur = max(float(x.strip().rstrip("s")) for x in td.split(","))
    assert dur <= 0.01, f"Expected reduced-motion transitionDuration <= 0.01s, got {td}"
    page.emulate_media(reduced_motion="no-preference")


def main() -> int:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    backend_port = allocate_free_port()
    frontend_port = allocate_free_port()
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}/"

    with tempfile.TemporaryDirectory() as tmp_data_dir:
        backend_env = {
            **os.environ,
            "PRIVATE_AGENT_DATA_DIR": tmp_data_dir,
            "PYTHONUNBUFFERED": "1",
        }
        backend_cmd = [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.api.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(backend_port),
        ]
        log(f"Starting FastAPI backend on {backend_url}...")
        backend_proc = subprocess.Popen(
            backend_cmd,
            cwd=str(REPO_ROOT),
            env=backend_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
        )

        frontend_env = {
            **os.environ,
            "PRIVATE_AGENT_BACKEND_URL": backend_url,
        }
        frontend_cmd = [
            resolve_npm(),
            "--prefix",
            "web-ui",
            "run",
            "preview",
            "--",
            "--host",
            "127.0.0.1",
            "--port",
            str(frontend_port),
            "--strictPort",
        ]
        log(f"Starting Vite preview proxy on {frontend_url} -> {backend_url}...")
        frontend_proc = subprocess.Popen(
            frontend_cmd,
            cwd=str(REPO_ROOT),
            env=frontend_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
        )

        errors: list[str] = []
        try:
            wait_for_url(f"{backend_url}/health", backend_proc, timeout_s=25.0)
            wait_for_url(frontend_url, frontend_proc, timeout_s=25.0)
            log("Both backend and frontend preview ready (HTTP 200).")

            with sync_playwright() as p:
                browser = launch_browser(p)
                try:
                    ctx = browser.new_context(viewport=DESKTOP_VP, accept_downloads=True)
                    page = ctx.new_page()
                    page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
                    page.on(
                        "console",
                        lambda msg: errors.append(f"console.{msg.type}: {msg.text}")
                        if msg.type == "error"
                        else None,
                    )
                    page.on(
                        "response",
                        lambda res: errors.append(f"HTTP {res.status}: {res.url}")
                        if res.status >= 400 and not res.url.endswith("workspace-evidence")
                        else None,
                    )

                    navigating = False
                    page.on(
                        "requestfailed",
                        lambda req: None
                        if ("ERR_ABORTED" in str(req.failure) and (navigating or "/stream" in req.url))
                        else errors.append(f"requestfailed: {req.url} ({req.failure})"),
                    )

                    page.goto(frontend_url, wait_until="domcontentloaded")
                    page.locator(".codex-composer__textarea").wait_for(state="visible", timeout=10000)

                    # Verify backend connected status pill
                    page.get_by_text("Connected").first.wait_for(state="visible", timeout=15000)
                    assert_composer_always_visible(page, "desktop:initial")
                    run_geometry_audit(page, "desktop:initial")
                    inspect_glass_and_transitions(page, "dark")
                    page.screenshot(path=str(SCREENSHOT_DIR / "codex_desktop_dark.png"))

                    # Exercise Terminal Command Approval flow against real FastAPI backend
                    page.get_by_role("button", name=re.compile(r"^Terminal$", re.I)).click()
                    ta = page.locator("textarea.codex-composer__textarea")
                    ta.fill("echo codex_harness_verified")
                    page.locator("button.codex-composer__send").click()

                    approve_btn = page.get_by_role("button", name=re.compile(r"Approve & Run", re.I)).first
                    approve_btn.wait_for(state="visible", timeout=8000)
                    page.screenshot(path=str(SCREENSHOT_DIR / "codex_desktop_approval.png"))
                    approve_btn.click()
                    page.get_by_text("codex_harness_verified").nth(1).wait_for(state="visible", timeout=8000)

                    # Exercise slash command (/help) against real backend
                    page.get_by_role("button", name=re.compile(r"^Terminal$", re.I)).click()
                    ta.fill("/help")
                    page.locator("button.codex-composer__send").click()
                    page.wait_for_timeout(800)

                    # Exercise Workbench tabs (Files & Diff & Trace)
                    page.get_by_role("tab", name=re.compile(r"Files", re.I)).click()
                    page.locator(".workbench-file-row").first.wait_for(state="visible", timeout=6000)
                    page.locator(".workbench-file-row button", has_text="Attach").first.click()
                    page.locator(".codex-file-chip--removable").first.wait_for(state="visible", timeout=4000)
                    page.get_by_role("tab", name=re.compile(r"Diff", re.I)).click()
                    page.wait_for_timeout(150)

                    # Exercise Settings Modal & Light Theme (Frosted Ice)
                    page.get_by_role("button", name=re.compile(r"Models & API", re.I)).click()
                    page.locator(".settings-modal").wait_for(state="visible", timeout=4000)
                    page.get_by_role("button", name=re.compile(r"Frosted Ice", re.I)).click()
                    page.wait_for_timeout(200)
                    inspect_glass_and_transitions(page, "light")
                    page.keyboard.press("Escape")
                    page.locator(".settings-modal").wait_for(state="hidden", timeout=4000)
                    page.screenshot(path=str(SCREENSHOT_DIR / "codex_desktop_light.png"))

                    # Toggle back to Dark Obsidian Glass & verify Command Palette
                    page.get_by_role("button", name=re.compile(r"Toggle theme", re.I)).click()
                    page.wait_for_timeout(150)
                    page.keyboard.press("Control+k")
                    page.locator(".command-palette").wait_for(state="visible", timeout=4000)
                    page.keyboard.press("Escape")
                    page.locator(".command-palette").wait_for(state="hidden", timeout=4000)

                    # Verify Task Run (durable_execute) creates a real run in backend AND reload works cleanly
                    # when /api/runs?summary=true returns real rows (which omit `model`!)
                    page.get_by_role("button", name=re.compile(r"^Task Run$", re.I)).click()
                    ta.fill("Inspect workspace layout for durable run summary check")
                    page.locator("button.codex-composer__send").click()
                    page.locator(".codex-run-card").wait_for(state="visible", timeout=8000)

                    # Reload with non-empty runs.sqlite3 (critical regression test for summary rows & workspace_files objects)
                    navigating = True
                    page.reload(wait_until="domcontentloaded")
                    navigating = False
                    page.locator(".codex-composer__textarea").wait_for(state="visible", timeout=10000)
                    page.get_by_text("Connected").first.wait_for(state="visible", timeout=10000)
                    page.locator(".codex-run-item").first.wait_for(state="visible", timeout=6000)

                    # Verify fresh Side-Pane load (978x901) has zero Workbench overlap and composer visible!
                    sp_ctx = browser.new_context(viewport=SIDEPANE_VP)
                    sp_page = sp_ctx.new_page()
                    sp_page.on("pageerror", lambda err: errors.append(f"sidepane pageerror: {err}"))
                    sp_page.goto(frontend_url, wait_until="domcontentloaded")
                    sp_page.locator(".codex-composer__textarea").wait_for(state="visible", timeout=10000)
                    sp_page.get_by_text("Connected").first.wait_for(state="visible", timeout=10000)
                    assert_composer_always_visible(sp_page, "sidepane-fresh-978x901")
                    run_geometry_audit(sp_page, "sidepane-fresh-978x901")
                    sp_page.screenshot(path=str(SCREENSHOT_DIR / "codex_sidepane_dark.png"))
                    sp_ctx.close()

                    # Verify Mobile width (390x844) keeps composer visible above fold & zero overflow!
                    page.set_viewport_size(MOBILE_VP)
                    page.wait_for_timeout(250)
                    assert_composer_always_visible(page, "mobile-390x844")
                    run_geometry_audit(page, "mobile-390x844")
                    page.screenshot(path=str(SCREENSHOT_DIR / "codex_mobile_dark.png"))

                    # Reduced motion check
                    inspect_reduced_motion(page)

                    assert not errors, "Runtime/network errors detected:\n  - " + "\n  - ".join(errors)
                    ctx.close()
                except Exception:
                    try:
                        page.screenshot(path=str(SCREENSHOT_DIR / "codex_failure_debug.png"))
                    except Exception:
                        pass
                    try:
                        log(f"Failure debug URL={page.url} body={page.locator('body').inner_text(timeout=1500)[:800]!r}")
                    except Exception:
                        pass
                    if errors:
                        log("Collected runtime/network errors:\n  - " + "\n  - ".join(errors))
                    raise
                finally:
                    browser.close()
        finally:
            terminate_tree(frontend_proc)
            terminate_tree(backend_proc)

    log("ALL CODEX HARNESS E2E, GLASSMORPHISM & BACKEND CHECKS PASSED (0 errors).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
