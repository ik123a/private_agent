"""Phase 1 tests: contexts, bots CRUD, channels, Chief of Staff delegation, auto-routing, and SSE fan-in."""
from __future__ import annotations

import asyncio
from contextlib import closing
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.core.action_protocol import parse_action
from backend.core.maus_bot import MausBotStore
from backend.core.providers import ProviderTurn
from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry


class Phase1SchemaAndRoutingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-p1-unit-")
        self.root = Path(self.tmp.name)
        self.store = MausBotStore(self.root / "mausbot.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def test_v2_schema_migration_contexts_and_channel_members(self):
        # Touch connection to run schema creation + v2 migration
        contexts = self.store.list_contexts()
        self.assertTrue({"work", "personal"}.issubset({c["id"] for c in contexts}))
        with closing(sqlite3.connect(str(self.root / "mausbot.sqlite3"))) as conn:
            ver = conn.execute("PRAGMA user_version").fetchone()[0]
            self.assertEqual(ver, 2)
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            self.assertTrue({"contexts", "bots", "channels", "channel_members", "channel_messages"}.issubset(tables))

        chief = self.store.get_bot("chief")
        self.assertIsNotNone(chief)
        self.assertEqual(chief["routing_policy"], "local_only")
        self.assertTrue(chief["model_id"].startswith("ollama/"))
        self.assertIn("Chief of Staff", chief["persona_md"])

        custom_ctx = self.store.create_context("Project X")
        ch = self.store.create_channel(
            name="launch-room",
            kind="group",
            context_id=custom_ctx["id"],
            member_bot_ids=["chief", "coder"],
            lead_bot_id="chief",
            responder_rule="lead",
        )
        self.assertEqual(ch["context_id"], custom_ctx["id"])
        self.assertEqual(len(self.store.list_channel_members(ch["id"])), 2)

    def test_decision_model_auto_routing_and_timeout_fallback(self):
        async def fast_decider(prompt: str, model_id: str) -> str:
            return '{"handle":"researcher"}'

        chosen, reason = asyncio.run(
            self.store.decide_channel_responder_async(
                "general", "Can someone inspect this?", decision_caller=fast_decider
            )
        )
        self.assertEqual(chosen[0]["handle"], "researcher")
        self.assertEqual(reason, "decision_model")

        async def slow_decider(prompt: str, model_id: str) -> str:
            await asyncio.sleep(0.8)
            return '{"handle":"coder"}'

        fallback, fb_reason = asyncio.run(
            self.store.decide_channel_responder_async(
                "general",
                "ambiguous ping",
                decision_caller=slow_decider,
                timeout_seconds=0.05,
            )
        )
        self.assertEqual(fallback[0]["handle"], "chief")
        self.assertEqual(fb_reason, "lead_fallback")


class Phase1ApiAndChiefDelegationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-p1-api-")
        self.root = Path(self.tmp.name)
        from backend.api import main as main_mod
        from backend.api import run_routes as run_routes_mod
        from backend.api import team_routes as team_routes_mod
        from backend.core.maus_bot import maus_store

        self.old_maus_path = maus_store._explicit_path
        maus_store._explicit_path = self.root / "mausbot.sqlite3"
        maus_store._initialized.clear()

        self.test_store = RunStore(self.root / "runs.sqlite3")
        async def placeholder_model(*args, **kwargs):
            return '{"final": "unconfigured"}'

        self.test_engine = RunEngine(
            self.test_store,
            ToolRegistry(self.root, hermes_tools_enabled=True),
            placeholder_model,
        )
        self.old_store = team_routes_mod.run_store
        self.old_engine = team_routes_mod.run_engine
        self.old_rr_store = run_routes_mod.store
        self.old_rr_engine = run_routes_mod.engine
        team_routes_mod.run_store = self.test_store
        team_routes_mod.run_engine = self.test_engine
        run_routes_mod.store = self.test_store
        run_routes_mod.engine = self.test_engine

        self.client = TestClient(main_mod.app, base_url="http://127.0.0.1")
        token = os.getenv("PRIVATE_AGENT_API_TOKEN", "integration-test-token")
        self.client.headers.update({"authorization": f"Bearer {token}"})
        self.assertEqual(self.client.post("/api/session").status_code, 200)

    def tearDown(self):
        from backend.api import run_routes as run_routes_mod
        from backend.api import team_routes as team_routes_mod
        from backend.core.maus_bot import maus_store

        maus_store._explicit_path = self.old_maus_path
        maus_store._initialized.clear()
        team_routes_mod.run_store = self.old_store
        team_routes_mod.run_engine = self.old_engine
        run_routes_mod.store = self.old_rr_store
        run_routes_mod.engine = self.old_rr_engine
        self.tmp.cleanup()

    def test_scripted_three_bot_ollama_group_delegation_model_switch_and_sse_fan_in(self):
        # Create a 3-bot Ollama group channel (lead=chief, members=chief, coder, researcher)
        ch_res = self.client.post(
            "/api/channels",
            json={
                "name": "team-sprint",
                "kind": "group",
                "context_id": "work",
                "member_bot_ids": ["chief", "coder", "researcher"],
                "lead_bot_id": "chief",
                "responder_rule": "lead",
            },
        )
        self.assertEqual(ch_res.status_code, 200)
        channel_id = ch_res.json()["channel"]["id"]

        # Switch @coder model mid-conversation and confirm system notice recorded
        sw = self.client.post(
            "/api/bots/coder/model",
            json={"model_id": "ollama/llama3.2", "channel_id": channel_id},
        )
        self.assertEqual(sw.status_code, 200)
        hist0 = self.client.get(f"/api/channels/{channel_id}/messages").json()["messages"]
        self.assertTrue(any(m["author_type"] == "system" and "ollama/llama3.2" in m["body_md"] for m in hist0))

        # Scripted Ollama fake model returning structured JSON finals & streaming token chunks
        async def fake_ollama_model(context_json: str, *, model_id: str, system_instruction: str, routing_policy: str, **kwargs):
            self.assertEqual(routing_policy, "local_only")
            self.assertTrue(model_id.startswith("ollama/"))
            ctx = json.loads(context_json)
            obs = kwargs.get("observer")
            attempt_id = await obs.begin(model_id, True) if obs is not None else f"att-{model_id}"
            if "worker" in ctx:
                role = ctx["worker"]["role"]
                text = f"{role} analyzed the request on {model_id}."
            elif "child_results" in ctx:
                n = ctx["child_results"].get("completed_count", 0)
                text = f"Consolidated answer from {n} teammates."
            else:
                text = "Direct reply."
            if obs is not None:
                await obs.emit(attempt_id, "model_token", {"channel": "answer", "text": text, "provisional": True})
            return ProviderTurn(
                action=parse_action(json.dumps({"final": text})),
                model=model_id,
                attempt_id=attempt_id,
            )

        fake_ollama_model.supports_stream_events = True

        self.test_engine.model = fake_ollama_model
        # Post unaddressed group message -> triggers Chief of Staff durable child delegation
        with patch("backend.api.team_routes.load_settings", return_value={"settingUseDecisionModel": False}):
            msg_res = self.client.post(
                f"/api/channels/{channel_id}/messages",
                json={"body_md": "Plan and verify today's architecture work", "wait": True},
            )
        self.assertEqual(msg_res.status_code, 200)
        data = msg_res.json()
        self.assertEqual(data["route_reason"], "chief_delegation")
        # 1 parent run + 2 teammate child runs
        self.assertEqual(len(data["run_ids"]), 3)
        reply = data["bot_messages"][0]
        self.assertEqual(reply["author_id"], "chief")
        self.assertIn("Consolidated answer from 2 teammates", reply["body_md"])
        self.assertIn("Who did what", reply["body_md"])
        self.assertIn("@coder", reply["body_md"])
        self.assertIn("@researcher", reply["body_md"])

        # @handle mention routes directly to mentioned bot (single durable run)
        mention_res = self.client.post(
            f"/api/channels/{channel_id}/messages",
            json={"body_md": "@coder write the migration check", "wait": True},
        )
        self.assertEqual(mention_res.status_code, 200)
        mdata = mention_res.json()
        self.assertEqual(mdata["route_reason"], "mention")
        self.assertEqual(len(mdata["run_ids"]), 1)
        self.assertEqual(mdata["responders"][0]["handle"], "coder")

        # SSE fan-in replays unique ordered events across all channel runs
        with self.client.stream("GET", f"/api/channels/{channel_id}/stream") as stream_resp:
            self.assertEqual(stream_resp.status_code, 200)
            ids = []
            for raw_line in stream_resp.iter_lines():
                if raw_line.startswith("data: "):
                    ev = json.loads(raw_line[6:])
                    ids.append(ev["id"])
        self.assertGreater(len(ids), 4)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids, sorted(ids))

        # Test bot hide / pin / unread actions
        self.assertEqual(self.client.post("/api/bots/researcher/unread?unread_count=3").json()["bot"]["unread_count"], 3)
        self.assertTrue(self.client.post("/api/bots/researcher/hide?hidden=true").json()["bot"]["hidden"])
        visible_ids = {b["id"] for b in self.client.get("/api/bots").json()["bots"]}
        self.assertNotIn("researcher", visible_ids)
        all_ids = {b["id"] for b in self.client.get("/api/bots?include_hidden=true").json()["bots"]}
        self.assertIn("researcher", all_ids)
