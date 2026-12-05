"""Discord webhook gateway forwarding verified messages into a local MausBot channel."""
from __future__ import annotations

import hmac
import json
import os

from fastapi import APIRouter, HTTPException, Request

from backend.core.credentials import load_settings

discord_router = APIRouter()


@discord_router.post("/webhook/discord")
async def discord_webhook(request: Request):
    settings = load_settings()
    secret = str(settings.get("discordBotToken") or os.getenv("DISCORD_GATEWAY_SECRET") or "").strip()
    if not secret:
        raise HTTPException(status_code=501, detail="Discord event execution is not implemented.")

    provided = request.headers.get("x-discord-secret", "").strip()
    if not provided:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            provided = auth[7:].strip()
    if not provided or not hmac.compare_digest(provided, secret):
        raise HTTPException(status_code=401, detail="Invalid Discord gateway secret.")

    try:
        data = await request.json()
    except (ValueError, json.JSONDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from None

    if isinstance(data, dict) and data.get("type") == 1:
        return {"type": 1}

    text = str((data.get("content") if isinstance(data, dict) else "") or "").strip()
    if not text and isinstance(data, dict):
        opts = ((data.get("data") or {}).get("options")) or []
        if opts and isinstance(opts[0], dict):
            text = str(opts[0].get("value") or "").strip()
    if not text:
        return {"ok": True, "ignored": True, "reason": "Empty message content."}

    channel_id = str(settings.get("settingDiscordChannelId") or "general").strip() or "general"
    from backend.api.team_routes import ChannelMessagePost, post_channel_message
    res = await post_channel_message(
        channel_id,
        ChannelMessagePost(body_md=f"[Discord] {text}", wait=bool(data.get("wait", False))),
    )
    return {"ok": True, "channel_id": channel_id, "run_ids": res.get("run_ids", [])}
