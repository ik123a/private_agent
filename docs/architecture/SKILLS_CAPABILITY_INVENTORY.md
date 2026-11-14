# Installed skills capability inventory

Audit date: 2026-11-04. Audit only: no production code, humanizer, skill, user data or settings modified; no plugin script/import, network call, download or credential validation.

141 SKILL.md files in 141 owning directories; 141 immediate child directories; 139 entries accepted by the current recursive loader; 140 direct-child dashboard entries.

## Evidence and limits

The parent supplied graph discovery for tools.SkillManager and plugin_manager.PluginManager. Child index_status confirms project private_agent; generation 2026-10-31T15:47:32Z is stale against current source. check_index_coverage returned all 40 skills gaps with no more pages. Current loader, API, orchestration, UI, audit helper and tests were read directly; every SKILL.md and owned eligible text/code file was scanned, including graph-excluded scripts. .git/cache/hidden subtrees and .env were not read. SOURCE VERIFIED means inspected artifact, not practical execution. No individual skill is runtime verified. Exact passing general test IDs below come from existing build/harness-round2.xml, not a new test run.

Safe inventoried files: 336. Files enumerated outside skipped subtrees: 337. Directories enumerated including skipped roots: 212. Skipped roots: plugins/skills/humanizer/.git.

## General capabilities

### SKILL-001 â€” Recursive instruction catalogue and YAML discovery

IMPLEMENTED / UNIT VERIFIED. Recursively sorted **/SKILL.md; safe_load mapping, restricted name, inside-root check; only name/description/path retained.

Evidence: backend/core/tools.py:15.

Exact historical passing tests: tests.test_harness_round1.SkillSelectionTests::test_frontmatter_name_resolves_nested_catalogue_entry.

### SKILL-002 â€” Normalized collision rejection and exact activation

IMPLEMENTED / UNIT VERIFIED. Hyphen/underscore collisions remove every conflicting entry; exact registered names only, resolved path checked again.

Evidence: backend/core/tools.py:41, backend/core/tools.py:45.

Exact historical passing tests: tests.test_harness_round1.SkillSelectionTests::test_ambiguous_tool_names_are_not_advertised_or_loaded; tests.test_harness_round1.SkillSelectionTests::test_catalogue_does_not_read_retargeted_path_outside_root.

### SKILL-003 â€” Legacy chat loads selected instructions

IMPLEMENTED / UNIT VERIFIED. XML execute_skill loads Markdown into conversation; test uses mocked model. Skill scripts are not executed by this branch.

Evidence: backend/core/orchestrator.py:233, backend/core/orchestrator.py:303.

Exact historical passing tests: tests.test_harness_round1.SkillOrchestrationTests::test_model_sees_exact_names_and_loads_registered_instructions.

### SKILL-004 â€” Dashboard catalogue matches activation catalogue

PARTIAL / SOURCE VERIFIED. GET enumerates immediate child folders separately from recursive loader; does not apply collision/name filters. Root-level entry omitted from UI.

Evidence: backend/api/main.py:213, frontend/app.js:2946.

Exact historical passing tests: none located for this behavior.

### SKILL-006 â€” Generated skills quarantine and overwrite rejection

IMPLEMENTED / INTEGRATION VERIFIED. POST writes exclusive-create SKILL.md under DATA_DIR/generated_skills; pending_review; duplicate returns 409; catalogue remains plugins/skills.

Evidence: backend/api/main.py:268.

Exact historical passing tests: tests.test_api.ApiTests::test_new_skill_is_quarantined_and_cannot_overwrite.

### SKILL-007 â€” Generated skill review/promotion and enforced metadata policy

MISSING / SOURCE VERIFIED. Examined skills API/loader has no approve/promote route or execution policy for allowed-tools, agent, compatibility metadata; drafts remain outside loader. YAML generation uses raw interpolated request strings.

Evidence: backend/api/main.py:268, backend/core/tools.py:31.

Exact historical passing tests: none located for this behavior.

### SKILL-008 â€” Plugin download/dependency lifecycle

PARTIAL / SOURCE VERIFIED. Downloads require PRIVATE_AGENT_ALLOW_PLUGIN_DOWNLOADS=true plus PRIVATE_AGENT_PLUGIN_REPOS. Dependencies explicitly manual. Opt-in requests.get has no timeout/size pinning/signature or package trust validation in this code; no downloads tested.

Evidence: backend/core/plugin_manager.py:18, backend/core/plugin_manager.py:32, backend/core/plugin_manager.py:49.

Exact historical passing tests: none located for this behavior.

### SKILL-009 â€” Offline static skill auditor

IMPLEMENTED / UNIT VERIFIED. Inventory never executes/imports plugins; validates YAML, references and Python AST; skips .env and caches. Runtime readiness remains unknown.

Evidence: scripts/audit_skills.py:116.

Exact historical passing tests: tests.test_packaging.SkillAuditTests::test_environment_files_are_never_opened; tests.test_packaging.SkillAuditTests::test_inventory_yaml_references_duplicates_and_credentials; tests.test_packaging.SkillAuditTests::test_nested_skills_own_their_files_and_duplicate_yaml_is_flagged; tests.test_packaging.SkillAuditTests::test_unsafe_yaml_is_reported_not_executed.

### SKILL-010 â€” Per-skill executable/API capability verification

MISSING / SOURCE VERIFIED. Installed instructions/scripts do not establish 140+ operational integrations. No exact individual skill execution evidence located in bounded loader/API/audit tests.

Evidence: backend/core/orchestrator.py:233, backend/core/tools.py:45.

Exact historical passing tests: none located for this behavior.

## Findings

- **SKILL-F01 HIGH â€” AlphaFold duplicate suppresses activation while dashboard still lists folder**. Installed and dashboard-visible does not mean available to execute_skill; all entries sharing normalized key are excluded.
- **SKILL-F02 HIGH â€” Dashboard audit/health and usage are placeholders**. 80% health and successful audit toast are not verification evidence.
- **SKILL-F03 MEDIUM â€” Host workflows and tools are not bundled execution support**. GSD/OMC instructions reference external host workflows, agents and tool names; missing/dynamic references are separate from loader availability.
- **SKILL-F04 MEDIUM â€” Raw generated Markdown metadata and no promotion workflow**. Quarantine is useful but does not validate YAML or create an approved operational skill.
- **SKILL-F05 MEDIUM â€” Opt-in archive acquisition is not a validated installer**. Static download route has no timeout/size checks or provenance verification; Python zipfile behavior and local permissions still apply. No exploit or download executed.
- **SKILL-F06 LOW â€” Two broken bundled documentation links plus cross-skill path assumptions**. OpenTargets omits .md in the target; UniProt points to nonexistent id_mapping_documentation.md; ClinVar references a dbSNP sibling script without an explicit sibling path. Other missing lexical candidates include generated outputs/examples and external host resources, not eleven proven broken workflows.

Normalized collisions: {"alphafold_database_fetch_and_analyze": ["plugins/skills/SKILL.md", "plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md"]}.

## Individual installed artifacts

Each entry below records instructions and local assets separately from execution. Dependency names/imports are declarations, never proof of installed availability. Reference candidates may be examples/output paths; missing is a filesystem observation, not automatically a broken workflow. Host/dynamic references remain unknown. Full per-file hashes, imports, line references, URLs and lexical security signal locations are in build/audit-skills.json.

### 001. alphafold-database-fetch-and-analyze â€” plugins/skills/SKILL.md

