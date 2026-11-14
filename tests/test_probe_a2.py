import asyncio
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import httpx

from backend.core.providers import AdapterRequest, NvidiaAdapter, OpenAICompatibleAdapter
from backend.core.capabilities import CapabilityRegistry, ModelCapabilities
from backend.core.capability_probe import CapabilityProbe, RequestBudget, ProbeBudgetExhausted
from backend.core.execution_model import ExecutionModel
from backend.core.runs import RunStore, RunEngine
from backend.core.tool_registry import ToolRegistry
from test_provider_adapters import reply, native_call


class ProbeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.registry = CapabilityRegistry(self.root / 'caps.sqlite3')
        self.budget = RequestBudget(self.root / 'budget.sqlite3')

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def adapter(self, handler, provider='nvidia'):
        if provider == 'nvidia':
            return NvidiaAdapter(config_loader=lambda:{}, key_loader=lambda:'synthetic-secret', transport=httpx.MockTransport(handler))
        return OpenAICompatibleAdapter(provider=provider, base_url='https://provider.example/v1',
            config_loader=lambda:{}, key_loader=lambda:'synthetic-secret', transport=httpx.MockTransport(handler))

    async def test_probe_records_roundtrip_stream_and_multiple_call_evidence(self):
        def handle(request):
            if request.method == 'GET':
                return httpx.Response(200, json={'data':[{'id':'synthetic/model'}]})
            body = json.loads(request.content)
            if body.get('stream'):
                return httpx.Response(200, headers={'Content-Type':'text/event-stream'}, content=(
                    'data: {"choices":[{"delta":{"content":"probe-stream"}}]}\n\n'
                    'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n').encode())
            if any(m['role']=='tool' for m in body['messages']):
                return httpx.Response(200, json=reply('probe-a probe-b'))
            count = 2 if 'twice' in body['messages'][-1]['content'] else 1
            calls = [native_call('probe_echo', {'token':token}, str(index)) for index,token in enumerate(['probe-a','probe-b'][:count])]
            return httpx.Response(200, json=reply(calls=calls))
        probe = CapabilityProbe(self.adapter(handle), self.registry, self.budget)
        self.assertEqual(await probe.list_models(), ['synthetic/model'])
        record = await probe.probe('synthetic/model')
        self.assertEqual(record.native_tool_calling, 'supported')
        self.assertEqual(record.streaming, 'supported')
        self.assertTrue(record.multiple_tool_calls_observed)
        self.assertEqual(record.multiple_tool_calling, 'supported')
        self.assertEqual(record.verification_status, 'probed')
        self.assertEqual(record.context_window, None)
        self.assertEqual(self.budget.used, 5)
        restored = self.registry.get('nvidia','synthetic/model')
        self.assertTrue(any(e.check == 'multiple_tool_calls' and e.observed_call_count == 2 for e in restored.probe_evidence))

    async def test_no_call_observed_is_unknown_not_unsupported(self):
        adapter = self.adapter(lambda r:httpx.Response(200,json=reply('plain response')))
        record = await CapabilityProbe(adapter,self.registry,self.budget).probe('unknown/model')
        self.assertEqual(record.native_tool_calling,'unknown')
        self.assertEqual(record.streaming,'unknown')
        self.assertEqual(record.multiple_tool_calling,'unknown')
        self.assertFalse(record.multiple_tool_calls_observed)

    async def test_reprobe_preserves_prior_multiple_call_observation(self):
        self.registry.put(ModelCapabilities(provider='nvidia',model_id='model',
            multiple_tool_calls_observed=True,evidence_source='Prior explicit probe',verification_status='probed'))
        record = await CapabilityProbe(self.adapter(lambda r:httpx.Response(200,json=reply('no calls'))),
            self.registry,self.budget).probe('model')
        self.assertTrue(record.multiple_tool_calls_observed)

    async def test_truncated_probe_cannot_establish_native_support(self):
        data = reply(calls=[native_call('probe_echo',{'token':'probe-a'},'a')])
        data['choices'][0]['finish_reason']='length'
        from backend.core.providers import ProviderProtocolError
        with self.assertRaises(ProviderProtocolError):
            await CapabilityProbe(self.adapter(lambda r:httpx.Response(200,json=data)),self.registry,self.budget).probe('model')
        record = self.registry.get('nvidia','model')
        self.assertEqual(record.native_tool_calling,'unknown')
        self.assertEqual(record.probe_evidence[-1].outcome,'error')

    async def test_truncated_roundtrip_is_not_positive_evidence(self):
        def handle(request):
            body=json.loads(request.content)
            if any(m['role']=='tool' for m in body['messages']):
                data=reply('probe-a')
                data['choices'][0]['finish_reason']='length'
                return httpx.Response(200,json=data)
            return httpx.Response(200,json=reply(calls=[native_call('probe_echo',{'token':'probe-a'},'a')]))
        from backend.core.providers import ProviderProtocolError
        with self.assertRaises(ProviderProtocolError):
            await CapabilityProbe(self.adapter(handle),self.registry,self.budget).probe('model')
        evidence=self.registry.get('nvidia','model').probe_evidence
        self.assertFalse(any(e.check=='tool_roundtrip' and e.outcome=='observed' for e in evidence))

    async def test_truncated_stream_done_marker_is_not_positive_evidence(self):
        stream='data: {"choices":[{"delta":{"content":"probe"},"finish_reason":"length"}]}\n\ndata: [DONE]\n\n'
        adapter=self.adapter(lambda r:httpx.Response(200,headers={'Content-Type':'text/event-stream'},content=stream.encode()))
        self.assertFalse(await adapter.probe_stream('model',self.budget.charge))

    async def test_request_budget_persists_and_includes_listing(self):
        budget = RequestBudget(self.root / 'small.sqlite3', limit=1)
        probe = CapabilityProbe(self.adapter(lambda r:httpx.Response(200,json={'data':[]})),self.registry,budget)
        await probe.list_models()
        self.assertEqual(RequestBudget(budget.path, limit=1).used,1)
        with self.assertRaises(ProbeBudgetExhausted):
            await probe.list_models()
        self.assertEqual(budget.used,1)

    async def test_rate_limit_records_partial_evidence_and_does_not_leak_secret(self):
        adapter = self.adapter(lambda r:httpx.Response(429,headers={'Retry-After':'120'},text='synthetic-secret'))
        capture = io.StringIO()
        from backend.core.router import RateLimitError
        with redirect_stdout(capture),redirect_stderr(capture), self.assertRaises(RateLimitError) as caught:
            await CapabilityProbe(adapter,self.registry,self.budget).probe('model')
        self.assertEqual(self.budget.used,1)
        record = self.registry.get('nvidia','model')
        self.assertEqual(record.probe_evidence[-1].outcome,'rate_limited')
        self.assertNotIn('synthetic-secret',capture.getvalue()+str(caught.exception)+record.model_dump_json())

    async def test_generic_adapter_sends_only_verified_parameters(self):
        requests = []
        def handle(request):
            requests.append(json.loads(request.content))
            return httpx.Response(200,json=reply('{"final":"done"}'))
        adapter = self.adapter(handle,'custom')
        request = AdapterRequest('model',[{'role':'user','content':'synthetic'}],[],ModelCapabilities(provider='custom',model_id='model'))
        self.assertEqual((await adapter.complete(request)).action.final,'done')
        self.assertEqual(set(requests[0]),{'model','messages'})

    async def test_generic_native_call_and_unsupported_parameter_error(self):
        caps = ModelCapabilities(provider='custom',model_id='model',native_tool_calling='supported',
            evidence_source='Explicit fixture',verification_status='configured')
        adapter = self.adapter(lambda r:httpx.Response(200,json=reply(calls=[native_call()])), 'custom')
        turn = await adapter.complete(AdapterRequest('model',[],ToolRegistry(self.root).schemas(),caps))
        self.assertEqual(turn.tool_call_id,'original-call-id')
        self.assertEqual(turn.model,'custom/model')
        adapter = self.adapter(lambda r:httpx.Response(422,text='synthetic-secret unsupported parameters'),'custom')
        with self.assertRaises(Exception) as caught:
            await adapter.complete(AdapterRequest('model',[],[],caps))
        self.assertEqual(caught.exception.status_code,422)
        self.assertNotIn('synthetic-secret',str(caught.exception))

    async def test_multiple_calls_get_error_results_for_every_id_before_any_execution(self):
        requests = []
        calls = [native_call(call_id='first'),native_call(call_id='second')]
        def handle(request):
            payload = json.loads(request.content)
            requests.append(payload)
            return httpx.Response(200,json=reply(calls=calls) if len(requests)==1 else reply('Acknowledged error; no action requested'))
        adapter = self.adapter(handle)
        self.registry.put(ModelCapabilities(provider='nvidia',model_id='model',native_tool_calling='supported',
            evidence_source='Explicit fixture',verification_status='configured'))
        store = RunStore(self.root / 'runs.sqlite3')
        engine = RunEngine(store,ToolRegistry(self.root),ExecutionModel(self.registry,{'nvidia':adapter}))
        run = store.create('synthetic','nvidia/model',routing_policy='nvidia_only')
        await engine.start(run['id']); await engine.wait(run['id'])
        result = store.get(run['id'])
        self.assertEqual(result['state'],'COMPLETED',result['blocker'])
        self.assertEqual(result['tool_calls'],0)
        errors = [m for m in requests[1]['messages'] if m['role']=='tool']
        self.assertEqual([m['tool_call_id'] for m in errors],['first','second'])
        self.assertTrue(all(json.loads(m['content'])['error']=='MULTIPLE_TOOL_CALLS_NOT_SUPPORTED' for m in errors))

    async def test_repeated_multi_batches_stop_and_keep_every_error_result(self):
        calls = [native_call(call_id='first'),native_call(call_id='second')]
        adapter = self.adapter(lambda r:httpx.Response(200,json=reply(calls=calls)))
        self.registry.put(ModelCapabilities(provider='nvidia',model_id='model',native_tool_calling='supported',
            evidence_source='Explicit fixture',verification_status='configured'))
        store = RunStore(self.root/'runs.sqlite3')
        engine = RunEngine(store,ToolRegistry(self.root),ExecutionModel(self.registry,{'nvidia':adapter}))
        run = store.create('synthetic','nvidia/model',routing_policy='nvidia_only')
        await engine.start(run['id']); await engine.wait(run['id'])
        result = store.get(run['id'])
        self.assertEqual(result['state'],'BLOCKED')
        self.assertEqual(result['model_calls'],2)
        self.assertEqual(result['tool_calls'],0)
        self.assertEqual(len([m for m in result['provider_messages'] if m['role']=='tool']),4)

    async def test_large_rejected_batch_preserves_complete_retry_history(self):
        requests=[]
        calls=[native_call(call_id=str(i)) for i in range(12)]
        def handle(request):
            requests.append(json.loads(request.content))
            return httpx.Response(200,json=reply(calls=calls) if len(requests)==1 else reply('done'))
        self.registry.put(ModelCapabilities(provider='nvidia',model_id='model',native_tool_calling='supported',
            evidence_source='Explicit fixture',verification_status='configured'))
        store=RunStore(self.root/'large.sqlite3')
        engine=RunEngine(store,ToolRegistry(self.root),ExecutionModel(self.registry,{'nvidia':self.adapter(handle)}))
        run=store.create('synthetic','nvidia/model',routing_policy='nvidia_only')
        await engine.start(run['id']); await engine.wait(run['id'])
        history=requests[1]['messages'][2:]
        self.assertEqual(history[0]['role'],'assistant')
        self.assertEqual(len(history[0]['tool_calls']),12)
        self.assertEqual([m['tool_call_id'] for m in history[1:]],[str(i) for i in range(12)])
        self.assertEqual(store.get(run['id'])['tool_calls'],0)

    async def test_custom_native_execution_uses_shared_dispatcher(self):
        (self.root/'input.txt').write_text('custom evidence')
        seen = []
        def handle(request):
            body = json.loads(request.content)
            seen.append(body)
            return httpx.Response(200,json=reply(calls=[native_call()]) if len(seen)==1 else reply('done'))
        self.registry.put(ModelCapabilities(provider='custom',model_id='model',native_tool_calling='supported',
            evidence_source='Explicit fixture',verification_status='configured'))
        store = RunStore(self.root/'runs.sqlite3')
        engine = RunEngine(store,ToolRegistry(self.root),ExecutionModel(self.registry,{'custom':self.adapter(handle,'custom')}))
        run = store.create('synthetic','custom/model',routing_policy='selected_model',allow_workspace_content=True)
        await engine.start(run['id']); await engine.wait(run['id'])
        self.assertEqual(store.get(run['id'])['state'],'COMPLETED')
        self.assertEqual(store.get(run['id'])['observations'][0]['output']['content'],'custom evidence')

    async def test_malformed_multiple_calls_still_record_observed_count(self):
        calls = [native_call('probe_echo',{'token':'probe-a'},'a'),native_call('probe_echo',{'token':'probe-b'},'b')]
        calls[1]['function']['arguments']='invalid-json'
        adapter = self.adapter(lambda r:httpx.Response(200,json=reply(calls=calls)))
        from backend.core.providers import ProviderProtocolError
        with self.assertRaises(ProviderProtocolError):
            await CapabilityProbe(adapter,self.registry,self.budget).probe('model')
        record = self.registry.get('nvidia','model')
        self.assertTrue(record.multiple_tool_calls_observed)
        self.assertEqual(record.multiple_tool_calling,'unknown')
        self.assertTrue(any(e.observed_call_count==2 and e.outcome=='error' for e in record.probe_evidence))

    async def test_unsupported_parameters_do_not_create_positive_capabilities(self):
        adapter = self.adapter(lambda r:httpx.Response(422,text='synthetic-secret unsupported parameter'))
        from backend.core.providers import ProviderRequestError
        with self.assertRaises(ProviderRequestError):
            await CapabilityProbe(adapter,self.registry,self.budget).probe('model')
        record = self.registry.get('nvidia','model')
        self.assertEqual(record.native_tool_calling,'unknown')
        self.assertEqual(record.probe_evidence[0].http_status,422)
        self.assertEqual(self.budget.used,1)

    async def test_cli_without_network_permission_makes_no_requests(self):
        import importlib.util
        from types import SimpleNamespace
        path = Path(__file__).resolve().parents[1]/'scripts/probe_models.py'
        spec = importlib.util.spec_from_file_location('offline_probe_cli',path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        args = SimpleNamespace(provider='nvidia',key_env=None,allow_network=False)
        report = await module.run(args)
        self.assertEqual(report['status'],'not_run')
        self.assertEqual(report['requests_used_this_invocation'],0)

    async def test_provider_failures_do_not_leak_synthetic_key_into_ui_state_or_logs(self):
        import logging
        for status in [401,429,500]:
            with self.subTest(status=status):
                capture = io.StringIO()
                handler = logging.StreamHandler(capture)
                logger = logging.getLogger()
                previous = logger.level
                logger.addHandler(handler)
                logger.setLevel(logging.DEBUG)
                try:
                    adapter = self.adapter(lambda r:httpx.Response(status,headers={'Retry-After':'3'},text='synthetic-secret'))
                    store = RunStore(self.root/('run'+str(status)+'.sqlite3'))
                    engine = RunEngine(store,ToolRegistry(self.root),ExecutionModel(self.registry,{'nvidia':adapter}))
                    run = store.create('synthetic','nvidia/model',routing_policy='nvidia_only')
                    with redirect_stdout(capture),redirect_stderr(capture):
                        await engine.start(run['id']); await engine.wait(run['id'])
                    visible = json.dumps(store.get(run['id']))+json.dumps(store.events(run['id']))
                    self.assertNotIn('synthetic-secret',visible+capture.getvalue())
                    self.assertIn(store.get(run['id'])['state'],['FAILED','WAITING_FOR_EXTERNAL_RESOURCE'])
                finally:
                    logger.removeHandler(handler)
                    logger.setLevel(previous)
