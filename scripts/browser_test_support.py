"""Select a real browser for integration tests without changing production code."""
import os
import shutil
from pathlib import Path


def launch_browser(playwright):
    channel = os.environ.get("PRIVATE_AGENT_TEST_BROWSER_CHANNEL")
    if channel or os.name == "nt":
        return playwright.chromium.launch(channel=channel or "msedge", headless=True)
    if Path(playwright.chromium.executable_path).is_file():
        return playwright.chromium.launch(headless=True)
    executable = shutil.which("chromium") or shutil.which("chromium-browser")
    if executable:
        return playwright.chromium.launch(executable_path=executable, headless=True)
    return playwright.chromium.launch(headless=True)
