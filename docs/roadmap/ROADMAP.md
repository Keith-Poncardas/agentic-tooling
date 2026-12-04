<!-- Generated from docs/roadmap/roadmap.yaml by 'atool roadmap render'. Do not hand-edit statuses. -->

# Development Roadmap

- **Roadmap Status:** `draft` (v1)
- **Progress:** 13/15 specifications implemented (87%)

| Status | Count |
|---|---:|
| IMPLEMENTED | 13 |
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
