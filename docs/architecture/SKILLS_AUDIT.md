# Skills Audit

Status: **static-only**

Skills inventoried: 141

## Limitations

- Static-only inventory, not full validation, security certification or runtime readiness.
- No plugin execution/import, dependency installation, network calls or credential validation.
- Never reads .env or .env.*; skips hidden files/directories, symlinks and dependency caches.
- Credential indicators are lexical matches; only file and line numbers are emitted, never values.
- Local Markdown links and explicit scripts/references/docs/lib/assets paths are heuristic; templates and host paths need manual review.
- Python scripts are parsed with ast only; other executable types are inventoried without syntax validation.
- Manifests are inventoried and hashed, not resolved; imported modules need not be installable packages.
- Snapshot includes local dirty skill content; no plugin or user data is modified.

## Duplicates

```json
{
  "duplicate_names": {
    "alphafold-database-fetch-and-analyze": [
      "plugins/skills/SKILL.md",
      "plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md"
    ]
  },
  "duplicate_content": {
    "ceda79d0f588bf973316470d191ec4a5c5b7267b40ea3bdf13eacc647924c2f0": [
      "plugins/skills/SKILL.md",
      "plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md"
    ]
  }
}
```

## Individual Skills

### plugins/skills/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 3
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/ai-slop-cleaner/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/alphafold_database_fetch_and_analyze/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 3
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/alphagenome_single_variant_analysis/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 7
- Dependency manifests: plugins/skills/alphagenome_single_variant_analysis/pyproject.toml
- Credential indicator files: 6
- Reference review: no unresolved candidates

### plugins/skills/ask/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/autopilot/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/cancel/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/ccg/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/chembl_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/clinical_trials_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/clinvar_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: scripts/dbsnp_cli.py (missing)

### plugins/skills/configure-notifications/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/dbsnp_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/deep-dive/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/deep-interview/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/deepinit/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: docs/AGENTS.md (missing)

### plugins/skills/embl_ebi_ols/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 8
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/encode_ccres_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 2
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/ensembl_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/external-context/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: url (missing)

### plugins/skills/foldseek_structural_search/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gnomad_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 3
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-add-backlog/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-add-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-add-tests/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-add-todo/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-analyze-dependencies/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-audit-fix/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-audit-milestone/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-audit-uat/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-autonomous/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-check-todos/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-cleanup/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-code-review-fix/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-code-review/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-complete-milestone/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-debug/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-discuss-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-do/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-docs-update/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/gsd-execute-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/gsd-explore/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-fast/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-forensics/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-health/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-help/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-import/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-insert-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-intel/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-join-discord/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-list-phase-assumptions/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-list-workspaces/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-manager/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-map-codebase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-milestone-summary/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-new-milestone/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-new-project/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-new-workspace/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-next/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-note/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-pause-work/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-plan-milestone-gaps/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-plan-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-plant-seed/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-pr-branch/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-profile-user/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-progress/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-quick/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-reapply-patches/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-remove-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-remove-workspace/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-research-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-resume-work/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-review-backlog/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-review/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-scan/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-secure-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-session-report/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/gsd-set-profile/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-settings/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-ship/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-stats/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-thread/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-ui-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-ui-review/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-undo/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-update/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-validate-phase/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-verify-work/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gsd-workstreams/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/gtex_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/hud/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/human_protein_atlas_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/humanizer/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/interpro_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/jaspar_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/learner/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/literature_search_arxiv/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 3
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/literature_search_biorxiv/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 2
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/literature_search_europepmc/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/literature_search_openalex/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/mcp-setup/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/ncbi_sequence_fetch/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/omc-doctor/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/omc-plan/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/omc-reference/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: docs/research (missing)

### plugins/skills/omc-setup/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/omc-teams/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/openfda_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/opentargets_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: references/OpenTargets_GraphQL_Guide (missing)

### plugins/skills/pdb_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 4
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/project-session-manager/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 13
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/protein_sequence_msa/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/protein_sequence_similarity_search/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 2
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/pubchem_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/pubmed_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/pymol/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/quickgo_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/ralph/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: docs/shared/agent-tiers.md (missing)

### plugins/skills/ralplan/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/reactome_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 2
- Reference review: no unresolved candidates

### plugins/skills/release/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: docs/CLAUDE.md (missing)

### plugins/skills/science_skills_common/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 2
- Dependency manifests: plugins/skills/science_skills_common/pyproject.toml
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/sciomc/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: [\s\S]*? (template-or-host-path); figures/figure-1.png (missing); figures/figure-2.png (missing)

### plugins/skills/self-improve/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 2
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/setup/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/skill/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/string_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/taste/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/team/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/trace/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/ucsc_conservation_and_tfbs/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 3
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/ultraqa/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/ultrawork/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: docs/shared/agent-tiers.md (missing)

### plugins/skills/unibind_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/uniprot_database/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: references/id_mapping_documentation.md (missing)

### plugins/skills/uv/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/visual-verdict/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/wiki/SKILL.md

- Kind: instruction-only
- Frontmatter/issues: no static issues recorded
- Executable files: 0
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

### plugins/skills/workflow_skill_creator/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 1
- Dependency manifests: none local
- Credential indicator files: 1
- Reference review: no unresolved candidates

### plugins/skills/writer-memory/SKILL.md

- Kind: instruction-with-executables
- Frontmatter/issues: no static issues recorded
- Executable files: 5
- Dependency manifests: none local
- Credential indicator files: 0
- Reference review: no unresolved candidates

Machine-readable JSON contains per-file hashes, imports, reference results and indicator line numbers.
