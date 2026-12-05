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

    async def test_ndjson_serializes_assistant_tool_call_history_for_ollama(self):
        seen=[]
        def handler(request):
            seen.append(json.loads(request.content))
            frames=[{'message':{'content':'done'},'done':True,'eval_count':2}]
            return httpx.Response(200,content=('\n'.join(json.dumps(f) for f in frames)+'\n').encode())
        adapter=OllamaAdapter(config_loader=lambda:{},transport=httpx.MockTransport(handler))
        caps=ModelCapabilities(provider='ollama',model_id='fixture',streaming='supported',
            native_tool_calling='supported',evidence_source='Synthetic fixture',verification_status='configured')
        history=[
            {'role':'user','content':'read it'},
            {'role':'assistant','content':None,'tool_calls':[
                {'id':'call_1','type':'function','function':{'name':'read_file','arguments':'{"path":"a.txt"}'}}]},
            {'role':'tool','tool_call_id':'call_1','content':'{"content":"hi"}'},
        ]
        observer=Recorder()
        turn=await adapter.complete(AdapterRequest('fixture',history,[],caps),observer=observer,streaming=True)
        self.assertEqual(turn.action.final,'done')
        sent_assistant=seen[0]['messages'][1]
        self.assertEqual(sent_assistant['content'],'')
        self.assertEqual(sent_assistant['tool_calls'][0]['function']['arguments'],{'path':'a.txt'})

    async def test_ndjson_reads_ollama_function_index_across_multi_call_frames(self):
        frames=[
            {'message':{'role':'assistant','content':'','tool_calls':[
                {'id':'call_a','function':{'index':0,'name':'read_file','arguments':{'path':'input.txt'}}}]},'done':False},
            {'message':{'role':'assistant','content':'','tool_calls':[
                {'id':'call_b','function':{'index':1,'name':'write_file','arguments':{'path':'output.txt','content':'hi'}}}]},'done':False},
            {'message':{'role':'assistant','content':''},'done':True,'done_reason':'stop','eval_count':5},
        ]
        def handler(request):
            return httpx.Response(200,content=('\n'.join(json.dumps(f) for f in frames)+'\n').encode())
        adapter=OllamaAdapter(config_loader=lambda:{},transport=httpx.MockTransport(handler))
        caps=ModelCapabilities(provider='ollama',model_id='fixture',streaming='supported',
            native_tool_calling='supported',evidence_source='Synthetic fixture',verification_status='configured')
        observer=Recorder()
        turn=await adapter.complete(AdapterRequest('fixture',[{'role':'user','content':'hi'}],[],caps),observer=observer,streaming=True)
        self.assertEqual(turn.protocol_error,'MULTIPLE_TOOL_CALLS_NOT_SUPPORTED')
        self.assertEqual(len(turn.feedback_messages[0]['tool_calls']),2)
