"""Exercise the production browser, session middleware, router and filesystem."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import requests
from playwright.sync_api import expect, sync_playwright

from scripts.browser_test_support import launch_browser


def test_review_existing_file(tmp_path):
    workspace = tmp_path / 'workspace'
    workspace.mkdir()
    source = workspace / 'example.py'
    original = b'def answer():\r\n    return 41'
    changed = original.replace(b'41', b'42')
    source.write_bytes(original)
    env = dict(os.environ, PRIVATE_AGENT_DATA_DIR=str(tmp_path / 'data'),
               PRIVATE_AGENT_MEMORY_DIR=str(tmp_path / 'memory'), PRIVATE_AGENT_API_TOKEN='',
               PRIVATE_AGENT_WORKSPACE=str(workspace), PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS='false')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.api.main:app',
                               '--port', str(port)], cwd=Path(__file__).resolve().parents[1], env=env)
    try:
        for _ in range(150):
            assert server.poll() is None
            try:
                if requests.get(url + '/health', timeout=1).ok:
                    break
            except requests.ConnectionError:
                pass
            time.sleep(.2)
        else:
            raise AssertionError('Local app did not start')
        with sync_playwright() as p:
            browser = launch_browser(p)
            page = browser.new_page(service_workers='block', viewport={'width': 1440, 'height': 1000})
            page.goto(url)
            page.get_by_role('button', name='Agent Workspace', exact=True).click()
            page.get_by_text('Edit a workspace file', exact=True).click()
            form = page.locator('#fileEditForm')
            form.get_by_label('Workspace file').fill('example.py')
            form.get_by_label('Find unique text').fill('41')
            form.get_by_label('Replace with').fill('42')
            preview = form.get_by_role('button', name='Preview patch')
            approve = page.get_by_role('button', name='Approve patch')
            undo = page.get_by_role('button', name='Undo edit', exact=True)
            status = page.locator('#editStatus')
            preview.click()
            expect(page.locator('#filePatch')).to_contain_text('-    return 41\n+    return 42')
            assert source.read_bytes() == original
            approve.click()
            expect(status).to_contain_text('Patch applied.')
            page.get_by_role('button', name='Verify file').click()
            expect(status).to_contain_text('File matches the approved patch byte for byte.')
            assert source.read_bytes() == changed
            undo.click()
            expect(status).to_have_text('Original file restored.')
            assert source.read_bytes() == original

            preview.click()
            expect(approve).to_be_visible()
            external = b'# user edit\n' + original
            source.write_bytes(external)
            approve.click()
            expect(status).to_contain_text('File changed')
            assert source.read_bytes() == external
            page.get_by_role('button', name='Discard review').click()
            preview.click()
            approve.click()
            expect(undo).to_be_visible()
            source.write_bytes(original)
            page.get_by_role('button', name='Verify file').click()
            expect(status).to_contain_text('File differs')
            undo.click()
            expect(status).to_contain_text('File changed')
            assert source.read_bytes() == original

            page.get_by_role('button', name='Finish without undo').click()
            outside = tmp_path / 'outside.py'
            outside.write_bytes(original)
            for name in ('../outside.py', '.git/config'):
                form.get_by_label('Workspace file').fill(name)
                preview.click()
                expect(status).to_contain_text('Choose an existing workspace')
                expect(approve).to_be_hidden()
            assert outside.read_bytes() == original
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=20)
