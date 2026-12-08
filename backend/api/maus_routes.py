"""OpenMausBot / MausBot API routes: Bots, Channels/Departments, Routing, Approvals, Webhooks & Playbooks."""
from __future__ import annotations

import json
import re
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from backend.core.command_manager import CommandManager
from backend.core.credentials import load_settings
from backend.core.maus_bot import maus_store
from backend.core.tool_registry import ToolRegistry

maus_router = APIRouter(prefix="/api/maus", tags=["maus"])


class BotCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    slug: str | None = Field(default=None, max_length=40)
    tagline: str = Field(default="", max_length=240)
    color: str | None = Field(default=None, max_length=24)
    model_id: str | None = Field(default=None, max_length=160)
    instructions: str = Field(default="", max_length=8000)
    computer_mode: Literal["host_workspace", "isolated_sandbox", "browser_viewport"] = "host_workspace"
    access_mode: Literal["ask", "full_access", "read_only"] = "ask"
    voice_provider: Literal["browser", "none"] = "browser"
    memory_notes: str = Field(default="", max_length=12000)
    pinned: bool = False


class BotUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    tagline: str | None = Field(default=None, max_length=240)
    color: str | None = Field(default=None, max_length=24)
    model_id: str | None = Field(default=None, max_length=160)
    instructions: str | None = Field(default=None, max_length=8000)
    computer_mode: Literal["host_workspace", "isolated_sandbox", "browser_viewport"] | None = None
    access_mode: Literal["ask", "full_access", "read_only"] | None = None
    voice_provider: Literal["browser", "none"] | None = None
    memory_notes: str | None = Field(default=None, max_length=12000)
    pinned: bool | None = None
    muted: bool | None = None
    unread_count: int | None = None


class ChannelCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    department: str = Field(default="Workspace", max_length=60)
    instructions: str = Field(default="", max_length=8000)
    working_dir: str = Field(default="", max_length=240)
    member_bot_ids: list[str] = Field(default_factory=list, max_length=20)
    lead_bot_id: str = Field(default="", max_length=64)
    responder_mode: Literal["manual", "mention", "auto"] = "auto"
    pinned: bool = False


class ChannelUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    department: str | None = Field(default=None, max_length=60)
    instructions: str | None = Field(default=None, max_length=8000)
    working_dir: str | None = Field(default=None, max_length=240)
    member_bot_ids: list[str] | None = None
    lead_bot_id: str | None = Field(default=None, max_length=64)
    responder_mode: Literal["manual", "mention", "auto"] | None = None
    pinned: bool | None = None
    archived: bool | None = None


class MausSendRequest(BaseModel):
    target_type: Literal["bot", "channel"] = "bot"
    target_id: str = Field(min_length=1, max_length=80)
    message: str = Field(min_length=1, max_length=20000)
    model_override: str | None = Field(default=None, max_length=160)
    run_llm: bool = True
    allow_private_context: bool = False
    include_approach: bool = False


class ApprovalCreateRequest(BaseModel):
    bot_id: str = Field(default="chief", max_length=64)
    channel_id: str | None = Field(default=None, max_length=64)
    thread_key: str = Field(min_length=1, max_length=80)
    action_kind: Literal["shell", "file_write", "external", "question"] = "shell"
    title: str = Field(min_length=1, max_length=240)
    detail: str = Field(default="", max_length=2000)
    action_signature: str = Field(default="", max_length=200)
    payload: dict[str, Any] = Field(default_factory=dict)


class ApprovalDecideRequest(BaseModel):
    decision: Literal["allow", "always_allow", "deny", "answer"]
    answer: str | None = Field(default=None, max_length=2000)


class TriggerCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: Literal["schedule", "webhook"] = "schedule"
    bot_id: str = Field(default="chief", max_length=64)
    channel_id: str | None = Field(default=None, max_length=64)
    prompt: str = Field(min_length=1, max_length=4000)
    interval_minutes: int = Field(default=60, ge=5, le=1440)
    weekdays: list[str] = Field(default_factory=list, max_length=7)
    enabled: bool = True


class PlaybookMarkdownRequest(BaseModel):
    markdown: str = Field(min_length=1, max_length=250000)


def _get_orchestrator():
    from backend.api.main import orchestrator

    return orchestrator


@maus_router.get("/state")
async def get_maus_state():
    return {
        "bots": maus_store.list_bots(),
        "channels": maus_store.list_channels(),
        "pending_approvals": maus_store.list_approvals(status="pending"),
        "triggers": maus_store.list_triggers(),
    }


@maus_router.get("/bots")
async def list_bots():
    return {"bots": maus_store.list_bots()}


@maus_router.post("/bots")
async def create_bot(payload: BotCreateRequest):
    try:
        bot = maus_store.create_bot(**payload.model_dump())
        return {"bot": bot}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@maus_router.patch("/bots/{bot_id}")
