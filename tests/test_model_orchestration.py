"""
Unit and Integration Tests for Multi-Model Orchestration,
Model Lifecycle State Machine, and Sequential Collaboration.
"""

import os
import json
import pytest
from httpx import AsyncClient, ASGITransport
from backend.api.main import app
from backend.core.model_registry import model_registry, ModelMetadata
from backend.core.lifecycle_manager import lifecycle_manager, ModelState
from backend.core.task_router import task_router
from backend.core.sequential_orchestrator import sequential_orchestrator


@pytest.mark.asyncio
async def test_model_registry_catalog():
    """Verify that catalog models contain complete 14-field specifications."""
    catalog = model_registry.get_catalog()
    assert len(catalog) >= 8, f"Expected at least 8 catalog models, found {len(catalog)}"

    required_attributes = [
        "id", "name", "source", "type", "parameters_b", "disk_size_gb",
        "quantization", "estimated_vram_gb", "estimated_ram_gb", "specialization",
        "context_window", "speed_tokens_sec", "tool_use_rating", "license", "decision"
    ]

    for model in catalog:
        for attr in required_attributes:
            val = getattr(model, attr, None)
            assert val is not None, f"Model {model.id} missing mandatory attribute '{attr}'"
        assert model.parameters_b > 0
        assert model.disk_size_gb > 0
        assert model.decision in ("RECOMMENDED", "EXPERIMENTAL", "ALTERNATIVE", "REJECTED")


def test_hardware_compatibility_scoring():
    """Verify hardware fit calculations against Alienware 16 (5.4GB VRAM, 11.5GB RAM)."""
    phi4 = model_registry.get_model("arzaan789/phi-4-mini-uncensored")
    qwen7b = model_registry.get_model("wsdw/qwen2.5-7b-instruct-uncensored")
    qwen14b = model_registry.get_model("bartowski/qwen2.5-14b_uncensored_instruct")

    assert phi4 is not None
    assert qwen7b is not None
    assert qwen14b is not None

    fit_phi4 = model_registry.assess_hardware_compatibility(phi4)
    assert fit_phi4["tier"] == "OPTIMAL_GPU"
    assert fit_phi4["feasible"] is True

    fit_qwen7b = model_registry.assess_hardware_compatibility(qwen7b)
    assert fit_qwen7b["tier"] == "OPTIMAL_GPU"
    assert fit_qwen7b["feasible"] is True

    fit_qwen14b = model_registry.assess_hardware_compatibility(qwen14b)
    assert fit_qwen14b["tier"] == "HYBRID_OFFLOAD"
    assert fit_qwen14b["feasible"] is True


@pytest.mark.asyncio
async def test_lifecycle_state_machine_and_strict_single_model():
    """Verify Strict One-Active-Model invariant and state machine transitions."""
    # Ensure starting in clean state
    await lifecycle_manager.unload_active_model(force=True)
    assert lifecycle_manager.state == ModelState.UNLOADED
    assert lifecycle_manager.active_model_id is None

    # Step 1: Load Model A (Phi-4 mini)
    ready = await lifecycle_manager.prepare_model("arzaan789/phi-4-mini-uncensored")
    assert ready is True
    assert lifecycle_manager.state == ModelState.READY
    assert "phi-4" in lifecycle_manager.active_model_id

    # Step 2: Simulate generation
    lifecycle_manager.start_generating()
    assert lifecycle_manager.state == ModelState.GENERATING
    lifecycle_manager.finish_generating()
    assert lifecycle_manager.state == ModelState.IDLE

    # Step 3: Load Model B (Qwen 7B) -> MUST unload Model A first
    ready_b = await lifecycle_manager.prepare_model("wsdw/qwen2.5-7b-instruct-uncensored")
    assert ready_b is True
    assert lifecycle_manager.state == ModelState.READY
    assert "qwen2.5-7b" in lifecycle_manager.active_model_id

    # Step 4: Explicit unload
    unloaded = await lifecycle_manager.unload_active_model()
    assert unloaded is True
    assert lifecycle_manager.state == ModelState.UNLOADED
    assert lifecycle_manager.active_model_id is None


def test_task_router_tiers():
    """Verify 4-tier task routing logic."""
    # Tier 1: Code detection
    decision_code = task_router.evaluate_task("def quicksort(arr): return arr")
    assert decision_code.tier == "TIER_1_DETERMINISTIC"
    assert "Code" in decision_code.specialist_role
    assert "qwen" in decision_code.target_model_id

    # Tier 1: Creative writing detection
    decision_writing = task_router.evaluate_task("write a story about a cybernetic explorer")
    assert decision_writing.tier == "TIER_1_DETERMINISTIC"
    assert "Writing" in decision_writing.specialist_role
    assert "davidau" in decision_writing.target_model_id

    # Tier 1: Reasoning detection
    decision_reasoning = task_router.evaluate_task("prove that the square root of 2 is irrational step-by-step")
    assert decision_reasoning.tier == "TIER_1_DETERMINISTIC"
    assert "Reasoning" in decision_reasoning.specialist_role
    assert "deepseek" in decision_reasoning.target_model_id

    # Tier 3: Escalation after failure
    decision_retry = task_router.evaluate_task(
        prompt="fix this algorithm bug",
        retry_count=2,
        previous_failure="AssertionError: Expected 42, got -1"
    )
    assert decision_retry.tier == "TIER_3_ESCALATION"
    assert "Deep Coding" in decision_retry.specialist_role
    assert "14b" in decision_retry.target_model_id

    # Tier 4: Cloud gating
    cloud_status = task_router.check_cloud_escalation_eligibility()
    assert cloud_status["requires_user_approval"] is True


@pytest.mark.asyncio
async def test_sequential_workflow_execution():
    """No provider fallback may fabricate completed code without containment."""
    with pytest.raises(PermissionError,match='CODE_EXECUTION_UNAVAILABLE'):
        await sequential_orchestrator.execute_collaborative_workflow(
            task_prompt="Create a robust UUID generator utility in Python with docstrings.")


def test_orchestrator_api_endpoints():
    """Test REST API endpoints via TestClient."""
    from fastapi.testclient import TestClient
    client = TestClient(app, base_url='http://localhost', client=('127.0.0.1', 50000))
    # Authenticate session
    login_resp = client.post('/api/session', headers={'authorization': 'Bearer integration-test-token'})
    assert login_resp.status_code == 200

    # GET /api/orchestrator/catalog
    resp_cat = client.get("/api/orchestrator/catalog")
    assert resp_cat.status_code == 200
    cat_data = resp_cat.json()
    assert "catalog" in cat_data
    assert "host_specs" in cat_data
    assert len(cat_data["catalog"]) >= 8

    # GET /api/orchestrator/lifecycle
    resp_life = client.get("/api/orchestrator/lifecycle")
    assert resp_life.status_code == 200
    life_data = resp_life.json()
    assert "strict_one_active_mode" in life_data
    assert life_data["strict_one_active_mode"] is True

    # POST /api/orchestrator/route
    resp_route = client.post("/api/orchestrator/route", json={
        "prompt": "write a python function to validate email addresses"
    })
    assert resp_route.status_code == 200
    route_data = resp_route.json()
    assert "decision" in route_data
    assert "specialist_role" in route_data["decision"]

    # POST /api/orchestrator/execute
    resp_exec = client.post("/api/orchestrator/execute", json={
        "prompt": "Implement a binary search function"
    })
    assert resp_exec.status_code == 503
    assert resp_exec.json() == {"detail": "CODE_EXECUTION_UNAVAILABLE"}
