# Changelog

All notable changes to `agentic-tooling` (`atool`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [v0.6.0] - 2026-12-17

### Features
- **team:** add Team-Based Agentic Workflow, role governance, /agentic-assign-team, and collaborative roadmaps (`1b15eb9`)

### Other Changes
- merge: integrate develop into main (`23f5d86`)
- merge: integrate main into develop (`5116af1`)

## [v0.5.0] - 2026-12-15

### Features
- **docs:** add official bilingual (EN/FIL) documentation website and redesign README (`af7e86b`)

## [v0.4.0] - 2026-12-15

### Features
- **Optional Multi-Developer & Team Development Mode (`atool team` + `/agentic-team`, `FEAT-006`–`FEAT-010`):**
  - **Development Modes & Team Roster (`FEAT-006`):** Added `workflow.mode: individual | team` (default `individual` with zero extra files/rules) and `workflow.team.*` config; interactive `--mode` / `--team` flags on `atool init` and `atool migrate`; `atool team status|init|mode|whoami|member add|list|remove` with Git-tracked `docs/team/roster.yaml` (`lead`, `developer`, `shared-owner`, optional `team` squad).
  - **Architectural Boundaries & Shared Contracts (`FEAT-007`):** Added `docs/team/architecture-map.yaml`, versioned `docs/team/contracts/<id>.md`, and merge-conflict-safe isolated `docs/team/features/<spec-id>.yaml` via `atool team contract new|list`, `atool team assign|unassign`, and `atool team validate` enforcing disjoint file/directory globs, shared primitive ownership, DB schema/migration boundaries, and contract integrity.
  - **Cross-Feature Dependency Analysis, Drift Locks & Boundary Guards (`FEAT-008`):** Added `atool approve architecture-map` and `atool approve contract <id>` with Hard Ambiguity Gate & SHA-256 contract drift detection in `atool check`; added `atool team deps <spec>` (contract-first parallel unlocking + `foundation_spec` locking) and `atool team check <spec>` (`strict | warn | off` enforcement across owned paths, read-only shared resources, DB migrations, and contract drift); enabled owner-isolated parallel `IN PROGRESS` specs in `atool roadmap start`.
  - **Centralized Coordination Board, Integration Gate & Developer Views (`FEAT-009`):** Added `PENDING INTEGRATION` and `INTEGRATION COMPLETED` roadmap statuses (auto-routing verified connected specs in Team Mode), `atool team board` (rendering `docs/team/BOARD.md`), `atool team my-work` (personal queue, usable shared components, and blockers), `atool team integrate <spec>` (enforcing `specs/<id>/integration.md`, `atool verify`, zero drift, and upstream completion), and Team Mode digest in `atool brief --json`.
  - **Dynamic Adapter Rules, `/agentic-team` Skill & Operating Guide (`FEAT-010`):** Added dynamic `team-workflow` rule compilation across all 6 adapters in Team Mode (auto-pruned in Individual Mode), bundled `/agentic-team` (`phase: 8`) core skill + conditional Team Mode hooks in core SDD skills, full Team Mode Operating Guide in `README.md`, and synchronized reference docs.

### Other Changes
- **readme:** add optional Git workflow operating guide (`FIX-001`, `7aa0be9`)
- merge: integrate `fix/readme-git-workflow-guide` into `develop` (`5cbea25`)

## [v0.3.0] - 2026-12-04

### Features
- **Brownfield Project Migration (`atool migrate` + `/agentic-migrate`):**
  - Added deterministic zero-LLM repository scanner (`src/agentic_tooling/migrate.py`) detecting languages, manifests, test/lint/build commands, database/ORM signals, UI/CSS frameworks, legacy docs, and existing AI agent configs (`.cursorrules`, `CLAUDE.md`, `AGENTS.md`, etc.).
  - Added `--scan-only` dry-run mode and idempotent verbatim `--from <path>` SHA-256 provenance snapshots into `docs/context/raw-requirements.md`.
  - Added `origin: baseline` and `evidence:` roadmap support (`[BASELINE]` badge in `ROADMAP.md`) so migrated repositories faithfully record already-shipped capabilities without fake retroactive `verification.md` folders.
  - Added `/agentic-migrate` core skill for code-first brownfield reconciliation with explicit human approval gates.
- **Optional Git Workflow & Release Management (`atool git` + `/agentic-git`, `FEAT-001`–`FEAT-005`):**
  - **Repository Guard Rails & Preflight (`atool git status`, `atool git preflight`):** Opt-in via `workflow.git.enabled: true` (`--git-workflow` on `init`/`migrate`); detects missing Git, non-Git dirs, unborn 0-commit repos, dirty working trees, detached `HEAD`, production-branch protection, and `local-only` vs `remote-connected` (`origin`) workflows.
  - **Automated Branching (`atool git start`, `atool git init-branches`):** Standardized `feature/`, `fix/`, `refactor/`, and `hotfix/` branches with `gitflow` (`main` + `develop` auto-bootstrap) and configurable `github-flow`, preserving custom saved `feat/` prefixes.
  - **Standardized Conventional Commits (`atool git commit`):** Validates `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf` (+ scopes & breaking markers), provides `--auto` diff heuristic and interactive TTY builder, runs lightweight `lint`/`typecheck` checks, and blocks unguarded commits directly on production.
  - **SemVer Versioning, Safe Merge, Hotfix & Release (`atool git version`, `merge`, `release`, `push`):** Calculates `MAJOR.MINOR.PATCH` + pre-release bumps (`develop` pre-releases vs `main` prod releases), auto-syncs manifests (`pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION`, `src/*/__init__.py`) + `CHANGELOG.md`, enforces full `atool verify` + `--confirm-prod` gates, aborts merge conflicts cleanly (`git merge --abort`) with zero data loss, back-merges `hotfix/*` into `develop`, supports optional PR mode (`gh pr create`), and guards remote pushes.
  - **Opt-In Deployment Prep & Dynamic Agent Rules (`atool git deploy-prep`, `/agentic-git`):** Never auto-deploys unless `--deploy` (and `--confirm-prod` for prod) is explicitly passed and `commands.deploy_dev` / `commands.deploy_prod` is configured; dynamically compiles `git-workflow` rules across all 6 adapters when enabled and prunes them when disabled.
- **Self-Dogfooded SDD Workspace:** Migrated `agentic-tooling` itself using `atool migrate --from context/project.md`, establishing canonical `.agentic/`, `docs/context/`, `docs/architecture/`, `docs/roadmap/`, `docs/changes/`, and `specs/` artifacts.

## [v0.2.0] - 2026-12-04

### Features
- Added Day-2 **Sanitize → Grill → Hard Gate → Execute** workflow (`atool brief`, `/agentic-feature`, `/agentic-fix`, universal `/agentic-grill <ID>`, and `BATCH-NNN` triage briefs).
- Added hard CLI ambiguity lock in `atool approve spec|fix|batch` (rejecting unchecked `- [ ]` items under `## Open Questions & Ambiguities`).
- Added `atool roadmap add|sync-hashes`, hotfix sequential-lock bypass (`FIX-*`), smart drift skipping for `IMPLEMENTED`/`SUPERSEDED` specs, and `atool sync --upgrade` with non-destructive config migration.

## [v0.1.0] - 2026-12-01

### Features
- Initial release of `agentic-tooling` (`atool`) with 6-phase SDD scaffolding (`atool init`, `sync`, `upgrade`, `status`, `check`, `approve`, `config`, `roadmap`, `verify`, `memory`, `skill`).
- Compiled adapters for Antigravity (`.agents/skills/` + `.agents/workflows/` + `.agents/rules/` with LF endings), Claude Code, Cursor, GitHub Copilot, Gemini CLI, and agent-neutral `AGENTS.md`.
- Added pluggable Phase 4b UI/UX Design workflow (`/agentic-design`, `atool skill import --set-design`, `--design-skill`, `docs/design/references/`), kebab-case `/agentic-*` skill compliance, and plug-and-play `install.ps1` / `install.sh` installers.
