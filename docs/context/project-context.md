---
artifact: project-context
status: approved
version: 5
updated_at: '2026-12-17T07:12:36Z'
---

# Project Context — `agentic-tooling` (`atool`)

## 1. Vision & Purpose

`agentic-tooling` (CLI executable: **`atool`**) is a lightweight, extensible, Python-based Spec-Driven Development (SDD) scaffolding, multi-agent adapter sync, brownfield migration, and deterministic workflow CLI.

Its purpose is to eliminate the repetitive work of wiring up agent rules, slash-command skills, project contexts, memory files, approval gates, and structured development workflows across repositories. Developers initialize a greenfield repo (`atool init`) or onboard an existing repo (`atool migrate`), configure project-specific settings once in `.agentic/config.yaml`, and execute disciplined Day-1, Brownfield, and Day-2 workflows inside their preferred AI coding agent(s) with **zero LLM API keys** and **100% cross-platform Python helpers**.

## 2. Problem Statement & Proposed Solution

### Pain Points Solved
- **Repetitive multi-agent boilerplate:** Teams manually copy/paste and maintain divergent instruction files across Antigravity, Claude Code, Cursor, GitHub Copilot, and Gemini CLI.
- **Vague prompts leading to architectural drift:** Jumping straight from raw ideas or bug reports into coding causes hidden assumptions, broken conventions, and silent scope creep.
- **Fragile shell-script tooling:** Duplicated `.sh` / `.ps1` workflow scripts break across Windows, macOS, and Linux environments.
- **Brownfield onboarding friction:** Existing repositories already have source code, legacy PRDs/specs, and agent configs that cannot simply be overwritten.

### Proposed Solution
1. **Canonical Single Source of Truth (`.agentic/`):** Store tool-managed assets in `.agentic/core/` (SHA-256 tracked in `.agentic/manifest.json`) and user-owned overrides in `.agentic/custom/`.
2. **Multi-Agent Compiler (`atool sync`):** Merge `core` + `custom` (custom wins) and compile native skills, workflows, rules, prompts, and marker-wrapped root instructions (`<!-- ATOOL:BEGIN/END -->`) for all enabled agents simultaneously.
3. **Deterministic Python CLI Helpers (`atool`):** Perform state validation, SHA-256 drift detection, hard ambiguity-gate enforcement, roadmap DAG validation/rendering, repo migration scanning, and memory CRUD with zero LLM calls.
4. **Full Lifecycle Coverage:**
   - **Day-1 (0 → 1):** `atool init` → `/agentic-context` → `/agentic-grill` → `/agentic-db` & `/agentic-design` (both skippable) → `/agentic-roadmap` → `/agentic-spec` → `/agentic-plan` → `/agentic-implement` → `/agentic-verify`.
   - **Brownfield Onboarding:** `atool migrate` (deterministic repo scan + verbatim provenance snapshot) → `/agentic-migrate` (code-first reconciliation + `origin: baseline` roadmap) → `/agentic-grill` + explicit approval.
   - **Day-2 (1 → N):** `atool brief` + `/agentic-feature` & `/agentic-fix` (Sanitize & Draft Only → `/agentic-grill <ID>` → Hard CLI Approval Gate → `/agentic-implement` → `/agentic-verify`, including `BATCH-NNN` triage and hotfix sequential-lock bypass).

## 3. Target Users & Roles

- **Solo Developers & Indie Builders:** Want repeatable SDD structure and plug-and-play installation (`install.ps1`, `install.sh`, `uvx`) across personal greenfield and existing projects.
- **Engineering Teams Using Multiple AI IDEs/CLIs:** Need one canonical `.agentic/` source compiled consistently across Antigravity, Claude Code, Cursor, GitHub Copilot, and Gemini CLI without clobbering team-specific `CLAUDE.md` or `AGENTS.md` content, plus optional **Team Mode** for progressive team workflow governance, interactive role onboarding (`/agentic-assign-team`), enforced Lead Developer vs. Developer feature authorization, collaborative team-oriented roadmaps, architectural feature isolation, contract-first parallelism, and centralized integration tracking across multiple developers or squads.
- **AI Coding Agents (Secondary Consumers):** Consume deterministic `--json` outputs (`atool check`, `atool brief`, `atool migrate`, `atool verify`, `atool status`) and standardized YAML frontmatter to stay anchored to approved architecture and conventions.

## 4. Core Features & Business Rules

