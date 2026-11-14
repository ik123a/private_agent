---
layout: ../../layouts/Doc.astro
title: Installation
description: Verified installation steps for Private Agent on Windows — requirements, setup, first launch and configuration.
---

# Installation

These steps are the ones the repository itself ships and exercises
(`Start_Agent.bat`, `backend/api/main.py`, `requirements.txt`). The source
repository is currently **private pending release** — this guide documents
the verified process so it is ready the day the repository is published, and
so the release can be checked against it.

## Requirements

| Requirement | Detail |
|---|---|
| OS | Windows 10 or 11 (the tested platform) |
| Python | 3.10 or newer, with `pip` |
| Git | To obtain the source when it is published |
| Models | Ollama (optional, for local models) or a cloud provider account + API key |
| Hardware | No GPU required for cloud models; local models depend on the model you choose |

## Install from source

```powershell
# from the repository root
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

`requirements.txt` declares compatibility ranges (for example
`fastapi>=0.100,<1`), not a pinned lock file — expect dependency resolution,
not byte-identical installs.

## First launch

```powershell
Start_Agent.bat
```

or directly:

```powershell
.venv\Scripts\python -m backend.api.main
```

The workspace is served at **http://127.0.0.1:8002/** — bound to loopback by
design. The UI, API and storage all live in this one process.

## Configure a model

1. Open **Settings** in the sidebar.
2. Add a provider:
   - **Ollama** — no key needed; select a model you have pulled locally.
   - **Cloud providers** (NVIDIA, OpenAI, Anthropic, custom OpenAI-compatible) — enter credentials; recognized secret fields are protected with Windows DPAPI and never echoed back to the UI.
3. Set the routing policy. **Local-only is the default**; choosing a cloud
   model requires an explicit policy and sends prompt content to that
   provider.

## Optional capabilities (flags)

Two capabilities are **off by default** and opt-in via environment variables
set before launch:

| Variable | Enables |
|---|---|
| `PRIVATE_AGENT_ARTIFACTS_ENABLED=true` | Immutable artifact creation and versioning |
| `PRIVATE_AGENT_PREVIEWS_ENABLED=true` | Restricted artifact previews (separate 127.0.0.2 listener) |

Guest JavaScript in previews runs only in a bounded QuickJS VM. To roll
back: stop the backend, unset the flags, restart — all data is retained.

## Host command execution

Terminal requests exist but host subprocess execution is **disabled unless
you explicitly enable it**. It is not an OS sandbox — do not enable it as a
substitute for the safe typed capabilities.

## Data locations

Conversations, runs, approvals, artifacts, documents, notes, tasks,
schedules and the credential vault are stored locally by the application.
There is no account and no telemetry.

## Troubleshooting

- **"Python not found"** — `Start_Agent.bat` looks for `.venv\Scripts\python.exe`, then `python` on PATH. Create the venv first.
- **Port in use** — the app binds `127.0.0.1:8002`; stop the other process or change the port in `backend/api/main.py`.
- **First Ollama startup is slow** — first offline startup and embedding cache warm-up are expected one-time costs.
- **Frozen `.exe` startup** — packaging via PyInstaller is configured in-repo but unverified on clean machines; prefer source installation for now.
