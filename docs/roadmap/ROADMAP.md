<!-- Generated from docs/roadmap/roadmap.yaml by 'atool roadmap render'. Do not hand-edit statuses. -->

# Development Roadmap

- **Roadmap Status:** `approved` (v2)
- **Progress:** 30/32 specifications implemented (94%)

| Status | Count |
|---|---:|
| IMPLEMENTED | 30 |
| IN PROGRESS | 0 |
| PLANNED | 2 |
| BLOCKED | 0 |
| SUPERSEDED | 0 |

## Overview

```text
PHASE-1 — Core SDD Scaffolding & Multi-Agent Adapters (v0.1.0 Baseline)  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] B1-S1 — Core CLI Scaffolding, Config & Safe Manifest Upgrades
    [IMPLEMENTED] B1-S2 — Multi-Agent Adapter Sync & Managed Marker Blocks
    [IMPLEMENTED] B1-S3 — Frontmatter Drift Detection, Roadmap Engine, Verify & Memory

PHASE-2 — Design Workflow, IDE Compliance & Plug-and-Play Installers (v0.1.x Baseline)  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] B2-S1 — Phase 4b Design Architecture & Pluggable Design Skills
    [IMPLEMENTED] B2-S2 — Kebab-Case Skill Standard, Antigravity IDE Workflows & Plug-and-Play Installers

PHASE-3 — Day-2 Sanitize-Grill-Gate & Upgrade Sync (v0.2.0 Baseline)  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] B3-S1 — Day-2 `atool brief`, `/agentic-feature`, `/agentic-fix` & Hard Ambiguity Gate

PHASE-4 — Brownfield Project Migration & Self-Dogfooding (v0.3.0 Baseline)  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] B4-S1 — Deterministic `atool migrate` Scanner, `/agentic-migrate` Skill & Baseline Roadmaps

PHASE-5 — Ecosystem Distribution & Extended Migration Ergonomics (v0.4.0+ Planned)  [STATUS: PLANNED]
    [PLANNED    ] P5-S1 — Opt-In Legacy AI Rules Importer (`atool migrate --import-rules`)
    [PLANNED    ] P5-S2 — Automated GitHub Actions CI & PyPI Release Workflow

GIT-WORKFLOW — Optional Git Workflow & Release Management  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] FEAT-001 — Opt-In Git Workflow Config, Repository Guard Rails & Preflight
    [IMPLEMENTED] FEAT-002 — Automated Branch Management & Production Branch Protection
    [IMPLEMENTED] FEAT-003 — Standardized Conventional Commits & Pre-Commit Validation
    [IMPLEMENTED] FEAT-004 — SemVer Versioning, Safe Merge Engine, Hotfix & Release Management
    [IMPLEMENTED] FEAT-005 — Deployment Prep, Dynamic Agent Rules & /agentic-git Skill Integration

FIXES — Bug Fixes & Maintenance  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] FIX-001 — Add Optional Git Workflow Operating Guide to README.md
    [IMPLEMENTED] FIX-002 — Redesign README.md into a Polished Executive Docs Summary & Hub

TEAM-MODE — Optional Multi-Developer & Team Development Mode  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] FEAT-006 — Development Modes Config, Team Roster & Opt-In Mode Switching
    [IMPLEMENTED] FEAT-007 — Architectural Feature Boundaries, Ownership & Shared Contracts Registry
    [IMPLEMENTED] FEAT-008 — Cross-Feature Dependency Analysis, Contract Drift Locks & Boundary Conflict Guards
    [IMPLEMENTED] FEAT-009 — Centralized Team Coordination Board, Extended Integration Lifecycle & Developer Views
    [IMPLEMENTED] FEAT-010 — Dynamic Team Adapter Rules, /agentic-team Skill, SDD Skill Hooks & README Operating Guide

DOCS-SITE — Official Bilingual Documentation Website (EN / FIL)  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] FEAT-011 — Documentation Website Foundation, Bilingual Routing & Layout Shell
    [IMPLEMENTED] FEAT-012 — Client-Side Bilingual Search Engine & Maintainable Content Architecture
    [IMPLEMENTED] FEAT-013 — Beginner-Friendly Onboarding, Architecture & Configuration Docs (EN + FIL)
    [IMPLEMENTED] FEAT-014 — Feature-by-Feature Guides & v0.4.0 Individual vs Team Mode Deep-Dive (EN + FIL)
    [IMPLEMENTED] FEAT-015 — Complete CLI & Skills Reference, Troubleshooting, FAQ & Changelog (EN + FIL)
    [IMPLEMENTED] FEAT-016 — Vercel Production Config, Deployment Guide, README Integration & E2E Quality Verification

TEAM-GOVERNANCE — Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap  [STATUS: IMPLEMENTED]
    [IMPLEMENTED] FEAT-017 — Team Workflow Presets, Governance Policy Config & Dynamic Enforcement Rules
    [IMPLEMENTED] FEAT-018 — Interactive /agentic-assign-team Skill & Strict Roster Conflict Validation
    [IMPLEMENTED] FEAT-019 — Deterministic Role-Based Feature Authorization & Lead Authority Guards (CLI + SDD Skills)
    [IMPLEMENTED] FEAT-020 — Team-Oriented Roadmap Engine, Collaborative Metadata & Role-Filtered Actionable Views
    [IMPLEMENTED] FEAT-021 — Multi-Developer E2E Verification, README Operating Guide & Bilingual Docs Sync

```