### Implemented Capabilities (Verified Baseline through `v0.3.0`)
1. **Initialization, Upgrade & Sync (`atool init`, `atool sync`, `atool upgrade`):**
   - Greenfield (`atool init <dir>`) and brownfield (`atool init --here`) setup with stack auto-detection (`pyproject.toml`, `package.json`, `go.mod`, `Cargo.toml`).
   - Safe SHA-256 manifest upgrades (`atool upgrade` / `atool sync --upgrade`): updates unmodified `.agentic/core/` files, removes obsolete unmodified core files, non-destructively migrates missing `.agentic/config.yaml` defaults, and never silently overwrites locally modified core files (writes `.new` diff or prompts).
   - Multi-agent adapter compilation for `antigravity` (`.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md`), `claude` (`CLAUDE.md`, `.claude/skills/*/SKILL.md`), `cursor` (`.cursor/rules/*.mdc`, `.cursor/commands/*.md`), `copilot` (`.github/copilot-instructions.md`, `.github/prompts/*.prompt.md`), `gemini` (`GEMINI.md`, `.gemini/commands/*.toml`), and always-on `generic` (`AGENTS.md`).
   - Strict Agent Skills compliance: lowercase kebab-case skill names (`/agentic-*`), unwrapped single-line YAML `description:`, Unix LF (`\n`) line endings across all compiled adapter files, and orphan adapter pruning.
2. **Deterministic Gates, Frontmatter & Drift Detection (`atool check`, `atool approve`, `atool status`):**
   - Standardized YAML frontmatter (`artifact`, `status`, `version`, `updated_at`, `upstream_hashes`) with SHA-256 body/payload hashing.
   - Exit code contract: `0` = OK, `1` = hard error, `2` = soft gate / drift warning.
   - Hard Ambiguity Gate: `atool approve spec|fix|batch <ID>` rejects approval if any unchecked `- [ ]` item remains under `## Open Questions & Ambiguities` (unless `--force`).
   - Smart drift detection skips terminal `IMPLEMENTED` and `SUPERSEDED` specs.
3. **Pluggable Phase 4a (Database) & Phase 4b (UI/UX Design):**
   - Both phases can be enabled or cleanly marked `not-applicable` (`--no-db`, `--no-design`).
   - Phase 4b supports 3 modes: built-in `/agentic-design`, repo-local skill import (`atool skill import <path> --set-design`), and external/global skill delegation (`workflow.design.preferred_skill` / `--design-skill`, dynamically compiling `design-preferences` rules into all adapters) plus custom reference assets in `docs/design/references/`.
4. **Living Development Roadmap (`atool roadmap ...`):**
   - Single source of truth in `docs/roadmap/roadmap.yaml` with DAG cycle validation, automatic phase status rollups, sequential single-active-spec locking (with hotfix `FIX-*` bypass and `--allow-parallel`), optional Git branch-per-spec (`spec/`, `feat/`, `fix/`), `sync-hashes`, and deterministic `docs/roadmap/ROADMAP.md` rendering.
   - Supports `origin: baseline` + `evidence:` lists for already-shipped brownfield capabilities while strictly enforcing `verification.md` gates for all new/Day-2 specs.
5. **Day-2 Sanitize-Grill-Gate Loop (`atool brief`, `/agentic-feature`, `/agentic-fix`, `/agentic-grill <ID>`):**
   - Zero-LLM `atool brief --json` manifest summarizing canonical docs, roadmap counts/next IDs, active `BATCH-NNN` briefs, memory entries, and drift findings.
   - Strict separation between Sanitize/Draft (zero coding) and Grill/Approve/Execute across Tier 1 (Fast-Track), Tier 2 (Full Plan), Tier 3 (`BATCH-NNN` epic/QA triage), and single/batch bug fixes.
6. **Brownfield Migration (`atool migrate`, `/agentic-migrate`):**
   - Zero-LLM `atool migrate` scans stack, manifests, commands, database/ORM signals, UI/CSS frameworks, legacy docs, and existing AI configs; supports `--scan-only` dry-run; initializes `.agentic/` non-destructively; and appends verbatim, deduplicated SHA-256 provenance snapshots via `--from <path>` into `docs/context/raw-requirements.md`.
   - `/agentic-migrate` reconciles legacy docs against the actual codebase (code-first ground truth), surfaces conflicts under `Open Questions & Ambiguities`, drafts aligned SDD docs + baseline `roadmap.yaml`, and requires explicit human approval.
7. **Optional Git Workflow & Release Management (`atool git` + `/agentic-git`):**
   - 100% opt-in (`workflow.git.enabled: false` default; enable via `--git-workflow` or `atool config set workflow.git.enabled true`).
   - Deterministic guard rails (`atool git status`, `preflight`) distinguishing `local-only` vs `remote-connected` repos, blocking dirty-tree switches, unborn-repo mutations, and missing-remote pushes.
   - Standardized branching (`atool git start`, `init-branches` with `gitflow` default & `github-flow` option), Conventional Commits (`atool git commit` with lightweight `lint`/`typecheck` checks), SemVer releases (`atool git version`, `merge`, `release`, `push` with manifest + `CHANGELOG.md` sync, conflict-safe `git merge --abort`, hotfix back-merge, and optional PR mode), opt-in deployment prep (`atool git deploy-prep`, never auto-deploying), and dynamic `git-workflow` adapter rules.
