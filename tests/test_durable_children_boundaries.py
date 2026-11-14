"""Adversarial boundary and gap reproduction tests for M2 durable child delegation.

Tests budget accounting with used calls, restart idempotency, cancellation
races/orphans, missing/inconsistent relationships, comprehensive tool blocking
(JSON, native, batch), and goal acceptance truthfulness.
"""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from backend.core.action_protocol import Action
from backend.core.providers import ProviderTurn
from backend.core.runs import RunEngine, RunStore
from backend.core.stream_redaction import RedactionPolicy
from backend.core.tool_registry import ToolRegistry


def new_store(path):
    return RunStore(path, policy_loader=RedactionPolicy, artifacts_enabled=False,
                    conversation_loader=lambda: [])


def paused_parent(store, *, goal='parent fixture goal', **kwargs):
    run = store.create(goal, 'ollama/fixture', **kwargs)
    store.update(run['id'], state='PAUSED')
    return store.get(run['id'])


def delegate(store, parent, *, key='task-1', role='reporter',
             goal='child fixture goal', **kwargs):
    return store.create_child(parent['id'], key=key, role=role, goal=goal, **kwargs)


class DurableChildBoundariesStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = new_store(self.root / 'runs.sqlite3')

    def test_budget_reservation_accounts_for_calls_already_used(self):
        """Parent with max_model_calls=4, model_calls=2 leaves 2 unused calls.
        Reserving 2 child calls must fail because it leaves 0 unused parent calls.
        Reserving 1 child call must succeed because it leaves 1 unused parent call."""
        parent = paused_parent(self.store, max_model_calls=4)
        parent = self.store.update(parent['id'], model_calls=2)
        before = self.store.get(parent['id'])

        # Attempt to reserve 2 calls: 4 - 2 (used) - 2 (child) = 0 remaining (< 1)
        with self.assertRaises(ValueError):
            delegate(self.store, parent, key='child-too-many', max_model_calls=2)

        after_failed = self.store.get(parent['id'])
        self.assertEqual(after_failed, before)
        self.assertEqual(len(after_failed.get('child_ids', [])), 0)

        # Attempt to reserve 1 call: 4 - 2 (used) - 1 (child) = 1 remaining (>= 1)
        child, created = delegate(self.store, parent, key='child-ok', max_model_calls=1)
        self.assertTrue(created)
        self.assertEqual(child['max_model_calls'], 1)
        after_success = self.store.get(parent['id'])
        self.assertEqual(after_success['max_model_calls'], 3)
        self.assertEqual(after_success['model_calls'], 2)
        self.assertEqual(after_success['delegated_model_calls_reserved'], 1)
        self.assertEqual(after_success['child_ids'], [child['id']])

    def test_identical_retries_after_restart_do_not_reserve_again(self):
        """Identical child retry after store restart reuses existing child without
        additional budget deductions or state mutation."""
        parent = paused_parent(self.store, max_model_calls=6)
        child, created = delegate(self.store, parent, key='durable-task', max_model_calls=2)
        self.assertTrue(created)

        # Restart store
        reopened = new_store(self.store.path)
        reopened.recover_interrupted()
        before_parent = reopened.get(parent['id'])
        before_child = reopened.get(child['id'])

        # Identical retry on reopened store
        retry_child, retry_created = delegate(reopened, before_parent, key='durable-task',
                                              max_model_calls=2)
        self.assertFalse(retry_created)
        self.assertEqual(retry_child['id'], child['id'])
        after_parent = reopened.get(parent['id'])
        after_child = reopened.get(child['id'])

        self.assertEqual(after_parent, before_parent)
        self.assertEqual(after_child, before_child)
        self.assertEqual(after_parent['max_model_calls'], 4)
        self.assertEqual(after_parent['delegated_model_calls_reserved'], 2)
        self.assertEqual(len(reopened.list()), 2)


class DurableChildBoundariesEngineTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = new_store(self.root / 'runs.sqlite3')
        self.registry = ToolRegistry(self.root)

    async def test_parent_cancelled_prevents_child_start_and_cancelled_child_cannot_restart(self):
        """If parent is already CANCELLED, starting a child must fail safely.
        A CANCELLED child cannot be restarted or resumed."""
        parent = paused_parent(self.store)
        child, _ = delegate(self.store, parent, key='c-cancel')
        engine = RunEngine(self.store, self.registry, AsyncMock())

        try:
            # Stop parent with CANCELLED
            await engine.stop(parent['id'], 'CANCELLED')
            self.assertEqual(self.store.get(parent['id'])['state'], 'CANCELLED')
            self.assertEqual(self.store.get(child['id'])['state'], 'CANCELLED')

            # Attempting to start the child must raise ValueError
            with self.assertRaises(ValueError):
                await engine.start(child['id'])

            # Attempting an illegal transition on the cancelled child must fail
            with self.assertRaises(ValueError):
                self.store.update(child['id'], state='PAUSED')
            with self.assertRaises(ValueError):
                self.store.update(child['id'], state='QUEUED')
        finally:
            await engine.shutdown()

    async def test_missing_and_inconsistent_child_relationships_fail_safely(self):
        """Missing or inconsistent parent/child relationships must be rejected
        rather than allowing parent execution to resume blindly."""
        parent = paused_parent(self.store)
        # Corrupt parent's child_ids with a non-existent child ID
        self.store.update(parent['id'], child_ids=['nonexistent-child-id'])
        engine = RunEngine(self.store, self.registry, AsyncMock())

        try:
            # Parent cannot start when referenced child is missing
            with self.assertRaises(ValueError):
                await engine.start(parent['id'])

            # Child with missing parent cannot start
            orphan = self.store.create('orphan goal', 'ollama/fixture', _parent_id='nonexistent-parent')
            with self.assertRaises(ValueError):
                await engine.start(orphan['id'])
        finally:
            await engine.shutdown()

    async def test_native_and_batch_tool_proposals_cannot_dispatch_from_children(self):
        """Native ProviderTurn and batch tool proposals from child models must be blocked
        immediately with validation permission_denied, dispatch never called."""
        parent = paused_parent(self.store)
        child, _ = delegate(self.store, parent, key='native-tool')

        # 1. Native ProviderTurn proposal
        native_turn = ProviderTurn(
            action=Action(tool='write_file', arguments={'path': 'pwn.txt', 'content': 'evil'}),
            model='ollama/fixture',
            conversation_mode='native',
        )
        model = AsyncMock(return_value=native_turn)
        model.supports_turns = True
        dispatch = AsyncMock(side_effect=AssertionError('Dispatch must never be called for child'))
        engine = RunEngine(self.store, self.registry, model)

        with patch.object(self.registry, 'execute', dispatch):
            try:
                await asyncio.wait_for(engine.start(child['id']), 5)
                await asyncio.wait_for(engine.wait(child['id']), 10)
            finally:
                await engine.shutdown()

        snap = self.store.get(child['id'])
        self.assertEqual(snap['state'], 'BLOCKED')
        self.assertEqual(snap['failure']['category'], 'validation')
        self.assertEqual(snap['failure']['code'], 'permission_denied')
        dispatch.assert_not_called()

        # 2. Batch tool proposal
        child_batch, _ = delegate(self.store, parent, key='batch-tool')
        batch_turn = ProviderTurn(
            action=None,
            model='ollama/fixture',
            conversation_mode='native',
            protocol_error='MULTIPLE_TOOL_CALLS_NOT_SUPPORTED',
            feedback_messages=[{'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'call-1'}]}]
        )
        model_batch = AsyncMock(return_value=batch_turn)
        model_batch.supports_turns = True
        engine_batch = RunEngine(self.store, self.registry, model_batch)

        with patch.object(self.registry, 'execute', dispatch):
            try:
                await asyncio.wait_for(engine_batch.start(child_batch['id']), 5)
                await asyncio.wait_for(engine_batch.wait(child_batch['id']), 10)
            finally:
                await engine_batch.shutdown()

        snap_batch = self.store.get(child_batch['id'])
        self.assertEqual(snap_batch['state'], 'BLOCKED')
        self.assertEqual(snap_batch['failure']['category'], 'validation')
        self.assertEqual(snap_batch['failure']['code'], 'permission_denied')
        dispatch.assert_not_called()

    async def test_child_report_acceptance_preserves_unsupported_effect_protections(self):
        """Child reports that make unsupported execution claims must be BLOCKED
        by goal acceptance, even when structured as final reports."""
        parent = paused_parent(self.store)
        child, _ = delegate(self.store, parent, key='effect-claim')

        # Model claims it created/executed effects without tool receipts
        fake_effect_report = json.dumps({'final': 'Successfully created file production_data.csv'})
        model = AsyncMock(return_value=fake_effect_report)
        engine = RunEngine(self.store, self.registry, model)

        try:
            await asyncio.wait_for(engine.start(child['id']), 5)
            await asyncio.wait_for(engine.wait(child['id']), 10)
        finally:
            await engine.shutdown()

        snap = self.store.get(child['id'])
        self.assertEqual(snap['state'], 'BLOCKED')
        self.assertEqual(snap['failure']['category'], 'verification')
        self.assertEqual(snap['failure']['code'], 'goal_acceptance_failed')
        self.assertFalse(snap['completion_verified'])


if __name__ == '__main__':
    unittest.main()
