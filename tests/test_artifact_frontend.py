import shutil
import subprocess
import unittest
from pathlib import Path


class ArtifactFrontendTests(unittest.TestCase):
    def test_node_projection(self):
        node=shutil.which('node');self.assertIsNotNone(node)
        result=subprocess.run([node,'--test','tests/artifact-state.test.cjs','tests/artifact-editor.test.cjs','tests/artifact-integration.test.cjs'],
            cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
