---
title: Core Concepts & Architecture
description: Understand how agentic-tooling (atool) is organized internally—every source module, directory ownership boundary, SHA-256 drift detection, Hard Ambiguity Gate, multi-agent compiler, and generated artifact.
keywords: [core concepts, architecture, .agentic, core, custom, manifest, frontmatter, drift, sha-256, adapters, exit codes, roadmap, memory]
---

## Architecture Philosophy {#architecture-philosophy}

`agentic-tooling` (`atool`) is built on four clear engineering pillars:

1. **Deterministic Python CLI + AI Agent Skills:** Python handles repeatable checks (file scaffolding, YAML parsing, SHA-256 drift checks, dependency graphs, boundary enforcement, test execution) with **zero LLM API calls**. Your AI coding agent handles reasoning, interviewing, spec writing, and coding using the compiled `/agentic-*` skills.
2. **Single Source of Truth (`.agentic/`):** Instead of editing 5 different IDE config formats by hand, everything lives under `.agentic/` and compiles outward via `atool sync`.
3. **Zero Silent Overwrites:** Tool-owned files (`.agentic/core/`) are tracked by SHA-256 hashes in `.agentic/manifest.json`, while developer-owned content (`.agentic/custom/`, `.agentic/config.yaml`, `.agentic/memory/`, `docs/`, `specs/`, and text outside `<!-- ATOOL:BEGIN/END -->` markers) is never clobbered on upgrade or migration.
4. **Explicit Human Approval Gates:** Nothing moves forward silently—key documents require explicit `atool approve` (with zero unanswered open questions), and no spec becomes `IMPLEMENTED` without verification evidence + human sign-off.

```mermaid caption="How .agentic/ compiles into multi-agent outputs and enforces SDD gates"
flowchart TD
  Core[".agentic/core/ (Tool-managed + SHA-256 manifest)"] --> Sync["atool sync (Custom wins on collision)"]
  Custom[".agentic/custom/ (User-owned overrides)"] --> Sync
  Cfg[".agentic/config.yaml (Modes, Agents, Commands)"] --> Sync
  Sync --> A1["Antigravity (.agents/skills + workflows + rules)"]
  Sync --> A2["Claude Code (CLAUDE.md + .claude/skills)"]
  Sync --> A3["Cursor (.cursor/rules + commands)"]
  Sync --> A4["GitHub Copilot (.github/copilot-instructions + prompts)"]
  Sync --> A5["Gemini CLI (GEMINI.md + .gemini/commands)"]
  Sync --> A6["Generic (AGENTS.md)"]
```

## Project Directory & Ownership Map {#directory-ownership}

When you run `atool init` (or `atool migrate`) inside a project, `atool` organizes files into strict ownership zones so upgrades stay 100% safe:

| Directory / File | Who Owns It? | Touched by `atool upgrade`? | Purpose |
|---|---|---|---|
| `.agentic/core/` | Tool-managed | Yes (only unmodified files) | Bundled rules (`01-sdd-workflow.md`, `02-artifact-hygiene.md`), 6 agent roles, 15 core skills, 2 prompts, and 16 Markdown/YAML templates. |
| `.agentic/manifest.json` | Tool-managed | Yes | Stores SHA-256 hashes of `.agentic/core/` files plus the exact list of compiled adapter files so disabled agents are pruned cleanly. |
| `.agentic/custom/` | **You (User)** | **Never overwritten** | Your own custom skills, rules, agents, or prompts. Overrides `.agentic/core/` whenever filenames match. |
| `.agentic/config.yaml` | **You (User)** | Non-destructive key migration only | Project name, enabled agents, `workflow.mode`, optional DB/Design/Git/Team settings, and `commands.*`. |
| `.agentic/memory/` | **You (User)** | **Never overwritten** | Four Git-tracked Markdown files: `decisions.md`, `conventions.md`, `glossary.md`, and `lessons-learned.md`. |
| `.agentic/tools/mcp-template.json` | **You (User)** | **Never overwritten** | Starter reference template for MCP server definitions. |
| `docs/context/` | **You (User)** | **Never overwritten** | `raw-requirements.md` (immutable verbatim snapshots) and `project-context.md` (authoritative project blueprint). |
| `docs/database/` & `docs/design/` | **You (User)** | **Never overwritten** | Optional Phase 4a (`erd.md`, `architecture.md`) and Phase 4b (`design-system.md`, `tokens.json`, `references/`). |
| `docs/roadmap/` | **You (User)** | **Never overwritten** | `roadmap.yaml` (single source of truth) and auto-rendered `ROADMAP.md`. |
| `docs/changes/` | **You (User)** | **Never overwritten** | Day-2 multi-feature/epic intake briefs (`BATCH-NNN-*.md`). |
| `docs/team/` *(Team Mode only)* | **You (User)** | **Never overwritten** | Created **only** when `workflow.mode: team`: `roster.yaml`, `guidelines.md`, optional `architecture-map.yaml`, `contracts/<id>.md`, isolated `features/<spec-id>.yaml`, and generated `BOARD.md`. |
| `specs/` | **You (User)** | **Never overwritten** | Per-spec folders (`specs/<ID>-<slug>/{spec,plan,tasks,verification,integration}.md` and `specs/FIX-NNN-<slug>/{fix,verification}.md`). |
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | Shared | Managed block only | `atool sync` updates only the section inside `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->`, keeping all your custom prose untouched. |
| `.agents/`, `.claude/skills/`, `.cursor/`, `.github/prompts/`, `.gemini/commands/` | Compiled | Recompiled by `atool sync` | Native entrypoints generated from `.agentic/core/` + `.agentic/custom/` using Unix LF (`\n`) line endings. |

## YAML Frontmatter, Hashing & Drift Detection {#frontmatter-and-drift}

Every canonical Markdown artifact (`project-context.md`, `erd.md`, `architecture.md`, `design-system.md`, `BATCH-*.md`, `spec.md`, `fix.md`, and Team Mode `contracts/*.md`) begins with a small YAML header called **frontmatter**:

```yaml title="Example YAML frontmatter in specs/FEAT-001-.../spec.md"
---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T12:00:00Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---
```

How `atool` uses this automatically (`src/agentic_tooling/frontmatter.py`):
- **SHA-256 Body Hashing:** Whenever you run `atool approve <artifact>`, `atool` hashes the body content and stamps the current upstream hashes into the artifact.
- **Smart Drift Detection:** When you run `atool check`, it compares each active artifact's recorded `upstream_hashes` against the current hash of `project-context.md` (and `database`, `design`, `architecture-map`, and `contracts` when applicable). Historical `IMPLEMENTED` and `SUPERSEDED` specs are intentionally skipped so completed history never triggers false alarms.
- **Hard Ambiguity Gate:** `atool approve spec|fix|batch|contract|architecture-map` inspects the `## Open Questions & Ambiguities` section. If **even one** unchecked `- [ ]` item remains, approval is **deterministically rejected** (exit code `2`) until resolved via `/agentic-grill` (unless explicitly overridden with `--force`).

:::warning Never Strip YAML Frontmatter
When editing a canonical Markdown file manually, always keep the `--- ... ---` block at the top intact so `atool check` and `atool approve` can continue tracking status and upstream hashes accurately.
:::

## Deterministic Exit Code Contract {#exit-codes}

Every `atool` command follows a strict 3-code contract so both humans and AI agents know immediately what happened:

| Exit Code | Meaning | Typical Action |
|---:|---|---|
| **`0`** | **OK / Passed** | Everything is approved, valid, and drift-free—safe to proceed. |
| **`1`** | **Hard Error** | Missing `.agentic/config.yaml`, invalid YAML, circular roadmap dependency, failed test/lint check, or strict boundary violation. Fix before continuing. |
| **`2`** | **Soft Gate / Drift Warning** | Unapproved prerequisite, unchecked `- [ ]` open questions, upstream SHA-256 drift, or `warn`-mode Team boundary finding. Pause and review with the developer before continuing. |

