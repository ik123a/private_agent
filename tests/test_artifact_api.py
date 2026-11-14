import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,AsyncMock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api.security import LocalSecurityMiddleware
from backend.api.artifact_routes import build_artifact_router
from backend.api import run_routes
from backend.core.runs import RunStore
from test_artifact_models import manifest
import test_artifact_store as store_cases


class ArtifactApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'db'
        self.store=RunStore(self.path,artifacts_enabled=True,conversation_loader=lambda:[{'id':'chat_test'}])
        self.app=FastAPI();self.app.add_middleware(LocalSecurityMiddleware,allowed_hosts={'testserver'},token='synthetic-token')
        self.app.include_router(build_artifact_router(lambda:self.store));self.app.include_router(run_routes.run_router)
        self.client=TestClient(self.app,client=('127.0.0.1',50000))
        self.headers={'authorization':'Bearer synthetic-token'}
        helper=store_cases.ArtifactStoreTests();helper.store=self.store
        run=helper.propose(manifest('API_PRIVATE_SOURCE'));self.pending=run
        self.receipt=helper.execute(run)
        self.url='/api/artifacts/'+self.receipt['artifact_id']

    def tearDown(self):self.client.close();self.tmp.cleanup()

    def test_auth_independent_of_frontend(self):
        for url in ['/api/artifacts/capabilities',self.url,self.url+'/versions/1',self.url+'/versions/1/download']:
            self.assertEqual(self.client.get(url).status_code,401)
            self.assertEqual(self.client.get(url,headers={**self.headers,'origin':'null'}).status_code,403)
            self.assertEqual(self.client.get(url,headers={**self.headers,'origin':'http://127.0.0.1:9999'}).status_code,403)
        preview=self.url+'/versions/1/preview'
        self.assertEqual(self.client.post(preview,json={}).status_code,401)
        self.assertEqual(self.client.post(preview,json={},headers={**self.headers,'origin':'null'}).status_code,403)
        self.assertEqual(self.client.post(preview,json={},headers=self.headers).status_code,403)

    def test_json_retrieval_metadata_and_download(self):
        response=self.client.get(self.url,headers=self.headers)
        self.assertEqual(response.status_code,200);self.assertNotIn('API_PRIVATE_SOURCE',response.text)
        response=self.client.get(self.url+'/versions/1',headers=self.headers)
        self.assertIn('application/json',response.headers['content-type'])
        self.assertIn('no-store',response.headers['cache-control'])
        self.assertEqual(response.json()['files'][0]['content'],'API_PRIVATE_SOURCE')
        export=self.client.get(self.url+'/versions/1/download',headers=self.headers)
        self.assertEqual(export.content,self.store.artifacts.download(self.receipt['artifact_id'],1))
        self.assertIn('attachment;',export.headers['content-disposition'])
        self.assertEqual(self.client.get(self.url+'/versions',headers=self.headers).json()['versions'][0]['version'],1)

    def test_unsupported_mutations_and_bad_paths(self):
        for method,path in [('delete',self.url)]:
            self.assertIn(self.client.request(method,path,headers=self.headers,json={}).status_code,[404,405])
        for path in [self.url+'/versions',self.url+'/restore']:
            self.assertEqual(self.client.post(path,headers=self.headers,json={}).status_code,422)
        for path in ['/api/artifacts/not-an-id',self.url+'/versions/0',self.url+'/versions/51',
                     '/api/artifacts?conversation_id=../x','/api/artifacts?conversation_id=chat_test&cursor=-1']:
            self.assertEqual(self.client.get(path,headers=self.headers).status_code,422,path)

    def test_capabilities_disabled_and_pending_owned(self):
        caps=self.client.get('/api/artifacts/capabilities',headers=self.headers).json()
        self.assertEqual(caps['preview_types'],[])
        helper=store_cases.ArtifactStoreTests();helper.store=self.store;run=helper.propose()
        result=self.client.get('/api/runs/'+run['id']+'/pending-artifact',headers=self.headers)
        self.assertEqual(result.status_code,200);self.assertEqual(result.json()['action_id'],run['pending_action']['id'])
        self.assertEqual(self.client.get('/api/runs/'+self.pending['id']+'/pending-artifact',headers=self.headers).status_code,409)
        self.store.artifacts.enabled=False
        self.assertEqual(self.client.get('/api/artifacts/capabilities',headers=self.headers).json()['accepted_types'],[])
        self.assertEqual(self.client.get(self.url,headers=self.headers).status_code,403)
        self.store.artifacts.enabled=True
        self.assertEqual(self.client.get(self.url,headers=self.headers).status_code,200)

    def test_run_optin_and_wire_limits(self):
        with patch.object(run_routes,'store',self.store),patch.object(run_routes.engine,'start',AsyncMock()) as start:
            args={'goal':'create','model':'ollama/test','conversation_id':'chat_test','allow_artifacts':True}
            response=self.client.post('/api/runs',headers=self.headers,json=args)
            self.assertEqual(response.status_code,200,response.text)
            self.assertTrue(response.json()['allow_artifacts'])
            for headers,content,code in [({},b' '*98305,413),({'content-encoding':'gzip'},b'{}',422),
                    ({},b'{"goal": "bad", "files":"PRIVATE_BAD_SOURCE"}',422),
                    ({},('['*14+'0'+']'*14).encode(),422)]:
                result=self.client.post('/api/runs',headers={**self.headers,**headers},content=content)
                self.assertEqual(result.status_code,code,result.text)
                self.assertNotIn('PRIVATE_BAD_SOURCE',result.text)
            self.assertEqual(start.await_count,1)
            cloud={**args,'model':'nvidia/test','routing_policy':'selected_model'}
            self.assertEqual(self.client.post('/api/runs',headers=self.headers,json=cloud).status_code,403)
