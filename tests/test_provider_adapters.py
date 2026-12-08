import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
import httpx

from backend.core.providers import AdapterRequest, NvidiaAdapter, OpenAICompatibleAdapter, ProviderProtocolError
from backend.core.capabilities import CapabilityRegistry, ModelCapabilities
from backend.core.execution_model import ExecutionModel, recent_history
from backend.core.runs import RunStore, RunEngine
from backend.core.tool_registry import ToolRegistry
from backend.core.healing import HealingModule
from backend.core.provider_policy import check_provider_chain


def test_provider_history_budget_keeps_tool_result_groups_intact():
    def exchange(call_id, size):
        call = {'id': call_id, 'type': 'function', 'function': {'name': 'read_file', 'arguments': '{}'}}
        return [
            {'role': 'assistant', 'tool_calls': [call]},
            {'role': 'tool', 'tool_call_id': call_id, 'content': 'evidence' * size},
        ]

    recent = exchange('recent', 1)
    large = exchange('large', 9000)
    assert recent_history(large + recent) == recent
    assert not recent_history(recent + large)
    assert not recent_history(recent[1:])


def reply(content=None, calls=None, reasoning=None):
    message = {'role':'assistant', 'content':content}
    if calls is not None:
        message['tool_calls'] = calls
    if reasoning is not None:
        message['reasoning_content'] = reasoning
    return {'choices':[{'message':message, 'finish_reason':'tool_calls' if calls else 'stop'}]}


def native_call(name='read_file', arguments=None, call_id='original-call-id'):
    return {'id':call_id, 'type':'function', 'function':{
        'name':name, 'arguments':json.dumps(arguments or {'path':'input.txt'})}}


class AdapterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.requests = []
        self.responses = []

        def handle(request):
            self.requests.append(request)
            return httpx.Response(200, json=self.responses.pop(0))

        self.adapter = NvidiaAdapter(config_loader=lambda:{}, key_loader=lambda:'synthetic-credential',
                                     transport=httpx.MockTransport(handle))
        self.registry = CapabilityRegistry(self.root / 'capabilities.sqlite3')
        self.tools = ToolRegistry(self.root)

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def capabilities(self, native='unknown'):
        return ModelCapabilities(provider='nvidia', model_id='family/model', native_tool_calling=native,
            evidence_source='Explicit test configuration', verification_status='configured')

    async def test_durable_nvidia_bot_keeps_task_specific_system_instructions(self):
        self.responses = [reply('{"final":"### Approach\\nAdd the known amounts.\\n\\nThe total is 38."}')]
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia': self.adapter}))
        run = store.create('Add the counts', 'nvidia/family/model', routing_policy='nvidia_only',
                           _system_prompt='You are Codex Builder. Include an Approach heading.')
        await engine.start(run['id'])
        await engine.wait(run['id'])
        self.assertEqual(store.get(run['id'])['state'], 'COMPLETED')
        messages = json.loads(self.requests[0].content)['messages']
        self.assertIn('You are Codex Builder. Include an Approach heading.', messages[0]['content'])

    async def test_native_reasoning_is_not_an_argument_and_id_is_preserved(self):
        self.responses = [reply(calls=[native_call()], reasoning='Do not inject this into arguments')]
        turn = await self.adapter.complete(AdapterRequest(model_id='family/model', messages=[{'role':'user','content':'inspect'}],
            tools=self.tools.schemas(), capabilities=self.capabilities('supported')))
        self.assertEqual(turn.action.tool, 'read_file')
        self.assertEqual(turn.tool_call_id, 'original-call-id')
        self.assertEqual(turn.action.arguments, {'path':'input.txt'})
        self.assertNotIn('reasoning_content', turn.assistant_message)
        self.assertIn('tools', json.loads(self.requests[0].content))

    async def test_unknown_model_uses_json_without_unverified_parameters(self):
        self.responses = [reply('{"final":"done"}')]
        turn = await self.adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=self.tools.schemas(),
            capabilities=self.capabilities()))
        body = json.loads(self.requests[0].content)
        self.assertEqual(turn.action.final, 'done')
        for name in ['tools','tool_choice','response_format','reasoning_effort','stream']:
            self.assertNotIn(name, body)

    async def test_custom_run_preserves_completion_settings_through_protocol_repair(self):
        requests = []
        responses = iter([reply('invalid'), reply('{"final":"done"}')])

        def handle(request):
            requests.append(json.loads(request.content))
            return httpx.Response(200, json=next(responses))

        adapter = OpenAICompatibleAdapter(config_loader=lambda: {}, base_url='http://127.0.0.1:8000',
                                          key_loader=lambda: None, transport=httpx.MockTransport(handle))
        self.registry.put(ModelCapabilities(provider='custom', model_id='test-model',
            structured_output='supported', evidence_source='Explicit test configuration',
            verification_status='configured'))
        model = ExecutionModel(self.registry, {'custom': adapter})
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, model)
        run = store.create('answer', 'custom/test-model', routing_policy='selected_model',
                           reasoning_effort='high', max_output_tokens=2048, streaming=False,
                           _system_prompt='Use the project style guide.')
        await engine.start(run['id'])
        await engine.wait(run['id'])

        result = store.get(run['id'])
        self.assertEqual(result['state'], 'COMPLETED', result['blocker'])
        self.assertEqual(result['model_calls'], 2)
        self.assertEqual(len(requests), 2)
        for request in requests:
            self.assertEqual(request['model'], 'test-model')
            self.assertEqual(request['reasoning_effort'], 'high')
            self.assertEqual(request['max_tokens'], 2048)
            self.assertEqual(request['response_format'], {'type': 'json_object'})
            self.assertIn('Use the project style guide.', request['messages'][0]['content'])

    async def test_malformed_arguments_fail_before_dispatch(self):
        call = native_call()
        call['function']['arguments'] = '{invalid'
        self.responses = [reply(calls=[call])]
        with self.assertRaises(ProviderProtocolError):
            await self.adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=self.tools.schemas(),
                capabilities=self.capabilities('supported')))

    async def test_json_schema_repair_is_once_and_budgeted(self):
        self.responses = [reply('{"tool":"write_file","arguments":{"path":"a"}}'), reply('{"final":"repaired"}')]
        charge = AsyncMock()
        turn = await self.adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=self.tools.schemas(),
            capabilities=self.capabilities()), before_attempt=charge)
        self.assertEqual(turn.action.final, 'repaired')
        self.assertEqual(charge.await_count, 2)

    async def test_two_invalid_json_responses_stop(self):
        self.responses = [reply('bad'), reply('still bad')]
        with self.assertRaises(ProviderProtocolError):
            await self.adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=self.tools.schemas(),
                capabilities=self.capabilities()))
        self.assertEqual(len(self.requests), 2)

    async def test_http_errors_never_include_response_body_or_key(self):
        adapter = NvidiaAdapter(config_loader=lambda:{}, key_loader=lambda:'synthetic-credential',
            transport=httpx.MockTransport(lambda request:httpx.Response(400, text='synthetic-credential private body')))
        with self.assertRaises(Exception) as caught:
            await adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=[], capabilities=self.capabilities()))
        self.assertNotIn('synthetic-credential', str(caught.exception))
        self.assertNotIn('private body', str(caught.exception))
        self.assertEqual(caught.exception.status_code, 400)

    async def test_native_roundtrip_uses_shared_permissions_and_original_id(self):
        (self.root / 'input.txt').write_text('source evidence')
        self.registry.put(self.capabilities('supported'))
        self.responses = [reply(calls=[native_call()]), reply(content='Read successfully')]
        model = ExecutionModel(self.registry, {'nvidia':self.adapter})
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, model)
        run = store.create('read input', 'nvidia/family/model', routing_policy='nvidia_only', allow_workspace_content=True)
        await engine.start(run['id']); await engine.wait(run['id'])
        result = store.get(run['id'])
        self.assertEqual(result['state'], 'COMPLETED', result['blocker'])
        tool_messages = [m for m in json.loads(self.requests[1].content)['messages'] if m['role'] == 'tool']
        self.assertEqual(tool_messages[0]['tool_call_id'], 'original-call-id')
        self.assertIn('source evidence', tool_messages[0]['content'])

    async def test_cloud_file_disclosure_denied_without_task_consent(self):
        self.registry.put(self.capabilities('supported'))
        self.responses = [reply(calls=[native_call()])]
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':self.adapter}))
        run = store.create('read input', 'nvidia/family/model', routing_policy='nvidia_only')
        await engine.start(run['id']); await engine.wait(run['id'])
        self.assertEqual(store.get(run['id'])['state'], 'BLOCKED')
        self.assertEqual(store.get(run['id'])['tool_calls'], 0)
        self.assertEqual(len(self.requests), 1)

    async def test_approved_native_write_retains_call_id_across_resume(self):
        self.registry.put(self.capabilities('supported'))
        self.responses = [reply(calls=[native_call('write_file', {'path':'result.txt','content':'exact'}, 'write-id')]), reply('done')]
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':self.adapter}))
        run = store.create('create file', 'nvidia/family/model', routing_policy='nvidia_only', allow_workspace_content=True)
        await engine.start(run['id']); await engine.wait(run['id'])
        pending = store.get(run['id'])
        self.assertEqual(pending['state'], 'WAITING_FOR_APPROVAL')
        self.assertFalse((self.root / 'result.txt').exists())
        await engine.approve(run['id'], True, pending['pending_action']['id'])
        await engine.wait(run['id'])
        self.assertEqual((self.root / 'result.txt').read_text(), 'exact')
        messages = json.loads(self.requests[-1].content)['messages']
        self.assertEqual([m['tool_call_id'] for m in messages if m['role']=='tool'], ['write-id'])

    async def test_json_repair_cannot_exceed_run_budget(self):
        self.responses = [reply('invalid')]
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':self.adapter}))
        run = store.create('answer', 'nvidia/family/model', routing_policy='nvidia_only', max_model_calls=1)
        await engine.start(run['id']); await engine.wait(run['id'])
        self.assertEqual(store.get(run['id'])['state'], 'PAUSED')
        self.assertEqual(len(self.requests), 1)

    async def test_unknown_tool_does_not_execute_and_fails_after_one_repair(self):
        self.responses = [reply('{"tool":"delete_file","arguments":{}}')] * 2
        with self.assertRaises(ProviderProtocolError):
            await self.adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=self.tools.schemas(), capabilities=self.capabilities()))
        self.assertEqual(len(self.requests), 2)

    async def test_rate_limit_is_reported_without_body_or_fallback(self):
        from backend.core.router import RateLimitError
        adapter = NvidiaAdapter(config_loader=lambda:{}, key_loader=lambda:'synthetic-credential',
            transport=httpx.MockTransport(lambda req:httpx.Response(429, headers={'Retry-After':'3'},text='private body')))
        with self.assertRaises(RateLimitError) as caught:
            await adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=[], capabilities=self.capabilities()))
        self.assertEqual(caught.exception.retry_after, 3)
        self.assertNotIn('private body', str(caught.exception))

    async def test_rate_limit_backoff_is_durable_and_cannot_be_resumed_early(self):
        adapter = NvidiaAdapter(config_loader=lambda:{}, key_loader=lambda:'synthetic-credential',
            transport=httpx.MockTransport(lambda req:httpx.Response(429, headers={'Retry-After':'120'})))
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':adapter}))
        run = store.create('synthetic', 'nvidia/family/model', routing_policy='nvidia_only')
        await engine.start(run['id']); await engine.wait(run['id'])
        result = store.get(run['id'])
        self.assertEqual(result['state'], 'WAITING_FOR_EXTERNAL_RESOURCE')
        import time
        self.assertGreater(result['retry_not_before'], time.time() + 100)
        with self.assertRaisesRegex(ValueError, 'backoff'):
            await engine.start(run['id'])

    async def test_legacy_cloud_chat_does_not_implicitly_attach_memory_or_history(self):
        from backend.core.orchestrator import AgentOrchestrator
        orchestrator = AgentOrchestrator()
        with patch.object(orchestrator.memory_agent, 'run', AsyncMock()) as memory, patch(
                'backend.core.orchestrator.HealingModule.invoke_with_healing', AsyncMock(return_value='answer')) as call:
            await orchestrator.process_message('synthetic', 'nvidia/family/model', mode='chat',
                history=[{'role':'assistant','content':'private-local-observation'}])
        memory.assert_not_awaited()
        self.assertNotIn('private-local-observation', call.call_args.args[0])

    async def test_environment_key_precedes_protected_config_and_logs_are_safe(self):
        from contextlib import redirect_stdout, redirect_stderr
        import io
        adapter = NvidiaAdapter(config_loader=lambda:{'settingKeyNvidia':'synthetic-vault'}, transport=self.adapter.transport)
        self.responses = [reply('{"final":"done"}')]
        output = io.StringIO()
        with patch.dict(os.environ, {'NVIDIA_API_KEY':'synthetic-environment'}), redirect_stdout(output), redirect_stderr(output):
            await adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=[], capabilities=self.capabilities()))
        self.assertEqual(self.requests[0].headers['authorization'], 'Bearer synthetic-environment')
        self.assertNotIn('synthetic-environment', output.getvalue())
        self.assertNotIn('synthetic-vault', output.getvalue())

    async def test_configured_endpoint_requires_separate_credential_destination_trust(self):
        adapter = NvidiaAdapter(config_loader=lambda:{'settingBaseNvidia':'https://example.test/v1'},
                                key_loader=lambda:'synthetic-credential', transport=self.adapter.transport)
        with self.assertRaises(PermissionError):
            await adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=[], capabilities=self.capabilities()))
        self.assertFalse(self.requests)

    async def test_old_openai_and_anthropic_dispatch_still_used(self):
        model = ExecutionModel(self.registry, {'nvidia':self.adapter})
        for prefix, method in [('openai','_call_openai'),('anthropic','_call_anthropic')]:
            with patch('backend.core.router.router._get_config', return_value={}), patch('backend.core.router.router.' + method, AsyncMock(return_value='ok')) as request:
                self.assertEqual(await model('synthetic', prefix + '/model', routing_policy='selected_model'), 'ok')
                request.assert_awaited_once()

    async def test_explicit_same_provider_chain_preserves_exact_model_ids(self):
        seen = []
        def handle(request):
            model = json.loads(request.content)['model']
            seen.append(model)
            return httpx.Response(503, text='private') if model == 'family/model' else httpx.Response(200, json=reply('{"final":"fallback answer"}'))
        adapter = NvidiaAdapter(config_loader=lambda:{}, key_loader=lambda:'synthetic-credential', transport=httpx.MockTransport(handle))
        model = ExecutionModel(self.registry, {'nvidia':adapter})
        turn = await model('synthetic', 'nvidia/family/model', routing_policy='custom_chain',
                           fallback_models=['nvidia/unrelated-family/other'], tools=self.tools.schemas())
        self.assertEqual(turn.action.final, 'fallback answer')
        self.assertEqual(seen, ['family/model','unrelated-family/other'])

    async def test_no_partial_execution_for_multiple_native_calls(self):
        self.responses = [reply(calls=[native_call(), native_call(call_id='second')])]
        turn = await self.adapter.complete(AdapterRequest(model_id='family/model', messages=[], tools=self.tools.schemas(), capabilities=self.capabilities('supported')))
        self.assertIsNone(turn.action)
        self.assertEqual(turn.protocol_error,'MULTIPLE_TOOL_CALLS_NOT_SUPPORTED')
        self.assertEqual([m['tool_call_id'] for m in turn.feedback_messages if m['role']=='tool'], ['original-call-id','second'])

    async def test_json_fallback_executes_same_dispatcher(self):
        (self.root / 'input.txt').write_text('json source')
        self.responses = [reply('{"tool":"read_file","arguments":{"path":"input.txt"}}'), reply('{"final":"done"}')]
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':self.adapter}))
        run = store.create('read', 'nvidia/family/model', routing_policy='selected_model', allow_workspace_content=True)
        await engine.start(run['id']); await engine.wait(run['id'])
        self.assertEqual(store.get(run['id'])['state'], 'COMPLETED')
        self.assertEqual(store.get(run['id'])['observations'][0]['output']['content'], 'json source')

    async def test_cross_cloud_fallback_is_denied_before_requests(self):
        with patch('backend.core.healing.router.call_model', AsyncMock()) as call:
            with self.assertRaises(PermissionError):
                await HealingModule.invoke_with_healing('synthetic', model_id='nvidia/family/model',
                    routing_policy='balanced', fallback_models=['openai/model'])
            call.assert_not_awaited()

    async def test_consent_is_checked_at_actual_cloud_fallback_attempt(self):
        (self.root / 'input.txt').write_text('private synthetic file')
        cloud_requests = []
        async def provider(prompt, model_id, **kwargs):
            if model_id.startswith('nvidia/'):
                cloud_requests.append(prompt)
                return '{"final":"should not happen"}'
            if json.loads(prompt)['observations']:
                raise ValueError('synthetic offline')
            return '{"tool":"read_file","arguments":{"path":"input.txt"}}'
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':self.adapter}))
        run = store.create('read', 'ollama/compatibility-test', routing_policy='balanced',
                           fallback_models=['nvidia/family/model'], allow_cross_provider_fallback=True)
        with patch('backend.core.healing.router.call_model', side_effect=provider):
            await engine.start(run['id']); await engine.wait(run['id'])
        self.assertFalse(cloud_requests)
        self.assertEqual(store.get(run['id'])['state'], 'BLOCKED')

    async def test_native_read_failure_returns_matching_error_result_on_resume(self):
        self.registry.put(self.capabilities('supported'))
        self.responses = [reply(calls=[native_call()]), reply('reported failure')]
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':self.adapter}))
        run = store.create('read missing', 'nvidia/family/model', routing_policy='nvidia_only', allow_workspace_content=True)
        await engine.start(run['id']); await engine.wait(run['id'])
        self.assertEqual(store.get(run['id'])['state'], 'BLOCKED')
        await engine.start(run['id']); await engine.wait(run['id'])
        messages = json.loads(self.requests[-1].content)['messages']
        results = [m for m in messages if m['role']=='tool']
        self.assertEqual(results[0]['tool_call_id'], 'original-call-id')
        self.assertIn('error', results[0]['content'])

    async def test_native_fallback_remains_protocol_compatible_on_next_turn(self):
        (self.root / 'input.txt').write_text('source')
        record = self.capabilities('supported').model_copy(update={'model_id':'other/native'})
        self.registry.put(record)
        seen = []
        def handle(request):
            payload = json.loads(request.content)
            seen.append(payload)
            if payload['model'] == 'family/model':
                return httpx.Response(503)
            if not any(m['role']=='tool' for m in payload['messages']):
                return httpx.Response(200, json=reply(calls=[native_call()]))
            return httpx.Response(200, json=reply('complete'))
        adapter = NvidiaAdapter(config_loader=lambda:{}, key_loader=lambda:'synthetic-credential', transport=httpx.MockTransport(handle))
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store, self.tools, ExecutionModel(self.registry, {'nvidia':adapter}))
        run = store.create('read', 'nvidia/family/model', routing_policy='nvidia_only',
                           fallback_models=['nvidia/other/native'], allow_workspace_content=True)
        await engine.start(run['id']); await engine.wait(run['id'])
        self.assertEqual(store.get(run['id'])['state'], 'COMPLETED')
        self.assertTrue(all('tools' in p for p in seen if any(m['role']=='tool' for m in p['messages'])))


class RegistryTests(unittest.TestCase):
    def test_provider_policy_is_independent_of_model_family(self):
        self.assertEqual(check_provider_chain('nvidia/any-family/any-model', [], 'nvidia_only'), 'nvidia')
        with self.assertRaises(PermissionError):
            check_provider_chain('openai/any-family/any-model', [], 'nvidia_only')

    def test_known_capabilities_without_evidence_are_rejected(self):
        with self.assertRaises(ValueError):
            ModelCapabilities(provider='nvidia', model_id='name', native_tool_calling='supported')
    def test_unknown_and_provider_model_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = CapabilityRegistry(Path(tmp) / 'registry.sqlite3')
            registry.put(ModelCapabilities(provider='nvidia', model_id='same/model', native_tool_calling='supported',
                evidence_source='User config', verification_status='configured'))
            self.assertEqual(registry.get('other', 'same/model').native_tool_calling, 'unknown')
            self.assertEqual(CapabilityRegistry(registry.path).get('nvidia','same/model').native_tool_calling, 'supported')
            self.assertEqual(registry.get('nvidia','new/model').context_window, None)
