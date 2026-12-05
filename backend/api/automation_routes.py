"""Phase 2 API routes: Cron Automations & External Agent Config Importer."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.scheduler.cron_service import automation_service, parse_nl_schedule
from scripts.import_agent import ImportSource, apply_import_plan, build_import_plan

automation_router = APIRouter(prefix="/api", tags=["automations"])


class AutomationParseRequest(BaseModel):
    sentence: str = Field(min_length=2, max_length=500)
    timezone: str = Field(default="UTC", max_length=64)


class AutomationCreateRequest(BaseModel):
    name: str = Field(default="", max_length=120)
    nl_prompt: str = Field(default="", max_length=500)
    prompt: str = Field(default="", max_length=4000)
    cron_expr: str = Field(default="", max_length=80)
    timezone: str = Field(default="UTC", max_length=64)
    bot_id: str = Field(default="chief", max_length=64)
    channel_id: str = Field(default="", max_length=64)
    delivery_target: str = Field(default="local", max_length=40)
    model_id: str = Field(default="ollama/qwen2.5:3b", max_length=160)
    routing_policy: Literal["local_only", "balanced", "nvidia_only", "selected_model", "custom_chain"] = "local_only"
    enabled: bool = True


class AutomationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    prompt: str | None = Field(default=None, max_length=4000)
    cron_expr: str | None = Field(default=None, max_length=80)
    timezone: str | None = Field(default=None, max_length=64)
    bot_id: str | None = Field(default=None, max_length=64)
    channel_id: str | None = Field(default=None, max_length=64)
    enabled: bool | None = None


class ImportRequest(BaseModel):
    source: ImportSource
    source_dir: str = Field(default="", max_length=400)


@automation_router.get("/automations")
async def list_automations():
    return {"automations": automation_service.list_automations()}


@automation_router.post("/automations/parse")
async def parse_automation_sentence(req: AutomationParseRequest):
    try:
        return parse_nl_schedule(req.sentence, default_tz=req.timezone)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@automation_router.post("/automations")
async def create_automation(req: AutomationCreateRequest):
    try:
        created = automation_service.create_automation(
            name=req.name,
            nl_prompt=req.nl_prompt,
            prompt=req.prompt,
            cron_expr=req.cron_expr,
            timezone_name=req.timezone,
            bot_id=req.bot_id,
            channel_id=req.channel_id,
            delivery_target=req.delivery_target,
            model_id=req.model_id,
            routing_policy=req.routing_policy,
            enabled=req.enabled,
        )
        return {"automation": created}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@automation_router.patch("/automations/{automation_id}")
async def update_automation(automation_id: str, req: AutomationUpdateRequest):
    try:
        updated = automation_service.update_automation(automation_id, req.model_dump(exclude_none=True))
        return {"automation": updated}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@automation_router.post("/automations/{automation_id}/toggle")
async def toggle_automation(automation_id: str, enabled: bool | None = None):
    cur = automation_service.get_automation(automation_id)
    if not cur:
        raise HTTPException(status_code=404, detail="Automation not found.")
    next_state = (not cur["enabled"]) if enabled is None else bool(enabled)
    return {"automation": automation_service.update_automation(automation_id, {"enabled": next_state})}


@automation_router.post("/automations/{automation_id}/run")
async def run_automation_now(automation_id: str, wait: bool = False):
    try:
        return await automation_service.trigger_now(automation_id, wait=wait)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None


@automation_router.get("/automations/{automation_id}/history")
async def automation_history(automation_id: str):
    if not automation_service.get_automation(automation_id):
        raise HTTPException(status_code=404, detail="Automation not found.")
    return {"history": automation_service.list_history(automation_id)}


@automation_router.delete("/automations/{automation_id}")
async def delete_automation(automation_id: str):
    if not automation_service.delete_automation(automation_id):
        raise HTTPException(status_code=404, detail="Automation not found.")
    return {"deleted": automation_id}


@automation_router.post("/import/preview")
async def preview_import(req: ImportRequest):
    src = Path(req.source_dir).expanduser() if req.source_dir.strip() else None
    return build_import_plan(req.source, src)


@automation_router.post("/import/apply")
async def apply_import(req: ImportRequest):
    src = Path(req.source_dir).expanduser() if req.source_dir.strip() else None
    plan = build_import_plan(req.source, src)
    if not plan["exists"]:
        raise HTTPException(status_code=404, detail=f"Source directory not found: {plan['source_dir']}")
    result = apply_import_plan(plan)
    return {"plan": plan, "result": result}
