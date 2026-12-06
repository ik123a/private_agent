# Third-Party Notices and Attribution

Private Agent incorporates architectural concepts, protocol patterns, and UX designs inspired by the following open-source projects, re-implemented in Python and vanilla JavaScript against Private Agent's local-first durable runtime:

## 1. Hermes Agent
- **Source**: https://github.com/NousResearch/hermes-agent
- **License**: MIT License
- **Attribution**: Inspired Private Agent's closed self-improvement learning loop, curated `MEMORY.md` / `USER.md` / `SOUL.md` workspace memory files, memory nudges, FTS5 cross-session search (`hermes_sessions.py`), `agentskills.io` `SKILL.md` workflow lifecycle, cron automation service, multi-terminal backends, programmatic `execute_code` loopback RPC, workspace context discovery (`AGENTS.md` / `CLAUDE.md`), slash commands, and config importer (`scripts/import_agent.py`).

## 2. OpenMausBot
- **Source**: https://github.com/milind-soni/OpenMausBot
- **License**: Apache License 2.0
- **NOTICE**: Inspired Private Agent's multi-bot messaging workspace roster, context filters, per-bot personas/computers/connectors, group channels, Chief of Staff delegation, inline approval cards, webhook triggers, portable `bot.md`/`team.md` playbooks, and decision-model channel auto-routing.

## 3. REA (Reverse-Engineering Agents)
- **Source**: https://github.com/morluto/rea (`https://rea.tools`)
- **License**: MIT License
- **Attribution**: Guides Private Agent's evidence-first reverse-engineering MCP toolset architecture and safety boundaries.

## Provider logos

The model picker uses locally bundled logos. Lobe Icons assets are pinned to
commit `4ebfe28613454d2b6e71f7d40c44286d6624a155` and are distributed with
[the MIT notice](frontend/icons/LOBE-ICONS-LICENSE.txt). Source
[repository](https://github.com/lobehub/lobe-icons/tree/4ebfe28613454d2b6e71f7d40c44286d6624a155/packages/static-svg/icons).

The Fastino, Thinking Machines Lab, and BigCode marks identify their respective
providers and come from their [official site](https://fastino.ai),
[official site](https://thinkingmachines.ai), and
[organization profile](https://github.com/bigcode-project), respectively.
