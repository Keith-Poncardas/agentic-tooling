# Configuration & Project Structure Reference

## `.agentic/config.yaml` Schema

```yaml
project:
  name: my-project
  description: ""

agents:
  enabled:
    - antigravity
    - claude        # Supported: antigravity, claude, cursor, copilot, gemini

workflow:
  mode: individual           # individual (default, zero team overhead) | team (multi-developer mode)
  database:
    enabled: true            # Set false for database-free projects
    paradigm: auto           # auto | relational | document | hybrid
  design:
    enabled: true            # Set false (--no-design) for UI-free projects
    preferred_skill: ""      # Optional external or imported skill (e.g., "frontend-design")
    framework: auto          # Optional UI hint (e.g., "tailwind", "shadcn", "mui")
  roadmap:
    allow_parallel_specs: false
  team:
    preset: lite                      # lite (default for new teams) | standard | strict
    boundary_enforcement: off         # strict | warn | off (preset default: lite=off, standard=warn, strict=strict)
    allow_parallel_across_owners: true
    max_active_per_developer: 1
    require_integration_gate: false   # true in standard/strict (routes connected specs to PENDING INTEGRATION)
    auto_branch_per_feature: true     # Coordinates with workflow.git.enabled when true
    require_architecture_map: false   # true in standard/strict
    require_lead: true                # Enforce >= 1 Lead Developer in docs/team/roster.yaml
    require_email: true               # Require unique valid email per roster member
    lead_only_completion: false       # true in strict (only Lead may stamp completion/integration)
    allow_dev_bug_draft: false        # Opt-in: allow Developers to submit draft FIX-NNN entries (without --start)
  git:
    enabled: false               # Opt-in Git Workflow & Release Management module
    strategy: gitflow            # gitflow (main + develop) | github-flow (main only)
    production_branch: "main"
    development_branch: "develop"
    branch_per_spec: false
    branch_prefix: "spec/"
    feature_branch_prefix: "feature/"
    fix_branch_prefix: "fix/"
    refactor_branch_prefix: "refactor/"
    hotfix_branch_prefix: "hotfix/"
    remote: "origin"
    merge_mode: local            # local (--no-ff + guarded push) | pr (gh pr create)
    tag_prefix: "v"
    changelog: true
    version_files: []            # Empty = auto-detect pyproject.toml, package.json, Cargo.toml, VERSION
    deploy:
      auto_deploy: false

commands:
  test: ""          # Executed by 'atool verify'
  lint: ""
  typecheck: ""
  build: ""
  deploy_dev: ""    # Executed ONLY when explicitly requested via '--deploy'
  deploy_prod: ""   # Executed ONLY when explicitly requested via '--deploy --confirm-prod'
```

Update any setting from the CLI (and auto-sync adapters when needed):

```bash
atool config set workflow.database.enabled false
atool config set agents.enabled antigravity,claude,cursor
atool config set commands.test "uv run pytest"
```

---

## Directory Ownership Map

| Path | Owner | Upgraded by `atool upgrade`? | Purpose |
|---|---|---|---|
| `.agentic/core/` | Tool-managed | Yes (SHA-256 manifest tracked) | Universal rules, 6 agent roles, 15 skills, prompts, templates |
| `.agentic/manifest.json` | Tool-managed | Yes | Tracks core hashes & generated adapter paths |
| `.agentic/custom/` | **User-owned** | Never overwritten | Project-specific skills, rules, agents, prompts (overrides `core`) |
| `.agentic/config.yaml` | **User-owned** | Never overwritten | Project configuration & verification command bindings |
| `.agentic/memory/` | **User-owned** | Never overwritten | Git-tracked ADRs, conventions, glossary, lessons learned |
| `.agentic/tools/` | **User-owned** | Never overwritten | Declarative MCP reference template |
| `docs/` & `specs/` | **User-owned** | Never overwritten | Context, DB design, roadmap, optional `docs/team/` (Team Mode only), and specification workspaces |
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | Shared | Managed marker block only | Preserves developer prose outside `<!-- ATOOL:BEGIN/END -->` |
| `.agents/`, `.claude/skills/`, `.cursor/`, `.github/prompts/`, `.gemini/commands/` | Compiled by `atool sync` | Recompiled on `sync` | Native agent entrypoints (auto-pruned if agent disabled) |