async def update_bot(bot_id: str, payload: BotUpdateRequest):
    try:
        patch = {k: v for k, v in payload.model_dump().items() if v is not None}
        return {"bot": maus_store.update_bot(bot_id, patch)}
    except KeyError:
        raise HTTPException(status_code=404, detail="Bot not found.") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@maus_router.post("/bots/{bot_id}/duplicate")
async def duplicate_bot(bot_id: str):
    try:
        return {"bot": maus_store.duplicate_bot(bot_id)}
    except KeyError:
        raise HTTPException(status_code=404, detail="Bot not found.") from None


@maus_router.delete("/bots/{bot_id}")
async def delete_bot(bot_id: str):
    if not maus_store.delete_bot(bot_id):
        raise HTTPException(status_code=404, detail="Bot not found.")
    return {"deleted": True, "id": bot_id}


@maus_router.get("/bots/{bot_id}/computer")
async def inspect_bot_computer(bot_id: str):
    bot = maus_store.get_bot(bot_id)
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found.")
    root = maus_store.get_bot_workspace_dir(bot)
    entries = []
    if root.exists():
        for child in sorted(root.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:40]:
            if child.name.startswith(".git") or child.name in ("node_modules", ".venv", "__pycache__"):
                continue
            entries.append(
                {
                    "name": child.name,
                    "is_dir": child.is_dir(),
                    "size": child.stat().st_size if child.is_file() else 0,
                }
            )
    return {
        "bot_id": bot["id"],
        "computer_mode": bot["computer_mode"],
        "access_mode": bot["access_mode"],
        "workspace_dir": str(root),
        "entries": entries,
    }


