"""Local Ollama wire adapter using the shared action validator."""
import ipaddress
import json
import uuid
from urllib.parse import urlsplit
from backend.core.providers import OpenAICompatibleAdapter
from backend.core.credentials import load_settings


class OllamaAdapter(OpenAICompatibleAdapter):
    wire='ndjson'
    completion_path='/api/chat'

    def __init__(self,config_loader=load_settings,transport=None):
        super().__init__(config_loader=config_loader,transport=transport,provider='ollama')

    def _connection(self):
        base=self.config_loader().get('settingBaseOllama') or 'http://localhost:11434'
        parsed=urlsplit(base)
        try: local=ipaddress.ip_address(parsed.hostname or '').is_loopback
        except ValueError: local=parsed.hostname=='localhost'
        if not local or parsed.scheme not in ('http','https') or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise PermissionError('Ollama requires an explicit loopback endpoint without credentials.')
        return base.rstrip('/'),None

    def prepare_payload(self, payload):
        """Convert OpenAI-style assistant tool_calls history into Ollama /api/chat shape."""
        converted = dict(payload)
        messages = []
        for message in payload.get('messages') or []:
            item = dict(message)
            if item.get('content') is None:
                item['content'] = ''
            if item.get('tool_calls'):
                calls = []
                for call in item['tool_calls']:
                    copied_call = dict(call)
                    fn = dict(copied_call.get('function') or {})
                    args = fn.get('arguments')
                    if isinstance(args, str):
                        try:
                            parsed = json.loads(args)
                        except ValueError:
                            parsed = None
                        if isinstance(parsed, dict):
                            fn['arguments'] = parsed
                    copied_call['function'] = fn
                    calls.append(copied_call)
                item['tool_calls'] = calls
            messages.append(item)
        converted['messages'] = messages
        return converted

    async def _request(self,payload,before_attempt):
        data=await self._send('POST','/api/chat',{**self.prepare_payload(payload),'stream':False},before_attempt)
        message=data.get('message',{})
        calls=[]
        for index,call in enumerate(message.get('tool_calls') or []):
            function=call['function']
            calls.append({'id':call.get('id') or str(uuid.uuid4())+'-'+str(index),'type':'function',
                'function':{'name':function['name'],'arguments':json.dumps(function['arguments'])}})
        return {'choices':[{'message':{'content':message.get('content'),'tool_calls':calls,
            'reasoning_content':message.get('thinking')},'finish_reason':'tool_calls' if calls else data.get('done_reason','stop')}]}