- Classification: **DISABLED / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Retrieve and analyze AlphaFold predicted structures for a protein. Use when the user provides a specific UniProt Accession ID and wants structural confidence metrics (pLDDT), domain boundary analysis, or disorder assessment. Do not use if the user only has a protein name, gene name, or amino acid sequence — ask for a UniProt ID first.
- Category: science and research; assets: instruction-with-executables; 4 owned files; 3 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: excluded (normalized-name collision); normalized name `alphafold_database_fetch_and_analyze`; dashboard direct child: False; collision paths: plugins/skills/SKILL.md, plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, foldseek, uv.
- Dependency manifests: none local; Python import names: argparse, itertools, json, os, science_skills, sys.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/analyze_pae.py [exists] Literal target exists.; scripts/analyze_plddt.py [exists] Literal target exists.; scripts/fetch_structure.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (7 lexical locations); subprocess or shell instruction (7 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/SKILL.md:1; SHA-256 ceda79d0f588bf973316470d191ec4a5c5b7267b40ea3bdf13eacc647924c2f0.

### 002. ai-slop-cleaner â€” plugins/skills/ai-slop-cleaner/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Clean AI-generated code slop with a regression-safe, deletion-first workflow and optional reviewer-only mode
- Category: writing and editorial; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ai_slop_cleaner`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): none extracted.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (4 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ai-slop-cleaner/SKILL.md:1; SHA-256 27bc14e534574066638c3e146f110b8cc93fd6ac0fa07257a1bba5ae1d36a4e1.

### 003. alphafold-database-fetch-and-analyze â€” plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md

- Classification: **DISABLED / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Retrieve and analyze AlphaFold predicted structures for a protein. Use when the user provides a specific UniProt Accession ID and wants structural confidence metrics (pLDDT), domain boundary analysis, or disorder assessment. Do not use if the user only has a protein name, gene name, or amino acid sequence — ask for a UniProt ID first.
- Category: science and research; assets: instruction-with-executables; 4 owned files; 3 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: excluded (normalized-name collision); normalized name `alphafold_database_fetch_and_analyze`; dashboard direct child: True; collision paths: plugins/skills/SKILL.md, plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, foldseek, uv.
- Dependency manifests: none local; Python import names: argparse, itertools, json, os, science_skills, sys.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/analyze_pae.py [exists] Literal target exists.; scripts/analyze_plddt.py [exists] Literal target exists.; scripts/fetch_structure.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (7 lexical locations); subprocess or shell instruction (7 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md:1; SHA-256 ceda79d0f588bf973316470d191ec4a5c5b7267b40ea3bdf13eacc647924c2f0.

### 004. alphagenome-single-variant-analysis â€” plugins/skills/alphagenome_single_variant_analysis/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Analyzes genetic variant effects on gene expression (RNA-seq), chromatin accessibility (DNASE), histone marks (ChIP), and transcription factors using the AlphaGenome API. Use when the user asks about non-coding variant effects, pathogenicity, clinical significance, disease associations, functional effects, gene expression changes, splicing disruption, or regulatory effects in promoters and enhancers. Also use for resolving biological terms to tissue/cell-type ontologies (UBERON/CL) or analyzing variants in chr:pos:ref>alt format.
- Category: science and research; assets: instruction-with-executables; 47 owned files; 7 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `alphagenome_single_variant_analysis`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, pip, python, python3, uv.
- Dependency manifests: plugins/skills/alphagenome_single_variant_analysis/pyproject.toml; Python import names: __future__, alphagenome, argparse, dotenv, json, logging, matplotlib, numpy, os, pandas, re, sys, typing.
- Inline dependency package declarations: alphagenome, matplotlib, numpy, pandas, pyarrow, python-dotenv.
- Environment/credential NAMES only: ALPHAGENOME_API_KEY.
- References: docs/alphagenome-api.md [exists] Literal target exists.; docs/examples/model_limitation_RNU4ATAC/ [exists] Literal target exists.; docs/examples/negative_result_GATA4/ [exists] Literal target exists.; docs/examples/negative_result_TGFB3/ [exists] Literal target exists.; docs/examples/polyadenylation_HBA2/ [exists] Literal target exists.; docs/examples/regulatory/ [exists] Literal target exists.; docs/examples/splicing/ [exists] Literal target exists.; docs/interpretation-guide.md [exists] Literal target exists.; docs/report-templates.md [exists] Literal target exists.; scripts/lookup_gene_info.py [exists] Literal target exists.; scripts/resolve_ontology_terms.py [exists] Literal target exists.; scripts/visualize_variant_effects.py [exists] Literal target exists..
- Host/dynamic references: ~/.cache/uv/ [UNKNOWN].
- Security review signals: network/API or download instruction (14 lexical locations); subprocess or shell instruction (31 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/alphagenome_single_variant_analysis/SKILL.md:1; SHA-256 9dd82a17fd4daaa988feb5e8b3fd6d5f2783665681ff9715e48e63bec3160e81.

### 005. ask â€” plugins/skills/ask/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Process-first advisor routing for Claude, Codex, or Gemini via `omc ask`, with artifact capture and no raw CLI assembly
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ask`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, claude, codex, gemini.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: subprocess or shell instruction (4 lexical locations); host-specific instruction (4 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ask/SKILL.md:1; SHA-256 7d46d2ad08dfcf1dae3449e283ecb385dc99e4663b1d3e8a61ac0cacff932a47.

### 006. autopilot â€” plugins/skills/autopilot/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Full autonomous execution from idea to working code
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `autopilot`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (7 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/autopilot/SKILL.md:1; SHA-256 12404bcac10a15865b48e45389fcfc573c38c32c5c1ad9b27aa57c63183d956f.

### 007. cancel â€” plugins/skills/cancel/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Cancel any active OMC mode (autopilot, ralph, ultrawork, ultraqa, swarm, ultrapilot, pipeline, team)
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `cancel`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: SendMessage, TeamDelete, mcp__plugin_oh.
- Command/tool mentions (lexical; availability unknown): bash, claude, git, node, python3, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude} [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/teams/ [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/teams/*/config.json [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/teams/: [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/scripts/cleanup-orphans.mjs [UNKNOWN]; ${HASH}/state [UNKNOWN]; ~/.claude/tasks/*/ [UNKNOWN]; ~/.claude/tasks/{name}/ [UNKNOWN]; ~/.claude/teams/*/ [UNKNOWN]; ~/.claude/teams/{name}/ [UNKNOWN].
- Security review signals: host-specific instruction (12 lexical locations); subprocess or shell instruction (7 lexical locations); destructive/publish instruction requiring review (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/cancel/SKILL.md:1; SHA-256 4b62e3b88b9f7c887b6c2069af5e84361941c9840381eb55603e9aa2236736f7.

### 008. ccg â€” plugins/skills/ccg/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Claude-Codex-Gemini tri-model orchestration via /ask codex + /ask gemini, then Claude synthesizes results
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ccg`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash.
- Command/tool mentions (lexical; availability unknown): bash, claude, codex, gemini, npm, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: subprocess or shell instruction (6 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ccg/SKILL.md:1; SHA-256 04075eec42dca53df44cbcdb00970ce91f395dbc5406ee6f773568fba84ac114.

### 009. chembl-database â€” plugins/skills/chembl_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the ChEMBL database for bioactive molecules, drug targets, bioactivity data, approved drugs, and chemical structures. Use when the user asks about compounds, targets, IC50/Ki values, drug mechanisms, or structure searches.
- Category: science and research; assets: instruction-with-executables; 3 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `chembl_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, jq, pymol, python, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, json, os, science_skills, sys, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/api_endpoints.md [exists] Literal target exists.; scripts/chembl_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (5 lexical locations); subprocess or shell instruction (33 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/chembl_database/SKILL.md:1; SHA-256 671056465ed56f1ed1c78405cb693cf86eb31e7062158832d4dbe712e0774077.

### 010. clinical-trials-database â€” plugins/skills/clinical_trials_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query ClinicalTrials.gov via APIv2. Use when you want to search for trials by condition, drug, location, status, or phase; retrieve trial details by NCT ID; check eligibility/inclusion criteria; count trials across conditions or time periods; identify a sponsor's trial portfolio; find recruiting trials for patient matching.
- Category: science and research; assets: instruction-with-executables; 4 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `clinical_trials_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, uv.
- Dependency manifests: none local; Python import names: argparse, json, science_skills, sys, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/clinical_trials_api.md [exists] Literal target exists.; references/studies_schema.md [exists] Literal target exists.; scripts/clinical_trials_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (3 lexical locations); subprocess or shell instruction (27 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/clinical_trials_database/SKILL.md:1; SHA-256 1aec54af542e431170e5573305a5816dd67c5e613b18a87cf642a2ab4a7ed088.

### 011. clinvar-database â€” plugins/skills/clinvar_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Use when needing clinical significance, pathogenicity classifications (e.g., Pathogenic, Benign, VUS), clinical evidence rationales, or finding "hard positive" benchmark controls for human genomic variants.
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `clinvar_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, python3, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, dotenv, json, os, science_skills, sys, typing, urllib, xml.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: NCBI_API_KEY.
- References: scripts/clinvar_api.py [exists] Literal target exists.; scripts/dbsnp_cli.py [missing] Cross-skill command; counterpart exists in dbsnp_database/scripts. Requires changing working directory or resolving sibling path; not local to ClinVar..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (6 lexical locations); subprocess or shell instruction (25 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/clinvar_database/SKILL.md:1; SHA-256 83d3975e3c6f715c0a541100b87122c28d59e0b0edef72b205d72982d80f412f.

### 012. configure-notifications â€” plugins/skills/configure-notifications/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Configure notification integrations (Telegram, Discord, Slack) via natural language
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name, triggers; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `configure_notifications`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): bash, claude, curl, jq, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: BOT_TOKEN, OMC_DISCORD_NOTIFIER_BOT_TOKEN, OMC_TELEGRAM_BOT_TOKEN, USER_PROVIDED_TOKEN, YOUR_TOKEN.
- References: no local candidates extracted.
- Host/dynamic references: ${BOT_TOKEN}/getUpdates [UNKNOWN]; ${BOT_TOKEN}/sendMessage [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/.omc-config.json [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/omc_config.openclaw.json [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/.omc-config.json [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/omc_config.hook.json [UNKNOWN]; ~/.claude/.omc-config.json [UNKNOWN]; ~/.claude/omc_config.hook.json [UNKNOWN]; ~/.claude/omc_config.openclaw.json [UNKNOWN].
- Security review signals: subprocess or shell instruction (25 lexical locations); network/API or download instruction (19 lexical locations); host-specific instruction (15 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/configure-notifications/SKILL.md:1; SHA-256 7c83ba8a36f85f929f9cb0a94a1a9fd68ef7b977f06c2b0b35c4ac430fdeb276.

### 013. dbsnp-database â€” plugins/skills/dbsnp_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Use when you want to look up, map, and search for short genetic variants (SNPs, indels) in NCBI's dbSNP database. Resolves between rsIDs, genomic coordinates in VCF format, and HGVS strings. For an rsID, returns variant type, gene associations, clinical significance, allele frequencies, and genomic coordinates (GRCh38).
- Category: science and research; assets: instruction-with-executables; 3 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `dbsnp_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, uv.
- Dependency manifests: none local; Python import names: argparse, dotenv, json, os, science_skills, sys, urllib.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: NCBI_API_KEY.
- References: references/api-notes.md [exists] Literal target exists.; scripts/dbsnp_cli.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (8 lexical locations); subprocess or shell instruction (29 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/dbsnp_database/SKILL.md:1; SHA-256 f7f9942ed73eaa832df2a3c0e26e36a48f06d14133666cfaea30bf90debfbb00.

### 014. deep-dive â€” plugins/skills/deep-dive/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: 2-stage pipeline: trace (causal investigation) -> deep-interview (requirements crystallization) with 3-point injection
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, handoff, name, next-skill, next-skill-args, pipeline, triggers; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `deep_dive`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (8 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/deep-dive/SKILL.md:1; SHA-256 e4a9b7dd2df298a19cd962b9f9e6f4608f7a90cbcfaa9136632314b8b21bec8b.

### 015. deep-interview â€” plugins/skills/deep-interview/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Socratic deep interview with mathematical ambiguity gating before autonomous execution
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, handoff, level, name, next-skill, next-skill-args, pipeline; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `deep_interview`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): claude, git, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (1 lexical locations); host-specific instruction (6 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/deep-interview/SKILL.md:1; SHA-256 6bd47e268d15032927a4f4ddcf31dbc38953b0d328b1543dbb6c97576730254f.

### 016. deepinit â€” plugins/skills/deepinit/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Deep codebase initialization with hierarchical AGENTS.md documentation
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `deepinit`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: docs/AGENTS.md [missing] Example/generated project artifact, not a claimed bundled resource..
- Host/dynamic references: none extracted.
- Security review signals: subprocess or shell instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/deepinit/SKILL.md:1; SHA-256 99d13c92dfcca1564f3412cabab3afd07d036a13a0fa9813cd336bfc0686fb20.

### 017. embl-ebi-ols â€” plugins/skills/embl_ebi_ols/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query and search the EMBL-EBI Ontology Lookup Service (OLS) for biomedical ontology terms, definitions, and hierarchies across 250+ ontologies (e.g., GO, DOID, HP). Use when the user asks to search for terms, retrieve details, navigate hierarchies (parents, children, ancestors), look up properties and individuals, get autocomplete suggestions, or access ontology metadata and statistics.
- Category: agent/development workflow; assets: instruction-with-executables; 10 owned files; 8 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `embl_ebi_ols`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, python, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, json, ols_utils, science_skills, sys, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/api_reference.md [exists] Literal target exists.; scripts/get_individual.py [exists] Literal target exists.; scripts/get_ontology.py [exists] Literal target exists.; scripts/get_property.py [exists] Literal target exists.; scripts/get_stats.py [exists] Literal target exists.; scripts/get_term.py [exists] Literal target exists.; scripts/search_ols.py [exists] Literal target exists.; scripts/suggest_ols.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (16 lexical locations); subprocess or shell instruction (16 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/embl_ebi_ols/SKILL.md:1; SHA-256 24669c1be13259c5e73362e889d953903df5942ad47a1abe2b6926b0bf34eb03.

### 018. encode-ccres-database â€” plugins/skills/encode_ccres_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the ENCODE Registry of cis-Regulatory Elements (cCREs) via the SCREEN GraphQL API, or make custom queries to the ENCODE Portal REST API for experiments and files (ChIP-seq peaks, etc.). Use when you want to query regulatory annotations or raw experimental data across human cell types.
- Category: science and research; assets: instruction-with-executables; 5 owned files; 2 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `encode_ccres_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, python3, uv.
- Dependency manifests: none local; Python import names: argparse, json, science_skills, sys.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/graphql_schema.md [exists] Literal target exists.; references/json_output_structure.md [exists] Literal target exists.; scripts/encode_portal_api.py [exists] Literal target exists.; scripts/screen_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (8 lexical locations); subprocess or shell instruction (29 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/encode_ccres_database/SKILL.md:1; SHA-256 a6dc09a21fb27735b501f76c5675f732b2cb537e821352c4052a1dc8116714b2.

### 019. ensembl-database â€” plugins/skills/ensembl_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the Ensembl database to resolve gene, transcript, and protein IDs, fetch genomic or protein sequences, retrieve gene structures (exons), and get variant consequence and effect predictions (VEP). Use this skill as a primary ID translator, genomic sequence database and variant effect prediction tool.
- Category: science and research; assets: instruction-with-executables; 3 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ensembl_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, os, science_skills, sys, tempfile.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/ensembl_rest_api_reference.md [exists] Literal target exists.; scripts/ensembl_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (8 lexical locations); subprocess or shell instruction (28 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ensembl_database/SKILL.md:1; SHA-256 bb88430ca5fb2c294edbe8abea8cca6bb6e9434b5b0a9adf7ffc1699eac420a7.

### 020. external-context â€” plugins/skills/external-context/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Invoke parallel document-specialist agents for external web searches and documentation lookup
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `external_context`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: WebFetch, WebSearch.
- Command/tool mentions (lexical; availability unknown): claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: url [missing] Documentation placeholder in output template, not a real resource..
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (6 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/external-context/SKILL.md:1; SHA-256 34303b3e62f5f5643a735ea640425ab221b2b8900bb1e8005a486becb0fe73eb.

### 021. foldseek-structural-search â€” plugins/skills/foldseek_structural_search/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Performs 3D structural searches of proteins against various databases (PDB, AlphaFold, CATH, MGnify, etc.) using the Foldseek API. Use ONLY when the user provides a physical 3D coordinate file (.cif, .mmcif, or .pdb) and wants to find structurally similar proteins. Do NOT use if the user only provides a protein sequence, gene name, or UniProt ID.
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `foldseek_structural_search`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): foldseek, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, os, science_skills, sys, time, uuid.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/search.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (6 lexical locations); subprocess or shell instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/foldseek_structural_search/SKILL.md:1; SHA-256 793869070b5e69be9a2039301caebc16b9130b1b832131ca95e738c3c46ab334.

### 022. gnomad-database â€” plugins/skills/gnomad_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the Genome Aggregation Database (gnomAD). Use when determining the rarity or allele frequency of specific genetic variants, retrieving gene constraint metrics (pLI, LOEUF) to assess loss-of-function intolerance, finding variants in a genomic region or gene, or querying structural variants. Don't use for analyzing individual patient genomes, tracking somatic mutations in cancer (use COSMIC), or requesting raw sequencing reads (use ENA).
- Category: science and research; assets: instruction-with-executables; 4 owned files; 3 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gnomad_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, uv.
- Dependency manifests: none local; Python import names: argparse, json, os, science_skills, sys.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/get_gene_constraint.py [exists] Literal target exists.; scripts/get_variant_frequency.py [exists] Literal target exists.; scripts/search_variants.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (15 lexical locations); subprocess or shell instruction (8 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gnomad_database/SKILL.md:1; SHA-256 d2e00e16b6ba2d538f51481886466a030a2aa9ef5b2062ddf153d6a0b97265b5.

### 023. gsd-add-backlog â€” plugins/skills/gsd-add-backlog/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Add an idea to the backlog parking lot (999.x numbering)
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_add_backlog`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN]; ${SLUG}/.gitkeep [UNKNOWN].
- Security review signals: subprocess or shell instruction (5 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-add-backlog/SKILL.md:1; SHA-256 67a9e5b9fcdb5df167b9376955f80ba4551539aa04915c7cca5a05a81f1df612.

### 024. gsd-add-phase â€” plugins/skills/gsd-add-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Add phase to end of current milestone in roadmap
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_add_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/add-phase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-add-phase/SKILL.md:1; SHA-256 baced1c8ff4f59890a46a999f8f19674b4f7a573d3eca7bf2623f41871914cea.

### 025. gsd-add-tests â€” plugins/skills/gsd-add-tests/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Generate tests for a completed phase based on UAT criteria and implementation
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_add_tests`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/add-tests.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-add-tests/SKILL.md:1; SHA-256 dbc5ef8b041148962272e072162dc4ce09a00169303c35af9703e3619a24c777.

### 026. gsd-add-todo â€” plugins/skills/gsd-add-todo/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Capture idea or task as todo from current conversation context
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_add_todo`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/add-todo.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-add-todo/SKILL.md:1; SHA-256 adbb3fd3bfedea7774959b95b54ba3798b36a523bbfc4498fed39bda257c56c6.

### 027. gsd-analyze-dependencies â€” plugins/skills/gsd-analyze-dependencies/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Analyze phase dependencies and suggest Depends on entries for ROADMAP.md
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_analyze_dependencies`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/analyze-dependencies.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-analyze-dependencies/SKILL.md:1; SHA-256 000221fbc4f3377a000b2e2ca9242a64532f20e89f5502dab5d2b3278a488c2f.

### 028. gsd-audit-fix â€” plugins/skills/gsd-audit-fix/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Autonomous audit-to-fix pipeline — find issues, classify, fix, test, commit
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_audit_fix`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Agent, AskUserQuestion, Bash, Edit, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/audit-fix.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-audit-fix/SKILL.md:1; SHA-256 6e361a2bdb7d8978df9ac3a7b467f384ff1583612b1062fe9ff57ebcc55b5708.

### 029. gsd-audit-milestone â€” plugins/skills/gsd-audit-milestone/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Audit milestone completion against original intent before archiving
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_audit_milestone`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/audit-milestone.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-audit-milestone/SKILL.md:1; SHA-256 7128cab04f8fa8c1407143f5230d374c4ca09370a526d80356cc389a75c0e620.

### 030. gsd-audit-uat â€” plugins/skills/gsd-audit-uat/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Cross-phase audit of all outstanding UAT and verification items
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_audit_uat`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/audit-uat.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-audit-uat/SKILL.md:1; SHA-256 266faf60c0fd4df43ee4a10e3b7bfd2c90be7b6a97ad0d02bbcd60f9bcb91563.

### 031. gsd-autonomous â€” plugins/skills/gsd-autonomous/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Run all remaining phases autonomously — discuss→plan→execute per phase
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_autonomous`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/autonomous.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-autonomous/SKILL.md:1; SHA-256 60accd8c7f4124cedc1fc8756520add6dc0d4c469c2086a203f02ced2994fa12.

### 032. gsd-check-todos â€” plugins/skills/gsd-check-todos/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: List pending todos and select one to work on
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_check_todos`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/check-todos.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-check-todos/SKILL.md:1; SHA-256 7870d6b6e9ee09035364c3e773c4d763ca099cae63e4c6d3e1bfd38fe6ff4bba.

### 033. gsd-cleanup â€” plugins/skills/gsd-cleanup/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Archive accumulated phase directories from completed milestones
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_cleanup`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/cleanup.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/cleanup.md. [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-cleanup/SKILL.md:1; SHA-256 c9fd8da70282e14413dfa00978bec5a1a42d162d5e4ffb424619e7c907702c3d.

### 034. gsd-code-review-fix â€” plugins/skills/gsd-code-review-fix/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Auto-fix issues found by code review in REVIEW.md. Spawns fixer agent, commits each fix atomically, produces REVIEW-FIX.md summary.
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_code_review_fix`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/code-review-fix.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-code-review-fix/SKILL.md:1; SHA-256 77a7676002e995b3431088e08a8933585dce055e4324ba75b70c08e123ce2094.

### 035. gsd-code-review â€” plugins/skills/gsd-code-review/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Review source files changed during a phase for bugs, security issues, and code quality problems
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_code_review`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/code-review.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-code-review/SKILL.md:1; SHA-256 1e7186b2b77d82934492796b7dfe9b7bcf0b1a7fe3f3dd01953c0eb750d1f12f.

### 036. gsd-complete-milestone â€” plugins/skills/gsd-complete-milestone/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Archive completed milestone and prepare for next version
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_complete_milestone`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/templates/milestone-archive.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/complete-milestone.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-complete-milestone/SKILL.md:1; SHA-256 b44f7563946848c8f608e768c4bc761a199be6839c3de558db2077820655b13a.

### 037. gsd-debug â€” plugins/skills/gsd-debug/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Systematic debugging with persistent state across context resets
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_debug`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Task.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN].
- Security review signals: subprocess or shell instruction (4 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-debug/SKILL.md:1; SHA-256 17308f9f2523d6a3e92501f68e3541614c554174842f9c3e3daa0d83f2e8072d.

### 038. gsd-discuss-phase â€” plugins/skills/gsd-discuss-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Gather phase context through adaptive questioning before planning. Use --auto to skip interactive questions (Claude picks recommended defaults). Use --chain for interactive discuss followed by automatic plan+execute. Use --power for bulk question generation into a file-based UI (answer at your own pace).
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_discuss_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Task, Write, mcp__context7__query, mcp__context7__query-docs, mcp__context7__resolve, mcp__context7__resolve-library-id, vscode_askquestions.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN]; @$HOME/.claude/get-shit-done/templates/context.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/discuss-phase-assumptions.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/discuss-phase-power.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/discuss-phase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (2 lexical locations); host-specific instruction (7 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-discuss-phase/SKILL.md:1; SHA-256 c87e59bbbc9f6cb7d46e99e9fd2027387fcd59136deac2e37a8d26e91bedd966.

### 039. gsd-do â€” plugins/skills/gsd-do/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Route freeform text to the right GSD command automatically
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_do`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/do.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-do/SKILL.md:1; SHA-256 a89f778789c9dad7dab3f72694e6633956ad12d8a41184d9e8cd1acc8fc35bcd.

### 040. gsd-docs-update â€” plugins/skills/gsd-docs-update/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Generate or update project documentation verified against the codebase
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_docs_update`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/docs-update.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-docs-update/SKILL.md:1; SHA-256 9ad288dade26666bd4a3768acd4648a2a54ced12178374fb6945d67a480adce6.

### 041. gsd-execute-phase â€” plugins/skills/gsd-execute-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Execute all plans in a phase with wave-based parallelization
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_execute_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Glob, Grep, Read, Task, TodoWrite, Write, vscode_askquestions.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/execute-phase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-execute-phase/SKILL.md:1; SHA-256 b5bb749f1563f071d2f0ef937a98b7d2f0b11fe6c972974a78c8074131cf2ae2.

### 042. gsd-explore â€” plugins/skills/gsd-explore/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Socratic ideation and idea routing — think through ideas before committing to plans
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_explore`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/explore.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-explore/SKILL.md:1; SHA-256 56288722db7f580cd2b639658416025e3597edd365fdfa607e7294e0810a5a1d.

### 043. gsd-fast â€” plugins/skills/gsd-fast/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Execute a trivial task inline — no subagents, no planning overhead
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_fast`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Edit, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/fast.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-fast/SKILL.md:1; SHA-256 d5d3b54e8fc0e60cd0adab50c3048768816359d49502620d2e690710cfb42c0a.

### 044. gsd-forensics â€” plugins/skills/gsd-forensics/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Post-mortem investigation for failed GSD workflows — analyzes git history, artifacts, and state to diagnose what went wrong
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_forensics`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/forensics.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-forensics/SKILL.md:1; SHA-256 9433fac40ccd29be836dc8e1af52f47b0ed8cc4bbde6602a5c7b98e0b7056fe9.

### 045. gsd-health â€” plugins/skills/gsd-health/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Diagnose planning directory health and optionally repair issues
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_health`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/health.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-health/SKILL.md:1; SHA-256 2deba81780ec735f2a1ada84af034ef12146e115b6cee3843801e894604b85f3.

### 046. gsd-help â€” plugins/skills/gsd-help/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Show available GSD commands and usage guide
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_help`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Read.
- Command/tool mentions (lexical; availability unknown): claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/help.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/help.md. [UNKNOWN].
- Security review signals: host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-help/SKILL.md:1; SHA-256 3e00ac9eddbf1c5a77e6373bc49e5f901accb6fc6e77c39bea5ca758002db4aa.

### 047. gsd-import â€” plugins/skills/gsd-import/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Ingest external plans with conflict detection against project decisions before writing anything.
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_import`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/gate-prompts.md [UNKNOWN]; @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/import.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-import/SKILL.md:1; SHA-256 cc2631686699752ddf321bb74d4fcc7c64443526a9886d13233cae5381e6f0af.

### 048. gsd-insert-phase â€” plugins/skills/gsd-insert-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Insert urgent work as decimal phase (e.g., 72.1) between existing phases
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_insert_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/insert-phase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-insert-phase/SKILL.md:1; SHA-256 a98342f41523c9190f43deb40c7963abe2ccbf509def7de0d42109af18372c67.

### 049. gsd-intel â€” plugins/skills/gsd-intel/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query, inspect, or refresh codebase intelligence files in .planning/intel/
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_intel`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Task.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN].
- Security review signals: subprocess or shell instruction (5 lexical locations); host-specific instruction (6 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-intel/SKILL.md:1; SHA-256 e636732051cae7a963d99ae3fd0d06d0904d57eb5649c62f604a24ca608c9688.

### 050. gsd-join-discord â€” plugins/skills/gsd-join-discord/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Join the GSD Discord community
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_join_discord`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): none extracted.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-join-discord/SKILL.md:1; SHA-256 9ac388d3f0f89dd7c7f6771323d371a4a2529687121935520bb29c75ffda0092.

### 051. gsd-list-phase-assumptions â€” plugins/skills/gsd-list-phase-assumptions/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Surface Claude's assumptions about a phase approach before planning
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_list_phase_assumptions`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/list-phase-assumptions.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-list-phase-assumptions/SKILL.md:1; SHA-256 6c0925f7c15bc77163cd22a56da23698e01a4392d76f25eb11fa4cf8c675723e.

### 052. gsd-list-workspaces â€” plugins/skills/gsd-list-workspaces/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: List active GSD workspaces and their status
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_list_workspaces`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/list-workspaces.md [UNKNOWN]; ~/gsd-workspaces/ [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-list-workspaces/SKILL.md:1; SHA-256 4c756d29c7871f65860485452688c1c74923c7c8687ce2c8029cd14c945d925b.

### 053. gsd-manager â€” plugins/skills/gsd-manager/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Interactive command center for managing multiple phases from one terminal
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_manager`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Skill, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/manager.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-manager/SKILL.md:1; SHA-256 b3dd13377de0035695eb184018c0aedf395d5800e4d8562cbd53a8110937da4e.

### 054. gsd-map-codebase â€” plugins/skills/gsd-map-codebase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Analyze codebase with parallel mapper agents to produce .planning/codebase/ documents
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_map_codebase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/map-codebase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-map-codebase/SKILL.md:1; SHA-256 4fa042d9187ff2cd7ef1c0de000e45996b67b949f41ac1cbb458511e8b877fe1.

### 055. gsd-milestone-summary â€” plugins/skills/gsd-milestone-summary/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Generate a comprehensive project summary from milestone artifacts for team onboarding and review
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_milestone_summary`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/milestone-summary.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-milestone-summary/SKILL.md:1; SHA-256 b68d0ea3c31c0f93e8c60ceec9fec52db4e51483903fc161059e461306db921d.

### 056. gsd-new-milestone â€” plugins/skills/gsd-new-milestone/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Start a new milestone cycle — update PROJECT.md and route to requirements
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_new_milestone`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/questioning.md [UNKNOWN]; @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/templates/project.md [UNKNOWN]; @$HOME/.claude/get-shit-done/templates/requirements.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/new-milestone.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (6 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-new-milestone/SKILL.md:1; SHA-256 f7023f1b8d3062a098054935f35d133dbb22182f373669d27aa84ae26a81f236.

### 057. gsd-new-project â€” plugins/skills/gsd-new-project/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Initialize a new project with deep context gathering and PROJECT.md
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_new_project`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Task, Write, vscode_askquestions.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/questioning.md [UNKNOWN]; @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/templates/project.md [UNKNOWN]; @$HOME/.claude/get-shit-done/templates/requirements.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/new-project.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (6 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-new-project/SKILL.md:1; SHA-256 77fac9edacebd9e0ef7553943974d8568979102c730c6e63a4f5bbc79ecde214.

### 058. gsd-new-workspace â€” plugins/skills/gsd-new-workspace/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Create an isolated workspace with repo copies and independent .planning/
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_new_workspace`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/new-workspace.md [UNKNOWN]; ~/gsd-workspaces/ [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-new-workspace/SKILL.md:1; SHA-256 3d82b450e97a1965d42aa27631fb8d0b1a78367edcc0ff601a2b192ece6efdc5.

### 059. gsd-next â€” plugins/skills/gsd-next/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Automatically advance to the next logical step in the GSD workflow
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_next`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, SlashCommand.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/next.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-next/SKILL.md:1; SHA-256 9aaf6cae52200a1153bf39b02509b9318bec0b245767bcf0f10adf12fcdee667.

### 060. gsd-note â€” plugins/skills/gsd-note/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Zero-friction idea capture. Append, list, or promote notes to todos.
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_note`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/note.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-note/SKILL.md:1; SHA-256 f4e13ced73a24d98bf5bea8a8f5bdc28884e991dd1f50ed47264e5574d1d8c52.

### 061. gsd-pause-work â€” plugins/skills/gsd-pause-work/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Create context handoff when pausing work mid-phase
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_pause_work`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/pause-work.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-pause-work/SKILL.md:1; SHA-256 cc07ac8211205add16a16b38807442c1ad3314511194c28a090786cfbe44de10.

### 062. gsd-plan-milestone-gaps â€” plugins/skills/gsd-plan-milestone-gaps/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Create phases to close all gaps identified by milestone audit
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_plan_milestone_gaps`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/plan-milestone-gaps.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-plan-milestone-gaps/SKILL.md:1; SHA-256 5e861a7d8189fcff9a95ccd763c02b1463a749cd9d628f99c6f36af8b1134ce9.

### 063. gsd-plan-phase â€” plugins/skills/gsd-plan-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Create detailed phase plan (PLAN.md) with verification loop
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: agent, allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_plan_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Task, WebFetch, Write, mcp__context7__, mcp__context7__*, vscode_askquestions.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/plan-phase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-plan-phase/SKILL.md:1; SHA-256 3a951dfde86663e68add0ea54b9bfcce7e16f78a3fa96d2295eb3233bfdb3fef.

### 064. gsd-plant-seed â€” plugins/skills/gsd-plant-seed/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Capture a forward-looking idea with trigger conditions — surfaces automatically at the right milestone
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_plant_seed`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/plant-seed.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-plant-seed/SKILL.md:1; SHA-256 29a4ec10a785ef00175bdc6b65e1e5f05a2f96ecaa6d3041a838162039d97828.

### 065. gsd-pr-branch â€” plugins/skills/gsd-pr-branch/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Create a clean PR branch by filtering out .planning/ commits — ready for code review
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_pr_branch`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/pr-branch.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-pr-branch/SKILL.md:1; SHA-256 f1155a2e180d372262bb8dc354f2c24a5e036b51f6b8657b24ab10e9fc09bd5b.

### 066. gsd-profile-user â€” plugins/skills/gsd-profile-user/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Generate developer behavioral profile and create Claude-discoverable artifacts
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_profile_user`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/profile-user.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-profile-user/SKILL.md:1; SHA-256 8b89c48146c74d21f64e733330edb920879d2256f41c3b528d040c4cbbcf8715.

### 067. gsd-progress â€” plugins/skills/gsd-progress/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Check project progress, show context, and route to next action (execute or plan)
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_progress`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, SlashCommand.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/progress.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-progress/SKILL.md:1; SHA-256 03642e2b720b3fc6431909407a0be2ab688579b1fd25ac3ffb290a3e89fecd4a.

### 068. gsd-quick â€” plugins/skills/gsd-quick/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Execute a quick task with GSD guarantees (atomic commits, state tracking) but skip optional agents
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_quick`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/quick.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-quick/SKILL.md:1; SHA-256 d39bf07146b4777411c7900d1c81f1b8bf4d159b971009a78350e01965856d65.

### 069. gsd-reapply-patches â€” plugins/skills/gsd-reapply-patches/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Reapply local modifications after a GSD update
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_reapply_patches`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, claude, codex, gemini, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/ [UNKNOWN]; $HOME/.claude/gsd-local-patches [UNKNOWN]; $HOME/.codex/gsd-local-patches [UNKNOWN]; $HOME/.config/kilo/gsd-local-patches [UNKNOWN]; $HOME/.config/opencode/gsd-local-patches [UNKNOWN]; $HOME/.gemini/gsd-local-patches [UNKNOWN]; $HOME/.opencode/gsd-local-patches [UNKNOWN]; ~/} [UNKNOWN].
- Security review signals: subprocess or shell instruction (6 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-reapply-patches/SKILL.md:1; SHA-256 ed08bd46dafb1b82f249a9377a790c250e93d9b9440cf4ca88c54739bc1c57a7.

### 070. gsd-remove-phase â€” plugins/skills/gsd-remove-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Remove a future phase from roadmap and renumber subsequent phases
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_remove_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/remove-phase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-remove-phase/SKILL.md:1; SHA-256 91c83d35deb0bdc67aa9377d2c688b5bc977c6130b40fe5aeacf567d339935d5.

### 071. gsd-remove-workspace â€” plugins/skills/gsd-remove-workspace/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Remove a GSD workspace and clean up worktrees
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_remove_workspace`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/remove-workspace.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-remove-workspace/SKILL.md:1; SHA-256 181558a180eaeb28493f22ea02f882df96f311458d2e6aac503fcd7fd2e121c7.

### 072. gsd-research-phase â€” plugins/skills/gsd-research-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Research how to implement a phase (standalone - usually use /gsd-plan-phase instead)
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_research_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Task, WebSearch.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN].
- Security review signals: subprocess or shell instruction (5 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-research-phase/SKILL.md:1; SHA-256 ad15444c09d0985dfc968a801cf663f0af48a1199b4db3915fb347d15d1f17c8.

### 073. gsd-resume-work â€” plugins/skills/gsd-resume-work/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Resume work from previous session with full context restoration
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_resume_work`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, SlashCommand, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/resume-project.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-resume-work/SKILL.md:1; SHA-256 79b07462e5635271a33a95cf56e9377fa432005c8d926956720fc8a7d76ea3f9.

### 074. gsd-review-backlog â€” plugins/skills/gsd-review-backlog/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Review and promote backlog items to active milestone
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_review_backlog`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN].
- Security review signals: subprocess or shell instruction (5 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-review-backlog/SKILL.md:1; SHA-256 33bd2a32b9b10acf3bcb0e4a2c75618034924274a5395fedcfbae62cd44fc18e.

### 075. gsd-review â€” plugins/skills/gsd-review/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Request cross-AI peer review of phase plans from external AI CLIs
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_review`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, codex, gemini.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/review.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-review/SKILL.md:1; SHA-256 91387a4055680182ec821df1dead00a93fc9a7d13c34fa8f202499f29f4bfe19.

### 076. gsd-scan â€” plugins/skills/gsd-scan/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Rapid codebase assessment — lightweight alternative to /gsd-map-codebase
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_scan`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Agent, AskUserQuestion, Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/scan.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-scan/SKILL.md:1; SHA-256 c5458845b49dfbdfed63c1c01536fca2a14e1bfdac190362286f3dbcb49483d5.

### 077. gsd-secure-phase â€” plugins/skills/gsd-secure-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Retroactively verify threat mitigations for a completed phase
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_secure_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/secure-phase.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/secure-phase.md. [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-secure-phase/SKILL.md:1; SHA-256 27e7e5fbf6d3378d09b1887447ad0d98cd7952aa0d096949cc845693ea95f4c2.

### 078. gsd-session-report â€” plugins/skills/gsd-session-report/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Generate a session report with token usage estimates, work summary, and outcomes
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_session_report`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/session-report.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-session-report/SKILL.md:1; SHA-256 81a0e4d27bfa76692088c8b48302290b1861a0cc0dee72a6a0380d1e6237a4c5.

### 079. gsd-set-profile â€” plugins/skills/gsd-set-profile/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Switch model profile for GSD agents (quality/balanced/budget/inherit)
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_set_profile`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-set-profile/SKILL.md:1; SHA-256 7bc87f87ba3ff5e25062f4fb34851c0772fe8bc1745f57ec735f9a9e499b6146.

### 080. gsd-settings â€” plugins/skills/gsd-settings/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Configure GSD workflow toggles and model profile
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_settings`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/settings.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-settings/SKILL.md:1; SHA-256 b7259da0bd523c80e6b8ee1947cd58dc0cba510f96face156ec6d08fde8eccd3.

### 081. gsd-ship â€” plugins/skills/gsd-ship/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Create PR, run review, and prepare for merge after verification passes
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_ship`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/ship.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-ship/SKILL.md:1; SHA-256 b2ebd94b77bb075497641b712d8158344736ddd668d4fc67c8e07ca0574d293e.

### 082. gsd-stats â€” plugins/skills/gsd-stats/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Display project statistics — phases, plans, requirements, git metrics, and timeline
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_stats`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/stats.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-stats/SKILL.md:1; SHA-256 c07135acb61efc31d3632a9e6b74b136d981c89eb409ca63fa77e99af2a32313.

### 083. gsd-thread â€” plugins/skills/gsd-thread/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Manage persistent context threads for cross-session work
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_thread`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN].
- Security review signals: subprocess or shell instruction (7 lexical locations); destructive/publish instruction requiring review (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-thread/SKILL.md:1; SHA-256 b38e20480f1b9f719045c71c4c29839691df810e4cdb15f0ba7d6bde3c68661a.

### 084. gsd-ui-phase â€” plugins/skills/gsd-ui-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Generate UI design contract (UI-SPEC.md) for frontend phases
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_ui_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Task, WebFetch, Write, mcp__context7__, mcp__context7__*.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/ui-phase.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-ui-phase/SKILL.md:1; SHA-256 746bfc1bb4f3ce6fae2e464bdab2f48d8c9d4f3137d08b88b4d2932176ac5e63.

### 085. gsd-ui-review â€” plugins/skills/gsd-ui-review/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Retroactive 6-pillar visual audit of implemented frontend code
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_ui_review`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/ui-review.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-ui-review/SKILL.md:1; SHA-256 1d8647713ab108f8c1e795c96760438f0c496c248563327bb98e8784b0b56887.

### 086. gsd-undo â€” plugins/skills/gsd-undo/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Safe git revert. Roll back phase or plan commits using the phase manifest with dependency checks.
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_undo`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Glob, Grep, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/references/gate-prompts.md [UNKNOWN]; @$HOME/.claude/get-shit-done/references/ui-brand.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/undo.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (4 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-undo/SKILL.md:1; SHA-256 239849bab5429f5b27a8406839953db03308bf31a781700e8bed04d2707302cb.

### 087. gsd-update â€” plugins/skills/gsd-update/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Update GSD to latest version with changelog display
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_update`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash.
- Command/tool mentions (lexical; availability unknown): bash, claude, npm.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/update.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-update/SKILL.md:1; SHA-256 951bae07a8de42e3278064dfcf6ced656de8219ecf36666c508c7b760ab22dac.

### 088. gsd-validate-phase â€” plugins/skills/gsd-validate-phase/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Retroactively audit and fill Nyquist validation gaps for a completed phase
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_validate_phase`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/workflows/validate-phase.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/validate-phase.md. [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-validate-phase/SKILL.md:1; SHA-256 74679ee53b024ad835c23d9af4d0d13ddae8b3fe11e51e4a0e8e3e15278b84e1.

### 089. gsd-verify-work â€” plugins/skills/gsd-verify-work/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Validate built features through conversational UAT
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, argument-hint, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_verify_work`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Edit, Glob, Grep, Read, Task, Write.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: @$HOME/.claude/get-shit-done/templates/UAT.md [UNKNOWN]; @$HOME/.claude/get-shit-done/workflows/verify-work.md [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-verify-work/SKILL.md:1; SHA-256 1d86063f1d0c84315a340b9bf182e2599aa47de62424956d0d3e3d0dd7e0ce9d.

### 090. gsd-workstreams â€” plugins/skills/gsd-workstreams/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Manage parallel workstreams — list, create, switch, status, progress, complete, and resume
- Category: GSD project workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gsd_workstreams`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, Read.
- Command/tool mentions (lexical; availability unknown): bash, claude, node.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude/get-shit-done/bin/gsd-tools.cjs [UNKNOWN].
- Security review signals: subprocess or shell instruction (1 lexical locations); host-specific instruction (6 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gsd-workstreams/SKILL.md:1; SHA-256 7bdf822fb19886e026b03aa817c20f42b7b270da562c8423cf8738d1cffef8e7.

### 091. gtex-database â€” plugins/skills/gtex_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Use when you want to retrieve quantitative RNA expression data and variant eQTL information from the GTEx (Genotype-Tissue Expression) Project across 54 non-diseased tissue sites.
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `gtex_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, uv.
- Dependency manifests: none local; Python import names: argparse, json, science_skills, sys, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/gtex_cli.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (4 lexical locations); subprocess or shell instruction (16 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/gtex_database/SKILL.md:1; SHA-256 78a460cf471b9f8d31c276d3a8c14084d9d8a9684084befc02a2ec95ab5ac861.

### 092. hud â€” plugins/skills/hud/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Configure HUD display options (layout, presets, display elements)
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name, role, scope; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `hud`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, claude, git, node, npm.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: CLAUDE_CONFIG_DIR, OMC_DEV.
- References: no local candidates extracted.
- Host/dynamic references: ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hud/omc-hud.mjs [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/hud/omc-hud.mjs [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/settings.json [UNKNOWN]; ~/.claude/ [UNKNOWN]; ~/.claude/** [UNKNOWN]; ~/.claude/... [UNKNOWN]; ~/.claude/.omc/hud-config.json [UNKNOWN]; ~/.claude/hud/omc-hud.mjs [UNKNOWN]; ~/.claude/settings.json [UNKNOWN].
- Security review signals: host-specific instruction (30 lexical locations); subprocess or shell instruction (8 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/hud/SKILL.md:1; SHA-256 9869e131db50ac87766dd86e8257dca6c3a8b927b97c00a3756406f924d9427e.

### 093. human-protein-atlas-database â€” plugins/skills/human_protein_atlas_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Use when you want to retrieve semi-quantitative protein expression and spatial localisation data from the Human Protein Atlas (HPA).
- Category: science and research; assets: instruction-with-executables; 3 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `human_protein_atlas_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, science_skills, sys, urllib, xml.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/search-api.md [exists] Literal target exists.; scripts/hpa_cli.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (6 lexical locations); subprocess or shell instruction (13 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/human_protein_atlas_database/SKILL.md:1; SHA-256 01e90cd3ce70eedccf11f848a94e6fcb308177c0579c125d24c7316609efa1f0.

### 094. humanizer â€” plugins/skills/humanizer/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Remove signs of AI-generated writing from text. Use when editing or reviewing text to make it sound more natural and human-written. Based on Wikipedia's comprehensive "Signs of AI writing" guide. Detects and fixes patterns including: inflated symbolism, promotional language, superficial -ing analyses, vague attributions, em dash overuse, rule of three, AI vocabulary words, passive voice, negative parallelisms, and filler phrases.
- Category: writing and editorial; assets: instruction-only; 4 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: allowed-tools, compatibility, description, license, name, version; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `humanizer`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion, Edit, Glob, Grep, Read, Write.
- Command/tool mentions (lexical; availability unknown): codex.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: subprocess or shell instruction (6 lexical locations); host-specific instruction (9 lexical locations); network/API or download instruction (7 lexical locations); destructive/publish instruction requiring review (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/humanizer/SKILL.md:1; SHA-256 7c249bd0248dd642ff8aed9c6480803837b35eae50a2f8ed57eaa0b34a4d4e08.

### 095. interpro-database â€” plugins/skills/interpro_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Identify domains, families, and sites in proteins; find all proteins in a family or sharing a domain; explore species distribution for a domain; annotate genomes with protein families and GO terms. InterPro combines 14 databases (e.g., Pfam, CDD) into one searchable resource. InterPro-N significantly expands annotation and sequence coverage with deep learning. Includes domain architecture (IDA) search.
- Category: science and research; assets: instruction-with-executables; 4 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `interpro_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, collections, json, science_skills, sys, time, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/api_reference.md [exists] Literal target exists.; references/example_responses.tsv [exists] Literal target exists.; scripts/interpro_client.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (5 lexical locations); subprocess or shell instruction (23 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/interpro_database/SKILL.md:1; SHA-256 8368e6a5c630572d68d0c1078bb0ca13ea5ee04ba8f6b5d4483191d9cafce30c.

### 096. jaspar-database â€” plugins/skills/jaspar_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the JASPAR database for Transcription Factor (TF) binding profiles. Use when retrieving Position Frequency Matrices (PFMs) or Position Weight Matrices (PWMs) for specific TFs, resolving gene symbols to JASPAR Matrix IDs, or getting TF metadata. Supports multiple output formats (MEME, TRANSFAC, PFM, JASPAR, YAML).
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `jaspar_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, python, uv.
- Dependency manifests: none local; Python import names: argparse, math, re, science_skills, sys, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/jaspar_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (3 lexical locations); subprocess or shell instruction (15 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/jaspar_database/SKILL.md:1; SHA-256 da7842d2bd59a056624d5564f92716a6ade1e3ebbab37e7f8b73f381e38a12ba.

### 097. learner â€” plugins/skills/learner/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Extract a learned skill from the current conversation
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `learner`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: ${CLAUDE_CONFIG_DIR:-~/.claude}/skills/omc-learned/ [UNKNOWN].
- Security review signals: host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/learner/SKILL.md:1; SHA-256 79ee405c490d363cc981f6339cdc1ba3bd25b8a615287dc45d600828fa29be0c.

### 098. literature-search-arxiv â€” plugins/skills/literature_search_arxiv/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Search for scientific papers, preprints, and publications on arXiv. Extract metadata, abstracts, and download full-text PDFs or HTML versions of papers. Use when the user asks to find research papers, literature, or specific arXiv IDs.
- Category: science and research; assets: instruction-with-executables; 5 owned files; 3 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `literature_search_arxiv`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, os, science_skills, sys, urllib, xml.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/query_syntax.md [exists] Literal target exists.; scripts/download_paper.py [exists] Literal target exists.; scripts/download_paper_source.py [exists] Literal target exists.; scripts/search_arxiv.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (14 lexical locations); subprocess or shell instruction (7 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/literature_search_arxiv/SKILL.md:1; SHA-256 7f59ade54d832aa0f967c7f700a1b2e6b438be6e64d9fce5ae6fc43d322f1963.

### 099. literature-search-biorxiv â€” plugins/skills/literature_search_biorxiv/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Browse, filter, and download life sciences, biology, and medical preprints from bioRxiv and medRxiv. Supports fetching paper metadata by DOI, and browsing by date range with category and keyword filters. Keyword filtering is local, so date ranges MUST be narrow (1-4 weeks) with a category to prevent timeouts.
- Category: science and research; assets: instruction-with-executables; 3 owned files; 2 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `literature_search_biorxiv`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, science_skills, sys.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/search_by_dates.py [exists] Literal target exists.; scripts/search_by_doi.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (9 lexical locations); subprocess or shell instruction (6 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/literature_search_biorxiv/SKILL.md:1; SHA-256 eb25e67894896996df51d2f49196421c1a5731ba1d72dea2a309d06577f20e01.

### 100. literature-search-europepmc â€” plugins/skills/literature_search_europepmc/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Search Europe PMC for scientific literature and download open-access full texts and PDFs. Retrieve full-text XML/plain text by PMCID, get citation lists and bibliography.
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `literature_search_europepmc`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, pip, python, python3, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, json, os, re, science_skills, sys, urllib, xml.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/europepmc_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (6 lexical locations); subprocess or shell instruction (30 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/literature_search_europepmc/SKILL.md:1; SHA-256 ba9fd9798e05312e2bb159c10747eceeb1bc157f82355e5fdd69e6d357d2e369.

### 101. literature-search-openalex â€” plugins/skills/literature_search_openalex/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the OpenAlex scholarly database for research papers, authors, institutions, topics, sources, publishers, funders, geo-locations, and keywords. Use when searching academic papers, resolving DOIs, downloading open-access PDFs, finding an author's publications, aggregating bibliometric data (citation counts, h-index, impact factor), exploring the research taxonomies, or performing DOI lookups.
- Category: science and research; assets: instruction-with-executables; 11 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `literature_search_openalex`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, jq, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, dotenv, json, logging, os, re, science_skills, sys, typing, urllib.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: OPENALEX_API_KEY, PDF_BASE_URL.
- References: references/authors.md [exists] Literal target exists.; references/geo_and_language.md [exists] Literal target exists.; references/institutions.md [exists] Literal target exists.; references/publishers_funders.md [exists] Literal target exists.; references/sources.md [exists] Literal target exists.; references/taxonomy.md [exists] Literal target exists.; references/topics.md [exists] Literal target exists.; references/type_values.md [exists] Literal target exists.; references/works.md [exists] Literal target exists.; scripts/openalex_cli.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (12 lexical locations); subprocess or shell instruction (10 lexical locations); destructive/publish instruction requiring review (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/literature_search_openalex/SKILL.md:1; SHA-256 8e6b12d9830de7e99ba721ab51e7bdeec35ec9cff040761bd22996a1061c6ef3.

### 102. mcp-setup â€” plugins/skills/mcp-setup/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Configure popular MCP servers for enhanced agent capabilities
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `mcp_setup`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): bash, claude, docker, node, npx.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: EXA_API_KEY, GITHUB_PERSONAL_ACCESS_TOKEN.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (5 lexical locations); subprocess or shell instruction (8 lexical locations); host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/mcp-setup/SKILL.md:1; SHA-256 2143f8ffafb065a017876183fc9bf703774869a87ff46c7c921055ffdd225cb2.

### 103. ncbi-sequence-fetch â€” plugins/skills/ncbi_sequence_fetch/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Retrieve protein and nucleotide sequences from NCBI databases using E-utilities. Supports direct accession lookup, CDS translation, gene+organism search, locus lookup, PubMed-linked sequences, patent protein extraction, and organism+length fallback search. Use when you need to fetch biological sequences by accession, gene name, locus tag, PubMed ID, or patent number.
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ncbi_sequence_fetch`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, dotenv, json, os, re, science_skills, sys, typing, urllib, xml.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: NCBI_API_KEY.
- References: scripts/ncbi_fetch.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (7 lexical locations); subprocess or shell instruction (30 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ncbi_sequence_fetch/SKILL.md:1; SHA-256 48f9fc40c1ec6113f5e3184c327002691dcba6d2da1415a6923290329520cf95.

### 104. omc-doctor â€” plugins/skills/omc-doctor/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Diagnose and fix oh-my-claudecode installation issues
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `omc_doctor`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, WebFetch.
- Command/tool mentions (lexical; availability unknown): bash, claude, curl, node, npm.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: CLAUDE_CONFIG_DIR.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.claude} [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/CLAUDE.md [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/keyword-detector.sh [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/persistent-mode.sh [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/session-start.sh [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/CLAUDE.md [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/settings.json [UNKNOWN]; ~/.claude/... [UNKNOWN]; ~/.claude/agents/ [UNKNOWN]; ~/.claude/commands/ [UNKNOWN]; ~/.claude/hooks/ [UNKNOWN]; ~/.claude/skills/ [UNKNOWN].
- Security review signals: host-specific instruction (17 lexical locations); subprocess or shell instruction (14 lexical locations); network/API or download instruction (2 lexical locations); destructive/publish instruction requiring review (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/omc-doctor/SKILL.md:1; SHA-256 d7be9be8108d228229556e380cb71b24647843b5fd962b569f20d4b866ea5f6b.

### 105. omc-plan â€” plugins/skills/omc-plan/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Strategic planning with optional interview workflow
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, handoff, level, name, next-skill, pipeline; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `omc_plan`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): claude, codex.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (12 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/omc-plan/SKILL.md:1; SHA-256 9f7fc9a210508329b995bf1a3baf8681c11a128cd093762df5147b8107882052.

### 106. omc-reference â€” plugins/skills/omc-reference/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: OMC agent catalog, available tools, team pipeline routing, commit protocol, and skills registry. Auto-loads when delegating to agents, using OMC tools, orchestrating teams, making commits, or invoking skills.
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name, user-invocable; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `omc_reference`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: SendMessage, TaskCreate, TaskList, TaskUpdate, TeamCreate, TeamDelete.
- Command/tool mentions (lexical; availability unknown): claude, codex, gemini, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: docs/research [missing] Prose phrase captured by heuristic, not a concrete resource reference..
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/omc-reference/SKILL.md:1; SHA-256 c2cc27e1984f11c781f9828f9bc7d52421d558a37e2daba29e9ce62c4321b491.

### 107. omc-setup â€” plugins/skills/omc-setup/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Install or refresh oh-my-claudecode for plugin, npm, and local-dev setups from the canonical setup flow
- Category: agent/development workflow; assets: instruction-only; 5 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `omc_setup`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): bash, claude, jq, npm.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: CLAUDE_CONFIG_DIR.
- References: no local candidates extracted.
- Host/dynamic references: ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/.omc-config.json [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/scripts/setup-claude-md.sh [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/scripts/setup-progress.sh [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/skills/omc-setup/phases/01-install-claude-md.md [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/skills/omc-setup/phases/02-configure.md [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/skills/omc-setup/phases/03-integrations.md [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/skills/omc-setup/phases/04-welcome.md [UNKNOWN]; ~/.claude/ [UNKNOWN]; ~/.claude/... [UNKNOWN]; ~/.claude/CLAUDE.md [UNKNOWN]; ~/.claude/CLAUDE.md.backup.YYYY-MM-DD [UNKNOWN].
- Security review signals: host-specific instruction (85 lexical locations); network/API or download instruction (5 lexical locations); subprocess or shell instruction (46 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/omc-setup/SKILL.md:1; SHA-256 15176fe1e131292946756f063ebb1a0efd07d91084c20d4ed3beee71b613a934.

### 108. omc-teams â€” plugins/skills/omc-teams/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: CLI-team runtime for claude, codex, or gemini workers in tmux panes when you need process-based parallel execution
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: aliases, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `omc_teams`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: SendMessage, TeamCreate.
- Command/tool mentions (lexical; availability unknown): bash, claude, codex, gemini, npm, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: subprocess or shell instruction (13 lexical locations); host-specific instruction (5 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/omc-teams/SKILL.md:1; SHA-256 6218bcad5d3ee84f716bccfc6db85d036d8e24fbdcf626aaa75c86e6bcf36b16.

### 109. openfda-database â€” plugins/skills/openfda_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query, search, and download data from the openFDA API for drugs, devices, foods, tobacco, cosmetics, animal and veterinary products, substances, and transparency data. Use for FDA adverse events, recalls, labeling, approvals, shortages, 510(k) clearances, NDC lookups, and any FDA safety or regulatory data query across all 28 API endpoints.
- Category: science and research; assets: instruction-with-executables; 4 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `openfda_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, dotenv, json, os, science_skills, sys, typing.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: FDA_API_KEY.
- References: references/api_endpoints.md [exists] Literal target exists.; references/recipes.md [exists] Literal target exists.; scripts/openfda_query.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (9 lexical locations); subprocess or shell instruction (45 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/openfda_database/SKILL.md:1; SHA-256 3e0689ec5e2a8ef646f29892484329304ff4aa877b3ddcca27f092e808e375ab.

### 110. opentargets-database â€” plugins/skills/opentargets_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query Open Targets Platform for target-disease associations, drug target discovery, tractability/safety data, genetics/omics evidence, known drugs, for therapeutic target identification.
- Category: science and research; assets: instruction-with-executables; 3 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `opentargets_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, jq, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, re, science_skills, sys, typing.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/OpenTargets_GraphQL_Guide [missing] Broken extensionless local link: bundled references/OpenTargets_GraphQL_Guide.md exists.; references/OpenTargets_GraphQL_Guide.md [exists] Literal target exists.; scripts/query_opentargets.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (5 lexical locations); subprocess or shell instruction (7 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/opentargets_database/SKILL.md:1; SHA-256 913f317bb208b9fa2eb6d1cce4588ceecaa1dea96cea03808da8a2d3a47a671c.

### 111. pdb-database â€” plugins/skills/pdb_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Use when you want to search for or download experimentally-determined 3D structures for biomolecules (proteins, nucleic acids, bound ligands). Supports searching by sequence similarity, structure similarity, chemical and other attributes. Also use to get metadata about biomolecular structure experiments.
- Category: science and research; assets: instruction-with-executables; 5 owned files; 4 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `pdb_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, jq, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, os, science_skills, sys, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: scripts/download_coordinate_files.py [exists] Literal target exists.; scripts/fetch_pdb_metadata.py [exists] Literal target exists.; scripts/fetch_schema.py [exists] Literal target exists.; scripts/search_pdb.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (25 lexical locations); subprocess or shell instruction (28 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/pdb_database/SKILL.md:1; SHA-256 66a27110c56fd03330638cc3571825f5bcd1b49b4af1b70c83363a674222db05.

### 112. project-session-manager â€” plugins/skills/project-session-manager/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Worktree-first dev environment manager for issues, PRs, and features with optional tmux sessions
- Category: agent/development workflow; assets: instruction-with-executables; 18 owned files; 13 executable sources.
- Metadata: YAML frontmatter; keys: aliases, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `project_session_manager`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, claude, gh, git, jq, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: BITBUCKET_APP_PASSWORD, BITBUCKET_TOKEN, GITEA_TOKEN.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.psm/worktrees/$project_alias/feat-$feature_name [UNKNOWN]; $HOME/.psm/worktrees/$project_alias/issue-$issue_number [UNKNOWN]; $HOME/.psm/worktrees/$project_alias/pr-$pr_number [UNKNOWN]; ~/.psm/ [UNKNOWN]; ~/.psm/logs [UNKNOWN]; ~/.psm/projects.json [UNKNOWN]; ~/.psm/sessions.json [UNKNOWN]; ~/.psm/worktrees [UNKNOWN]; ~/.psm/worktrees/*/ [UNKNOWN]; ~/.psm/worktrees/omc/feat-auth [UNKNOWN]; ~/.psm/worktrees/omc/issue-42 [UNKNOWN]; ~/.psm/worktrees/omc/pr-123 [UNKNOWN]; ~/Workspace/my-project [UNKNOWN]; ~/Workspace/oh-my-claudecode [UNKNOWN]; ~/Workspace/omc-worktrees/ [UNKNOWN]; ~/Workspace/repo [UNKNOWN].
- Security review signals: subprocess or shell instruction (46 lexical locations); host-specific instruction (10 lexical locations); network/API or download instruction (28 lexical locations); destructive/publish instruction requiring review (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/project-session-manager/SKILL.md:1; SHA-256 886d10844915cc9e54404659cd2b7c9902aa0092ad50bd9b5402a1507c77a060.

### 113. protein-sequence-msa â€” plugins/skills/protein_sequence_msa/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Performs multiple sequence alignment of proteins with EBI Clustal Omega. Use when you need to align multiple sequences to assess similarity, domain conservation, or key residue conservation. Supports up to 4000 sequences and a maximum file size of 4 MB. Do not use to search for homologous proteins in a database (use MMseqs2, BLAST), align non-protein sequences (DNA, RNA), perform structural alignment (use Foldseek, PyMOL), or if you only have a single sequence.
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `protein_sequence_msa`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, foldseek, pymol, python, uv.
- Dependency manifests: none local; Python import names: argparse, dotenv, os, science_skills, sys, time, urllib.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: USER_EMAIL.
- References: scripts/msa_align.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (7 lexical locations); subprocess or shell instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/protein_sequence_msa/SKILL.md:1; SHA-256 4f7c3cbd496f1f7853511f5fe355db622573ad157a5d82639a0f9f6ea65d016b.

### 114. protein-sequence-similarity-search â€” plugins/skills/protein_sequence_similarity_search/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Searches for homologous protein sequences using MMseqs2 (fast, default) or BLAST (comprehensive, fallback). Trigger this whenever the user provides a protein sequence or FASTA file and asks to find homologues, sequence matches, or wants to infer protein function based on sequence similarity, but not when the user wants to infer protein function based on structural similarity.
- Category: science and research; assets: instruction-with-executables; 3 owned files; 2 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `protein_sequence_similarity_search`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, uv.
- Dependency manifests: none local; Python import names: argparse, dotenv, json, os, science_skills, shutil, sys, tarfile, tempfile, time, urllib.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: USER_EMAIL.
- References: scripts/mmseqs2_search.py [exists] Literal target exists.; scripts/uniprot_blast.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (7 lexical locations); subprocess or shell instruction (5 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/protein_sequence_similarity_search/SKILL.md:1; SHA-256 1e0fb74193855a17b46505118be1bdef898d98d2dd35048f662f1f2962cdfe24.

### 115. pubchem-database â€” plugins/skills/pubchem_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query PubChem, search by name/CID/SMILES, retrieve properties, similarity/substructure searches, bioactivity, for cheminformatics. Use when a user asks about a specific chemical, drug, or molecule.
- Category: science and research; assets: instruction-with-executables; 4 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `pubchem_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, science_skills, sys, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: PUBCHEM_BASE_URL.
- References: references/endpoints.md [exists] Literal target exists.; references/workflows.md [exists] Literal target exists.; scripts/pubchem_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (10 lexical locations); subprocess or shell instruction (29 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/pubchem_database/SKILL.md:1; SHA-256 5b445100b2cb0be61fbad9e9080570523360c86d63b57b0e4f094f0c3659084f.

### 116. pubmed-database â€” plugins/skills/pubmed_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Search PubMed for scientific literature, including published clinical trials. Fetch abstracts and full text. Link published research to biological databases (gene, protein, nucleotide, PubChem) to discover associations between papers and specific compounds or genes. Verify medical spelling, match raw citations, and cache result sets for bulk processing. Interfaces NCBI E-utilities and PMC BioC APIs.
- Category: science and research; assets: instruction-with-executables; 10 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `pubmed_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, jq, python, uv, wget.
- Dependency manifests: none local; Python import names: dotenv, inspect, json, os, science_skills, sys, urllib, xml.
- Inline dependency package declarations: python-dotenv, science-skills-common.
- Environment/credential NAMES only: NCBI_API_KEY, NCBI_TOOL, USER_EMAIL.
- References: references/bulk-workflows.md [exists] Literal target exists.; references/cross-database-linking.md [exists] Literal target exists.; references/fetch-and-resolve.md [exists] Literal target exists.; references/search-and-discovery.md [exists] Literal target exists.; references/utilities.md [exists] Literal target exists.; scripts/pubmed_api.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (9 lexical locations); subprocess or shell instruction (63 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/pubmed_database/SKILL.md:1; SHA-256 9f03c6d6357dff6683a76a2ab71a7dfc28d4ffcdfcb30d419d9915d12de15c7a.

### 117. pymol â€” plugins/skills/pymol/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Visualize, analyze, and render protein and molecular structures using PyMOL. Use when the user wants to create images of protein structures, perform structural alignments or superposition, measure distances or contacts, highlight binding sites or active site residues, color by B-factor/pLDDT, or analyze protein-ligand interactions. Do not use for docking, molecular dynamics, or sequence-only analysis.
- Category: science and research; assets: instruction-only; 3 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `pymol`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, pymol, python, uv.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: pymol-open-source-whl.
- Environment/credential NAMES only: PYOPENGL_PLATFORM.
- References: references/PYMOL_REFERENCE.md [exists] Literal target exists.; references/RECIPES.md [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (1 lexical locations); subprocess or shell instruction (5 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/pymol/SKILL.md:1; SHA-256 f32aa72c36292ab39148d3aa5cb95506a75d4c51a25a9babb2ecb10e77cc187e.

### 118. quickgo-database â€” plugins/skills/quickgo_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the QuickGO and Evidence & Conclusion Ontology (ECO) REST API. Use this when you need to map genes to biological processes, molecular functions, or cellular components, find genes associated with a specific pathway/GO term, or explore the Gene Ontology hierarchy. Do not use for querying drug targets (use OpenTargets) or mechanistic signaling pathway diagrams (use KEGG).
- Category: science and research; assets: instruction-with-executables; 6 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `quickgo_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, science_skills, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/annotations.md [exists] Literal target exists.; references/eco_terms.md [exists] Literal target exists.; references/gene_products.md [exists] Literal target exists.; references/go_terms.md [exists] Literal target exists.; scripts/quickgo_tool.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (4 lexical locations); subprocess or shell instruction (29 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/quickgo_database/SKILL.md:1; SHA-256 9fd7a9a823868432f124551fdabcb4cb9ecc83ce0210c7ad1a2822382ab93c5d.

### 119. ralph â€” plugins/skills/ralph/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Self-referential loop until task completion with configurable verification reviewer
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ralph`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): claude, codex, docker, git, npm, pip.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: docs/shared/agent-tiers.md [missing] Required host agent guide not bundled at literal local path; external host installation unknown..
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (11 lexical locations); subprocess or shell instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ralph/SKILL.md:1; SHA-256 6ad000e976043a627e4f007c7a75b38c8e9889bb119ef9b6a79a25d23e4d14a0.

### 120. ralplan â€” plugins/skills/ralplan/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Consensus planning entrypoint that auto-gates vague ralph/autopilot/team requests before execution
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ralplan`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): claude, codex, npm.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (5 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ralplan/SKILL.md:1; SHA-256 50c0dd9f144bb142c24bbe7cfc347babcda7f8b1e72e9835bb8c885a0f7b66a7.

### 121. reactome-database â€” plugins/skills/reactome_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the Reactome database (Analysis and Content Services). Use when the user asks about pathway analysis, gene list enrichment, retrieving results by token, finding unmapped or not-found identifiers, mapping identifiers, reaction participants (inputs, outputs), pathway hierarchy (including top-level pathways), diagram export, cross-reference mapping, or searching the knowledgebase.
- Category: science and research; assets: instruction-with-executables; 3 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `reactome_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, json, science_skills, sys, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: ANALYSIS_BASE_URL, CONTENT_BASE_URL.
- References: references/api_reference.md [exists] Literal target exists.; scripts/reactome_analysis.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (10 lexical locations); subprocess or shell instruction (63 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/reactome_database/SKILL.md:1; SHA-256 76d1c01ef62b652fdb57e9d3651d1fa1539384f6c6e185761a4cbc78092b9d5b.

### 122. release â€” plugins/skills/release/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Automated release workflow for oh-my-claudecode
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `release`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, claude, gh, git, npm.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: docs/CLAUDE.md [missing] Target OMC project repository path, not bundled local skill data; target workspace unknown..
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (6 lexical locations); subprocess or shell instruction (5 lexical locations); destructive/publish instruction requiring review (3 lexical locations); network/API or download instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/release/SKILL.md:1; SHA-256 ba55f3bf109d56bda15b7471855f6fed17f043c121dbfb47b8cb77c804bac960.

### 123. science-skills-common â€” plugins/skills/science_skills_common/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Shared Python package for Science Skills, currently containing http_client -- a unified HTTP client with rate limiting, retries, and exponential backoff. Not a standalone agent skill. Do not invoke directly.
- Category: science and research; assets: instruction-with-executables; 4 owned files; 2 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `science_skills_common`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): python, uv.
- Dependency manifests: plugins/skills/science_skills_common/pyproject.toml; Python import names: __future__, contextlib, datetime, email, fcntl, gzip, http, json, logging, os, random, re, time, typing, urllib.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: SCIENCE_SKILLS_USER_AGENT.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (7 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/science_skills_common/SKILL.md:1; SHA-256 3f3841cda98969cfb62d6969412f8eb26383284c141d980286350b3d02114410.

### 124. sciomc â€” plugins/skills/sciomc/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Orchestrate parallel scientist agents for comprehensive analysis with AUTO mode
- Category: science and research; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `sciomc`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: [\s\S]*? [template-or-host-path] Unknown dynamic/template target; not resolved or executed.; figures/figure-1.png [missing] Example report image output, not a claimed bundled asset.; figures/figure-2.png [missing] Example report image output, not a claimed bundled asset..
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (30 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/sciomc/SKILL.md:1; SHA-256 924954b1a1ddd65004a443e442f19455c5a457d49fa831c74d1ca153147291fd.

### 125. self-improve â€” plugins/skills/self-improve/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Autonomous evolutionary code improvement engine with tournament selection
- Category: agent/development workflow; assets: instruction-with-executables; 12 owned files; 2 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `self_improve`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): gh, git, python3.
- Dependency manifests: none local; Python import names: argparse, json, matplotlib, pathlib, sys.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: scripts/validate.sh [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (12 lexical locations); subprocess or shell instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/self-improve/SKILL.md:1; SHA-256 e243424b39adc234a307a66881a2457a5b4ee8905aa57d642178ede08fcfa183.

### 126. setup â€” plugins/skills/setup/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Use first for install/update routing — sends setup, doctor, or MCP requests to the correct OMC setup flow
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `setup`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (13 lexical locations); subprocess or shell instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/setup/SKILL.md:1; SHA-256 feeae6ab9cbbf7b23ecbe71ca1bd7691a0117a74eb63c56ff8f5653206eead41.

### 127. skill â€” plugins/skills/skill/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Manage local skills - list, add, remove, search, edit, setup wizard
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `skill`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: AskUserQuestion.
- Command/tool mentions (lexical; availability unknown): bash, claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/omc-learned [UNKNOWN]; ${CLAUDE_CONFIG_DIR:-~/.claude}/skills/omc-learned/ [UNKNOWN]; ~/.claude/skills/omc-learned/ [UNKNOWN]; ~/.claude/skills/omc-learned/custom-logger/ [UNKNOWN]; ~/.claude/skills/omc-learned/custom-logger/SKILL.md [UNKNOWN].
- Security review signals: host-specific instruction (24 lexical locations); destructive/publish instruction requiring review (1 lexical locations); subprocess or shell instruction (3 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/skill/SKILL.md:1; SHA-256 c398c96c40142f06e6427308d644627227c9c2f00fe55466a9b3a09b13986b59.

### 128. string-database â€” plugins/skills/string_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Query the STRING database for protein-protein interactions (PPIs), functional enrichment, and homology. Use when the user asks about interactions between specific proteins, interaction evidence, confidence scores, protein interaction partners, or pathway enrichments.
- Category: science and research; assets: instruction-with-executables; 6 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `string_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, python, uv.
- Dependency manifests: none local; Python import names: argparse, json, os, science_skills, sys, time, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/enrichment.md [exists] Literal target exists.; references/interactions.md [exists] Literal target exists.; references/mapping.md [exists] Literal target exists.; references/valuesranks.md [exists] Literal target exists.; scripts/string_cli.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (4 lexical locations); subprocess or shell instruction (29 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/string_database/SKILL.md:1; SHA-256 e0879d0aa4cb340af744ae91c3c71027a89c6a368d0f38717b020c28c7ea04df.

### 129. taste â€” plugins/skills/taste/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Anti-slop quality enforcement skill. Prevents generic, boring AI output. Enforces AIDA structure, varied layouts, creative formatting, and premium quality standards across all agent outputs.
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `taste`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): none extracted.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: none extracted. allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/taste/SKILL.md:1; SHA-256 63613ef308c2410861173f05c1739bcf5a15655bff77da3366e83cbe5acb972a.

### 130. team â€” plugins/skills/team/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: N coordinated agents on shared task list using Claude Code native teams
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: aliases, argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `team`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: Bash, SendMessage, TaskCreate, TaskList, TaskUpdate, TeamCreate, TeamDelete.
- Command/tool mentions (lexical; availability unknown): bash, claude, codex, gemini, git, node, npm, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: ${CLAUDE_CONFIG_DIR:-~/.claude}/teams/ [UNKNOWN]; ${CLAUDE_PLUGIN_ROOT}/scripts/cleanup-orphans.mjs [UNKNOWN]; ~/.claude/ [UNKNOWN]; ~/.claude/tasks/ [UNKNOWN]; ~/.claude/tasks/{team_name}/ [UNKNOWN]; ~/.claude/teams/ [UNKNOWN]; ~/.claude/teams/fix-ts-errors/config.json [UNKNOWN]; ~/.claude/teams/{team_name}/ [UNKNOWN].
- Security review signals: host-specific instruction (17 lexical locations); subprocess or shell instruction (9 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/team/SKILL.md:1; SHA-256 65fa3d0c6fe1bda00e36befc8eb27f74d18ed9ea9da0febfe62247b5273457fd.

### 131. trace â€” plugins/skills/trace/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Evidence-driven tracing lane that orchestrates competing tracer hypotheses in Claude built-in team mode
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: agent, argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `trace`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): claude, git.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/trace/SKILL.md:1; SHA-256 ebbb0296f63e7800172c29572c578eefba7fe9316a2ff915da025618b12f4c9b.

### 132. ucsc-conservation-and-tfbs â€” plugins/skills/ucsc_conservation_and_tfbs/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Fetch Evolutionary Conservation scores (phyloP, phastCons) and Transcription Factor Binding Sites (TFBS) from the UCSC Genome Browser. Use when analyzing whether genomic variants or regions are evolutionarily conserved, functionally important, or bounded by TF regulators across major projects (ENCODE, JASPAR, ReMap).
- Category: agent/development workflow; assets: instruction-with-executables; 4 owned files; 3 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ucsc_conservation_and_tfbs`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, uv.
- Dependency manifests: none local; Python import names: argparse, json, os, re, science_skills, sys, typing.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: UCSC_API_URL.
- References: scripts/get_conservation.py [exists] Literal target exists.; scripts/get_tfbs.py [exists] Literal target exists.; scripts/list_tracks.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (11 lexical locations); subprocess or shell instruction (17 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ucsc_conservation_and_tfbs/SKILL.md:1; SHA-256 aee058bdf569fc303ab6786182905669cc0190a85e067998cf6332e7f6f342e2.

### 133. ultraqa â€” plugins/skills/ultraqa/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: QA cycling workflow - test, verify, fix, repeat until goal met
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ultraqa`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, tmux.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (9 lexical locations); subprocess or shell instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ultraqa/SKILL.md:1; SHA-256 6086192291dcc6f9d91367b0842de9d3845b6d67e04fd7bc60dbdcb0b0a8445e.

### 134. ultrawork â€” plugins/skills/ultrawork/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Parallel execution engine for high-throughput task completion
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `ultrawork`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): git, npm.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: docs/shared/agent-tiers.md [missing] Required host agent guide not bundled at literal local path; external host installation unknown..
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (9 lexical locations); subprocess or shell instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/ultrawork/SKILL.md:1; SHA-256 2393f11d0ca3c610eceb3521f31b883d04c13a33c7c4260b81bf68fa67aee61f.

### 135. unibind-database â€” plugins/skills/unibind_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Queries the UniBind database for experimentally validated transcription factor (TF) binding sites. Use when retrieving direct TF-DNA interaction datasets, downloading binding site coordinates (BED/FASTA) for local analysis, or listing available datasets by species, cell line, or TF name. Don't use to query specific intervals, locations, genes, motif models or expression data.
- Category: science and research; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `unibind_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, jq, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, json, os, science_skills, sys, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (4 lexical locations); subprocess or shell instruction (16 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/unibind_database/SKILL.md:1; SHA-256 71ad4809adced1cdea0df1eaafddd311647094503e65751fe63a87d998ce7e3a.

### 136. uniprot-database â€” plugins/skills/uniprot_database/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Access protein metadata, function, taxonomy, and sequences across UniProtKB, UniParc, and UniRef. Use when searching for proteins, mapping identifiers, or retrieving functional annotations and publications. Don't use for sequence alignment, protein folding, or sequence similarity search (use specialized skills for those tasks).
- Category: science and research; assets: instruction-with-executables; 5 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `uniprot_database`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): bash, curl, python, uv.
- Dependency manifests: none local; Python import names: __future__, argparse, gzip, json, re, science_skills, sys, time, typing, urllib.
- Inline dependency package declarations: science-skills-common.
- Environment/credential NAMES only: none extracted.
- References: references/id_mapping_documentation.md [missing] Broken local documentation link; different file id_mapping_databases.md exists but is not the literal target.; references/search_query_fields.md [exists] Literal target exists.; references/sparql_examples.md [exists] Literal target exists.; scripts/uniprot_tools.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: network/API or download instruction (30 lexical locations); subprocess or shell instruction (24 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/uniprot_database/SKILL.md:1; SHA-256 0aa705969d0efbfa1d00f3ab532cee45cc6f98728e105ec674368549e7594212.

### 137. uv â€” plugins/skills/uv/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Checks whether the uv Python package manager is installed and installs it if missing. Ensures uv is on PATH. Use when another skill requires uv as a prerequisite.
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `uv`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): curl, python, uv.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: $HOME/.local/bin/uv [UNKNOWN]; $HOME/.local/bin:$PATH [UNKNOWN].
- Security review signals: network/API or download instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/uv/SKILL.md:1; SHA-256 0c8cfa3e8aadfea0088405e6da35769a8811ce6063529ca9bb170a96300e7e0f.

### 138. visual-verdict â€” plugins/skills/visual-verdict/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Structured visual QA verdict for screenshot-to-reference comparisons
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `visual_verdict`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): none extracted.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (1 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/visual-verdict/SKILL.md:1; SHA-256 c123870970056561cc8e92313532993c6d2aaa9599629b9e185b8db4c69454f9.

### 139. wiki â€” plugins/skills/wiki/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: LLM Wiki — persistent markdown knowledge base that compounds across sessions (Karpathy model)
- Category: agent/development workflow; assets: instruction-only; 1 owned files; 0 executable sources.
- Metadata: YAML frontmatter; keys: description, name, triggers; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `wiki`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): none extracted.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: none extracted. allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/wiki/SKILL.md:1; SHA-256 1b95d2da6a18d8fc2a274b34b75e681bf0d69897fe8daf2fafa0b303f34db423.

### 140. workflow-skill-creator â€” plugins/skills/workflow_skill_creator/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Distills a completed user workflow or interaction into a reusable agent skill. Use when the user asks to turn their workflow, interaction, or multi-step process into a skill, or when they say "make this a skill", "create a skill from what we just did", "package this workflow" or similar. Do not use for creating skills from scratch without an existing workflow (use a generic skill-creator for that).
- Category: agent/development workflow; assets: instruction-with-executables; 2 owned files; 1 executable sources.
- Metadata: YAML frontmatter; keys: description, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `workflow_skill_creator`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): python, python3, uv.
- Dependency manifests: none local; Python import names: argparse, json, sys, time, urllib.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: references/cli_script_template.py [exists] Literal target exists..
- Host/dynamic references: none extracted.
- Security review signals: subprocess or shell instruction (1 lexical locations); network/API or download instruction (2 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/workflow_skill_creator/SKILL.md:1; SHA-256 14a4086265b52a4c385ee61045ede3a9464c5f5d4872c6b646354d3f00bec566.

### 141. writer-memory â€” plugins/skills/writer-memory/SKILL.md

- Classification: **PARTIAL / SOURCE VERIFIED**; practical verification **UNVERIFIED**; individual exact runtime test IDs: none.
- Declared purpose: Agentic memory system for writers - track characters, relationships, scenes, and themes
- Category: writing and editorial; assets: instruction-with-executables; 7 owned files; 5 executable sources.
- Metadata: YAML frontmatter; keys: argument-hint, description, level, name; validity: valid.
- Discoverability: accepted (accepted by current loader); normalized name `writer_memory`; dashboard direct child: True; collision paths: none.
- Activation: Instruction text loaded by legacy execute_skill XML branch; no dedicated executable dispatch or native per-skill integration.
- Tool requirements declared/mentioned: none extracted.
- Command/tool mentions (lexical; availability unknown): claude.
- Dependency manifests: none local; Python import names: none.
- Inline dependency package declarations: none extracted.
- Environment/credential NAMES only: none extracted.
- References: no local candidates extracted.
- Host/dynamic references: none extracted.
- Security review signals: host-specific instruction (20 lexical locations). allowed-tools is instruction metadata; no enforcement in loader.
- Evidence: plugins/skills/writer-memory/SKILL.md:1; SHA-256 f8da9933ed403caa7b142023367d950a71e0e4ccea9c859696b277e7eb5f5ebd.

## Limitations

- Static-only inventory, not full validation, security certification or runtime readiness.
- No plugin execution/import, dependency installation, network calls or credential validation.
- Never reads .env or .env.*; skips hidden files/directories, symlinks and dependency caches.
- Credential indicators are lexical matches; only file and line numbers are emitted, never values.
- Local Markdown links and explicit scripts/references/docs/lib/assets paths are heuristic; templates and host paths need manual review.
- Python scripts are parsed with ast only; other executable types are inventoried without syntax validation.
- Manifests are inventoried and hashed, not resolved; imported modules need not be installable packages.
- Snapshot includes local dirty skill content; no plugin or user data is modified.
- Hidden/cache/.git content is counted only at skipped root and not inspected; no exhaustive security claim for those subtrees.
- All instruction files and owned eligible text sources statically inspected. References are lexical candidates; arbitrary prose, shell expansion and transitive host resources may require manual review.
- SOURCE VERIFIED individual entry means instruction/file evidence only; practical ability remains UNVERIFIED. PARTIAL means installed instruction/script, not completed integration.
- No real user-data stores or environment files opened; generated skill data not read.