## Phase Details

### PHASE-1 — Core SDD Scaffolding & Multi-Agent Adapters (v0.1.0 Baseline) (`IMPLEMENTED`)
**Milestone:** Universal zero-LLM SDD CLI foundation with 6-phase workflow and 6 agent adapters

#### `[IMPLEMENTED]` `[BASELINE]` B1-S1: Core CLI Scaffolding, Config & Safe Manifest Upgrades
- **Objective:** Deliver `atool init`, `atool upgrade`, `.agentic/config.yaml` schema/stack detection, and SHA-256 manifest tracking.
- **Depends on:** None
- **Evidence:** `src/agentic_tooling/cli.py`, `src/agentic_tooling/config.py`, `src/agentic_tooling/manifest.py`, `src/agentic_tooling/commands/init_cmd.py`, `src/agentic_tooling/commands/sync_cmd.py`, `tests/test_init_and_upgrade.py`
- **Completed at:** `2026-12-01T08:00:00Z`
- **Acceptance Criteria:**
  - [x] Greenfield and brownfield `atool init` scaffold `.agentic/`, `docs/`, and `specs/` safely
  - [x] `atool upgrade` updates unmodified core files without overwriting user customizations

#### `[IMPLEMENTED]` `[BASELINE]` B1-S2: Multi-Agent Adapter Sync & Managed Marker Blocks
- **Objective:** Compile `.agentic/core/` + `.agentic/custom/` into Antigravity, Claude, Cursor, Copilot, Gemini, and AGENTS.md with orphan pruning.
- **Depends on:** B1-S1
- **Evidence:** `src/agentic_tooling/adapters/base.py`, `src/agentic_tooling/adapters/antigravity.py`, `src/agentic_tooling/adapters/claude.py`, `src/agentic_tooling/adapters/cursor.py`, `src/agentic_tooling/adapters/copilot.py`, `src/agentic_tooling/adapters/gemini.py`, `src/agentic_tooling/adapters/generic.py`, `tests/test_adapters_sync.py`
- **Completed at:** `2026-12-01T08:00:00Z`
- **Acceptance Criteria:**
  - [x] All 6 adapters compile valid native configs and preserve existing prose outside `ATOOL:BEGIN/END` markers
  - [x] Custom overrides win over core assets and disabled adapter files are pruned cleanly

#### `[IMPLEMENTED]` `[BASELINE]` B1-S3: Frontmatter Drift Detection, Roadmap Engine, Verify & Memory
- **Objective:** Implement YAML frontmatter hashing, approval gates, DAG roadmap lifecycle, `atool verify`, and Git-tracked memory CRUD.
- **Depends on:** B1-S1
- **Evidence:** `src/agentic_tooling/frontmatter.py`, `src/agentic_tooling/roadmap.py`, `src/agentic_tooling/memory.py`, `src/agentic_tooling/commands/check_cmd.py`, `src/agentic_tooling/commands/roadmap_cmd.py`, `src/agentic_tooling/commands/verify_cmd.py`, `src/agentic_tooling/commands/memory_cmd.py`, `tests/test_frontmatter_drift.py`, `tests/test_roadmap_lifecycle.py`, `tests/test_verify_and_memory.py`, `tests/test_cli_e2e.py`
- **Completed at:** `2026-12-01T08:00:00Z`
- **Acceptance Criteria:**
  - [x] `atool check` and `atool approve` detect unapproved gates and SHA-256 upstream drift
  - [x] `atool roadmap` enforces DAG acyclicity, sequential locking, phase rollups, and verification gates

### PHASE-2 — Design Workflow, IDE Compliance & Plug-and-Play Installers (v0.1.x Baseline) (`IMPLEMENTED`)
**Milestone:** Pluggable UI/UX design skills, Agent Skills kebab-case/LF compliance, Antigravity IDE workflows, and 1-line installers

#### `[IMPLEMENTED]` `[BASELINE]` B2-S1: Phase 4b Design Architecture & Pluggable Design Skills
- **Objective:** Add `/agentic-design`, `docs/design/references/`, `--no-design`, `--design-skill`, `atool skill import --set-design`, and dynamic `design-preferences` rules.
- **Depends on:** B1-S2, B1-S3
- **Evidence:** `src/agentic_tooling/assets/core/skills/agentic-design/SKILL.md`, `src/agentic_tooling/commands/skill_cmd.py`, `tests/test_design_skills.py`
- **Completed at:** `2026-12-01T10:00:00Z`
- **Acceptance Criteria:**
  - [x] Supports built-in, imported, and external/global design skills plus `--no-design` skip
  - [x] Dynamic `design-preferences` rule propagates to all enabled adapters and prunes when cleared

