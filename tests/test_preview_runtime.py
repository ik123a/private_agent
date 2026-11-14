import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class ProductionPreviewTests(unittest.TestCase):
    def test_vm_broker_contract(self):
        result=subprocess.run([shutil.which('node'),'--test','production.test.mjs'],cwd=ROOT/'scripts/preview_probe',capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_production_browser_preview(self):
        result=subprocess.run([sys.executable,str(ROOT/'scripts/smoke_artifacts.py')],cwd=ROOT,
            env={**os.environ,'PYTHONPATH':str(ROOT)},capture_output=True,text=True,timeout=210)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
