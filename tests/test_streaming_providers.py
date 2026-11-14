import asyncio
import json
import unittest
import httpx
from backend.core.providers import NvidiaAdapter, AdapterRequest
from backend.core.capabilities import ModelCapabilities


class Recorder:
    def __init__(self): self.events=[]; self.attempts=[]; self.aborted=[]
    async def begin(self,model_id,streaming):
        identifier=str(len(self.attempts)); self.attempts.append((model_id,streaming)); return identifier
    async def emit(self,attempt_id,kind,payload): self.events.append((attempt_id,kind,payload))
    async def abort(self,attempt_id,reason): self.aborted.append((attempt_id,reason))


class Wire(httpx.AsyncByteStream):
    def __init__(self,frames,stall=False): self.frames=frames; self.closed=False; self.stall=stall; self.ready=asyncio.Event()
    async def __aiter__(self):
        for frame in self.frames:
            yield ('data: '+json.dumps(frame)+'\n\n').encode()
            await asyncio.sleep(0)
        self.ready.set()
        if self.stall: await asyncio.Event().wait()
    async def aclose(self): self.closed=True


def content(text,finish=None): return {'choices':[{'index':0,'delta':{'content':text},'finish_reason':finish}]}


class StreamingProviderTests(unittest.IsolatedAsyncioTestCase):
    def request(self):
        caps=ModelCapabilities(provider='nvidia',model_id='fixture',streaming='supported',native_tool_calling='supported',
            evidence_source='Synthetic fixture',verification_status='configured')
        return AdapterRequest('fixture',[],[],caps)

    def adapter(self,wire):
        return NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',
            transport=httpx.MockTransport(lambda r:httpx.Response(200,headers={'content-type':'text/event-stream'},stream=wire)))

    async def test_streams_and_redacts_before_delivery(self):
        wire=Wire([content('hello '*70+'synthetic-'),content('key goodbye','stop')])
        observer=Recorder()
        turn=await self.adapter(wire).complete(self.request(),observer=observer,streaming=True)
        self.assertTrue(wire.closed)
        self.assertEqual(turn.attempt_id,'0')
        self.assertNotIn('synthetic-key',str(observer.events)+turn.action.final)
        self.assertGreater(len(observer.events),1)

    async def test_cancel_closes_http_stream(self):
        wire=Wire([content('waiting '*70)],True); observer=Recorder()
        task=asyncio.create_task(self.adapter(wire).complete(self.request(),observer=observer,streaming=True))
        await asyncio.wait_for(wire.ready.wait(),2)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertTrue(wire.closed)
        self.assertEqual(observer.aborted[0][1],'interrupted')

    async def test_premature_eof_never_completes(self):
        observer=Recorder()
        with self.assertRaises(ValueError):
            await self.adapter(Wire([content('partial')])).complete(self.request(),observer=observer,streaming=True)
        self.assertTrue(observer.aborted)

    async def test_narrow_stream_rejection_fallback_is_budgeted(self):
        seen=[]; charged=[]
        async def charge(model): charged.append(model)
        def handler(request):
            body=json.loads(request.content); seen.append(body)
            if body.get('stream'):
                return httpx.Response(422,json={'error':{'param':'stream','code':'unsupported_parameter'}})
            return httpx.Response(200,json={'choices':[{'message':{'content':'done'},'finish_reason':'stop'}]})
        adapter=NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',transport=httpx.MockTransport(handler))
        observer=Recorder()
        turn=await adapter.complete(self.request(),charge,observer=observer,streaming=True)
        self.assertEqual(turn.action.final,'done')
        self.assertEqual(len(charged),2)
        self.assertEqual([s.get('stream',False) for s in seen],[True,False])
        self.assertEqual(len(observer.aborted),1)

    async def test_http_failures_do_not_trigger_stream_fallback(self):
        for status in (400,401,422,429,500):
            calls=[]; observer=Recorder()
            def handler(request):
                calls.append(request)
                return httpx.Response(status,text='synthetic-key')
            adapter=NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',transport=httpx.MockTransport(handler))
            with self.assertRaises(Exception) as caught:
                await adapter.complete(self.request(),observer=observer,streaming=True)
            self.assertNotIn('synthetic-key',str(caught.exception)+str(observer.events))
            self.assertEqual(len(calls),1)

    async def test_reasoning_requires_all_gates(self):
        for support,permission,opt_in in [(False,True,True),(True,False,True),(True,True,False),(True,True,True)]:
            request=self.request()
            request.capabilities.provider_reasoning='supported' if support else 'unknown'
            request.capabilities.reasoning_display_allowed=permission
            wire=Wire([{'choices':[{'delta':{'content':'answer','reasoning_content':'returned reasoning'},'finish_reason':'stop'}]}])
            observer=Recorder()
            turn=await self.adapter(wire).complete(request,observer=observer,streaming=True,allow_reasoning=opt_in)
            self.assertEqual(turn.reasoning is not None,support and permission and opt_in)
            self.assertEqual(any(e[1]=='model_reasoning_delta' for e in observer.events),support and permission and opt_in)

    async def test_cancellation_before_headers_and_sink_failure(self):
        entered=asyncio.Event()
        async def handler(request):
            entered.set(); await asyncio.Event().wait()
        adapter=NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',transport=httpx.MockTransport(handler))
        observer=Recorder(); task=asyncio.create_task(adapter.complete(self.request(),observer=observer,streaming=True))
        await asyncio.wait_for(entered.wait(),2); task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertTrue(observer.aborted)
        wire=Wire([content('text '*1000),content('done','stop')])
        async def fail(*args): raise OSError('synthetic persistence failure')
        observer=Recorder(); observer.emit=fail
        with self.assertRaises(OSError): await self.adapter(wire).complete(self.request(),observer=observer,streaming=True)
        self.assertTrue(wire.closed)

    async def test_unknown_streaming_uses_one_nonstreaming_request(self):
        seen=[]
        def handler(request):
            seen.append(json.loads(request.content))
            return httpx.Response(200,json={'choices':[{'message':{'content':'done'},'finish_reason':'stop'}]})
        request=self.request(); request.capabilities.streaming='unknown'
        adapter=NvidiaAdapter(config_loader=lambda:{},key_loader=lambda:'synthetic-key',transport=httpx.MockTransport(handler))
        observer=Recorder()
        await adapter.complete(request,observer=observer,streaming=True)
        self.assertNotIn('stream',seen[0]); self.assertEqual(len(seen),1); self.assertEqual(observer.events,[])
