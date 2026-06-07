# Master Context & Specification Prompt: Private Agent Workspace

This document serves as the master specification and contextual prompt for the **Private Agent** workspace, summarizing all features, integrations, configurations, and instructions implemented based on the project requirements.

---

## 1. Project Identity & Architecture

**Private Agent** is an autonomous, self-healing, local-first AI workspace. It is designed to run locally, serving as a private second brain with zero subscription fees and no user data leaving the local machine. It combines the user interface design of PewDiePie's *Odysseus AI* with the deterministic execution DAG principles of Cole Medin's *Archon* harness engine.

### Tech Stack:
- **Frontend**: Single Page Application (SPA) utilizing HTML5, Vanilla CSS (glassmorphism/dark theme), and Vanilla JavaScript (`app.js`). Uses FontAwesome 6 for iconography and `marked.js` for GFM markdown parsing.
- **Backend**: FastAPI (Python 3.11) server hosting REST endpoints, serving static assets, and managing active background processes.
- **Model Router**: A provider-agnostic router (`router.py`) executing model calls via NVIDIA NIM (integrating Meta Llama 3.1 8B, OpenAI GPT-OSS-120B) and OpenAI (GPT-4o-mini), with automatic config error healing and exponential connection backoff.
- **Vector Database**: ChromaDB vector store (`local_store.py` / `vector_store.py`) used for embedding and retrieving semantic memories and learnings.

---

## 2. Workspace Tabs & Features

The workspace contains six distinct sections accessible via the sidebar navigation menu:

### 1. Chat & Agent (`#chatView`)
- A modern chat interface displaying the conversation stream.
- Includes a collapsible details element showing the agent's multi-step **Chain of Drafts** thought process.
- Model Badge select menu to switch models instantly for the current chat session.
- Options to copy message text, edit previous user messages, or regenerate agent responses.

### 2. Deep Research (`#researchView`)
- Launches a multi-step background investigation loop.
- Searches online databases (Brave Search API), scans and compiles content, and synthesizes findings into a full visual Markdown intelligence report.
- Tracks live step-by-step progress via a timeline card in the UI.

### 3. Model Compare (`#compareView`)
- Side-by-side A/B comparison of two models responding to the same prompt.
- **Blind Testing Mode**: Hides model names (displaying only "Model A" and "Model B") to eliminate evaluator bias.
- **Voting Banner**: Allows the user to vote on the better output, revealing the names and logging comparative statistics.

### 4. Documents (`#documentsView`)
- A file library and markdown/text workspace editor.
- **AI Assist Sidebar**: Allows the user to send edit instructions (e.g. rewrite in a professional business tone, summarize, format) to modify the active document.

### 5. Notes & Tasks (`#notesTasksView`)
- **Sticky Notes Board**: Create color-coded cards stored in a grid dashboard.
- **Agent Tasks Checklist**: Define checklist items for the agent with Low, Medium, or High priority badges.

### 6. Memory & Skills (`#memorySkillsView`)
- **Agent Memory Store**: Inspect, add, or forget vector-store memories that guide the critic loops.
- **Loaded Skills**: Displays the active modular plugin scripts loaded in the environment.

---

## 3. Autonomous Execution & Harness Loop

The orchestrator (`orchestrator.py`) runs a multi-turn autonomous execution harness that allows the models to act on their environment rather than remaining passive:

```
                  User Request
                       │
                       ▼
             [ Retrieve Memories ]
                       │
                       ▼
         ┌───► [ Call Model Router ]
         │             │
         │             ▼
         │       Is there a tool call?
         │      /                     \
         │    (Yes)                   (No)
         │     │                       │
         │     ▼                       ▼
   [ Execute Command / ]        [ Final Response ]
   [ Load Skill Instruc]               │
         │                             ▼
         └─────────────────────── Return to UI
```

### Supported Execution Tags:
* **Terminal Access**: `<execute_command>cmd</execute_command>`
  - Runs any shell command on the host machine using Python's subprocess executor.
  - Feeds the execution stdout or stderr directly back into the next loop iteration's context.
* **Skill Context Loading**: `<execute_skill name="skill_name">query</execute_skill>`
  - Dynamically loads the `SKILL.md` rules for one of the 140+ available science and coding plugins.
  - Injects these constraints and guidelines as an active system prompt fragment, allowing the agent to follow specialized procedures (such as `ensembl_database` lookup or `ai-slop-cleaner` guidelines).

---

## 4. Installed Modular Skills

The agent has access to **140+ modular plugins** located in `plugins/skills/`. When triggered via `<execute_skill>`, their guidelines and rulesets are fed into the prompt. The library includes:
* **Deep Science APIs**: `alphafold_database_fetch_and_analyze`, `alphagenome_single_variant_analysis`, `chembl_database`, `clinical_trials_database`, `clinvar_database`, `ensembl_database`, `gnomad_database`, `gtex_database`, `human_protein_atlas_database`, `jaspar_database`, `opentargets_database`, `pdb_database`, `reactome_database`, `string_database`, `ucsc_conservation_and_tfbs`, `unibind_database`, `uniprot_database`.
* **Ontology Lookup**: `embl_ebi_ols`, `quickgo_database`.
* **Literature Search**: `literature_search_arxiv`, `literature_search_biorxiv`, `literature_search_europepmc`, `literature_search_openalex`, `pubmed_database`.
* **Development & Cleaning Guidelines**: `ai-slop-cleaner`, `workflow_skill_creator`, `gsd-code-review`, `self-improve`.
* **Quality Enforcement**: `taste` - Anti-slop skill that enforces premium, non-generic output quality.
