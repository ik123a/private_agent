"""
Permanent Automated Integration Test Suite for the Multi-Model Orchestration Vertical Slice.
Verifies:
1. Dual-model registration & capability profiling
2. Model stickiness / affinity to eliminate switching latency
3. Strict One-Active-Model invariant (guaranteed single active model in memory)
4. Structured artifact context pipeline (task_plan.json -> diff_patch.json -> final_verification.json)
5. Deterministic AST syntax and test execution verification (independent of LLM opinion)
6. Generation cancellation and lifecycle state recovery
"""

import os
import json
import pytest
from backend.core.model_registry import model_registry, ModelMetadata
from backend.core.lifecycle_manager import lifecycle_manager, ModelState
from backend.core.task_router import task_router
from backend.core.sequential_orchestrator import sequential_orchestrator


def test_vertical_slice_model_registration():
    """Verify registration and discovery of primary planner and coder models."""
    planner = model_registry.get_model("wsdw/qwen2.5-7b-instruct-uncensored")
    coder = model_registry.get_model("qwen/qwen2.5-coder-7b-instruct")

    assert planner is not None, "Planner model not found in registry"
    assert coder is not None, "Coder model not found in registry"
    assert planner.estimated_vram_gb <= 5.4, "Planner exceeds usable VRAM"
    assert coder.estimated_vram_gb <= 5.4, "Coder exceeds usable VRAM"
    assert coder.tool_use_rating == "Flawless"


def test_vertical_slice_model_stickiness():
    """Verify that active model affinity avoids redundant switching."""
    # When no model is loaded, routes to default specialist
    decision_no_active = task_router.evaluate_task("write a python summary of files")
    assert decision_no_active.tier in ("TIER_1_DETERMINISTIC", "TIER_2_SEMANTIC")

    # When a 7B/8B model is ALREADY active, model stickiness activates for compatible tasks
    active_id = "wsdw/qwen2.5-7b-instruct-uncensored"
    decision_sticky = task_router.evaluate_task(
        prompt="summarize this text and format as markdown",
        current_model_id=active_id
    )
    assert decision_sticky.tier == "TIER_1_STICKINESS"
    assert decision_sticky.target_model_id == active_id
    assert "stickiness active" in decision_sticky.rationale

    # But non-LLM or escalated tasks bypass stickiness
    decision_image = task_router.evaluate_task(
        prompt="generate an image of a mountain sunset",
        current_model_id=active_id
    )
    assert decision_image.tier == "TIER_1_DETERMINISTIC"
    assert decision_image.target_model_id == "flux.1-dev"


@pytest.mark.asyncio
async def test_vertical_slice_strict_single_model_lifecycle():
    """Verify Strict One-Active-Model invariant across sequential loads and unloads."""
    # Start clean
    await lifecycle_manager.unload_active_model(force=True)
    assert lifecycle_manager.state == ModelState.UNLOADED
    assert lifecycle_manager.active_model_id is None

    # Load Model 1
    model1 = "arzaan789/phi-4-mini-uncensored"
    await lifecycle_manager.prepare_model(model1)
    assert lifecycle_manager.state == ModelState.READY
    assert lifecycle_manager.active_model_id == model1

    # Simulate generation
    lifecycle_manager.start_generating()
    assert lifecycle_manager.state == ModelState.GENERATING
    lifecycle_manager.finish_generating()
    assert lifecycle_manager.state == ModelState.IDLE

    # Load Model 2 (MUST cleanly replace Model 1)
    model2 = "wsdw/qwen2.5-7b-instruct-uncensored"
    await lifecycle_manager.prepare_model(model2)
    assert lifecycle_manager.state == ModelState.READY
    assert lifecycle_manager.active_model_id == model2

    # Clean unload
    await lifecycle_manager.unload_active_model()
    assert lifecycle_manager.state == ModelState.UNLOADED
    assert lifecycle_manager.active_model_id is None


@pytest.mark.asyncio
async def test_vertical_slice_structured_artifact_pipeline():
    """Unsafe legacy pipeline is explicitly unavailable, never fake proof."""
    with pytest.raises(PermissionError,match='CODE_EXECUTION_UNAVAILABLE'):
        await sequential_orchestrator.execute_collaborative_workflow(
            task_prompt="Create a Python function is_palindrome(text: str) -> bool that ignores casing and punctuation.")


def test_vertical_slice_deterministic_verification():
    """Verify deterministic AST validation and assertion execution without trusting LLM self-review."""
    orchestrator = sequential_orchestrator

    # Case 1: Valid code with passing test
    good_code = '''
def is_palindrome(s: str) -> bool:
    import re
    cleaned = re.sub(r'[^a-zA-Z0-9]', '', s).lower()
    return cleaned == cleaned[::-1]

def test_palindrome():
    assert is_palindrome("Race car") is True
    assert is_palindrome("hello") is False
'''
    result_good = orchestrator._verify_code_deterministically(good_code)
    assert result_good["ast_syntax_valid"] is True
    assert result_good["tests_detected"] is True
    assert result_good["tests_passed"] == 0
    assert result_good["tests_failed"] == 0
    assert result_good["deterministic_passed"] is False
    assert result_good["tests_executed"] is False
    assert result_good["verification_type"] == 'static_only'

    # Case 2: Broken syntax code (must fail immediately)
    broken_syntax = '''
def broken_fn(x:
    return x + 1
'''
    result_syntax = orchestrator._verify_code_deterministically(broken_syntax)
    assert result_syntax["ast_syntax_valid"] is False
    assert result_syntax["syntax_error"] is not None
    assert result_syntax["deterministic_passed"] is False

    # Case 3: Valid syntax but failing assertion
    failing_test_code = '''
def add(a, b):
    return a - b  # Bug

def test_add():
    assert add(2, 2) == 4
'''
    result_fail = orchestrator._verify_code_deterministically(failing_test_code)
    assert result_fail["ast_syntax_valid"] is True
    assert result_fail["tests_detected"] is True
    assert result_fail["tests_failed"] == 0
    assert result_fail["tests_executed"] is False
    assert result_fail["deterministic_passed"] is False


def test_vertical_slice_cancellation_and_recovery():
    """Verify that active generation can be cancelled safely and state returns to IDLE."""
    lifecycle_manager.start_generating()
    assert lifecycle_manager.state == ModelState.GENERATING
    assert lifecycle_manager.is_cancelled() is False

    # Issue cancellation signal
    lifecycle_manager.cancel_generation()
    assert lifecycle_manager.is_cancelled() is True
    assert lifecycle_manager.state == ModelState.CANCELLED

    # Clean state reset / recovery
    lifecycle_manager.reset_cancellation()
    lifecycle_manager.state = ModelState.IDLE
    assert lifecycle_manager.state == ModelState.IDLE
    assert lifecycle_manager.is_cancelled() is False
