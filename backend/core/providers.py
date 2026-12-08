"""Provider-neutral decisions and NVIDIA non-streaming transport."""
import copy
import asyncio
import json
import os
import ipaddress
import math
import time
from email.utils import parsedate_to_datetime
from dataclasses import dataclass, field
from typing import Protocol
from urllib.parse import urlsplit
import httpx
from pydantic import ValidationError

from backend.core.action_protocol import Action, parse_action
from backend.core.capabilities import ModelCapabilities
from backend.core.credentials import load_settings, nvidia_base_url
from backend.core.router import RateLimitError


class ProviderProtocolError(ValueError):
    pass


class ProviderRefusalError(ProviderProtocolError):
    """Cloud moderation or model refusal. Caller reroutes; never fatal."""
    pass


class ProviderRequestError(RuntimeError):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


@dataclass
class AdapterRequest:
    model_id: str
    messages: list[dict]
    tools: list[dict]
    capabilities: ModelCapabilities
    reasoning_effort: str | None = None
    max_output_tokens: int | None = None


@dataclass
class ProviderTurn:
    action: Action | None
    assistant_message: dict | None = None
    tool_call_id: str | None = None
    # Deliberately separate, ephemeral, and never injected into arguments/history.
    reasoning: str | None = field(default=None, repr=False)
    model: str | None = None
    conversation_mode: str = 'json'
    protocol_error: str | None = None
    feedback_messages: list[dict] = field(default_factory=list)
    attempt_id: str | None = None
    usage: dict | None = None


class ProviderAdapter(Protocol):
    async def complete(self, request: AdapterRequest, before_attempt=None, **kwargs) -> ProviderTurn: ...


def validate_tool(action, tools):
    """Use the dispatcher's same Pydantic models, not a second execution path."""
    if not action.tool:
        return
    from backend.core.tool_registry import ToolRegistry
    exposed = {tool['name'] for tool in tools}
    if action.tool not in exposed or action.tool not in ToolRegistry.definitions:
        raise ProviderProtocolError('Tool is unavailable.')
    try:
        ToolRegistry.definitions[action.tool][0].model_validate(action.arguments)
    except (ValidationError, ValueError, TypeError):
        raise ProviderProtocolError('Tool arguments failed schema validation.') from None


