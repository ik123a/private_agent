"""Launch a real browser for local integration checks."""
import os
import shutil


def launch_browser(playwright):
    channel = os.environ.get('PRIVATE_AGENT_TEST_BROWSER_CHANNEL')
    if channel or os.name == 'nt':
        return playwright.chromium.launch(channel=channel or 'msedge', headless=True)
    return playwright.chromium.launch(executable_path=shutil.which('chromium'), headless=True)
