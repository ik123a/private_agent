import subprocess
import sys
import unittest
from pathlib import Path


class SchedulerBrowserTests(unittest.TestCase):
    def test_production_schedule_restart_and_approval(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,str(root/'scripts/smoke_scheduler.py')],cwd=root,
            capture_output=True,text=True,timeout=150)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
