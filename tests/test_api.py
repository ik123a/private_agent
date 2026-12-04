import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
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
        from backend.core.credentials import CredentialStore

        # Exercise the real store and API with a test-only, in-memory vault.
        records = {}
        def protect(data, decrypt=False):
            if decrypt:
                return records[data]
            handle = str(len(records)).encode()
            records[handle] = data
            return handle

        secret = 'test-private-key-for-api'
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch('backend.core.credentials.DATA_DIR', folder), patch(
                    'backend.api.main.SETTINGS_PATH', str(folder / 'settings.json')), patch(
                    'backend.core.credentials._protect', side_effect=protect):
                response = self.client.post('/api/settings', json={'settingKeyNvidia': secret})
                self.assertEqual(response.status_code, 200)
                public = self.client.get('/api/settings').json()
                self.assertNotIn(secret, str(public))
                self.assertTrue(public['configuredCredentials']['settingKeyNvidia'])
                response = self.client.post('/api/settings', json={'settingKeyNvidia': ''})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(CredentialStore().get('settingKeyNvidia'), secret)
                self.assertTrue(self.client.get('/api/settings').json()['configuredCredentials']['settingKeyNvidia'])
                self.assertNotIn(secret, (folder / 'settings.json').read_text())

    def test_local_only_rejects_cloud_before_execution(self):
        response = self.client.post('/api/runs', json={'goal':'test', 'model':'nvidia/cloud'})
        self.assertEqual(response.status_code, 400)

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

    def test_capability_config_is_not_misrepresented_as_probe_evidence(self):
        record = {'provider':'nvidia','model_id':'synthetic/api', 'native_tool_calling':'supported',
                  'evidence_source':'Explicit test configuration','verification_status':'configured'}
        self.assertEqual(self.client.put('/api/runs/capabilities', json=record).status_code, 200)
        record['verification_status'] = 'probed'
        self.assertEqual(self.client.put('/api/runs/capabilities', json=record).status_code, 400)

    def test_tools_contract_and_unavailable_gateways(self):
        response = self.client.get('/api/runs/tools')
        self.assertEqual(response.status_code, 200)
        self.assertIn('write_file', [tool['name'] for tool in response.json()['tools']])
        self.assertEqual(self.client.post('/webhook/discord', json={}).status_code, 501)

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
