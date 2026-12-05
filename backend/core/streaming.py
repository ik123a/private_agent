"""Bounded wire framing and turn assembly, independent of HTTP and execution."""
import json
import re
from dataclasses import dataclass
from typing import Protocol

FRAME_LIMIT=65536
RESPONSE_LIMIT=1048576
ARGUMENT_LIMIT=131072
CALL_LIMIT=32
DELTA_LIMIT=2048


class StreamFailure(ValueError):
    pass


class AttemptObserver(Protocol):
    async def begin(self,model_id: str,streaming: bool) -> str: ...
    async def emit(self,attempt_id: str,kind: str,payload: dict) -> None: ...
    async def abort(self,attempt_id: str,reason: str) -> None: ...


async def iter_frames(chunks,wire):
    line=bytearray()
    fields=[]
    size=0
    async for chunk in chunks:
        for start in range(0,len(chunk),4096):
            for byte in chunk[start:start+4096]:
                if byte!=10:
                    if len(line)+size>=FRAME_LIMIT: raise StreamFailure('frame_limit')
                    line.append(byte)
                    continue
                try: text=bytes(line).rstrip(b'\r').decode('utf-8')
                except UnicodeError: raise StreamFailure('invalid_utf8') from None
                line.clear()
                if wire=='ndjson':
                    if text.strip(): yield text
                elif not text:
                    if fields: yield '\n'.join(fields)
                    fields=[]; size=0
                elif text.startswith('data:'):
                    value=text[5:].removeprefix(' ')
                    size+=len(text.encode())+1
                    if size>FRAME_LIMIT: raise StreamFailure('frame_limit')
                    fields.append(value)
    if line or fields: raise StreamFailure('unterminated_frame')


class FinalStringProjector:
    def __init__(self):
        self.prefix=''
        self.active=False
        self.closed=False
        self.escape=''
        self.high=None

    def feed(self,fragment):
        if self.closed: return ''
        if not self.active:
            self.prefix+=fragment
            match=re.match(r'^\s*\{\s*"final"\s*:\s*"',self.prefix)
            if not match:
                key=re.match(r'^\s*\{\s*"([^"]*)"',self.prefix)
                if len(self.prefix)>128 or key and key[1]!='final': self.closed=True
                return ''
            fragment=self.prefix[match.end():]; self.prefix=''; self.active=True
        out=[]
        for char in fragment:
            if self.escape:
                self.escape+=char
                if self.escape=='\\u' or self.escape.startswith('\\u') and len(self.escape)<6: continue
                try: char=json.loads('"'+self.escape+'"')
                except ValueError: raise StreamFailure('invalid_final_escape') from None
                self.escape=''
            elif char=='\\': self.escape=char; continue
            elif char=='"': self.closed=True; break
            elif ord(char)<32: raise StreamFailure('invalid_final_string')
            code=ord(char)
            if 0xD800<=code<=0xDBFF: self.high=code; continue
            if self.high is not None:
                if not 0xDC00<=code<=0xDFFF: raise StreamFailure('invalid_surrogate')
                char=chr(0x10000+((self.high-0xD800)<<10)+code-0xDC00); self.high=None
            elif 0xDC00<=code<=0xDFFF: raise StreamFailure('invalid_surrogate')
            out.append(char)
        return ''.join(out)


@dataclass
class AssembledTurn:
    content: str
    tool_calls: list
    reasoning: str|None
    finish_reason: str
    usage: dict|None