8. **Optional Multi-Developer & Team Development Mode (`workflow.mode: individual | team`, `atool team`, `/agentic-team` & `/agentic-assign-team`):**
   - 100% opt-in (`workflow.mode: individual` default keeps solo workflows zero-overhead; enable via `--mode team` / `--team` on `init`/`migrate` or `atool team mode team`) with progressive `workflow.team.preset` profiles (`lite` default for new teams / `standard` / `strict`) and optional `docs/team/guidelines.md`.
   - Hybrid low-conflict canonical storage under `docs/team/` (`roster.yaml`, `architecture-map.yaml`, `contracts/<id>.md`, isolated `features/<spec-id>.yaml`, optional `guidelines.md`) deterministically aggregated into `docs/team/BOARD.md` and `docs/roadmap/ROADMAP.md`.
   - Interactive `/agentic-assign-team` skill with required format-validated unique emails, `responsibilities`, `>= 1` Lead Developer enforcement, and Lead-gated roster mutations after initial bootstrap.
   - Deterministic zero-LLM role-based feature authorization separating codebase access from feature authorization: fail-closed identity on Team Mode mutations (`git config user.email` / `ATOOL_DEVELOPER`, with `--dev` restricted to read-only views), non-bypassable non-Lead blocks, Lead Developer authority over feature creation/assignments/approvals, and Developer execution scoped strictly to explicitly assigned specs.
   - Team-oriented roadmaps (`docs/roadmap/roadmap.yaml` planning metadata `owner`, `priority`, `coordination`/`parallelizable`, `conflict_risks` synced with isolated `docs/team/features/<spec-id>.yaml`) rendered into Lead + per-Developer views in `ROADMAP.md` with role-filtered actionable queues in `atool roadmap next`, `atool team my-work`, and `atool brief --json`.
   - Architectural feature boundaries, shared component & DB schema/migration ownership governance, SHA-256 contract drift locks, configurable boundary enforcement (`strict | warn | off`), contract-first parallel spec execution across distinct developers, extended integration lifecycle (`PENDING INTEGRATION`, `INTEGRATION COMPLETED` gated on `specs/<id>/integration.md`), unified `/agentic-team` skill, and dynamic `team-workflow` adapter rule auto-pruned in Individual Mode.
9. **Verification, Memory & Custom Skills (`atool verify`, `atool memory`, `atool skill`):**
   - `atool verify` executes configured `test`, `lint`, `typecheck`, and `build` commands with structured pass/fail output.
   - Git-tracked Markdown memory under `.agentic/memory/{decisions,conventions,glossary,lessons-learned}.md`.
   - Custom skill scaffolding (`atool skill new`), importing (`atool skill import`), and listing (`atool skill list`).
10. **Plug-and-Play Distribution (`install.ps1`, `install.sh`, `uvx`):**
   - One-line Windows PowerShell installer (auto-configures current session `$env:PATH`, Windows User `PATH`, and PowerShell 5.1/7 `$PROFILE`) and POSIX `install.sh` installer.
11. **Official Bilingual Documentation Website (`website/`, React + Vite + TypeScript + Tailwind CSS v4, deployed to Vercel):**
   - Standalone companion web application isolated under `website/` (excluded from Python wheel/sdist builds) providing beginner-friendly, source-verified English and Filipino (Tagalog) documentation, locale-prefixed routing (`/en/*`, `/fil/*`), client-side search, Mermaid/SVG diagrams, Light/Dark theme, and Vercel SPA configuration.

### Non-Negotiable Business Rules
- **Zero LLM API calls inside `atool`:** All AI reasoning runs inside the developer's AI coding agent; `atool` remains 100% deterministic.
- **No silent overwrites of user-owned content:** Never overwrite `.agentic/custom/`, `.agentic/config.yaml`, `.agentic/memory/`, `docs/`, `specs/`, or prose outside `<!-- ATOOL:BEGIN/END -->` markers.
- **Explicit human approval gates:** Never auto-approve `project-context`, `database`, `design`, `roadmap`, `spec`, `fix`, `batch`, or mark non-baseline specs `IMPLEMENTED` without verification + developer sign-off.
- **Clean wheel distribution:** Only `src/agentic_tooling` is packaged into the Python wheel; self-dogfooded `.agentic/` and adapter files in this repo must never leak into installed packages.

