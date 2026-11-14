"""Explicit synthetic probes. No workspace tools, auto discovery, or retries."""
import asyncio
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from backend.core.capabilities import ModelCapabilities, ProbeEvidence
from backend.core.providers import ProviderProtocolError, ProviderRequestError
from backend.core.router import RateLimitError


class ProbeBudgetExhausted(RuntimeError):
    pass


class RequestBudget:
    def __init__(self,path,limit=20):
        if not 1<=limit<=20:
            raise ValueError('The A2 request limit must be between 1 and 20.')
        self.path = str(path)
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('CREATE TABLE IF NOT EXISTS budget(id INTEGER PRIMARY KEY, used INTEGER, cap INTEGER)')
            db.execute('INSERT OR IGNORE INTO budget VALUES (1,0,?)',(limit,))
            db.execute('UPDATE budget SET cap=MIN(cap,?) WHERE id=1',(limit,))

    @property
    def used(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute('SELECT used FROM budget WHERE id=1').fetchone()[0]

    async def charge(self,model_id):
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('BEGIN IMMEDIATE')
            used,limit = db.execute('SELECT used,cap FROM budget WHERE id=1').fetchone()
            if used>=limit:
                raise ProbeBudgetExhausted('Persistent A2 request budget exhausted; no request sent.')
            db.execute('UPDATE budget SET used=used+1 WHERE id=1')


PROBE_TOOL = {'type':'function','function':{'name':'probe_echo',
    'description':'Echo a synthetic probe token without side effects.',
    'parameters':{'type':'object','properties':{'token':{'type':'string','enum':['probe-a','probe-b']}},
                  'required':['token'],'additionalProperties':False}}}


def validated_calls(data):
    try:
        if data['choices'][0].get('finish_reason') not in ('stop','tool_calls'):
            raise ValueError()
        message = data['choices'][0]['message']
        raw = message.get('tool_calls') or []
        if not isinstance(raw,list) or len(raw)>10:
            raise ValueError()
        calls,ids = [],set()
        for call in raw:
            identifier = call['id']
            args = json.loads(call['function']['arguments'])
            if (not isinstance(identifier,str) or not identifier or len(identifier)>200 or identifier in ids
                    or call.get('type')!='function' or call['function']['name']!='probe_echo'
                    or not isinstance(args,dict) or set(args)!={'token'} or args['token'] not in ('probe-a','probe-b')):
                raise ValueError()
            ids.add(identifier)
            calls.append({'id':identifier,'type':'function','function':{'name':'probe_echo','arguments':json.dumps(args)}})
        return calls,len(raw)
    except (KeyError,TypeError,ValueError,IndexError):
        raise ProviderProtocolError('Malformed synthetic probe tool call; no function executed.') from None


class CapabilityProbe:
    def __init__(self,adapter,registry,budget):
        self.adapter,self.registry,self.budget = adapter,registry,budget

    async def list_models(self):
        return await self.adapter.list_models(self.budget.charge)

    async def probe(self,model_id):
        record = self.registry.get(self.adapter.provider,model_id)
        values = record.model_dump()
        evidence = list(record.probe_evidence)
        starting = self.budget.used
        checked = 'native_tool_calling'
        observed_multiple = record.multiple_tool_calls_observed is True

        def observe(check,outcome,count=None,status=None):
            evidence.append(ProbeEvidence(check=check,outcome=outcome,observed_call_count=count,http_status=status,
                requests_consumed=self.budget.used-starting,tested_at=datetime.now(timezone.utc).isoformat()))

        async def request(messages,tools=True):
            payload = {'model':model_id,'messages':messages}
            if tools:
                payload['tools']=[PROBE_TOOL]
            return await asyncio.wait_for(self.adapter._request(payload,self.budget.charge),60)

        def inspect_calls(data):
            nonlocal observed_multiple
            try:
                raw = data['choices'][0]['message'].get('tool_calls') or []
                count = len(raw) if isinstance(raw,list) else None
            except (KeyError,IndexError,TypeError):
                count = None
            if count is not None:
                observed_multiple = observed_multiple or count>1
                values['multiple_tool_calls_observed']=observed_multiple
            try:
                return validated_calls(data)
            except ProviderProtocolError:
                observe(checked,'error',count)
                raise

        try:
            messages=[{'role':'user','content':'Call probe_echo once with token probe-a. This is a synthetic capability check.'}]
            calls,count = inspect_calls(await request(messages))
            observe(checked,'observed' if calls else 'not_observed',count)
            if calls:
                values['native_tool_calling']='supported'
                checked='tool_roundtrip'
                messages += [{'role':'assistant','content':None,'tool_calls':calls}]
                messages += [{'role':'tool','tool_call_id':call['id'],'content':call['function']['arguments']} for call in calls]
                messages += [{'role':'user','content':'Repeat the token values returned by the tools, as text.'}]
                final = await request(messages)
                if final.get('choices',[{}])[0].get('finish_reason')!='stop':
                    raise ProviderProtocolError('Synthetic tool roundtrip did not complete.')
                content = final.get('choices',[{}])[0].get('message',{}).get('content')
                tokens = [json.loads(call['function']['arguments'])['token'] for call in calls]
                observe(checked,'observed' if isinstance(content,str) and all(token in content for token in tokens) else 'not_observed')
            checked='multiple_tool_calls'
            calls,count = inspect_calls(await request([{'role':'user','content':
                'Call probe_echo twice in one response: first with probe-a, second with probe-b. Synthetic tokens only.'}]))
            valid_multiple = count>1 and {json.loads(call['function']['arguments'])['token'] for call in calls}=={'probe-a','probe-b'}
            observe(checked,'observed' if valid_multiple else 'not_observed',count)
            if valid_multiple:
                values['multiple_tool_calling']='supported'
                values['native_tool_calling']='supported'
            checked='streaming'
            streamed = await asyncio.wait_for(self.adapter.probe_stream(model_id,self.budget.charge),60)
            observe(checked,'observed' if streamed else 'not_observed')
            if streamed:
                values['streaming']='supported'
        except RateLimitError:
            observe(checked,'rate_limited',status=429)
            raise
        except ProviderRequestError as error:
            observe(checked,'error',status=error.status_code)
            raise
        except (ProviderProtocolError,asyncio.TimeoutError):
            if not evidence or evidence[-1].check!=checked or evidence[-1].outcome!='error':
                observe(checked,'error')
            raise
        finally:
            if len(evidence)>len(record.probe_evidence):
                values.update(probe_evidence=evidence,verification_status='probed',
                    evidence_source=(record.evidence_source+'; explicit synthetic capability probe').strip('; ')[:2000])
                self.registry.put(ModelCapabilities.model_validate(values))
        return self.registry.get(self.adapter.provider,model_id)
