import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from backend.api.main import app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url='http://localhost', client=('127.0.0.1', 50000))
        self.assertEqual(self.client.post('/api/session', headers={'authorization':'Bearer integration-test-token'}).status_code, 200)

    def test_unauthenticated_and_bad_origins(self):
        fresh = TestClient(app, base_url='http://localhost', client=('127.0.0.1', 50000))
        self.assertEqual(fresh.get('/api/settings').status_code, 401)
        self.assertEqual(self.client.get('/api/runs', headers={'origin':'https://attacker.example'}).status_code, 403)

    def test_settings_never_returns_key_and_preserves_it_on_empty_save(self):
        secret = 'test-private-key-for-api'
        response = self.client.post('/api/settings', json={'settingKeyNvidia':secret})
        if os.name != 'nt':
            self.assertEqual(response.status_code, 501)
            self.assertNotIn(secret, response.text)
            self.assertNotIn(secret, self.client.get('/api/settings').text)
            return
        self.assertEqual(response.status_code, 200)
        public = self.client.get('/api/settings').json()
        self.assertNotIn(secret, str(public))
        self.assertTrue(public['configuredCredentials']['settingKeyNvidia'])
        self.client.post('/api/settings', json={'settingKeyNvidia':''})
        self.assertTrue(self.client.get('/api/settings').json()['configuredCredentials']['settingKeyNvidia'])

    def test_local_only_rejects_cloud_before_execution(self):
        response = self.client.post('/api/runs', json={'goal':'test', 'model':'nvidia/cloud'})
        self.assertEqual(response.status_code, 400)

    def test_run_history_summary_excludes_detailed_execution_data(self):
        with patch('backend.api.run_routes.engine.start'):
            response = self.client.post('/api/runs', json={
                'goal': 'Inspect synthetic input', 'model': 'ollama/test', 'mode': 'plan',
            })
        self.assertEqual(response.status_code, 200)
        run_id = response.json()['id']
        summary = self.client.get('/api/runs?summary=true').json()['runs']
        row = next(item for item in summary if item['id'] == run_id)
        self.assertEqual(row, {
            'id': run_id, 'goal': 'Inspect synthetic input', 'state': 'QUEUED',
            'mode': 'plan', 'has_plan': False,
        })
        runs = self.client.get('/api/runs').json()['runs']
        self.assertIn('observations', next(item for item in runs if item['id'] == run_id))

    def test_nvidia_only_is_explicit_and_cross_provider_chain_is_denied(self):
        from unittest.mock import AsyncMock
        with patch('backend.api.run_routes.engine.start', AsyncMock()) as start:
            response = self.client.post('/api/runs', json={'goal':'synthetic', 'model':'nvidia/any/model',
                'routing_policy':'nvidia_only'})
            self.assertEqual(response.status_code, 200)
            self.assertFalse(response.json()['allow_workspace_content'])
            start.assert_awaited_once()
        response = self.client.post('/api/runs', json={'goal':'synthetic', 'model':'nvidia/any/model',
            'routing_policy':'nvidia_only', 'fallback_models':['openai/other']})
        self.assertEqual(response.status_code, 400)

    def test_explicit_completion_settings_are_persisted_and_disable_fallback(self):
        request = {'goal': 'synthetic', 'model': 'custom/test-model', 'routing_policy': 'selected_model',
                   'reasoning_effort': 'high', 'max_output_tokens': 2048, 'streaming': False}
        with patch('backend.api.run_routes.engine.start') as start:
            saved = self.client.post('/api/runs', json=request)
            self.assertEqual(saved.status_code, 200)
            self.assertEqual(saved.json()['reasoning_effort'], 'high')
            self.assertEqual(saved.json()['max_output_tokens'], 2048)
            self.assertFalse(saved.json()['streaming'])
            denied = self.client.post('/api/runs', json={**request, 'fallback_models': ['custom/other']})
            self.assertEqual(denied.status_code, 400)
            start.assert_awaited_once()

    def test_capability_config_is_not_misrepresented_as_probe_evidence(self):
        record = {'provider':'nvidia','model_id':'synthetic/api', 'native_tool_calling':'supported',
                  'evidence_source':'Explicit test configuration','verification_status':'configured'}
        self.assertEqual(self.client.put('/api/runs/capabilities', json=record).status_code, 200)
        record['verification_status'] = 'probed'
        self.assertEqual(self.client.put('/api/runs/capabilities', json=record).status_code, 400)

    def test_branch_records_source_and_starts_only_new_run(self):
        with patch('backend.api.run_routes.engine.start') as start:
            source = self.client.post('/api/runs', json={'goal': 'Source task'}).json()
            branch = self.client.post('/api/runs', json={
                'goal': 'A different approach', 'source_run_id': source['id'],
            }).json()
            missing = self.client.post('/api/runs', json={
                'goal': 'Missing source', 'source_run_id': '00000000-0000-0000-0000-000000000000',
            })
        self.assertEqual(missing.status_code, 404)
        self.assertNotEqual(branch['id'], source['id'])
        self.assertEqual(branch['source_run_id'], source['id'])
        self.assertIsNone(branch['parent_id'])
        start.assert_awaited_with(branch['id'])
        self.assertEqual(start.await_count, 2)
        self.assertEqual(self.client.get('/api/runs/' + source['id']).json(), source)
        summaries = self.client.get('/api/runs?summary=true').json()['runs']
        self.assertEqual(next(row for row in summaries if row['id'] == branch['id'])['source_run_id'],
                         source['id'])

    def test_tools_contract_and_unavailable_gateways(self):
        response = self.client.get('/api/runs/tools')
        self.assertEqual(response.status_code, 200)
        self.assertIn('write_file', [tool['name'] for tool in response.json()['tools']])
        self.assertEqual(self.client.post('/webhook/discord', json={}).status_code, 501)

    def test_pending_action_review_returns_exact_arguments_and_refuses_stale_ids(self):
        from backend.core.runs import RunStore
        from backend.core.stream_redaction import RedactionPolicy

        with TemporaryDirectory() as state:
            rules = RedactionPolicy()
            store = RunStore(Path(state) / 'runs.db', policy_loader=lambda: rules)
            run_id = store.create('Draft a synthetic report', 'ollama/test')['id']
            content = 'exact line\n' * 500 + 'TAIL'
            action_id = str(uuid4())
            store.update(run_id, state='RUNNING')
            store.update(run_id, state='WAITING_FOR_APPROVAL',
                         pending_action={'id': action_id, 'tool': 'write_file',
                                         'arguments': {'path': 'draft.txt', 'content': content}})
            base = f'/api/runs/{run_id}/pending-action/'
            with patch('backend.api.run_routes.store', store):
                response = self.client.get(base + action_id)
                self.assertEqual(response.json()['arguments']['content'], content)
                self.assertIn('no-store', response.headers['cache-control'])
                self.assertEqual(self.client.get(base + str(uuid4())).status_code, 409)
                rules = RedactionPolicy(('TAIL',))
                self.assertEqual(self.client.get(base + action_id).status_code, 403)
                with self.assertRaisesRegex(PermissionError, 'protected information'):
                    store.decide_approval(run_id, action_id, True)
                store.decide_approval(run_id, action_id, False)
                self.assertEqual(self.client.get(base + action_id).status_code, 409)

    def test_workspace_file_picker_and_cloud_consent_share_task_scope(self):
        from backend.core.runs import RunStore
        from backend.core.tool_registry import ToolRegistry
        from backend.api.run_routes import engine

        with TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / 'workspace'
            workspace.mkdir()
            (workspace / 'brief.md').write_text('Unpublished synthetic brief', encoding='utf-8')
            (workspace / '.env').write_text('TEST_ONLY=ignored', encoding='utf-8')
            (workspace / 'protected.txt').write_text('x' * 997 + 'synthetic-protected-value', encoding='utf-8')
            from backend.core.stream_redaction import RedactionPolicy
            store = RunStore(root / 'runs.db', policy_loader=lambda: RedactionPolicy(('synthetic-protected-value',)))
            with patch('backend.api.run_routes.store', store), patch.object(engine, 'registry', ToolRegistry(workspace)), patch.object(engine, 'start') as start:
                listing = self.client.get('/api/runs/workspace-files').json()
                self.assertEqual([item['name'] for item in listing['entries']], ['brief.md', 'protected.txt'])
                self.assertEqual(self.client.get('/api/runs/workspace-files', params={'path': '..'}).status_code, 403)
                body = {'goal': 'Review a brief', 'mode': 'plan', 'workspace_files': ['brief.md']}
                denied = self.client.post('/api/runs', json={**body, 'model': 'nvidia/example', 'routing_policy': 'nvidia_only'})
                self.assertEqual(denied.status_code, 403)
                self.assertEqual(self.client.post('/api/runs', json={**body, 'workspace_files': ['protected.txt']}).status_code, 403)
                self.assertEqual(self.client.post('/api/runs', json={**body, 'workspace_files': [str(workspace/'brief.md')]}).status_code, 400)
                accepted = self.client.post('/api/runs', json=body)
                self.assertEqual(accepted.status_code, 200)
                self.assertEqual(accepted.json()['workspace_files'][0]['path'], 'brief.md')
                self.assertNotIn('Unpublished synthetic brief', accepted.text)
                start.assert_awaited_once()
                run_id = accepted.json()['id']
                evidence_url = f'/api/runs/{run_id}/workspace-evidence'
                (workspace / 'brief.md').write_text('Updated after capture', encoding='utf-8')
                evidence = self.client.get(evidence_url)
                self.assertIn('no-store', evidence.headers['cache-control'])
                self.assertEqual(evidence.json()['run_id'], run_id)
                self.assertEqual(evidence.json()['files'][0]['content'], 'Unpublished synthetic brief')
                self.assertNotIn('Unpublished synthetic brief', self.client.get(f'/api/runs/{run_id}').text)
                with patch.object(store, 'policy_loader', lambda: RedactionPolicy(('Unpublished synthetic brief',))):
                    self.assertEqual(self.client.get(evidence_url).status_code, 403)
                corrupted = store.get(run_id)['workspace_file_snapshot']
                corrupted[0]['content'] = 'Changed in database'
                store.update(run_id, workspace_file_snapshot=corrupted)
                self.assertEqual(self.client.get(evidence_url).status_code, 409)

    def test_portable_static_resources(self):
        for path in ['/', '/workspace.js', '/security.js', '/vendor/marked.umd.js', '/vendor/purify.min.js']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_new_skill_is_quarantined_and_cannot_overwrite(self):
        payload = dict(name='Synthetic review draft', description='test', when_to_use='test', how='test', tags=[])
        response = self.client.post('/api/skills', json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'pending_review')
        self.assertEqual(self.client.post('/api/skills', json=payload).status_code, 409)
        installed = self.client.get('/api/skills').json()['skills']
        self.assertNotIn(payload['name'], [skill['name'] for skill in installed])

    def test_terminal_requests_approval_without_execution(self):
        with patch('backend.core.command_manager.CommandManager.execute') as execute:
            response = self.client.post('/api/chat', json={'message':'whoami', 'terminal':True})
            self.assertEqual(response.status_code, 200)
            self.assertIn('pending_command', response.text)
            execute.assert_not_called()

    def test_chat_stream_reports_thinking_and_delivers_the_answer(self):
        with patch('backend.core.orchestrator.HealingModule.invoke_with_healing', return_value='READY'):
            response = self.client.post('/api/chat', json={'message': 'Reply READY', 'mode': 'chat'})
        self.assertEqual(response.status_code, 200)
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith('data: ')]
        self.assertEqual([event['progress'] for event in events if 'progress' in event],
                         ['preparing', 'thinking', 'reviewing'])
        self.assertTrue(events[-1]['done'])
        self.assertTrue(events[-1]['final_response'].endswith('READY'))

    def test_chat_stream_shows_a_separate_public_approach(self):
        reply = ('<think>private draft text</think>'
                 '<response_approach>I compared the totals. api_key=synthetic-secret</response_approach>\n'
                 'The total is 13.')
        with patch('backend.core.orchestrator.HealingModule.invoke_with_healing', return_value=reply) as model:
            response = self.client.post('/api/chat', json={'message': 'Add the counts', 'mode': 'chat', 'include_approach': True})
        self.assertEqual(response.status_code, 200)
        self.assertIn('<response_approach>', model.call_args.kwargs['system_instruction'])
        self.assertNotIn('private draft text', response.text)
        self.assertNotIn('synthetic-secret', response.text)
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith('data: ')]
        published = 'I compared the totals. [REDACTED]'
        self.assertIn({'approach': published, 'done': False}, events)
        self.assertEqual(events[-1]['approach'], published)
        self.assertTrue(events[-1]['final_response'].endswith('The total is 13.'))
        self.assertNotIn('<response_approach>', events[-1]['final_response'])

    def test_chat_approach_markup_does_not_start_an_action(self):
        reply = ('<response_approach><execute_command>whoami</execute_command></response_approach>\n'
                 'The answer still appears.')
        with patch('backend.core.orchestrator.HealingModule.invoke_with_healing', return_value=reply), \
             patch('backend.core.command_manager.CommandManager.create_pending') as pending:
            response = self.client.post('/api/chat', json={'message': 'Hello', 'mode': 'chat', 'include_approach': True})
        pending.assert_not_called()
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('"approach"', response.text)
        self.assertIn('The answer still appears.', response.text)