## 5. Technology Stack & Architectural Constraints

- **Language:** Python **3.11+** (tested on Python 3.13 locally; supports 3.11–3.13+).
- **Core Runtime Dependencies (minimal):** `typer>=0.12.0`, `rich>=13.7.0`, `pyyaml>=6.0.1`.
- **Build & Packaging:** `pyproject.toml` with `hatchling>=1.25.0`, console script `atool = "agentic_tooling.cli:app"`.
- **Dev Tooling:** `pytest>=8.0.0`, `ruff>=0.6.0`, `uv` for local sync/env management.
- **Database & UI Status:** The packaged Python CLI (`src/agentic_tooling`) remains **database-free** (`workflow.database.enabled: false`) and **UI-free** (`workflow.design.enabled: false`). The companion official documentation website lives cleanly isolated under `website/` (React + Vite + TypeScript + Tailwind CSS v4, `npm`, Vercel SPA) and never enters the Python wheel or sdist.
- **Cross-Platform Constraint:** Pure Python standard library + minimal dependencies across Windows (including PowerShell 5.1), macOS, and Linux; all generated Markdown/YAML/TOML/adapter outputs must use Unix LF (`\n`) line endings.

## 6. External Integrations & Interfaces

- **CLI Surface (`atool`):** Interactive Rich terminal UI by default + machine-readable `--json` flag on read/check/mutation commands.
- **AI Coding Agent Filesystem Contracts:**
  - Google Antigravity (`.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md`)
  - Claude Code (`CLAUDE.md`, `.claude/skills/*/SKILL.md`)
  - Cursor (`.cursor/rules/*.mdc`, `.cursor/commands/*.md`)
  - GitHub Copilot (`.github/copilot-instructions.md`, `.github/prompts/*.prompt.md`)
  - Gemini CLI (`GEMINI.md`, `.gemini/commands/*.toml`)
  - Agent-Neutral (`AGENTS.md`)
- **Optional Git CLI Integration:** Invokes `git` via subprocess only for optional `git init` and opt-in `branch_per_spec`; every `atool` workflow remains fully functional without Git.
- **GitHub Raw Installers:** `install.ps1` and `install.sh` install from `https://github.com/Keith-Poncardas/agentic-tooling.git`.

## 7. Non-Functional Requirements

- **Determinism & Idempotency:** Repeated runs of `atool sync`, `atool roadmap render`, and `atool migrate --from <same-file>` must produce identical outputs with zero duplicate markers or duplicate snapshots.
- **Safety & Atomicity:** Upgrades and brownfield migrations must never destroy user edits or original legacy documents.
- **Performance:** `atool scan`/`migrate`, `atool brief`, `atool check`, and `atool sync` should complete in sub-second time on typical repositories by skipping heavy vendor/build directories (`.git`, `node_modules`, `.venv`, `dist`, `build`, etc.).
- **Testability:** Full automated `pytest` suite running in isolated `tmp_path` directories with zero network dependencies, plus `ruff check src tests` zero-warning cleanliness.

## 8. Open Questions & Ambiguities

> Surfaced during `v0.3.0` brownfield migration reconciling legacy `context/project.md` (original v0.1 spec) against the verified v0.3.0 codebase. Resolve via `/agentic-grill` before approving `project-context`.

- [ ] **Legacy `context/project.md` drift:** Original `context/project.md` still references `/agentic.<action>` (dot syntax, line 56), omits Phase 4b (`/agentic-design`), omits Day-2 (`atool brief`, `/agentic-feature`, `/agentic-fix`, `BATCH-NNN`), omits `.agents/workflows/*.md`, and omits `atool migrate` / `/agentic-migrate`. Confirm whether keeping `context/project.md` solely as a frozen historical archive (with its top pointer notice) is the desired long-term convention.
- [ ] **PyPI & Release Automation (`v0.4.0+`):** Should `agentic-tooling` publish official releases to PyPI (via GitHub Actions trusted publishing) in addition to GitHub-URL installation (`install.ps1` / `install.sh` / `uv tool install git+...`)?
- [ ] **Additional Agent Adapters (`v0.4.0+`):** Beyond the 5 built-in adapters (`antigravity`, `claude`, `cursor`, `copilot`, `gemini`), should future releases add first-class adapters for Windsurf, Cline, Codex CLI, or OpenCode—or keep them served via `AGENTS.md`?
- [ ] **Legacy Rules Auto-Import (`v0.4.0+`):** `atool migrate` currently reports legacy rule files (`.cursorrules`, `.windsurfrules`, `.clinerules`) for manual review/import into `.agentic/custom/rules/`. Should a future spec add an opt-in `atool migrate --import-rules` helper to convert them automatically?
