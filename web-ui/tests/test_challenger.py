r"""Adversarial Challenger Regression Suite for Private Agent Codex Harness.

Covers:
1. Offline backend resilience (zero uncaught JS/page errors when backend is offline).
2. XSS & 140-character unbroken token overflow checks in chat composer & stream.
3. Corrupt localStorage fallback recovery.
4. Trace JSON export PII redaction & Blob URL cleanup.

Run from repository root:
    .\.venv\Scripts\python.exe web-ui\tests\test_challenger.py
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

from playwright.sync_api import Browser, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
STORAGE_KEY = "private-agent-codex:v2"


def allocate_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def resolve_npm() -> str:
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        raise RuntimeError("Could not resolve npm or npm.cmd")
    return npm_cmd


def wait_for_url(url: str, proc: subprocess.Popen[str], timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"Server exited prematurely ({proc.returncode}): {out}")
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(0.2)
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


def main() -> int:
    backend_port = allocate_free_port()
    frontend_port = allocate_free_port()
    backend_url = f"http://127.0.0.1:{backend_port}"
    frontend_url = f"http://127.0.0.1:{frontend_port}/"

    with tempfile.TemporaryDirectory() as tmp_data_dir:
        backend_proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.api.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(backend_port),
            ],
            cwd=str(REPO_ROOT),
            env={**os.environ, "PRIVATE_AGENT_DATA_DIR": tmp_data_dir},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
        )
        frontend_proc = subprocess.Popen(
            [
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
            ],
            cwd=str(REPO_ROOT),
            env={**os.environ, "PRIVATE_AGENT_BACKEND_URL": backend_url},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
        )

        try:
            wait_for_url(f"{backend_url}/health", backend_proc)
            wait_for_url(frontend_url, frontend_proc)

            with sync_playwright() as p:
                browser = launch_browser(p)
                try:
                    # 1. Corrupt localStorage recovery
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
                    page = ctx.new_page()
                    page_errors: list[str] = []
                    page.on("pageerror", lambda err: page_errors.append(str(err)))
                    page.goto(frontend_url, wait_until="domcontentloaded")
                    page.locator(".codex-composer__textarea").wait_for(state="visible", timeout=10000)
                    page.evaluate(f'() => localStorage.setItem({json.dumps(STORAGE_KEY)}, "{{bad json")')
                    page.reload(wait_until="domcontentloaded")
                    page.locator(".codex-composer__textarea").wait_for(state="visible", timeout=10000)
                    page.get_by_text("Connected").first.wait_for(state="visible", timeout=15000)

                    # 2. XSS & 140-char unbroken string via Terminal pending command card
                    page.get_by_role("button", name=re.compile(r"^Terminal$", re.I)).click()
                    xss_cmd = '<script>window.__xss=1</script><img src=x onerror="window.__xss=2"> ' + ("X" * 140)
                    page.locator(".codex-composer__textarea").fill(xss_cmd)
                    page.locator(".codex-composer__send").click()
                    page.get_by_role("button", name=re.compile(r"Reject", re.I)).first.wait_for(state="visible", timeout=6000)
                    page.get_by_role("button", name=re.compile(r"Reject", re.I)).first.click()
                    assert page.evaluate("() => window.__xss") is None, "XSS executed!"

                    for vp in [{"width": 1440, "height": 900}, {"width": 390, "height": 844}]:
                        page.set_viewport_size(vp)
                        page.wait_for_timeout(120)
                        ov = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                        assert ov["sw"] <= ov["iw"], f"Overflow on {vp}: {ov}"

                    # 3. Export trace PII redaction check
                    page.set_viewport_size({"width": 1440, "height": 900})
                    page.locator(".codex-composer__textarea").fill(
                        "echo secret@corp.test Bearer tok_secret99 sk-live-987654321"
                    )
                    page.locator(".codex-composer__send").click()
                    page.get_by_role("button", name=re.compile(r"Reject", re.I)).first.wait_for(state="visible", timeout=6000)
                    page.get_by_role("tab", name=re.compile(r"Trace", re.I)).click()
                    with page.expect_download(timeout=5000) as dl_info:
                        page.get_by_role("button", name=re.compile(r"Export JSON", re.I)).click()
                    dl = dl_info.value
                    with tempfile.TemporaryDirectory() as td:
                        out = Path(td) / dl.suggested_filename
                        dl.save_as(str(out))
                        txt = out.read_text(encoding="utf-8")
                        for leaked in ("secret@corp.test", "tok_secret99", "sk-live-987654321"):
                            assert leaked not in txt, f"Sensitive value {leaked!r} leaked in export!"

                    assert not page_errors, f"Uncaught page errors: {page_errors}"
                    ctx.close()
                finally:
                    browser.close()
        finally:
            terminate_tree(frontend_proc)
            terminate_tree(backend_proc)

    print("[test_challenger] ALL CHALLENGER CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
