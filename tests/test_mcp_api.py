import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api.security import LocalSecurityMiddleware
from backend.core.mcp_client import MCPManager
from backend.api.mcp_routes import build_mcp_router


class MCPAPITests(unittest.TestCase):
    def test_registered_disconnected_explicit_connect_and_auth(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = MCPManager(Path(tmp) / 'mcp.json')
            app = FastAPI()
            app.add_middleware(LocalSecurityMiddleware, allowed_hosts={'testserver'}, token='test-token')
            app.include_router(build_mcp_router(manager))
            with TestClient(app, client=('127.0.0.1', 50000)) as client:
                self.assertEqual(client.get('/api/mcp/servers').status_code, 401)
                client.headers['Authorization'] = 'Bearer test-token'
                self.assertEqual(client.post('/api/mcp/servers', json={
                    'name': 'Bad', 'endpoint': 'http://example.org/mcp'}).status_code, 400)
                response = client.post('/api/mcp/servers', json={
                    'name': 'Fixture', 'endpoint': 'http://127.0.0.1:43210/mcp'})
                self.assertEqual(response.status_code, 200)
                server_id = response.json()['server']['id']
                self.assertEqual(client.get('/api/mcp/servers').json()['servers'][0]['status'], 'disconnected')
                with patch.object(manager, 'connect', new_callable=AsyncMock, return_value={'tools': []}) as connect:
                    self.assertEqual(client.post(f'/api/mcp/servers/{server_id}/connect').status_code, 200)
                    connect.assert_awaited_once_with(server_id)
                self.assertEqual(client.post('/api/mcp/call', json={}).status_code, 404)
                self.assertEqual(client.post(f'/api/mcp/servers/{server_id}/connect',
                    headers={'origin': 'https://evil.example'}).status_code, 403)
                self.assertEqual(client.delete(f'/api/mcp/servers/{server_id}').status_code, 200)