#### `[IMPLEMENTED]` `[BASELINE]` B2-S2: Kebab-Case Skill Standard, Antigravity IDE Workflows & Plug-and-Play Installers
- **Objective:** Standardize kebab-case `/agentic-*` names, emit `.agents/workflows/*.md` with Unix LF line endings, and provide 1-line `install.ps1`/`install.sh` scripts.
- **Depends on:** B1-S2
- **Evidence:** `install.ps1`, `install.sh`, `src/agentic_tooling/adapters/antigravity.py`, `tests/test_adapters_sync.py`, `tests/test_init_and_upgrade.py`
- **Completed at:** `2026-12-01T12:30:00Z`
- **Acceptance Criteria:**
  - [x] All built-in skills compile to lowercase kebab-case with single-line descriptions and LF line endings
  - [x] Antigravity adapter emits both `.agents/skills/*/SKILL.md` and `.agents/workflows/*.md`

### PHASE-3 — Day-2 Sanitize-Grill-Gate & Upgrade Sync (v0.2.0 Baseline) (`IMPLEMENTED`)
**Milestone:** Zero-ambiguity Day-2 feature/bug-fix loop, batch triage, hotfix bypass, and seamless `atool upgrade` config migration

#### `[IMPLEMENTED]` `[BASELINE]` B3-S1: Day-2 `atool brief`, `/agentic-feature`, `/agentic-fix` & Hard Ambiguity Gate
- **Objective:** Introduce zero-LLM `atool brief`, Sanitize-Grill-Gate Day-2 skills, `BATCH-NNN` triage, hotfix lock bypass, `roadmap add|sync-hashes`, and `sync --upgrade`.
- **Depends on:** B1-S3, B2-S2
- **Evidence:** `src/agentic_tooling/brief.py`, `src/agentic_tooling/commands/brief_cmd.py`, `src/agentic_tooling/assets/core/skills/agentic-feature/SKILL.md`, `src/agentic_tooling/assets/core/skills/agentic-fix/SKILL.md`, `src/agentic_tooling/assets/core/skills/agentic-grill/SKILL.md`, `tests/test_day2_changes.py`
- **Completed at:** `2026-12-04T00:53:20Z`
- **Acceptance Criteria:**
  - [x] `atool approve spec|fix|batch` deterministically blocks approval while `- [ ]` open questions remain
  - [x] `atool brief --json` and `atool roadmap add|sync-hashes` support single and batch Day-2 workflows

### PHASE-4 — Brownfield Project Migration & Self-Dogfooding (v0.3.0 Baseline) (`IMPLEMENTED`)
**Milestone:** First-class existing-project migration CLI + skill, baseline roadmap support, and self-dogfooded SDD workspace in agentic-tooling

#### `[IMPLEMENTED]` `[BASELINE]` B4-S1: Deterministic `atool migrate` Scanner, `/agentic-migrate` Skill & Baseline Roadmaps
- **Objective:** Add zero-LLM brownfield scanning, idempotent legacy context snapshotting, `origin: baseline` roadmap support, `/agentic-migrate`, and dogfood on `agentic-tooling`.
- **Depends on:** B3-S1
- **Evidence:** `src/agentic_tooling/migrate.py`, `src/agentic_tooling/commands/migrate_cmd.py`, `src/agentic_tooling/assets/core/skills/agentic-migrate/SKILL.md`, `src/agentic_tooling/roadmap.py`, `tests/test_migrate.py`, `docs/context/project-context.md`, `docs/roadmap/roadmap.yaml`
- **Completed at:** `2026-12-04T10:15:00Z`
- **Acceptance Criteria:**
  - [x] `atool migrate --scan-only` inspects stack/DB/UI/legacy docs/AI configs without mutating disk
  - [x] `atool migrate --from` snapshots legacy context idempotently and initializes `.agentic/` non-destructively
  - [x] `roadmap.yaml` validates and renders `origin: baseline` specs with `[BASELINE]` badge and `evidence` paths

### PHASE-5 — Ecosystem Distribution & Extended Migration Ergonomics (v0.4.0+ Planned) (`PLANNED`)
**Milestone:** Streamlined distribution, CI/PyPI publishing, and deeper brownfield rule import helpers

