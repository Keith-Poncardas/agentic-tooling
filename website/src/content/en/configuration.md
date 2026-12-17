---
title: Configuration Reference
description: Complete beginner-friendly guide to .agentic/config.yaml—every setting, default value, allowed option, stack auto-detection rule, and atool config CLI command verified directly against src/agentic_tooling/config.py.
keywords: [configuration, config.yaml, atool config, workflow.mode, workflow.team, workflow.git, commands, agents.enabled, stack detection]
---

## Overview of `.agentic/config.yaml` {#overview}

Every `atool`-managed repository keeps its project settings in one human-readable YAML file: **`.agentic/config.yaml`**.

You can either edit `.agentic/config.yaml` directly in your editor and run `atool sync`, **or** update any value safely from the terminal using `atool config set` (which validates types and automatically runs `atool sync`!).

## Complete Schema & Defaults {#full-schema}

Below is the exact v0.6.0 schema defined in `src/agentic_tooling/config.py`:

```yaml title=".agentic/config.yaml"
project:
  name: my-project
  description: ""

agents:
  enabled:
    - antigravity
    - claude        # Supported: antigravity, claude, cursor, copilot, gemini

workflow:
  mode: individual           # individual (default) | team (opt-in multi-developer mode)
  database:
    enabled: true            # Set false (--no-db) for database-free projects
    paradigm: auto           # auto | relational | document | hybrid
  design:
    enabled: true            # Set false (--no-design) for UI-free projects
    preferred_skill: ""      # Optional external or imported design skill name
    framework: auto          # Optional UI hint (e.g., "tailwind", "shadcn", "mui")
  roadmap:
    allow_parallel_specs: false
  team:
    preset: lite                      # lite (default) | standard | strict
    boundary_enforcement: warn        # strict | warn | off
    allow_parallel_across_owners: true
    max_active_per_developer: 1
    require_integration_gate: false   # false in lite; true in standard/strict
    auto_branch_per_feature: false    # false in lite; true in standard/strict
    require_architecture_map: false   # false in lite; true in standard/strict
    require_lead: true                # require >= 1 Lead Developer in roster
    require_email: true               # require unique valid email per member
    lead_only_completion: false       # true in strict (Lead-only roadmap complete)
    allow_dev_bug_draft: false        # allow Developers to draft FIX-NNN for Lead triage
  git:
    enabled: false               # Opt-in Git Workflow & Release Management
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
  lint: ""          # Executed by 'atool verify' & lightweight 'atool git commit'
  typecheck: ""     # Executed by 'atool verify' & lightweight 'atool git commit'
  build: ""         # Executed by 'atool verify'
  deploy_dev: ""    # Executed ONLY with explicit 'atool git deploy-prep --env dev --deploy'
  deploy_prod: ""   # Executed ONLY with explicit '--env prod --deploy --confirm-prod'
```

## Section-by-Section Settings Breakdown {#settings-breakdown}

### `project` & `agents` {#section-project-agents}

| Key | Default | Allowed Values & Behavior |
|---|---|---|
| `project.name` | Folder name | Display name shown in `AGENTS.md`, `ROADMAP.md`, and `atool status`. |
| `project.description` | `""` | Optional 1-line description of your repository. |
| `agents.enabled` | `["antigravity", "claude"]` | List of any combination of `antigravity`, `claude`, `cursor`, `copilot`, `gemini`. `AGENTS.md` (`generic`) is **always** compiled automatically. Removing an agent cleanly prunes its old files on `atool sync`. |

### `workflow.mode`, `database`, `design` & `roadmap` {#section-workflow-core}

