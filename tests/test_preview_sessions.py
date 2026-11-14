import hashlib
import unittest
from pathlib import Path
import requests
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api.security import LocalSecurityMiddleware
from backend.core.preview_sessions import PreviewManager


class PreviewSessionTests(unittest.TestCase):
    def test_loopback_start_immutable_assets_and_shutdown(self):
        manager=PreviewManager()
        try:
            descriptor=manager.open({'artifact_id':'synthetic-id','version':1,'source_digest':'a'*64,'files':[]},'http://127.0.0.1:18080')
            origin=descriptor['origin'];self.assertTrue(origin.startswith('http://127.0.0.2:'))
            session=requests.Session();session.trust_env=False
            response=session.get(origin+'/renderer.js',timeout=3)
            self.assertEqual(response.status_code,200)
            self.assertNotIn('__PARENT_ORIGIN__',response.text)
            self.assertIn('http://127.0.0.1:18080',response.text)
            self.assertEqual(session.get(origin+'/api/session',timeout=3).status_code,404)
            self.assertEqual(session.get(origin+'/worker.js',headers={'Cookie':'synthetic=x'},timeout=3).status_code,403)
            self.assertEqual(hashlib.sha256(descriptor['wire'].encode()).hexdigest(),descriptor['sha256'])
            self.assertNotIn('files',descriptor['url'])
            self.assertEqual(len(descriptor['nonce']),64)
        finally:manager.close()
        self.assertEqual(manager.origins,())

    def test_corrupt_assets_fail_closed_and_invalid_origin_never_binds(self):
        manager=PreviewManager(asset_dir=Path('missing-preview-assets'))
        with self.assertRaises(ValueError):manager.open({},'http://127.0.0.1:8005')
        self.assertEqual(manager.origins,())
        with self.assertRaises(ValueError):PreviewManager().open({},'http://example.com')

    def test_document_csp_knows_exact_listener_before_any_frame_is_created(self):
        from backend.core.preview_sessions import preview_manager
        app=FastAPI();app.add_middleware(LocalSecurityMiddleware)
        @app.get('/')
        def root():return {'ok':True}
        try:
            with patch.dict('os.environ',{'PRIVATE_AGENT_ARTIFACTS_ENABLED':'true','PRIVATE_AGENT_PREVIEWS_ENABLED':'true'}):
                with TestClient(app,base_url='http://127.0.0.1:18397',client=('127.0.0.1',50000)) as client:
                    response=client.get('/')
                    self.assertIn('frame-src http://127.0.0.2:',response.headers['content-security-policy'])
        finally:preview_manager.close()