#### `[PLANNED]` P5-S1: Opt-In Legacy AI Rules Importer (`atool migrate --import-rules`)
- **Objective:** Convert detected `.cursorrules`, `.windsurfrules`, and `.clinerules` into structured `.agentic/custom/rules/*.md` files with frontmatter and sync across agents.
- **Depends on:** B4-S1
- **Acceptance Criteria:**
  - [ ] Opt-in `--import-rules` converts legacy rule files non-destructively into `.agentic/custom/rules/`
  - [ ] Original legacy rule files remain untouched and imported rules compile cleanly via `atool sync`

#### `[PLANNED]` P5-S2: Automated GitHub Actions CI & PyPI Release Workflow
- **Objective:** Add cross-platform GitHub Actions CI (Windows, macOS, Linux; Python 3.11–3.13) running ruff, pytest, wheel verification, and tagged release publishing.
- **Depends on:** B4-S1
- **Acceptance Criteria:**
  - [ ] CI matrix passes ruff, pytest, and hatchling wheel build across Linux, macOS, and Windows
  - [ ] Wheel verification test asserts zero `.agentic/` or adapter files leak into built distributions

### GIT-WORKFLOW — Optional Git Workflow & Release Management (`IMPLEMENTED`)
**Milestone:** Opt-in end-to-end Git guard rails, branching, Conventional Commits, SemVer releases, and deployment prep

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-001: Opt-In Git Workflow Config, Repository Guard Rails & Preflight
- **Objective:** Extend workflow.git config schema (opt-in enabled: false, gitflow/github-flow, prefixes, remote, versioning, deploy hooks) and deliver deterministic repository guard rails via atool git status and atool git preflight.
- **Depends on:** None
- **Completed at:** `2026-12-04T11:02:08Z`
- **Acceptance Criteria:**
  - [x] workflow.git.enabled defaults to false and migrates non-destructively via atool upgrade
  - [x] Preflight detects missing Git binary, non-Git dir, unborn/empty commit history, dirty working tree, current branch, and local-only vs configured remote (origin)
  - [x] Local-only repos work cleanly without remotes while remote operations fail fast with actionable error messages when origin is absent

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-002: Automated Branch Management & Production Branch Protection
- **Objective:** Implement atool git start to create/switch feature/, fix/, refactor/, and hotfix/ branches from the proper base branch (develop vs main) while blocking dirty-tree switches and direct work on production.
- **Depends on:** FEAT-001
- **Completed at:** `2026-12-04T11:15:36Z`
- **Acceptance Criteria:**
  - [x] feature/, fix/, and refactor/ branches root from develop (gitflow) or main (github-flow); hotfix/ always roots from main
  - [x] Refuses branch creation/switching when working tree has uncommitted changes and prevents direct feature/fix work on production branch
  - [x] Preserves backward compatibility with existing workflow.git.feature_branch_prefix (e.g., feat/) and atool roadmap start

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-003: Standardized Conventional Commits & Pre-Commit Validation
- **Objective:** Implement atool git commit with Conventional Commit validation/formatting (feat, fix, refactor, docs, test, chore, perf), two-tier lightweight pre-commit checks, production-branch protection, and local-only safety.
- **Depends on:** FEAT-001, FEAT-002
- **Completed at:** `2026-12-04T11:28:59Z`
- **Acceptance Criteria:**
  - [x] Validates Conventional Commit header/scope/breaking format and supports interactive builder or deterministic diff-summary fallback
  - [x] Blocks unguarded commits directly on protected production branch and runs configured lint/typecheck checks (with --no-verify allowed only on non-prod branches)
  - [x] Commits cleanly in local-only repos without requiring any remote

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-004: SemVer Versioning, Safe Merge Engine, Hotfix & Release Management
- **Objective:** Implement atool git version, atool git merge, and atool git release for SemVer calculation, multi-ecosystem manifest & CHANGELOG.md syncing, v-prefixed release/pre-release tags, strict verify-gated merges, safe conflict handling, optional PR mode, and guarded remote pushes.
- **Depends on:** FEAT-002, FEAT-003
- **Completed at:** `2026-12-04T11:41:39Z`
- **Acceptance Criteria:**
  - [x] Calculates SemVer MAJOR.MINOR.PATCH and pre-release bumps from Conventional Commits, syncs detected version files + CHANGELOG.md, and tags pre-releases on develop vs production releases on main
  - [x] Enforces full atool verify before merges/releases with zero bypass on production, aborts merge conflicts safely without discarding work, and back-merges hotfixes into develop
  - [x] Supports local --no-ff merges + guarded --push (blocking if remote missing) plus optional merge_mode: pr via gh CLI

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-005: Deployment Prep, Dynamic Agent Rules & /agentic-git Skill Integration
- **Objective:** Implement atool git deploy-prep (explicit --deploy opt-in only), dynamic git-workflow adapter rule compilation/pruning across all 6 agents when enabled, the /agentic-git core skill, and end-to-end documentation & tests.
- **Depends on:** FEAT-001, FEAT-002, FEAT-003, FEAT-004
- **Completed at:** `2026-12-04T11:58:55Z`
- **Acceptance Criteria:**
  - [x] atool git release never auto-deploys by default; deployment runs only when --deploy is passed and commands.deploy_dev/deploy_prod is configured
  - [x] atool sync compiles dynamic git-workflow rules across all 6 adapters when workflow.git.enabled is true and prunes them cleanly when false
  - [x] /agentic-git core skill compiles across all adapters (including Antigravity workflows) and orchestrates AI commit authoring with atool git CLI

