"""Real durable engine, temporary workspace, synthetic model/tool responses."""
import json
import asyncio
import copy
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch
from backend.core.runs import RunStore, RunEngine
from backend.core.tool_registry import ToolRegistry
from backend.core.providers import ProviderRequestError
from test_artifact_models import manifest


class ToolReceiptTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.store=RunStore(self.root/'runs.db');self.registry=ToolRegistry(self.root)
        self.responses=[]
        async def model(*args,**kwargs):return self.responses.pop(0)
        self.engine=RunEngine(self.store,self.registry,model)

    async def asyncTearDown(self):
        await self.engine.shutdown();self.temp.cleanup()

    async def run_to_stop(self,run):
        await self.engine.start(run['id']);await self.engine.wait(run['id'])
        return self.store.get(run['id'])

    async def test_truthy_string_is_not_verified_tool_output(self):
        self.responses=['{"tool":"read_file","arguments":{"path":"input.txt"}}','{"final":"Synthetic answer"}']
        with patch.object(self.registry,'execute',AsyncMock(return_value={'verified':'false','content':'unverified'})):
            result=await self.run_to_stop(self.store.create('fixture','ollama/fixture'))
        self.assertEqual(result['state'],'BLOCKED')
        receipt=next(iter(result['tool_receipts'].values()))
        self.assertEqual(receipt['outcome'],'FAILED_NO_EFFECT')
        self.assertFalse(receipt['verified'])
        self.assertEqual(receipt['failure']['category'],'verification')

    async def test_success_receipt_binds_action_run_and_output_without_raw_data(self):
        (self.root/'input.txt').write_text('synthetic observation',encoding='utf-8')
        self.responses=['{"tool":"read_file","arguments":{"path":"input.txt"}}','{"final":"Synthetic response"}']
        result=await self.run_to_stop(self.store.create('fixture','ollama/fixture'))
        self.assertEqual(result['state'],'COMPLETED')
        receipt=next(iter(result['tool_receipts'].values()))
        self.assertEqual(receipt['run_id'],result['id'])
        self.assertEqual(receipt['action_id'],result['observations'][0]['action_id'])
        self.assertEqual(receipt['outcome'],'SUCCEEDED');self.assertIs(receipt['verified'],True)
        self.assertEqual(len(receipt['arguments_digest']),64);self.assertEqual(len(receipt['output_digest']),64)
        self.assertNotIn('synthetic observation',json.dumps(receipt))
        self.assertNotEqual(receipt['attempt_id'],receipt['action_id'])
        self.assertEqual(self.store.get(result['id'])['tool_receipts'],result['tool_receipts'])

    async def test_uncertain_effect_receipt_survives_restart_and_blocks_retry(self):
        self.responses=['{"tool":"write_file","arguments":{"path":"result.txt","content":"fixture"}}']
        run=await self.run_to_stop(self.store.create('fixture','ollama/fixture'))
        async def uncertain(*args,**kwargs):
            (self.root/'result.txt').write_text('synthetic effect',encoding='utf-8')
            raise RuntimeError('synthetic-private-error')
        with patch.object(self.registry,'execute',side_effect=uncertain) as execute:
            await self.engine.approve(run['id'],True,run['pending_action']['id'])
            await self.engine.wait(run['id'])
        self.assertEqual(execute.call_count,1)
        result=self.store.get(run['id']);receipt=next(iter(result['tool_receipts'].values()))
        self.assertEqual(result['state'],'BLOCKED');self.assertEqual(receipt['outcome'],'UNCERTAIN')
        self.assertTrue(receipt['failure']['uncertain']);self.assertFalse(receipt['failure']['retryable'])
        self.assertNotIn('synthetic-private-error',json.dumps(receipt))
        restored=RunStore(self.root/'runs.db');restored.recover_interrupted()
        self.assertEqual(restored.get(run['id'])['tool_receipts'],result['tool_receipts'])
        with self.assertRaises(ValueError):await self.engine.start(run['id'])

    async def test_restart_reconciles_dispatched_receipt_as_uncertain(self):
        run=self.store.create('fixture','ollama/fixture')
        action={'id':str(uuid.uuid4()),'tool':'write_file','arguments':{'path':'result.txt','content':'fixture'}}
        self.store.update(run['id'],state='RUNNING',in_flight=action,tool_calls=1,event='tool_started')
        self.assertEqual(self.store.get(run['id'])['tool_receipts'][action['id']]['outcome'],'DISPATCHED')
        restored=RunStore(self.root/'runs.db');restored.recover_interrupted()
        result=restored.get(run['id']);receipt=result['tool_receipts'][action['id']]
        self.assertEqual(result['state'],'BLOCKED');self.assertEqual(receipt['outcome'],'UNCERTAIN')
        self.assertEqual(receipt['failure']['category'],'interrupted')

    async def test_restart_allows_explicit_resume_after_interrupted_workspace_read(self):
        run = self.store.create('Inspect README', 'ollama/fixture', mode='plan')
        action = {'id': str(uuid.uuid4()), 'tool': 'read_file', 'arguments': {'path': 'README.md'},
                  'tool_call_id': 'read-before-restart'}
        self.store.update(run['id'], state='RUNNING', in_flight=action, tool_calls=1, event='tool_started')
        restored = RunStore(self.root/'runs.db')
        restored.recover_interrupted()
        result = restored.get(run['id'])
        self.assertEqual(result['state'], 'PAUSED')
        self.assertIsNone(result['in_flight'])
        self.assertEqual(result['tool_receipts'][action['id']]['outcome'], 'FAILED_NO_EFFECT')
        self.assertEqual(result['provider_messages'][-1]['tool_call_id'], action['tool_call_id'])
        self.assertEqual(json.loads(result['provider_messages'][-1]['content'])['error'],
                         'inspection_interrupted')
        self.responses = ['{"final":"Inspect README again before changing it."}']
        self.assertEqual((await self.run_to_stop(result))['state'], 'COMPLETED')

    async def test_completed_action_identity_cannot_be_claimed_again(self):
        self.responses=['{"tool":"write_file","arguments":{"path":"result.txt","content":"fixture"}}']
        run=await self.run_to_stop(self.store.create('fixture','ollama/fixture',max_model_calls=1))
        self.store.decide_approval(run['id'],run['pending_action']['id'],True)
        action=self.store.get(run['id'])['pending_action']
        result=await self.run_to_stop(self.store.get(run['id']))
        self.assertEqual(result['state'],'PAUSED')
        self.store.update(run['id'],pending_action=action)
        before=self.store.get(run['id']);events=self.store.events(run['id'])
        with self.assertRaises(ValueError):self.store.claim_approved_action(run['id'],action)
        self.assertEqual(self.store.get(run['id']),before)
        self.assertEqual(self.store.events(run['id']),events)

    async def test_budget_pause_has_a_structured_failure_without_erasing_receipt(self):
        (self.root/'input.txt').write_text('fixture',encoding='utf-8')
        self.responses=['{"tool":"read_file","arguments":{"path":"input.txt"}}']
        result=await self.run_to_stop(self.store.create('fixture','ollama/fixture',max_model_calls=1))
        self.assertEqual(result['state'],'PAUSED')
        self.assertEqual(result['failure']['category'],'execution')
        self.assertEqual(result['failure']['code'],'budget_exhausted')
        self.assertEqual(next(iter(result['tool_receipts'].values()))['outcome'],'SUCCEEDED')

    async def test_protocol_failure_is_validation_not_tool_execution(self):
        self.responses=['not valid JSON']*3
        result=await self.run_to_stop(self.store.create('fixture','ollama/fixture'))
        self.assertEqual(result['state'],'BLOCKED')
        self.assertEqual(result['failure']['category'],'validation')
        self.assertEqual(result['failure']['code'],'invalid_action_protocol')
        self.assertEqual(result['tool_receipts'],{})

    async def test_cancelling_inflight_effect_records_interrupted_uncertainty(self):
        self.responses=['{"tool":"write_file","arguments":{"path":"result.txt","content":"fixture"}}']
        run=await self.run_to_stop(self.store.create('fixture','ollama/fixture'));started=asyncio.Event()
        async def tool(*args,**kwargs):
            (self.root/'result.txt').write_text('synthetic effect',encoding='utf-8')
            started.set();await asyncio.Event().wait()
        with patch.object(self.registry,'execute',side_effect=tool):
            await self.engine.approve(run['id'],True,run['pending_action']['id'])
            await asyncio.wait_for(started.wait(),3)
            await self.engine.stop(run['id'],'CANCELLED')
        result=self.store.get(run['id']);receipt=next(iter(result['tool_receipts'].values()))
        self.assertEqual(result['state'],'BLOCKED');self.assertEqual(receipt['outcome'],'UNCERTAIN')
        self.assertEqual(receipt['failure']['category'],'interrupted')
        self.assertFalse(receipt['failure']['retryable'])

    async def test_checkpoint_failure_rolls_back_success_receipt_and_blocks_replay(self):
        self.responses=['{"tool":"write_file","arguments":{"path":"result.txt","content":"fixture"}}']
        run=await self.run_to_stop(self.store.create('fixture','ollama/fixture'))
        original=self.store._event
        def failed_checkpoint(db,identifier,kind,payload):
            if kind=='tool_completed':raise RuntimeError('synthetic checkpoint failure')
            return original(db,identifier,kind,payload)
        with patch.object(self.store,'_event',side_effect=failed_checkpoint):
            await self.engine.approve(run['id'],True,run['pending_action']['id'])
            await self.engine.wait(run['id'])
        result=self.store.get(run['id']);receipt=next(iter(result['tool_receipts'].values()))
        self.assertTrue((self.root/'result.txt').exists())
        self.assertEqual(result['state'],'BLOCKED');self.assertEqual(receipt['outcome'],'UNCERTAIN')
        outcomes=[e['payload']['receipt']['outcome'] for e in self.store.events(run['id']) if e['type']=='tool_receipt']
        self.assertEqual(outcomes,['DISPATCHED','UNCERTAIN'])
        with self.assertRaises(ValueError):await self.engine.start(run['id'])

    async def test_failed_receipt_from_another_run_cannot_authorize_a_new_attempt(self):
        self.responses=['{"tool":"read_file","arguments":{"path":"input.txt"}}']
        with patch.object(self.registry,'execute',AsyncMock(return_value={'verified':'false'})):
            result=await self.run_to_stop(self.store.create('fixture','ollama/fixture'))
        identifier,receipt=next(iter(result['tool_receipts'].items()))
        receipts=copy.deepcopy(result['tool_receipts']);receipts[identifier]['run_id']='another-run'
        self.store.update(result['id'],state='PAUSED',tool_receipts=receipts)
        action={'id':identifier,'tool':'read_file','arguments':{'path':'input.txt'}}
        before=self.store.get(result['id']);events=self.store.events(result['id'])
        with self.assertRaises(ValueError):
            self.store.update(result['id'],state='RUNNING',in_flight=action,event='tool_started')
        self.assertEqual(self.store.get(result['id']),before);self.assertEqual(self.store.events(result['id']),events)

    async def test_atomic_artifact_rollback_allows_only_explicit_new_attempt(self):
        model=self.engine.model
        self.store=RunStore(self.root/'artifact-runs.db',artifacts_enabled=True,
                            conversation_loader=lambda:[{'id':'chat_receipt'}])
        self.registry=ToolRegistry(self.root);self.engine=RunEngine(self.store,self.registry,model)
        self.responses=[json.dumps({'tool':'artifact_create','arguments':manifest()}),'{"final":"Artifact created"}']
        run=await self.run_to_stop(self.store.create('artifact fixture','ollama/fixture',
            allow_artifacts=True,conversation_id='chat_receipt'))
        def fault(point):
            if point=='version_inserted':raise RuntimeError('synthetic rollback')
        with patch.object(self.store.artifacts,'fault',side_effect=fault):
            await self.engine.approve(run['id'],True,run['pending_action']['id']);await self.engine.wait(run['id'])
        paused=self.store.get(run['id']);first=next(iter(paused['tool_receipts'].values()))
        self.assertEqual(first['outcome'],'FAILED_NO_EFFECT');self.assertEqual(first['attempt_count'],1)
        self.assertEqual(self.store.artifacts.list_metadata('chat_receipt'),[])
        result=await self.run_to_stop(paused);second=next(iter(result['tool_receipts'].values()))
        self.assertEqual(result['state'],'COMPLETED');self.assertEqual(second['outcome'],'SUCCEEDED')
        self.assertEqual(second['attempt_count'],2);self.assertNotEqual(first['attempt_id'],second['attempt_id'])
        self.assertEqual(len(self.store.artifacts.list_metadata('chat_receipt')),1)

    async def test_corrupt_receipt_binding_is_blocked_on_restart_without_discarding_it(self):
        (self.root/'input.txt').write_text('fixture',encoding='utf-8')
        self.responses=['{"tool":"read_file","arguments":{"path":"input.txt"}}']
        result=await self.run_to_stop(self.store.create('fixture','ollama/fixture',max_model_calls=1))
        identifier=next(iter(result['tool_receipts']))
        receipts=copy.deepcopy(result['tool_receipts']);receipts[identifier]['run_id']='another-run'
        action={'id':identifier,'tool':'read_file','arguments':{'path':'input.txt'}}
        self.store.update(result['id'],state='RUNNING',in_flight=action,tool_receipts=receipts)
        restored=RunStore(self.root/'runs.db');restored.recover_interrupted();blocked=restored.get(result['id'])
        self.assertEqual(blocked['state'],'BLOCKED');self.assertIsNotNone(blocked['in_flight'])
        self.assertEqual(blocked['failure']['code'],'invalid_receipt_binding')
        self.assertEqual(blocked['tool_receipts'],receipts)

    async def test_provider_failure_uses_fixed_category_without_private_exception_text(self):
        async def model(*args,**kwargs):raise ProviderRequestError('synthetic-private-value',status_code=500)
        self.engine.model=model
        result=await self.run_to_stop(self.store.create('fixture','ollama/fixture'))
        self.assertEqual(result['state'],'FAILED')
        self.assertEqual(result['failure']['category'],'execution')
        self.assertEqual(result['failure']['code'],'provider_request_failed')
        self.assertNotIn('synthetic-private-value',json.dumps(result))
