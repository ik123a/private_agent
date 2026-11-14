"""Real-browser Step C checks against isolated state and synthetic local inference."""
import os
import subprocess
import sys
import unittest
from pathlib import Path


class ActivityBrowserTests(unittest.TestCase):
    def test_isolated_activity_browser(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,str(root/'scripts/smoke_activity.py')],cwd=root,
            env={**os.environ,'ANONYMIZED_TELEMETRY':'False'},capture_output=True,text=True,timeout=180)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
