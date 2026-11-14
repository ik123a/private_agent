"""Real isolated-origin visual interactions; no configured provider calls."""
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class VisualBrowserTests(unittest.TestCase):
    def test_visual_schema_node(self):
        result = subprocess.run([shutil.which('node'), '--test', 'scripts/preview_probe/visuals.test.mjs', 'scripts/preview_probe/visual-stale.test.mjs'],
                                cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def check_browser(self, option):
        result = subprocess.run([sys.executable, '-u', str(ROOT / 'scripts/smoke_artifacts.py'), option],
                                cwd=ROOT, env={**os.environ, 'PYTHONPATH': str(ROOT)},
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_chart_browser(self): self.check_browser('--visuals-only')

    def test_diagram_browser(self): self.check_browser('--diagrams-only')

    def test_version_editor_browser(self): self.check_browser('--versions-only')
