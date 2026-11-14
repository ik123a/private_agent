import unittest
import os
import subprocess
import sys
from pathlib import Path
import test_artifact_store as fixtures
from backend.core.artifact_models import ArtifactError


class ArtifactChatTests(unittest.TestCase):
    setUp=fixtures.ArtifactStoreTests.setUp
    tearDown=fixtures.ArtifactStoreTests.tearDown
    propose=fixtures.ArtifactStoreTests.propose
    execute=fixtures.ArtifactStoreTests.execute

    def test_selected_version_references_are_durable_and_bound_source_reads(self):
        identifier=self.execute(self.propose())['artifact_id']
        self.store.artifacts.user_update(identifier,{'request_id':'11111111-1111-4111-8111-111111111111','expected_version':1,
            'entrypoint':'index.html','files':[{'path':'index.html','media_type':'text/html','content':'new head'}]})
        run=self.store.create('follow up','ollama/test',allow_artifacts=True,conversation_id='chat_test',artifact_ids=[identifier],
                              artifact_references=[{'artifact_id':identifier,'version':1}])
        self.assertEqual(self.store.get(run['id'])['artifact_references'],[{'artifact_id':identifier,'version':1}])
        context=self.store.artifacts.context(run,'selection')
        prepared=self.store.artifacts.prepare('artifact_read',{'artifact_id':identifier,'version':1,'path':'index.html'},context)
        page=self.store.artifacts.read_page(prepared.canonical_arguments,context)
        self.assertEqual(page['entrypoint'],'index.html');self.assertEqual(page['file_names'],['index.html'])
        self.assertEqual(page['title'],'Synthetic app')
        self.assertEqual(self.store.artifacts.versions(identifier)[0]['entrypoint'],'index.html')
        with self.assertRaises(ArtifactError):self.store.artifacts.prepare('artifact_read',{'artifact_id':identifier,'version':2,'path':'index.html'},context)

    def test_foreign_missing_and_unopted_references_fail_before_dispatch(self):
        identifier=self.execute(self.propose())['artifact_id']
        self.store.artifacts.conversation_loader=lambda:[{'id':'chat_test'},{'id':'chat_other'}]
        for options in [dict(allow_artifacts=False,conversation_id='chat_test'),
                        dict(allow_artifacts=True,conversation_id='missing'),
                        dict(allow_artifacts=True,conversation_id='chat_test'),dict(allow_artifacts=True,conversation_id='chat_other')]:
            with self.assertRaises(ArtifactError):self.store.create('invalid reference','ollama/test',artifact_ids=[identifier],
                artifact_references=[{'artifact_id':identifier,'version':50}],**options)

    def test_composer_conversation_artifact_browser(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,'-u',str(root/'scripts/smoke_artifact_chat.py')],cwd=root,
            env={**os.environ,'PYTHONPATH':str(root)},capture_output=True,text=True,timeout=150)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
