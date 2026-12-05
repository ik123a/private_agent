"""HTTP stream lifetime and safe incremental publication, not orchestration."""
import asyncio
import json
import time
import httpx
from backend.core.streaming import iter_frames, TurnAssembler, StreamFailure, DELTA_LIMIT
from backend.core.stream_redaction import RedactionPolicy, load_redaction_policy


class StreamUnsupported(StreamFailure):
    pass


async def read_stream(adapter,payload,observer,attempt_id,native,reasoning):
    base,key=adapter._connection()
    policy=load_redaction_policy()
    policy=RedactionPolicy(policy.secrets+((key,) if key else ()))
    wire=getattr(adapter,'wire','sse')
    suffix=getattr(adapter,'completion_path','/chat/completions')
    client=httpx.AsyncClient(transport=adapter.transport,follow_redirects=False,trust_env=False,
        timeout=httpx.Timeout(connect=10,read=30,write=10,pool=10))
    response=None
    redactors={k:policy.stream() for k in ('answer','reasoning')}
    pending={k:'' for k in redactors}
    last=0.0

    async def publish(channel,text,force=False):
        nonlocal last
        pending[channel]+=text
        if not force and len(pending[channel].encode())<DELTA_LIMIT and time.monotonic()-last<0.05: return
        while pending[channel]:
            # UTF-8 safe chunks, never larger than the persisted delta limit.
            piece=pending[channel][:DELTA_LIMIT//4]
            pending[channel]=pending[channel][len(piece):]
            await observer.emit(attempt_id,'model_token' if channel=='answer' else 'model_reasoning_delta',
                {'channel':channel,'text':piece,'provisional':True})
        last=time.monotonic()

    try:
        wire_payload=adapter.prepare_payload(payload) if hasattr(adapter,'prepare_payload') else payload
        request=client.build_request('POST',base+suffix,json={**wire_payload,'stream':True},
            headers={'Authorization':'Bearer '+key} if key else {})
        response=await client.send(request,stream=True)
        if response.status_code in (400,422):
            body=bytearray()
            async for chunk in response.aiter_bytes():
                if len(body)+len(chunk)>65536: break
                body.extend(chunk)
            try: error=json.loads(body).get('error',{})
            except (ValueError,AttributeError): error={}
            if isinstance(error,dict) and error.get('param')=='stream' and error.get('code') in ('unsupported_parameter','unsupported_value'):
                raise StreamUnsupported('stream_option_unsupported')
        adapter._check_response(response)
        if wire=='sse' and 'text/event-stream' not in response.headers.get('content-type',''):
            raise StreamFailure('invalid_content_type')
        assembler=TurnAssembler(wire,native,reasoning,attempt_id)
        async for frame in iter_frames(response.aiter_bytes(),wire):
            for channel,text in assembler.feed(frame):
                await publish(channel,redactors[channel].feed(text))
        assembled=assembler.finish()
        for channel,redactor in redactors.items():
            await publish(channel,redactor.finish(),True)
        return {'choices':[{'finish_reason':assembled.finish_reason,'message':{
            'content':assembled.content,'tool_calls':assembled.tool_calls,
            'reasoning_content':assembled.reasoning}}],'usage':assembled.usage}
    finally:
        for redactor in redactors.values(): redactor.discard()
        try:
            if response is not None: await asyncio.wait_for(response.aclose(),1)
        finally:
            await asyncio.wait_for(client.aclose(),1)
