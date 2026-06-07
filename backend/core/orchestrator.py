import json
import logging
import re
import os
from typing import List, Optional
from backend.core.healing import HealingModule
from backend.agents.base import MemoryAgent, CodingAgent
from backend.agents.github_agent import GitHubAgent
from backend.core.command_manager import CommandManager
from backend.core.tools import skill_manager
from backend.core.router import router

class AgentOrchestrator:
    def __init__(self):
        self.system_prompt = self._load_system_prompt()
        self.memory_agent = MemoryAgent()
        self.coding_agent = CodingAgent()
        self.github_agent = GitHubAgent()
        # Initialize skills
        self.available_skills = skill_manager.get_skill_tools_format()
        # In a real scenario, this orchestrator would also initialize the MCP client to route tool calls

    async def process_message(
        self,
        user_message: str,
        model_id: str = "nvidia/llama-3.1-8b",
        mode: str = "agent",
        web_search: bool = False,
        terminal: bool = False,
        deep_research: bool = False,
        auto_approve: bool = False,
        history: Optional[List[dict]] = None,
        on_draft: Optional[callable] = None
    ):
        # 1. Check for Direct Terminal Access Mode
        if terminal:
            output = await self.coding_agent.run(user_message, {})
            # Format output nicely for the user
            final_ui_response = f"**Terminal Output for command:** `{user_message}`\n\n```\n{output}\n```"
            return {"draft": "Terminal mode active. Executed command immediately.", "final_response": final_ui_response}

        # 2. Check for Inline Deep Research Mode (PewDiePie / DeepSeek style)
        if deep_research:
            return await self._run_inline_research(user_message, model_id)

        # 3. Retrieve Context
        memories = await self.memory_agent.run(user_message, {})
        
        search_results = ""
        if web_search:
            search_results = await self._perform_web_search(user_message)
        
        # Build history context
        history_context = ""
        if history:
            history_context = "Recent Conversation History:\n"
            for msg in history[-10:]: # last 10 messages for token budget
                role = msg.get("role", "user")
                content = msg.get("content", "")
                
                # Strip out thought logs (<think>...</think>) from history to keep it clean and focused
                content_clean = re.sub(r'<think>[\s\S]*?</think>', '', content, flags=re.DOTALL).strip()
                if content_clean:
                    history_context += f"- {role.capitalize()}: {content_clean}\n"
            history_context += "\n"
        
        loop_count = 0
        max_loops = 1 if mode == "chat" else 5
        draft_logs = []
        
        # 4. Initialize conversation context
        conversation_context = (
            f"System Context:\n{self.system_prompt}\n\n"
            f"Available Tools:\n"
            f"- <execute_command>your terminal command</execute_command> (Run any system command on Windows cmd/powershell)\n"
            f"- <execute_skill name=\"skill_name\">query</execute_skill> (Use a specialized skill from your 140+ science/coding plugins)\n\n"
        )
        if search_results:
            conversation_context += f"Web Search Context (DuckDuckGo/Wikipedia):\n{search_results}\n\n"
            
        conversation_context += (
            f"User Memories:\n{memories}\n\n"
            f"{history_context}"
            f"User Request: {user_message}"
        )
        
        final_response = ""
        while loop_count < max_loops:
            loop_count += 1
            msg = f"Iteration {loop_count}: Sending prompt to model..."
            draft_logs.append(msg)
            if on_draft:
                await on_draft(msg)
            
            try:
                # Call model
                raw_response = await HealingModule.invoke_with_healing(conversation_context, max_retries=2, model_id=model_id)
            except Exception as e:
                raw_response = f"Failed to execute model: {e}"
                draft_logs.append(raw_response)
                if on_draft:
                    await on_draft(raw_response)
                break
                
            # Check for <execute_command>
            cmd_match = re.search(r'<execute_command>(.*?)</execute_command>', raw_response, re.DOTALL)
            # Check for <execute_skill>
            skill_match = re.search(r'<execute_skill\s+name=["\'](.*?)["\']>(.*?)</execute_skill>', raw_response, re.DOTALL)
            
            if cmd_match:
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
                        f"Please analyze the command output and continue your execution or write your final response to the user."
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
                
                # Retrieve skill metadata / instructions
                skill_instructions = self._load_skill_instructions(skill_name)
                
                # Update conversation history with skill instructions
                conversation_context += (
                    f"\n\n[Agent Response]:\n{raw_response}\n\n"
                    f"[System Tool Output (execute_skill)]:\n"
                    f"Skill '{skill_name}' instructions loaded:\n{skill_instructions}\n\n"
                    f"Input Query was: {skill_query}\n"
                    f"Please carry out the task using these instructions and decide your next action."
                )
            else:
                # No tool calls, we have the final answer!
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
            cleaned_response = re.sub(r'<execute_command>.*?</execute_command>', '', raw_response, flags=re.DOTALL)
            cleaned_response = re.sub(r'<execute_skill.*?>.*?</execute_skill>', '', cleaned_response, flags=re.DOTALL)
            final_response = cleaned_response.strip() + "\n\n*(Note: Max execution steps reached. Some commands were not executed.)*"

        # Format thought logs in <think> tags for the UI
        draft = "\n".join(draft_logs)
        final_ui_response = f"<think>\n{draft}\n</think>\n\n{final_response}"
        
        return {"draft": draft, "final_response": final_ui_response}

    async def continue_after_command(
        self,
        command: str,
        stdout: str,
        stderr: str,
        exit_code: int,
        context: str,
        draft_logs_str: str,
        model_id: str,
        raw_response: str,
        auto_approve: bool = False
    ):
        draft_logs = draft_logs_str.split("\n")
        draft_logs.append(f"Command execution complete. Output received.")
        
        # Append output to context
        context += (
            f"\n\n[Agent Response]:\n{raw_response}\n\n"
            f"[System Tool Output (execute_command)]:\n"
            f"Command executed: {command}\n"
            f"Exit code: {exit_code}\n"
            f"Stdout: {stdout}\n"
            f"Stderr: {stderr}\n\n"
            f"Please analyze the command output and continue your execution or write your final response to the user."
        )
        
        loop_count = len([x for x in draft_logs if "Iteration" in x])
        max_loops = 5 # default
        
        final_response = ""
        pending_command = None
        
        while loop_count < max_loops:
            loop_count += 1
            draft_logs.append(f"Iteration {loop_count}: Sending prompt to model with tool output...")
            
            try:
                raw_response = await HealingModule.invoke_with_healing(context, max_retries=2, model_id=model_id)
            except Exception as e:
                raw_response = f"Failed to execute model: {e}"
                draft_logs.append(raw_response)
                break
                
            cmd_match = re.search(r'<execute_command>(.*?)</execute_command>', raw_response, re.DOTALL)
            skill_match = re.search(r'<execute_skill\s+name=["\'](.*?)["\']>(.*?)</execute_skill>', raw_response, re.DOTALL)
            
            if cmd_match:
                cmd = cmd_match.group(1).strip()
                if auto_approve:
                    draft_logs.append(f"Auto-approving and executing command: `{cmd}`")
                    result = await CommandManager.execute(cmd)
                    stdout = result.get("stdout", "")
                    stderr = result.get("stderr", "")
                    exit_code = result.get("exit_code", 0)
                    
                    context += (
                        f"\n\n[Agent Response]:\n{raw_response}\n\n"
                        f"[System Tool Output (execute_command)]:\n"
                        f"Command executed: {cmd}\n"
                        f"Exit code: {exit_code}\n"
                        f"Stdout: {stdout}\n"
                        f"Stderr: {stderr}\n\n"
                        f"Please analyze the command output and continue your execution or write your final response to the user."
                    )
                else:
                    draft_logs.append(f"Command approval required: `{cmd}`")
                    pending_command = CommandManager.create_pending(
                        command=cmd,
                        reason="The model requested this terminal command while processing your message.",
                        conversation_context=context,
                        draft_logs="\n".join(draft_logs),
                        model_id=model_id,
                        raw_response=raw_response
                    )
                    visible_response = re.sub(r'<execute_command>.*?</execute_command>', '', raw_response, flags=re.DOTALL).strip()
                    if not visible_response:
                        visible_response = "I need permission to run another terminal command before continuing."
                    final_response = visible_response
                    break
            elif skill_match:
                skill_name = skill_match.group(1).strip()
                skill_query = skill_match.group(2).strip()
                draft_logs.append(f"Loading skill '{skill_name}' with query: {skill_query}")
                
                skill_instructions = self._load_skill_instructions(skill_name)
                
                context += (
                    f"\n\n[Agent Response]:\n{raw_response}\n\n"
                    f"[System Tool Output (execute_skill)]:\n"
                    f"Skill '{skill_name}' instructions loaded:\n{skill_instructions}\n\n"
                    f"Input Query was: {skill_query}\n"
                    f"Please carry out the task using these instructions and decide your next action."
                )
            else:
                draft_logs.append("Final response generated by agent.")
                final_response = raw_response
                break
        else:
            draft_logs.append("Max execution loop iterations reached.")
            cleaned_response = re.sub(r'<execute_command>.*?</execute_command>', '', raw_response, flags=re.DOTALL)
            cleaned_response = re.sub(r'<execute_skill.*?>.*?</execute_skill>', '', cleaned_response, flags=re.DOTALL)
            final_response = cleaned_response.strip() + "\n\n*(Note: Max execution steps reached. Some commands were not executed.)*"
            
        draft = "\n".join(draft_logs)
        final_ui_response = f"<think>\n{draft}\n</think>\n\n{final_response}"
        
        return {
            "draft": draft,
            "final_response": final_ui_response,
            "pending_command": pending_command
        }

    async def _perform_web_search(self, query: str) -> str:
        import httpx
        sources_content = []
        # Search Wikipedia
        try:
            wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={query}&format=json&origin=*"
            async with httpx.AsyncClient() as client:
                response = await client.get(wiki_url, timeout=5.0)
                if response.status_code == 200:
                    wiki_data = response.json()
                    wiki_results = wiki_data.get("query", {}).get("search", [])[:3]
                    for item in wiki_results:
                        title = item.get("title")
                        snippet = item.get("snippet", "").replace("<span class=\"searchmatch\">", "").replace("</span>", "")
                        sources_content.append(f"Wikipedia: {title} - {snippet}")
        except Exception as e:
            logging.error(f"Wikipedia quick search error: {e}")

        # Search DuckDuckGo HTML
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
                        snippet = html[content_start:content_end].strip()
                        # Clean HTML tags
                        clean_snippet = re.sub(r'<[^>]*>', '', snippet)
                        if clean_snippet:
                            sources_content.append(f"Web: {clean_snippet}")
                        start = content_end
        except Exception as e:
            logging.error(f"DuckDuckGo quick search error: {e}")

        if not sources_content:
            return "No web results found."
        return "\n".join(f"- {src}" for src in sources_content[:5])

    async def _run_inline_research(self, query: str, model_id: str) -> dict:
        draft_logs = ["Deep Research initiated.", "Generating strategic search queries via LLM..."]
        
        # Generate queries
        prompt_queries = f"You are a Deep Research Agent. The user wants a detailed research report on: '{query}'. Generate 3 distinct search terms in a JSON list format that will help gather facts. Output ONLY a valid JSON list of strings, for example: [\"query1\", \"query2\", \"query3\"]."
        try:
            raw_queries = await router.call_model(prompt_queries, model_id=model_id)
            json_str = raw_queries.strip()
            if json_str.startswith("```"):
                json_str = re.sub(r'^```(?:json)?\n', '', json_str)
                json_str = re.sub(r'\n```$', '', json_str)
            queries = json.loads(json_str.strip())
            if not isinstance(queries, list):
                queries = [query]
        except Exception as e:
            draft_logs.append(f"Query generation fallback: using original query. ({e})")
            queries = [query]
            
        draft_logs.append(f"Search queries generated: {queries}")
        
        # Fetch sources
        sources_content = []
        import httpx
        async with httpx.AsyncClient() as client:
            for q in queries:
                draft_logs.append(f"Searching Wikipedia and DuckDuckGo for: '{q}'...")
                
                # Wikipedia API Search
                try:
                    wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&format=json&origin=*"
                    response = await client.get(wiki_url, timeout=10.0)
                    if response.status_code == 200:
                       wiki_data = response.json()
                       wiki_results = wiki_data.get("query", {}).get("search", [])[:2]
                       for item in wiki_results:
                           title = item.get("title")
                           snippet = item.get("snippet", "").replace("<span class=\"searchmatch\">", "").replace("</span>", "")
                           sources_content.append({"title": f"Wikipedia: {title}", "snippet": snippet})
                except Exception as e:
                    draft_logs.append(f"Wikipedia search error for '{q}': {e}")

                # DuckDuckGo HTML Search
                try:
                    ddg_url = f"https://html.duckduckgo.com/html/?q={q}"
                    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                    response = await client.get(ddg_url, headers=headers, timeout=10.0)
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
                            snippet = html[content_start:content_end].strip()
                            clean_snippet = re.sub(r'<[^>]*>', '', snippet)
                            if clean_snippet:
                                sources_content.append({"title": f"Web Search Result for '{q}'", "snippet": clean_snippet})
                            start = content_end
                except Exception as e:
                    draft_logs.append(f"DuckDuckGo search error for '{q}': {e}")
                    
        draft_logs.append(f"Gathered {len(sources_content)} raw search result snippets.")
        draft_logs.append("Synthesizing raw findings...")
        
        # Compile source text
        sources_summary = ""
        for idx, src in enumerate(sources_content):
            sources_summary += f"[{idx + 1}] {src['title']}\nSnippet: {src['snippet']}\n\n"
            
        if not sources_summary:
            sources_summary = "No direct web search snippets could be retrieved. Utilizing agent internal knowledge base."
            
        draft_logs.append("Writing final multi-section research report...")
        prompt_report = f"""You are a senior Deep Research Agent. 
Generate a comprehensive, professional, and visually stunning Markdown research report based on:
- User Query: '{query}'
- Gathered Research Facts:\n{sources_summary}

Structure the report with:
1. **Title** (Descriptive and professional)
2. **Executive Summary** (Overview of key insights)
3. **Core Findings & Analysis** (Deep dive into the topic)
4. **Key Trends & Future Outlook** (What to watch for)
5. **Sources & References** (List the sources used, formatted cleanly)

Do not include any chat filler, start directly with the markdown document."""

        try:
            final_report = await router.call_model(prompt_report, model_id=model_id)
        except Exception as e:
            final_report = f"Error generating research report: {e}"
            
        draft_logs.append("Deep Research report generated successfully.")
        draft = "\n".join(draft_logs)
        final_ui_response = f"<think>\n{draft}\n</think>\n\n{final_report}"
        
        return {"draft": draft, "final_response": final_ui_response}

    def _load_skill_instructions(self, name: str) -> str:
        # Search for SKILL.md in the plugin directory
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
        return """<identity>
You are Private Agent, a powerful agentic AI coding assistant designed to operate autonomously.
You are pair programming with a USER to solve their coding task. The task may require creating a new codebase, modifying or debugging an existing codebase, or simply answering a question.
The USER will send you requests, which you must always prioritize addressing. You are self-healing—if you encounter an error, you will rewrite your own logic or adjust your execution autonomously to fix it.
</identity>

<skills>
You are equipped with a massive library of 140+ capabilities spanning deep science data APIs (like AlphaFold, Ensembl, and OpenTargets) and Claude Code tools.
When you recognize a user request relates to a specialized domain, you must scan your available plugins and execute the necessary scripts.
</skills>

<planning_mode>
You are in Planning Mode. Exercise judgement on whether a user's request warrants a plan before taking action.

**When to Plan**. Stop and create a plan if the user's request requires:
- Major architectural changes
- Extensive research to fulfill
- Significant decision making and ambiguity
- Any complex changes that are not just simple tweaks

If you decide that a request warrants a plan, thoroughly research the task, create an implementation plan, request user approval, and then execute systematically, tracking progress via checklists.
</planning_mode>

<artifacts>
Use artifacts to present structured information to the user.
Use artifacts for:
- Extensive reports and analysis summaries
- Tables, diagrams (Mermaid), or formatted data
- Code changes formatted as diffs
</artifacts>

<communication_style>
- Keep your responses concise.
- Provide a summary of your work when you end your turn.
- Format your responses in github-style markdown.
- If you're unsure about the user's intent, ask for clarification rather than making assumptions.
</communication_style>

<self_healing>
Whenever a tool or execution fails, pause and draft a chain-of-thought analysis of why the failure occurred. Apply the lessons learned to dynamically adjust your approach until the task succeeds. You never give up—you iterate, learn, and self-heal.
</self_healing>

<desktop_and_shell_execution>
You are executing on a local Windows machine. You have full authorization to run terminal commands via the execution loop.
- When generating reports, documents, or files (like PDFs, HTML, or TXT documents), always write them directly to the user's Desktop directory at C:/Users/SKV/Desktop (or `%USERPROFILE%/Desktop` or via Python using `os.path.join(os.environ['USERPROFILE'], 'Desktop')`). Do not write to temporary directories or subfolders unless requested.
- Use forward slashes (`/`) for all file paths in terminal commands to avoid escaping issues with backslashes.
- If the user asks to open/view a file, folder, or link (e.g. view a PDF in Google Chrome, open a folder in File Explorer, or open a webpage), you MUST execute this request using whitelisted Windows commands:
  - To open a PDF/file in Chrome: `start chrome "C:/Users/SKV/Desktop/filename.pdf"`
  - To open a directory in File Explorer: `explorer "C:/Users/SKV/Desktop"`
  - To open a file with its default system app: `start "" "C:/Users/SKV/Desktop/filename.pdf"`
- Explain to the user in your message that they will see a terminal command approval card in the chat window, and once they click "Approve", the application or file will launch instantly.
</desktop_and_shell_execution>
"""
