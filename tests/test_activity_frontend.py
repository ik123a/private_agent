import shutil
import subprocess
import unittest
from pathlib import Path


class ActivityFrontendTests(unittest.TestCase):
    def test_node_reducer_contract(self):
        node=shutil.which('node')
        self.assertIsNotNone(node,'Node is required for frontend contract tests.')
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([node,'--test','tests/activity-state.test.cjs'],cwd=root,
            capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
