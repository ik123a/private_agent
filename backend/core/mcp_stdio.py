"""Operator stdio MCP control plane exposing safe read/queue tools over JSON-RPC 2.0."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from backend.core.connectors import list_connectors
from backend.core.maus_bot import MausBotStore, maus_store
from backend.core.paths import workspace_root
from backend.core.rea_tools import ReaStore, inspect_binary, rea_store
from backend.core.runs import RunStore
from backend.core.tool_registry import ToolRegistry
from backend.scheduler.cron_service import AutomationService, automation_service

PROTOCOL_VERSION = "2025-03-26"

TOOLS_CATALOG: list[dict[str, Any]] = [
    {
        "name": "list_bots",
        "description": "List Private Agent bots, handles, models, and routing policies (no secrets).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_channels",
        "description": "List team channels and routing rules.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_connectors",
        "description": "List configured connector statuses (boolean configured flags only).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_automations",
        "description": "List scheduled cron automations.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_rea_cases",
        "description": "List saved REA reverse-engineering cases.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "rea_inspect_binary",
        "description": "Run workspace-scoped static PE/ELF/Mach-O header inspection with evidence and limitations.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "minLength": 1}},
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "create_run",
        "description": "Queue a durable local run (QUEUED); mutating actions still require UI/API approval.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "goal": {"type": "string", "minLength": 1},
                "model": {"type": "string", "default": "ollama/qwen2.5:3b"},
            },
            "required": ["goal"],
            "additionalProperties": False,
        },
    },
]


def _json_text(payload: Any) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}


def handle_rpc_request(
    req: dict[str, Any],
    *,
    maus: MausBotStore | None = None,
    rea: ReaStore | None = None,
    runs: RunStore | None = None,
    autos: AutomationService | None = None,
    ws_root: Path | None = None,
) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP message and return response dict (None for notifications)."""
    method = req.get("method", "")
    req_id = req.get("id")
    if method.startswith("notifications/"):
        return None

    m_store = maus or maus_store
    r_store = rea or rea_store
    a_svc = autos or automation_service
    ws = Path(ws_root) if ws_root else workspace_root()

    try:
        if method == "initialize":
            result = {
                "protocolVersion": PROTOCOL_VERSION,
                "serverInfo": {"name": "private-agent-stdio-mcp", "version": "1.0.0"},
                "capabilities": {"tools": {"listChanged": False}},
            }
        elif method == "tools/list":
            result = {"tools": TOOLS_CATALOG}
        elif method == "tools/call":
            params = req.get("params") or {}
            name = params.get("name", "")
            args = params.get("arguments") or {}
            if name == "list_bots":
                result = _json_text({"bots": m_store.list_bots(include_hidden=True)})
            elif name == "list_channels":
                result = _json_text({"channels": m_store.list_channels()})
            elif name == "list_connectors":
                result = _json_text({"connectors": list_connectors()})
            elif name == "list_automations":
                result = _json_text({"automations": a_svc.list_automations()})
            elif name == "list_rea_cases":
                result = _json_text({"cases": r_store.list_cases()})
            elif name == "rea_inspect_binary":
                target = ToolRegistry(ws).path(str(args.get("path") or ""))
                result = _json_text(inspect_binary(target))
            elif name == "create_run":
                goal = str(args.get("goal") or "").strip()
                model = str(args.get("model") or "ollama/qwen2.5:3b").strip()
                if not model.startswith("ollama/"):
                    raise PermissionError("MCP create_run defaults to local_only Ollama models.")
                run_store = runs or RunStore()
                snap = run_store.create(goal, model, routing_policy="local_only")
                result = _json_text({"run": snap})
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown method: {method}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": result}
    except Exception as exc:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": f"{type(exc).__name__}: {exc}"}}


def main() -> int:
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        try:
            msg = json.loads(text)
        except ValueError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
