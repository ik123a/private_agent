import subprocess
import sys
import unittest
from pathlib import Path


class MCPBrowserTests(unittest.TestCase):
    def test_real_settings_and_approved_protocol_call(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run([sys.executable, str(root/'scripts/smoke_mcp.py')], cwd=root,
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
