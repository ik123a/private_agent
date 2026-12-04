"""Run discovery via the local store, real API and browser workspace."""
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest
import requests
from playwright.sync_api import expect, sync_playwright

from backend.core.runs import RunStore
from backend.core.stream_redaction import RedactionPolicy

ROOT = Path(__file__).resolve().parents[1]


def proposal(store, goal):
    run = store.create(goal, 'ollama/fixture')
    return store.update(run['id'], state='WAITING_FOR_APPROVAL', pending_action={
        'id': run['id'] + '-action', 'fingerprint': 'fixture', 'tool': 'write_file',
        'arguments': {'path': 'release-notes.md', 'content': 'Synthetic release notes'}})


def test_library_excludes_expired_actions_and_paginates(tmp_path):
    store = RunStore(tmp_path / 'runs.sqlite3')
    with patch('time.time', return_value=1000):
        proposal(store, 'Expired proposal')
    oldest = proposal(store, 'Review Straße')
    newest = proposal(store, 'Review STRASSE')
    first = store.library_page('strasse', reviews=True, limit=1)
    assert first['runs'][0]['id'] == newest['id']
    assert set(first['runs'][0]) == {'id', 'goal', 'state', 'created_at', 'expires_at'}
    second = store.library_page('strasse', reviews=True, before=first['next'], limit=1)
    assert second['runs'][0]['id'] == oldest['id']
    assert second['next'] is None
    assert len(store.library_page(reviews=True)['runs']) == 2
    assert len(store.library_page()['runs']) == 3


def test_library_search_uses_current_public_goal(tmp_path):
    store = RunStore(tmp_path / 'runs.sqlite3')
    store.create('Review synthetic-private-value', 'ollama/fixture')
    store.policy_loader = lambda: RedactionPolicy(['synthetic-private-value'])
    assert store.library_page('synthetic-private-value')['runs'] == []
    assert store.library_page('review')['runs'][0]['goal'] == 'Review [REDACTED]'


@pytest.fixture
def local_library(tmp_path):
    data = tmp_path / 'data'
    workspace = tmp_path / 'workspace'
    workspace.mkdir()
    env = dict(os.environ, PRIVATE_AGENT_DATA_DIR=str(data), PRIVATE_AGENT_MEMORY_DIR=str(tmp_path/'memory'),
               PRIVATE_AGENT_WORKSPACE=str(workspace), PRIVATE_AGENT_API_TOKEN='',
               PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS='false')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.api.main:app', '--port', str(port)],
                               cwd=ROOT, env=env)
    try:
        for _ in range(150):
            assert process.poll() is None
            try:
                if requests.get(url + '/health', timeout=1).ok:
                    break
            except requests.ConnectionError:
                pass
            time.sleep(.1)
        else:
            pytest.fail('Local server did not start')
        yield url, RunStore(data/'runs.sqlite3'), workspace
    finally:
        process.terminate()
        process.wait(timeout=20)


