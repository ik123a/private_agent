import json
import unittest
from backend.core.providers import ProviderTurn
from backend.core.action_protocol import Action
from backend.core.artifact_models import ArtifactError
from backend.core.stream_redaction import RedactionPolicy
import test_artifact_dispatch as dispatch
from test_artifact_models import manifest


def turn(source,call_id='same_call',native=True):
    args=manifest(source)
    assistant={'role':'assistant','content':source}
    if native:
        assistant['tool_calls']=[{'id':call_id,'type':'function','function':{'name':'artifact_create','arguments':json.dumps(args)}}]
    else:assistant['content']=json.dumps({'tool':'artifact_create','arguments':args})
    return ProviderTurn(action=Action(tool='artifact_create',arguments=args),assistant_message=assistant,
        tool_call_id=call_id if native else None,model='ollama/test',conversation_mode='native' if native else 'json')


class ArtifactReviewTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=dispatch.ArtifactDispatchTests.asyncSetUp
    asyncTearDown=dispatch.ArtifactDispatchTests.asyncTearDown
    create=dispatch.ArtifactDispatchTests.create
    step=dispatch.ArtifactDispatchTests.step

    async def test_artifact_native_prose_and_stream_tokens_are_not_durable(self):
        value=turn('NATIVE_PROSE_SOURCE')
        async def model(prompt,**kw):
            observer=kw['observer'];value.attempt_id=await observer.begin('ollama/test',True)
            await observer.emit(value.attempt_id,'model_token',{'text':'NATIVE_PROSE_SOURCE'})
            await observer.emit(value.attempt_id,'model_reasoning_delta',{'text':'NATIVE_PROSE_SOURCE'})
            return value
        model.supports_stream_events=True;model.supports_turns=True;self.engine.model=model
        run=await self.step(self.create(allow_provider_reasoning=True))
        self.assertEqual(run['state'],'WAITING_FOR_APPROVAL')
        self.assertNotIn('NATIVE_PROSE_SOURCE',json.dumps(run))
        self.assertNotIn('NATIVE_PROSE_SOURCE',json.dumps(self.store.events(run['id'])))

    async def test_json_assistant_source_uses_private_reference(self):
        self.responses=[turn('JSON_ASSISTANT_SOURCE',native=False),'{"final":"saved"}']
        self.engine.model.supports_turns=True
        run=await self.step(self.create())
        self.assertNotIn('JSON_ASSISTANT_SOURCE',json.dumps(run))
        await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        self.assertIn('JSON_ASSISTANT_SOURCE',json.dumps(self.calls[-1][1]['messages']))
        self.assertNotIn('JSON_ASSISTANT_SOURCE',json.dumps(self.store.get(run['id'])))

    async def test_reused_call_id_preserves_earlier_action_reference(self):
        self.responses=[turn('FIRST_SOURCE'),turn('SECOND_SOURCE'),'{"final":"saved two"}']
        self.engine.model.supports_turns=True
        run=await self.step(self.create())
        await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        run=self.store.get(run['id']);messages=run['provider_messages']
        first=json.loads(messages[0]['tool_calls'][0]['function']['arguments'])
        second=json.loads(messages[2]['tool_calls'][0]['function']['arguments'])
        self.assertNotEqual(first,second)
        await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        wire=json.dumps(self.calls[-1][1]['messages'])
        self.assertIn('FIRST_SOURCE',wire);self.assertIn('SECOND_SOURCE',wire)

    async def test_credential_changes_block_draft_history_rehydration(self):
        self.responses=[turn('NEWLY_RECOGNIZED_CREDENTIAL'),'{"final":"saved"}']
        self.engine.model.supports_turns=True
        run=await self.step(self.create())
        await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        run=self.store.get(run['id'])
        self.store.policy_loader=lambda:RedactionPolicy(['NEWLY_RECOGNIZED_CREDENTIAL'])
        with self.assertRaises(ArtifactError):
            self.store.artifacts.resolve_history(run['provider_messages'],self.store.artifacts.context(run,'wire'))

    async def test_rolled_back_artifact_commit_can_resume_explicitly(self):
        self.responses=[json.dumps({'tool':'artifact_create','arguments':manifest()}),'{"final":"saved"}']
        run=await self.step(self.create())
        self.store.artifacts.fault=lambda at:(_ for _ in ()).throw(RuntimeError('synthetic')) if at=='version_inserted' else None
        await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        run=self.store.get(run['id'])
        self.assertIsNone(run['in_flight']);self.assertIsNotNone(run['pending_action'])
        self.assertIn('ARTIFACT_TRANSACTION_FAILED',run['blocker'])
        self.store.artifacts.fault=lambda at:None
        final=await self.step(run)
        self.assertEqual(final['state'],'COMPLETED')
        self.assertEqual(len(final['interactive_artifacts']),1)
