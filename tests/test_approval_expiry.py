"""Approval deadlines and dispatch races; disposable state and synthetic tools."""
import copy
import asyncio
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch, AsyncMock

from backend.core.runs import RunStore, RunEngine
from backend.core.tool_registry import ToolRegistry
import test_artifact_store as artifact_fixtures
from backend.core.artifact_models import ArtifactError


class ApprovalExpiryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = RunStore(self.root / 'runs.sqlite3')

    def propose(self):
        run = self.store.create('fixture', 'ollama/fixture')
        action = {'id': run['id'] + '-action', 'fingerprint': 'fixture',
                  'tool': 'write_file', 'arguments': {'path': 'result.txt', 'content': 'fixture'},
                  'proposed_at': 0, 'expires_at': 9999999999}
        return self.store.update(run['id'], state='WAITING_FOR_APPROVAL', pending_action=action)

    async def test_server_stamps_deadline_and_metadata_never_renews_it(self):
        with patch('time.time', return_value=1000): run = self.propose()
        self.assertEqual(run['pending_action']['proposed_at'], 1000)
        self.assertEqual(run['pending_action']['expires_at'], 1900)
        with patch('time.time', return_value=1500):
            restored = RunStore(self.root / 'runs.sqlite3')
            restored.recover_interrupted()
            updated = restored.update(run['id'], blocker='metadata only')
            renewed = dict(updated['pending_action'], proposed_at=1500, expires_at=9999999999)
            updated = restored.update(run['id'], state='WAITING_FOR_APPROVAL', pending_action=renewed)
        self.assertEqual(updated['pending_action'], run['pending_action'])

    async def test_expired_acceptance_pauses_and_cannot_be_replayed(self):
        with patch('time.time', return_value=1000): run = self.propose()
        with patch('time.time', return_value=1900):
            with self.assertRaises(ValueError):
                self.store.decide_approval(run['id'], run['pending_action']['id'], True)
        result = self.store.get(run['id'])
        self.assertEqual(result['state'], 'PAUSED')
        self.assertIsNone(result['pending_action'])
        self.assertFalse(any(a['approved'] for a in result['approvals']))
        self.assertTrue(any(e['type'] == 'approval_expired' for e in self.store.events(run['id'])))

    async def test_legacy_missing_deadline_and_clock_before_issue_fail_closed(self):
        for when, legacy in [(999, False), (1100, True)]:
            with self.subTest(when=when, legacy=legacy):
                with patch('time.time', return_value=1000): run = self.propose()
                if legacy:
                    # A retained legacy record, not a new proposal through the writer.
                    import json
                    snapshot=self.store.get(run['id']);snapshot['pending_action'].pop('expires_at')
                    with closing(self.store.connect()) as db, db:
                        db.execute('UPDATE runs SET snapshot=? WHERE id=?', (json.dumps(snapshot), run['id']))
                with patch('time.time', return_value=when), self.assertRaises(ValueError):
                    self.store.decide_approval(run['id'], run['pending_action']['id'], True)
                self.assertEqual(self.store.get(run['id'])['state'], 'PAUSED')

    async def test_denial_remains_possible_after_expiry(self):
        with patch('time.time', return_value=1000): run = self.propose()
        with patch('time.time', return_value=2000):
            self.store.decide_approval(run['id'], run['pending_action']['id'], False)
        self.assertEqual(self.store.get(run['id'])['state'], 'CANCELLED')

    async def test_expiry_after_approval_prevents_actual_dispatch(self):
        with patch('time.time', return_value=1000): run = self.propose()
        with patch('time.time', return_value=1100):
            self.store.decide_approval(run['id'], run['pending_action']['id'], True)
        self.store = RunStore(self.root / 'runs.sqlite3')
        self.store.recover_interrupted()
        registry = ToolRegistry(self.root)
        engine = RunEngine(self.store, registry, AsyncMock())
        current = self.store.get(run['id'])
        with patch('time.time', return_value=1900), patch.object(registry, 'execute', AsyncMock()) as execute:
            self.assertFalse(await engine._execute(current, current['pending_action']))
        execute.assert_not_awaited()
        self.assertFalse((self.root / 'result.txt').exists())
        self.assertEqual(self.store.get(run['id'])['state'], 'PAUSED')

    async def test_dispatch_claim_is_exact_and_at_most_once(self):
        run = self.propose()
        self.store.decide_approval(run['id'], run['pending_action']['id'], True)
        action = self.store.get(run['id'])['pending_action']
        altered = copy.deepcopy(action);altered['arguments']['content']='changed'
        with self.assertRaises(ValueError): self.store.claim_approved_action(run['id'], altered)
        def claim(_):
            try: return bool(self.store.claim_approved_action(run['id'], action))
            except ValueError: return False
        with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(claim, range(2)))
        self.assertEqual(sum(results), 1)
        self.assertEqual(self.store.get(run['id'])['tool_calls'], 1)

    async def test_approval_can_expire_while_waiting_for_capacity(self):
        run=self.propose()
        self.store.decide_approval(run['id'],run['pending_action']['id'],True)
        deadline=self.store.get(run['id'])['pending_action']['expires_at']
        ready=asyncio.Event();release=asyncio.Event()
        async def model(*args,**kwargs):
            ready.set();await release.wait()
            return '{"final":"Synthetic response"}'
        registry=ToolRegistry(self.root)
        engine=RunEngine(self.store,registry,model,max_active_runs=1,max_queued_runs=1)
        first=self.store.create('hold slot','ollama/fixture')
        try:
            await engine.start(first['id']);await asyncio.wait_for(ready.wait(),3)
            await engine.start(run['id'])
            self.assertEqual(self.store.get(run['id'])['state'],'QUEUED')
            with patch('time.time',return_value=deadline),patch.object(registry,'execute',AsyncMock()) as execute:
                release.set();await engine.wait(first['id']);await engine.wait(run['id'])
            execute.assert_not_awaited()
            self.assertEqual(self.store.get(run['id'])['state'],'PAUSED')
            self.assertEqual(self.store.get(run['id'])['model_calls'],0)
            self.assertIsNone(self.store.get(run['id'])['pending_action'])
            self.assertFalse((self.root/'result.txt').exists())
        finally:
            release.set();await engine.shutdown()

    async def test_huge_legacy_deadline_pauses_instead_of_crashing(self):
        run=self.propose();snapshot=self.store.get(run['id'])
        snapshot['pending_action']['expires_at']=10**400
        with closing(self.store.connect()) as db, db:
            db.execute('UPDATE runs SET snapshot=? WHERE id=?',(json.dumps(snapshot),run['id']))
        with self.assertRaises(ValueError):
            self.store.decide_approval(run['id'],run['pending_action']['id'],True)
        self.assertEqual(self.store.get(run['id'])['state'],'PAUSED')

    async def test_expiry_closes_native_tool_call_before_a_fresh_proposal(self):
        for phase in ['acceptance','dispatch']:
            with self.subTest(phase=phase):
                run=self.propose();action=dict(run['pending_action'],tool_call_id='native-call')
                self.store.update(run['id'],pending_action=action,provider_messages=[{
                    'role':'assistant','content':None,'tool_calls':[{'id':'native-call','type':'function',
                    'function':{'name':'write_file','arguments':json.dumps(action['arguments'])}}]}])
                if phase=='dispatch':self.store.decide_approval(run['id'],action['id'],True)
                with patch('time.time',return_value=action['expires_at']):
                    if phase=='acceptance':
                        with self.assertRaises(ValueError):self.store.decide_approval(run['id'],action['id'],True)
                    else:
                        current=self.store.get(run['id'])
                        engine=RunEngine(self.store,ToolRegistry(self.root),AsyncMock())
                        self.assertFalse(await engine._execute(current,current['pending_action']))
                result=self.store.get(run['id']);message=result['provider_messages'][-1]
                self.assertEqual(message['role'],'tool')
                self.assertEqual(message['tool_call_id'],'native-call')
                self.assertEqual(json.loads(message['content']),{'error':'approval_expired','executed':False,'verified':False})


