"""Explicitly connected loopback MCP, JSON HTTP subset. Never spawns servers.

Each RPC owns its HTTP context in the same task. Logical sessions retain only
protocol identity/catalogue; disconnect cancels and awaits every active RPC.
"""
import asyncio
import hashlib
import ipaddress
import json
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from jsonschema import Draft202012Validator, ValidationError

VERSION = '2025-03-26'
MAX_BYTES = 65_536
MAX_SERVERS = 16


class MCPDisconnected(ValueError):
    pass


def endpoint_url(value):
    try:
        parsed = urlsplit(value)
        address = ipaddress.ip_address(parsed.hostname or '')
        if (parsed.scheme != 'http' or not address.is_loopback or not parsed.port
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or any(ord(c) < 33 or ord(c) > 126 for c in value)):
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError('MCP requires an explicit literal loopback HTTP URL and port, without credentials or query.') from None
    return value.rstrip('/')


def checked_schema(schema):
    """Finite JSON Schema subset; no refs, regex, formats or executable validators."""
    count = 0

    def visit(node, depth=0):
        nonlocal count
        count += 1
        if not isinstance(node, dict) or depth > 12 or count > 512:
            raise ValueError('MCP schema exceeds supported bounds.')
        allowed = {'type', 'properties', 'required', 'additionalProperties', 'items',
                   'enum', 'description', 'title', 'default', 'minimum', 'maximum',
                   'minLength', 'maxLength', 'minItems', 'maxItems'}
        if set(node) - allowed:
            raise ValueError('MCP schema uses unsupported validation keywords.')
        if 'properties' in node:
            if not isinstance(node['properties'], dict):
                raise ValueError('Invalid MCP schema properties.')
            for child in node['properties'].values():
                visit(child, depth + 1)
        if 'items' in node:
            visit(node['items'], depth + 1)
        if isinstance(node.get('additionalProperties'), dict):
            visit(node['additionalProperties'], depth + 1)

    visit(schema)
    if len(json.dumps(schema, allow_nan=False).encode()) > 8192:
        raise ValueError('MCP tool schema exceeds the byte limit.')
    if schema.get('type') != 'object':
        raise ValueError('MCP tool input must be an object schema.')
    try:
        Draft202012Validator.check_schema(schema)
    except Exception:
        raise ValueError('Invalid MCP input schema.') from None
    return hashlib.sha256(json.dumps(schema, sort_keys=True, allow_nan=False).encode()).hexdigest()


class _Session:
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.generation = uuid.uuid4().hex
        self.session_id = None
        self.tools = {}
        self.ready = False
        self.closed = False
        self.active = set()
        self.lock = asyncio.Lock()

    async def request(self, method, params=None, notification=False):
        if self.closed:
            raise MCPDisconnected('MCP session disconnected.')
        task = asyncio.create_task(self._rpc(method, params, notification))
        self.active.add(task)
        try:
            return await asyncio.wait_for(task, 8)
        except asyncio.CancelledError:
            if self.closed:
                raise MCPDisconnected('MCP session disconnected; remote effects may be uncertain.') from None
            raise
        finally:
            self.active.discard(task)

    async def _rpc(self, method, params, notification):
        identity = uuid.uuid4().hex
        body = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            body['params'] = params
        if not notification:
            body['id'] = identity
        headers = {'Accept': 'application/json, text/event-stream', 'Content-Type': 'application/json'}
        if method != 'initialize':
            headers['MCP-Protocol-Version'] = VERSION
        if self.session_id:
            headers['Mcp-Session-Id'] = self.session_id
        payload = json.dumps(body, allow_nan=False).encode()
        if len(payload) > 65_536:
            raise ValueError('MCP request exceeds the byte limit.')
        # No proxies/netrc/ambient auth/cookies, redirects or DNS destination changes.
        async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=5) as client:
            async with client.stream('POST', self.endpoint, headers=headers, content=payload) as response:
                if notification:
                    if response.status_code != 202:
                        raise ValueError('MCP notification was not accepted.')
                    return None
                if response.status_code != 200:
                    raise ValueError('MCP HTTP request failed.')
                if response.headers.get('content-type', '').split(';')[0].strip() != 'application/json':
                    raise ValueError('This MCP client supports JSON HTTP responses; SSE is unavailable.')
                data = bytearray()
                async for chunk in response.aiter_bytes(chunk_size=16_384):
                    data.extend(chunk)
                    if len(data) > MAX_BYTES:
                        raise ValueError('MCP response exceeds the byte limit.')
                try:
                    message = json.loads(data)
                except (ValueError, UnicodeError):
                    raise ValueError('MCP response is invalid JSON.') from None
                if (not isinstance(message, dict) or message.get('jsonrpc') != '2.0'
                        or message.get('id') != identity or 'error' in message
                        or not isinstance(message.get('result'), dict)):
                    raise ValueError('MCP protocol response failed validation.')
                if method == 'initialize':
                    session_id = response.headers.get('Mcp-Session-Id')
                    if session_id is not None and (not 1 <= len(session_id) <= 256
                            or any(ord(c) < 33 or ord(c) > 126 for c in session_id)):
                        raise ValueError('Invalid MCP session identity.')
                    self.session_id = session_id
                return message['result']

    async def close(self):
        self.ready = False
        self.closed = True
        tasks = list(self.active)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