class OpenAICompatibleAdapter:
    provider = 'custom'

    def __init__(self, config_loader=load_settings, key_loader=None, transport=None,
                 provider='custom', base_url=None, key_env='CUSTOM_API_KEY', key_setting='settingKeyCustom'):
        self.config_loader, self.key_loader, self.transport = config_loader, key_loader, transport
        self.provider, self.base_url, self.key_env, self.key_setting = provider, base_url, key_env, key_setting
        self.credential_source = 'unknown'

    def _connection(self):
        config = self.config_loader()
        base = self.base_url or config.get('settingBaseCustom', '')
        parsed = urlsplit(base)
        try:
            loopback = ipaddress.ip_address(parsed.hostname or '').is_loopback
        except ValueError:
            loopback = parsed.hostname == 'localhost'
        if (not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment
                or not (parsed.scheme == 'https' or (parsed.scheme == 'http' and loopback))):
            raise PermissionError('Custom endpoint requires HTTPS, or explicit loopback HTTP, without URL credentials.')
        environment_key = os.getenv(self.key_env)
        key = self.key_loader() if self.key_loader else environment_key or config.get(self.key_setting)
        self.credential_source = 'injected' if self.key_loader else 'environment' if environment_key else 'protected_settings' if key else 'none'
        trusted = config.get('settingTrustedCustomEndpoints', [])
        if key and not self.base_url and (not isinstance(trusted,list) or base.rstrip('/') not in trusted):
            raise PermissionError('Custom credential destination requires explicit trust.')
        return base.rstrip('/'), key

    async def _request(self, payload, before_attempt):
        return await self._send('POST', '/chat/completions', payload, before_attempt)

    async def _send(self, method, suffix, payload=None, before_attempt=None):
        if before_attempt:
            await before_attempt(self.provider + '/' + (payload or {}).get('model', 'model-listing'))
        base, key = self._connection()
        headers = {'Authorization':'Bearer ' + key} if key else {}
        try:
            async with httpx.AsyncClient(transport=self.transport, follow_redirects=False, trust_env=False) as client:
                response = await client.request(method, base + suffix, headers=headers, json=payload, timeout=60)
            self._check_response(response)
            return response.json()
        except (httpx.HTTPError, ValueError):
            raise ProviderRequestError('Provider request failed; no response body retained.') from None

    def _check_response(self, response):
        if response.status_code == 429:
            raw_delay = response.headers.get('Retry-After', '')
            try:
                delay = float(raw_delay)
            except ValueError:
                try:
                    delay = parsedate_to_datetime(raw_delay).timestamp() - time.time()
                except (ValueError, TypeError, OverflowError):
                    delay = 1.0
            delay = max(1.0, delay) if math.isfinite(delay) else 1.0
            raise RateLimitError('Provider rate limited; no fallback request sent.', delay)
        if response.status_code != 200:
            raise ProviderRequestError('Provider request failed; no response body retained.', response.status_code)

    async def list_models(self, before_attempt=None):
        data = await self._send('GET','/models',before_attempt=before_attempt)
        try:
            ids = [item['id'] for item in data['data']]
            if any(not isinstance(name,str) or not name or len(name)>200 for name in ids):
                raise ValueError()
            return list(dict.fromkeys(ids))
        except (KeyError,TypeError,ValueError):
            raise ProviderProtocolError('Invalid model listing.') from None

    async def probe_stream(self, model_id, before_attempt=None):
        """Explicit synthetic capability check, not a runtime streaming channel."""
        if before_attempt:
            await before_attempt(self.provider + '/' + model_id)
        base,key = self._connection()
        headers = {'Authorization':'Bearer ' + key} if key else {}
        size, text_seen, complete = 0, False, False
        try:
            async with httpx.AsyncClient(transport=self.transport,follow_redirects=False,trust_env=False) as client:
                async with client.stream('POST',base+'/chat/completions',headers=headers,
                    json={'model':model_id,'messages':[{'role':'user','content':'Reply with probe-stream.'}],'stream':True},timeout=30) as response:
                    self._check_response(response)
                    if 'text/event-stream' not in response.headers.get('content-type',''):
                        return False
                    async for line in response.aiter_lines():
                        size += len(line)
                        if size > 65536:
                            raise ProviderProtocolError('Probe stream exceeds its evidence limit.')
                        if not line.startswith('data:'):
                            continue
                        data = line[5:].strip()
                        if data == '[DONE]':
                            complete = True
                            break
                        chunk = json.loads(data)
                        for choice in chunk.get('choices',[]):
                            if choice.get('finish_reason') not in (None,'stop'):
                                return False
                            text_seen = text_seen or bool(choice.get('delta',{}).get('content'))
                            complete = complete or choice.get('finish_reason') == 'stop'
            return bool(text_seen and complete)
        except (httpx.HTTPError,ValueError,TypeError):
            raise ProviderRequestError('Streaming probe failed; no response body retained.') from None

    async def complete(self, request, before_attempt=None, *, observer=None, streaming=False, allow_reasoning=False):
        if observer is None:
            return await self._complete(request,before_attempt)
        from backend.core.stream_transport import read_stream, StreamUnsupported
        from backend.core.streaming import StreamFailure
        from backend.core.stream_redaction import RedactionPolicy, load_redaction_policy
        attempt_id=None
        mode=bool(streaming and request.capabilities.streaming=='supported'
            and request.capabilities.verification_status!='unverified')
        reasoning=bool(allow_reasoning and request.capabilities.provider_reasoning=='supported'
            and request.capabilities.reasoning_display_allowed)
        stream_requested=mode
        data={}

        async def acquire(payload,hook):
            nonlocal attempt_id,mode,data
            if attempt_id is not None:
                await observer.abort(attempt_id,'validation_failed')
            for fallback in range(2):
                if hook: await hook(self.provider+'/'+request.model_id)
                attempt_id=await observer.begin(self.provider+'/'+request.model_id,mode)
                try:
                    data=await read_stream(self,payload,observer,attempt_id,request.capabilities.supports_native_tools(),reasoning) if mode else await self._request(payload,None)
                    return data
                except StreamUnsupported:
                    await observer.abort(attempt_id,'stream_option_unsupported')
                    if fallback or not mode: raise
                    mode=False
        try:
            turn=await self._complete(request,before_attempt,request_fn=acquire)
            key=self._connection()[1]
            policy=load_redaction_policy()
            policy=RedactionPolicy(policy.secrets+((key,) if key else ()))
            if turn.action and turn.action.tool and policy.contains_secret(turn.action.arguments):
                raise ProviderProtocolError('Credential-bearing action rejected.')
            if turn.action and turn.action.final is not None: turn.action.final=policy.text(turn.action.final)
            if turn.assistant_message: turn.assistant_message=policy.project(turn.assistant_message)
            turn.feedback_messages=policy.project(turn.feedback_messages)
            turn.reasoning=policy.text(turn.reasoning) if reasoning and turn.reasoning else None
            turn.attempt_id=attempt_id
            usage=data.get('usage')
            keys=('prompt_tokens','completion_tokens','total_tokens','input_tokens','output_tokens','prompt_eval_count','eval_count')
            turn.usage={k:usage[k] for k in keys if type(usage.get(k)) is int and 0<=usage[k]<2**64} if isinstance(usage,dict) else None
            return turn
        except asyncio.CancelledError:
            if attempt_id is not None: await observer.abort(attempt_id,'interrupted')
            raise
        except (StreamFailure,httpx.HTTPError):
            if attempt_id is not None: await observer.abort(attempt_id,'stream_failed')
            raise ProviderProtocolError('Provider stream failed; no tool executed.') from None
        except ProviderRequestError as error:
            if attempt_id is not None: await observer.abort(attempt_id,'request_failed')
            error.streaming_attempt=stream_requested
            raise
        except BaseException:
            if attempt_id is not None: await observer.abort(attempt_id,'request_failed')
            raise

    async def _complete(self, request, before_attempt=None, request_fn=None):
        if request.capabilities.provider != self.provider or request.capabilities.model_id != request.model_id:
            raise ProviderProtocolError('Capability record does not match provider and model.')
        native = request.capabilities.supports_native_tools()
        messages = copy.deepcopy(request.messages)
        if not native:
            if request.tools:
                contract = (
                    'Return exactly one JSON object: {"tool":"name","arguments":{...}} or {"final":"answer"}. '
                    'Only these tools exist: ' + json.dumps(request.tools))
            else:
                contract = (
                    'Return exactly one JSON object with a string field named "final". '
                    'Put the entire answer, including any requested code, inside that string. '
                    'Example: {"final":"Your answer here"}')
            if messages and messages[0].get('role') == 'system':
                messages[0]['content'] = contract + '\n' + messages[0]['content']
            else:
                messages.insert(0, {'role':'system', 'content':contract})
        repairs = 0
        while True:
            payload = {'model':request.model_id, 'messages':messages}
            if request.reasoning_effort is not None:
                payload['reasoning_effort'] = request.reasoning_effort
            if request.max_output_tokens is not None:
                payload['max_tokens'] = request.max_output_tokens
            if (self.provider == 'custom' and not native
                    and request.capabilities.structured_output == 'supported'
                    and request.capabilities.verification_status != 'unverified'):
                payload['response_format'] = {'type': 'json_object'}
            if native and request.tools:
                payload['tools'] = [{'type':'function', 'function':{
                    'name':t['name'], 'description':t['description'], 'parameters':t['input_schema']}}
                    for t in request.tools]
            data = await (request_fn or self._request)(payload, before_attempt)
            try:
                choice = data['choices'][0]
                message = choice['message']
                if choice.get('finish_reason') == 'content_filter':
                    # A cloud moderation trip is a routing signal, not a hard failure:
                    # the caller retries on a local abliterated model instead.
                    raise ProviderRefusalError('Provider moderation blocked the response.')
                if choice.get('finish_reason') == 'length':
                    raise ProviderProtocolError('Provider response is incomplete or truncated.')
                content = message.get('content')
                reasoning = message.get('reasoning_content') or message.get('reasoning')
                if reasoning is not None and not isinstance(reasoning, str):
                    reasoning = None
                calls = message.get('tool_calls')
                if calls:
                    if native and isinstance(calls,list) and len(calls)>1:
                        normalized, ids = [], set()
                        for call in calls:
                            call_id = call.get('id')
                            function = call.get('function',{})
                            if (call.get('type')!='function' or not isinstance(call_id,str) or not call_id
                                    or len(call_id)>200 or call_id in ids or not isinstance(function.get('name'),str)):
                                raise ProviderProtocolError('Malformed multi-call response; no calls executed.')
                            ids.add(call_id)
                            normalized.append({'id':call_id,'type':'function','function':{
                                'name':function['name'],'arguments':function.get('arguments','{}')}})
                        feedback = [{'role':'assistant','content':None,'tool_calls':normalized}]
                        feedback += [{'role':'tool','tool_call_id':call['id'],'content':json.dumps({
                            'error':'MULTIPLE_TOOL_CALLS_NOT_SUPPORTED','received_count':len(calls),
                            'message':'No calls executed. Submit exactly one tool call per turn.'})} for call in normalized]
                        return ProviderTurn(None, model=self.provider+'/'+request.model_id,conversation_mode='native',
                            protocol_error='MULTIPLE_TOOL_CALLS_NOT_SUPPORTED',feedback_messages=feedback)
                    if not native or not isinstance(calls, list) or len(calls) != 1:
                        raise ProviderProtocolError('Exactly one verified native tool call is supported per turn.')
                    call = calls[0]
                    if call.get('type') != 'function' or not isinstance(call.get('id'), str) or not call['id']:
                        raise ProviderProtocolError('Native call requires its original ID.')
                    function = call['function']
                    arguments = json.loads(function['arguments'])
                    if not isinstance(arguments, dict):
                        raise ProviderProtocolError('Tool arguments must be an object.')
                    action = Action(tool=function['name'], arguments=arguments)
                    validate_tool(action, request.tools)
                    assistant = {'role':'assistant', 'content':content if isinstance(content, str) else None,
                                 'tool_calls':[{'id':call['id'], 'type':'function', 'function':{
                                     'name':action.tool, 'arguments':json.dumps(action.arguments)}}]}
                    return ProviderTurn(action, assistant, call['id'], reasoning,
                                        self.provider + '/' + request.model_id, 'native')
                if not isinstance(content, str) or not content.strip():
                    raise ProviderProtocolError('Provider returned neither an action nor an answer.')
                action = Action(final=content) if native else parse_action(content)
                validate_tool(action, request.tools)
                return ProviderTurn(action, reasoning=reasoning, model=self.provider + '/' + request.model_id,
                                    conversation_mode='native' if native else 'json')
            except (KeyError, IndexError, TypeError, ValueError):
                if native or repairs:
                    raise ProviderProtocolError('Provider action failed validation; no tool executed.') from None
                repairs += 1
                # No raw malformed content/reasoning is echoed into repair prompts.
                feedback = 'The response did not match the action schema. ' + contract
                if messages and messages[-1].get('role') == 'user':
                    messages[-1]['content'] += '\n\nValidation feedback: ' + feedback
                else:
                    messages.append({'role':'user', 'content':feedback})


class NvidiaAdapter(OpenAICompatibleAdapter):
    provider = 'nvidia'

    def __init__(self,config_loader=load_settings,key_loader=None,transport=None):
        super().__init__(config_loader,key_loader,transport,provider='nvidia',key_env='NVIDIA_API_KEY',key_setting='settingKeyNvidia')

    def _connection(self):
        config = self.config_loader()
        environment_key = os.getenv('NVIDIA_API_KEY')
        key = self.key_loader() if self.key_loader else environment_key or config.get('settingKeyNvidia')
        self.credential_source = 'injected' if self.key_loader else 'environment' if environment_key else 'protected_settings' if key else 'none'
        if not key:
            raise ProviderRequestError('NVIDIA credentials are not configured.')
        return nvidia_base_url(config), key