| Key | Default | Allowed Values & Behavior |
|---|---|---|
| `workflow.mode` | `individual` | `individual` (lightweight solo default, zero `docs/team/` files) or `team` (enables v0.6.0 Team Mode + dynamic `team-workflow` rule). |
| `workflow.database.enabled` | `true` | Set `false` for database-free projects (CLI tools, libraries, static sites) so Phase 4a is marked `not-applicable`. |
| `workflow.database.paradigm` | `auto` | `auto`, `relational`, `document`, or `hybrid`. Guides `/agentic-db`. |
| `workflow.design.enabled` | `true` | Set `false` for UI-free backend/CLI projects so Phase 4b is marked `not-applicable`. |
| `workflow.design.preferred_skill` | `""` | Name of an external/global or imported design skill (e.g. `frontend-design`, `ui-ux-pro-max`). When non-empty, `atool sync` compiles a dynamic `design-preferences` rule across all enabled agents. |
| `workflow.design.framework` | `auto` | Optional UI framework hint (`tailwind`, `shadcn`, `mui`, etc.). |
| `workflow.roadmap.allow_parallel_specs` | `false` | Allows multiple `IN PROGRESS` feature specs in Individual Mode without passing `--allow-parallel`. |

### `workflow.team` (Active When `workflow.mode: team`) {#section-workflow-team}

| Key | Default (`lite`) | Behavior |
|---|---|---|
| `workflow.team.preset` | `lite` | Progressive Team Mode profile: `lite` (lightweight role-governed teams), `standard` (full v0.4.0 boundaries, architecture map & integration gate), or `strict` (strict boundaries + Lead-only completion). Setting via `atool team preset <name>` or `atool config set workflow.team.preset <name>` updates all preset-managed flags; individual flags can still be overridden. Upgraded v0.4.0 Team Mode repos infer `standard` automatically. |
| `workflow.team.boundary_enforcement` | `warn` | `strict` (exit `1` everywhere on boundary violation; default in `strict` preset), `warn` (exit `2` during `dev`/`check`, strict exit `1` during `verify`/`integrate` unless `--override`), or `off`. |
| `workflow.team.allow_parallel_across_owners` | `true` | Lets distinct developers run `IN PROGRESS` specs concurrently in Team Mode while preventing duplicate work. |
| `workflow.team.max_active_per_developer` | `1` | Maximum concurrent `IN PROGRESS` feature specs assigned to a single developer (minimum `1`). |
| `workflow.team.require_integration_gate` | `false` (`true` in `standard`/`strict`) | Automatically routes verified Team Mode features that have dependencies, contracts, or integration points to `PENDING INTEGRATION` until `atool team integrate <spec>` passes. |
| `workflow.team.auto_branch_per_feature` | `false` (`true` in `standard`/`strict`) | Coordinates feature branch naming with `workflow.git` when Git workflow is also enabled. |
| `workflow.team.require_architecture_map` | `false` (`true` in `standard`/`strict`) | Controls whether `docs/team/architecture-map.yaml` is scaffolded on init and enforced during `atool check`. |
| `workflow.team.require_lead` | `true` | Governance policy requiring at least one `lead` member in `docs/team/roster.yaml`. |
| `workflow.team.require_email` | `true` | Governance policy requiring a unique, valid email address per roster member. |
| `workflow.team.lead_only_completion` | `false` (`true` in `strict`) | When `true`, only a Lead Developer may run `atool roadmap complete <spec-id>`. |
| `workflow.team.allow_dev_bug_draft` | `false` | When `true`, non-Lead Developers may draft `FIX-NNN` bug reports (`status: draft`) for Lead triage; when `false`, bug fixes are Lead-created and assigned. |

### `workflow.git` (Opt-In Git Workflow & Releases) {#section-workflow-git}

