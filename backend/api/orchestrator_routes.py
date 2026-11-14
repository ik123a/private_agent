"""
REST API endpoints for Multi-Model Orchestration, Lifecycle Management,
and Sequential Specialist Collaboration.
"""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from backend.core.model_registry import model_registry
from backend.core.lifecycle_manager import lifecycle_manager
from backend.core.task_router import task_router
from backend.core.sequential_orchestrator import sequential_orchestrator

orchestrator_router = APIRouter(prefix="/api/orchestrator", tags=["Multi-Model Orchestrator"])


class RouteTaskRequest(BaseModel):
    prompt: str
    retry_count: Optional[int] = 0
    previous_failure: Optional[str] = None
    current_model_id: Optional[str] = None


class PrepareModelRequest(BaseModel):
    model_id: str


class ExecuteWorkflowRequest(BaseModel):
    prompt: str
    run_id: Optional[str] = None


@orchestrator_router.get("/catalog")
async def get_model_catalog():
    """Returns the comprehensive 14-field Model Evaluation Matrix with hardware fit."""
    models = await model_registry.detect_installed_models()
    lineup = [m.to_dict() for m in model_registry.get_recommended_lineup()]
    return {
        "catalog": models,
        "recommended_lineup": lineup,
        "host_specs": model_registry.host_specs
    }


@orchestrator_router.get("/lifecycle")
async def get_lifecycle_status():
    """Returns real-time Strict One-Active-Model state and memory telemetry."""
    return lifecycle_manager.get_status()


@orchestrator_router.post("/lifecycle/unload")
async def unload_active_model(force: bool = False):
    """Explicitly unload current model from VRAM and verify deallocation."""
    success = await lifecycle_manager.unload_active_model(force=force)
    return {"success": success, "status": lifecycle_manager.get_status()}


@orchestrator_router.post("/lifecycle/prepare")
async def prepare_model(req: PrepareModelRequest):
    """Enforces Strict One-Active-Model invariant, unloads previous model, and loads target."""
    success = await lifecycle_manager.prepare_model(req.model_id)
    return {"success": success, "status": lifecycle_manager.get_status()}


@orchestrator_router.post("/route")
async def route_task(req: RouteTaskRequest):
    """Evaluate task prompt against the 4-tier routing strategy."""
    active_model = req.current_model_id or lifecycle_manager.active_model_id
    decision = task_router.evaluate_task(
        prompt=req.prompt,
        retry_count=req.retry_count or 0,
        previous_failure=req.previous_failure,
        current_model_id=active_model
    )
    cloud_status = task_router.check_cloud_escalation_eligibility()
    return {
        "decision": {
            "tier": decision.tier,
            "specialist_role": decision.specialist_role,
            "target_model_id": decision.target_model_id,
            "rationale": decision.rationale,
            "estimated_memory_gb": decision.estimated_memory_gb,
            "confidence": decision.confidence
        },
        "cloud_escalation": cloud_status
    }


@orchestrator_router.post("/execute")
async def execute_collaborative_workflow(req: ExecuteWorkflowRequest):
    """Executes the sequential multi-agent collaborative pipeline with structured artifacts."""
    try:
        result = await sequential_orchestrator.execute_collaborative_workflow(
            task_prompt=req.prompt,
            run_id=req.run_id
        )
        return result
    except PermissionError:
        raise HTTPException(status_code=503, detail='CODE_EXECUTION_UNAVAILABLE') from None
    except Exception:
        raise HTTPException(status_code=500, detail='ORCHESTRATION_FAILED') from None
