"""Phase 4 tests: Slack/Discord gateways, DPAPI connectors, stdio MCP control plane, CLI & Computer UI."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.core.connectors import list_connectors
from backend.core.maus_bot import MausBotStore
from backend.core.mcp_stdio import handle_rpc_request
from backend.core.providers import ProviderTurn
from backend.core.action_protocol import parse_action
from backend.core.rea_tools import ReaStore
from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry
from backend.scheduler.cron_service import AutomationService
from scripts import cli as pa_cli


class Phase4GatewayConnectorMcpCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-p4-", ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)
        from backend.api import main as main_mod
        from backend.api import run_routes as rr_mod
        from backend.api import team_routes as tr_mod
        from backend.core.maus_bot import maus_store

        self.maus_store = maus_store
        self.old_maus_path = maus_store._explicit_path
        maus_store._explicit_path = self.root / "mausbot.sqlite3"
        maus_store._initialized.clear()

        self.test_store = RunStore(self.root / "runs.sqlite3")

        async def fake_model(context_json: str, *, model_id: str, **kwargs):
            return ProviderTurn(action=parse_action(json.dumps({"final": f"Replied from {model_id}"})), model=model_id)

        self.test_engine = RunEngine(self.test_store, ToolRegistry(self.root, hermes_tools_enabled=True), fake_model)
        self.old_tr_store, self.old_tr_engine = tr_mod.run_store, tr_mod.run_engine
        self.old_rr_store, self.old_rr_engine = rr_mod.store, rr_mod.engine
        tr_mod.run_store, tr_mod.run_engine = self.test_store, self.test_engine
        rr_mod.store, rr_mod.engine = self.test_store, self.test_engine
        self.tr_mod, self.rr_mod = tr_mod, rr_mod

        self.client = TestClient(main_mod.app, base_url="http://127.0.0.1")
        token = os.getenv("PRIVATE_AGENT_API_TOKEN", "integration-test-token")
        self.client.headers.update({"authorization": f"Bearer {token}"})
        self.assertEqual(self.client.post("/api/session").status_code, 200)

    def tearDown(self):
        self.maus_store._explicit_path = self.old_maus_path
        self.maus_store._initialized.clear()
        self.tr_mod.run_store, self.tr_mod.run_engine = self.old_tr_store, self.old_tr_engine
        self.rr_mod.store, self.rr_mod.engine = self.old_rr_store, self.old_rr_engine
        self.tmp.cleanup()

    def test_slack_and_discord_webhooks_verify_secrets_and_bridge_to_channel(self):
        # Slack URL challenge
        ch = self.client.post("/webhook/slack", json={"type": "url_verification", "challenge": "abc-123"})
        self.assertEqual(ch.status_code, 200)
        self.assertEqual(ch.json()["challenge"], "abc-123")

        # Unconfigured fails closed with 501
        self.assertEqual(self.client.post("/webhook/slack", json={"event": {"text": "hi"}}).status_code, 501)
        self.assertEqual(self.client.post("/webhook/discord", json={"content": "hi"}).status_code, 501)

        # Signed Slack event forwards into channel_messages + durable run
        secret = "slack-test-signing-secret"
        payload = json.dumps({"event": {"text": "@coder check build"}, "wait": True}).encode("utf-8")
        ts = str(int(time.time()))
        sig = "v0=" + hmac.new(secret.encode("utf-8"), f"v0:{ts}:".encode("utf-8") + payload, hashlib.sha256).hexdigest()

        with patch("backend.gateway.slack_connector.load_settings", return_value={"slackSigningSecret": secret}):
            bad = self.client.post("/webhook/slack", content=payload, headers={"x-slack-request-timestamp": ts, "x-slack-signature": "v0=wrong"})
            self.assertEqual(bad.status_code, 401)
            ok = self.client.post("/webhook/slack", content=payload, headers={"x-slack-request-timestamp": ts, "x-slack-signature": sig})
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(ok.json()["channel_id"], "general")
            self.assertEqual(len(ok.json()["run_ids"]), 1)

        # Authenticated Discord event
        with patch("backend.gateway.discord_connector.load_settings", return_value={"discordBotToken": "disc-secret"}):
            self.assertEqual(self.client.post("/webhook/discord", json={"content": "hi"}, headers={"x-discord-secret": "bad"}).status_code, 401)
            ping = self.client.post("/webhook/discord", json={"type": 1}, headers={"x-discord-secret": "disc-secret"})
            self.assertEqual(ping.json(), {"type": 1})
            ok_d = self.client.post("/webhook/discord", json={"content": "@researcher summarize"}, headers={"x-discord-secret": "disc-secret"})
            self.assertEqual(ok_d.status_code, 200)
            self.assertEqual(len(ok_d.json()["run_ids"]), 1)

    def test_connectors_api_never_returns_secrets(self):
        with patch("backend.core.connectors.load_settings", return_value={"githubToken": "ghp_super_secret"}):
            res = self.client.get("/api/connectors")
        self.assertEqual(res.status_code, 200)
        body_text = json.dumps(res.json())
        self.assertNotIn("ghp_super_secret", body_text)
        gh = next(c for c in res.json()["connectors"] if c["id"] == "github")
        self.assertTrue(gh["configured"])

    def test_stdio_mcp_control_plane_and_headless_cli(self):
        maus = MausBotStore(self.root / "mcp_maus.sqlite3")
        rea = ReaStore(self.root / "mcp_rea.sqlite3")
        runs = RunStore(self.root / "mcp_runs.sqlite3")
        autos = AutomationService(self.root / "mcp_runs.sqlite3")

        init = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["serverInfo"]["name"], "private-agent-stdio-mcp")
        tools = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {t["name"] for t in tools["result"]["tools"]}
        self.assertTrue({"list_bots", "list_channels", "rea_inspect_binary", "create_run"}.issubset(names))

        bots_call = handle_rpc_request(
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_bots", "arguments": {}}},
            maus=maus, rea=rea, runs=runs, autos=autos, ws_root=self.root,
        )
        self.assertIn("chief", bots_call["result"]["content"][0]["text"])

        esc_call = handle_rpc_request(
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "rea_inspect_binary", "arguments": {"path": "../outside.exe"}}},
            maus=maus, rea=rea, runs=runs, autos=autos, ws_root=self.root,
        )
        self.assertIn("error", esc_call)

        run_call = handle_rpc_request(
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "create_run", "arguments": {"goal": "Check repo"}}},
            maus=maus, rea=rea, runs=runs, autos=autos, ws_root=self.root,
        )
        self.assertIn("QUEUED", run_call["result"]["content"][0]["text"])

        # CLI offline --direct check
        rc = pa_cli.main(["--direct", "--json", "automations", "parse", "--sentence", "Every weekday at 9am review diffs"])
        self.assertEqual(rc, 0)
