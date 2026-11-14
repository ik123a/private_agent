import copy
import json
import uuid
import unittest
from concurrent.futures import ThreadPoolExecutor

from backend.core.artifact_models import ArtifactError
from test_artifact_models import manifest
import test_artifact_store as fixtures


class ArtifactVersionTests(unittest.TestCase):
    setUp=fixtures.ArtifactStoreTests.setUp
    tearDown=fixtures.ArtifactStoreTests.tearDown
    propose=fixtures.ArtifactStoreTests.propose
    execute=fixtures.ArtifactStoreTests.execute
    def request(self, text='version two', expected=1):
        value=manifest(text)
        return {'request_id':str(uuid.uuid4()),'expected_version':expected,
                'entrypoint':value['entrypoint'],'files':value['files'],'change_summary':'Edited source'}

    def test_user_update_replay_conflict_and_immutable_history(self):
        first=self.execute(self.propose(manifest('original')));identifier=first['artifact_id']
        args=self.request();result=self.store.artifacts.user_update(identifier,args)
        self.assertEqual(result['version'],2)
        self.assertEqual(self.store.artifacts.user_update(identifier,args),result)
        self.assertEqual(self.store.artifacts.get_version(identifier,1)['files'][0]['content'],'original')
        self.assertEqual(self.store.artifacts.get_version(identifier,2)['origin'],'user_edit')
        self.assertNotIn('version two',json.dumps(self.store.events(self.store.artifacts.get_metadata(identifier)['parent_run_id'])))
        changed=copy.deepcopy(args);changed['files'][0]['content']='different'
        with self.assertRaises(ArtifactError) as error:self.store.artifacts.user_update(identifier,changed)
        self.assertEqual(error.exception.status,409)
        with self.assertRaises(ArtifactError) as error:self.store.artifacts.user_update(identifier,self.request())
        self.assertEqual(error.exception.status,409)

    def test_competing_writes_only_one_new_head(self):
        identifier=self.execute(self.propose())['artifact_id']
        def update(text):
            try:return self.store.artifacts.user_update(identifier,self.request(text))['version']
            except ArtifactError as error:return error.status
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(update,['alpha','beta']))
        self.assertCountEqual(results,[2,409]);self.assertEqual(len(self.store.artifacts.versions(identifier)),2)

    def test_confirmed_restore_creates_new_version_with_receipt(self):
        identifier=self.execute(self.propose(manifest('original')))['artifact_id']
        self.store.artifacts.user_update(identifier,self.request())
        args={'request_id':str(uuid.uuid4()),'expected_version':2,'version':1,'confirmed':False}
        with self.assertRaises(ArtifactError):self.store.artifacts.restore(identifier,args)
        args['confirmed']=True;result=self.store.artifacts.restore(identifier,args)
        self.assertEqual(result['version'],3);self.assertEqual(self.store.artifacts.restore(identifier,args),result)
        saved=self.store.artifacts.get_version(identifier,3)
        self.assertEqual(saved['files'][0]['content'],'original');self.assertEqual(saved['origin'],'restore')
        self.assertEqual(saved['restored_from_version'],1);self.assertEqual(saved['base_version'],2)

    def test_user_transaction_rolls_back_and_retries_same_request(self):
        identifier=self.execute(self.propose())['artifact_id'];args=self.request()
        def fault(step):
            if step=='version_inserted':raise RuntimeError('synthetic failure')
        self.store.artifacts.fault=fault
        with self.assertRaises(RuntimeError):self.store.artifacts.user_update(identifier,args)
        self.assertEqual(len(self.store.artifacts.versions(identifier)),1)
        self.store.artifacts.fault=lambda _:None
        self.assertEqual(self.store.artifacts.user_update(identifier,args)['version'],2)

    def test_model_update_requires_selected_scope_and_exact_head(self):
        identifier=self.execute(self.propose())['artifact_id']
        run=self.store.create('update','ollama/test',allow_artifacts=True,conversation_id='chat_test',artifact_ids=[identifier])
        args={**manifest('MODEL_REVISION'),'artifact_id':identifier,'expected_version':1,'change_summary':'Updated'}
        context=self.store.artifacts.context(run,str(uuid.uuid4()))
        prepared=self.store.artifacts.prepare('artifact_update',args,context)
        action={'id':context.action_id,'tool':'artifact_update','arguments':{},'fingerprint':prepared.digest}
        pending=self.store.commit_artifact_proposal(run['id'],prepared,{'state':'WAITING_FOR_APPROVAL','pending_action':action})
        self.store.artifacts.user_update(identifier,self.request())
        with self.assertRaises(ArtifactError) as error:self.execute(pending)
        self.assertEqual(error.exception.status,409)
        self.assertNotIn('MODEL_REVISION',json.dumps(self.store.get(run['id'])))
        self.assertEqual(len(self.store.artifacts.versions(identifier)),2)
        other=self.store.create('not selected','ollama/test',allow_artifacts=True,conversation_id='chat_test')
        args['expected_version']=2
        with self.assertRaises(ArtifactError):self.store.artifacts.prepare('artifact_update',args,self.store.artifacts.context(other,str(uuid.uuid4())))

    def test_model_update_commits_once_and_emits_only_metadata(self):
        identifier=self.execute(self.propose())['artifact_id']
        run=self.store.create('update','ollama/test',allow_artifacts=True,conversation_id='chat_test',artifact_ids=[identifier])
        context=self.store.artifacts.context(run,str(uuid.uuid4()));args={**manifest('MODEL_NEW_BYTES'),'artifact_id':identifier,'expected_version':1,'change_summary':''}
        prepared=self.store.artifacts.prepare('artifact_update',args,context)
        action={'id':context.action_id,'tool':'artifact_update','arguments':{},'fingerprint':prepared.digest}
        pending=self.store.commit_artifact_proposal(run['id'],prepared,{'state':'WAITING_FOR_APPROVAL','pending_action':action})
        result=self.execute(pending);self.assertEqual(result['version'],2)
        self.assertEqual(self.store.commit_artifact_action(run['id'],pending['pending_action']['arguments']['artifact_ref']),result)
        events=self.store.events(run['id']);self.assertEqual(len([e for e in events if e['type']=='artifact_version_created']),1)
        self.assertNotIn('MODEL_NEW_BYTES',json.dumps(events))

    def test_version_and_storage_limits_never_overwrite_old_rows(self):
        identifier=self.execute(self.propose())['artifact_id']
        self.store.artifacts.storage_limit=1
        with self.assertRaises(ArtifactError) as error:self.store.artifacts.user_update(identifier,self.request())
        self.assertEqual(error.exception.status,413)
        self.store.artifacts.storage_limit=256*1024*1024
        for version in range(2,51):self.store.artifacts.user_update(identifier,self.request(str(version),version-1))
        with self.assertRaises(ArtifactError) as error:self.store.artifacts.user_update(identifier,self.request('too many',50))
        self.assertEqual(error.exception.code,'ARTIFACT_VERSION_LIMIT')
        self.assertEqual(len(self.store.artifacts.versions(identifier)),50)
        self.assertEqual(self.store.artifacts.get_version(identifier,50)['files'][0]['content'],'50')
