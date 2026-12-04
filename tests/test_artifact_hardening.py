import json
import sqlite3
import uuid
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import patch

import test_artifact_store as fixtures
from backend.core.artifact_models import ArtifactError,ArtifactCreateInput
from backend.core.artifact_store import ArtifactStore
from backend.core.runs import RunStore
from test_artifact_models import manifest


class ArtifactHardeningTests(unittest.TestCase):
    setUp=fixtures.ArtifactStoreTests.setUp
    tearDown=fixtures.ArtifactStoreTests.tearDown
    propose=fixtures.ArtifactStoreTests.propose
    execute=fixtures.ArtifactStoreTests.execute
    def test_concurrent_receipt_is_exactly_once(self):
        run=self.propose();action=run['pending_action'];ref=action['arguments']['artifact_ref']
        self.store.decide_approval(run['id'],action['id'],True)
        self.store.update(run['id'],state='RUNNING',in_flight={**action,'approved':True},pending_action=None)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.store.commit_artifact_action(run['id'],ref),range(2)))
        self.assertEqual(results[0],results[1]);self.assertEqual(len(self.store.artifacts.list_metadata('chat_test')),1)

    def test_failed_migration_disables_artifacts_not_legacy_runs(self):
        legacy=self.store.create('legacy','ollama/test')
        with patch.object(ArtifactStore,'migrate',side_effect=sqlite3.OperationalError('synthetic')):
            restored=RunStore(self.path,artifacts_enabled=True)
        self.assertFalse(restored.artifacts.enabled)
        self.assertEqual(restored.get(legacy['id'])['goal'],'legacy')

    def test_all_transaction_faults_leave_no_partial_artifact(self):
        for step in ['version_inserted','receipt_inserted','events_inserted']:
            with self.subTest(step=step):
                run=self.propose();before=len(self.store.artifacts.list_metadata('chat_test'))
                self.store.artifacts.fault=lambda at:(_ for _ in ()).throw(RuntimeError('synthetic')) if at==step else None
                with self.assertRaises(RuntimeError):self.execute(run)
                self.assertEqual(len(self.store.artifacts.list_metadata('chat_test')),before)
                self.store.artifacts.fault=lambda at:None
                self.store.commit_artifact_action(run['id'],run['pending_action']['arguments']['artifact_ref'])

    def test_staging_fault_and_database_limit(self):
        self.store.artifacts.fault=lambda at:(_ for _ in ()).throw(RuntimeError('synthetic'))
        with self.assertRaises(RuntimeError):self.propose()
        with closing(self.store.connect()) as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM artifact_drafts').fetchone()[0],0)
        self.store.artifacts.fault=lambda at:None;self.store.artifacts.database_limit=1
        with self.assertRaises(ArtifactError):self.propose()

    def test_export_manifest_name_is_reserved(self):
        value=manifest();value['files'].append({'path':'manifest.json','media_type':'application/json','content':'{}'})
        with self.assertRaises(ValueError):ArtifactCreateInput.model_validate(value)

    def test_recovery_uses_atomic_receipt_before_uncertain_write(self):
        run=self.propose();receipt=self.execute(run)
        self.store.update(run['id'],state='RUNNING',in_flight={**run['pending_action'],'approved':True})
        self.store.recover_interrupted();result=self.store.get(run['id'])
        self.assertEqual(result['state'],'PAUSED');self.assertIsNone(result['in_flight'])
        self.assertEqual(self.store.artifacts.get_version(receipt['artifact_id'],1)['version'],1)

    def test_corrupt_pending_arguments_are_not_delivered_or_committed(self):
        run=self.propose();ref=run['pending_action']['arguments']['artifact_ref']
        with closing(self.store.connect()) as db, db:db.execute('UPDATE artifact_drafts SET payload=? WHERE id=?',('{}',ref['draft_id']))
        with self.assertRaises(ArtifactError):self.execute(run)
