"""Durable lifecycle contracts using disposable SQLite state, no providers."""
import tempfile
import unittest
from pathlib import Path

from backend.core.runs import RunStore


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = RunStore(Path(self.temp.name) / 'runs.sqlite3')

    def run_in(self, state):
        run = self.store.create('lifecycle fixture', 'ollama/fixture')
        if state == 'PLANNING':
            self.store.update(run['id'], state=state)
        elif state != 'QUEUED':
            self.store.update(run['id'], state='RUNNING')
            self.store.update(run['id'], state=state)
        return run['id']

    def test_illegal_nonterminal_transitions_roll_back_snapshot_and_events(self):
        for before, after in [('QUEUED', 'COMPLETED'), ('RUNNING', 'QUEUED'),
                              ('WAITING_FOR_APPROVAL', 'RUNNING'),
                              ('WAITING_FOR_APPROVAL', 'COMPLETED'),
                              ('BLOCKED', 'COMPLETED'), ('PAUSED', 'VERIFYING'),
                              ('RECOVERING', 'WAITING_FOR_APPROVAL')]:
            with self.subTest(before=before, after=after):
                identifier = self.run_in(before)
                snapshot = self.store.get(identifier)
                events = self.store.events(identifier)
                with self.assertRaises(ValueError):
                    self.store.update(identifier, state=after, final_response='unsupported')
                self.assertEqual(self.store.get(identifier), snapshot)
                self.assertEqual(self.store.events(identifier), events)

    def test_attempt_transaction_cannot_bypass_transition_validation(self):
        identifier = self.run_in('RUNNING')
        snapshot = self.store.get(identifier)
        events = self.store.events(identifier)
        def mutation(db, run):
            run['state'] = 'QUEUED'
            self.store._event(db, identifier, 'fixture_event', {})
        with self.assertRaises(ValueError):
            self.store._attempt_transaction(identifier, mutation)
        self.assertEqual(self.store.get(identifier), snapshot)
        self.assertEqual(self.store.events(identifier), events)

    def test_model_commit_rejection_keeps_attempt_active_and_events_unchanged(self):
        identifier = self.run_in('RUNNING')
        attempt = self.store.begin_attempt(identifier, 'ollama/fixture', False)
        snapshot = self.store.get(identifier)
        events = self.store.events(identifier)
        with self.assertRaises(ValueError):
            self.store.commit_model_turn(identifier, attempt, changes={'state': 'QUEUED'})
        self.assertEqual(self.store.get(identifier), snapshot)
        self.assertEqual(self.store.events(identifier), events)

    def test_approval_pause_resume_and_verification_paths_remain_supported(self):
        identifier = self.run_in('RUNNING')
        self.store.update(identifier, state='WAITING_FOR_APPROVAL',
                          pending_action={'id': 'fixture-action', 'tool': 'write_file', 'approved': False,
                                          'arguments': {'path': 'answer.txt', 'content': 'fixture'}})
        self.store.decide_approval(identifier, 'fixture-action', True)
        for state in ['PLANNING', 'RUNNING', 'VERIFYING', 'RUNNING', 'COMPLETED']:
            self.store.update(identifier, state=state)
        self.assertEqual(self.store.get(identifier)['state'], 'COMPLETED')

    def test_recovery_and_cancellation_remain_supported(self):
        for state in ['QUEUED', 'PLANNING', 'RUNNING', 'VERIFYING', 'RECOVERING']:
            with self.subTest(state=state):
                identifier = self.run_in(state)
                self.store.recover_interrupted()
                self.assertEqual(self.store.get(identifier)['state'], 'PAUSED')
                self.store.update(identifier, state='CANCELLED')

    def test_incomplete_pending_action_can_be_rejected(self):
        identifier = self.run_in('RUNNING')
        self.store.update(identifier, state='WAITING_FOR_APPROVAL', pending_action={'id': 'incomplete'})
        with self.assertRaisesRegex(ValueError, 'action is incomplete'):
            self.store.decide_approval(identifier, 'incomplete', True)
        self.assertEqual(self.store.get(identifier)['state'], 'WAITING_FOR_APPROVAL')
        self.store.decide_approval(identifier, 'incomplete', False)
        self.assertEqual(self.store.get(identifier)['state'], 'CANCELLED')

