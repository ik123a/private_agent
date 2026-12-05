"""Phase 3 REST routes for REA (Reverse-Engineering Agent) evidence-backed cases & static analysis."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.core.paths import workspace_root
from backend.core.rea_tools import (
    extract_strings,
    inspect_binary,
    inspect_package,
    inspect_web_capture,
    rea_status,
    rea_store,
)
from backend.core.tool_registry import ToolRegistry

rea_router = APIRouter(prefix="/api/rea", tags=["rea"])


class ReaCaseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=160)
    target_path: str = Field(default="", max_length=500)
    target_kind: Literal["binary", "package", "web_capture", "strings", "firmware", "other"] = "binary"
    summary: str = Field(default="", max_length=1000)


class ReaInspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=500)
    kind: Literal["auto", "binary", "strings", "package", "web_capture"] = "auto"
    query: str = Field(default="", max_length=200)
    min_len: int = Field(default=5, ge=4, le=32)
    limit: int = Field(default=80, ge=1, le=200)


def _resolve_workspace_target(rel_or_abs: str):
    reg = ToolRegistry(workspace_root())
    return reg, reg.path(rel_or_abs)


@rea_router.get("/status")
async def get_rea_status():
    return rea_status()


@rea_router.get("/cases")
async def list_rea_cases():
    return {"cases": rea_store.list_cases()}


@rea_router.post("/cases")
async def create_rea_case(req: ReaCaseCreate):
    rel_target = ""
    if req.target_path.strip():
        try:
            reg, resolved = _resolve_workspace_target(req.target_path.strip())
            rel_target = str(resolved.relative_to(reg.root)).replace("\\", "/")
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from None
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from None
    case = rea_store.create_case(
        title=req.title,
        target_path=rel_target,
        target_kind=req.target_kind,
        summary=req.summary,
    )
    return {"case": case}


@rea_router.get("/cases/{case_id}")
async def get_rea_case(case_id: str):
    case = rea_store.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="REA case not found.")
    return {"case": case}


@rea_router.delete("/cases/{case_id}")
async def delete_rea_case(case_id: str):
    if not rea_store.delete_case(case_id):
        raise HTTPException(status_code=404, detail="REA case not found.")
    return {"deleted": case_id}


@rea_router.post("/cases/{case_id}/inspect")
async def inspect_rea_target(case_id: str, req: ReaInspectRequest):
    if not rea_store.get_case(case_id):
        raise HTTPException(status_code=404, detail="REA case not found.")
    try:
        reg, target = _resolve_workspace_target(req.path)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from None
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Target not found in workspace: {req.path}")

    kind = req.kind
    if kind == "auto":
        suf = target.suffix.lower()
        if suf in {".har", ".html", ".htm"}:
            kind = "web_capture"
        elif suf in {".zip", ".apk", ".jar", ".whl", ".asar", ".js", ".mjs", ".cjs", ".ts", ".json", ".bin"}:
            kind = "package"
        elif req.query.strip():
            kind = "strings"
        else:
            kind = "binary"

    try:
        if kind == "binary":
            inspection = inspect_binary(target)
        elif kind == "strings":
            inspection = extract_strings(target, query=req.query, min_len=req.min_len, limit=req.limit)
        elif kind == "package":
            inspection = inspect_package(target)
        else:
            inspection = inspect_web_capture(target)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None

    rel_path = str(target.relative_to(reg.root)).replace("\\", "/")
    updated_case = rea_store.record_inspection(case_id, rel_path=rel_path, result=inspection)
    return {"case": updated_case, "inspection": inspection}
