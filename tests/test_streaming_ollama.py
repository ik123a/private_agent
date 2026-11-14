import json
import unittest
import httpx
from backend.core.ollama_adapter import OllamaAdapter
from backend.core.providers import AdapterRequest
from backend.core.capabilities import ModelCapabilities
from test_streaming_providers import Recorder


class OllamaTests(unittest.IsolatedAsyncioTestCase):
    async def test_ndjson_real_stream_and_reasoning_gates(self):
        seen=[]
        def handler(request):
            seen.append(json.loads(request.content))
            frames=[{'message':{'content':'{"final":"hello ', 'thinking':'private'}},
                {'message':{'content':'world"}'},'done':True,'eval_count':4}]
            return httpx.Response(200,content=('\n'.join(json.dumps(f) for f in frames)+'\n').encode())
        adapter=OllamaAdapter(config_loader=lambda:{},transport=httpx.MockTransport(handler))
        caps=ModelCapabilities(provider='ollama',model_id='fixture',streaming='supported',
            evidence_source='Synthetic fixture',verification_status='configured')
        observer=Recorder()
        turn=await adapter.complete(AdapterRequest('fixture',[],[],caps),observer=observer,streaming=True,allow_reasoning=True)
        self.assertEqual(turn.action.final,'hello world')
        self.assertIsNone(turn.reasoning)
        self.assertTrue(seen[0]['stream'])
        self.assertNotIn('private',str(observer.events))

    def test_remote_endpoint_cannot_impersonate_local(self):
        with self.assertRaises(PermissionError):
            OllamaAdapter(config_loader=lambda:{'settingBaseOllama':'http://remote.example'})._connection()
