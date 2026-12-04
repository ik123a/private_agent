"""Verify the shipped worksheet against the real local HTTP application."""
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import requests
from playwright.sync_api import expect, sync_playwright


def test_offline_interface_review(tmp_path):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    env = dict(os.environ, PRIVATE_AGENT_API_TOKEN='', PRIVATE_AGENT_DATA_DIR=str(tmp_path/'data'),
               PRIVATE_AGENT_MEMORY_DIR=str(tmp_path/'memory'), PRIVATE_AGENT_WORKSPACE=str(tmp_path),
               PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS='false')
    server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.api.main:app', '--port', str(port)],
                              cwd=Path(__file__).resolve().parents[1], env=env)
    try:
        for _ in range(150):
            assert server.poll() is None
            try:
                if requests.get(url+'/health', timeout=1).ok:
                    break
            except requests.ConnectionError:
                pass
            time.sleep(.1)
        else:
            raise AssertionError('Server failed to start')
        with sync_playwright() as p:
            browser = p.chromium.launch(channel='msedge' if os.name == 'nt' else None,
                                        executable_path=None if os.name == 'nt' else shutil.which('chromium'))
            page = browser.new_page(service_workers='block')
            page.goto(url)
            page.get_by_text('Memory & Skills', exact=True).first.click()
            page.locator('[data-brain-tab="skills"]').click()
            opener = page.get_by_role('button', name='Review an interface')
            opener.click()
            dialog = page.get_by_role('dialog', name='Interface review')
            expect(dialog).to_be_visible()
            page.context.set_offline(True)
            fg = dialog.get_by_label('Text color')
            bg = dialog.get_by_label('Background color')
            output = dialog.locator('output')
            export = dialog.get_by_role('button', name='Download text report')
            fg.fill('#000000')
            expect(output).to_contain_text('21.000:1')
            fg.fill('#777777')
            expect(output).to_contain_text('Below threshold')
            fg.fill('#767676')
            expect(output).to_contain_text('Pass')
            bg.fill('invalid')
            expect(export).to_be_disabled()
            expect(bg).to_have_attribute('aria-invalid', 'true')
            bg.fill('#767676')
            expect(output).to_contain_text('1.000:1')
            dialog.get_by_label('Keyboard access').select_option('Needs work')
            dialog.get_by_label('Screen or component').fill('../../notes')
            notes = '<b>Check the submit button</b>'
            dialog.get_by_label('Evidence or follow-up').fill(notes)
            page.set_viewport_size({'width':390,'height':844})
            assert dialog.evaluate('d => d.scrollWidth <= d.clientWidth')
            with page.expect_download() as downloaded:
                export.click()
            assert downloaded.value.suggested_filename == 'interface-review.txt'
            report = Path(downloaded.value.path()).read_text()
            for value in (notes, '../../notes', 'Keyboard access: Needs work', 'Control names: Unchecked', '1.000:1'):
                assert value in report
            page.keyboard.press('Escape')
            expect(dialog).to_be_hidden()
            expect(opener).to_be_focused()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=20)
