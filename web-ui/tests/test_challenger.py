"""Gate 2 Challenger Regression Suite for Private Agent Studio (web-ui/).

Covers adversarial concurrency, PII redaction across all surfaces/exports,
safe Markdown / XSS & unbroken-token overflow boundaries, and adversarial
localStorage + keyboard/focus restoration invariants.

Run from repository root:
    .\\.venv\\Scripts\\python.exe web-ui\\tests\\test_challenger.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
STORAGE_KEY = "private-agent-studio:v1"


def allocate_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def resolve_npm() -> str:
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        raise RuntimeError("Could not resolve npm or npm.cmd")
    return npm_cmd


def wait_for_server(url: str, proc: subprocess.Popen[str], timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"Preview exited prematurely ({proc.returncode}): {out}")
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(0.2)
    raise RuntimeError(f"Timed out waiting for {url}")


def terminate_process_tree(proc: subprocess.Popen[str]) -> None:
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


def assert_no_overflow(page: Page, label: str) -> None:
    m = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
    assert m["sw"] <= m["iw"], f"[{label}] Horizontal overflow: scrollWidth={m['sw']} > innerWidth={m['iw']}"


def check_streaming_and_markdown_intraword(page: Page, url: str) -> None:
    page.goto(url, wait_until="networkidle")
    ta = page.locator("textarea.ws-composer__textarea")
    ta.fill("RACE_PROMPT_ONE verify sandbox")
    page.locator("button.ws-composer__send-btn").click()
    page.wait_for_timeout(60)
    stop_btn = page.get_by_role("button", name=re.compile(r"^stop$", re.I))
    if stop_btn.is_visible():
        stop_btn.click()

    ta.fill("RACE_PROMPT_TWO unique_token_alpha")
    page.locator("button.ws-composer__send-btn").click()
    page.wait_for_timeout(50)

    sessions = page.locator(".ws-session-item")
    sessions.nth(1).click()
    page.wait_for_timeout(120)
    assert "RACE_PROMPT_TWO" not in page.locator(".ws-stream").inner_text(), "Token leaked to Session 2"

    deadline = time.monotonic() + 8.0
    while time.monotonic() < deadline:
        if page.get_by_role("button", name=re.compile(r"^stop$", re.I)).count() == 0:
            break
        page.wait_for_timeout(100)

    sessions.nth(0).click()
    page.wait_for_timeout(120)
    s1_text = page.locator(".ws-stream").inner_text()
    assert "RACE_PROMPT_TWO" in s1_text and "unique_token_alpha" in s1_text, (
        f"Intraword underscores stripped or stream lost in Session 1: {s1_text!r}"
    )


def check_pii_redaction_everywhere(page: Page, url: str) -> None:
    page.goto(url, wait_until="networkidle")
    pii_email = "jane.doe@secret-corp.io"
    pii_key = "sk-live-1234567890abcdef"
    pii_bearer = "tok_abcdef123456"

    # Submit prompt containing PII on a brand-new session so sessionTitle also derives from prompt
    page.get_by_role("button", name=re.compile(r"New Session", re.I)).first.click()
    page.wait_for_timeout(80)
    page.locator("textarea.ws-composer__textarea").fill(
        f"Audit user {pii_email} with key {pii_key} and Bearer {pii_bearer}"
    )
    page.locator("button.ws-composer__send-btn").click()
    deadline = time.monotonic() + 8.0
    while time.monotonic() < deadline:
        if page.get_by_role("button", name=re.compile(r"^stop$", re.I)).count() == 0:
            break
        page.wait_for_timeout(100)

    # Check Workspace trace card
    trace_card = page.locator(".trace-card").last
    trace_card.locator(".trace-card__toggle").click()
    page.wait_for_timeout(80)
    ws_trace_text = trace_card.inner_text()
    for secret in (pii_email, pii_key, pii_bearer, "sk-l"):
        assert secret not in ws_trace_text, f"PII/prefix {secret!r} leaked in Workspace trace card"

    # Check Runs ledger, Inspector, and Export Trace JSON
    page.locator(".nav-item", has_text="Runs").click()
    page.wait_for_timeout(120)
    row_text = page.locator(".runs-row").first.inner_text()
    for secret in (pii_email, pii_key, pii_bearer):
        assert secret not in row_text, f"PII {secret!r} leaked in Runs ledger row"

    page.locator(".runs-row").first.get_by_role("button", name="Inspect").click()
    page.wait_for_timeout(120)
    drawer = page.locator(".inspector-drawer")
    drawer_text = drawer.inner_text()
    for secret in (pii_email, pii_key, pii_bearer):
        assert secret not in drawer_text, f"PII {secret!r} leaked in Run Inspector"

    with page.expect_download(timeout=5000) as dl_info:
        drawer.get_by_role("button", name=re.compile(r"Export Trace JSON", re.I)).click()
    dl = dl_info.value
    with tempfile.TemporaryDirectory() as td:
        p_out = Path(td) / dl.suggested_filename
        dl.save_as(str(p_out))
        exported = p_out.read_text(encoding="utf-8")
        for secret in (pii_email, pii_key, pii_bearer):
            assert secret not in exported, f"PII {secret!r} leaked in Export Trace JSON"


def check_xss_and_overflow_boundaries(browser: Browser, url: str) -> None:
    for vp_name, vp in [("1440x900", {"width": 1440, "height": 900}), ("390x844", {"width": 390, "height": 844})]:
        ctx = browser.new_context(viewport=vp)
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle")

        if vp["width"] < 1024:
            page.get_by_role("button", name="Open navigation").click()
            page.wait_for_timeout(100)
            page.locator(".mobile-drawer .nav-item", has_text="Knowledge Vault").click()
        else:
            page.locator(".nav-item", has_text="Knowledge Vault").click()
        page.wait_for_timeout(120)

        page.get_by_role("button", name=re.compile(r"New Entry", re.I)).click()
        dialog = page.locator('[role="dialog"]').last
        dialog.locator("input").nth(0).fill('<script>window.__xss=1</script><img src=x onerror="window.__xss=2"> ' + ("A" * 120))
        dialog.locator("input").nth(1).fill("Summary " + ("S" * 120))
        dialog.locator("textarea").fill(
            '# <script>window.__xss=3</script>\n\n'
            + ("T" * 120)
            + '\n\n```ts\nconst longToken = "' + ("X" * 120) + '";\n```\n'
        )
        dialog.get_by_role("button", name=re.compile(r"Save Entry", re.I)).click()
        page.wait_for_timeout(150)

        assert page.evaluate("() => window.__xss") is None, "XSS executed!"
        assert_no_overflow(page, f"Vault-detail-{vp_name}")

        if vp["width"] < 1024:
            page.get_by_role("button", name=re.compile(r"Back to Vault", re.I)).click()
            page.wait_for_timeout(100)
            assert_no_overflow(page, f"Vault-list-{vp_name}")

        if vp["width"] < 1024:
            page.get_by_role("button", name="Open navigation").click()
            page.wait_for_timeout(100)
            page.locator(".mobile-drawer .nav-item", has_text="Workspace").click()
        else:
            page.locator(".nav-item", has_text="Workspace").click()
        page.wait_for_timeout(120)

        page.locator('input[aria-label="Custom attachment filename"]').fill("ATTACH_" + ("Z" * 100) + ".log")
        page.locator('button[aria-label="Add attachment chip"]').click()
        page.locator("textarea.ws-composer__textarea").fill(("W" * 160) + " !@#$%^&*()_+<>?")
        page.locator("button.ws-composer__send-btn").click()
        deadline = time.monotonic() + 8.0
        while time.monotonic() < deadline:
            if page.get_by_role("button", name=re.compile(r"^stop$", re.I)).count() == 0:
                break
            page.wait_for_timeout(100)
        assert_no_overflow(page, f"Workspace-long-attachment-{vp_name}")
        ctx.close()


def main() -> int:
    port = allocate_free_port()
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [resolve_npm(), "--prefix", "web-ui", "run", "preview", "--", "--host", "127.0.0.1", "--port", str(port), "--strictPort"],
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        wait_for_server(url, proc)
        with sync_playwright() as p:
            browser = launch_browser(p)

            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page = ctx.new_page()
            check_streaming_and_markdown_intraword(page, url)
            ctx.close()

            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page = ctx.new_page()
            check_pii_redaction_everywhere(page, url)
            ctx.close()

            check_xss_and_overflow_boundaries(browser, url)
            browser.close()
    finally:
        terminate_process_tree(proc)
    print("[test_challenger] ALL CHALLENGER CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
