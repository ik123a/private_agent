#!/usr/bin/env python3
"""Headless CLI for Private Agent (runs, bots, channels, REA, automations, doctor)."""
from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import time
from functools import partial
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.paths import workspace_root  # noqa: E402
from backend.core.provider_policy import DEFAULT_NVIDIA_CHAT_MODEL, REASONING_EFFORTS  # noqa: E402


def _http_call(method: str, path: str, body: dict[str, Any] | None = None, *,
               base_url: str, session: SimpleCookie | None = None) -> Any:
    parsed = urlsplit(base_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8002
    headers = {"Content-Type": "application/json"}
    token = os.getenv("PRIVATE_AGENT_API_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if session is not None and "private_agent_session" in session:
        headers["Cookie"] = session["private_agent_session"].OutputString(attrs=[])
    conn = http.client.HTTPConnection(host, port, timeout=30)
    try:
        conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw) if raw.strip().startswith(("{", "[")) else {"raw": raw}
        if resp.status >= 400:
            raise RuntimeError(data.get("detail") or f"HTTP {resp.status}: {raw[:200]}")
        if session is not None and path == "/api/session":
            for name, value in resp.getheaders():
                if name.lower() == "set-cookie":
                    session.load(value)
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


def _terminal_text(message: str) -> str:
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", message)


def _follow_run(call, run: dict) -> None:
    path = f"/api/runs/{UUID(run['id'])}"
    active = {"QUEUED", "PLANNING", "RUNNING", "VERIFYING", "RECOVERING"}
    previous_state = None
    while True:
        state = run["state"]
        if state != previous_state:
            print(_terminal_text(state.replace("_", " ").capitalize()))
            previous_state = state
        if state == "WAITING_FOR_APPROVAL":
            action = run["pending_action"]
            review = None
            if action["tool"].startswith("artifact_"):
                print("Open Agent Workspace to review the artifact source.")
            else:
                try:
                    review = call("GET", path + f"/pending-action/{UUID(action['id'])}")
                except RuntimeError as error:
                    print(_terminal_text(str(error)))
                if review is not None and review.get("id") == action["id"]:
                    print(json.dumps({"tool": review["tool"], "arguments": review["arguments"]}, indent=2))
                else:
                    review = None
            question = ("Type yes to approve, no to reject, or Enter to leave pending: " if review
                        else "Type no to reject, or Enter to leave pending: ")
            answer = input(question).strip().lower()
            if answer != "no" and not (answer == "yes" and review):
                return
            run = call("POST", path + "/approval", {"action_id": action["id"], "approved": answer == "yes"})
        elif state in active:
            time.sleep(0.5)
            run = call("GET", path)
        else:
            for key in ("final_response", "blocker"):
                if run.get(key):
                    print(_terminal_text(run[key]))
            if state == "BLOCKED" and run.get("in_flight"):
                action = run["in_flight"]
                print(json.dumps({"tool": action.get("tool"), "action_id": action.get("id"),
                                  "arguments": action.get("arguments", {})}, indent=2))
            return


def _terminal(args) -> int:
    try:
        url = urlsplit(args.base_url)
        if (url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "::1"}
                or url.username is not None or url.path not in {"", "/"} or url.query or url.fragment):
            raise ValueError("The terminal assistant requires a loopback HTTP server URL.")
        call = partial(_http_call, base_url=args.base_url, session=SimpleCookie())
        if call("POST", "/api/session").get("authenticated") is not True:
            raise RuntimeError("Private Agent did not confirm a session.")
    except (OSError, ValueError, RuntimeError, http.client.HTTPException) as error:
        print(_terminal_text(f"Could not connect to Private Agent. Start it with Start_Agent.bat. {error}"),
              file=sys.stderr)
        return 1

    print("Private Agent terminal")
    commands = ("Enter a task, or use /plan GOAL, /branch ID GOAL, /file PATH, /files, "
                "/clear-files, /evidence ID, /follow ID, /resume ID, /cancel ID, or /quit.")
    print(commands)
    selected_files = []
    while True:
        run_id = None
        try:
            prompt = input("agent> ").strip()
            if prompt.lower() == "/quit":
                return 0
            if not prompt:
                continue
            command, _, value = prompt.partition(" ")
            if command == "/file":
                path = value.strip()
                if not path:
                    print("Use /file followed by a workspace-relative path.")
                elif path not in selected_files and len(selected_files) < 4:
                    selected_files.append(path)
                    print(_terminal_text(f"Selected {path}"))
                else:
                    print("Choose up to four distinct files.")
                continue
            if command == "/files":
                print(_terminal_text("\n".join(selected_files)) if selected_files else "No files selected.")
                continue
            if command == "/clear-files":
                selected_files.clear()
                print("File selection cleared.")
                continue
            if command == "/evidence":
                identifier = str(UUID(value.strip()))
                evidence = call("GET", f"/api/runs/{identifier}/workspace-evidence")
                if evidence.get("run_id") != identifier:
                    raise RuntimeError("The evidence does not match this task.")
                print(json.dumps(evidence["files"], indent=2))
                continue
            if prompt.startswith("/") and command not in {"/plan", "/branch"}:
                if command not in {"/follow", "/resume", "/cancel"}:
                    print(commands)
                    continue
                run_id = str(UUID(value.strip()))
                path = f"/api/runs/{run_id}"
                run = call("GET", path) if command == "/follow" else call("POST", path + command)
            else:
                new_run = {"goal": value.strip() if command == "/plan" else prompt,
                           "mode": "plan" if command == "/plan" else "execute",
                           "model": args.model, "routing_policy": args.policy}
                if selected_files:
                    new_run["workspace_files"] = list(selected_files)
                    new_run["allow_workspace_content"] = args.allow_workspace_content
                if command == "/branch":
                    source, _, goal = value.strip().partition(" ")
                    if not goal.strip():
                        print("Use /branch ID followed by the new goal.")
                        continue
                    new_run.update(source_run_id=str(UUID(source)), goal=goal.strip())
                run = call("POST", "/api/runs", new_run)
                selected_files.clear()
                run_id = run["id"]
                print(f"Run {UUID(run_id)}")
            _follow_run(call, run)
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            if run_id is None:
                print()
                return 0
            print(f"\nDetached. Use /follow {run_id} to check this run.")
        except (OSError, ValueError, RuntimeError, http.client.HTTPException) as error:
            print(_terminal_text(str(error)), file=sys.stderr)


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
    p_run.add_argument("--model", default=DEFAULT_NVIDIA_CHAT_MODEL)
    p_run.add_argument("--policy")
    p_run.add_argument("--reasoning-effort", choices=REASONING_EFFORTS,
                       help="Explicit effort for a selected custom model")
    p_run.add_argument("--max-output-tokens", type=int,
                       help="Provider output-token cap for a selected custom model")
    p_run.add_argument("--no-stream", action="store_true", help="Use a non-streamed provider response")
    p_run.add_argument("--mode", default="execute", choices=["execute", "plan"])
    p_run.add_argument("--from-run", type=UUID, help="Link the new task to a source run ID")
    p_run.add_argument("--workspace-file", action="append", default=[], help="Include a workspace-relative UTF-8 file")
    p_run.add_argument("--allow-workspace-content", action="store_true", help="Allow the chosen provider to receive workspace content")

    terminal = sub.add_parser("terminal", help="Open the interactive terminal assistant")
    terminal.add_argument("--base-url", default=argparse.SUPPRESS)
    terminal.add_argument("--model", default=DEFAULT_NVIDIA_CHAT_MODEL)
    terminal.add_argument("--policy")
    terminal.add_argument("--allow-workspace-content", action="store_true", help="Allow workspace content on tasks with selected files")

    p_rea = sub.add_parser("rea", parents=[shared], help="Inspect a workspace file with REA static analyzer")
    p_rea.add_argument("--path", required=True)
    p_rea.add_argument("--kind", default="auto", choices=["auto", "binary", "strings", "package", "web_capture"])
    p_rea.add_argument("--query", default="")
    p_rea.add_argument("--case", default="")

    p_auto = sub.add_parser("automations", parents=[shared], help="List or parse automations")
    p_auto.add_argument("action", nargs="?", default="list", choices=["list", "parse"])
    p_auto.add_argument("--sentence", default="")

    args = parser.parse_args(argv)
    if args.command in {"run", "terminal"} and args.policy is None:
        provider = args.model.partition("/")[0]
        args.policy = {"ollama": "local_only", "nvidia": "nvidia_only"}.get(provider, "selected_model")

    if args.command == "terminal":
        if args.direct or args.json:
            parser.error("terminal requires an API server and an interactive terminal")
        return _terminal(args)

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
        request = {"goal": args.goal, "model": args.model, "routing_policy": args.policy, "mode": args.mode}
        if args.reasoning_effort is not None:
            request["reasoning_effort"] = args.reasoning_effort
        if args.max_output_tokens is not None:
            request["max_output_tokens"] = args.max_output_tokens
        if args.no_stream:
            request["streaming"] = False
        if args.allow_workspace_content:
            request["allow_workspace_content"] = True
        if args.from_run is not None:
            request["source_run_id"] = str(args.from_run)
        if args.direct:
            from backend.core.runs import RunStore
            store = RunStore()
            if args.workspace_file:
                from backend.core.tool_registry import ToolRegistry
                request["_workspace_file_snapshot"] = ToolRegistry(workspace_root()).workspace_file_snapshot(
                    args.workspace_file, policy=store.policy_loader()
                )
            snap = store.create(**request)
            _emit({"run": store.public_snapshot(snap["id"])}, as_json=args.json)
        else:
            if args.workspace_file:
                request["workspace_files"] = args.workspace_file
            res = _http_call("POST", "/api/runs", request, base_url=args.base_url)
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
