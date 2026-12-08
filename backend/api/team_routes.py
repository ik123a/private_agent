"""Phase 1 REST & SSE routes: Contexts, Bots, Channels, Chief of Staff Delegation & SSE Fan-in."""
from __future__ import annotations

import asyncio
import json
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from backend.api.run_routes import RunEventResponse, engine as run_engine, store as run_store
from backend.core.credentials import load_settings
from backend.core.maus_bot import DEFAULT_DECISION_MODEL, maus_store
from backend.core.router import router as model_router

team_router = APIRouter(prefix="/api", tags=["team"])
_ACTIVE_CHANNEL_RUNS: dict[str, set[str]] = {}


class ContextCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    icon: str = Field(default="folder", max_length=32)


class ContextUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=60)
    icon: str | None = Field(default=None, max_length=32)


class BotCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    handle: str | None = Field(default=None, max_length=40)
    avatar: str = Field(default="", max_length=40)
    tagline: str = Field(default="", max_length=240)
    color: str | None = Field(default=None, max_length=24)
    provider: str | None = Field(default=None, max_length=40)
    model_id: str | None = Field(default=None, max_length=160)
    routing_policy: Literal["local_only", "balanced", "nvidia_only", "selected_model", "custom_chain"] = "local_only"
    persona_md: str = Field(default="", max_length=12000)
    working_folder: str = Field(default="", max_length=260)
    computer_backend: Literal["host_workspace", "isolated_sandbox", "browser_viewport", "none", "local", "powershell", "docker", "wsl", "ssh", "cloud"] = "host_workspace"
    access_mode: Literal["ask", "full_access", "read_only"] = "ask"
    enabled_toolsets: list[str] = Field(default_factory=list, max_length=20)
    enabled_connectors: list[str] = Field(default_factory=list, max_length=20)
    voice_profile: Literal["browser", "none", "sapi", "openai", "elevenlabs"] = "browser"
    pinned: bool = False
    hidden: bool = False


class BotUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    avatar: str | None = Field(default=None, max_length=40)
    tagline: str | None = Field(default=None, max_length=240)
    color: str | None = Field(default=None, max_length=24)
    provider: str | None = Field(default=None, max_length=40)
    model_id: str | None = Field(default=None, max_length=160)
    routing_policy: Literal["local_only", "balanced", "nvidia_only", "selected_model", "custom_chain"] | None = None
    persona_md: str | None = Field(default=None, max_length=12000)
    working_folder: str | None = Field(default=None, max_length=260)
    computer_backend: Literal["host_workspace", "isolated_sandbox", "browser_viewport", "none", "local", "powershell", "docker", "wsl", "ssh", "cloud"] | None = None
    access_mode: Literal["ask", "full_access", "read_only"] | None = None
    enabled_toolsets: list[str] | None = None
    enabled_connectors: list[str] | None = None
    voice_profile: Literal["browser", "none", "sapi", "openai", "elevenlabs"] | None = None
    memory_notes: str | None = Field(default=None, max_length=12000)
    pinned: bool | None = None
    hidden: bool | None = None
    unread_count: int | None = None
    channel_id: str | None = Field(default=None, max_length=80)


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: Literal["dm", "group"] = "group"
    context_id: str = Field(default="work", max_length=64)
    department: str = Field(default="Workspace", max_length=60)
    shared_instructions_md: str = Field(default="", max_length=8000)
    working_folder: str = Field(default="", max_length=260)
    member_bot_ids: list[str] = Field(default_factory=list, max_length=24)
    lead_bot_id: str = Field(default="", max_length=64)
    responder_rule: Literal["lead", "mentions_only", "auto"] = "auto"
    pinned: bool = False


class ChannelUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    kind: Literal["dm", "group"] | None = None
    context_id: str | None = Field(default=None, max_length=64)
    department: str | None = Field(default=None, max_length=60)
    shared_instructions_md: str | None = Field(default=None, max_length=8000)
    working_folder: str | None = Field(default=None, max_length=260)
    member_bot_ids: list[str] | None = None
    lead_bot_id: str | None = Field(default=None, max_length=64)
    responder_rule: Literal["lead", "mentions_only", "auto"] | None = None
    pinned: bool | None = None
    archived: bool | None = None