def test_workspace_search_and_review_in_chromium(local_library):
    url, store, workspace = local_library
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge' if os.name == 'nt' else None,
                                             executable_path=None if os.name == 'nt' else shutil.which('chromium'))
        page = browser.new_page(viewport={'width': 1440, 'height': 960}, service_workers='block')
        page.goto(url)
        page.get_by_role('button', name='Agent Workspace', exact=True).click()
        expect(page.get_by_role('status').filter(has_text='No runs yet')).to_be_visible()
        old = store.create('Recover the archive index', 'ollama/fixture')
        for i in range(102):
            store.create(f'Check build record {i + 1}', 'ollama/fixture')
        for goal in ['Summarize release changes', 'Check the packaging manifest', 'Review the accessibility checklist']:
            store.create(goal, 'ollama/fixture')
        proposal(store, 'Prepare release notes')
        page.get_by_role('button', name='All runs', exact=True).click()
        page.get_by_role('button', name='Next', exact=True).click()
        expect(page.get_by_role('button', name='Previous', exact=True)).to_be_visible()
        page.get_by_role('button', name='Previous', exact=True).click()
        search = page.get_by_role('searchbox', name='Search run goals')
        search.fill('archive index')
        entry = page.locator('#runList button')
        expect(entry).to_have_count(1)
        entry.focus()
        page.keyboard.press('Enter')
        expect(page.locator('#detailHeading')).to_have_text(old['goal'])
        expect(page.locator('#detailHeading')).to_be_focused()
        search.fill('no synthetic match')
        expect(page.locator('#libraryStatus')).to_have_text('No matching runs.')
        search.fill('')
        page.get_by_role('button', name='Needs review').click()
        expect(entry).to_have_count(1)
        entry.click()
        expect(page.locator('#detailHeading')).to_have_text('Prepare release notes')
        expect(page.get_by_role('button', name='Approve action')).to_be_visible()
        assert not (workspace/'release-notes.md').exists()
        for width, label in [(1440, 'desktop'), (390, 'mobile')]:
            page.set_viewport_size({'width': width, 'height': 960 if width > 500 else 844})
            page.locator('#agentWorkspace').evaluate('(node) => node.scrollTop = 0')
            assert page.locator('#agentWorkspace').evaluate('node => node.scrollWidth <= node.clientWidth')
            if folder := os.environ.get('RUN_LIBRARY_SCREENSHOTS'):
                page.screenshot(path=str(Path(folder)/f'run-library-{label}.png'))
        page.get_by_role('button', name='Reject', exact=True).click()
        expect(page.locator('#libraryStatus')).to_have_text('No current approvals to review.')
        assert not (workspace/'release-notes.md').exists()
        browser.close()

@pytest.mark.parametrize('width', [1440, 390])
@pytest.mark.parametrize('motion', ['no-preference', 'reduce'])
def test_workspace_motion_tracks_navigation(local_library, width, motion):
    url, store, _ = local_library
    proposal(store, 'Pending review')
    store.create('Latest run', 'ollama/fixture')
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge' if os.name == 'nt' else None,
                                             executable_path=None if os.name == 'nt' else shutil.which('chromium'))
        page = browser.new_page(viewport={'width': width, 'height': 900}, reduced_motion=motion)
        page.add_init_script("""window.motionEvents = [];
            document.addEventListener('animationstart', e => {
                if (['workspace-enter','run-detail-enter'].includes(e.animationName))
                    motionEvents.push(e.animationName);
            });
            document.addEventListener('transitionrun', e => {
                if (e.target.matches('.library-views') && e.propertyName === 'transform')
                    motionEvents.push('mode-slide');
            });""")
        page.goto(url)
        page.get_by_role('button', name='Agent Workspace', exact=True).click()
        heading = page.locator('#detailHeading')
        expect(heading).to_have_text('Latest run')
        if motion == 'no-preference':
            page.wait_for_function("motionEvents.includes('run-detail-enter')")
        else:
            assert page.locator('.run-detail-top').evaluate('e => getComputedStyle(e).animationName') == 'none'
        review = page.get_by_role('button', name='Needs review')
        review.focus()
        page.keyboard.press('Enter')
        expect(heading).to_have_text('Pending review')
        expect(review).to_be_focused()
        expected = [] if motion == 'reduce' else ['mode-slide', 'run-detail-enter', 'run-detail-enter', 'workspace-enter']
        page.wait_for_function('expected => JSON.stringify([...motionEvents].sort()) === JSON.stringify(expected)',
                               arg=expected)
        page.evaluate('window.mountedHeading = document.querySelector("#detailHeading")')
        # Change the live list while retaining both the view and selected run.
        proposal(store, 'Another pending review')
        expect(page.locator('#runList button')).to_have_count(2)
        review.click()
        expect(heading).to_have_text('Pending review')
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        assert page.evaluate('mountedHeading === document.querySelector("#detailHeading")')
        assert sorted(page.evaluate('motionEvents')) == expected
        browser.close()
