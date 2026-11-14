"""M2 durable-child delegation contract tests (first slice, GLM test worker).

Covers the frozen ``RunStore.create_child`` contract in
docs/architecture/M2_MANUAL_AGENT_CONTRACT.md using disposable SQLite state and
synthetic model functions only. No real providers, no network, no product-code
edits. Until the coordinator lands ``create_child`` and child-engine scoping,
these tests fail at the missing dependency (AttributeError) and stay RED by
design; assertions are not weakened for that.
"""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, patch
from uuid import UUID

from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry
from backend.core.stream_redaction import RedactionPolicy

FINAL_REPORT = '{"final":"Synthetic report"}'
UNRESOLVED_STATES = {'QUEUED', 'PLANNING', 'RUNNING', 'WAITING_FOR_APPROVAL',
                     'WAITING_FOR_EXTERNAL_RESOURCE', 'VERIFYING', 'RECOVERING',
                     'PAUSED', 'BLOCKED'}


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


class DurableChildStoreTests(unittest.TestCase):
    """Store-level contract: identity, conflicts, reservation, inheritance."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = new_store(self.root / 'runs.sqlite3')
        self.parent = paused_parent(self.store, max_model_calls=6, max_seconds=120)

    def test_identical_retry_returns_same_child_without_new_reservation(self):
        child, created = delegate(self.store, self.parent)
        self.assertTrue(created)
        self.assertEqual(str(UUID(child['id'])), child['id'])
        self.assertEqual(child['parent_id'], self.parent['id'])

        before = self.store.get(self.parent['id'])
        again, created_again = delegate(self.store, self.parent)
        self.assertFalse(created_again)
        self.assertEqual(again['id'], child['id'])
        after = self.store.get(self.parent['id'])
        self.assertEqual(after['max_model_calls'], before['max_model_calls'])
        self.assertEqual(after['delegated_model_calls_reserved'],
                         before['delegated_model_calls_reserved'])
        self.assertEqual(after['child_ids'], before['child_ids'])

        sibling, created_sibling = delegate(self.store, self.parent, key='task-2')
        self.assertTrue(created_sibling)
        self.assertNotEqual(sibling['id'], child['id'])

    def test_child_identity_scoped_to_parent_and_durable_across_restart(self):
        first, _ = delegate(self.store, self.parent, key='shared-key')
        other = paused_parent(self.store, goal='second parent goal')
        second, _ = delegate(self.store, other, key='shared-key')
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(first['parent_id'], self.parent['id'])
        self.assertEqual(second['parent_id'], other['id'])

        reopened = new_store(self.store.path)
        same, created = delegate(reopened, self.store.get(self.parent['id']),
                                 key='shared-key')
        self.assertFalse(created)
        self.assertEqual(same['id'], first['id'])
        self.assertIn(first['id'], reopened.get(self.parent['id'])['child_ids'])

    def test_conflicting_specification_for_same_key_rejected_without_partial_writes(self):
        child, _ = delegate(self.store, self.parent, key='task-1')
        before_parent = self.store.get(self.parent['id'])
        before_child = self.store.get(child['id'])
        conflicts = [
            {'goal': 'a different goal'},
            {'role': 'different-role'},
            {'max_model_calls': 3},
            {'max_seconds': 90},
            {'owned_paths': ['notes/conflict.md']},
            {'required_fields': ['summary']},
        ]
        for changes in conflicts:
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    delegate(self.store, self.parent, key='task-1', **changes)
                self.assertEqual(self.store.get(self.parent['id']), before_parent)
                self.assertEqual(self.store.get(child['id']), before_child)
                self.assertEqual(len(before_parent['child_ids']), 1)

    def test_reservation_is_atomic_and_keeps_one_unused_parent_call(self):
        self.parent = self.store.update(self.parent['id'], max_model_calls=3)
        child, created = delegate(self.store, self.parent, key='c1', max_model_calls=1)
        self.assertTrue(created)
        self.assertEqual(child['max_model_calls'], 1)
        after = self.store.get(self.parent['id'])
        self.assertEqual(after['max_model_calls'], 2)
        self.assertEqual(after['model_call_budget_ceiling'], 3)
        self.assertEqual(after['delegated_model_calls_reserved'], 1)

        before = self.store.get(self.parent['id'])
        with self.assertRaises(ValueError):
            delegate(self.store, self.parent, key='c2', max_model_calls=2)
        rejected = self.store.get(self.parent['id'])
        self.assertEqual(rejected, before)
        self.assertEqual(len(rejected['child_ids']), 1)

        second, created = delegate(self.store, self.parent, key='c3', max_model_calls=1)
        self.assertTrue(created)
        reserved = self.store.get(self.parent['id'])
        self.assertEqual(reserved['max_model_calls'], 1)
        self.assertEqual(reserved['delegated_model_calls_reserved'], 2)

        before = self.store.get(self.parent['id'])
        with self.assertRaises(ValueError):
            delegate(self.store, self.parent, key='c4', max_model_calls=1)
        self.assertEqual(self.store.get(self.parent['id']), before)
        self.assertEqual(len(self.store.get(self.parent['id'])['child_ids']), 2)

    def test_invalid_budgets_rejected_including_booleans(self):
        invalid_calls = [True, False, 0, -1, 2.5, '2', 10 ** 9]
        for value in invalid_calls:
            with self.subTest(max_model_calls=value):
                with self.assertRaises(ValueError):
                    delegate(self.store, self.parent, key='bad-calls',
                             max_model_calls=value)
        invalid_seconds = [True, 0, -5, 10 ** 9]
        for value in invalid_seconds:
            with self.subTest(max_seconds=value):
                with self.assertRaises(ValueError):
                    delegate(self.store, self.parent, key='bad-seconds',
                             max_seconds=value)
        self.assertEqual(len(self.store.list()), 1)

        with self.assertRaises(ValueError):
            delegate(self.store, self.parent, key='too-long',
                     max_seconds=self.parent['max_seconds'] + 1)
        edge, created = delegate(self.store, self.parent, key='edge',
                                 max_seconds=self.parent['max_seconds'])
        self.assertTrue(created)
        self.assertEqual(edge['max_seconds'], self.parent['max_seconds'])

    def test_exact_model_and_routing_inheritance_with_no_fallback(self):
        parent = paused_parent(self.store, goal='routing parent goal',
                               max_model_calls=6, max_seconds=300,
                               routing_policy='balanced',
                               fallback_models=['other/fixture-model'],
                               allow_cross_provider_fallback=True,
                               allow_workspace_content=True)
        child, created = delegate(self.store, parent, key='inherit')
        self.assertTrue(created)
        self.assertEqual(child['model'], parent['model'])
        self.assertEqual(child['routing_policy'], parent['routing_policy'])
        self.assertEqual(child['fallback_models'], [])
        self.assertFalse(child['allow_cross_provider_fallback'])
        self.assertFalse(child['allow_workspace_content'])
        self.assertFalse(child.get('allow_artifacts'))
        worker = child['worker']
        self.assertEqual(worker['key'], 'inherit')
        self.assertEqual(worker['role'], 'reporter')
        self.assertEqual(worker['allowed_tools'], [])
        self.assertFalse(worker['owned_paths'])
        self.assertFalse(worker['required_fields'])

    def test_overlapping_owned_paths_conflict_and_ownership_is_not_access(self):
        first, created = delegate(self.store, self.parent, key='own-a',
                                  owned_paths=['notes/a.md'])
        self.assertTrue(created)
        before = self.store.get(self.parent['id'])
        with self.assertRaises(ValueError):
            delegate(self.store, self.parent, key='own-overlap',
                     owned_paths=['notes/a.md', 'notes/b.md'])
        self.assertEqual(self.store.get(self.parent['id']), before)
        self.assertEqual(len(self.store.get(self.parent['id'])['child_ids']), 1)

        second, created = delegate(self.store, self.parent, key='own-b',
                                   owned_paths=['notes/b.md'])
        self.assertTrue(created)
        self.assertEqual(first['worker']['owned_paths'], ['notes/a.md'])
        self.assertEqual(second['worker']['owned_paths'], ['notes/b.md'])
        for child in (first, second):
            self.assertEqual(child['worker']['allowed_tools'], [])
            self.assertFalse(child.get('allow_workspace_content'))
            self.assertFalse(child.get('allow_artifacts'))

    def test_delegation_requires_paused_root_without_uncertain_work(self):
        queued = self.store.create('queued parent goal', 'ollama/fixture')
        with self.assertRaises(ValueError):
            delegate(self.store, queued, key='from-queued')

        running = self.store.create('running parent goal', 'ollama/fixture')
        self.store.update(running['id'], state='RUNNING')
        with self.assertRaises(ValueError):
            delegate(self.store, self.store.get(running['id']), key='from-running')

        uncertain = self.store.create('uncertain parent goal', 'ollama/fixture')
        self.store.update(uncertain['id'], state='RUNNING',
                          in_flight={'id': 'act-1', 'tool': 'write_file',
                                     'arguments': {}})
        self.store.update(uncertain['id'], state='PAUSED')
        with self.assertRaises(ValueError):
            delegate(self.store, self.store.get(uncertain['id']), key='from-uncertain')
        self.assertFalse(self.store.get(uncertain['id']).get('child_ids'))

        with self.assertRaises((ValueError, KeyError)):
            delegate(self.store, {'id': 'missing-parent'}, key='from-missing')

        child, created = delegate(self.store, self.parent, key='root-level',
                                  max_model_calls=3)
        self.assertTrue(created)
        self.store.update(child['id'], state='PAUSED')
        with self.assertRaises(ValueError):
            delegate(self.store, child, key='nested', max_model_calls=1,
                     max_seconds=15)

        created_ids = {queued['id'], running['id'], uncertain['id'],
                       self.parent['id'], child['id']}
        self.assertEqual({run['id'] for run in self.store.list()}, created_ids)


    def test_elapsed_parent_time_limits_child_without_partial_writes(self):
        self.parent = self.store.update(self.parent['id'], elapsed_seconds=85)
        before = self.store.get(self.parent['id'])
        with self.assertRaises(ValueError):
            delegate(self.store, self.parent, max_seconds=36)
        self.assertEqual(self.store.get(self.parent['id']), before)
        self.assertEqual(len(self.store.list()), 1)
        child, created = delegate(self.store, self.parent, max_seconds=35)
        self.assertTrue(created)
        self.assertEqual(child['max_seconds'], 35)

    def test_concurrent_identical_requests_reserve_only_once(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(delegate, self.store, self.parent,
                                   key='concurrent') for _ in range(2)]
            results = [future.result(timeout=10) for future in futures]
        self.assertEqual(sorted(created for _, created in results), [False, True])
        self.assertEqual(len({child['id'] for child, _ in results}), 1)
        parent = self.store.get(self.parent['id'])
        self.assertEqual(parent['max_model_calls'], 4)
        self.assertEqual(parent['delegated_model_calls_reserved'], 2)
        self.assertEqual(len(parent['child_ids']), 1)
        self.assertEqual(len(self.store.list()), 2)


class DurableChildEngineTests(unittest.IsolatedAsyncioTestCase):
    """Engine-level contract: report protocol, tool blocking, lifecycle guards."""

    async def _eventually(self, store, run_id, state, timeout=5.0):
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        snapshot = store.get(run_id)
        while snapshot['state'] != state and loop.time() < deadline:
            await asyncio.sleep(0.01)
            snapshot = store.get(run_id)
        return snapshot

    async def test_child_completes_report_through_existing_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            calls = []

            async def model(*args, **kwargs):
                calls.append(args)
                return FINAL_REPORT

            engine = RunEngine(store, ToolRegistry(root), model)
            parent = paused_parent(store, max_model_calls=3)
            child, created = delegate(store, parent, key='report-1', max_model_calls=1)
            self.assertTrue(created)
            self.assertEqual(calls, [])
            try:
                await asyncio.wait_for(engine.start(child['id']), 5)
                await asyncio.wait_for(engine.wait(child['id']), 10)
                snapshot = store.get(child['id'])
                self.assertEqual(snapshot['state'], 'COMPLETED')
                self.assertEqual(snapshot['final_response'], 'Synthetic report')
                self.assertFalse(snapshot['completion_verified'])
                self.assertEqual(snapshot['completion_basis'], 'response_only')
                self.assertEqual(snapshot['tool_calls'], 0)
                self.assertEqual(snapshot['model_calls'], 1)
                after = store.get(parent['id'])
                self.assertEqual(after['max_model_calls'], 2)
                self.assertEqual(after['delegated_model_calls_reserved'], 1)
            finally:
                await engine.shutdown()

    async def test_child_tool_proposal_blocked_without_filesystem_effect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            target = root / 'forbidden.txt'
            calls = []

            async def model(*args, **kwargs):
                calls.append(kwargs)
                return _tool_proposal(target)

            model.supports_turns = True
            registry = ToolRegistry(root)
            dispatch = AsyncMock(side_effect=AssertionError('Child dispatch forbidden'))
            engine = RunEngine(store, registry, model)
            parent = paused_parent(store)
            child, created = delegate(store, parent, key='tool-attempt')
            self.assertTrue(created)
            with patch.object(registry, 'execute', dispatch):
                try:
                    await asyncio.wait_for(engine.start(child['id']), 5)
                    await asyncio.wait_for(engine.wait(child['id']), 10)
                finally:
                    await engine.shutdown()
            snapshot = store.get(child['id'])
            self.assertEqual(snapshot['state'], 'BLOCKED')
            self.assertIsNone(snapshot['pending_action'])
            self.assertIsNone(snapshot['in_flight'])
            self.assertFalse(target.exists())
            self.assertEqual(snapshot['tool_calls'], 0)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0]['tools'], [])
            dispatch.assert_not_called()
            self.assertIn(child['id'], store.get(parent['id'])['child_ids'])

    async def test_required_fields_block_incomplete_report_then_accept_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            payloads = iter([json.dumps({'final': 'draft without required fields'}),
                             json.dumps({'final': json.dumps({'summary': 'done'})})])

            async def model(*args, **kwargs):
                return next(payloads)

            engine = RunEngine(store, ToolRegistry(root), model)
            parent = paused_parent(store)
            child, created = delegate(store, parent, key='fields',
                                      required_fields=['summary'])
            self.assertTrue(created)
            try:
                await asyncio.wait_for(engine.start(child['id']), 5)
                await asyncio.wait_for(engine.wait(child['id']), 10)
                snapshot = store.get(child['id'])
                self.assertEqual(snapshot['state'], 'BLOCKED')

                await asyncio.wait_for(engine.start(child['id']), 5)
                await asyncio.wait_for(engine.wait(child['id']), 10)
                snapshot = store.get(child['id'])
                self.assertEqual(snapshot['state'], 'COMPLETED')
                self.assertEqual(json.loads(snapshot['final_response']),
                                 {'summary': 'done'})
                self.assertEqual(snapshot['model_calls'], 2)
            finally:
                await engine.shutdown()

    async def test_parent_cancellation_reconciles_running_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            calls = []
            started = asyncio.Event()
            cancelled = asyncio.Event()
            release = asyncio.Event()

            async def model(*args, **kwargs):
                calls.append(1)
                started.set()
                try:
                    await release.wait()
                    return FINAL_REPORT
                finally:
                    cancelled.set()

            engine = RunEngine(store, ToolRegistry(root), model)
            parent = paused_parent(store)
            child, created = delegate(store, parent, key='cancel-me')
            self.assertTrue(created)
            try:
                await asyncio.wait_for(engine.start(child['id']), 5)
                await asyncio.wait_for(started.wait(), 5)
                await asyncio.wait_for(engine.stop(parent['id'], 'CANCELLED'), 5)
                self.assertTrue(cancelled.is_set())
                self.assertEqual(store.get(child['id'])['state'], 'CANCELLED')
                self.assertEqual(store.get(parent['id'])['state'], 'CANCELLED')
                self.assertEqual(calls, [1])
                self.assertLessEqual(store.get(child['id'])['model_calls'],
                                     child['max_model_calls'])
            finally:
                release.set()
                await engine.shutdown()

    async def test_parent_cannot_resume_ahead_of_unresolved_children(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            calls = []

            async def model(*args, **kwargs):
                calls.append(1)
                return FINAL_REPORT

            engine = RunEngine(store, ToolRegistry(root), model)
            parent = paused_parent(store)
            child, created = delegate(store, parent, key='unresolved')
            self.assertTrue(created)
            try:
                with self.assertRaises(ValueError):
                    await asyncio.wait_for(engine.start(parent['id']), 5)
                self.assertEqual(store.get(parent['id'])['state'], 'PAUSED')
                self.assertEqual(calls, [])

                await asyncio.wait_for(engine.start(child['id']), 5)
                await asyncio.wait_for(engine.wait(child['id']), 10)
                self.assertEqual(store.get(child['id'])['state'], 'COMPLETED')

                await asyncio.wait_for(engine.start(parent['id']), 5)
                await asyncio.wait_for(engine.wait(parent['id']), 10)
                self.assertEqual(store.get(parent['id'])['state'], 'COMPLETED')
                self.assertTrue(calls)
            finally:
                await engine.shutdown()

    async def test_restart_restores_relationships_without_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            parent = paused_parent(store)
            child, created = delegate(store, parent, key='durable-child')
            self.assertTrue(created)
            store.update(child['id'], state='RUNNING')
            store.update(child['id'], in_flight={'id': 'act-child',
                                                 'tool': 'write_file',
                                                 'arguments': {}})

            calls = []

            async def model(*args, **kwargs):
                calls.append(1)
                return FINAL_REPORT

            fresh = new_store(store.path)
            fresh.recover_interrupted()
            engine = RunEngine(fresh, ToolRegistry(root), model)
            try:
                parent_after = fresh.get(parent['id'])
                child_after = fresh.get(child['id'])
                self.assertEqual(child_after['parent_id'], parent['id'])
                self.assertIn(child['id'], parent_after['child_ids'])
                self.assertEqual(child_after['worker']['key'], 'durable-child')
                self.assertEqual(child_after['worker']['allowed_tools'], [])
                self.assertEqual(calls, [])
                self.assertEqual(child_after['model_calls'], 0)
                self.assertNotEqual(child_after['state'], 'RUNNING')
                self.assertEqual(child_after['state'], 'BLOCKED')
                self.assertTrue(child_after.get('in_flight'))

                with self.assertRaises(ValueError):
                    await asyncio.wait_for(engine.start(child['id']), 5)
                self.assertEqual(calls, [])
            finally:
                await engine.shutdown()


    async def test_clean_restart_pauses_child_without_model_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            parent = paused_parent(store)
            child, _ = delegate(store, parent, key='clean-restart')
            store.update(child['id'], state='RUNNING')
            model = AsyncMock(return_value=FINAL_REPORT)
            fresh = new_store(store.path)
            fresh.recover_interrupted()
            engine = RunEngine(fresh, ToolRegistry(root), model)
            try:
                self.assertEqual(fresh.get(child['id'])['state'], 'PAUSED')
                self.assertEqual(fresh.get(child['id'])['model_calls'], 0)
                self.assertEqual(fresh.get(child['id'])['parent_id'], parent['id'])
                self.assertIn(child['id'], fresh.get(parent['id'])['child_ids'])
                model.assert_not_called()
            finally:
                await engine.shutdown()

    async def test_parent_cancellation_reconciles_unstarted_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = new_store(root / 'runs.db')
            parent = paused_parent(store)
            child, _ = delegate(store, parent, key='not-started')
            model = AsyncMock(return_value=FINAL_REPORT)
            engine = RunEngine(store, ToolRegistry(root), model)
            try:
                await asyncio.wait_for(engine.stop(parent['id'], 'CANCELLED'), 5)
                self.assertEqual(store.get(parent['id'])['state'], 'CANCELLED')
                self.assertEqual(store.get(child['id'])['state'], 'CANCELLED')
                self.assertEqual(store.get(child['id'])['model_calls'], 0)
                model.assert_not_called()
            finally:
                await engine.shutdown()


def _tool_proposal(target):
    return json.dumps({'tool': 'write_file',
                       'arguments': {'path': str(target),
                                     'content': 'child wrote this'}})


if __name__ == '__main__':
    unittest.main()
