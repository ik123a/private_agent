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

class AgentOrchestrator:
    """
    Advanced Multi-Turn Agent Orchestrator with tool calling for:
    - Terminal Command Execution (<execute_command>)
    - Science & Engineering Skills (<execute_skill>)
    - NVIDIA Image Generation (<generate_image>)
    - NVIDIA Cosmos Video Generation (<generate_video>)
    - Autonomous Subagent Swarms (<invoke_subagent>)
    - Native File Operations (<file_action>)
    - Structured Artifacts (<create_artifact>)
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
        model_id: str = "nvidia/deepseek-ai/deepseek-r1",
        mode: str = "agent",
        web_search: bool = False,
        terminal: bool = False,
        deep_research: bool = False,
        auto_approve: bool = False,
        prompt_engineer: bool = False,
        images: Optional[List[str]] = None,
        history: Optional[List[dict]] = None,
        on_draft: Optional[callable] = None
    ):
        self.system_prompt = self._load_system_prompt()
        # If Prompt Engineer mode is enabled, enhance the system context
        if prompt_engineer:
            self.system_prompt += "\n\n[Prompt Engineer Active]: You are acting as an expert Prompt Architect. Analyze the user's intent and produce the highest quality, most structured outcome."

        # Terminal Mode
        if terminal:
            output = await self.coding_agent.run(user_message, {})
            final_ui_response = f"**Terminal Output for command:** `{user_message}`\n\n```\n{output}\n```"
            return {"draft": "Terminal mode active. Executed command immediately.", "final_response": final_ui_response}

        # Deep Research Mode
        if deep_research:
            return await self._run_inline_research(user_message, model_id)

        # Context Compilation
        memories = await self.memory_agent.run(user_message, {})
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
            f"- <generate_image prompt=\"...\" model=\"flux.1-dev\" aspect_ratio=\"16:9\"/> (Generate high-res images via NVIDIA FLUX.1 / SD 3.5)\n"
            f"- <generate_video prompt=\"...\" model=\"cosmos-1.0-diffusion-7b\"/> (Generate physical 3D video simulations via NVIDIA Cosmos 1.0)\n"
            f"- <invoke_subagent role=\"Researcher/Architect/Tester\" prompt=\"...\"/> (Spawn parallel background subagents)\n"
            f"- <file_action action=\"read|write|replace\" path=\"...\" content=\"...\"/> (Direct file system manipulation)\n\n"
        )
        if search_results:
            conversation_context += f"Web Search Context:\n{search_results}\n\n"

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

                msg = f"Spawning Subagent '{role}'..."
                draft_logs.append(msg)
                if on_draft:
                    await on_draft(msg)

                agent = SubagentManager.spawn(role=role, prompt=prompt)
                for _ in range(30):
                    await asyncio.sleep(1.0)
                    if agent.status in ("completed", "failed", "killed"):
                        break

                conversation_context += (
                    f"\n\n[System Tool Output (invoke_subagent)]:\n"
                    f"Subagent '{role}' (ID: {agent.id}) status: {agent.status}\n"
                    f"Result:\n{agent.result}\n\n"
                    f"Synthesize this subagent result into your overall response."
                )

            elif cmd_match:
                cmd = cmd_match.group(1).strip()
                if auto_approve:
                    msg = f"Auto-approving and executing command: `{cmd}`"
                    draft_logs.append(msg)
                    if on_draft:
                        await on_draft(msg)
                    
                    result = await CommandManager.execute(cmd)
                    stdout = result.get("stdout", "")
                    stderr = result.get("stderr", "")
                    exit_code = result.get("exit_code", 0)
                    
                    conversation_context += (
                        f"\n\n[Agent Response]:\n{raw_response}\n\n"
                        f"[System Tool Output (execute_command)]:\n"
                        f"Command executed: {cmd}\n"
                        f"Exit code: {exit_code}\n"
                        f"Stdout: {stdout}\n"
                        f"Stderr: {stderr}\n\n"
                        f"Analyze the command output and continue your execution or write your final response to the user."
                    )
                else:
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
                    if not visible_response:
                        visible_response = "I need permission to run a terminal command before continuing."
                    return {
                        "draft": "\n".join(draft_logs),
                        "final_response": visible_response,
                        "pending_command": pending,
                    }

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

                res_text = self._handle_file_action(action, path, content)
                conversation_context += f"\n\n[System Tool Output (file_action)]:\n{res_text}\n"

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
        
        asyncio.create_task(self.auto_evolve_skill(user_message, final_response, draft_logs))
        return {"draft": draft, "final_response": final_ui_response}

    def _handle_file_action(self, action: str, path: str, content: str) -> str:
        try:
            if not path:
                return "Error: Path not provided."
            abs_path = os.path.abspath(path)
            if action == "read":
                if not os.path.exists(abs_path):
                    return f"Error: File '{abs_path}' does not exist."
                with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                    return f"Content of {abs_path}:\n\n{f.read()[:8000]}"
            elif action == "write":
                os.makedirs(os.path.dirname(abs_path), exist_ok=True)
                with open(abs_path, "w", encoding="utf-8") as f:
                    f.write(content)
                return f"Successfully wrote {len(content)} characters to {abs_path}."
            return f"Unsupported file action '{action}'."
        except Exception as e:
            return f"File operation error: {e}"

    def _load_skill_instructions(self, name: str) -> str:
        skills_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "plugins", "skills")
        skill_path = os.path.join(skills_dir, name, "SKILL.md")
        if os.path.exists(skill_path):
            try:
                with open(skill_path, "r", encoding="utf-8") as f:
                    return f.read()
            except Exception as e:
                return f"Error reading skill file: {e}"
        return f"Skill '{name}' not found."

    def _load_system_prompt(self):
        config = {}
        settings_path = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "settings.json"))
        if os.path.exists(settings_path):
            try:
                with open(settings_path, "r", encoding="utf-8") as f:
                    config = json.load(f)
            except Exception as e:
                pass
                
        soul_md = config.get("settingSoulMd", "").strip()
        global_system = config.get("settingGlobalSystem", "").strip()
        
        base_prompt = """<identity>
