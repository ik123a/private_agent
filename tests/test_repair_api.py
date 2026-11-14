import unittest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from backend.api.main import app
from backend.core.command_manager import CommandManager


class RepairApiTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',50000))
        self.assertEqual(self.client.post('/api/session',headers={'authorization':'Bearer integration-test-token'}).status_code,200)

    def test_frontend_diagnostics_are_not_falsely_acknowledged_or_forwarded(self):
        with patch('backend.api.main.orchestrator.process_message',AsyncMock()) as model:
            for marker in ['FRONTEND_ERROR','FRONTEND_REJECTION']:
                response=self.client.post('/api/chat',json={'message':marker+': synthetic diagnostic','model':'ollama/test'})
                self.assertEqual(response.status_code,400)
                self.assertIn('not stored',response.json()['detail'])
            model.assert_not_awaited()

    def test_uncertain_terminal_result_does_not_continue_model(self):
        with patch.object(CommandManager,'_pending',{}):
            item=CommandManager.create_pending('synthetic',conversation_context='prior',draft_logs='draft',model_id='ollama/test',raw_response='raw')
            with patch.object(CommandManager,'execute',AsyncMock(return_value={'exit_code':None,'timed_out':True})), patch('backend.api.main.orchestrator.continue_after_command',AsyncMock(return_value={'final_response':'unsafe continuation'})) as continuation:
                response=self.client.post('/api/commands/'+item['id']+'/approve')
                self.assertEqual(response.status_code,200)
                self.assertIsNone(response.json()['updated_response'])
                continuation.assert_not_awaited()
                self.assertEqual(self.client.post('/api/commands/'+item['id']+'/approve').status_code,404)

    def test_output_contract_is_validated_and_persisted_before_dispatch(self):
        with patch('backend.api.run_routes.engine.start',AsyncMock()):
            response=self.client.post('/api/runs',json={'goal':'Write the requested output','model':'ollama/test',
                'acceptance_checks':[{'type':'file_created','path':'result.txt'}]})
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()['acceptance_checks'],[{'type':'file_created','path':'result.txt'}])
            for check in [{'type':'file_created'}, {'type':'execute_command','path':'x'}, {'type':'artifact_created','path':'x'}]:
                response=self.client.post('/api/runs',json={'goal':'x','model':'ollama/test','acceptance_checks':[check]})
                self.assertEqual(response.status_code,422)

    def test_research_privacy_denial_and_input_limits(self):
        with patch('backend.core.credentials.load_settings',return_value={'settingRoutingPolicy':'local_only'}),patch('backend.core.research.router.call_model',AsyncMock()) as model:
            self.assertEqual(self.client.post('/api/research/start',json={'query':'test','model':'ollama/test'}).status_code,403)
            self.assertEqual(self.client.post('/api/research/start',json={'query':'x'*2001}).status_code,422)
            self.assertEqual(self.client.get('/api/research/status/..%5Csensitive').status_code,404)
            model.assert_not_awaited()
