import shutil
import subprocess
import unittest
from pathlib import Path


class PreviewProtocolTests(unittest.TestCase):
    def test_node_protocol_contract(self):
        node = shutil.which('node')
        self.assertIsNotNone(node)
        result = subprocess.run([node, '--test', 'tests/preview-protocol.test.cjs','tests/preview-source.test.cjs','tests/preview-form-events.test.cjs'],
                                cwd=Path(__file__).resolve().parents[1], capture_output=True,
                                text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