## Core Source Modules Inside `src/agentic_tooling/` {#source-modules}

For developers who want to understand the actual Python codebase powering `atool` (verified directly against `src/agentic_tooling/`):

| Module | Responsibility |
|---|---|
| `cli.py` & `__init__.py` | Root Typer CLI app (`atool`), version string (`0.4.0`), exit code constants, and subcommand registration. |
| `paths.py` | `ProjectPaths` resolver with upward `.agentic/config.yaml` discovery from any nested subdirectory. |
| `config.py` | `.agentic/config.yaml` defaults, validation, dotted `get`/`set` type coercion, non-destructive upgrade migration, and Python/Node/Go/Rust command auto-detection. |
| `manifest.py` | SHA-256 tracking of `.agentic/core/` assets and safe `atool upgrade` updates (writing `.new` files instead of clobbering local edits). |
| `frontmatter.py` | YAML frontmatter read/write, SHA-256 payload hashing, Hard Ambiguity Gate, phase gate checks (`atool check`), and approval stamping (`atool approve`). |
| `roadmap.py` | `roadmap.yaml` schema & DAG cycle validation, collaborative Team Mode fields (`owner`, `priority`, `coordination`, `parallelizable`, `conflict_risks`), phase status rollups, sequential lock (with `FIX-*` hotfix bypass and Team Mode owner-isolated parallelism), role-filtered `get_team_next_work()`, `origin: baseline` support, and Team vs. Individual `ROADMAP.md` rendering. |
| `brief.py` | Zero-LLM `atool brief --json` context digest aggregating canonical docs, roadmap counts, next IDs, active batches, memory entries, and Team Mode summary. |
| `migrate.py` | Zero-LLM brownfield scanner (detecting languages, manifests, DB/ORM signals, UI frameworks, legacy docs, and legacy AI configs) plus idempotent SHA-256 snapshotting into `raw-requirements.md`. |
| `memory.py` | Structured Markdown CRUD for `.agentic/memory/{decisions,conventions,glossary,lessons-learned}.md`. |
| `git_utils.py` & `git_release.py` | Optional Git Workflow (`atool git`): preflight guard rails, local-only vs remote detection, `gitflow`/`github-flow` branching, Conventional Commit validation, SemVer bumps, manifest & `CHANGELOG.md` sync, conflict-safe merges, hotfix back-merges, and opt-in deployment prep. |
| `team.py`, `team_auth.py`, `team_boundaries.py`, `team_guards.py`, `team_board.py` | Optional v0.6.0 Team Mode (`atool team`): progressive presets (`lite`/`standard`/`strict`), `guidelines.md`, roster CRUD & conflict validation, deterministic role-based feature authorization (`team_auth.py` with fail-closed mutations & Lead authority), `docs/team/` boundary schemas, contract-first dependency unlocking, SHA-256 contract drift locks, boundary checks (`strict`/`warn`/`off`), `BOARD.md` generation, role-aware `my-work`, and `integration.md` gate. |
| `adapters/` | Multi-agent compilers (`generic`, `antigravity`, `claude`, `cursor`, `copilot`, `gemini`) plus dynamic rule injection (`design-preferences`, `git-workflow`, `team-workflow`) and orphan file pruning. |
| `commands/` | 12 Typer command modules (`init`, `migrate`, `sync`, `check`, `brief`, `config`, `roadmap`, `verify`, `memory`, `skill`, `git`, `team`) + shared Rich/JSON output helper `_output.py`. |
| `assets/` | Bundled `core/` assets (2 rules, 6 agent roles, 15 skills, 2 prompts, 16 templates) and `starters/` (initial memory, architecture, design references README, MCP template). |

## Next Steps {#next-steps}

Explore every single setting in `.agentic/config.yaml` in the [Configuration Reference](doc:configuration), or dive straight into [Development Workflows](doc:development-workflows).
