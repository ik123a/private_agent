"""Integration tests must never initialize stores in the user's data directory."""
import os
import tempfile
from pathlib import Path

_test_state = tempfile.TemporaryDirectory(prefix='private-agent-tests-', ignore_cleanup_errors=True)
os.environ['PRIVATE_AGENT_DATA_DIR'] = str(Path(_test_state.name) / 'data')
os.environ['PRIVATE_AGENT_MEMORY_DIR'] = str(Path(_test_state.name) / 'chroma')
os.environ['PRIVATE_AGENT_API_TOKEN'] = 'integration-test-token'
os.environ['ANONYMIZED_TELEMETRY'] = 'False'


# The added experimental orchestration tests must never load/unload real models
# or treat an unreachable daemon as fixture verification. Other integration
# fixtures retain their own real ephemeral loopback transports.
import asyncio
import pytest
import httpx
from unittest.mock import AsyncMock


@pytest.fixture(autouse=True)
def offline_orchestration_services(request,monkeypatch,tmp_path):
    if request.node.path.name not in {'test_model_orchestration.py','test_vertical_slice.py'}:
        yield
        return
    from backend.core import lifecycle_manager as lifecycle_module
    from backend.core import model_registry as registry_module
    from backend.core import sequential_orchestrator as workflow_module
    client=httpx.AsyncClient
    transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'models':[]}))
    def offline_client(**kwargs):
        kwargs['transport']=transport
        return client(**kwargs)
    monkeypatch.setattr(httpx,'AsyncClient',offline_client)
    config=lambda:{'settingRoutingPolicy':'local_only','settingBaseOllama':'http://127.0.0.1:11434'}
    monkeypatch.setattr(lifecycle_module,'load_settings',config)
    monkeypatch.setattr(registry_module,'load_settings',config)
    monkeypatch.setattr(workflow_module.router,'call_model',AsyncMock(side_effect=AssertionError('Inference forbidden in offline orchestration tests')))
    work=tmp_path/'workflows';work.mkdir()
    monkeypatch.setattr(workflow_module,'WORKFLOWS_DIR',work)
    lifecycle=lifecycle_module.lifecycle_manager
    for key,value in {'state':lifecycle_module.ModelState.UNLOADED,'active_model_id':None,
                      'active_model_meta':None,'_lock':asyncio.Lock(),
                      '_generation_cancel_event':asyncio.Event()}.items():
        monkeypatch.setattr(lifecycle,key,value)
    yield
