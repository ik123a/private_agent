import asyncio
from contextlib import closing
from unittest.mock import Mock
from uuid import uuid4

import pytest

from backend.core.runs import RunEngine, RunStore
from backend.core.tool_registry import ToolRegistry
from scripts import cli


@pytest.mark.parametrize('approve', [True, False])
def test_terminal_decides_exact_windows_action(tmp_path, monkeypatch, capsys, approve):
    launch = Mock(return_value={'app': 'calculator', 'launch_requested': True, 'verified': True})
    monkeypatch.setattr('backend.core.tool_registry.open_windows_app', launch)
    registry = ToolRegistry(tmp_path)
    store = RunStore(tmp_path / 'runs.sqlite3')
    responses = iter([
        '{"tool":"open_windows_app","arguments":{"app":"calculator"}}',
        '{"final":"Windows accepted the Calculator launch request."}',
    ])

    async def model(*args, **kwargs):
        return next(responses)

    engine = RunEngine(store, registry, model)
    with closing(asyncio.new_event_loop()) as loop:
        assert 'open_windows_app' not in {tool['name'] for tool in registry.schemas()}
        with pytest.raises(PermissionError):
            registry.validate('open_windows_app', {'app': 'calculator'})
        registry.windows_desktop_enabled = True
        with pytest.raises(ValueError):
            registry.validate('open_windows_app', {'app': 'powershell'})
        with pytest.raises(PermissionError):
            loop.run_until_complete(registry.execute('open_windows_app', {'app': 'calculator'}))

        run_id = store.create('Open Calculator', 'ollama/test')['id']

        async def start_and_wait():
            await engine.start(run_id)
            await engine.wait(run_id)

        loop.run_until_complete(start_and_wait())
        pending = store.public_snapshot(run_id)
        assert pending['state'] == 'WAITING_FOR_APPROVAL'
        launch.assert_not_called()

        def call(method, path, body=None):
            if method == 'GET':
                action = pending['pending_action']
                assert path == f'/api/runs/{run_id}/pending-action/{action["id"]}'
                return store.pending_action_review(run_id, action['id'])
            assert (method, path) == ('POST', f'/api/runs/{run_id}/approval')
            assert body == {'action_id': pending['pending_action']['id'], 'approved': approve}

            async def decide_and_wait():
                await engine.approve(run_id, body['approved'], body['action_id'])
                await engine.wait(run_id)

            loop.run_until_complete(decide_and_wait())
            return store.public_snapshot(run_id)

        monkeypatch.setattr('builtins.input', lambda _: 'yes' if approve else 'no')
        cli._follow_run(call, pending)
        assert '"app": "calculator"' in capsys.readouterr().out
        assert store.get(run_id)['state'] == ('COMPLETED' if approve else 'CANCELLED')
        if approve:
            launch.assert_called_once_with('calculator')
            assert not store.get(run_id).get('workspace_content_observed')
        else:
            launch.assert_not_called()
        loop.run_until_complete(engine.shutdown())


def test_terminal_branches_with_an_explicit_new_goal(monkeypatch):
    source_id, branch_id = str(uuid4()), str(uuid4())
    requests = Mock(side_effect=[
        {'authenticated': True},
        {'id': branch_id, 'state': 'COMPLETED', 'final_response': 'Branch complete.'},
    ])
    answers = iter([f'/branch {source_id} Try a different approach', '/quit'])
    monkeypatch.setattr(cli, '_http_call', requests)
    monkeypatch.setattr('builtins.input', lambda _: next(answers))
    assert cli.main(['terminal', '--base-url', 'http://127.0.0.1:8002']) == 0
    assert requests.call_args.args == (
        'POST', '/api/runs', {
            'goal': 'Try a different approach', 'mode': 'execute', 'source_run_id': source_id,
            'model': 'nvidia/nvidia/nemotron-3.5-lightning-30b-a3b', 'routing_policy': 'nvidia_only',
        },
    )


def test_terminal_file_selection_applies_to_the_next_task(monkeypatch):
    responses = Mock(side_effect=[
        {'authenticated': True},
        {'id': str(uuid4()), 'state': 'COMPLETED'},
        {'id': str(uuid4()), 'state': 'COMPLETED'},
    ])
    answers = iter(['/file docs/brief.md', '/plan Review the brief', 'A separate task', '/quit'])
    monkeypatch.setattr(cli, '_http_call', responses)
    monkeypatch.setattr('builtins.input', lambda _: next(answers))
    assert cli.main(['terminal', '--base-url', 'http://127.0.0.1:8002']) == 0
    first, second = (call.args[2] for call in responses.call_args_list[1:])
    assert first['mode'] == 'plan'
    assert first['workspace_files'] == ['docs/brief.md']
    assert first['allow_workspace_content'] is False
    assert 'workspace_files' not in second


def test_terminal_evidence_loads_the_saved_excerpt_without_starting_a_task(monkeypatch, capsys):
    identifier = str(uuid4())
    requests = Mock(side_effect=[
        {'authenticated': True},
        {'run_id': identifier, 'files': [{'path': 'brief.txt', 'content': 'Exact captured text'}]},
    ])
    answers = iter([f'/evidence {identifier}', '/quit'])
    monkeypatch.setattr(cli, '_http_call', requests)
    monkeypatch.setattr('builtins.input', lambda _: next(answers))
    assert cli.main(['terminal', '--base-url', 'http://127.0.0.1:8002']) == 0
    assert requests.call_args.args == ('GET', f'/api/runs/{identifier}/workspace-evidence')
    assert 'Exact captured text' in capsys.readouterr().out
