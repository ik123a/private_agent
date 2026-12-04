import uuid
import unittest
import asyncio
import test_artifact_api as fixtures


class VersionApiTests(unittest.TestCase):
    setUp=fixtures.ArtifactApiTests.setUp
    tearDown=fixtures.ArtifactApiTests.tearDown

    def body(self):
        return {'request_id':str(uuid.uuid4()),'expected_version':1,'entrypoint':'index.html',
                'files':[{'path':'index.html','media_type':'text/html','content':'<p>saved user edit</p>'}]}

    def test_user_save_requires_auth_origin_and_closed_bounded_input(self):
        body=self.body();url=self.url+'/versions'
        self.assertEqual(self.client.post(url,json=body).status_code,401)
        self.assertEqual(self.client.post(url,json=body,headers={**self.headers,'origin':'null'}).status_code,403)
        self.assertEqual(self.client.post(url,json={**body,'run_id':'forged'},headers=self.headers).status_code,422)
        self.assertEqual(self.client.post(url,content=b' '*98305,headers=self.headers).status_code,413)
        result=self.client.post(url,json=body,headers=self.headers)
        self.assertEqual(result.status_code,200,result.text);self.assertEqual(result.json()['version'],2)
        self.assertIn('no-store',result.headers['cache-control']);self.assertNotIn('saved user edit',result.text)
        self.assertEqual(self.client.post(url,json=body,headers=self.headers).json(),result.json())
        body['request_id']=str(uuid.uuid4())
        self.assertEqual(self.client.post(url,json=body,headers=self.headers).status_code,409)
        restore={'request_id':str(uuid.uuid4()),'expected_version':2,'version':1,'confirmed':False}
        self.assertEqual(self.client.post(self.url+'/restore',json=restore,headers=self.headers).status_code,403)
        restore['confirmed']=True
        self.assertEqual(self.client.post(self.url+'/restore',json=restore,headers=self.headers).json()['version'],3)

    def test_disabled_mutations_preserve_history(self):
        self.store.artifacts.enabled=False
        self.assertEqual(self.client.post(self.url+'/versions',json=self.body(),headers=self.headers).status_code,403)
        self.store.artifacts.enabled=True
        self.assertEqual(len(self.store.artifacts.versions(self.receipt['artifact_id'])),1)

    def test_stalled_request_body_returns_timeout_without_mutation(self):
        class SlowRequest:
            headers={}
            async def stream(self):
                await asyncio.sleep(30)
                yield b'{}'
        routes=[sub for route in self.app.routes for sub in (route.original_router.routes if hasattr(route,'original_router') else [route])]
        endpoint=next(route.endpoint for route in routes if getattr(route,'path',None)=='/api/artifacts/{identifier}/versions' and 'POST' in getattr(route,'methods',()))
        result=asyncio.run(endpoint(self.receipt['artifact_id'],SlowRequest()))
        self.assertEqual(result.status_code,408)
        self.assertEqual(len(self.store.artifacts.versions(self.receipt['artifact_id'])),1)
