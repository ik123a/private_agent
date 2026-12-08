import os
import tempfile
import unittest
from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api.security import LocalSecurityMiddleware
from backend.core.credentials import CredentialStore


class SecurityTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.add_middleware(LocalSecurityMiddleware, allowed_hosts={'testserver'}, token='test-token')

        @app.get('/api/private')
        def private():
            return {'ok': True}

        self.client = TestClient(app, client=('127.0.0.1', 50000))

    def test_sensitive_endpoint_requires_auth(self):
        self.assertEqual(self.client.get('/api/private').status_code, 401)
        response = self.client.get('/api/private', headers={'Authorization': 'Bearer test-token'})
        self.assertEqual(response.status_code, 200)

    def test_host_and_cross_site_are_rejected_even_with_token(self):
        for extra in [{'host': 'attacker.example'}, {'origin': 'https://evil.example'},
                      {'sec-fetch-site': 'cross-site'}]:
            headers = {'Authorization': 'Bearer test-token', **extra}
            self.assertEqual(self.client.get('/api/private', headers=headers).status_code, 403)

    def test_same_origin_session_cookie_is_httponly(self):
        response = self.client.post('/api/session', headers={'origin': 'http://testserver', 'authorization':'Bearer test-token'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('HttpOnly', response.headers['set-cookie'])
        self.assertEqual(self.client.get('/api/private').status_code, 200)

    def test_credential_roundtrip_and_no_plaintext_on_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = CredentialStore(Path(tmp) / 'credentials.dat')
            if os.name != 'nt':
                with self.assertRaisesRegex(RuntimeError, 'Windows DPAPI'):
                    store.set_many({'settingKeyNvidia': 'private-test-credential'})
                self.assertFalse(store.path.exists())
                self.assertFalse(store.path.with_suffix('.tmp').exists())
                return
            store.set_many({'settingKeyNvidia': 'private-test-credential'})
            self.assertEqual(store.get('settingKeyNvidia'), 'private-test-credential')
            self.assertNotIn(b'private-test-credential', store.path.read_bytes())
