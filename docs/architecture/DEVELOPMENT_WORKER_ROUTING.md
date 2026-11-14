# Development worker routing

2026-11-11. This describes development assistance, not a second execution engine in Private Agent. Product routing remains local-only by default. Existing MCP, artifact and tool-approval boundaries are unchanged.

The user explicitly authorized dividing development tasks across external agents/providers and confirmed that the NVIDIA key is already configured in Hermes. Credentials are read into memory from the configured Windows location, never copied into this repository, command arguments, prompts or reports. No paid fallback was enabled.

## Allocation policy

- Routine tests, documentation and small independent fixes: a verified free/low-cost worker, with a narrow task packet and output/time limits.
- Medium implementation tasks: one capable provider/model, explicit file ownership, disposable copies or proposed patches, and local verification before accepting changes. No shared-file concurrent edits.
- RunEngine, permissions, storage migrations, sandboxing and final integration: coordinator owns the change and review; worker findings are untrusted suggestions.
- Effort is model-specific. Use native reasoning controls only when documented and supported. Low effort for bounded test/doc tasks; higher effort reserved for complex implementation/security reasoning. Do not invent a uniform setting or claim a provider honored an unreported control.
- Begin with synthetic, non-sensitive inputs. Free endpoints may retain/train on prompts. Never send credentials, private user data, histories, vault files or an entire working tree. Tool permission settings do not provide an OS sandbox.
- Cap each probe/task, record its actual result, and disable automatic provider/paid fallback. A timeout is not a completed task or proof of zero quota consumption. Measure useful output and provider usage before claiming savings.

## Observed setup and probes

- OpenCode v2.2.7 is installed. It runs with a fresh XDG profile and private server. The isolated model catalog lists DeepSeek V4.1 Flash Free, GLM-5.3 Flash Free and MiniMax M3.1 Flash Free. All agent actions were denied. The synthetic DeepSeek inference probe exited1 with step_start/error events and no answer. Catalog availability is not working inference; the specific provider error was not retained by that first output filter. No repository files were exposed.
- Hermes is installed. Escalated help worked and exposed one-shot, safe-mode, ignore-rules, reasoning and budget controls. A later config-path query encountered an interrupted source update and attempted dependency preparation. The command was interrupted; no installation repair was authorized or verified. A subsequent process check found no hermes.exe process. Preserve existing installation/update state; do not delete or automatically repair it.
- Hermes's Windows credential file contains NVIDIA_API_KEY; its value was not logged. The Unix-style ~/.hermes/.env location was absent. Official NVIDIA model metadata returned200 and84 model IDs, including deepseek-ai/deepseek-v4.1-flash, minimaxai/minimax-m3.1-flash and z-ai/glm-5.3-flash.
- Direct NVIDIA synthetic lifecycle review (DeepSeek) and approval-test design (MiniMax) each reached a60s read timeout. A different GLM Flash probe used documented reasoning_effort=low and a1024-token cap; it reached a90s read timeout. No usable answers, patches or completed external worker tasks were obtained. Server-side quota/cost for timed-out calls is unknown. No retries or fallback were hidden.
- Antigravity was absent from PATH and two standard install locations. This is a bounded lookup, not proof it is uninstalled everywhere.

Evidence: build/external-worker-probe/{context.json,models.log,review.json,nvidia-catalog.json,nvidia-workers.json,nvidia-glm-low.json,hermes-help.log,hermes-chat-help.log}. These contain no copied credential values. Live inference remains UNVERIFIED/BLOCKED by observed timeouts; do not claim functioning external delegation or measured GPT savings.

## Next worker action

Diagnose the NVIDIA inference POST path/queue with a bounded transport check, or use a separately authorized healthy provider. Do not blindly repeat expensive timed-out jobs. Resolve the interrupted Hermes installation only with explicit permission for the required repair/install operation. Keep OpenCode private-profile/all-tools-denied settings until a real inference and containment check succeeds. Once a provider works, dispatch one small independent task and verify its result locally before scaling concurrency.

References: [OpenCode models and retention](https://opencode.ai/docs/console/models), [OpenCode permissions](https://opencode.ai/docs/permissions/), [Hermes provider setup](https://hermes-agent.nousresearch.com/docs/integrations/providers), [NVIDIA GLM Flash parameters](https://build.nvidia.com/z-ai/glm-5-3-flash/modelcard), [OpenAI usage guidance](https://learn.chatgpt.com/docs/pricing).

## Schedule estimate

The remaining20-milestone program is a multi-week engineering effort. A rough planning range is6–12+ weeks of focused implementation and verification, not a delivery guarantee or measured throughput estimate. Real sandbox enforcement, Windows packaging, external integrations/live tests and security reviews are major uncertainties. Re-estimate after M1–M7 acceptance and after a worker actually produces verified useful output; do not claim a speedup from failed probes.