### FIXES — Bug Fixes & Maintenance (`IMPLEMENTED`)
**Milestone:** Verified bug fixes and regression safeguards.

#### `[IMPLEMENTED]` `[FIX]` FIX-001: Add Optional Git Workflow Operating Guide to README.md
- **Objective:** README.md lacks step-by-step operating instructions for the Optional Git Workflow -> add a dedicated operating guide covering opt-in setup, /agentic-git usage, atool git command cheat sheet, local-only vs remote guard rails, and gitflow vs github-flow
- **Depends on:** None
- **Completed at:** `2026-12-04T14:58:19Z`

#### `[IMPLEMENTED]` `[FIX]` FIX-002: Redesign README.md into a Polished Executive Docs Summary & Hub
- **Objective:** README.md looks generic and buries install/docs beneath sprawling inline manuals -> redesign into a scannable flagship GitHub README with hero branding, badges, concise executive summaries of all v0.4.0 capabilities, collapsible cheat sheets, and prominent bilingual docs hub links
- **Depends on:** None
- **Completed at:** `2026-12-15T16:31:23Z`

### TEAM-MODE — Optional Multi-Developer & Team Development Mode (`IMPLEMENTED`)
**Milestone:** Opt-in Individual vs Team modes with architectural feature isolation, contract/dependency governance, integration tracking, and multi-agent team workflows

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-006: Development Modes Config, Team Roster & Opt-In Mode Switching
- **Objective:** Introduce workflow.mode (individual|team, default individual) and workflow.team.* config with non-destructive upgrade migration, init/migrate mode selection, Git-tracked docs/team/roster.yaml, developer identity resolution, and atool team init/status/mode/member commands while keeping Individual Mode zero-overhead.
- **Depends on:** None
- **Completed at:** `2026-12-15T12:44:11Z`
- **Acceptance Criteria:**
  - [x] workflow.mode defaults to individual and migrates non-destructively via atool upgrade
  - [x] atool init and atool migrate support --mode/--team flags and interactive mode prompt defaulting to individual in -y
  - [x] docs/team/roster.yaml manages developers/squads (id, name, email, role) and resolves active developer via --dev, ATOOL_DEVELOPER, or git config user.email

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-007: Architectural Feature Boundaries, Ownership & Shared Contracts Registry
- **Objective:** Define hybrid low-conflict docs/team/ schemas (architecture-map.yaml, contracts/<id>.md, isolated features/<spec-id>.yaml) covering feature ownership, file/directory globs, shared components/services/utilities, cross-feature API/data contracts, and DB schema/migration ownership with deterministic validation via atool team validate and atool team assign.
- **Depends on:** FEAT-006
- **Completed at:** `2026-12-15T13:10:20Z`
- **Acceptance Criteria:**
  - [x] Canonical docs/team/ schemas store architecture map, shared component/DB ownership, versioned contracts with frontmatter, and isolated per-spec feature files
  - [x] atool team validate deterministically catches overlapping file/directory ownership, conflicting DB table/migration owners, unowned shared primitives, and undefined contract references
  - [x] atool team assign validates roster membership, ownership boundaries, and contract readiness before assigning a spec

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-008: Cross-Feature Dependency Analysis, Contract Drift Locks & Boundary Conflict Guards
- **Objective:** Analyze cross-feature dependencies and shared contract prerequisites before task start, integrate contract/architecture-map SHA-256 drift detection into atool approve/check, enforce configurable boundary_enforcement (strict|warn|off) against working-tree/diff changes and shared/DB governance rules, and allow owner-isolated parallel IN PROGRESS specs in Team Mode.
- **Depends on:** FEAT-006, FEAT-007
- **Completed at:** `2026-12-15T13:21:58Z`
- **Acceptance Criteria:**
  - [x] Dependent features in Team Mode unlock for contract-first parallel work once required upstream shared contracts are approved while blocking undefined or draft contracts
  - [x] atool approve and atool check track SHA-256 drift across architecture-map.yaml and docs/team/contracts/*.md
  - [x] Boundary conflict guards enforce configurable strict/warn/off policy across file globs, shared primitives, and DB migrations while permitting owner-isolated parallel IN PROGRESS specs

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-009: Centralized Team Coordination Board, Extended Integration Lifecycle & Developer Views
- **Objective:** Add first-class PENDING INTEGRATION and INTEGRATION COMPLETED Team Mode statuses to roadmap.yaml, enforce the specs/<id>/integration.md verification gate via atool team integrate, aggregate per-spec state into generated docs/team/BOARD.md and ROADMAP.md, and expose atool team board, atool team my-work, and Team Mode digests in atool brief --json.
- **Depends on:** FEAT-006, FEAT-007, FEAT-008
- **Completed at:** `2026-12-15T14:14:17Z`
- **Acceptance Criteria:**
  - [x] Team Mode tracks all 6 states (PLANNED, IN PROGRESS, IMPLEMENTED, PENDING INTEGRATION, INTEGRATION COMPLETED, BLOCKED) while Individual Mode remains strictly 5-status backward-compatible
  - [x] atool team integrate enforces specs/<id>/integration.md criteria, passing atool verify, zero contract drift, and upstream IMPLEMENTED dependencies before marking INTEGRATION COMPLETED
  - [x] atool team board, atool team my-work, generated docs/team/BOARD.md, and atool brief --json clearly surface developer assignments, available shared components, and blocking dependencies

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-010: Dynamic Team Adapter Rules, /agentic-team Skill, SDD Skill Hooks & README Operating Guide
- **Objective:** Compile dynamic team-workflow rules across all 6 adapters only when workflow.mode is team (auto-pruned in individual mode), ship unified /agentic-team skill plus conditional Team Mode hooks across existing SDD skills, add a complete Team Mode operating guide to README.md and docs/, and verify end-to-end Individual and Team workflows.
- **Depends on:** FEAT-006, FEAT-007, FEAT-008, FEAT-009
- **Completed at:** `2026-12-15T14:24:32Z`
- **Acceptance Criteria:**
  - [x] atool sync compiles dynamic team-workflow rules across all 6 adapters in team mode and prunes them cleanly in individual mode
  - [x] Unified /agentic-team core skill and conditional SDD skill hooks compile cleanly across all adapters including Antigravity workflows with Unix LF endings
  - [x] README.md includes a self-contained Team Mode Quick Start operating guide (setup, Mermaid workflow, slash commands, CLI cheat sheet, and guard rails) backed by full E2E tests

### DOCS-SITE — Official Bilingual Documentation Website (EN / FIL) (`IMPLEMENTED`)
**Milestone:** Beginner-friendly, source-verified EN/FIL React + Vite + Tailwind v4 documentation website deployed to Vercel

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-011: Documentation Website Foundation, Bilingual Routing & Layout Shell
- **Objective:** Scaffold React + Vite + TypeScript + Tailwind CSS v4 app in website/ (isolated from Python packaging), implement locale-prefixed EN/FIL routing with localStorage persistence, Light/Dark theme with custom atool SVG logo, responsive Header/Sidebar/Breadcrumbs/Prev-Next/scrollspy TOC, and reusable code-copy, terminal, callout, and Mermaid diagram components.
- **Depends on:** None
- **Completed at:** `2026-12-15T15:07:22Z`
- **Acceptance Criteria:**
  - [x] website/ builds cleanly with npm + Vite + TypeScript + Tailwind v4 and leaks zero files into Python wheel/sdist
  - [x] EN/FIL switcher preserves current page and anchor across /en/* and /fil/* routes with Light/Dark theme toggle
  - [x] Responsive Header, Sidebar, mobile drawer, Breadcrumbs, Prev/Next nav, scrollspy TOC, copyable code blocks, callouts, and Mermaid renderer work smoothly

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-012: Client-Side Bilingual Search Engine & Maintainable Content Architecture
- **Objective:** Implement per-locale Markdown content loading (website/src/content/en and fil) with typed navigation registry, instant Ctrl+K/Cmd+K bilingual search modal (supporting English CLI terms in FIL mode), and automated EN/FIL parity and broken-link validators.
- **Depends on:** FEAT-011
- **Completed at:** `2026-12-15T15:17:16Z`
- **Acceptance Criteria:**
  - [x] Structured per-locale Markdown files load with typed frontmatter, headings TOC extraction, and custom callout/terminal/Mermaid blocks
  - [x] Instant Ctrl+K/Cmd+K search indexes titles, headings, CLI commands, and snippets across EN and FIL with cross-language technical term matching
  - [x] Automated validation test verifies 100% EN-to-FIL page/heading parity and zero broken internal links

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-013: Beginner-Friendly Onboarding, Architecture & Configuration Docs (EN + FIL)
- **Objective:** Author source-verified, beginner-friendly English and natural Filipino documentation for Introduction, Prerequisites, Installation (Windows PowerShell/macOS/Linux), Quick Start end-to-end tutorial, Core Concepts & Architecture, and Configuration.
- **Depends on:** FEAT-011, FEAT-012
- **Completed at:** `2026-12-15T15:39:41Z`
- **Acceptance Criteria:**
  - [x] Introduction, Prerequisites, Installation, Quick Start, Core Concepts & Architecture, and Configuration are complete in both EN and natural FIL
  - [x] All commands, paths, prerequisites, config keys, and expected outputs match src/agentic_tooling/ ground truth with Windows PowerShell instructions
  - [x] Practical end-to-end tutorial and themed workflow/architecture diagrams guide beginners from zero to completed spec

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-014: Feature-by-Feature Guides & v0.4.0 Individual vs Team Mode Deep-Dive (EN + FIL)
- **Objective:** Author 9-part EN and FIL feature documentation for every shipped capability plus comprehensive v0.4.0 Individual Mode and Team Mode guides featuring the 3-developer Auth/User Management/Dashboard walkthrough, shared-resource conflict handling, and implemented-vs-planned matrix.
- **Depends on:** FEAT-011, FEAT-012, FEAT-013
- **Completed at:** `2026-12-15T15:58:55Z`
- **Acceptance Criteria:**
  - [x] Every shipped feature (Day-1 SDD, Brownfield Migrate, Day-2 Feature/Fix/Batch, Multi-Agent Sync, DB & Design Skills, Custom Skills & Memory, Git Workflow) has a complete 9-part EN + FIL page
  - [x] Individual Mode and v0.4.0 Team Mode docs include the realistic 3-developer walkthrough (Auth, User Management, Dashboard), contract-first parallelism, shared-resource governance, and 6-state integration gate
  - [x] Explicitly distinguishes v0.4.0 implemented capabilities from recommended workflows and planned roadmap items

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-015: Complete CLI & Skills Reference, Troubleshooting, FAQ & Changelog (EN + FIL)
- **Objective:** Audit all 12 CLI command modules and 14 bundled skills to author exhaustive EN and FIL Commands & CLI Reference, Slash Skills Reference, Troubleshooting Guide, Beginner FAQ, and Changelog (v0.1.0-v0.4.0).
- **Depends on:** FEAT-011, FEAT-012, FEAT-013
- **Completed at:** `2026-12-15T16:09:57Z`
- **Acceptance Criteria:**
  - [x] Every atool command, subcommand, argument, option, exit code, example, and expected output is verified against src/agentic_tooling/commands/*.py
  - [x] All 14 built-in slash skills and extensive Troubleshooting (including Windows quirks, Team Mode, Git, and integration issues) plus beginner FAQ are complete in EN + FIL
  - [x] Changelog accurately documents v0.1.0 through v0.4.0 with upgrade guidance grounded in CHANGELOG.md

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-016: Vercel Production Config, Deployment Guide, README Integration & E2E Quality Verification
- **Objective:** Configure production-ready Vercel SPA routing and Vite build settings, author EN and FIL Deployment to Vercel documentation, link the website from root README.md, verify Python wheel/sdist cleanliness, and pass full website + Python verification suites.
- **Depends on:** FEAT-011, FEAT-012, FEAT-013, FEAT-014, FEAT-015
- **Completed at:** `2026-12-15T16:21:43Z`
- **Acceptance Criteria:**
  - [x] website/vercel.json and Vite build produce a clean production SPA bundle with working deep-link rewrites and zero auto-deploy
  - [x] EN and FIL Deployment to Vercel guide covers build config, SPA routing, GitHub integration, custom domain, and post-deployment verification
  - [x] Full verification passes: npm run typecheck, npm run build, npm test (parity + links + UI smoke), uv run pytest, ruff check, and zero website leakage into Python wheel

### TEAM-GOVERNANCE — Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap (`IMPLEMENTED`)
**Milestone:** Enforced Lead Developer authority, progressive presets, interactive /agentic-assign-team onboarding, role-based feature authorization across CLI and skills, and collaborative team-oriented roadmaps

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-017: Team Workflow Presets, Governance Policy Config & Dynamic Enforcement Rules
- **Objective:** Introduce progressive workflow.team.preset profiles (lite/standard/strict), structured role-permission and governance toggles in .agentic/config.yaml with non-destructive atool upgrade migration, optional docs/team/guidelines.md, and upgraded dynamic team-workflow rule compilation across all 6 agent adapters while keeping Individual Mode zero-overhead.
- **Depends on:** None
- **Completed at:** `2026-12-17T08:20:45Z`
- **Acceptance Criteria:**
  - [x] workflow.team.preset (lite|standard|strict) and governance flags migrate non-destructively via atool upgrade with full backward compatibility for existing v0.4.0 Team Mode repos
  - [x] Optional docs/team/guidelines.md and workflow.team governance policy compile cleanly into dynamic team-workflow rules across all 6 adapters (auto-pruned in Individual Mode)
  - [x] Preset profiles cleanly toggle optional heavy gates (architecture-map, integration gate, boundary enforcement) without breaking existing docs/team/ schemas

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-018: Interactive /agentic-assign-team Skill & Strict Roster Conflict Validation
- **Objective:** Upgrade docs/team/roster.yaml schema and validation (required format-validated unique emails, member responsibilities, >= 1 Lead Developer enforcement, conflict detection, deterministic ID auto-derivation, and atool team member update/validate-roster helpers) and ship the dedicated /agentic-assign-team core skill across all 6 adapters with interactive clarification, preview confirmation, and Lead gating after bootstrap.
- **Depends on:** FEAT-017
- **Completed at:** `2026-12-17T08:52:17Z`
- **Acceptance Criteria:**
  - [x] Team Mode roster validation enforces format-validated unique emails, explicit roles (lead|developer|shared-owner), optional responsibilities, and >= 1 Lead Developer
  - [x] Deterministic member ID derivation (email local-part with slugified-name fallback and collision handling) and atool team member update/validate-roster CLI commands work with --json
  - [x] /agentic-assign-team compiles across all 6 adapters (including Antigravity workflows with Unix LF), clarifies ambiguous assignments interactively, requires confirmation before saving, and restricts roster edits to Leads after bootstrap

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-019: Deterministic Role-Based Feature Authorization & Lead Authority Guards (CLI + SDD Skills)
- **Objective:** Build a zero-LLM authorization engine (team_auth.py + atool team authorize --json) separating codebase access from feature authorization with fail-closed identity on Team Mode mutations, read-only --dev, non-bypassable non-Lead blocks, balanced Lead vs Developer permissions, and mandatory identity/authorization gates across atool CLI commands, atool brief, and all SDD skills.
- **Depends on:** FEAT-017, FEAT-018
- **Completed at:** `2026-12-17T10:17:14Z`
- **Acceptance Criteria:**
  - [x] Unresolved identity fails closed (exit 1) on Team Mode mutations; --dev is restricted to read-only views while mutations resolve strictly via git config user.email or ATOOL_DEVELOPER
  - [x] Non-Lead developers are deterministically blocked (zero --force bypass) from creating features, claiming unassigned tasks, modifying other developers' features/specs, or altering roadmap/team governance while authorized on their own assigned specs
  - [x] atool team, atool roadmap, atool check, atool approve, atool brief --json, and all SDD skills (/agentic-feature, /agentic-fix, /agentic-spec, /agentic-plan, /agentic-implement, /agentic-verify, /agentic-team) enforce role/assignment authorization with clear violation explanations

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-020: Team-Oriented Roadmap Engine, Collaborative Metadata & Role-Filtered Actionable Views
- **Objective:** Extend docs/roadmap/roadmap.yaml spec schema with optional Team Mode planning fields (owner, priority, coordination/parallelizable, conflict_risks) synced with isolated docs/team/features/<spec-id>.yaml, upgrade ROADMAP.md rendering for Lead vs per-Developer ownership and conflict zones, make atool roadmap next / my-work / brief role-filtered, and upgrade /agentic-roadmap for collaborative conflict-minimized planning.
- **Depends on:** FEAT-017, FEAT-018, FEAT-019
- **Completed at:** `2026-12-17T12:59:08Z`
- **Acceptance Criteria:**
  - [x] roadmap.yaml supports optional owner, priority, coordination/parallelizable, and conflict_risks fields synced cleanly with isolated docs/team/features/<spec-id>.yaml while keeping Individual Mode unchanged
  - [x] atool roadmap render produces Team Mode ROADMAP.md with Lead vs per-Developer ownership sections, priorities, dependencies, independent vs coordination-needed tasks, and conflict warnings
  - [x] atool roadmap next, atool team my-work, atool brief --json, and /agentic-roadmap surface only authorized actionable tasks to Developers while giving Leads full team distribution visibility

#### `[IMPLEMENTED]` `[FEATURE]` FEAT-021: Multi-Developer E2E Verification, README Operating Guide & Bilingual Docs Sync
- **Objective:** Deliver comprehensive E2E pytest suites simulating 1 Lead + 2 Developers across presets, /agentic-assign-team, fail-closed authorization blocks, collaborative team roadmaps, and Individual Mode zero-regression, plus full operating guide and CLI/Skills sync across README.md, docs/, and bilingual website/src/content/{en,fil}/.
- **Depends on:** FEAT-017, FEAT-018, FEAT-019, FEAT-020
- **Completed at:** `2026-12-17T13:29:08Z`
- **Acceptance Criteria:**
  - [x] End-to-end pytest suites verify multi-developer (1 Lead + 2 Developers) authorization enforcement, interactive roster validation, team roadmap generation, and Individual Mode zero-overhead regression
  - [x] README.md, docs/, and bilingual website/src/content/{en,fil}/ accurately document presets, /agentic-assign-team, Lead vs Developer authorization, and Team-Oriented Roadmaps with 100% EN/FIL parity and zero broken links
  - [x] Full verification passes: pytest, ruff check src tests, wheel hygiene check, and website npm typecheck/build/test