class TurnAssembler:
    def __init__(self,wire,native,allow_reasoning,attempt_id='probe'):
        self.wire,self.native,self.allow_reasoning=wire,native,allow_reasoning
        self.attempt_id=attempt_id
        self.content=[]; self.reasoning=[]; self.calls={}
        self.size=0; self.args_size=0; self.terminal=None; self.usage=None
        self.projector=FinalStringProjector()

    def feed(self,frame):
        self.size+=len(frame.encode('utf-8'))
        if self.size>RESPONSE_LIMIT: raise StreamFailure('response_limit')
        if frame=='[DONE]':
            if not self.terminal: raise StreamFailure('missing_terminal_reason')
            return []
        try:
            data=json.loads(frame)
            if not isinstance(data,dict) or 'error' in data: raise ValueError()
            if self.wire=='ndjson':
                delta=data.get('message',{})
                finish=data.get('done_reason','stop') if data.get('done') is True else None
                if data.get('done'):
                    self.usage={k:data[k] for k in ('prompt_eval_count','eval_count') if isinstance(data.get(k),int)} or None
                calls=delta.get('tool_calls',[])
            else:
                if isinstance(data.get('usage'),dict): self.usage=data['usage']
                choices=data.get('choices',[])
                if not choices: return []
                if len(choices)!=1 or choices[0].get('index',0)!=0: raise ValueError()
                delta=choices[0].get('delta',{})
                finish=choices[0].get('finish_reason')
                calls=delta.get('tool_calls',[])
            if self.terminal and (delta or finish): raise ValueError()
            if finish:
                if finish not in ('stop','tool_calls'): raise ValueError()
                self.terminal=finish
            events=[]
            for field,channel in (('content','answer'),('thinking' if self.wire=='ndjson' else 'reasoning_content','reasoning')):
                value=delta.get(field)
                if channel=='reasoning' and value is None and self.wire=='sse': value=delta.get('reasoning')
                if value is not None and not isinstance(value,str): raise ValueError()
                if not value: continue
                if channel=='reasoning':
                    if not self.allow_reasoning: continue
                    self.reasoning.append(value)
                else:
                    self.content.append(value)
                    if not self.native: value=self.projector.feed(value)
                if value: events.append((channel,value))
            if not isinstance(calls,list): raise ValueError()
            if calls and not self.native: raise ValueError()
            for slot,call in enumerate(calls):
                if not isinstance(call,dict) or not isinstance(call.get('function'),dict): raise ValueError()
                index=call.get('index')
                if index is None and self.wire=='ndjson':
                    index=call['function'].get('index',slot)
                if type(index)!=int or not 0<=index<CALL_LIMIT: raise ValueError()
                current=self.calls.setdefault(index,{'id':None,'type':'function','function':{'name':'','arguments':''}})
                identifier=call.get('id')
                if self.wire=='ndjson' and not identifier: identifier=self.attempt_id+'-'+str(index)
                if identifier is not None:
                    if not isinstance(identifier,str) or not identifier or len(identifier)>200 or current['id'] not in (None,identifier): raise ValueError()
                    current['id']=identifier
                if call.get('type','function')!='function': raise ValueError()
                function=call['function']
                name=function.get('name')
                if name is not None:
                    if not isinstance(name,str) or not name: raise ValueError()
                    previous=current['function']['name']
                    assembled=previous+name
                    if len(assembled)>256: raise ValueError()
                    current['function']['name']=assembled
                args=function.get('arguments','')
                if self.wire=='ndjson' and isinstance(args,dict): args=json.dumps(args)
                if not isinstance(args,str): raise ValueError()
                self.args_size+=len(args.encode())
                if self.args_size>ARGUMENT_LIMIT: raise ValueError()
                current['function']['arguments']+=args
            return events
        except (KeyError,TypeError,ValueError,IndexError,AttributeError):
            raise StreamFailure('invalid_stream_frame') from None

    def finish(self):
        if not self.terminal: raise StreamFailure('incomplete_stream')
        calls=[self.calls[k] for k in sorted(self.calls)]
        ids=set()
        for call in calls:
            if not call['id'] or not call['function']['name'] or call['id'] in ids: raise StreamFailure('incomplete_tool_call')
            ids.add(call['id'])
            try:
                if not isinstance(json.loads(call['function']['arguments']),dict): raise ValueError()
            except ValueError: raise StreamFailure('invalid_tool_json') from None
        return AssembledTurn(''.join(self.content),calls,''.join(self.reasoning) or None,self.terminal,self.usage)
