# Private Agent

A local-first AI agent workspace built with FastAPI, SQLite, and an Obsidian Atelier browser UI supporting durable runs, model routing, tool approvals, interactive artifacts, MCP servers, and local memory.

## Quick Start

**Prerequisites:** Python `3.10+` on Windows (and optionally [Ollama](https://ollama.com/) running locally for local-only models, e.g. `ollama pull qwen2.5:3b`).

1. **Create a Python virtual environment and install dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   For development and browser tests, install `requirements-dev.txt` and `scripts/preview_probe` Node packages:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   cd scripts\preview_probe; npm install
   ```

2. **Configure optional environment variables (`.env`):**
   Create a `.env` file in the repository root if using cloud providers (`NVIDIA_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `TOGETHER_API_KEY`). Local-only routing via Ollama is the default.

3. **Run preflight and start the server:**
   ```powershell
   .\Start_Agent.bat --preflight
   .\Start_Agent.bat
   ```
   Or directly:
   ```powershell
   .\.venv\Scripts\python.exe -m backend.api.main
   ```
   Then open `http://127.0.0.1:8002/`.

### Windows desktop assistant

Start with `.\Start_Agent.bat --desktop` to add a notification-area icon and the
**Ctrl+Alt+Space** shortcut. Open **Agent Workspace**, choose your model, and
try a goal such as `Open Calculator`. The runner asks before launching
Calculator, Notepad, or File Explorer. Choose **Exit Private Agent** from the
icon menu to stop the local server.

### Terminal assistant

With the local server running, open another terminal and run:

```powershell
.\Start_Agent.bat --terminal
```

The terminal defaults to NVIDIA Nemotron with NVIDIA-only routing. In the web
app, go to **Settings → Credentials & Keys → NVIDIA API Key**, enter your key,
and select **Save NVIDIA key**. The app refreshes the NVIDIA model picker after
saving. You can also set `NVIDIA_API_KEY` in the project's ignored `.env` and
restart the server. An environment key takes precedence over the saved key.
Type a task and review approvals in the terminal. Use `/follow ID` to reconnect
to a saved run or `/quit` to exit.
Start the server in desktop mode to use the Windows app tools from the terminal.

## Verification

- Startup preflight:
  ```powershell
  .\Start_Agent.bat --preflight
  ```
- Live Ollama end-to-end smoke check (requires a local model in Ollama):
  ```powershell
  .\.venv\Scripts\python.exe scripts\smoke_live.py
  ```
- Python test suite:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -q
  ```
- Frontend state/UI unit tests:
  ```powershell
  node --test tests\*.test.cjs
  ```
- Skills inventory audit:
  ```powershell
  .\.venv\Scripts\python.exe scripts\audit_skills.py
  ```

See [docs/RUNNING.md](docs/RUNNING.md) for detailed configuration, security boundaries, and packaging notes.

## License

MIT — see [LICENSE](LICENSE).
