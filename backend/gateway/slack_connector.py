"""Slack Events API gateway forwarding signed messages into a local MausBot channel."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time

from fastapi import APIRouter, HTTPException, Request

from backend.core.credentials import load_settings

slack_router = APIRouter()


def _verify_slack_signature(signing_secret: str, timestamp: str, signature: str, raw_body: bytes) -> bool:
    if not signing_secret or not timestamp or not signature:
        return False
    try:
        ts_int = int(timestamp)
    except ValueError:
        return False
    if abs(time.time() - ts_int) > 300:
        return False
    base = f"v0:{timestamp}:".encode("utf-8") + raw_body
    expected = "v0=" + hmac.new(signing_secret.encode("utf-8"), base, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


@slack_router.post("/webhook/slack")
async def slack_webhook(request: Request):
    raw_body = await request.body()
    try:
        data = json.loads(raw_body.decode("utf-8") or "{}")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from None

    if isinstance(data, dict) and "challenge" in data:
        return {"challenge": data["challenge"]}

    settings = load_settings()
    secret = str(settings.get("slackSigningSecret") or os.getenv("SLACK_SIGNING_SECRET") or "").strip()
    if not secret:
        raise HTTPException(status_code=501, detail="Slack gateway signing secret not configured.")

    sig = request.headers.get("x-slack-signature", "")
    ts = request.headers.get("x-slack-request-timestamp", "")
    if not _verify_slack_signature(secret, ts, sig, raw_body):
        raise HTTPException(status_code=401, detail="Invalid or expired Slack signature.")

    event = data.get("event") if isinstance(data, dict) else None
    text = str((event or {}).get("text") or (data.get("text") if isinstance(data, dict) else "") or "").strip()
    if not text:
        return {"ok": True, "ignored": True, "reason": "Empty event text."}

    channel_id = str(settings.get("settingSlackChannelId") or "general").strip() or "general"
    from backend.api.team_routes import ChannelMessagePost, post_channel_message
    res = await post_channel_message(
        channel_id,
        ChannelMessagePost(body_md=f"[Slack] {text}", wait=bool(data.get("wait", False))),
    )
    return {"ok": True, "channel_id": channel_id, "run_ids": res.get("run_ids", [])}
