"""Browser selection must remain explicit and preserve Windows coverage."""
import unittest
from unittest.mock import Mock, patch

from scripts.browser_test_support import launch_browser


class BrowserSelectionTests(unittest.TestCase):
    def test_explicit_channel_overrides_platform(self):
        browser = Mock()
        with patch.dict("os.environ", {"PRIVATE_AGENT_TEST_BROWSER_CHANNEL": "chrome"}):
            launch_browser(browser)
        browser.chromium.launch.assert_called_once_with(channel="chrome", headless=True)

    def test_windows_defaults_to_edge(self):
        browser = Mock()
        with patch.dict("os.environ", {}, clear=True), patch("scripts.browser_test_support.os.name", "nt"):
            launch_browser(browser)
        browser.chromium.launch.assert_called_once_with(channel="msedge", headless=True)

    def test_linux_uses_system_chromium_if_bundled_browser_missing(self):
        browser = Mock()
        with patch.dict("os.environ", {}, clear=True), patch("scripts.browser_test_support.os.name", "posix"), patch("scripts.browser_test_support.Path") as path, patch("scripts.browser_test_support.shutil.which", return_value="/usr/bin/chromium"):
            path.return_value.is_file.return_value = False
            launch_browser(browser)
        browser.chromium.launch.assert_called_once_with(executable_path="/usr/bin/chromium", headless=True)

    def test_linux_prefers_installed_playwright_browser(self):
        browser = Mock()
        with patch.dict("os.environ", {}, clear=True), patch("scripts.browser_test_support.os.name", "posix"), patch("scripts.browser_test_support.Path") as path:
            path.return_value.is_file.return_value = True
            launch_browser(browser)
        browser.chromium.launch.assert_called_once_with(headless=True)
