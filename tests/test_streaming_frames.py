import json
import unittest
from backend.core.streaming import iter_frames, TurnAssembler, StreamFailure


class FrameTests(unittest.IsolatedAsyncioTestCase):
    async def test_split_sse_utf8_and_crlf(self):
        async def chunks():
            for byte in ': comment\r\ndata: {"x":"\u00e9"}\r\n\r\n'.encode(): yield bytes([byte])
        self.assertEqual([f async for f in iter_frames(chunks(),'sse')],['{"x":"\u00e9"}'])

    async def test_unterminated_oversize_fails(self):
        async def chunks(): yield b'x'*65537
        with self.assertRaises(StreamFailure):
            [f async for f in iter_frames(chunks(),'ndjson')]

    def test_tool_assembly_and_terminal(self):
        a=TurnAssembler('sse',True,False)
        for index,args in enumerate(['{"path":','"a"}']):
            a.feed(json.dumps({'choices':[{'index':0,'delta':{'tool_calls':[{'index':0,'id':'call',
                'type':'function','function':{**({'name':'read_file'} if index==0 else {}),'arguments':args}}]}}]}))
        with self.assertRaises(StreamFailure): a.finish()
        a.feed('{"choices":[{"index":0,"delta":{},"finish_reason":"tool_calls"}]}')
        self.assertEqual(a.finish().tool_calls[0]['function']['arguments'],'{"path":"a"}')

    def test_json_final_only_and_reasoning(self):
        a=TurnAssembler('sse',False,False)
        events=[]
        for content in ['{"final":"hello ', 'world"}']:
            events+=a.feed(json.dumps({'choices':[{'delta':{'content':content,'reasoning_content':'private'}}]}))
        self.assertEqual(''.join(s for k,s in events if k=='answer'),'hello world')
        self.assertFalse(any(k=='reasoning' for k,s in events))
        a=TurnAssembler('sse',False,False)
        self.assertEqual(a.feed(json.dumps({'choices':[{'delta':{'content':'{"tool":"read_file","arguments":{"path":"a"}}'}}]})),[])

    def test_partial_function_name_is_assembled(self):
        a=TurnAssembler('sse',True,False)
        for name,args in [('read_','{"path":'),('file','"a"}')]:
            a.feed(json.dumps({'choices':[{'delta':{'tool_calls':[{'index':0,'id':'original','function':{'name':name,'arguments':args}}]}}]}))
        a.feed('{"choices":[{"delta":{},"finish_reason":"tool_calls"}]}')
        self.assertEqual(a.finish().tool_calls[0]['function']['name'],'read_file')

    def test_identical_name_fragments_are_not_deduplicated(self):
        a=TurnAssembler('sse',True,False)
        for part in ('foo','foo'):
            a.feed(json.dumps({'choices':[{'delta':{'tool_calls':[{'index':0,'id':'original','function':{'name':part,'arguments':''}}]}}]}))
        self.assertEqual(a.calls[0]['function']['name'],'foofoo')

    def test_bounds_malformed_and_completion_reasons(self):
        for frame in ['{}x','[]','{"error":"bad"}','{"choices":[{"delta":{},"finish_reason":"length"}]}','[DONE]']:
            with self.assertRaises(StreamFailure): TurnAssembler('sse',True,False).feed(frame)
        for index in [-1,32,True]:
            frame=json.dumps({'choices':[{'delta':{'tool_calls':[{'index':index,'function':{}}]}}]})
            with self.assertRaises(StreamFailure): TurnAssembler('sse',True,False).feed(frame)
        a=TurnAssembler('sse',True,False)
        with self.assertRaises(StreamFailure):
            a.feed(json.dumps({'choices':[{'delta':{'tool_calls':[{'index':0,'function':{'arguments':'a'*131073}}]}}]}))
        a=TurnAssembler('sse',True,False); a.size=1048576
        with self.assertRaises(StreamFailure): a.feed('{}')

    def test_escaped_final_string_boundaries(self):
        text=json.dumps({'final':'line\nquote" rocket \U0001f680'})
        a=TurnAssembler('sse',False,False); published=[]
        for char in text:
            published+=a.feed(json.dumps({'choices':[{'delta':{'content':char}}]}))
        self.assertEqual(''.join(value for channel,value in published),'line\nquote" rocket \U0001f680')