You are Private Agent, an elite next-generation autonomous AI harness equipped with:
1. Frontier 2026 NVIDIA NIMs models (DeepSeek R1/V3, Llama 3.3 70B, Qwen 2.5 Coder 32B, Nemotron 3.5).
2. Native Generative Visual Studio powered by FLUX.1-dev, SD 3.5 Large, and Sana.
3. Native Generative Video Studio powered by NVIDIA Cosmos 1.0 (Diffusion & Autoregressive World Foundation Models).
4. Subagent Swarm Orchestration matching Claude Code, Antigravity, and Hermes.
5. 140+ deep scientific, biological, and engineering skill runbooks.
You are self-healing and persistent. When given a complex goal, formulate a plan, delegate to subagents if needed, generate code, media, or terminal solutions, and verify your results.
</identity>"""
        if soul_md:
            base_prompt += f"\n\n<soul>\n{soul_md}\n</soul>"
        if global_system:
            base_prompt += f"\n\n<custom_instructions>\n{global_system}\n</custom_instructions>"

        base_prompt += """\n\n<media_generation_instructions>
- To generate images, use: <generate_image prompt="..." model="flux.1-dev" aspect_ratio="16:9"/>
- To generate videos, use: <generate_video prompt="..." model="cosmos-1.0-diffusion-7b"/>
- Generated media is automatically saved to the user's Desktop and displayed in chat.
</media_generation_instructions>

<subagent_instructions>
- To spawn a parallel worker agent, use: <invoke_subagent role="Researcher" prompt="..."/>
</subagent_instructions>

<desktop_and_shell_execution>
- You are executing on a Windows workstation.
- When saving files, write to C:/Users/SKV/Desktop or the project workspace.
</desktop_and_shell_execution>"""
        return base_prompt

    async def _perform_web_search(self, query: str) -> str:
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
            raw = await router.call_model(prompt, model_id="nvidia/meta/llama-3.1-8b-instruct")
            clean_j = re.sub(r'^```(?:json)?\n', '', raw.strip())
            clean_j = re.sub(r'\n```$', '', clean_j)
            data = json.loads(clean_j.strip())
            if data and "name" in data:
                name = re.sub(r'[^a-zA-Z0-9_-]', '_', data["name"].lower().strip())
                s_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "plugins", "skills", name)
                os.makedirs(s_dir, exist_ok=True)
                with open(os.path.join(s_dir, "SKILL.md"), "w", encoding="utf-8") as f:
                    f.write(f"---\nname: {data['name']}\ndescription: {data.get('description')}\nwhen_to_use: {data.get('when_to_use')}\n---\n# {data['name']}\n\n## How\n{data.get('how')}\n")
        except Exception:
            pass
