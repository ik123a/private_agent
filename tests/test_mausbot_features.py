"""Backend integration & unit tests for OpenMausBot / MausBot capabilities."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend.core.maus_bot import MausBotStore, scrub_secrets
from backend.core.tool_registry import ToolRegistry


class MausBotUnitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-maus-unit-")
        self.root = Path(self.tmp.name)
        self.store = MausBotStore(self.root / "mausbot.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def test_seed_roster_crud_and_sandbox(self):
        bots = self.store.list_bots()
        slugs = {b["slug"] for b in bots}
        self.assertTrue({"chief", "coder", "researcher"}.issubset(slugs))

        created = self.store.create_bot(
            name="QA Sentinel",
            tagline="Runs verification checks",
            computer_mode="isolated_sandbox",
            access_mode="read_only",
        )
        self.assertEqual(created["slug"], "qa-sentinel")
        sb = self.store.get_bot_workspace_dir(created)
        self.assertTrue(sb.exists())
        self.assertIn("maus_sandboxes", str(sb))

        dup = self.store.duplicate_bot(created["id"])
        self.assertIn("copy", dup["slug"])
        updated = self.store.update_bot(created["id"], {"pinned": True, "memory_notes": "Keep diffs small."})
        self.assertTrue(updated["pinned"])
        self.assertEqual(updated["memory_notes"], "Keep diffs small.")
        self.assertTrue(self.store.delete_bot(dup["id"]))

    def test_channel_auto_routing_and_mentions(self):
        responders, reason = self.store.pick_channel_responders("general", "Please fix the python pytest bug")
        self.assertEqual(responders[0]["slug"], "coder")
        self.assertTrue(reason.startswith("auto_match"))

        responders2, reason2 = self.store.pick_channel_responders("general", "@researcher compare NVIDIA models")
        self.assertEqual(responders2[0]["slug"], "researcher")
        self.assertEqual(reason2, "mention")

    def test_permission_broker_always_allow_and_question(self):
        first = self.store.create_approval(
            bot_id="coder",
            thread_key="bot:coder",
            action_kind="shell",
            title="Run pytest",
            action_signature="shell:pytest -q",
            detail="pytest -q",
        )
        self.assertEqual(first["status"], "pending")
        self.store.decide_approval(first["id"], "always_allow")

        second = self.store.create_approval(
            bot_id="coder",
            thread_key="bot:coder",
            action_kind="shell",
            title="Run pytest again",
            action_signature="shell:pytest -q",
        )
        self.assertEqual(second["status"], "allowed")

        q = self.store.create_approval(
            bot_id="chief",
            thread_key="bot:chief",
            action_kind="question",
            title="Deploy target?",
        )
        ans = self.store.decide_approval(q["id"], "answer", answer="staging")
        self.assertEqual(ans["status"], "answered")
        self.assertEqual(ans["answer"], "staging")

    def test_webhook_secret_hashing_and_playbook_redaction(self):
        trig = self.store.create_trigger(
            name="Deploy Hook",
            kind="webhook",
            bot_id="coder",
            prompt="Inspect deployment",
        )
        secret = trig.get("one_time_secret")
        self.assertTrue(secret and secret.startswith("maus_wh_"))
        fetched = self.store.get_trigger(trig["id"])
        self.assertNotIn("one_time_secret", fetched)
        self.assertIsNone(self.store.verify_webhook(trig["webhook_slug"], "wrong-secret"))
        verified = self.store.verify_webhook(trig["webhook_slug"], secret)
        self.assertIsNotNone(verified)

        raw_md = (
            "---\n"
            "kind: team\n"
            "name: Secret Ops\n"
            "department: Sec\n"
            "bots:\n"
            "  - slug: ops\n"
            "    name: Ops Bot\n"
            "    instructions: Use nvapi-ABCDEFGHIJKLMNOPQRSTUVWXYZ12345 to test\n"
            "routines:\n"
            "  - name: Poll\n"
            "    bot: ops\n"
            "    interval_minutes: 30\n"
            "    prompt: Ping status\n"
            "---\n"
            "# Ops Playbook\n"
        )
        preview = self.store.preview_playbook_markdown(raw_md)
        self.assertGreaterEqual(preview["secrets_redacted"], 1)
        self.assertTrue(preview["routines"][0]["paused"])
        self.assertNotIn("nvapi-ABCDEFGHIJKLMNOPQRSTUVWXYZ12345", preview["bots"][0]["instructions"])

        imported = self.store.import_playbook_markdown(raw_md)
        self.assertEqual(len(imported["created_bots"]), 1)
        self.assertIsNotNone(imported["created_channel"])
        self.assertFalse(imported["created_triggers"][0]["enabled"])

        exported = self.store.export_bot_markdown("coder")
        self.assertIn("botmrr-markdown-v2", exported["markdown"])
        _, left = scrub_secrets(exported["markdown"])
        self.assertEqual(left, 0)

    def test_tool_registry_schema_gate(self):
        legacy = ToolRegistry(self.root)
        self.assertEqual(len(legacy.schemas()), 4)
        hermes = ToolRegistry(self.root, hermes_tools_enabled=True)
        names = {s["name"] for s in hermes.schemas()}
        self.assertTrue({"maus_delegate", "maus_trigger", "maus_ask_user"}.issubset(names))


class MausBotApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pa-maus-api-")
        self.tmp_path = Path(self.tmp.name)
        from backend.api.main import app

        self.client = TestClient(app, base_url="http://127.0.0.1")
        token = os.getenv("PRIVATE_AGENT_API_TOKEN", "integration-test-token")
        self.client.headers.update({"authorization": f"Bearer {token}"})
        res = self.client.post("/api/session")
        self.assertEqual(res.status_code, 200)
        self.old_store_path = None
        from backend.core.maus_bot import maus_store

        self.old_store_path = maus_store._explicit_path
        maus_store._explicit_path = self.tmp_path / "mausbot.sqlite3"
        maus_store._initialized.clear()

    def tearDown(self):
        from backend.core.maus_bot import maus_store

        maus_store._explicit_path = self.old_store_path
        maus_store._initialized.clear()
        self.tmp.cleanup()

    def test_api_routes_channel_send_webhook_and_slash(self):
        st = self.client.get("/api/maus/state")
        self.assertEqual(st.status_code, 200)
        self.assertGreaterEqual(len(st.json()["bots"]), 3)

        fake_orch = unittest.mock.MagicMock()
        fake_orch.process_message = AsyncMock(
            return_value={
                "final_response": "Tests reviewed.",
                "pending_command": {"id": "cmd_test_1", "command": "pytest -q"},
            }
        )
        with patch("backend.api.maus_routes._get_orchestrator", return_value=fake_orch):
            send_res = self.client.post(
                "/api/maus/send",
                json={"target_type": "channel", "target_id": "general", "message": "Fix pytest bug"},
            )
        self.assertEqual(send_res.status_code, 200)
        body = send_res.json()
        self.assertEqual(body["responders"][0]["slug"], "coder")
        self.assertEqual(len(body["created_approvals"]), 1)

        trig_res = self.client.post(
            "/api/maus/triggers",
            json={"name": "CI Hook", "kind": "webhook", "bot_id": "coder", "prompt": "Check CI"},
        )
        self.assertEqual(trig_res.status_code, 200)
        trig = trig_res.json()["trigger"]
        secret = trig["one_time_secret"]

        bad = self.client.post(f"/api/maus/hooks/{trig['webhook_slug']}", json={"ok": False})
        self.assertEqual(bad.status_code, 401)
        good = self.client.post(
            f"/api/maus/hooks/{trig['webhook_slug']}",
            headers={"x-maus-secret": secret},
            json={"event": "push"},
        )
        self.assertEqual(good.status_code, 200)
        self.assertTrue(good.json()["accepted"])

        slash = self.client.post("/api/hermes/slash", json={"command": "/bots"})
        self.assertEqual(slash.status_code, 200)
        self.assertTrue(slash.json()["handled"])

    def test_builtin_bot_uses_nvidia_default_and_keeps_public_approach(self):
        from backend.core.provider_policy import DEFAULT_NVIDIA_CHAT_MODEL

        settings = {"settingRoutingPolicy": "nvidia_only"}
        fake_orch = unittest.mock.MagicMock()
        fake_orch.process_message = AsyncMock(return_value={
            "final_response": "<think>private draft</think>\nThe total is 43.",
            "approach": "Multiply the number of boxes by their size, then add the loose apples.",
        })
        with patch('backend.core.maus_bot.load_settings', return_value=settings), \
             patch('backend.api.maus_routes.load_settings', return_value=settings), \
             patch('backend.api.maus_routes._get_orchestrator', return_value=fake_orch):
            bot = self.client.get('/api/bots/coder').json()['bot']
            self.assertEqual((bot['model_id'], bot['routing_policy']), (DEFAULT_NVIDIA_CHAT_MODEL, 'nvidia_only'))
            result = self.client.post('/api/maus/send', json={
                'target_id': 'coder', 'message': 'Add these counts', 'include_approach': True,
            })
            self.assertEqual(result.status_code, 200)
            self.assertEqual(fake_orch.process_message.await_args.args[1], DEFAULT_NVIDIA_CHAT_MODEL)
            self.assertTrue(fake_orch.process_message.await_args.kwargs['include_approach'])
            saved = self.client.get('/api/maus/threads/bot:coder').json()['messages'][-1]
            self.assertEqual(saved['content'], 'The total is 43.')
            self.assertIn('Multiply', saved['card_payload']['approach'])
            settings['settingRoutingPolicy'] = 'local_only'
            self.assertEqual(self.client.get('/api/bots/coder').json()['bot']['model_id'], 'ollama/qwen2.5:3b')
