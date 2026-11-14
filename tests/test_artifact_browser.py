import os
import subprocess
import sys
import unittest
from pathlib import Path


class ArtifactBrowserTests(unittest.TestCase):
    def test_inert_source_review_workflow(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,str(root/'scripts/smoke_artifact_foundation.py')],cwd=root,
            env={**os.environ,'ANONYMIZED_TELEMETRY':'False'},capture_output=True,text=True,timeout=180)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
