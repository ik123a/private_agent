import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from backend.core.runs import RunStore
from backend.core.stream_redaction import RedactionPolicy


class StoreStreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=RunStore(Path(self.tmp.name)/'runs.db',policy_loader=lambda:RedactionPolicy(('synthetic-credential',)))
        self.run=self.store.create('synthetic','nvidia/fixture')
    def tearDown(self): self.tmp.cleanup()

    def test_attempt_identity_replay_and_terminal_fencing(self):
        run_id=self.run['id']
        self.store.update(run_id,state='RUNNING')
        attempt=self.store.begin_attempt(run_id,'nvidia/fixture',True)
        self.store.append_model_event(run_id,attempt,'model_token',{'text':'safe'})
        self.store.commit_model_turn(run_id,attempt,changes={'final_response':'done','state':'COMPLETED'})
        with self.assertRaises(ValueError): self.store.append_model_event(run_id,attempt,'model_token',{'text':'late'})
        with self.assertRaises(ValueError): self.store.commit_model_turn(run_id,attempt,changes={})
        events=self.store.events(run_id)
        self.assertEqual([e['id'] for e in events],sorted(set(e['id'] for e in events)))
        self.assertTrue(all(e['run_id']==run_id for e in events))
        self.assertEqual(len([e for e in events if e['type']=='model_completed']),1)
        self.assertEqual(self.store.events(run_id,events[0]['id']),events[1:])

    def test_no_secrets_persist_and_sensitive_actions_rejected(self):
        self.store.update(self.run['id'],final_response='synthetic-credential')
        with closing(self.store.connect()) as db:
            raw=str(db.execute('SELECT snapshot FROM runs').fetchall())+str(db.execute('SELECT payload FROM events').fetchall())
        self.assertNotIn('synthetic-credential',raw)
        with self.assertRaises(PermissionError):
            self.store.update(self.run['id'],pending_action={'arguments':{'content':'synthetic-credential'}})

    def test_restart_interrupts_attempt_and_oversized_page_is_bounded(self):
        run_id=self.run['id']; attempt=self.store.begin_attempt(run_id,'nvidia/fixture',True)
        self.store.update(run_id,state='RUNNING')
        self.store.recover_interrupted()
        self.assertEqual(self.store.get(run_id)['attempts'][attempt]['outcome'],'interrupted')
        self.store.update(run_id,legacy='x'*300000)
        page=self.store.event_page(run_id)
        self.assertLessEqual(sum(len(json.dumps(e).encode())+32 for e in page),262144)
        self.assertTrue(any(e['payload'].get('payload_truncated') for e in page))

    def test_stream_caps_and_secret_rotation(self):
        from backend.core.runs import BudgetExhausted
        run_id=self.run['id']; attempt=self.store.begin_attempt(run_id,'nvidia/fixture',True)
        for field,value in [('stream_event_count',20000),('stream_bytes',8388608)]:
            self.store.update(run_id,**{'stream_event_count':0,'stream_bytes':0,field:value})
            with self.assertRaises(BudgetExhausted): self.store.append_model_event(run_id,attempt,'model_token',{'text':'x'})
        self.store.policy_loader=lambda:RedactionPolicy(('rotated-secret',))
        self.store.update(run_id,final_response='rotated-secret')
        self.assertNotIn('rotated-secret',json.dumps(self.store.public_snapshot(run_id)))