class ChannelMemberAdd(BaseModel):
    bot_id: str = Field(min_length=1, max_length=64)


class ChannelMessagePost(BaseModel):
    body_md: str = Field(min_length=1, max_length=20000)
    attachments: list[dict[str, Any]] = Field(default_factory=list, max_length=10)
    allow_workspace_content: bool = False
    include_approach: bool = False
    wait: bool = True
    max_model_calls: int = Field(default=6, ge=1, le=50)
    max_seconds: int = Field(default=120, ge=5, le=1800)


class BotModelSwitch(BaseModel):
    model_id: str = Field(min_length=1, max_length=160)
    provider: str | None = Field(default=None, max_length=40)
    routing_policy: Literal["local_only", "balanced", "nvidia_only", "selected_model", "custom_chain"] | None = None
    channel_id: str | None = Field(default=None, max_length=80)


def _record_model_switch_lines(old_bot: dict[str, Any], updated_bot: dict[str, Any], explicit_channel_id: str | None) -> None:
    if old_bot["model_id"] == updated_bot["model_id"]:
        return
    msg = (
        f"System: @{updated_bot['handle']} switched model from "
        f"`{old_bot['model_id']}` to `{updated_bot['model_id']}`."
    )
    channels = []
    if explicit_channel_id:
        ch = maus_store.get_channel(explicit_channel_id)
        if ch:
            channels.append(ch)
    else:
        for ch in maus_store.list_channels():
            if updated_bot["id"] in ch.get("member_bot_ids", []):
                channels.append(ch)
    for ch in channels:
        maus_store.add_channel_message(
            ch["id"],
            author_type="system",
            author_id="system",
            body_md=msg,
        )
        maus_store.add_message(
            f"channel:{ch['id']}",
            role="system",
            bot_id=updated_bot["id"],
            sender_name="System",
            sender_color=updated_bot["color"],
            model_id=updated_bot["model_id"],
            content=msg,
        )
    maus_store.add_message(
        f"bot:{updated_bot['id']}",
        role="system",
        bot_id=updated_bot["id"],
        sender_name="System",
        sender_color=updated_bot["color"],
        model_id=updated_bot["model_id"],
        content=msg,
    )


def _build_bot_system_prompt(bot: dict[str, Any], channel: dict[str, Any], include_approach: bool = False) -> str:
    parts = [
        f"You are {bot['name']} (@{bot['handle']}).",
        bot.get("persona_md") or bot.get("instructions") or "",
        f"Channel: {channel['name']} ({channel['kind']}).",
        channel.get("shared_instructions_md") or channel.get("instructions") or "",
    ]
    if bot.get("memory_notes"):
        parts.append(f"Bot Notes:\n{bot['memory_notes']}")
    if include_approach:
        parts.append("For a task with a useful method or explanation, begin the final answer text with the Markdown "
                     "heading '### Approach' and one or two sentences about the method, assumptions, or evidence. "
                     "Then give the answer. Omit private reasoning and credentials.")
    return "\n\n".join(p.strip() for p in parts if p and p.strip())


def _format_who_did_what(child_results: dict[str, Any], member_by_role: dict[str, dict[str, Any]]) -> str:
    lines = ["### Who did what"]
    for child in child_results.get("children", []):
        role = child.get("role") or child.get("key") or "worker"
        bot = member_by_role.get(role)
        label = f"@{bot['handle']} ({bot['model_id']})" if bot else role
        summary = (child.get("final_response") or child.get("blocker") or "").strip().splitlines()[0:1]
        excerpt = summary[0][:160] if summary else "No summary returned"
        lines.append(f"- **{label}** [`{child.get('state')}`, run `{child.get('id')[:8]}`]: {excerpt}")
    return "\n".join(lines)


async def _decision_model_caller(prompt: str, model_id: str) -> str:
    return await model_router.call_model(prompt=prompt, model_id=model_id, max_tokens=60)


