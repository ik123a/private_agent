import hashlib
import unittest
from fastapi.testclient import TestClient
from backend.api.preview_assets import build_preview_app


class PreviewAssetTests(unittest.TestCase):
    def make(self, **changes):
        files = {'renderer.html': (b'<!doctype html><title>Trusted renderer</title>', 'text/html'),
                 'renderer.js': (b'"use strict";', 'text/javascript'),
                 'worker.js': (b'"use strict";', 'text/javascript')}
        values = dict(assets=files, hashes={name: hashlib.sha256(body).hexdigest() for name, (body, _) in files.items()},
                      authority='127.0.0.2:18391', parent_origin='http://127.0.0.1:8005')
        values.update(changes)
        return build_preview_app(**values)

    def client(self):
        return TestClient(self.make(), base_url='http://127.0.0.2:18391', client=('127.0.0.1', 53000))

    def test_exact_assets_only_and_private_routes_absent(self):
        with self.client() as client:
            self.assertEqual(client.get('/renderer.html').status_code, 200)
            for path in ['/api/session', '/api/artifacts', '/openapi.json', '/docs', '/.env', '/renderer.html/extra', '/%2e%2e/worker.js']:
                self.assertEqual(client.get(path).status_code, 404, path)
            for path in ['/worker.js/', '/renderer.html/']:
                self.assertEqual(client.get(path, follow_redirects=False).status_code, 404, path)

    def test_host_and_credentials_fail_closed(self):
        with self.client() as client:
            for headers in [{'Host': 'localhost:18391'}, {'Cookie': 'private_agent_session=synthetic'},
                            {'Authorization': 'Bearer synthetic'}]:
                self.assertEqual(client.get('/worker.js', headers=headers).status_code, 403)

    def test_non_loopback_peer_denied(self):
        with TestClient(self.make(), base_url='http://127.0.0.2:18391', client=('192.0.2.1', 5000)) as client:
            self.assertEqual(client.get('/worker.js').status_code, 403)

    def test_csp_is_specific_and_source_not_executable_here(self):
        with self.client() as client:
            response = client.get('/renderer.html')
            csp = response.headers['content-security-policy']
            self.assertIn("default-src 'none'", csp)
            self.assertIn('frame-ancestors http://127.0.0.1:8005', csp)
            self.assertNotIn("'unsafe-eval'", csp)
            self.assertNotIn("'unsafe-inline'", csp.split('script-src ')[1].split(';')[0])
            self.assertIn('http://127.0.0.2:18391/worker.js', csp)
            self.assertNotIn('set-cookie', response.headers)
            self.assertEqual(response.headers['cache-control'], 'no-store')
            self.assertEqual(response.headers['access-control-allow-origin'], '*')
            self.assertNotIn('access-control-allow-credentials', response.headers)
            self.assertEqual(client.post('/renderer.html', content='<script>bad()</script>').status_code, 405)

    def test_bad_origins_asset_names_mime_or_hash_are_refused(self):
        for change in [dict(parent_origin='https://example.com'), dict(parent_origin='http://user@127.0.0.1:8005'),
                       dict(parent_origin='http://127.0.0.2:18391'), dict(authority='0.0.0.0:8000'),
                       dict(authority='127.0.0.1:8005'), dict(authority='127.0.0.2:0'),
                       dict(hashes={}), dict(assets={'../bad': (b'x', 'text/html')})]:
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                self.make(**change)

    def test_headers_also_apply_to_failures_and_options(self):
        with self.client() as client:
            for path, method in [('/unknown', 'get'), ('/worker.js', 'options')]:
                response = getattr(client, method)(path)
                self.assertEqual(response.headers['cache-control'], 'no-store')
                self.assertEqual(response.headers['x-content-type-options'], 'nosniff')
