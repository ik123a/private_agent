"""
Regression tests reproducing and verifying the legacy subagent spawn bypass in orchestrator.py.
"""
import pytest
from unittest.mock import AsyncMock, patch
from backend.core.orchestrator import AgentOrchestrator
from backend.core.subagents import SubagentManager


@pytest.mark.asyncio
async def test_orchestrator_invoke_subagent_does_not_call_legacy_spawn(monkeypatch):
    """
    Ensure orchestrator.py does not execute the legacy SubagentManager.spawn bypass.
    When a model attempts <invoke_subagent>, it must NOT create a non-durable
    SubagentInstance or start an unmonitored execution loop. It must reject the
    unsupported inline request honestly.
    """
    orchestrator = AgentOrchestrator()

    # Step 1: Mock memory agent to avoid disk/network hits
    monkeypatch.setattr(orchestrator.memory_agent, "run", AsyncMock(return_value="No memory"))

    # Step 2: Track calls to SubagentManager.spawn
    spawn_called = []
    original_spawn = SubagentManager.spawn

    def spy_spawn(*args, **kwargs):
        spawn_called.append((args, kwargs))
        return original_spawn(*args, **kwargs)

    monkeypatch.setattr(SubagentManager, "spawn", spy_spawn)

    # Step 3: Mock model returns an invoke_subagent tool call on first iteration,
    # then a final response on second iteration.
    responses = [
        '<invoke_subagent role="Researcher" prompt="Analyze market trends"/>',
        'I cannot delegate in inline chat, so I will answer directly.'
    ]
    mock_invoke = AsyncMock(side_effect=responses)
    monkeypatch.setattr("backend.core.healing.HealingModule.invoke_with_healing", mock_invoke)

    # Step 4: Run process_message
    result = await orchestrator.process_message(
        user_message="Please analyze market trends using a subagent",
        model_id="ollama/llama3.2",
        mode="agent"
    )

    # Invariant: SubagentManager.spawn must NEVER be called from orchestrator
    assert len(spawn_called) == 0, (
        f"Legacy SubagentManager.spawn was bypassed and executed {len(spawn_called)} times! "
        "Inline chat must reject unsupported delegation honestly without fabricating or bypassing."
    )

    # Invariant: Output must honestly disclose that inline delegation is unsupported
    # and requires durable run controls / paused parent.
    assert "draft" in result
    assert any("unsupported" in log.lower() or "requires an eligible" in log.lower() or "durable" in log.lower()
               for log in [result["draft"], result["final_response"]]), (
        f"Expected honest rejection notice in draft or final response, got: {result}"
    )