@maus_router.get("/bots/{bot_id}/export")
async def export_bot_template(bot_id: str):
    try:
        return maus_store.export_bot_markdown(bot_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Bot not found.") from None


@maus_router.get("/channels")
async def list_channels():
    return {"channels": maus_store.list_channels()}


@maus_router.post("/channels")
async def create_channel(payload: ChannelCreateRequest):
    try:
        return {"channel": maus_store.create_channel(**payload.model_dump())}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@maus_router.patch("/channels/{channel_id}")
async def update_channel(channel_id: str, payload: ChannelUpdateRequest):
    try:
        patch = {k: v for k, v in payload.model_dump().items() if v is not None}
        return {"channel": maus_store.update_channel(channel_id, patch)}
    except KeyError:
        raise HTTPException(status_code=404, detail="Channel not found.") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@maus_router.delete("/channels/{channel_id}")
async def delete_channel(channel_id: str):
    if not maus_store.delete_channel(channel_id):
        raise HTTPException(status_code=404, detail="Channel not found.")
    return {"deleted": True, "id": channel_id}


@maus_router.get("/channels/{channel_id}/export")
async def export_channel_template(channel_id: str):
    try:
        return maus_store.export_channel_markdown(channel_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Channel not found.") from None


@maus_router.get("/threads/{thread_key}")
async def get_thread_messages(thread_key: str, limit: int = 120):
    return {"thread_key": thread_key, "messages": maus_store.list_messages(thread_key, limit=limit)}


@maus_router.delete("/threads/{thread_key}")
async def clear_thread_messages(thread_key: str):
    maus_store.clear_thread(thread_key)
    return {"cleared": True, "thread_key": thread_key}


@maus_router.post("/route-preview")
async def preview_channel_route(channel_id: str, message: str):
    try:
        responders, reason = maus_store.pick_channel_responders(channel_id, message)
        return {
            "route_reason": reason,
            "responders": [{"id": b["id"], "slug": b["slug"], "name": b["name"]} for b in responders],
        }
    except KeyError:
        raise HTTPException(status_code=404, detail="Channel not found.") from None


@maus_router.post("/send")
async def send_to_maus_target(payload: MausSendRequest):
    channel_obj = None
    if payload.target_type == "bot":
        bot = maus_store.get_bot(payload.target_id)
        if not bot:
            raise HTTPException(status_code=404, detail="Bot not found.")
        thread_key = f"bot:{bot['id']}"
        responders = [bot]
        route_reason = "direct_bot"
    else:
        channel_obj = maus_store.get_channel(payload.target_id)
        if not channel_obj:
            raise HTTPException(status_code=404, detail="Channel not found.")
        thread_key = f"channel:{channel_obj['id']}"
        responders, route_reason = maus_store.pick_channel_responders(channel_obj["id"], payload.message)

    if (payload.run_llm and load_settings().get("settingRoutingPolicy") == "nvidia_only"
            and any(not (payload.model_override or bot["model_id"]).startswith("nvidia/") for bot in responders)):
        raise HTTPException(400, "Choose an NVIDIA model for this bot while NVIDIA-only routing is enabled.")

    user_msg = maus_store.add_message(
        thread_key,
        role="user",
        sender_name="You",
        sender_color="#38bdf8",
        content=payload.message,
    )

    bot_messages: list[dict[str, Any]] = []
    created_approvals: list[dict[str, Any]] = []
    if not payload.run_llm:
        return {
            "thread_key": thread_key,
            "route_reason": route_reason,
            "responders": [{"id": b["id"], "slug": b["slug"], "name": b["name"], "model_id": b["model_id"]} for b in responders],
            "user_message": user_msg,
            "bot_messages": [],
            "created_approvals": [],
        }

    prior = [
        {"role": ("user" if m["role"] == "user" else "assistant"), "content": m["content"]}
        for m in maus_store.list_messages(thread_key, limit=24)
        if m["id"] != user_msg["id"] and m["role"] in ("user", "bot")
    ]
    orch = _get_orchestrator()
    for bot in responders:
        maus_store.update_bot(bot["id"], {"status": "idle"})
        chosen_model = payload.model_override or bot["model_id"]
        bot_dir = maus_store.get_bot_workspace_dir(bot)
        persona_block = (
            f"[MausBot Contact Identity]\n"
            f"Name: {bot['name']} (@{bot['slug']})\n"
            f"Tagline: {bot['tagline']}\n"
            f"Computer Environment: {bot['computer_mode']} ({bot_dir})\n"
            f"Access Policy: {bot['access_mode']}\n"
        )
        if bot["instructions"]:
            persona_block += f"Bot Instructions: {bot['instructions']}\n"
        if bot["memory_notes"]:
            persona_block += f"Bot Memory Notes:\n{bot['memory_notes']}\n"
        if channel_obj:
            persona_block += (
                f"\n[Channel Context: {channel_obj['name']} ({channel_obj['department']})]\n"
                f"Channel Instructions: {channel_obj['instructions']}\n"
                f"Routed Reason: {route_reason}\n"
            )
        composed_prompt = f"{persona_block}\n[User Message]\n{payload.message}"
        result = await orch.process_message(
            composed_prompt,
            chosen_model,
            mode="agent",
            auto_approve=(bot["access_mode"] == "full_access"),
            history=prior,
            allow_private_context=payload.allow_private_context,
            include_approach=payload.include_approach,
        )
        final_text = re.sub(r"<think\b[^>]*>.*?(?:</think\s*>|$)", "",
                            result.get("final_response") or "", flags=re.I | re.S).strip()
        approach = result.get("approach")
        msg = maus_store.add_message(
            thread_key,
            role="bot",
            bot_id=bot["id"],
            sender_name=bot["name"],
            sender_color=bot["color"],
            model_id=chosen_model,
            content=final_text or "The selected model returned no answer.",
            card_payload={"approach": approach} if approach else None,
        )
        bot_messages.append(msg)
        pending = result.get("pending_command")
        if pending and isinstance(pending, dict):
            apr = maus_store.create_approval(
                bot_id=bot["id"],
                channel_id=channel_obj["id"] if channel_obj else None,
                thread_key=thread_key,
                action_kind="shell",
                title=f"Run shell command: {pending.get('command', '')[:90]}",
                detail=str(pending.get("command", "")),
                action_signature=f"shell:{pending.get('command', '')[:80]}",
                payload={"command_id": pending.get("id"), "command": pending.get("command")},
            )
            created_approvals.append(apr)

    return {
        "thread_key": thread_key,
        "route_reason": route_reason,
        "responders": [{"id": b["id"], "slug": b["slug"], "name": b["name"], "model_id": b["model_id"]} for b in responders],
        "user_message": user_msg,
        "bot_messages": bot_messages,
        "created_approvals": created_approvals,
    }


@maus_router.get("/approvals")
async def list_approvals(status: str | None = None):
    return {"approvals": maus_store.list_approvals(status=status)}


@maus_router.post("/approvals")
async def create_approval(payload: ApprovalCreateRequest):
    return {"approval": maus_store.create_approval(**payload.model_dump())}


@maus_router.post("/approvals/{approval_id}/decide")
async def decide_approval(approval_id: str, payload: ApprovalDecideRequest):
    try:
        decided = maus_store.decide_approval(approval_id, payload.decision, answer=payload.answer)
    except KeyError:
        raise HTTPException(status_code=404, detail="Approval not found.") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    command_result = None
    cmd_id = (decided.get("payload") or {}).get("command_id")
    if cmd_id:
        if payload.decision in ("allow", "always_allow") and CommandManager.get_pending(cmd_id):
            command_result = await CommandManager.approve(cmd_id)
        elif payload.decision == "deny" and CommandManager.get_pending(cmd_id):
            command_result = CommandManager.reject(cmd_id)
    return {"approval": decided, "command_result": command_result}


@maus_router.get("/triggers")
async def list_triggers():
    return {
        "triggers": maus_store.list_triggers(),
        "runs": maus_store.list_trigger_runs(limit=30),
    }


@maus_router.post("/triggers")
async def create_trigger(payload: TriggerCreateRequest):
    try:
        trig = maus_store.create_trigger(**payload.model_dump())
        thread_key = f"channel:{trig['channel_id']}" if trig.get("channel_id") else f"bot:{trig['bot_id']}"
        bot = maus_store.get_bot(trig["bot_id"])
        maus_store.add_message(
            thread_key,
            role="system",
            bot_id=trig["bot_id"],
            sender_name=bot["name"] if bot else trig["bot_id"],
            sender_color=bot["color"] if bot else "#818cf8",
            content=f"Trigger '{trig['name']}' ({trig['kind']}) configured.",
            card_type="trigger",
            card_payload={k: v for k, v in trig.items() if k != "one_time_secret"},
        )
        return {"trigger": trig}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@maus_router.post("/triggers/{trigger_id}/toggle")
async def toggle_trigger(trigger_id: str, enabled: bool | None = None):
    existing = maus_store.get_trigger(trigger_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Trigger not found.")
    next_state = (not existing["enabled"]) if enabled is None else enabled
    return {"trigger": maus_store.set_trigger_enabled(trigger_id, next_state)}


@maus_router.post("/triggers/{trigger_id}/rotate-secret")
async def rotate_trigger_secret(trigger_id: str):
    try:
        return {"trigger": maus_store.rotate_webhook_secret(trigger_id)}
    except KeyError:
        raise HTTPException(status_code=404, detail="Webhook trigger not found.") from None


@maus_router.post("/triggers/{trigger_id}/run")
async def run_trigger_now(trigger_id: str):
    trig = maus_store.get_trigger(trigger_id)
    if not trig:
        raise HTTPException(status_code=404, detail="Trigger not found.")
    thread_key = f"channel:{trig['channel_id']}" if trig.get("channel_id") else f"bot:{trig['bot_id']}"
    bot = maus_store.get_bot(trig["bot_id"])
    receipt = maus_store.record_trigger_run(
        trigger_id,
        source="manual",
        status="dispatched",
        summary=f"Manual trigger run queued for @{bot['slug'] if bot else trig['bot_id']}: {trig['prompt'][:140]}",
    )
    maus_store.add_message(
        thread_key,
        role="system",
        bot_id=trig["bot_id"],
        sender_name=bot["name"] if bot else trig["bot_id"],
        sender_color=bot["color"] if bot else "#10b981",
        content=receipt["summary"],
        card_type="trigger_run",
        card_payload=receipt,
    )
    return {"trigger": maus_store.get_trigger(trigger_id), "run": receipt}


@maus_router.delete("/triggers/{trigger_id}")
async def delete_trigger(trigger_id: str):
    if not maus_store.delete_trigger(trigger_id):
        raise HTTPException(status_code=404, detail="Trigger not found.")
    return {"deleted": True, "id": trigger_id}


@maus_router.post("/hooks/{slug}")
async def deliver_webhook_trigger(slug: str, request: Request):
    secret = request.headers.get("x-maus-secret", "").strip()
    if not secret:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            secret = auth[7:].strip()
    trig = maus_store.verify_webhook(slug, secret)
    if not trig:
        raise HTTPException(status_code=401, detail="Invalid webhook slug or secret.")
    if not trig["enabled"]:
        raise HTTPException(status_code=409, detail="Trigger is paused.")

    raw_body = (await request.body()).decode("utf-8", errors="replace")[:4000]
    bot = maus_store.get_bot(trig["bot_id"])
    thread_key = f"channel:{trig['channel_id']}" if trig.get("channel_id") else f"bot:{trig['bot_id']}"
    receipt = maus_store.record_trigger_run(
        trig["id"],
        source="webhook",
        status="received",
        summary=f"Webhook '{trig['name']}' delivered to @{bot['slug'] if bot else trig['bot_id']}.",
        payload_excerpt=raw_body,
    )
    maus_store.add_message(
        thread_key,
        role="system",
        bot_id=trig["bot_id"],
        sender_name=bot["name"] if bot else trig["bot_id"],
        sender_color=bot["color"] if bot else "#38bdf8",
        content=f"Webhook received for '{trig['name']}': {trig['prompt'][:160]}",
        card_type="trigger_run",
        card_payload=receipt,
    )
    return {"accepted": True, "trigger_id": trig["id"], "run": receipt}


@maus_router.post("/playbooks/preview")
async def preview_playbook(payload: PlaybookMarkdownRequest):
    return maus_store.preview_playbook_markdown(payload.markdown)


@maus_router.post("/playbooks/import")
async def import_playbook(payload: PlaybookMarkdownRequest):
    try:
        return maus_store.import_playbook_markdown(payload.markdown)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
