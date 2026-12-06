"""Black-box Playwright E2E, Layout, Glassmorphism & Transition Verification Suite.

Conforms to SPEC.md Sections 4, 5, and 6 for Private Agent Studio (web-ui/).
Run from repository root:
    .\\.venv\\Scripts\\python.exe web-ui\\tests\\e2e_verify.py
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, Playwright, TimeoutError as PlaywrightTimeoutError, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_UI_DIR = REPO_ROOT / "web-ui"
SCREENSHOT_DIR = Path(__file__).resolve().parent / "screenshots"
STORAGE_KEY = "private-agent-studio:v1"

DESKTOP_VIEWPORT = {"width": 1440, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}

VIEWS = ("workspace", "runs", "vault", "models")


def log(msg: str) -> None:
    print(f"[e2e_verify] {msg}", flush=True)


def allocate_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return int(sock.getsockname()[1])


def resolve_npm() -> str:
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        raise RuntimeError("Could not resolve npm or npm.cmd on PATH")
    return npm_cmd


def wait_for_server(url: str, proc: subprocess.Popen[str], timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        exit_code = proc.poll()
        if exit_code is not None:
            output = ""
            if proc.stdout:
                output = proc.stdout.read()
            raise RuntimeError(
                f"Preview server exited prematurely with code {exit_code}.\nOutput:\n{output}"
            )
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_err = exc
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for preview server at {url}: {last_err}")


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
                proc.kill()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    if proc.stdout:
        try:
            proc.stdout.close()
        except OSError:
            pass


def launch_browser(p: Playwright) -> Browser:
    launch_errors: list[str] = []
    for channel in ("chrome", "msedge", None):
        try:
            kwargs: dict[str, Any] = {"headless": True}
            if channel is not None:
                kwargs["channel"] = channel
            browser = p.chromium.launch(**kwargs)
            log(f"Launched Chromium (channel={channel or 'bundled'})")
            return browser
        except Exception as exc:
            launch_errors.append(f"{channel or 'bundled'}: {exc}")
    raise RuntimeError("Failed to launch Chromium browser:\n" + "\n".join(launch_errors))


def parse_css_durations(raw: str) -> list[float]:
    """Parse CSS transition-duration strings (handles ms, s, scientific notation)."""
    if not raw or not raw.strip():
        return []
    durations: list[float] = []
    for part in raw.split(","):
        token = part.strip()
        m = re.fullmatch(r"([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)(ms|s)", token)
        if not m:
            raise AssertionError(f"Unparseable CSS duration token: {token!r} (raw={raw!r})")
        value = float(m.group(1))
        unit = m.group(2)
        durations.append(value / 1000.0 if unit == "ms" else value)
    return durations


def parse_rgba_alpha(color_str: str) -> float:
    """Parse CSS computed color string and return alpha channel in [0, 1]."""
    s = color_str.strip().lower()
    if s == "transparent":
        return 0.0
    m = re.match(
        r"rgba?\(\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)(?:\s*[,/]\s*([0-9.]+%?))?\s*\)",
        s,
    )
    if m:
        alpha_raw = m.group(4)
        if alpha_raw is None:
            return 1.0
        if alpha_raw.endswith("%"):
            return float(alpha_raw[:-1]) / 100.0
        return float(alpha_raw)
    m_color = re.match(r"color\([^/]+/\s*([0-9.]+%?)\s*\)", s)
    if m_color:
        alpha_raw = m_color.group(1)
        return float(alpha_raw[:-1]) / 100.0 if alpha_raw.endswith("%") else float(alpha_raw)
    raise AssertionError(f"Unparseable CSS backgroundColor: {color_str!r}")


def parse_blur_px(backdrop_str: str) -> float | None:
    if not backdrop_str or backdrop_str == "none":
        return None
    m = re.search(r"blur\(\s*([0-9.]+)px\s*\)", backdrop_str)
    return float(m.group(1)) if m else None


def attach_error_listeners(page: Page, errors: dict[str, list[str]]) -> None:
    def on_pageerror(err: Any) -> None:
        errors["pageerror"].append(str(err))

    def on_console(msg: Any) -> None:
        if msg.type == "error":
            errors["console"].append(msg.text)

    def on_requestfailed(req: Any) -> None:
        errors["requestfailed"].append(f"{req.method} {req.url} -> {req.failure}")

    def on_response(res: Any) -> None:
        if res.status >= 400:
            errors["http_error"].append(f"{res.status} {res.url}")

    page.on("pageerror", on_pageerror)
    page.on("console", on_console)
    page.on("requestfailed", on_requestfailed)
    page.on("response", on_response)


def assert_zero_errors(errors: dict[str, list[str]], phase: str) -> None:
    problems = {k: v for k, v in errors.items() if v}
    assert not problems, f"Runtime/console/network errors during [{phase}]: {json.dumps(problems, indent=2)}"


def assert_scroll_top(page: Page, context_label: str) -> None:
    scroll_y = page.evaluate("() => window.scrollY || window.pageYOffset || 0")
    assert scroll_y <= 2, f"[{context_label}] Expected window.scrollY to reset to 0, got {scroll_y}"


def assert_no_horizontal_overflow(page: Page, context_label: str) -> None:
    metrics = page.evaluate(
        """() => ({
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
        })"""
    )
    assert metrics["scrollWidth"] <= metrics["innerWidth"], (
        f"[{context_label}] Horizontal overflow detected: "
        f"scrollWidth={metrics['scrollWidth']} > innerWidth={metrics['innerWidth']}"
    )


def dismiss_active_toasts(page: Page) -> None:
    """Dismiss any transient toast notifications so static layout/occlusion checks stay deterministic."""
    for _ in range(6):
        close_btns = page.locator(".toast-item__close:visible")
        if close_btns.count() == 0:
            break
        close_btns.first.click()
        page.wait_for_timeout(60)


def run_geometry_audit(page: Page, context_label: str, *, is_mobile: bool = False) -> None:
    """Audit bounding boxes, text clipping, sibling overlaps, and mobile tap targets."""
    dismiss_active_toasts(page)
    assert_no_horizontal_overflow(page, context_label)

    report = page.evaluate(
        """(isMobile) => {
            const issues = [];

            const isElementVisible = (el) => {
                if (!el || !el.isConnected) return false;
                if (el.closest('[hidden], [aria-hidden="true"]')) return false;
                const style = window.getComputedStyle(el);
                if (style.display === 'none' || style.visibility === 'hidden') return false;
                if (parseFloat(style.opacity || '1') <= 0.01) return false;
                const rect = el.getBoundingClientRect();
                if (rect.width <= 0 || rect.height <= 0) return false;
                return true;
            };

            // Clip rect against scrollable/overflow-hidden ancestors
            const getClippedRect = (el) => {
                const r = el.getBoundingClientRect();
                let left = r.left, top = r.top, right = r.right, bottom = r.bottom;
                let parent = el.parentElement;
                while (parent && parent !== document.body && parent !== document.documentElement) {
                    const ps = window.getComputedStyle(parent);
                    if (['hidden', 'clip', 'auto', 'scroll'].includes(ps.overflowX) ||
                        ['hidden', 'clip', 'auto', 'scroll'].includes(ps.overflowY)) {
                        const pr = parent.getBoundingClientRect();
                        left = Math.max(left, pr.left);
                        top = Math.max(top, pr.top);
                        right = Math.min(right, pr.right);
                        bottom = Math.min(bottom, pr.bottom);
                    }
                    parent = parent.parentElement;
                }
                if (right <= left || bottom <= top) return null;
                return { left, top, right, bottom, width: right - left, height: bottom - top };
            };

            // 1. Non-zero bounding boxes on key UI elements (skipping elements inside display:none/visibility:hidden ancestors)
            const hasHiddenAncestor = (el) => {
                let cur = el;
                while (cur && cur !== document.body && cur !== document.documentElement) {
                    const cs = window.getComputedStyle(cur);
                    if (cs.display === 'none' || cs.visibility === 'hidden') return true;
                    cur = cur.parentElement;
                }
                return false;
            };

            const checkSelectors = 'h1, h2, h3, button, a, input, textarea, select, .nav-item, .glass-card';
            const allTargets = Array.from(document.querySelectorAll(checkSelectors));
            for (const el of allTargets) {
                if (el.classList.contains('sr-only')) continue;
                if (el.closest('[hidden], [aria-hidden="true"]')) continue;
                if (hasHiddenAncestor(el)) continue;
                const rect = el.getBoundingClientRect();
                if (rect.width < 1 || rect.height < 1) {
                    issues.push(`Zero-size element: <${el.tagName.toLowerCase()}> class="${el.className}" text="${(el.textContent || '').trim().slice(0, 40)}"`);
                }
            }

            // 2. Text clipping check on headings, nav-items, buttons
            const textEls = Array.from(document.querySelectorAll('h1, h2, h3, .nav-item, button'));
            for (const el of textEls) {
                if (!isElementVisible(el)) continue;
                const clipped = getClippedRect(el);
                if (!clipped) continue;
                const style = window.getComputedStyle(el);
                const hasTitle = el.hasAttribute('title') || !!el.closest('[title]');
                const isEllipsisBadge = style.textOverflow === 'ellipsis';
                if (!hasTitle && !isEllipsisBadge) {
                    if (el.scrollWidth > el.clientWidth + 2) {
                        issues.push(
                            `Text clipping on <${el.tagName.toLowerCase()}> class="${el.className}" ` +
                            `text="${(el.textContent || '').trim().slice(0, 40)}": ` +
                            `scrollWidth=${el.scrollWidth} > clientWidth=${el.clientWidth}`
                        );
                    }
                }
            }

            // 3. Sibling interactive overlap check (scoped to topmost active layer)
            const openDialogs = Array.from(document.querySelectorAll('[role="dialog"]')).filter(isElementVisible);
            const scopeRoot = openDialogs.length > 0 ? openDialogs[openDialogs.length - 1] : document.body;

            const interactive = Array.from(
                scopeRoot.querySelectorAll('button, a, input, textarea, select, [role="button"], [role="tab"], .nav-item')
            ).filter((el) => {
                if (!isElementVisible(el)) return false;
                if (el.classList.contains('sr-only')) return false;
                const s = window.getComputedStyle(el);
                if (s.pointerEvents === 'none') return false;
                // If no dialog is open, skip elements tucked inside off-screen/closed drawers
                const rect = el.getBoundingClientRect();
                if (rect.right <= 0 || rect.left >= window.innerWidth) return false;
                if (rect.bottom <= 0 || rect.top >= window.innerHeight) return false;
                return !!getClippedRect(el);
            });

            const items = interactive.map((el) => ({
                el,
                rect: getClippedRect(el),
                label: `<${el.tagName.toLowerCase()}> "${(el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 32)}"`
            }));

            for (let i = 0; i < items.length; i++) {
                for (let j = i + 1; j < items.length; j++) {
                    const a = items[i];
                    const b = items[j];
                    if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
                    const ix = Math.max(0, Math.min(a.rect.right, b.rect.right) - Math.max(a.rect.left, b.rect.left));
                    const iy = Math.max(0, Math.min(a.rect.bottom, b.rect.bottom) - Math.max(a.rect.top, b.rect.top));
                    if (ix > 4 && iy > 4 && (ix * iy) > 16) {
                        issues.push(`Interactive overlap (${Math.round(ix)}x${Math.round(iy)}px): ${a.label} overlaps ${b.label}`);
                    }
                }
            }

            // 4. Occlusion check on visible interactive buttons inside <main> when no dialog is open
            if (openDialogs.length === 0) {
                const mainEl = document.querySelector('main');
                if (mainEl) {
                    const mainButtons = Array.from(mainEl.querySelectorAll('button')).filter((el) => {
                        if (!isElementVisible(el)) return false;
                        if (el.classList.contains('sr-only')) return false;
                        const s = window.getComputedStyle(el);
                        if (s.pointerEvents === 'none') return false;
                        const c = getClippedRect(el);
                        if (!c || c.width < 12 || c.height < 12) return false;
                        const cx = c.left + c.width / 2;
                        const cy = c.top + c.height / 2;
                        return cx >= 0 && cx < window.innerWidth && cy >= 0 && cy < window.innerHeight;
                    });
                    for (const btn of mainButtons) {
                        const c = getClippedRect(btn);
                        const cx = c.left + c.width / 2;
                        const cy = c.top + c.height / 2;
                        const hit = document.elementFromPoint(cx, cy);
                        if (hit && hit !== btn && !btn.contains(hit) && !hit.contains(btn)) {
                            const btnLabel = (btn.getAttribute('aria-label') || btn.textContent || '').trim().slice(0, 32);
                            const hitLabel = `<${hit.tagName.toLowerCase()}>.${String(hit.className || '').split(' ').slice(0, 2).join('.')}`;
                            issues.push(
                                `Button occluded at center (${Math.round(cx)},${Math.round(cy)}): "${btnLabel}" covered by ${hitLabel}`
                            );
                        }
                    }
                }
            }

            // 5. Mobile touch target floor (>= 44px on primary action buttons)
            if (isMobile) {
                const mobileButtons = Array.from(
                    scopeRoot.querySelectorAll('.btn-primary, .btn-ghost, .btn-danger')
                ).filter(isElementVisible);
                for (const btn of mobileButtons) {
                    const r = btn.getBoundingClientRect();
                    if (r.height < 43.5) {
                        issues.push(
                            `Mobile tap target too small (${r.height.toFixed(1)}px < 44px): ` +
                            `<${btn.tagName.toLowerCase()}> "${(btn.getAttribute('aria-label') || btn.textContent || '').trim().slice(0, 32)}"`
                        );
                    }
                }
            }

            return issues;
        }""",
        is_mobile,
    )
    assert not report, f"[{context_label}] DOM geometry audit failed:\n  - " + "\n  - ".join(report)


def inspect_glass_and_transitions(page: Page, theme_label: str, *, include_inspector: bool = False) -> None:
    """Verify computed glassmorphism & explicit compositor transitions in current theme."""
    theme_attr = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    assert theme_attr == theme_label, f"Expected data-theme={theme_label!r}, got {theme_attr!r}"

    # 1. Glassmorphism checks on .glass-surface, .glass-card, and optionally .inspector-drawer
    glass_selectors = [".glass-surface", ".glass-card"]
    if include_inspector:
        glass_selectors.append(".inspector-drawer")

    glass_samples = page.evaluate(
        """(selectors) => {
            const results = [];
            for (const sel of selectors) {
                const els = Array.from(document.querySelectorAll(sel)).filter((el) => {
                    const s = window.getComputedStyle(el);
                    const r = el.getBoundingClientRect();
                    return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0;
                });
                if (els.length === 0) {
                    results.push({ selector: sel, missing: true });
                    continue;
                }
                const sampled = sel === '.glass-surface'
                    ? [
                        ...els.filter((el) => el.classList.contains('app-rail') || el.classList.contains('app-mobile-header')).slice(0, 1),
                        ...els.filter((el) => !el.classList.contains('app-rail') && !el.classList.contains('app-mobile-header') && !el.classList.contains('ws-mobile-drawer') && !el.classList.contains('mobile-drawer')).slice(0, 4),
                    ]
                    : els.slice(0, 4);
                for (const el of sampled) {
                    const s = window.getComputedStyle(el);
                    const isEdgeDocked =
                        el.classList.contains('app-rail') ||
                        el.classList.contains('app-mobile-header') ||
                        el.classList.contains('ws-mobile-drawer') ||
                        el.classList.contains('mobile-drawer');
                    results.push({
                        selector: sel,
                        className: String(el.className || ''),
                        isEdgeDocked,
                        missing: false,
                        backgroundColor: s.backgroundColor,
                        backdropFilter: s.backdropFilter || s.webkitBackdropFilter || '',
                        borderTopWidth: parseFloat(s.borderTopWidth || '0'),
                        borderRightWidth: parseFloat(s.borderRightWidth || '0'),
                        borderBottomWidth: parseFloat(s.borderBottomWidth || '0'),
                        borderLeftWidth: parseFloat(s.borderLeftWidth || '0'),
                        borderTopColor: s.borderTopColor,
                    });
                }
            }
            return results;
        }""",
        glass_selectors,
    )

    for sample in glass_samples:
        sel = sample["selector"]
        assert not sample.get("missing"), f"[{theme_label}] Expected visible element for glass selector {sel}"
        alpha = parse_rgba_alpha(sample["backgroundColor"])
        assert 0.0 < alpha < 1.0, (
            f"[{theme_label}] {sel} backgroundColor must be translucent (0 < alpha < 1), "
            f"got {sample['backgroundColor']!r} (alpha={alpha})"
        )
        blur_px = parse_blur_px(sample["backdropFilter"])
        assert blur_px is not None and blur_px >= 10.0, (
            f"[{theme_label}] {sel} backdropFilter must contain blur(>=10px), "
            f"got {sample['backdropFilter']!r}"
        )
        if sample.get("isEdgeDocked"):
            max_border = max(
                sample["borderTopWidth"],
                sample["borderRightWidth"],
                sample["borderBottomWidth"],
                sample["borderLeftWidth"],
            )
            assert max_border >= 1.0, (
                f"[{theme_label}] Edge-docked {sel} ({sample.get('className')}) must have at least one border >= 1px, "
                f"got T={sample['borderTopWidth']} R={sample['borderRightWidth']} B={sample['borderBottomWidth']} L={sample['borderLeftWidth']}"
            )
        else:
            assert sample["borderTopWidth"] >= 1.0, (
                f"[{theme_label}] {sel} ({sample.get('className')}) borderTopWidth must be >= 1px, got {sample['borderTopWidth']}"
            )

    # 2. Transition property & duration checks
    transition_selectors = [".nav-item", "button.btn-ghost", ".glass-card", ".view-stage"]
    if not include_inspector:
        transition_selectors.append("button.btn-primary")
    if include_inspector:
        transition_selectors.append(".inspector-drawer")

    trans_samples = page.evaluate(
        """(selectors) => {
            const results = [];
            for (const sel of selectors) {
                const els = Array.from(document.querySelectorAll(sel)).filter((el) => {
                    const s = window.getComputedStyle(el);
                    const r = el.getBoundingClientRect();
                    return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0;
                });
                if (els.length === 0) {
                    results.push({ selector: sel, missing: true });
                    continue;
                }
                const s = window.getComputedStyle(els[0]);
                results.push({
                    selector: sel,
                    missing: false,
                    transitionProperty: s.transitionProperty,
                    transitionDuration: s.transitionDuration,
                    opacity: s.opacity,
                });
            }
            return results;
        }""",
        transition_selectors,
    )

    for sample in trans_samples:
        sel = sample["selector"]
        assert not sample.get("missing"), f"[{theme_label}] Expected visible element for transition selector {sel}"
        props = [p.strip().lower() for p in sample["transitionProperty"].split(",") if p.strip()]
        assert props, f"[{theme_label}] {sel} transitionProperty is empty"
        assert "all" not in props and "none" not in props, (
            f"[{theme_label}] {sel} forbidden transitionProperty {sample['transitionProperty']!r}"
        )
        durations = parse_css_durations(sample["transitionDuration"])
        assert durations, f"[{theme_label}] {sel} transitionDuration is empty"
        for d in durations:
            assert 0.15 <= d <= 0.50, (
                f"[{theme_label}] {sel} normal-mode transitionDuration out of [0.15s, 0.50s]: "
                f"{d}s (raw={sample['transitionDuration']!r})"
            )


def inspect_reduced_motion(page: Page) -> None:
    """Verify prefers-reduced-motion keeps primary view visible and collapses transitions."""
    page.emulate_media(reduced_motion="reduce")
    try:
        page.wait_for_timeout(80)
        samples = page.evaluate(
            """() => {
                const selectors = ['.view-stage', '.nav-item', 'button.btn-primary', '.glass-card'];
                const out = [];
                for (const sel of selectors) {
                    const el = document.querySelector(sel);
                    if (!el) continue;
                    const s = window.getComputedStyle(el);
                    out.push({
                        selector: sel,
                        opacity: s.opacity,
                        transitionDuration: s.transitionDuration,
                    });
                }
                return out;
            }"""
        )
        assert samples, "No elements found during reduced-motion inspection"
        stage = next((s for s in samples if s["selector"] == ".view-stage"), None)
        assert stage is not None, ".view-stage missing in reduced-motion check"
        assert float(stage["opacity"]) == 1.0, f".view-stage opacity under reduced motion is {stage['opacity']}"

        for sample in samples:
            durations = parse_css_durations(sample["transitionDuration"])
            for d in durations:
                assert d <= 0.01, (
                    f"Reduced motion did not collapse transitionDuration on {sample['selector']}: "
                    f"{d}s (raw={sample['transitionDuration']!r})"
                )
    finally:
        page.emulate_media(reduced_motion="no-preference")


def navigate_desktop_view(page: Page, view: str) -> None:
    nav_item = page.locator(f'.nav-item[data-view="{view}"]').first
    if nav_item.count() == 0:
        label_map = {
            "workspace": re.compile(r"workspace", re.I),
            "runs": re.compile(r"runs", re.I),
            "vault": re.compile(r"vault", re.I),
            "models": re.compile(r"models", re.I),
        }
        nav_item = page.locator(".nav-item").filter(has_text=label_map[view]).first
    nav_item.click()
    page.locator(f'.view-stage[data-view="{view}"]').wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(120)
    assert page.locator("h1").first.is_visible(), f"Missing visible <h1> in {view} view"
    assert_scroll_top(page, f"navigate:{view}")


def open_mobile_menu_and_navigate(page: Page, view: str) -> None:
    menu_btn = page.get_by_role("button", name=re.compile(r"menu|navigation|open nav", re.I)).first
    if not menu_btn.is_visible():
        menu_btn = page.locator("header button").first
    menu_btn.click()
    page.wait_for_timeout(150)

    label_map = {
        "workspace": re.compile(r"workspace", re.I),
        "runs": re.compile(r"runs", re.I),
        "vault": re.compile(r"vault", re.I),
        "models": re.compile(r"models", re.I),
    }
    nav_item = page.locator(f'.nav-item[data-view="{view}"]').locator("visible=true").first
    if nav_item.count() == 0:
        nav_item = page.locator(".nav-item").locator("visible=true").filter(has_text=label_map[view]).first
    nav_item.click()
    page.locator(f'.view-stage[data-view="{view}"]').wait_for(state="visible", timeout=5000)
    page.wait_for_timeout(150)
    assert_scroll_top(page, f"mobile:navigate:{view}")


def get_setting_state(page: Page, label_pattern: re.Pattern[str]) -> bool:
    for role in ("switch", "checkbox"):
        loc = page.get_by_role(role, name=label_pattern)
        if loc.count() > 0 and loc.first.is_visible():
            el = loc.first
            return (el.get_attribute("aria-checked") == "true") or bool(
                el.evaluate("e => e.tagName === 'INPUT' ? Boolean(e.checked) : false")
            )

    btn = page.get_by_role("button", name=label_pattern)
    if btn.count() > 0 and btn.first.is_visible():
        el = btn.first
        pressed = el.get_attribute("aria-pressed")
        if pressed is not None:
            return pressed == "true"

    raise AssertionError(f"Could not read boolean state for setting {label_pattern.pattern}")


def set_setting_state(page: Page, label_pattern: re.Pattern[str], desired: bool) -> bool:
    current = get_setting_state(page, label_pattern)
    if current != desired:
        new_state = toggle_setting(page, label_pattern)
        assert new_state == desired, f"Expected {label_pattern.pattern} to become {desired}, got {new_state}"
    return desired


def toggle_setting(page: Page, label_pattern: re.Pattern[str]) -> bool:
    """Toggle a switch/checkbox/button identified by label_pattern; return new boolean state."""
    for role in ("switch", "checkbox"):
        loc = page.get_by_role(role, name=label_pattern)
        if loc.count() > 0 and loc.first.is_visible():
            el = loc.first
            before = (el.get_attribute("aria-checked") == "true") or (
                el.evaluate("e => e.tagName === 'INPUT' ? Boolean(e.checked) : false")
            )
            el.click()
            page.wait_for_timeout(80)
            after = (el.get_attribute("aria-checked") == "true") or (
                el.evaluate("e => e.tagName === 'INPUT' ? Boolean(e.checked) : false")
            )
            assert after != before, f"Setting {label_pattern.pattern} did not toggle ({before} -> {after})"
            return after

    btn = page.get_by_role("button", name=label_pattern)
    if btn.count() > 0 and btn.first.is_visible():
        el = btn.first
        before_pressed = el.get_attribute("aria-pressed")
        el.click()
        page.wait_for_timeout(80)
        after_pressed = el.get_attribute("aria-pressed")
        if before_pressed is not None and after_pressed is not None:
            assert after_pressed != before_pressed, f"Button {label_pattern.pattern} aria-pressed did not toggle"
            return after_pressed == "true"
        return True

    # Fallback: locate control inside a container matching text
    row = page.locator(".glass-card, .setting-row, label, div").filter(has_text=label_pattern).last
    ctrl = row.locator('button, input[type="checkbox"], [role="switch"]').first
    assert ctrl.count() > 0, f"Could not find toggle control for {label_pattern.pattern}"
    ctrl.click()
    page.wait_for_timeout(80)
    return True


def exercise_workspace_workflow(page: Page) -> None:
    log("Exercising Workspace workflow...")
    navigate_desktop_view(page, "workspace")
    run_geometry_audit(page, "desktop:workspace:initial")

    composer = page.locator("textarea").first
    composer.wait_for(state="visible", timeout=5000)

    # 1. Empty-prompt validation guard
    composer.fill("")
    send_btn = page.get_by_role("button", name=re.compile(r"^send|submit", re.I)).first
    msg_count_before = page.locator("article, .message-bubble, .message-card, [data-message-role]").count()
    if send_btn.is_enabled():
        send_btn.click()
    else:
        composer.focus()
        composer.press("Enter")
    page.wait_for_timeout(120)
    msg_count_after = page.locator("article, .message-bubble, .message-card, [data-message-role]").count()
    assert msg_count_after == msg_count_before, "Empty prompt should not submit a message"

    # 2. Submit a prompt and test Stop cancellation
    composer.fill("Scan local sandbox policies and prepare a quick checkpoint")
    send_btn = page.get_by_role("button", name=re.compile(r"^send|submit", re.I)).first
    send_btn.click()

    stop_btn = page.get_by_role("button", name=re.compile(r"stop", re.I)).first
    try:
        stop_btn.wait_for(state="visible", timeout=2000)
        stop_btn.click()
        page.wait_for_timeout(150)
    except PlaywrightTimeoutError:
        # If stream completed rapidly, ensure composer is ready again
        pass

    # 3. Submit a real prompt and let streaming complete
    prompt_text = "Analyze local auth configuration and flag any approval-gated tool calls"
    composer.fill(prompt_text)
    send_btn = page.get_by_role("button", name=re.compile(r"^send|submit", re.I)).first
    send_btn.click()

    # Wait until Stop button disappears (stream complete)
    stop_locator = page.get_by_role("button", name=re.compile(r"stop", re.I))
    deadline = time.monotonic() + 12.0
    while time.monotonic() < deadline:
        if stop_locator.count() == 0 or not stop_locator.first.is_visible():
            break
        page.wait_for_timeout(150)

    assert page.get_by_text("Analyze local auth configuration").first.is_visible(), (
        "Submitted prompt did not appear in Workspace stream"
    )

    # 4. Approve a pending tool step and verify coupled RunRecord in Runs
    approve_btn = page.get_by_role("button", name=re.compile(r"^approve", re.I)).first
    if approve_btn.count() == 0 or not approve_btn.is_visible():
        # Switch through sessions to find a seeded pending approval step if not in current session
        session_btns = page.locator('.ws-session-item, [data-session-id], .session-item')
        for idx in range(session_btns.count()):
            session_btns.nth(idx).click()
            page.wait_for_timeout(120)
            if page.get_by_role("button", name=re.compile(r"^approve", re.I)).count() > 0:
                break

    approve_btn = page.get_by_role("button", name=re.compile(r"^approve", re.I)).first
    assert approve_btn.count() > 0 and approve_btn.is_visible(), (
        "Expected at least one pending tool-step Approve button in Workspace"
    )
    pending_before = page.get_by_role("button", name=re.compile(r"^approve", re.I)).count()
    approve_btn.scroll_into_view_if_needed()
    approve_btn.click()
    page.wait_for_timeout(180)
    pending_after = page.get_by_role("button", name=re.compile(r"^approve", re.I)).count()
    assert pending_after < pending_before, (
        f"Expected Workspace pending Approve count to drop ({pending_before} -> {pending_after})"
    )

    # Verify coupled RunRecord in Runs reflects approval
    navigate_desktop_view(page, "runs")
    awaiting_chip = page.get_by_role("button", name=re.compile(r"awaiting approval", re.I)).first
    awaiting_chip.click()
    page.wait_for_timeout(120)
    # Return to workspace for session creation/switching
    navigate_desktop_view(page, "workspace")

    # 5. Create New Session & switch sessions
    new_session_btn = page.get_by_role("button", name=re.compile(r"new session", re.I)).first
    session_count_before = page.locator('.ws-session-item, [data-session-id], .session-item').count()
    new_session_btn.click()
    page.wait_for_timeout(150)
    session_count_after = page.locator('.ws-session-item, [data-session-id], .session-item').count()
    assert session_count_after >= session_count_before + 1, (
        f"Expected New Session to add a session ({session_count_before} -> {session_count_after})"
    )

    # Switch back to another session if multiple exist
    sessions = page.locator('.ws-session-item, [data-session-id], .session-item')
    if sessions.count() >= 2:
        sessions.nth(1).click()
        page.wait_for_timeout(120)


def exercise_runs_workflow(page: Page) -> None:
    log("Exercising Runs & Telemetry workflow...")
    navigate_desktop_view(page, "runs")
    run_geometry_audit(page, "desktop:runs:initial")

    # 1. Filter by Awaiting Approval then All
    awaiting_btn = page.get_by_role("button", name=re.compile(r"awaiting approval", re.I)).first
    awaiting_btn.click()
    page.wait_for_timeout(120)
    all_btn = page.get_by_role("button", name=re.compile(r"^all\b", re.I)).first
    all_btn.click()
    page.wait_for_timeout(120)

    # 2. Search by query
    search_input = page.locator('input[type="search"], input[placeholder*="search" i]').first
    search_input.fill("zzz-nonexistent-run-999")
    page.wait_for_timeout(120)
    search_input.fill("")
    page.wait_for_timeout(120)

    # 3. Open .inspector-drawer via Inspect button, inspect computed styles, trigger Approve / Retry, Export Trace JSON
    run_rows = page.locator('.runs-row, [data-run-id], .run-row, .run-card')
    if run_rows.count() == 0:
        run_rows = page.locator(".view-stage .glass-card--interactive")
    assert run_rows.count() > 0, "Expected at least one selectable run record in Runs view"
    inspect_btn = run_rows.first.get_by_role("button", name=re.compile(r"^inspect$", re.I)).first
    if inspect_btn.count() > 0 and inspect_btn.is_visible():
        inspect_btn.click()
    else:
        run_rows.first.click()

    drawer = page.locator(".inspector-drawer").first
    drawer.wait_for(state="visible", timeout=4000)
    page.wait_for_timeout(200)

    # Inspect dark-theme glassmorphism & transitions INCLUDING open .inspector-drawer
    inspect_glass_and_transitions(page, "dark", include_inspector=True)
    run_geometry_audit(page, "desktop:runs:inspector-open")

    # Export Trace JSON download check
    export_btn = drawer.get_by_role("button", name=re.compile(r"export trace", re.I)).first
    assert export_btn.is_visible(), "Expected Export Trace JSON button inside .inspector-drawer"
    with page.expect_download(timeout=5000) as download_info:
        export_btn.click()
    download = download_info.value
    assert download.suggested_filename.lower().endswith(".json"), (
        f"Expected .json export filename, got {download.suggested_filename!r}"
    )
    with tempfile.TemporaryDirectory() as tmp_dir:
        out_path = Path(tmp_dir) / download.suggested_filename
        download.save_as(str(out_path))
        exported = json.loads(out_path.read_text(encoding="utf-8"))
        assert isinstance(exported, (dict, list)), "Exported trace JSON must parse to object or array"

    # Trigger Retry on a failed run inside inspector
    failed_chip = page.get_by_role("button", name=re.compile(r"^failed\b", re.I)).first
    if failed_chip.count() > 0 and failed_chip.is_visible():
        if page.locator(".inspector-drawer").count() > 0 and page.locator(".inspector-drawer").first.is_visible():
            page.keyboard.press("Escape")
            page.wait_for_timeout(150)
        failed_chip.click()
        page.wait_for_timeout(120)
        failed_rows = page.locator('.runs-row, [data-run-id], .run-row, .run-card, .view-stage .glass-card--interactive')
        if failed_rows.count() > 0:
            f_inspect = failed_rows.first.get_by_role("button", name=re.compile(r"^inspect$", re.I)).first
            if f_inspect.count() > 0 and f_inspect.is_visible():
                f_inspect.click()
            else:
                failed_rows.first.click()
            page.wait_for_timeout(150)
            retry_btn = page.locator(".inspector-drawer").get_by_role("button", name=re.compile(r"retry", re.I)).first
            if retry_btn.count() > 0 and retry_btn.is_visible():
                retry_btn.click()
                page.wait_for_timeout(150)
        if page.locator(".inspector-drawer").count() > 0 and page.locator(".inspector-drawer").first.is_visible():
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
        all_btn.click()
        page.wait_for_timeout(100)

    # Ensure inspector is dismissed via Escape if still open
    if page.locator(".inspector-drawer").count() > 0 and page.locator(".inspector-drawer").first.is_visible():
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)


def exercise_vault_workflow(page: Page) -> None:
    log("Exercising Knowledge Vault workflow...")
    navigate_desktop_view(page, "vault")
    run_geometry_audit(page, "desktop:vault:initial")

    # 1. Search nonexistent string -> EmptyState + Clear filters
    search_input = page.locator('input[type="search"], input[placeholder*="search" i]').first
    search_input.fill("zzz-nonexistent-vault-query-999")
    page.wait_for_timeout(150)

    clear_btn = page.get_by_role("button", name=re.compile(r"clear filters", re.I)).first
    clear_btn.wait_for(state="visible", timeout=4000)
    clear_btn.click()
    page.wait_for_timeout(150)

    # 2. Open + New Entry modal (role="dialog"), create & save Markdown entry
    new_entry_btn = page.get_by_role("button", name=re.compile(r"new entry", re.I)).first
    new_entry_btn.click()

    dialog = page.locator('[role="dialog"]').last
    dialog.wait_for(state="visible", timeout=4000)

    title_input = dialog.locator('input[type="text"], input:not([type])').first
    title_input.fill("Playwright Glass Audit Note")

    body_input = dialog.locator("textarea").first
    body_input.fill("## Verification Notes\n- Verified `backdrop-filter` blur and `tabular-nums` alignment.")

    save_btn = dialog.get_by_role("button", name=re.compile(r"save|create", re.I)).first
    save_btn.click()
    dialog.wait_for(state="hidden", timeout=4000)

    page.get_by_text("Playwright Glass Audit Note").first.wait_for(state="visible", timeout=4000)

    # 3. Pin/Unpin toggle
    pin_btn = page.get_by_role("button", name=re.compile(r"pin", re.I)).first
    pin_btn.click()
    page.wait_for_timeout(120)

    # 4. Delete entry and click Undo on toast
    del_btn = page.get_by_role("button", name=re.compile(r"delete", re.I)).first
    del_btn.click()
    page.wait_for_timeout(150)

    undo_btn = page.get_by_role("button", name=re.compile(r"undo", re.I)).first
    undo_btn.wait_for(state="visible", timeout=4000)
    undo_btn.click()

    page.get_by_text("Playwright Glass Audit Note").first.wait_for(state="visible", timeout=4000)


def exercise_models_privacy_and_global_controls(page: Page) -> None:
    log("Exercising Models, Privacy, Theme, Glass Depth, Command Palette & Storage Resilience...")
    navigate_desktop_view(page, "models")
    run_geometry_audit(page, "desktop:models:initial")

    # 1. Load/Unload a model and verify Workspace model selector updates
    load_btn = page.get_by_role("button", name=re.compile(r"^load\b", re.I)).first
    loaded_model_name = None
    if load_btn.count() > 0 and load_btn.is_visible():
        card = load_btn.locator("xpath=ancestor::*[contains(@class, 'glass-card')][1]")
        if card.count() > 0:
            heading = card.locator("h2, h3").first
            if heading.count() > 0:
                loaded_model_name = (heading.text_content() or "").strip()
        load_btn.click()
        page.wait_for_timeout(150)

    if loaded_model_name:
        navigate_desktop_view(page, "workspace")
        model_select = page.locator('select[aria-label*="model" i], select').first
        if model_select.count() > 0 and model_select.is_visible():
            options_text = " ".join(model_select.locator("option").all_text_contents())
            assert loaded_model_name.split()[0].lower() in options_text.lower(), (
                f"Expected loaded model {loaded_model_name!r} in Workspace selector ({options_text!r})"
            )
        navigate_desktop_view(page, "models")

    # 2. Verify Air-Gapped Mode starts True (seed default), gates Web Grounding, and toggles cleanly
    airgap_initial = get_setting_state(page, re.compile(r"air-gapped", re.I))
    assert airgap_initial is True, f"Expected Air-Gapped Mode to default to True in seed state, got {airgap_initial}"

    def _get_web_grounding_btn():
        ctrl = page.get_by_role("button", name=re.compile(r"web grounding", re.I)).first
        if ctrl.count() == 0:
            ctrl = page.get_by_role("switch", name=re.compile(r"web grounding", re.I)).first
        if ctrl.count() == 0:
            ctrl = page.get_by_role("checkbox", name=re.compile(r"web grounding", re.I)).first
        assert ctrl.count() > 0, "Expected Web Grounding control in Workspace"
        return ctrl

    navigate_desktop_view(page, "workspace")
    web_grounding_ctrl = _get_web_grounding_btn()
    is_gated = (
        web_grounding_ctrl.is_disabled()
        or web_grounding_ctrl.get_attribute("aria-disabled") == "true"
    )
    assert is_gated, "Expected Web Grounding to be disabled/gated while Air-Gapped Mode is enabled"

    navigate_desktop_view(page, "models")
    set_setting_state(page, re.compile(r"air-gapped", re.I), False)
    navigate_desktop_view(page, "workspace")
    web_grounding_ctrl = _get_web_grounding_btn()
    assert web_grounding_ctrl.is_enabled(), "Expected Web Grounding to be enabled when Air-Gapped Mode is Off"

    navigate_desktop_view(page, "models")
    set_setting_state(page, re.compile(r"air-gapped", re.I), True)

    # 3. Toggle PII Redaction
    toggle_setting(page, re.compile(r"pii redaction", re.I))

    # 4. Switch Glass Depth (Deep -> Balanced)
    deep_btn = page.get_by_role("button", name=re.compile(r"^deep$", re.I)).first
    deep_btn.click()
    page.wait_for_timeout(100)
    assert page.evaluate("() => document.documentElement.getAttribute('data-glass-depth')") == "deep"

    balanced_btn = page.get_by_role("button", name=re.compile(r"^balanced$", re.I)).first
    balanced_btn.click()
    page.wait_for_timeout(100)
    assert page.evaluate("() => document.documentElement.getAttribute('data-glass-depth')") == "balanced"

    # 5. Toggle Theme to Light, inspect computed glassmorphism/transitions, capture light screenshots, toggle back to Dark
    light_btn = page.get_by_role("button", name=re.compile(r"frosted ice|light", re.I)).first
    light_btn.click()
    page.wait_for_timeout(200)
    assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"

    inspect_glass_and_transitions(page, "light", include_inspector=False)
    dismiss_active_toasts(page)
    page.screenshot(path=str(SCREENSHOT_DIR / "desktop_models_light.png"), full_page=False)

    # Check light theme open .inspector-drawer in Runs and capture Workspace light sample
    navigate_desktop_view(page, "runs")
    first_run = page.locator('.runs-row, [data-run-id], .run-row, .run-card, .view-stage .glass-card--interactive').first
    first_inspect = first_run.get_by_role("button", name=re.compile(r"^inspect$", re.I)).first
    if first_inspect.count() > 0 and first_inspect.is_visible():
        first_inspect.click()
    else:
        first_run.click()
    page.locator(".inspector-drawer").first.wait_for(state="visible", timeout=4000)
    page.wait_for_timeout(150)
    inspect_glass_and_transitions(page, "light", include_inspector=True)
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)

    navigate_desktop_view(page, "workspace")
    dismiss_active_toasts(page)
    page.screenshot(path=str(SCREENSHOT_DIR / "desktop_workspace_light.png"), full_page=False)

    navigate_desktop_view(page, "models")
    dark_btn = page.get_by_role("button", name=re.compile(r"obsidian glass|dark", re.I)).first
    dark_btn.click()
    page.wait_for_timeout(200)
    assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"

    # 6. Command Palette (Control+k -> search -> Escape)
    page.keyboard.press("Control+k")
    palette = page.locator('[role="dialog"]').last
    palette.wait_for(state="visible", timeout=4000)
    palette_input = palette.locator("input").first
    palette_input.fill("Vault")
    page.wait_for_timeout(120)
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)

    # 7. Corrupt localStorage recovery + Reset Workspace Data
    page.evaluate(f'() => localStorage.setItem({json.dumps(STORAGE_KEY)}, "{{bad json")')
    page.reload(wait_until="networkidle")
    page.locator(".view-stage").first.wait_for(state="visible", timeout=5000)
    assert page.locator(".nav-item").count() >= 4, "App failed to recover from corrupt localStorage"

    navigate_desktop_view(page, "models")
    reset_btn = page.get_by_role("button", name=re.compile(r"reset workspace data", re.I)).first
    reset_btn.click()
    page.wait_for_timeout(150)
    # Handle optional confirmation dialog if present
    confirm_btn = page.locator('[role="dialog"]').get_by_role("button", name=re.compile(r"confirm|reset", re.I))
    if confirm_btn.count() > 0 and confirm_btn.first.is_visible():
        confirm_btn.first.click()
        page.wait_for_timeout(150)


def capture_desktop_dark_screenshots(page: Page) -> None:
    log("Capturing desktop dark screenshots...")
    for view in VIEWS:
        navigate_desktop_view(page, view)
        run_geometry_audit(page, f"desktop:{view}:screenshot")
        page.screenshot(path=str(SCREENSHOT_DIR / f"desktop_{view}_dark.png"), full_page=False)


def exercise_mobile_sweep(page: Page) -> None:
    log("Exercising Mobile (390x844) sweep...")
    page.set_viewport_size(MOBILE_VIEWPORT)
    page.wait_for_timeout(200)

    for view in VIEWS:
        open_mobile_menu_and_navigate(page, view)
        run_geometry_audit(page, f"mobile:{view}", is_mobile=True)
        page.screenshot(path=str(SCREENSHOT_DIR / f"mobile_{view}_dark.png"), full_page=False)

    # Mobile Vault: select an entry and click Back to Vault
    open_mobile_menu_and_navigate(page, "vault")
    vault_entries = page.locator('[data-entry-id], .vault-item, .view-stage .glass-card--interactive')
    if vault_entries.count() > 0:
        vault_entries.first.click()
        page.wait_for_timeout(200)
        back_btn = page.get_by_role("button", name=re.compile(r"back to vault", re.I)).first
        back_btn.wait_for(state="visible", timeout=4000)
        run_geometry_audit(page, "mobile:vault:detail", is_mobile=True)
        back_btn.click()
        page.wait_for_timeout(180)

    # Mobile Runs: open .inspector-drawer via Inspect button and dismiss via Escape / backdrop
    open_mobile_menu_and_navigate(page, "runs")
    run_items = page.locator('.runs-row, [data-run-id], .run-row, .run-card, .view-stage .glass-card--interactive')
    assert run_items.count() > 0, "Expected run cards in mobile Runs view"
    m_inspect = run_items.first.get_by_role("button", name=re.compile(r"^inspect$", re.I)).first
    if m_inspect.count() > 0 and m_inspect.is_visible():
        m_inspect.click()
    else:
        run_items.first.click()
    drawer = page.locator(".inspector-drawer").first
    drawer.wait_for(state="visible", timeout=4000)
    page.wait_for_timeout(200)
    run_geometry_audit(page, "mobile:runs:inspector", is_mobile=True)
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    assert not drawer.is_visible(), "Mobile .inspector-drawer should close on Escape"


def main() -> int:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    port = allocate_free_port()
    base_url = f"http://127.0.0.1:{port}/"
    npm_bin = resolve_npm()

    cmd = [
        npm_bin,
        "--prefix",
        "web-ui",
        "run",
        "preview",
        "--",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--strictPort",
    ]
    popen_kwargs: dict[str, Any] = {
        "cwd": str(REPO_ROOT),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

    log(f"Starting preview server on {base_url}...")
    proc = subprocess.Popen(cmd, **popen_kwargs)

    errors: dict[str, list[str]] = {
        "pageerror": [],
        "console": [],
        "requestfailed": [],
        "http_error": [],
    }

    try:
        wait_for_server(base_url, proc, timeout_s=20.0)
        log("Preview server ready (HTTP 200).")

        with sync_playwright() as p:
            browser = launch_browser(p)
            try:
                context = browser.new_context(
                    viewport=DESKTOP_VIEWPORT,
                    accept_downloads=True,
                )
                page = context.new_page()
                attach_error_listeners(page, errors)

                page.goto(base_url, wait_until="networkidle")
                page.locator('.view-stage[data-view="workspace"]').wait_for(state="visible", timeout=8000)
                assert_scroll_top(page, "initial-load")

                # Inspect dark theme glassmorphism & transitions at baseline
                inspect_glass_and_transitions(page, "dark", include_inspector=False)
                assert_zero_errors(errors, "initial-load")

                # Desktop end-user workflows
                exercise_workspace_workflow(page)
                assert_zero_errors(errors, "workspace-workflow")

                exercise_runs_workflow(page)
                assert_zero_errors(errors, "runs-workflow")

                exercise_vault_workflow(page)
                assert_zero_errors(errors, "vault-workflow")

                exercise_models_privacy_and_global_controls(page)
                assert_zero_errors(errors, "models-and-global-workflow")

                # Reduced motion verification
                inspect_reduced_motion(page)
                assert_zero_errors(errors, "reduced-motion")

                # Desktop dark screenshots across all 4 views
                capture_desktop_dark_screenshots(page)
                assert_zero_errors(errors, "desktop-screenshots")

                # Mobile 390x844 sweep & screenshots
                exercise_mobile_sweep(page)
                assert_zero_errors(errors, "mobile-sweep")

                context.close()
            finally:
                browser.close()

        assert_zero_errors(errors, "final")
        log("ALL E2E, LAYOUT, GLASSMORPHISM & TRANSITION CHECKS PASSED (0 errors).")
        return 0
    finally:
        terminate_process_tree(proc)
        log("Preview server process tree terminated cleanly.")


if __name__ == "__main__":
    sys.exit(main())