class ArtifactDeadlineTests(unittest.IsolatedAsyncioTestCase):
    setUp=artifact_fixtures.ArtifactStoreTests.setUp
    tearDown=artifact_fixtures.ArtifactStoreTests.tearDown
    propose=artifact_fixtures.ArtifactStoreTests.propose
    execute=artifact_fixtures.ArtifactStoreTests.execute

    def test_expiry_is_checked_at_commit_but_existing_receipt_reconciles(self):
        run=self.propose();action=run['pending_action'];ref=action['arguments']['artifact_ref']
        self.store.decide_approval(run['id'],action['id'],True)
        current=self.store.get(run['id'])['pending_action']
        self.store.update(run['id'],state='RUNNING',in_flight=current,pending_action=None)
        with patch('time.time',return_value=current['expires_at']):
            with self.assertRaises(ArtifactError):self.store.commit_artifact_action(run['id'],ref)
        self.assertEqual(self.store.artifacts.list_metadata('chat_test'),[])
        # Return to a valid pre-deadline clock: one atomic commit; later reads reconcile it.
        receipt=self.store.commit_artifact_action(run['id'],ref)
        with patch('time.time',return_value=current['expires_at']+1):
            self.assertEqual(self.store.commit_artifact_action(run['id'],ref),receipt)

    async def test_engine_reconciles_expired_receipt_without_redispatch_or_loop(self):
        run=self.propose();action=run['pending_action'];ref=action['arguments']['artifact_ref']
        self.store.decide_approval(run['id'],action['id'],True)
        action=self.store.get(run['id'])['pending_action']
        self.store.claim_approved_action(run['id'],action)
        receipt=self.store.commit_artifact_action(run['id'],ref)
        self.store.update(run['id'],state='PAUSED',pending_action=action)
        registry=ToolRegistry(Path(self.path).parent)
        engine=RunEngine(self.store,registry,AsyncMock())
        current=self.store.get(run['id'])
        with patch('time.time',return_value=action['expires_at']+1),patch.object(registry,'execute',AsyncMock()) as execute:
            self.assertFalse(await engine._execute(current,action))
        execute.assert_not_awaited()
        self.assertIsNone(self.store.get(run['id'])['pending_action'])
        self.assertEqual(len(self.store.artifacts.list_metadata('chat_test')),1)
        self.assertEqual(self.store.artifacts.get_version(receipt['artifact_id'],1)['version'],1)

    async def test_expiry_between_claim_and_artifact_commit_closes_native_result(self):
        run=self.propose();action=dict(run['pending_action'],tool_call_id='artifact-native')
        self.store.update(run['id'],pending_action=action,provider_messages=[{
            'role':'assistant','content':None,'tool_calls':[{'id':'artifact-native','type':'function',
            'function':{'name':'artifact_create','arguments':json.dumps(action['arguments'])}}]}])
        self.store.decide_approval(run['id'],action['id'],True)
        current=self.store.get(run['id']);action=current['pending_action']
        registry=ToolRegistry(Path(self.path).parent)
        engine=RunEngine(self.store,registry,AsyncMock());original=registry.execute
        async def expire_at_commit(*args,**kwargs):
            with patch('time.time',return_value=action['expires_at']):
                return await original(*args,**kwargs)
        with patch.object(registry,'execute',side_effect=expire_at_commit):
            self.assertFalse(await engine._execute(current,action))
        result=self.store.get(run['id']);message=result['provider_messages'][-1]
        self.assertEqual(result['state'],'PAUSED');self.assertIsNone(result['in_flight'])
        self.assertEqual(message['role'],'tool');self.assertEqual(message['tool_call_id'],'artifact-native')
        self.assertEqual(json.loads(message['content'])['executed'],False)
        self.assertEqual(self.store.artifacts.list_metadata('chat_test'),[])

