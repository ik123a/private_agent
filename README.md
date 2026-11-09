# Private Agent · local assistant prototype

This repository combines a FastAPI backend, model routing/orchestration, local memory/document helpers, a command approval manager, media tools and a bundled skill collection. It includes Windows packaging scripts. This audit did not start the assistant, contact model providers, execute terminal tools, build an executable or open personal documents/media.

```mermaid
flowchart LR
    UI[Local assistant interface] --> API[FastAPI backend]
    API --> ORCH[Agent orchestrator]
    ORCH --> ROUTER[Configured model router]
    ORCH --> MEMORY[Local memory helpers]
    ORCH --> TOOLS[Command and skill tools]
    TOOLS --> PENDING[Pending command approval state]
    API --> PLUGIN[Plugin startup discovery]
```

## Source boundaries

`backend/api/main.py` constructs the orchestrator/plugin manager and starts scheduler/plugin discovery on application startup. The plugin manager discovers local skills and downloads configured repositories only when `PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS=true`; dependency auto-install is disabled there. Startup may seed local documents.

`backend/core/orchestrator.py` routes chat/tool work, while `backend/core/command_manager.py` stores pending requests and handles explicit approval/rejection. Its command allowlist includes Python, package managers, file deletion and process tools: a successful validation is not a sandbox or a guarantee that an approved command is harmless. The orchestrator also has a terminal-mode path; the complete command authorization boundary was not verified end to end.

The API source currently hardcodes wildcard allowed origins despite a comment describing an environment setting. Review authentication/CORS, tool permissions, plugin download/extraction and file-access boundaries before exposing the local backend. Existing provider configuration, documents, plugin science examples and personal media were not used as test inputs.

## Verification · 2026-11-09

Six offline assertions passed on the actual command-manager module: creating/finding/rejecting a pending request, removing rejected state, rejecting empty/chained input and accepting a basic echo request. `execute` and `approve` were never invoked. This proves only those in-memory/validation examples; it does not prove shell security or agent runtime behavior.

The existing `test_rate_limit.py` changes directory to an author's absolute Desktop path before imports, so it was reviewed but not run against user files. `build.py` may install PyInstaller and bundle the backend; it was read but not executed. Requirements remain unpinned. No dependency install, API startup, packaged build, provider response, screenshot or performance result is claimed.

For further work, create an isolated environment, review `requirements.txt`/startup side effects and add tests using temporary workspaces and fake providers. Preserve bundled skill licenses/provenance and personal data boundaries when preparing a distributable package.
