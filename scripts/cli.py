#!/usr/bin/env python3
"""Headless CLI for Private Agent (runs, bots, channels, REA, automations, doctor)."""
from __future__ import annotations

import argparse
import http.client
import json
import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.paths import workspace_root  # noqa: E402


def _http_call(method: str, path: str, body: dict[str, Any] | None = None, *, base_url: str) -> Any:
    parsed = urlsplit(base_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8002
    headers = {"Content-Type": "application/json"}
    token = os.getenv("PRIVATE_AGENT_API_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    conn = http.client.HTTPConnection(host, port, timeout=30)
    try:
        conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw) if raw.strip().startswith(("{", "[")) else {"raw": raw}
        if resp.status >= 400:
            raise RuntimeError(data.get("detail") or f"HTTP {resp.status}: {raw[:200]}")
        return data
    finally:
        conn.close()


def _emit(payload: Any, *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    elif isinstance(payload, dict):
        for k, v in payload.items():
            if isinstance(v, (list, dict)):
                print(f"{k}: {json.dumps(v)[:180]}")
            else:
                print(f"{k}: {v}")
    else:
        print(payload)


def main(argv: list[str] | None = None) -> int:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--base-url", default=argparse.SUPPRESS)
    shared.add_argument("--direct", action="store_true", default=argparse.SUPPRESS, help="Operate directly on local SQLite stores without HTTP server")
    shared.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Emit JSON output")

    parser = argparse.ArgumentParser(prog="Start_Agent.bat --cli", description="Private Agent headless CLI")
    parser.add_argument("--base-url", default=os.getenv("PRIVATE_AGENT_BASE_URL", "http://127.0.0.1:8002"))
    parser.add_argument("--direct", action="store_true", help="Operate directly on local SQLite stores without HTTP server")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", parents=[shared], help="Run doctor diagnostics")
    sub.add_parser("bots", parents=[shared], help="List configured bots")
    sub.add_parser("channels", parents=[shared], help="List channels")
    sub.add_parser("connectors", parents=[shared], help="List configured connectors")

    p_send = sub.add_parser("send", parents=[shared], help="Send a message to a channel")
    p_send.add_argument("--channel", default="general")
    p_send.add_argument("--message", required=True)
    p_send.add_argument("--wait", action="store_true")

    p_run = sub.add_parser("run", parents=[shared], help="Queue a durable run")
    p_run.add_argument("--goal", required=True)
    p_run.add_argument("--model", default="ollama/qwen2.5:3b")
    p_run.add_argument("--policy", default="local_only")

    p_rea = sub.add_parser("rea", parents=[shared], help="Inspect a workspace file with REA static analyzer")
    p_rea.add_argument("--path", required=True)
    p_rea.add_argument("--kind", default="auto", choices=["auto", "binary", "strings", "package", "web_capture"])
    p_rea.add_argument("--query", default="")
    p_rea.add_argument("--case", default="")

    p_auto = sub.add_parser("automations", parents=[shared], help="List or parse automations")
    p_auto.add_argument("action", nargs="?", default="list", choices=["list", "parse"])
    p_auto.add_argument("--sentence", default="")

    args = parser.parse_args(argv)

    if args.command == "doctor":
        from scripts.doctor import format_table, run_doctor
        results = run_doctor()
        if args.json:
            _emit([r.__dict__ for r in results], as_json=True)
        else:
            print(format_table(results))
        return 1 if any(r.status == "FAIL" for r in results) else 0

    if args.command == "bots":
        if args.direct:
            from backend.core.maus_bot import maus_store
            _emit({"bots": maus_store.list_bots(include_hidden=True)}, as_json=args.json)
        else:
            _emit(_http_call("GET", "/api/bots?include_hidden=true", base_url=args.base_url), as_json=args.json)
        return 0

    if args.command == "channels":
        if args.direct:
            from backend.core.maus_bot import maus_store
            _emit({"channels": maus_store.list_channels()}, as_json=args.json)
        else:
            _emit(_http_call("GET", "/api/channels", base_url=args.base_url), as_json=args.json)
        return 0

    if args.command == "connectors":
        if args.direct:
            from backend.core.connectors import list_connectors
            _emit({"connectors": list_connectors()}, as_json=args.json)
        else:
            _emit(_http_call("GET", "/api/connectors", base_url=args.base_url), as_json=args.json)
        return 0

    if args.command == "send":
        res = _http_call(
            "POST",
            f"/api/channels/{args.channel}/messages",
            {"body_md": args.message, "wait": bool(args.wait)},
            base_url=args.base_url,
        )
        _emit(res, as_json=args.json)
        return 0

    if args.command == "run":
        if args.direct:
            from backend.core.runs import RunStore
            store = RunStore()
            snap = store.create(args.goal, args.model, routing_policy=args.policy)
            _emit({"run": snap}, as_json=args.json)
        else:
            res = _http_call(
                "POST",
                "/api/runs",
                {"goal": args.goal, "model": args.model, "routing_policy": args.policy},
                base_url=args.base_url,
            )
            _emit(res, as_json=args.json)
        return 0

    if args.command == "rea":
        if args.direct:
            from backend.core.rea_tools import extract_strings, inspect_binary, inspect_package, inspect_web_capture
            from backend.core.tool_registry import ToolRegistry
            target = ToolRegistry(workspace_root()).path(args.path)
            kind = args.kind
            if kind == "auto":
                suf = target.suffix.lower()
                kind = "web_capture" if suf in {".har", ".html", ".htm"} else "package" if suf in {".zip", ".apk", ".jar", ".asar", ".js", ".json", ".bin"} else "binary"
            if kind == "binary":
                out = inspect_binary(target)
            elif kind == "strings":
                out = extract_strings(target, query=args.query)
            elif kind == "package":
                out = inspect_package(target)
            else:
                out = inspect_web_capture(target)
            _emit(out, as_json=args.json)
            return 0
        case_res = _http_call("POST", "/api/rea/cases", {"title": args.case or f"CLI {args.path}", "target_path": args.path}, base_url=args.base_url)
        cid = case_res["case"]["id"]
        out = _http_call("POST", f"/api/rea/cases/{cid}/inspect", {"path": args.path, "kind": args.kind, "query": args.query}, base_url=args.base_url)
        _emit(out, as_json=args.json)
        return 0

    if args.command == "automations":
        if args.action == "parse":
            if not args.sentence:
                raise SystemExit("--sentence required with automations parse")
            from backend.scheduler.cron_service import parse_nl_schedule
            _emit(parse_nl_schedule(args.sentence), as_json=args.json)
        elif args.direct:
            from backend.scheduler.cron_service import automation_service
            _emit({"automations": automation_service.list_automations()}, as_json=args.json)
        else:
            _emit(_http_call("GET", "/api/automations", base_url=args.base_url), as_json=args.json)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
