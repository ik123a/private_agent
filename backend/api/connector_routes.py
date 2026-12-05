"""Phase 4 routes: Connected Apps registry (write-only credentials) & voice profiles."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.core.connectors import configure_connector, list_connectors

connector_router = APIRouter(prefix="/api/connectors", tags=["connectors"])


class ConnectorConfigureRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    credential: str = Field(min_length=1, max_length=2048)


@connector_router.get("")
async def get_connectors():
    return {"connectors": list_connectors()}


@connector_router.post("/{connector_id}/configure")
async def configure_connector_endpoint(connector_id: str, req: ConnectorConfigureRequest):
    try:
        return configure_connector(connector_id, req.credential)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
