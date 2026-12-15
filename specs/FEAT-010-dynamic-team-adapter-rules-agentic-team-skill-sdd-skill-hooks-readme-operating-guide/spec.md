---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T14:15:42Z'
upstream_hashes:
  project_context: d7b2f05055cb5fda298a66b142da723c26e0b8ac136c32bb2e8be6fc81afb001
---

# Feature Specification (Fast-Track): FEAT-010 — Dynamic Team Adapter Rules, `/agentic-team` Skill, SDD Skill Hooks & README Operating Guide

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-010` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-002` approved v2)
- **Roadmap Phase:** `TEAM-MODE` (*Optional Multi-Developer & Team Development Mode* — final spec in phase)
- **Depends On:** `FEAT-006`, `FEAT-007`, `FEAT-008`, `FEAT-009` (all `IMPLEMENTED`)
- **Project Context Delta:** None (already covered by `docs/context/project-context.md` v3 & `ADR-007`).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code & Docs:**
  - `src/agentic_tooling/adapters/__init__.py` (add `_inject_dynamic_team_workflow_rule(assets, config)` compiled when `workflow.mode == "team"` and auto-pruned in `"individual"` mode)
  - `src/agentic_tooling/assets/core/skills/agentic-team/SKILL.md` (**NEW** built-in core skill, `phase: 8`, single-line description, Unix LF)
  - `src/agentic_tooling/assets/core/skills/{agentic-roadmap,agentic-spec,agentic-plan,agentic-implement,agentic-verify}/SKILL.md` (add concise conditional Team Mode hooks preserving lightweight Individual Mode flow)
  - `README.md`, `docs/cli-and-skills-reference.md`, `docs/workflow-guide.md`, `docs/configuration.md`, `docs/architecture/overview.md` (complete end-to-end Team Mode operating guide per `FIX-001` lesson learned + CLI/config/architecture references)
  - `tests/test_adapters_sync.py` (update expected skill count `13` → `14` and assert `agentic-team` compilation)
  - `tests/test_team_rules_skill_and_e2e.py` (**NEW** test suite covering dynamic rule compilation/pruning across all 6 adapters, `/agentic-team` compilation, and full 3-developer end-to-end Team Mode + Individual Mode regression lifecycle)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-002`, approved v2):
> "### 6. Overall Goal
> The primary goal is to make the tool suitable for both solo developers and collaborative software development teams.
> Whether a project is being developed by one person or multiple developers, the tool should maintain architectural consistency, feature independence, clear task ownership, and reliable integration.
> **Most importantly, task distribution must happen at the architectural and specification level, not simply by splitting a list of coding tasks.**
> The tool should understand how features interact with one another before assigning implementation responsibilities. This will minimize merge conflicts, overlapping implementations, missing dependencies, integration problems, and inconsistencies across the project.
> The team development functionality should be modular and optional, ensuring that Individual Mode remains lightweight and straightforward for solo developers."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Dynamic `team-workflow` Adapter Rule (`src/agentic_tooling/adapters/__init__.py`):**
   - Add `_inject_dynamic_team_workflow_rule(assets, config)` called inside `sync_all_adapters()` alongside `_inject_dynamic_design_rule()` and `_inject_dynamic_git_workflow_rule()`.
   - When `workflow.mode == "team"` (and no custom override `team-workflow` exists in `.agentic/custom/rules/`):
     - Injects a generated `CanonicalAsset` rule named `team-workflow` (`always_apply: True`, `source_layer: "generated"`, `source_path: ".agentic/config.yaml"`).
     - Documents active `workflow.team.*` settings (`boundary_enforcement`, `allow_parallel_across_owners`, `max_active_per_developer`, `require_integration_gate`, `auto_branch_per_feature`), canonical `docs/team/` artifacts (`roster.yaml`, `architecture-map.yaml`, `contracts/<id>.md`, `features/<spec-id>.yaml`, `BOARD.md`), and mandatory multi-developer safeguards (architecture & contracts before coding, contract drift checks, read-only shared resources & DB migration governance, `atool team check`, and explicit `specs/<id>/integration.md` + `atool team integrate`).
     - Compiles across all 6 adapters (`.agents/rules/team-workflow.md`, `.cursor/rules/team-workflow.mdc`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) with Unix LF (`\n`).
   - When `workflow.mode == "individual"`:
     - Does not inject `team-workflow`; `sync_all_adapters()` automatically prunes previously generated `team-workflow` adapter files so Individual Mode has zero extra rule overhead.

2. **Unified Core Skill `/agentic-team` (`src/agentic_tooling/assets/core/skills/agentic-team/SKILL.md`):**
   - Kebab-case skill (`name: agentic-team`, integer `phase: 8`, single-line `description:`, Unix LF endings) orchestrating the full Team Mode workflow via deterministic `atool team` / `atool approve` commands:
     - **Setup & Identity:** `atool team status --json`, `atool team init`, `atool team member add|list`, `atool team whoami --json`.
     - **Architecture-First Partitioning:** Draft `docs/team/architecture-map.yaml` (disjoint module boundaries, file/dir globs, shared resources with explicit `shared-owner` & optional `foundation_spec`, DB schemas & migration paths), validate via `atool team validate --json`, and pause for explicit confirmation before `atool approve architecture-map`.
     - **Cross-Feature Contracts:** Create `docs/team/contracts/<id>.md` via `atool team contract new`, author exact API/service/data/event/UI/schema contracts, clear all `Open Questions & Ambiguities`, and pause for explicit confirmation before `atool approve contract <id>`.
     - **Conflict-Free Assignment & Dependency Readiness:** Assign specs via `atool team assign` (isolated `docs/team/features/<id>.yaml`), check `atool team deps <id> --json` (contract-first unlocking vs blocked dependencies), and view workload via `atool team board` & `atool team my-work`.
     - **Boundary Audits & Integration Gate:** Run `atool team check <id> --json` during implementation/verification; for `PENDING INTEGRATION` features, audit contract compatibility & cross-feature tests into `specs/<id>/integration.md`, run `atool team check <id> --context integrate --json`, and pause for explicit confirmation before `atool team integrate <id>`.

3. **Lightweight Conditional Team Mode Hooks in Core SDD Skills:**
   - Update bundled core skills under `src/agentic_tooling/assets/core/skills/` with concise conditional sections ("*When `workflow.mode == team`: ...*") that add zero noise in Individual Mode:
     - `agentic-roadmap/SKILL.md`: Note optional `/agentic-team` architectural partitioning & assignment step after roadmap approval.
     - `agentic-spec/SKILL.md`: Note checking `atool team deps <id>` and anchoring `spec.md` to `docs/team/features/<id>.yaml` & approved shared contracts.
     - `agentic-plan/SKILL.md`: Note keeping planned file changes strictly inside `owned_paths` and consuming shared primitives via approved contracts.
     - `agentic-implement/SKILL.md`: Note running `atool team check <id> --context dev --json` and respecting read-only shared resources / DB migration ownership.
     - `agentic-verify/SKILL.md`: Note running `atool team check <id> --context verify --json`, noting `atool roadmap complete <id>` auto-routes features with integration points to `PENDING INTEGRATION`, and pointing to `/agentic-team integrate <id>` + `specs/<id>/integration.md`.

4. **End-to-End `README.md` Operating Guide & Reference Docs (per `FIX-001` Lesson Learned):**
   - Expand Section 6 of `README.md` into a self-contained **Optional Multi-Developer & Team Development Mode (`atool team` + `/agentic-team`)** Quick Start operating guide containing:
     - Opt-in setup (`--team` / `--mode team` / `atool team init` / `atool team mode individual`)
     - Mermaid architecture-first Team Mode lifecycle flowchart (Architecture Map → Contracts → Assign & Deps → Contract-First Parallel Dev + Boundary Check → Verify `PENDING INTEGRATION` → `integration.md` + `atool team integrate` → `INTEGRATION COMPLETED`)
     - `/agentic-team` slash-command examples
     - Complete `atool team` & `atool approve architecture-map|contract` CLI cheat sheet
     - Built-in conflict-prevention & Individual Mode zero-overhead guarantees
   - Add `/agentic-team` to the Quick Start slash-command table and update `Key atool CLI Commands` in `README.md`.
   - Update `docs/cli-and-skills-reference.md`, `docs/workflow-guide.md`, `docs/configuration.md`, and `docs/architecture/overview.md` with complete Team Mode documentation.

5. **Comprehensive Adapter & End-to-End Verification Tests:**
   - Update `tests/test_adapters_sync.py` for 14 built-in skills (asserting `agentic-team` compiles across all adapters including Antigravity skills + workflows with Unix LF).
   - Add `tests/test_team_rules_skill_and_e2e.py` verifying dynamic `team-workflow` rule compilation across all 6 adapters & automatic pruning in Individual Mode, `/agentic-team` LF/kebab-case/phase compliance, and a complete multi-developer end-to-end Team Mode + Individual Mode scenario.

### Out of Scope
- External issue-tracker SaaS integrations (Jira/Linear/GitHub Issues) — all state remains 100% local & Git-tracked per ADR-001.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Implement `_inject_dynamic_team_workflow_rule()` in `src/agentic_tooling/adapters/__init__.py` (compiled in Team Mode across all 6 adapters, auto-pruned in Individual Mode).
- [x] Task 2 — Create `src/agentic_tooling/assets/core/skills/agentic-team/SKILL.md` (`phase: 8`, Unix LF) and add lightweight conditional Team Mode hooks to `agentic-roadmap`, `agentic-spec`, `agentic-plan`, `agentic-implement`, and `agentic-verify` core skills.
- [x] Task 3 — Upgrade Section 6 of `README.md` into a complete self-contained Team Mode operating guide (setup, Mermaid flow, `/agentic-team` examples, CLI cheat sheet, guard rails) and update `docs/{cli-and-skills-reference,workflow-guide,configuration}.md` and `docs/architecture/overview.md`.
- [x] Task 4 — Update `tests/test_adapters_sync.py` (14 skills) and write `tests/test_team_rules_skill_and_e2e.py` covering dynamic rule compilation/pruning, `/agentic-team` adapter compliance, and full multi-developer end-to-end Team Mode + Individual Mode regression testing.
- [x] Task 5 — Sync this repository's self-dogfooded `.agentic/core/` and adapters via `atool upgrade` (confirming `workflow.mode: individual` stays zero-overhead with zero `team-workflow` rule emitted) and verify full `pytest` + `ruff`.

## 5. Acceptance Criteria
- [ ] `atool sync` compiles dynamic `team-workflow` rules across all 6 adapters (`.agents/rules/team-workflow.md`, `.cursor/rules/team-workflow.mdc`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) when `workflow.mode == "team"`, and prunes them cleanly when switched back to `"individual"`.
- [ ] Unified `/agentic-team` core skill (`phase: 8`, kebab-case, single-line description, Unix LF) and conditional SDD skill hooks compile cleanly across all 6 adapters including Antigravity `.agents/skills/` and `.agents/workflows/`.
- [ ] `README.md` contains a self-contained Team Mode Quick Start operating guide (opt-in setup, Mermaid lifecycle diagram, `/agentic-team` examples, complete `atool team` CLI cheat sheet, and guard rails) and `docs/{cli-and-skills-reference,workflow-guide,configuration}.md` + `docs/architecture/overview.md` stay synchronized.
- [ ] End-to-end multi-developer test in `tests/test_team_rules_skill_and_e2e.py` exercises the complete Team Mode lifecycle (roster → architecture-map → contracts → conflict-guarded assignment → contract-first parallel execution → boundary check → `PENDING INTEGRATION` → `integration.md` → `INTEGRATION COMPLETED` → board/my-work/brief) alongside Individual Mode zero-overhead verification.
- [ ] All existing tests plus `tests/test_team_rules_skill_and_e2e.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
