import os
from pathlib import Path
import subprocess
import sys
import unittest


class RepairFrontendTests(unittest.TestCase):
    def test_node_repair_contracts(self):
        result=subprocess.run(['node','--test','tests/repair-round1.test.cjs'],cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_isolated_repair_browser(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,str(root/'scripts/smoke_repair_round1.py')],cwd=root,
            env={**os.environ,'ANONYMIZED_TELEMETRY':'False'},capture_output=True,text=True,timeout=180)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
