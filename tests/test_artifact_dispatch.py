import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backend.core.runs import RunStore,RunEngine
from backend.core.tool_registry import ToolRegistry
from backend.core.providers import ProviderTurn
from backend.core.action_protocol import Action
from test_artifact_models import manifest


class ArtifactDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.store=RunStore(self.root/'runs.sqlite3',artifacts_enabled=True,conversation_loader=lambda:[{'id':'chat_test'}])
        self.responses=[];self.calls=[]
        async def model(prompt,**kwargs):
            self.calls.append((prompt,kwargs))
            return self.responses.pop(0)
        self.engine=RunEngine(self.store,ToolRegistry(self.root),model)

    async def asyncTearDown(self):
        await self.engine.shutdown();self.tmp.cleanup()

    def create(self,**kw):
        return self.store.create('synthetic artifact','ollama/test',allow_artifacts=True,conversation_id='chat_test',**kw)

    async def step(self,run):
        await self.engine.start(run['id']);await self.engine.wait(run['id']);return self.store.get(run['id'])

    async def test_create_approve_then_final_without_source_persistence(self):
        self.responses=[json.dumps({'tool':'artifact_create','arguments':manifest('SOURCE_ONLY_MARKER')}),'{"final":"Saved artifact"}']
        run=await self.step(self.create())
        self.assertEqual(run['state'],'WAITING_FOR_APPROVAL')
        self.assertNotIn('SOURCE_ONLY_MARKER',json.dumps(run))
        self.assertEqual(self.store.artifacts.list_metadata('chat_test'),[])
        await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        result=self.store.get(run['id'])
        self.assertEqual(result['state'],'COMPLETED')
        self.assertEqual(result['tool_calls'],1)
        self.assertEqual(len(result['interactive_artifacts']),1)
        self.assertNotIn('SOURCE_ONLY_MARKER',json.dumps(self.store.events(run['id'])))

    async def test_legacy_schemas_stay_four_and_forged_context_denied(self):
        self.assertEqual(len(self.engine.registry.schemas()),4)
        with self.assertRaises(PermissionError):self.engine.registry.validate('artifact_create',manifest())
        self.responses=[json.dumps({'tool':'artifact_create','arguments':{'artifact_ref':'forged'}})]*3
        result=await self.step(self.create())
        self.assertEqual(result['state'],'BLOCKED')
        self.assertEqual(self.store.artifacts.list_metadata('chat_test'),[])

    async def test_native_history_rehydration_and_source_read(self):
        arguments=manifest('NATIVE_SOURCE_MARKER')
        turn=ProviderTurn(action=Action(tool='artifact_create',arguments=arguments),model='ollama/test',
            assistant_message={'role':'assistant','content':None,'tool_calls':[{'id':'call_1','type':'function',
                'function':{'name':'artifact_create','arguments':json.dumps(arguments)}}]},tool_call_id='call_1',conversation_mode='native')
        self.responses=[turn,'{"final":"saved"}']
        self.engine.model.supports_turns=True
        run=await self.step(self.create())
        await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        self.assertEqual(self.store.get(run['id'])['state'],'COMPLETED')
        wire=self.calls[-1][1]['messages']
        self.assertIn('NATIVE_SOURCE_MARKER',json.dumps(wire))
        self.assertNotIn('NATIVE_SOURCE_MARKER',json.dumps(self.store.get(run['id'])))
        item=self.store.get(run['id'])['interactive_artifacts'][0]
        args=dict(artifact_id=item['artifact_id'],version=1,path='index.html',limit=6)
        self.responses=[json.dumps({'tool':'artifact_read','arguments':args}),'{"final":"read"}']
        next_run=await self.step(self.create(artifact_ids=[item['artifact_id']]))
        self.assertEqual(next_run['state'],'COMPLETED')
        self.assertIn('NATIVE',self.calls[-1][0])
        self.assertNotIn('NATIVE_SOURCE_MARKER',json.dumps(self.store.get(next_run['id'])))

    async def test_known_split_secret_rejected_before_persistence(self):
        from backend.core.stream_redaction import RedactionPolicy
        self.store.policy_loader=lambda:RedactionPolicy(['syntheticCredentialValue123456'])
        value=manifest('syntheticCredential')
        value['files'].append({'path':'other.txt','media_type':'text/plain','content':'Value123456'})
        self.responses=[json.dumps({'tool':'artifact_create','arguments':value})]*3
        result=await self.step(self.create())
        self.assertEqual(result['state'],'BLOCKED')
        self.assertNotIn('syntheticCredential',json.dumps(self.store.get(result['id'])))
        with closing(self.store.connect()) as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM artifact_drafts').fetchone()[0],0)

    async def test_rejected_native_batch_does_not_persist_artifact_source(self):
        assistant={'role':'assistant','tool_calls':[{'id':f'call_{n}','type':'function',
            'function':{'name':'artifact_create','arguments':json.dumps(manifest('REJECTED_BATCH_SOURCE'))}} for n in range(2)]}
        feedback=[assistant]+[{'role':'tool','tool_call_id':f'call_{n}','content':'{"error":"multiple calls rejected"}'} for n in range(2)]
        self.responses=[ProviderTurn(action=None,protocol_error='batch',feedback_messages=feedback),'{"final":"No artifact"}']
        result=await self.step(self.create())
        self.assertNotIn('REJECTED_BATCH_SOURCE',json.dumps(result))
        self.assertNotIn('REJECTED_BATCH_SOURCE',json.dumps(self.store.events(result['id'])))
        self.assertEqual(len(result['provider_messages']),3)