def _append_bot_channel_message(channel_id: str, bot: dict[str, Any], body_md: str, run_id: str) -> dict[str, Any]:
    saved = maus_store.add_channel_message(
        channel_id,
        author_type="bot",
        author_id=bot["id"],
        run_id=run_id,
        body_md=body_md,
    )
    maus_store.add_message(
        f"channel:{channel_id}",
        role="bot",
        bot_id=bot["id"],
        sender_name=bot["name"],
        sender_color=bot["color"],
        model_id=bot["model_id"],
        content=body_md,
    )
    return saved


async def _execute_durable_channel_turn(
    channel: dict[str, Any],
    req: ChannelMessagePost,
) -> tuple[list[dict[str, Any]], list[str], str, list[dict[str, Any]]]:
    cfg = load_settings()
    decision_model = str(cfg.get("settingDecisionModel") or DEFAULT_DECISION_MODEL)
    nvidia_only = cfg.get("settingRoutingPolicy") == "nvidia_only"
    caller = (_decision_model_caller if cfg.get("settingUseDecisionModel", True)
              and (not nvidia_only or decision_model.startswith("nvidia/")) else None)
    responders, route_reason = await maus_store.decide_channel_responder_async(
        channel["id"],
        req.body_md,
        decision_caller=caller,
        decision_model=decision_model,
    )
    if not responders:
        return [], [], route_reason, []

    members = maus_store.list_channel_members(channel["id"])
    chief = responders[0]
    should_delegate = (
        channel.get("kind") == "group"
        and route_reason != "mention"
        and len(members) >= 2
        and (chief["id"] == "chief" or channel.get("responder_rule") == "lead")
    )
    selected_bots = [*responders, *members] if should_delegate else responders
    if nvidia_only and any(not bot['model_id'].startswith('nvidia/') for bot in selected_bots):
        raise HTTPException(400, 'Choose NVIDIA models for the responding bots while NVIDIA-only routing is enabled.')

    if should_delegate:
        teammates = [m for m in members if m["id"] != chief["id"]]
        if not teammates:
            teammates = members
        parent_budget = max(req.max_model_calls, len(teammates) * 2 + 4)
        parent_run = run_store.create(
            goal=f"[Channel {channel['name']}] Coordinate team response for: {req.body_md}",
            model=chief["model_id"],
            max_model_calls=min(50, parent_budget),
            max_tool_calls=10,
            max_seconds=req.max_seconds,
            routing_policy=chief["routing_policy"],
            allow_workspace_content=req.allow_workspace_content,
            conversation_id=channel["id"],
            _system_prompt=_build_bot_system_prompt(chief, channel, req.include_approach),
        )
        run_store.update(parent_run["id"], state="PAUSED", event="run_paused")

        children: list[dict[str, Any]] = []
        member_by_role: dict[str, dict[str, Any]] = {}
        child_budget_secs = max(10, min(60, req.max_seconds // 2))
        for mate in teammates:
            member_by_role[mate["name"]] = mate
            child, _ = run_store.create_child(
                parent_run["id"],
                key=f"bot-{mate['slug']}",
                role=mate["name"],
                goal=f"Respond from your specialty (@{mate['handle']}) for channel {channel['name']}: {req.body_md}",
                max_model_calls=2,
                max_seconds=child_budget_secs,
                _model=mate["model_id"],
                _routing_policy=mate["routing_policy"],
                _system_prompt=_build_bot_system_prompt(mate, channel, req.include_approach),
            )
            children.append(child)

        run_ids = [parent_run["id"]] + [c["id"] for c in children]
        active_set = _ACTIVE_CHANNEL_RUNS.setdefault(channel["id"], set())
        active_set.update(run_ids)

        async def _finish_delegation() -> dict[str, Any]:
            try:
                for ch_run in children:
                    await run_engine.start(ch_run["id"])
                await asyncio.gather(*(run_engine.wait(ch_run["id"]) for ch_run in children))
                await run_engine.start(parent_run["id"])
                await run_engine.wait(parent_run["id"])
                snap = run_store.get(parent_run["id"])
                child_res = run_store.get_child_results(parent_run["id"])
                final_text = (snap.get("final_response") or snap.get("blocker") or "").strip()
                if not final_text:
                    final_text = "Chief of Staff finished coordinating subagent runs."
                if "who did what" not in final_text.lower():
                    final_text = f"{final_text}\n\n{_format_who_did_what(child_res, member_by_role)}"
                return _append_bot_channel_message(channel["id"], chief, final_text, parent_run["id"])
            finally:
                for rid in run_ids:
                    active_set.discard(rid)

        if req.wait:
            saved_msg = await _finish_delegation()
            return [saved_msg], run_ids, "chief_delegation", responders
        asyncio.create_task(_finish_delegation())
        return [], run_ids, "chief_delegation", responders

    # Direct single/mentioned bot execution via durable /api/runs engine
    created_runs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for bot in responders:
        r = run_store.create(
            goal=f"[Channel {channel['name']} / @{bot['handle']}] {req.body_md}",
            model=bot["model_id"],
            max_model_calls=req.max_model_calls,
            max_tool_calls=10,
            max_seconds=req.max_seconds,
            routing_policy=bot["routing_policy"],
            allow_workspace_content=req.allow_workspace_content,
            conversation_id=channel["id"],
            _system_prompt=_build_bot_system_prompt(bot, channel, req.include_approach),
        )
        created_runs.append((bot, r))

    run_ids = [r["id"] for _, r in created_runs]
    active_set = _ACTIVE_CHANNEL_RUNS.setdefault(channel["id"], set())
    active_set.update(run_ids)

    async def _finish_direct() -> list[dict[str, Any]]:
        try:
            for _, r in created_runs:
                await run_engine.start(r["id"])
            await asyncio.gather(*(run_engine.wait(r["id"]) for _, r in created_runs))
            out = []
            for b, r in created_runs:
                snap = run_store.get(r["id"])
                body = (snap.get("final_response") or snap.get("blocker") or f"Run {r['id']} ended in {snap['state']}.").strip()
                out.append(_append_bot_channel_message(channel["id"], b, body, r["id"]))
            return out
        finally:
            for rid in run_ids:
                active_set.discard(rid)
    if req.wait:
        bot_msgs = await _finish_direct()
        return bot_msgs, run_ids, route_reason, responders
    asyncio.create_task(_finish_direct())
    return [], run_ids, route_reason, responders


# --- Contexts ---
@team_router.get("/contexts")
async def list_contexts():
    return {"contexts": maus_store.list_contexts()}


@team_router.post("/contexts")
async def create_context(payload: ContextCreate):
    try:
        return {"context": maus_store.create_context(payload.name, icon=payload.icon)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@team_router.patch("/contexts/{context_id}")
async def update_context(context_id: str, payload: ContextUpdate):
    try:
        return {"context": maus_store.update_context(context_id, payload.name or "", icon=payload.icon)}
    except KeyError:
        raise HTTPException(404, "Context not found.") from None


@team_router.delete("/contexts/{context_id}")
async def delete_context(context_id: str):
    try:
        if not maus_store.delete_context(context_id):
            raise HTTPException(404, "Context not found.")
        return {"deleted": True, "id": context_id}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


# --- Bots ---
@team_router.get("/bots")
async def list_bots(include_hidden: bool = False):
    return {"bots": maus_store.list_bots(include_hidden=include_hidden)}


@team_router.get("/bots/{bot_id}")
async def get_bot(bot_id: str):
    bot = maus_store.get_bot(bot_id)
    if not bot:
        raise HTTPException(404, "Bot not found.")
    return {"bot": bot}


@team_router.post("/bots")
async def create_bot(payload: BotCreate):
    try:
        bot = maus_store.create_bot(**payload.model_dump())
        return {"bot": bot}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@team_router.patch("/bots/{bot_id}")
async def update_bot(bot_id: str, payload: BotUpdate):
    existing = maus_store.get_bot(bot_id)
    if not existing:
        raise HTTPException(404, "Bot not found.")
    try:
        raw = payload.model_dump()
        channel_id = raw.pop("channel_id", None)
        patch = {k: v for k, v in raw.items() if v is not None}
        updated = maus_store.update_bot(existing["id"], patch)
        _record_model_switch_lines(existing, updated, channel_id)
        return {"bot": updated}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@team_router.post("/bots/{bot_id}/model")
async def switch_bot_model(bot_id: str, payload: BotModelSwitch):
    existing = maus_store.get_bot(bot_id)
    if not existing:
        raise HTTPException(404, "Bot not found.")
    patch: dict[str, Any] = {"model_id": payload.model_id}
    if payload.provider:
        patch["provider"] = payload.provider
    if payload.routing_policy:
        patch["routing_policy"] = payload.routing_policy
    updated = maus_store.update_bot(existing["id"], patch)
    _record_model_switch_lines(existing, updated, payload.channel_id)
    return {"bot": updated}


@team_router.post("/bots/{bot_id}/duplicate")
async def duplicate_bot(bot_id: str):
    try:
        return {"bot": maus_store.duplicate_bot(bot_id)}
    except KeyError:
        raise HTTPException(404, "Bot not found.") from None


@team_router.post("/bots/{bot_id}/hide")
async def hide_bot(bot_id: str, hidden: bool = True):
    try:
        return {"bot": maus_store.update_bot(bot_id, {"hidden": hidden})}
    except KeyError:
        raise HTTPException(404, "Bot not found.") from None


@team_router.post("/bots/{bot_id}/pin")
async def pin_bot(bot_id: str, pinned: bool = True):
    try:
        return {"bot": maus_store.update_bot(bot_id, {"pinned": pinned})}
    except KeyError:
        raise HTTPException(404, "Bot not found.") from None


@team_router.post("/bots/{bot_id}/unread")
async def unread_bot(bot_id: str, unread_count: int = 1):
    try:
        return {"bot": maus_store.update_bot(bot_id, {"unread_count": max(0, unread_count)})}
    except KeyError:
        raise HTTPException(404, "Bot not found.") from None


@team_router.delete("/bots/{bot_id}")
async def delete_bot(bot_id: str):
    if not maus_store.delete_bot(bot_id):
        raise HTTPException(404, "Bot not found.")
    return {"deleted": True, "id": bot_id}


# --- Channels & Members ---
@team_router.get("/channels")
async def list_channels(context_id: str | None = None, include_archived: bool = False):
    return {"channels": maus_store.list_channels(include_archived=include_archived, context_id=context_id)}


@team_router.get("/channels/{channel_id}")
async def get_channel(channel_id: str):
    ch = maus_store.get_channel(channel_id)
    if not ch:
        raise HTTPException(404, "Channel not found.")
    return {"channel": ch, "members": maus_store.list_channel_members(ch["id"])}


@team_router.post("/channels")
async def create_channel(payload: ChannelCreate):
    try:
        ch = maus_store.create_channel(**payload.model_dump())
        return {"channel": ch}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@team_router.patch("/channels/{channel_id}")
async def update_channel(channel_id: str, payload: ChannelUpdate):
    try:
        patch = {k: v for k, v in payload.model_dump().items() if v is not None}
        return {"channel": maus_store.update_channel(channel_id, patch)}
    except KeyError:
        raise HTTPException(404, "Channel not found.") from None
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@team_router.delete("/channels/{channel_id}")
async def delete_channel(channel_id: str):
    if not maus_store.delete_channel(channel_id):
        raise HTTPException(404, "Channel not found.")
    return {"deleted": True, "id": channel_id}


@team_router.get("/channels/{channel_id}/members")
async def list_channel_members(channel_id: str):
    try:
        return {"members": maus_store.list_channel_members(channel_id)}
    except KeyError:
        raise HTTPException(404, "Channel not found.") from None


@team_router.post("/channels/{channel_id}/members")
async def add_channel_member(channel_id: str, payload: ChannelMemberAdd):
    try:
        ch = maus_store.add_channel_member(channel_id, payload.bot_id)
        return {"channel": ch, "members": maus_store.list_channel_members(ch["id"])}
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from None


@team_router.delete("/channels/{channel_id}/members/{bot_id}")
async def remove_channel_member(channel_id: str, bot_id: str):
    try:
        ch = maus_store.remove_channel_member(channel_id, bot_id)
        return {"channel": ch, "members": maus_store.list_channel_members(ch["id"])}
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from None


# --- Channel Messages & SSE Fan-in ---
@team_router.get("/channels/{channel_id}/messages")
async def list_channel_messages(channel_id: str, limit: int = 200):
    ch = maus_store.get_channel(channel_id)
    if not ch:
        raise HTTPException(404, "Channel not found.")
    maus_store.mark_channel_read(ch["id"])
    return {"channel": ch, "messages": maus_store.list_channel_messages(ch["id"], limit=limit)}


@team_router.post("/channels/{channel_id}/messages")
async def post_channel_message(channel_id: str, payload: ChannelMessagePost):
    ch = maus_store.get_channel(channel_id)
    if not ch:
        raise HTTPException(404, "Channel not found.")
    user_msg = maus_store.add_channel_message(
        ch["id"],
        author_type="user",
        author_id="operator",
        body_md=payload.body_md,
        attachments=payload.attachments,
    )
    maus_store.add_message(
        f"channel:{ch['id']}",
        role="user",
        sender_name="You",
        sender_color="#38bdf8",
        content=payload.body_md,
    )
    try:
        bot_messages, run_ids, route_reason, responders = await _execute_durable_channel_turn(ch, payload)
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    return {
        "channel_id": ch["id"],
        "user_message": user_msg,
        "bot_messages": bot_messages,
        "run_ids": run_ids,
        "route_reason": route_reason,
        "responders": [{"id": b["id"], "handle": b["handle"], "name": b["name"], "model_id": b["model_id"]} for b in responders],
    }


@team_router.get("/channels/{channel_id}/stream")
async def stream_channel_runs(channel_id: str, request: Request, after: int = 0):
    ch = maus_store.get_channel(channel_id)
    if not ch:
        raise HTTPException(404, "Channel not found.")
    try:
        cursor_floor = max(after, int(request.headers.get("last-event-id", "0")))
    except ValueError:
        raise HTTPException(400, "Invalid event cursor.") from None

    async def generate():
        cursors: dict[str, int] = {}
        active_states = {"QUEUED", "PLANNING", "RUNNING", "VERIFYING", "RECOVERING"}
        while not await request.is_disconnected():
            root_run_ids = list(dict.fromkeys([*maus_store.list_channel_run_ids(ch["id"]), *(_ACTIVE_CHANNEL_RUNS.get(ch["id"]) or ())]))
            all_run_ids: list[str] = []
            seen: set[str] = set()
            for rid in root_run_ids:
                if rid not in seen:
                    seen.add(rid)
                    all_run_ids.append(rid)
                try:
                    snap = run_store.get(rid)
                    for cid in snap.get("child_ids", []):
                        if cid not in seen:
                            seen.add(cid)
                            all_run_ids.append(cid)
                except KeyError:
                    continue

            batch = []
            still_running = bool(_ACTIVE_CHANNEL_RUNS.get(ch["id"]))
            for rid in all_run_ids:
                last_id = cursors.get(rid, cursor_floor)
                events = run_store.event_page(rid, last_id)
                for ev in events:
                    cursors[rid] = max(cursors.get(rid, 0), ev["id"])
                    batch.append(ev)
                try:
                    if run_store.get(rid)["state"] in active_states:
                        still_running = True
                except KeyError:
                    pass

            batch.sort(key=lambda e: e.get("id", 0))
            for ev in batch:
                if await request.is_disconnected():
                    return
                yield f"id: {ev['id']}\ndata: {json.dumps(ev)}\n\n"

            if not batch and not still_running:
                break
            yield ": heartbeat\n\n"
            await asyncio.sleep(0.25)

    return RunEventResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@team_router.get("/packages")
async def get_team_packages():
    from backend.core.team_packages import list_team_packages
    return {"packages": list_team_packages(store=maus_store)}


@team_router.post("/packages/{package_id}/install")
async def install_team_package_route(package_id: str):
    from backend.core.team_packages import install_team_package
    try:
        return install_team_package(package_id, store=maus_store)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
