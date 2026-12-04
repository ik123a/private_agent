import json
import tempfile
import unittest
import uuid
from contextlib import closing
from pathlib import Path

from backend.core.runs import RunStore
from backend.core.artifact_models import ArtifactError
from test_artifact_models import manifest


class ArtifactStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'runs.sqlite3'
        self.store=RunStore(self.path,artifacts_enabled=True,conversation_loader=lambda:[{'id':'chat_test'}])

    def tearDown(self): self.tmp.cleanup()

    def propose(self,value=None):
        run=self.store.create('synthetic','ollama/test',allow_artifacts=True,conversation_id='chat_test')
        context=self.store.artifacts.context(run,action_id=str(uuid.uuid4()))
        prepared=self.store.artifacts.prepare('artifact_create',value or manifest(),context)
        action={'id':context.action_id,'tool':'artifact_create','arguments':{},'fingerprint':prepared.digest}
        result=self.store.commit_artifact_proposal(run['id'],prepared,
            {'state':'WAITING_FOR_APPROVAL','pending_action':action})
        return result

    def execute(self,run):
        action=run['pending_action']
        self.store.decide_approval(run['id'],action['id'],True)
        self.store.update(run['id'],state='RUNNING',in_flight={**action,'approved':True},pending_action=None)
        return self.store.commit_artifact_action(run['id'],action['arguments']['artifact_ref'])

    def test_inert_stage_approval_exact_retrieval(self):
        run=self.propose(manifest('SOURCE_MARKER\r\n<script>throw 1</script>'))
        self.assertEqual(self.store.artifacts.list_metadata('chat_test'),[])
        with self.assertRaises(ArtifactError):
            self.store.commit_artifact_action(run['id'],run['pending_action']['arguments']['artifact_ref'])
        receipt=self.execute(run)
        version=self.store.artifacts.get_version(receipt['artifact_id'],1)
        self.assertEqual(version['files'][0]['content'],'SOURCE_MARKER\r\n<script>throw 1</script>')
        self.assertNotIn('SOURCE_MARKER',json.dumps(self.store.get(run['id'])))
        self.assertNotIn('SOURCE_MARKER',json.dumps(self.store.events(run['id'])))
        self.assertEqual(version['render_status'],'not_started')

    def test_restart_and_idempotent_receipt(self):
        run=self.propose();receipt=self.execute(run)
        restored=RunStore(self.path,artifacts_enabled=True,conversation_loader=lambda:[])
        self.assertEqual(restored.artifacts.get_version(receipt['artifact_id'],1)['version'],1)
        self.assertEqual(restored.commit_artifact_action(run['id'],run['pending_action']['arguments']['artifact_ref']),receipt)
        self.assertEqual(len(restored.artifacts.list_metadata('chat_test')),1)
        self.assertEqual(len([e for e in restored.events(run['id']) if e['type']=='artifact_created']),1)

    def test_conflicting_reference_and_corruption(self):
        run=self.propose();ref={**run['pending_action']['arguments']['artifact_ref'],'digest':'0'*64}
        with self.assertRaises(ArtifactError): self.store.commit_artifact_action(run['id'],ref)
        receipt=self.execute(run)
        with closing(self.store.connect()) as db, db:
            db.execute('UPDATE artifact_files SET content_utf8=? WHERE artifact_id=?',('CORRUPT',receipt['artifact_id']))
        with self.assertRaises(ArtifactError): self.store.artifacts.get_version(receipt['artifact_id'],1)

    def test_denied_cancelled_and_foreign_draft(self):
        first=self.propose();other=self.propose()
        with self.assertRaises(ArtifactError):
            self.store.commit_artifact_action(other['id'],first['pending_action']['arguments']['artifact_ref'])
        self.store.decide_approval(first['id'],first['pending_action']['id'],False)
        with self.assertRaises(ArtifactError):
            self.store.commit_artifact_action(first['id'],first['pending_action']['arguments']['artifact_ref'])

    def test_feature_gate_and_old_rows_preserved(self):
        legacy=self.store.create('legacy','ollama/test');before=self.store.get(legacy['id'])
        off=RunStore(self.path,artifacts_enabled=False)
        self.assertEqual(off.get(legacy['id']),before)
        with self.assertRaises(ArtifactError): off.create('x','ollama/test',allow_artifacts=True,conversation_id='chat_test')
        with closing(self.store.connect()) as db:self.assertEqual(db.execute('PRAGMA foreign_keys').fetchone()[0],1)
        self.assertEqual(self.store.artifacts.capabilities()['preview_types'],[])

    def test_binding_and_cloud_disclosure(self):
        for args in [dict(conversation_id='absent'),dict(conversation_id=None),
                     dict(conversation_id='chat_test',model='nvidia/test',routing_policy='selected_model')]:
            values=dict(model='ollama/test',allow_artifacts=True);values.update(args)
            with self.subTest(args=args),self.assertRaises(ArtifactError): self.store.create('x',**values)

    def test_disable_reenable_preserves_existing_artifact_rows(self):
        receipt=self.execute(self.propose())
        tables=('artifacts','artifact_versions','artifact_files','artifact_drafts','artifact_mutations')
        def rows(store):
            with closing(store.connect()) as db:
                return {table:db.execute('SELECT * FROM '+table+' ORDER BY rowid').fetchall() for table in tables}
        before=rows(self.store)
        off=RunStore(self.path,artifacts_enabled=False)
        self.assertEqual(rows(off),before)
        with self.assertRaises(ArtifactError):off.artifacts.get_version(receipt['artifact_id'],1)
        legacy=off.create('legacy after rollback','ollama/test')
        self.assertEqual(off.get(legacy['id'])['goal'],'legacy after rollback')
        restored=RunStore(self.path,artifacts_enabled=True)
        self.assertEqual(rows(restored),before)
        self.assertEqual(restored.artifacts.get_version(receipt['artifact_id'],1)['version'],1)

    def test_storage_quota_and_fault_rollback(self):
        run=self.propose()
        service=self.store.artifacts
        service.storage_limit=0
        with self.assertRaises(ArtifactError): self.propose()
        service.storage_limit=256*1024*1024
        service.fault=lambda step:(_ for _ in ()).throw(RuntimeError('synthetic fault')) if step=='version_inserted' else None
        with self.assertRaises(RuntimeError): self.execute(run)
        self.assertEqual(service.list_metadata('chat_test'),[])
        service.fault=lambda step:None
        receipt=self.store.commit_artifact_action(run['id'],run['pending_action']['arguments']['artifact_ref'])
        self.assertEqual(receipt['version'],1)

    def test_exports_and_read_scope(self):
        run=self.propose();receipt=self.execute(run);service=self.store.artifacts
        self.assertEqual(service.download(receipt['artifact_id'],1),service.download(receipt['artifact_id'],1))
        other=self.store.create('other','ollama/test',conversation_id='chat_test',allow_artifacts=True)
        ctx=service.context(other,action_id=str(uuid.uuid4()))
        with self.assertRaises(ArtifactError):
            service.prepare('artifact_read',dict(artifact_id=receipt['artifact_id'],version=1,path='index.html'),ctx)

    def test_metadata_has_source_identity_without_content(self):
        receipt=self.execute(self.propose())
        meta=self.store.artifacts.get_metadata(receipt['artifact_id'])
        version=self.store.artifacts.get_version(receipt['artifact_id'],1)
        self.assertEqual(meta['source_digest'],receipt['digest'])
        self.assertEqual(meta['render_status'],'not_started');self.assertIsNone(meta['error_state'])
        self.assertIsNone(version['base_version']);self.assertEqual(version['change_summary'],'')
        self.assertNotIn('files',meta)
