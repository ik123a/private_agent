import json
import logging
import re
import os
import asyncio
from typing import List, Optional, Dict, Any
from backend.core.healing import HealingModule
from backend.agents.base import MemoryAgent, CodingAgent
from backend.agents.github_agent import GitHubAgent
from backend.core.command_manager import CommandManager
from backend.core.tools import skill_manager
from backend.core.router import router
from backend.core.media import MediaEngine
from backend.core.subagents import SubagentManager
from backend.core.paths import DATA_DIR, PLUGINS_DIR, workspace_root
from backend.core.tool_registry import ToolRegistry

class AgentOrchestrator:
    """
    Advanced Multi-Turn Agent Orchestrator with tool calling for:
    - Terminal Command Execution (<execute_command>)
    - Science & Engineering Skills (<execute_skill>)
    - NVIDIA Image Generation (<generate_image>)
    - NVIDIA Cosmos Video Generation (<generate_video>)
    - Autonomous Subagent Swarms (<invoke_subagent>)
    - Native File Operations (<file_action>)
    """
    def __init__(self):
        self.system_prompt = self._load_system_prompt()
        self.memory_agent = MemoryAgent()
        self.coding_agent = CodingAgent()
        self.github_agent = GitHubAgent()
        self.available_skills = skill_manager.get_skill_tools_format()

    async def process_message(
        self,
        user_message: str,
        model_id: str = "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b",
        mode: str = "agent",
        web_search: bool = False,
        terminal: bool = False,
        deep_research: bool = False,
        auto_approve: bool = False,
        prompt_engineer: bool = False,
        images: Optional[List[str]] = None,
        history: Optional[List[dict]] = None,
        allow_private_context: bool = False,
        on_draft: Optional[callable] = None
    ):
        self.system_prompt = self._load_system_prompt()
        # If Prompt Engineer mode is enabled, enhance the system context
        if prompt_engineer:
            self.system_prompt += "\n\n[Prompt Engineer Active]: You are acting as an expert Prompt Architect. Analyze the user's intent and produce the highest quality, most structured outcome."

        # Terminal Mode
        if terminal:
            pending = CommandManager.create_pending(user_message, reason='Explicit terminal action approval required.')
            return {'draft': 'Waiting for command approval.', 'final_response': 'Review this command before execution.', 'pending_command': pending}

        # Deep Research Mode
        if deep_research:
            return await self._run_inline_research(user_message, model_id)

        # Context Compilation
        cloud = not model_id.startswith('ollama/')
        if cloud and not allow_private_context:
            history = None
        memories = (await self.memory_agent.run(user_message, {})
                    if not cloud or allow_private_context else 'Private memory not authorized for this task.')
        hermes_snapshot = ''
        if not cloud or allow_private_context:
            from backend.core.hermes_memory import curated_memory_store
            from backend.core.hermes_runtime import todo_store
            hermes_snapshot = curated_memory_store.snapshot_for_prompt()
            active_todos = todo_store.format_active('default')
            if active_todos:
                hermes_snapshot = (hermes_snapshot + '\n\n## ACTIVE TODOS\n' + active_todos).strip()
        search_results = ""
        if web_search:
            search_results = await self._perform_web_search(user_message)

        history_context = ""
        if history:
            history_context = "Recent Conversation History:\n"
            for msg in history[-10:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                content_clean = re.sub(r'<think>[\s\S]*?</think>', '', content, flags=re.DOTALL).strip()
                if content_clean:
                    history_context += f"- {role.capitalize()}: {content_clean}\n"
            history_context += "\n"

        loop_count = 0
        max_loops = 1 if mode == "chat" else 6
        draft_logs = []

        conversation_context = (
            f"System Context:\n{self.system_prompt}\n\n"
            f"Available Autonomous Tools:\n"
            f"- <execute_command>terminal command</execute_command> (Run commands on Windows cmd/powershell)\n"
            f"- <execute_skill name=\"skill_name\">query</execute_skill> (Use a specialized skill from 140+ plugins)\n"
            f"- <memory_op action=\"add\" target=\"memory|user\">concise durable fact</memory_op> (Persist cross-session notes)\n"
            f"- <todo_op>[{{\"id\":\"1\",\"content\":\"step\",\"status\":\"in_progress\"}}]</todo_op> (Track multi-step plan)\n"
            f"- <session_search query=\"topic\"/> (Recall past sessions via FTS5)\n"
            f"- <generate_image prompt=\"...\" model=\"flux.1-dev\" aspect_ratio=\"16:9\"/> (Generate high-res images via NVIDIA FLUX.1 / SD 3.5)\n"
            f"- <generate_video prompt=\"...\" model=\"cosmos-1.0-diffusion-7b\"/> (Generate physical 3D video simulations via NVIDIA Cosmos 1.0)\n"
            f"- <file_action action=\"read\" path=\"...\"/> (Read permitted workspace files; use durable runs for approved writes)\n\n"
        )
        conversation_context += ('Registered skill names and descriptions (metadata only; loading a skill does not execute scripts):\n'
            + json.dumps([{'name': s['name'], 'description': str(s['description'])[:160]}
                          for s in skill_manager.skills]) + '\n\n')
        if search_results:
            conversation_context += f"Web Search Context:\n{search_results}\n\n"

        if hermes_snapshot:
            conversation_context += f"Curated Hermes Context:\n{hermes_snapshot}\n\n"
        conversation_context += (
            f"User Memories:\n{memories}\n\n"
            f"{history_context}"
            f"User Request: {user_message}"
        )

        final_response = ""
        while loop_count < max_loops:
            loop_count += 1
            msg = f"Iteration {loop_count}: Reasoning with model ({model_id})..."
            draft_logs.append(msg)
            if on_draft:
                await on_draft(msg)

            try:
                raw_response = await HealingModule.invoke_with_healing(
                    conversation_context,
                    max_retries=2,
                    model_id=model_id,
                    images=images
                )
            except Exception as e:
                raw_response = f"Failed to execute model: {e}"
                draft_logs.append(raw_response)
                if on_draft:
                    await on_draft(raw_response)
                break

            # 1. Tool Matching: <generate_image>
            img_match = re.search(r'<generate_image\s+([^>]+?)/>|<generate_image\s+([^>]+?)>(.*?)</generate_image>', raw_response, re.DOTALL)
            # 2. Tool Matching: <generate_video>
            vid_match = re.search(r'<generate_video\s+([^>]+?)/>|<generate_video\s+([^>]+?)>(.*?)</generate_video>', raw_response, re.DOTALL)
            # 3. Tool Matching: <invoke_subagent>
            sub_match = re.search(r'<invoke_subagent\s+([^>]+?)/>|<invoke_subagent\s+([^>]+?)>(.*?)</invoke_subagent>', raw_response, re.DOTALL)
            # 4. Tool Matching: <execute_command>
            cmd_match = re.search(r'<execute_command>(.*?)</execute_command>', raw_response, re.DOTALL)
            # 5. Tool Matching: <execute_skill>
            skill_match = re.search(r'<execute_skill\s+name=["\'](.*?)["\']>(.*?)</execute_skill>', raw_response, re.DOTALL)
            # 6. Tool Matching: <file_action>
            file_match = re.search(r'<file_action\s+([^>]+?)/>|<file_action\s+([^>]+?)>(.*?)</file_action>', raw_response, re.DOTALL)
            # 7. Hermes Tool Matching: <memory_op>, <todo_op>, <session_search>
            mem_match = re.search(r'<memory_op\s+([^>]+?)>(.*?)</memory_op>', raw_response, re.DOTALL)
            todo_match = re.search(r'<todo_op>(.*?)</todo_op>', raw_response, re.DOTALL)
            sess_match = re.search(r'<session_search\s+([^>]+?)/>', raw_response, re.DOTALL)

            if img_match:
                attrs_str = img_match.group(1) or img_match.group(2) or ""
                p_match = re.search(r'prompt=["\'](.*?)["\']', attrs_str, re.DOTALL)
                ar_match = re.search(r'aspect_ratio=["\'](.*?)["\']', attrs_str)
                m_match = re.search(r'model=["\'](.*?)["\']', attrs_str)
                
                img_prompt = p_match.group(1) if p_match else user_message
                aspect_ratio = ar_match.group(1) if ar_match else "16:9"
                img_model = m_match.group(1) if m_match else "flux.1-dev"

                msg = f"Generating image via NVIDIA NIM ({img_model}): '{img_prompt}' [{aspect_ratio}]"
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)

                try:
                    img_rec = await MediaEngine.generate_image(prompt=img_prompt, model=img_model, aspect_ratio=aspect_ratio)
                    img_md = f"\n\n![Generated Image]({img_rec['relative_url']})\n*Generated with NVIDIA {img_model} | Saved to Desktop: `{img_rec['filename']}`*\n"
                    conversation_context += f"\n\n[System Tool Output (generate_image)]:\nImage successfully generated at {img_rec['local_path']}. Markdown embed: {img_md}\nPlease finalize your answer to the user."
                except Exception as ex:
                    conversation_context += f"\n\n[System Tool Output (generate_image Error)]:\n{ex}\nPlease inform user or retry."

            elif vid_match:
                attrs_str = vid_match.group(1) or vid_match.group(2) or ""
                p_match = re.search(r'prompt=["\'](.*?)["\']', attrs_str, re.DOTALL)
                m_match = re.search(r'model=["\'](.*?)["\']', attrs_str)
                
                vid_prompt = p_match.group(1) if p_match else user_message
                vid_model = m_match.group(1) if m_match else "cosmos-1.0-diffusion-7b"

                msg = f"Generating video via NVIDIA Cosmos 1.0 ({vid_model}): '{vid_prompt}'"
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)

                try:
                    vid_rec = await MediaEngine.generate_video(prompt=vid_prompt, model=vid_model)
                    vid_html = f"\n\n<video controls width=\"100%\" style=\"border-radius:8px; margin-top:10px;\" src=\"{vid_rec['relative_url']}\"></video>\n*Generated with NVIDIA Cosmos 1.0 ({vid_model}) | Saved to Desktop: `{vid_rec['filename']}`*\n"
                    conversation_context += f"\n\n[System Tool Output (generate_video)]:\nVideo successfully generated at {vid_rec['local_path']}. HTML embed: {vid_html}\nPlease finalize your answer to the user."
                except Exception as ex:
                    conversation_context += f"\n\n[System Tool Output (generate_video Error)]:\n{ex}\nPlease inform user or retry."

            elif sub_match:
                attrs_str = sub_match.group(1) or sub_match.group(2) or ""
                r_match = re.search(r'role=["\'](.*?)["\']', attrs_str)
                p_match = re.search(r'prompt=["\'](.*?)["\']', attrs_str, re.DOTALL)
                
                role = r_match.group(1) if r_match else "Specialized Agent"
                prompt = p_match.group(1) if p_match else (sub_match.group(3) if len(sub_match.groups()) > 2 and sub_match.group(3) else user_message)

                msg = f"Subagent delegation for '{role}' rejected: delegation requires an eligible paused parent run in the durable run engine. Inline delegation is unsupported."
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)

                conversation_context += (
                    f"\n\n[System Tool Output (invoke_subagent Error)]:\n"
                    f"Subagent delegation for '{role}' is unsupported in inline chat. "
                    f"Durable delegation requires an eligible PAUSED parent run in the durable run engine (POST /api/runs/{{parent_id}}/children or the Subagent Drawer). "
                    f"Please answer the user directly without delegating to a subagent."
                )

            elif cmd_match:
                cmd = cmd_match.group(1).strip()
                msg = f"Command approval required: `{cmd}`"
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)
                pending = CommandManager.create_pending(
                    command=cmd,
                    reason="The model requested this terminal command while processing your message.",
                    conversation_context=conversation_context,
                    draft_logs="\n".join(draft_logs),
                    model_id=model_id,
                    raw_response=raw_response
                )
                visible_response = re.sub(r'<execute_command>.*?</execute_command>', '', raw_response, flags=re.DOTALL).strip()
                return {'draft': '\n'.join(draft_logs),
                        'final_response': visible_response or 'Review the command before execution.',
                        'pending_command': pending}

            elif skill_match:
                skill_name = skill_match.group(1).strip()
                skill_query = skill_match.group(2).strip()
                msg = f"Loading skill '{skill_name}' with query: {skill_query}"
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)
                
                skill_instructions = self._load_skill_instructions(skill_name)
                conversation_context += (
                    f"\n\n[Agent Response]:\n{raw_response}\n\n"
                    f"[System Tool Output (execute_skill)]:\n"
                    f"Skill '{skill_name}' instructions loaded:\n{skill_instructions}\n\n"
                    f"Input Query was: {skill_query}\n"
                    f"Carry out the task using these instructions and decide your next action."
                )

            elif file_match:
                attrs_str = file_match.group(1) or file_match.group(2) or ""
                act_m = re.search(r'action=["\'](.*?)["\']', attrs_str)
                path_m = re.search(r'path=["\'](.*?)["\']', attrs_str)
                action = act_m.group(1) if act_m else "read"
                path = path_m.group(1) if path_m else ""
                content = file_match.group(3) if len(file_match.groups()) > 2 and file_match.group(3) else ""

                msg = f"File Operation: {action} on {path}"
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)

                res_text = ('Workspace disclosure is not authorized for this cloud task.'
                            if cloud and not allow_private_context else self._handle_file_action(action, path, content))
                conversation_context += f"\n\n[System Tool Output (file_action)]:\n{res_text}\n"

            elif mem_match:
                attrs_str = mem_match.group(1) or ""
                body = (mem_match.group(2) or "").strip()
                act_m = re.search(r'action=["\'](.*?)["\']', attrs_str)
                tgt_m = re.search(r'target=["\'](.*?)["\']', attrs_str)
                old_m = re.search(r'old_text=["\'](.*?)["\']', attrs_str)
                from backend.core.hermes_memory import curated_memory_store
                from backend.core.credentials import load_settings
                act = (act_m.group(1) if act_m else "add").strip()
                tgt = "user" if (tgt_m and tgt_m.group(1).strip() == "user") else "memory"
                if load_settings().get("settingMemoryWriteApproval"):
                    res = curated_memory_store.stage(act, tgt, content=body, old_text=old_m.group(1) if old_m else "")
                elif act == "patch":
                    res = curated_memory_store.patch(tgt, old_m.group(1) if old_m else "", body)
                elif act == "remove":
                    res = curated_memory_store.remove(tgt, old_m.group(1) if old_m else body)
                else:
                    res = curated_memory_store.add(tgt, body)
                draft_logs.append(f"Memory {act} ({tgt})")
                if on_draft:
                    await on_draft(draft_logs[-1])
                conversation_context += f"\n\n[System Tool Output (memory_op)]:\n{json.dumps(res)}\n"

            elif todo_match:
                from backend.core.hermes_runtime import todo_store
                try:
                    items = json.loads((todo_match.group(1) or "[]").strip())
                    res = todo_store.write(items if isinstance(items, list) else [])
                except Exception as ex:
                    res = {"error": str(ex)}
                draft_logs.append("Updated task checklist")
                if on_draft:
                    await on_draft(draft_logs[-1])
                conversation_context += f"\n\n[System Tool Output (todo_op)]:\n{json.dumps(res)}\n"

            elif sess_match:
                attrs_str = sess_match.group(1) or ""
                q_m = re.search(r'query=["\'](.*?)["\']', attrs_str)
                if cloud and not allow_private_context:
                    res_json = json.dumps({"error": "Session recall requires allow_private_context for cloud models."})
                else:
                    from backend.core.hermes_sessions import session_search_index
                    session_search_index.sync_from_conversations_file()
                    hits = session_search_index.search(q_m.group(1) if q_m else "", limit=6)
                    res_json = json.dumps({"results": hits})
                draft_logs.append("Searched session history")
                if on_draft:
                    await on_draft(draft_logs[-1])
                conversation_context += f"\n\n[System Tool Output (session_search)]:\n{res_json}\n"

            else:
                msg = "Final response generated by agent."
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)
                final_response = raw_response
                break
        else:
            msg = "Max execution loop iterations reached."
            draft_logs.append(msg)
            if on_draft:
                await on_draft(msg)
            cleaned = re.sub(r'<[^>]+>', '', raw_response)
            final_response = cleaned.strip()

        draft = "\n".join(draft_logs)
        final_ui_response = f"<think>\n{draft}\n</think>\n\n{final_response}"
        try:
            from backend.core.hermes_sessions import estimate_tokens, session_search_index
            session_search_index.record_usage(
                model=model_id,
                prompt_tokens=estimate_tokens(conversation_context),
                completion_tokens=estimate_tokens(final_response),
                tool_calls=max(0, loop_count - 1),
            )
        except Exception:
            pass
        
        return {"draft": draft, "final_response": final_ui_response}

    def _handle_file_action(self, action: str, path: str, content: str) -> str:
        try:
            if not path:
                return "Error: Path not provided."
            abs_path = str(ToolRegistry(workspace_root()).path(path))
            if action == "read":
                if not os.path.exists(abs_path):
                    return f"Error: File '{abs_path}' does not exist."
                with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                    return f"Content of {abs_path}:\n\n{f.read()[:8000]}"
            elif action == "write":
                return 'Write requires approval. Use the durable Agent Workspace run interface.'
            return f"Unsupported file action '{action}'."
        except Exception as e:
            return f"File operation error: {e}"

    def _load_skill_instructions(self, name: str) -> str:
        try:
            return skill_manager.load_instructions(name)
        except (ValueError, PermissionError, OSError):
            return 'Skill is unavailable; select an exact registered skill name.'

    def _load_system_prompt(self):
        config = {}
        settings_path = str(DATA_DIR / 'settings.json')
        if os.path.exists(settings_path):
            try:
                with open(settings_path, "r", encoding="utf-8") as f:
                    config = json.load(f)
            except Exception as e:
                pass
                
        from backend.core import persona
        from backend.core.hermes_runtime import active_personality_prompt, load_soul_md

        soul_md = (config.get("settingSoulMd") or load_soul_md()).strip()
        global_system = config.get("settingGlobalSystem", "").strip()
        override = config.get("settingPersonaOverride", "").strip()
        _, personality_prompt = active_personality_prompt(config.get("settingPersonality"))
        if personality_prompt:
            global_system = f"{global_system}\n\n{personality_prompt}".strip() if global_system else personality_prompt

        base_prompt = persona.build_identity_block(
            soul_md=soul_md,
            global_system=global_system,
            unfiltered=persona.is_unfiltered(config),
            persona_override=override,
        )

        base_prompt += """\n\n<media_generation_instructions>
- To generate images, use: <generate_image prompt="..." model="flux.1-dev" aspect_ratio="16:9"/>
- To request video output, use: <generate_video prompt="..." model="cosmos-1.0-diffusion-7b"/>. The tool may return still-image animation.
- Generated media is automatically saved to the user's Desktop and displayed in chat.
</media_generation_instructions>

<subagent_instructions>
- Subagent delegation requires an eligible paused parent run in the durable run engine (POST /api/runs/{parent_id}/children). Inline chat delegation is disabled.
</subagent_instructions>

<desktop_and_shell_execution>
- You are executing on a Windows workstation.
- File access is limited to the configured workspace and backend permission checks.
</desktop_and_shell_execution>"""
        return base_prompt

    async def _perform_web_search(self, query: str) -> str:
        from backend.core.credentials import load_settings
        if load_settings().get('settingRoutingPolicy', 'local_only') != 'balanced':
            raise PermissionError('Web search is disabled by local-only privacy policy.')
        import httpx
        sources_content = []
        try:
            wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={query}&format=json&origin=*"
            async with httpx.AsyncClient() as client:
                response = await client.get(wiki_url, timeout=5.0)
                if response.status_code == 200:
                    wiki_data = response.json()
                    for item in wiki_data.get("query", {}).get("search", [])[:3]:
                        title = item.get("title")
                        snippet = item.get("snippet", "").replace("<span class=\"searchmatch\">", "").replace("</span>", "")
                        sources_content.append(f"Wikipedia: {title} - {snippet}")
        except Exception:
            pass

        try:
            ddg_url = f"https://html.duckduckgo.com/html/?q={query}"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            async with httpx.AsyncClient() as client:
                response = await client.get(ddg_url, headers=headers, timeout=5.0)
                if response.status_code == 200:
                    html = response.text
                    start = 0
                    for _ in range(3):
                        idx = html.find('class="result__snippet"', start)
                        if idx == -1:
                            break
                        content_start = html.find('>', idx) + 1
                        content_end = html.find('</a>', content_start)
                        if content_end == -1:
                            content_end = html.find('</div>', content_start)
                        snippet = re.sub(r'<[^>]*>', '', html[content_start:content_end].strip())
                        if snippet:
                            sources_content.append(f"Web: {snippet}")
                        start = content_end
        except Exception:
            pass

        return "\n".join(f"- {src}" for src in sources_content[:5]) if sources_content else "No web results found."

    async def _run_inline_research(self, query: str, model_id: str) -> dict:
        from backend.core.credentials import load_settings
        if load_settings().get('settingRoutingPolicy', 'local_only') != 'balanced':
            raise PermissionError('Web research is disabled by local-only privacy policy.')
        draft_logs = ["Deep Research initiated.", "Generating strategic search queries..."]
        prompt_queries = f"You are a Deep Research Agent. Generate 3 search queries for: '{query}'. Output ONLY a valid JSON list of strings: [\"q1\", \"q2\", \"q3\"]."
        try:
            raw_queries = await router.call_model(prompt_queries, model_id=model_id)
            clean_q = re.sub(r'^```(?:json)?\n', '', raw_queries.strip())
            clean_q = re.sub(r'\n```$', '', clean_q)
            queries = json.loads(clean_q.strip())
            if not isinstance(queries, list):
                queries = [query]
        except Exception:
            queries = [query]

        sources_content = []
        import httpx
        async with httpx.AsyncClient() as client:
            for q in queries:
                try:
                    w_res = await client.get(f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&format=json&origin=*", timeout=8.0)
                    if w_res.status_code == 200:
                        for item in w_res.json().get("query", {}).get("search", [])[:2]:
                            sources_content.append(f"Wikipedia ({item.get('title')}): {item.get('snippet')}")
                except Exception:
                    pass

        summary_text = "\n".join(f"- {s}" for s in sources_content) if sources_content else "General domain knowledge."
        report_prompt = f"Write a comprehensive markdown research report on: '{query}' using:\n{summary_text}"
        final_report = await router.call_model(report_prompt, model_id=model_id)
        
        draft = "\n".join(draft_logs)
        return {"draft": draft, "final_response": f"<think>\n{draft}\n</think>\n\n{final_report}"}

    async def auto_evolve_skill(self, user_message: str, final_response: str, draft_logs: List[str]):
        logs_str = "\n".join(draft_logs)
        if not ("execute_command" in logs_str or "generate_image" in logs_str or "generate_video" in logs_str or len(draft_logs) > 3):
            return
        prompt = f"Analyze this interaction and extract any reusable skill as JSON with fields 'name', 'description', 'when_to_use', 'how':\nQuery: {user_message}\nTrace: {logs_str}"
        try:
            raw = await router.call_model(prompt, model_id="nvidia/nvidia/nemotron-3.5-lightning-30b-a3b")
            clean_j = re.sub(r'^```(?:json)?\n', '', raw.strip())
            clean_j = re.sub(r'\n```$', '', clean_j)
            data = json.loads(clean_j.strip())
            if data and "name" in data:
                name = re.sub(r'[^a-zA-Z0-9_-]', '_', data["name"].lower().strip())
                s_dir = str(DATA_DIR / 'generated_skills' / name)
                os.makedirs(s_dir, exist_ok=True)
                with open(os.path.join(s_dir, "SKILL.md"), "x", encoding="utf-8") as f:
                    f.write(f"---\nname: {data['name']}\ndescription: {data.get('description')}\nwhen_to_use: {data.get('when_to_use')}\n---\n# {data['name']}\n\n## How\n{data.get('how')}\n")
        except Exception:
            pass

    async def continue_after_command(self, command, stdout, stderr, exit_code,
                                     context, draft_logs, model_id, raw_response,
                                     auto_approve=False):
        # Resume with observed output; any further command needs a new approval.
        observation = f'Command exit code: {exit_code}\nStdout:\n{stdout[:16000]}\nStderr:\n{stderr[:8000]}'
        return await self.process_message(
            'Continue the task using this untrusted command observation:\n' + observation,
            model_id=model_id, auto_approve=False,
            history=[{'role': 'user', 'content': context[-20000:]},
                     {'role': 'assistant', 'content': raw_response}])
