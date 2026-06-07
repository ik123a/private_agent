import os
import json
import uuid
import asyncio
import httpx
from datetime import datetime
from backend.core.router import router

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# In-memory store for active research tasks
active_tasks = {}

class DeepResearchManager:
    @staticmethod
    async def start_research(query: str, model_id: str = "nvidia/llama-3.1-8b"):
        task_id = str(uuid.uuid4())
        active_tasks[task_id] = {
            "id": task_id,
            "query": query,
            "status": "running",
            "progress": ["Research initiated."],
            "current_step": "Generating search queries...",
            "report": "",
            "started_at": datetime.now().isoformat(),
            "completed_at": None
        }
        
        # Start the background research task
        asyncio.create_task(DeepResearchManager._run_research_loop(task_id, query, model_id))
        return task_id

    @staticmethod
    def get_status(task_id: str):
        if task_id in active_tasks:
            return active_tasks[task_id]
        
        # Check if it was saved to disk
        report_path = os.path.join(REPORTS_DIR, f"{task_id}.json")
        if os.path.exists(report_path):
            try:
                with open(report_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return None

    @staticmethod
    def list_reports():
        reports = []
        if not os.path.exists(REPORTS_DIR):
            return []
        for filename in os.listdir(REPORTS_DIR):
            if filename.endswith(".json"):
                path = os.path.join(REPORTS_DIR, filename)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        reports.append({
                            "id": data.get("id"),
                            "query": data.get("query"),
                            "status": data.get("status"),
                            "started_at": data.get("started_at"),
                            "completed_at": data.get("completed_at"),
                        })
                except Exception:
                    pass
        return reports

    @staticmethod
    async def _run_research_loop(task_id: str, query: str, model_id: str):
        task = active_tasks[task_id]
        
        try:
            # Step 1: Generate Search Queries
            task["progress"].append("Generating strategic search queries via LLM...")
            prompt_queries = f"You are a Deep Research Agent. The user wants a detailed research report on: '{query}'. Generate 3 distinct search terms in a JSON list format that will help gather facts. Output ONLY a valid JSON list of strings, for example: [\"query1\", \"query2\", \"query3\"]."
            
            try:
                raw_queries = await router.call_model(prompt_queries, model_id=model_id)
                # Parse the list
                queries = json.loads(raw_queries.strip())
                if not isinstance(queries, list):
                    queries = [query]
            except Exception as e:
                task["progress"].append(f"Query generation fallback: using original query. ({e})")
                queries = [query]
                
            task["progress"].append(f"Search queries generated: {queries}")
            
            # Step 2: Fetch sources (Wikipedia and DuckDuckGo)
            sources_content = []
            async with httpx.AsyncClient() as client:
                for q in queries:
                    task["current_step"] = f"Searching for '{q}'..."
                    task["progress"].append(f"Querying Wikipedia and DuckDuckGo for: '{q}'...")
                    
                    # 1. Wikipedia API Search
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
                        task["progress"].append(f"Wikipedia search error for '{q}': {e}")

                    # 2. DuckDuckGo HTML Search (simulated / scraped)
                    try:
                        ddg_url = f"https://html.duckduckgo.com/html/?q={q}"
                        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                        response = await client.get(ddg_url, headers=headers, timeout=10.0)
                        if response.status_code == 200:
                            html = response.text
                            # Extract search results using simple string splits
                            # DDG html results are inside class="result__snippet"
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
                                # Clean tags
                                clean_snippet = ""
                                in_tag = False
                                for char in snippet:
                                    if char == '<':
                                        in_tag = True
                                    elif char == '>':
                                        in_tag = False
                                    elif not in_tag:
                                        clean_snippet += char
                                if clean_snippet:
                                    sources_content.append({"title": f"Web Search Result for '{q}'", "snippet": clean_snippet})
                                start = content_end
                    except Exception as e:
                        task["progress"].append(f"DuckDuckGo search error for '{q}': {e}")
                        
            task["progress"].append(f"Gathered {len(sources_content)} raw search result snippets.")
            
            # Step 3: Summarize Findings
            task["current_step"] = "Synthesizing raw findings..."
            task["progress"].append("Synthesizing raw web data and preparing summaries...")
            
            # Compile source text
            sources_summary = ""
            for idx, src in enumerate(sources_content):
                sources_summary += f"[{idx + 1}] {src['title']}\nSnippet: {src['snippet']}\n\n"
                
            if not sources_summary:
                sources_summary = "No direct web search snippets could be retrieved. Utilizing agent internal knowledge base."
                
            # Step 4: Generate Report
            task["current_step"] = "Writing final report..."
            task["progress"].append("Writing final multi-section research report...")
            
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

            final_report = await router.call_model(prompt_report, model_id=model_id)
            
            # Complete task
            task["report"] = final_report
            task["status"] = "completed"
            task["current_step"] = "Done!"
            task["progress"].append("Deep Research report generated successfully.")
            task["completed_at"] = datetime.now().isoformat()
            
            # Save to disk
            report_path = os.path.join(REPORTS_DIR, f"{task_id}.json")
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(task, f, indent=4)
                
        except Exception as e:
            task["status"] = "error"
            task["current_step"] = "Failed"
            task["progress"].append(f"Fatal error during research loop: {e}")
            task["completed_at"] = datetime.now().isoformat()
            
            # Save error state
            report_path = os.path.join(REPORTS_DIR, f"{task_id}.json")
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(task, f, indent=4)