class MCPManager:
    def __init__(self, store):
        self.store = Path(store)
        self.servers = {}
        self.sessions = {}
        if self.store.exists():
            rows = json.loads(self.store.read_text(encoding='utf-8'))
            if not isinstance(rows, list) or len(rows) > MAX_SERVERS:
                raise ValueError('Invalid MCP configuration.')
            for row in rows:
                uuid.UUID(row['id'])
                self.servers[row['id']] = {'id': row['id'], 'name': str(row['name'])[:80],
                                           'endpoint': endpoint_url(row['endpoint'])}

    def _save(self):
        self.store.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.store.with_suffix('.tmp')
        temporary.write_text(json.dumps(list(self.servers.values()), indent=2), encoding='utf-8')
        temporary.replace(self.store)

    def register(self, name, endpoint):
        endpoint = endpoint_url(endpoint)
        if not isinstance(name, str) or not name.strip() or len(name) > 80:
            raise ValueError('MCP server name is required (maximum 80 characters).')
        if len(self.servers) >= MAX_SERVERS:
            raise ValueError('MCP server limit reached.')
        row = {'id': str(uuid.uuid4()), 'name': name.strip(), 'endpoint': endpoint}
        self.servers[row['id']] = row
        self._save()
        return row.copy()

    def list_servers(self):
        return [{**row, 'status': ('connected' if self.sessions[key].ready else 'connecting')
                 if key in self.sessions else 'disconnected'} for key, row in self.servers.items()]

    def catalogue(self, server_id):
        session = self.sessions.get(server_id)
        if not session or not session.ready:
            raise ValueError('MCP server is disconnected; connect explicitly.')
        return {'server_id': server_id, 'endpoint': session.endpoint,
                'generation': session.generation, 'tools': list(session.tools.values())}

    async def _discover(self, session):
        cursor, seen, catalogue = None, set(), {}
        for page in range(8):
            result = await session.request('tools/list', {'cursor': cursor} if cursor else {})
            tools = result.get('tools')
            if not isinstance(tools, list) or len(tools) + len(catalogue) > 100:
                raise ValueError('MCP tool catalogue exceeds supported bounds.')
            for tool in tools:
                name = tool.get('name') if isinstance(tool, dict) else None
                if not isinstance(name, str) or not 1 <= len(name) <= 128 or name in catalogue:
                    raise ValueError('Invalid or duplicate MCP tool name.')
                schema = tool.get('inputSchema')
                digest = checked_schema(schema)
                catalogue[name] = {'name': name, 'description': str(tool.get('description', ''))[:1000],
                                   'inputSchema': schema, 'schema_hash': digest}
            if len(json.dumps(catalogue, allow_nan=False).encode()) > 60_000:
                raise ValueError('MCP catalogue exceeds the byte limit.')
            cursor = result.get('nextCursor')
            if cursor is None:
                return catalogue
            if not isinstance(cursor, str) or not 1 <= len(cursor) <= 1024 or cursor in seen:
                raise ValueError('Invalid MCP catalogue pagination.')
            seen.add(cursor)
        raise ValueError('MCP catalogue page limit exceeded.')

    async def connect(self, server_id):
        if server_id not in self.servers:
            raise ValueError('Unknown MCP server.')
        if server_id in self.sessions:
            raise ValueError('MCP server already connected or connecting; disconnect first.')
        session = _Session(self.servers[server_id]['endpoint'])
        self.sessions[server_id] = session
        try:
            info = await session.request('initialize', {'protocolVersion': VERSION, 'capabilities': {},
                'clientInfo': {'name': 'Private Agent', 'version': '1'}})
            if info.get('protocolVersion') != VERSION or not isinstance(info.get('capabilities', {}).get('tools'), dict):
                raise ValueError('MCP server does not support the required tools protocol.')
            await session.request('notifications/initialized', notification=True)
            session.tools = await self._discover(session)
            if self.sessions.get(server_id) is not session:
                raise ValueError('MCP connection was superseded.')
            session.ready = True
            return self.catalogue(server_id)
        except BaseException:
            if self.sessions.get(server_id) is session:
                self.sessions.pop(server_id)
            await session.close()
            raise

    def validate_call(self, server_id, endpoint, generation, tool, schema_hash, arguments):
        session = self.sessions.get(server_id)
        if not session or not session.ready or session.generation != generation or endpoint != session.endpoint:
            raise ValueError('MCP session/catalogue changed; discover and approve a new action.')
        definition = session.tools.get(tool)
        if not definition or definition['schema_hash'] != schema_hash:
            raise ValueError('MCP tool schema changed or is unavailable.')
        try:
            if len(json.dumps(arguments, allow_nan=False).encode()) > 60_000:
                raise ValueError()
            Draft202012Validator(definition['inputSchema']).validate(arguments)
        except (ValidationError, ValueError, TypeError):
            raise ValueError('MCP arguments failed validation.') from None
        return session

    async def call(self, **arguments):
        session = self.validate_call(**arguments)
        async with session.lock:
            self.validate_call(**arguments)
            fresh = await self._discover(session)
            if fresh != session.tools:
                await self.disconnect(arguments['server_id'])
                raise ValueError('MCP catalogue changed; reconnect and approve a new action.')
            # Recheck after awaited discovery: a concurrent disconnect invalidates authority.
            self.validate_call(**arguments)
            result = await session.request('tools/call', {'name': arguments['tool'], 'arguments': arguments['arguments']})
        if result.get('isError') or not isinstance(result.get('content'), list):
            raise ValueError('MCP tool returned an error or invalid content.')
        return {'server_id': arguments['server_id'], 'endpoint': session.endpoint,
                'tool': arguments['tool'], 'generation': session.generation, 'result': result,
                'untrusted': True, 'verified': True}

    async def disconnect(self, server_id):
        session = self.sessions.pop(server_id, None)
        if session:
            await session.close()

    async def remove(self, server_id):
        if server_id not in self.servers:
            raise ValueError('Unknown MCP server.')
        await self.disconnect(server_id)
        del self.servers[server_id]
        self._save()

    async def shutdown(self):
        for server_id in list(self.sessions):
            await self.disconnect(server_id)
