"""Phase 0 live smoke test against a running local Ollama daemon.

Starts an isolated Private Agent backend, runs:
1. A live `/api/chat` SSE request to an installed Ollama model.
2. A live `/api/runs` Agent Workspace task that reads a seed file via `read_file`,
   pauses in `WAITING_FOR_APPROVAL` for `write_file`, creates the file only after
   exact-action approval, and verifies the durable `tool_receipts` + SHA-256 digest.

Usage:
    python scripts/smoke_live.py [--model qwen2.5:3b] [--evidence-out path.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OLLAMA_BASE = "http://127.0.0.1:11434"
TERMINAL_STATES = {"COMPLETED", "FAILED", "CANCELLED", "BLOCKED", "PAUSED"}


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def discover_ollama_model(ollama_base: str, requested_model: str | None = None) -> str:
    url = ollama_base.rstrip("/") + "/api/tags"
    try:
        resp = httpx.get(url, timeout=5.0)
        resp.raise_for_status()
    except Exception as exc:
        raise RuntimeError(f"Ollama is not reachable at {url}: {exc}") from exc

    models = resp.json().get("models") or []
    names = [str(m.get("name", "")).strip() for m in models if str(m.get("name", "")).strip()]
    if not names:
        raise RuntimeError(
            f"No local Ollama models found at {url}. Run e.g. 'ollama pull qwen2.5:3b' first."
        )
    if requested_model:
        target = requested_model.removeprefix("ollama/")
        if target in names:
            return target
        raise RuntimeError(
            f"Requested model {target!r} is not installed in Ollama. Installed: {names}"
        )
    return names[0]


def wait_for_health(base_url: str, timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        try:
            resp = httpx.get(f"{base_url}/health", timeout=2.0)
            if resp.status_code == 200:
                return
        except Exception as exc:
            last_err = exc
        time.sleep(0.25)
    raise RuntimeError(f"Backend at {base_url} failed healthcheck within {timeout}s: {last_err}")


def run_chat_smoke(client: httpx.Client, base_url: str, model_id: str) -> dict:
    started = time.monotonic()
    payload = {
        "message": "Reply with the exact token SMOKE_CHAT_OK and nothing else.",
        "model": model_id,
        "mode": "chat",
        "history": [],
    }
    chunks: list[str] = []
    final_payload: dict | None = None
    with client.stream("POST", f"{base_url}/api/chat", json=payload, timeout=120.0) as resp:
        resp.raise_for_status()
        for raw_line in resp.iter_lines():
            if not raw_line or not raw_line.startswith("data: "):
                continue
            event = json.loads(raw_line[6:])
            if event.get("draft"):
                chunks.append(str(event["draft"]))
            if event.get("done"):
                final_payload = event
                break

    if not final_payload:
        raise RuntimeError("Chat SSE stream ended without a done=true payload.")
    final_text = str(final_payload.get("final_response") or final_payload.get("draft") or "").strip()
    if not final_text:
        raise RuntimeError(f"Chat returned empty final_response: {final_payload}")
    return {
        "model": model_id,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "chunk_count": len(chunks),
        "response_preview": final_text[:200],
    }


def _poll_run(client: httpx.Client, base_url: str, run_id: str, wait_states: set[str], timeout: float = 180.0) -> dict:
    deadline = time.monotonic() + timeout
    last_snapshot: dict | None = None
    while time.monotonic() < deadline:
        resp = client.get(f"{base_url}/api/runs/{run_id}", timeout=10.0)
        resp.raise_for_status()
        snapshot = resp.json()
        last_snapshot = snapshot
        if snapshot.get("state") in wait_states:
            return snapshot
        time.sleep(0.35)
    raise TimeoutError(
        f"Run {run_id} did not reach {sorted(wait_states)} within {timeout}s. "
        f"Last state={last_snapshot.get('state') if last_snapshot else 'unknown'} "
        f"blocker={last_snapshot.get('blocker') if last_snapshot else ''}"
    )


def run_workspace_smoke(client: httpx.Client, base_url: str, model_id: str, workspace_dir: Path) -> dict:
    seed_name = "input.txt"
    target_name = "output.txt"
    seed_text = "PHASE0_TOKEN=ALPHA-7391\n"
    (workspace_dir / seed_name).write_text(seed_text, encoding="utf-8", newline="")
    expected_output = seed_text + "VERIFIED_BY=PRIVATE_AGENT\n"

    goal = (
        f"Call read_file with {{\"path\": \"{seed_name}\"}} only (do not pass offset or limit). "
        f"Then call write_file to create \"{target_name}\" containing the exact text read from {seed_name} "
        "followed immediately by \"VERIFIED_BY=PRIVATE_AGENT\\n\". "
        "Do not give a final answer until write_file succeeds."
    )
    cap_resp = client.put(
        f"{base_url}/api/runs/capabilities",
        json={
            "provider": "ollama",
            "model_id": model_id.removeprefix("ollama/"),
            "local_cloud": "local",
            "native_tool_calling": "supported",
            "streaming": "supported",
            "structured_output": "supported",
            "evidence_source": f"Live Ollama /api/tags + /api/chat for {model_id}",
            "verification_status": "configured",
        },
        timeout=10.0,
    )
    cap_resp.raise_for_status()

    started = time.monotonic()
    create_resp = client.post(
        f"{base_url}/api/runs",
        json={
            "goal": goal,
            "model": model_id,
            "routing_policy": "local_only",
            "allow_workspace_content": True,
            "max_model_calls": 10,
            "max_tool_calls": 8,
            "max_seconds": 180,
        },
        timeout=15.0,
    )
    create_resp.raise_for_status()
    run_id = create_resp.json()["id"]

    # Wait until write_file asks for approval (or fail loudly on unexpected terminal state).
    snapshot = _poll_run(
        client,
        base_url,
        run_id,
        wait_states={"WAITING_FOR_APPROVAL"} | TERMINAL_STATES,
        timeout=180.0,
    )
    if snapshot["state"] != "WAITING_FOR_APPROVAL":
        raise RuntimeError(
            f"Expected WAITING_FOR_APPROVAL before write_file, got {snapshot['state']}: "
            f"blocker={snapshot.get('blocker')!r}, observations={snapshot.get('observations')}"
        )

    pending = snapshot.get("pending_action") or {}
    if pending.get("tool") != "write_file":
        raise RuntimeError(f"Expected pending_action tool='write_file', got {pending}")
    if pending.get("arguments", {}).get("path") != target_name:
        raise RuntimeError(f"Expected write_file path={target_name!r}, got {pending.get('arguments')}")

    if (workspace_dir / target_name).exists():
        raise RuntimeError(f"{target_name} existed on disk before approval was granted.")

    read_obs = [obs for obs in snapshot.get("observations", []) if obs.get("tool") == "read_file"]
    if not read_obs or not read_obs[0].get("output", {}).get("verified"):
        raise RuntimeError(f"Expected verified read_file observation before write_file: {snapshot.get('observations')}")

    # Grant exact-action approval.
    approve_resp = client.post(
        f"{base_url}/api/runs/{run_id}/approval",
        json={"approved": True, "action_id": pending["id"]},
        timeout=15.0,
    )
    approve_resp.raise_for_status()

    final_snapshot = _poll_run(client, base_url, run_id, wait_states=TERMINAL_STATES, timeout=180.0)
    if final_snapshot["state"] != "COMPLETED":
        raise RuntimeError(
            f"Expected COMPLETED after approval, got {final_snapshot['state']}: "
            f"blocker={final_snapshot.get('blocker')!r}, failure={final_snapshot.get('failure')}"
        )

    target_file = workspace_dir / target_name
    if not target_file.is_file():
        raise RuntimeError(f"Expected {target_file} to exist after COMPLETED run.")

    actual_bytes = target_file.read_bytes()
    file_sha256 = hashlib.sha256(actual_bytes).hexdigest()

    receipts = final_snapshot.get("tool_receipts") or {}
    receipt = receipts.get(pending["id"])
    if not receipt:
        raise RuntimeError(f"Missing tool receipt for action_id={pending['id']}: {receipts}")

    expected_args_digest = hashlib.sha256(
        json.dumps(pending["arguments"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    ).hexdigest()
    if receipt.get("tool") != "write_file":
        raise RuntimeError(f"Unexpected receipt tool: {receipt}")
    if receipt.get("outcome") != "SUCCEEDED" or receipt.get("verified") is not True:
        raise RuntimeError(f"Receipt was not SUCCEEDED & verified: {receipt}")
    if receipt.get("arguments_digest") != expected_args_digest:
        raise RuntimeError(
            f"Receipt arguments_digest mismatch: {receipt.get('arguments_digest')} != {expected_args_digest}"
        )
    if not isinstance(receipt.get("output_digest"), str) or len(receipt["output_digest"]) != 64:
        raise RuntimeError(f"Invalid receipt output_digest: {receipt}")

    artifacts = final_snapshot.get("artifacts") or []
    write_artifacts = [a for a in artifacts if a.get("path") == target_name]
    if not write_artifacts or write_artifacts[0].get("sha256") != file_sha256:
        raise RuntimeError(f"Run artifact SHA-256 mismatch: artifacts={artifacts}, file_sha256={file_sha256}")

    write_obs = [
        obs for obs in final_snapshot.get("observations", [])
        if obs.get("action_id") == pending["id"]
    ]
    if not write_obs or write_obs[0].get("output", {}).get("sha256") != file_sha256:
        raise RuntimeError(f"Observation SHA-256 mismatch for write_file: {write_obs}")

    actual_text = actual_bytes.decode("utf-8")
    if seed_text.strip() not in actual_text:
        raise RuntimeError(f"Expected seed token {seed_text.strip()!r} inside {target_name}, got: {actual_text!r}")
    return {
        "run_id": run_id,
        "model": model_id,
        "state": final_snapshot["state"],
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "tools_executed": [obs.get("tool") for obs in final_snapshot.get("observations", [])],
        "read_file_verified": True,
        "write_file_action_id": pending["id"],
        "write_file_path": target_name,
        "write_file_content_exact_match": actual_text == expected_output,
        "write_file_contains_seed": seed_text.strip() in actual_text,
        "write_file_sha256": file_sha256,
        "receipt": receipt,
        "final_response_preview": str(final_snapshot.get("final_response") or "")[:200],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Live Phase 0 Ollama smoke test for Private Agent.")
    parser.add_argument("--model", default=os.getenv("PRIVATE_AGENT_SMOKE_MODEL"), help="Installed Ollama model tag.")
    parser.add_argument("--ollama-url", default=DEFAULT_OLLAMA_BASE, help="Local Ollama HTTP base URL.")
    parser.add_argument("--evidence-out", default="", help="Optional JSON file path to record live run evidence.")
    args = parser.parse_args(argv)

    tag = discover_ollama_model(args.ollama_url, args.model)
    model_id = f"ollama/{tag}"
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"

    with tempfile.TemporaryDirectory(prefix="private_agent_live_smoke_") as tmp:
        tmp_path = Path(tmp)
        data_dir = tmp_path / "data"
        memory_dir = tmp_path / "memory"
        workspace_dir = tmp_path / "workspace"
        data_dir.mkdir()
        memory_dir.mkdir()
        workspace_dir.mkdir()

        env = os.environ.copy()
        env.update(
            {
                "PRIVATE_AGENT_DATA_DIR": str(data_dir),
                "PRIVATE_AGENT_MEMORY_DIR": str(memory_dir),
                "PRIVATE_AGENT_WORKSPACE": str(workspace_dir),
                "PRIVATE_AGENT_API_TOKEN": "",
                "PRIVATE_AGENT_HOST_EXECUTION_ENABLED": "false",
            }
        )

        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.api.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            wait_for_health(base_url)
            with httpx.Client() as client:
                session_resp = client.post(f"{base_url}/api/session", timeout=10.0)
                session_resp.raise_for_status()

                chat_result = run_chat_smoke(client, base_url, model_id)
                workspace_result = run_workspace_smoke(client, base_url, model_id, workspace_dir)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)

    report = {
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "ollama_base": args.ollama_url,
        "model": model_id,
        "chat": chat_result,
        "workspace_run": workspace_result,
    }
    if args.evidence_out:
        out_path = Path(args.evidence_out)
        if not out_path.is_absolute():
            out_path = ROOT / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
