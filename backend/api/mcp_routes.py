"""Operator connection controls; tool calls are only through durable approvals."""
import asyncio
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field


class RegisterMCP(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1, max_length=80)
    endpoint: str = Field(min_length=1, max_length=2048)


def build_mcp_router(manager):
    router = APIRouter(prefix='/api/mcp')

    @router.get('/servers')
    async def servers():
        return {'servers': manager.list_servers()}

    @router.post('/servers')
    async def register(request: RegisterMCP):
        try:
            return {'server': manager.register(request.name, request.endpoint)}
        except ValueError as error:
            raise HTTPException(400, str(error)) from None

    @router.post('/servers/{server_id}/connect')
    async def connect(server_id: str):
        try:
            return await manager.connect(server_id)
        except ValueError as error:
            raise HTTPException(400, str(error)) from None
        except (httpx.HTTPError, asyncio.TimeoutError):
            raise HTTPException(502, 'MCP connection failed or timed out.') from None

    @router.get('/servers/{server_id}/tools')
    async def catalogue(server_id: str):
        try:
            return manager.catalogue(server_id)
        except ValueError as error:
            raise HTTPException(400, str(error)) from None

    @router.post('/servers/{server_id}/disconnect')
    async def disconnect(server_id: str):
        await manager.disconnect(server_id)
        return {'status': 'disconnected'}

    @router.delete('/servers/{server_id}')
    async def remove(server_id: str):
        try:
            await manager.remove(server_id)
            return {'status': 'removed'}
        except ValueError as error:
            raise HTTPException(400, str(error)) from None

    return router