| Key | Default | Behavior |
|---|---|---|
| `workflow.git.enabled` | `false` | Turns on `atool git` guard rails and compiles the dynamic `git-workflow` rule into all enabled adapters on `atool sync`. |
| `workflow.git.strategy` | `gitflow` | `gitflow` (`main` + `develop`) or `github-flow` (`main` only). |
| `workflow.git.production_branch` / `development_branch` | `main` / `develop` | Protected production branch and integration branch names. |
| `workflow.git.branch_per_spec` | `false` | Automatically creates a branch when running `atool roadmap start <spec>`. |
| `workflow.git.*_prefix` | `spec/`, `feature/`, `fix/`, `refactor/`, `hotfix/` | Configurable branch naming prefixes. |
| `workflow.git.remote` | `origin` | Expected remote name; local-only repos without a remote work cleanly for all local commands. |
| `workflow.git.merge_mode` | `local` | `local` (`--no-ff` merge + guarded push) or `pr` (creates PR via GitHub CLI `gh`). |
| `workflow.git.tag_prefix` / `changelog` / `version_files` | `v` / `true` / `[]` | Controls SemVer tags (`v0.4.0`), `CHANGELOG.md` updates, and version manifest syncing. |
| `workflow.git.deploy.auto_deploy` | `false` | Safety lock—`atool` never auto-deploys unless you explicitly pass `--deploy` (and `--confirm-prod` for production). |

### `commands` (Verification & Deployment Hooks) {#section-commands}

| Key | Run By | Example |
|---|---|---|
| `commands.test` | `atool verify` | `"uv run pytest"` or `"npm test"` |
| `commands.lint` | `atool verify`, `atool git commit` | `"uv run ruff check src tests"` or `"npm run lint"` |
| `commands.typecheck` | `atool verify`, `atool git commit` | `"uv run mypy ."` or `"npm run typecheck"` |
| `commands.build` | `atool verify` | `"npm run build"` or `"cargo build"` |
| `commands.deploy_dev` / `deploy_prod` | `atool git deploy-prep --deploy` | Custom shell command (empty by default; never runs automatically). |

## Viewing & Updating Config via CLI (`atool config`) {#cli-config}

You never need to guess YAML syntax—use `atool config` from inside your project folder:

```terminal
# shell: PowerShell
# caption: Inspect current config, read one key, and update settings with auto-sync
atool config show
atool config get workflow.mode
atool config set workflow.database.enabled false
atool config set agents.enabled antigravity,claude,cursor
atool config set commands.test "uv run pytest"
---output---
Updated commands.test = "uv run pytest"
Synced adapters cleanly.
```

:::tip Type Coercion Built In
`atool config set` automatically converts values based on the key's schema type (`true`/`false`/`yes`/`no`/`1`/`0` for booleans, comma-separated items like `antigravity,claude` for lists, integers for `max_active_per_developer`). Pass `--no-sync` if you want to batch several config updates before running `atool sync` once.
:::

## Stack Auto-Detection Rules {#stack-auto-detection}

When you run `atool init` or `atool migrate` in a repository that already has a manifest file, `config.py` (`detect_project_commands`) suggests default `commands.*` automatically:

| Detected Manifest | Auto-Detected Verification Commands |
|---|---|
| **`pyproject.toml`** | `pytest` (prefixed with `uv run ` if `uv.lock` or `dependency-groups` exists), `ruff check .`, `mypy .` or `pyright`. |
| **`package.json`** | Detects `pnpm`, `yarn`, `bun run`, or `npm` from lockfile, then maps existing `test`, `lint`, `typecheck` (or `type-check`), and `build` scripts. |
| **`go.mod`** | `go test ./...`, `go vet ./...`, `go build ./...`. |
| **`Cargo.toml`** | `cargo test`, `cargo clippy --all-targets`, `cargo build`. |

## Non-Destructive Upgrades (`atool upgrade`) {#upgrade-migration}

When you install a newer version of `atool` (for example upgrading from `v0.3.0` to `v0.4.0`), run `atool upgrade` inside your project:

```terminal
# shell: PowerShell
# caption: Safely migrate new config defaults and update unmodified core skills
atool upgrade
---output---
Upgraded .agentic/core/ assets (0 user customizations overwritten)
Migrated new config defaults into .agentic/config.yaml: workflow.mode, workflow.team.*
Synced adapters cleanly.
```

Your existing custom values in `.agentic/config.yaml` are **never overwritten**—only newly introduced keys are filled in with safe defaults!

## Next Steps {#next-steps}

See how all of these settings come together across solo and team projects in [Development Workflows](doc:development-workflows), [Individual Mode](doc:individual-development), and [Team Mode (v0.6.0)](doc:team-development).
