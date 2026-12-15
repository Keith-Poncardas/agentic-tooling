---
artifact: batch
status: approved
version: 2
updated_at: '2026-12-15T12:24:33Z'
upstream_hashes:
  project_context: 8ce92ceabcd5064d8e430d7737e5c3c9d040d357a9e32017262b55de66869936
---

# Batch Change Intake: BATCH-002 — Optional Multi-Developer & Team Development Mode

## 1. Verbatim Raw Request

> I want to add **multi-developer and team development support** to this tool.
>
> The tool should support both **individual development and collaborative team development**, with team collaboration being an optional mode that users can enable when initializing or configuring a project.
>
> ### 1. Development Modes
>
> The tool should offer two development modes:
>
> - **Individual Mode** – For solo developers who manage and implement all project features themselves.
> - **Team Mode** – For projects involving multiple developers or development teams, where responsibilities and implementation tasks are distributed among team members.
>
> Users should be able to choose their preferred mode. Team collaboration should not be mandatory.
>
> ### 2. Feature Isolation and Task Distribution
>
> In Team Mode, the tool must provide a structured way to divide project requirements and implementation tasks among developers without creating conflicts.
>
> For example:
>
> - **Developer A:** Responsible for Feature A (e.g., Authentication).
> - **Developer B:** Responsible for Feature B (e.g., User Management).
> - **Developer C:** Responsible for Feature C (e.g., Dashboard).
>
> Each developer should have clearly defined responsibilities, implementation boundaries, and dependencies.
>
> The tool must ensure that one developer's implementation does not unintentionally interfere with another developer's assigned features.
>
> ### 3. Conflict Prevention and Feature Independence
>
> This is one of the most important requirements.
>
> The tool should establish clear boundaries between features before implementation begins.
>
> It should account for:
>
> - Feature ownership and responsibility assignments.
> - Separation of concerns between modules and features.
> - Shared components, services, utilities, and resources.
> - API contracts and integration points between features.
> - Database schema ownership and potential migration conflicts.
> - Dependencies between features.
> - File and directory ownership where appropriate.
> - Integration requirements to ensure independently developed features work together.
>
> Developers should be able to work on their assigned features independently while following the same project architecture, specifications, and coding standards.
>
> ### 4. Cross-Feature Dependency and Integration Management
>
> The tool must also identify dependencies between features before tasks are assigned.
>
> For example, if Feature B depends on Feature A, the tool should recognize this relationship and establish the necessary implementation order, shared contracts, or integration requirements.
>
> It should prevent situations where:
>
> - A developer implements a feature based on outdated assumptions.
> - Two developers independently implement conflicting versions of the same functionality.
> - A required shared component is missing.
> - A feature depends on an API, service, or data structure that has not been defined.
> - Independently implemented features cannot integrate properly.
> - Important requirements are overlooked during task distribution.
>
> ### 5. Team Coordination and Implementation Tracking
>
> The tool should provide a centralized way to track the development progress of all assigned features.
>
> It should distinguish between:
> - Not Started
> - In Progress
> - Implemented
> - Pending Integration
> - Integration Completed
> - Blocked
>
> It should also help developers understand which features are assigned to them, which shared components they can use, and which dependencies must be completed before their implementation can proceed.
>
> ### 6. Overall Goal
>
> The primary goal is to make the tool suitable for both solo developers and collaborative software development teams.
>
> Whether a project is being developed by one person or multiple developers, the tool should maintain architectural consistency, feature independence, clear task ownership, and reliable integration.
>
> **Most importantly, task distribution must happen at the architectural and specification level, not simply by splitting a list of coding tasks.**
>
> The tool should understand how features interact with one another before assigning implementation responsibilities. This will minimize merge conflicts, overlapping implementations, missing dependencies, integration problems, and inconsistencies across the project.
>
> The team development functionality should be modular and optional, ensuring that Individual Mode remains lightweight and straightforward for solo developers.

## 2. Context Impact Scan

- **Project Context Alignment:** Directly extends `docs/context/project-context.md` Sections 3–7:
  - Must remain **100% opt-in / modular** (Individual Mode stays the lightweight default; Team Mode adds zero overhead when disabled, mirroring `workflow.database`, `workflow.design`, and `workflow.git`).
  - Must uphold **ADR-001 (Zero-LLM Deterministic Python CLI + AI Skills):** deterministic boundary/ownership validation, contract SHA-256 drift detection, dependency analysis, file-scope checks, and centralized progress/board tracking run in Python (`atool`), while architectural decomposition, contract authoring, boundary negotiation, and integration auditing run inside AI coding agent skills.
  - Must uphold **ADR-002 / ADR-003 / Conventions:** non-destructive `.agentic/config.yaml` migration via `atool upgrade`, Unix LF (`\n`) on all generated files, kebab-case `/agentic-*` skills with Antigravity dual `.agents/skills/` + `.agents/workflows/` emission, `--json` machine-readable output contract (`0`=OK, `1`=hard error, `2`=soft gate/drift warning), and zero silent overwrites of user-owned artifacts.
- **Database Impact:** None for `agentic-tooling` itself (`workflow.database.enabled: false`). However, when `atool` is used in *target projects* with `workflow.database.enabled: true`, Team Mode must account for database schema ownership and migration conflict prevention alongside `docs/database/architecture.md` and `docs/database/erd.md`.
- **Design / UI Impact:** None (`workflow.design.enabled: false` in `agentic-tooling`). In target projects with `workflow.design.enabled: true`, shared UI components/tokens must integrate cleanly with `docs/design/design-system.md`.
- **Related Specs & Code:**
  - `src/agentic_tooling/config.py` — Add optional development mode (`individual` vs `team`) and `workflow.team.*` settings with validation and non-destructive `migrate_config_file()` support.
  - `src/agentic_tooling/paths.py` — Add canonical paths for team/architecture boundary, contract, and coordination artifacts.
  - `src/agentic_tooling/frontmatter.py` & `src/agentic_tooling/commands/check_cmd.py` — Extend approval (`atool approve`), upstream SHA-256 drift detection, and phase gates (`atool check`) to track shared contracts, architectural boundaries, and cross-feature drift.
  - `src/agentic_tooling/roadmap.py` & `src/agentic_tooling/commands/roadmap_cmd.py` — Extend spec lifecycle validation, phase rollups, dependency unlocking, parallel-spec locking (owner-aware in Team Mode vs sequential in Individual Mode), assignment metadata, integration states (`PENDING INTEGRATION`, `INTEGRATION COMPLETED`), and `ROADMAP.md` rendering.
  - `src/agentic_tooling/brief.py` & `src/agentic_tooling/commands/brief_cmd.py` — Surface Team Mode status, active assignments, shared contracts, ownership boundaries, and integration queue in `atool brief --json` and `recommended_read_order`.
  - `src/agentic_tooling/git_utils.py` / `src/agentic_tooling/commands/git_cmd.py` — Optional coordination with `workflow.git` (per-feature/developer branch isolation, modified-file ownership boundary checks before commit/merge).
  - `src/agentic_tooling/adapters/__init__.py` — Inject a dynamic `team-workflow` rule across all 6 adapters (`generic`/`AGENTS.md`, `antigravity`, `claude`, `cursor`, `copilot`, `gemini`) only when Team Mode is enabled, auto-pruning cleanly in Individual Mode (following the `design-preferences` and `git-workflow` pattern).
  - `src/agentic_tooling/cli.py`, `commands/init_cmd.py`, `commands/migrate_cmd.py` — Wire mode selection flags (`init`/`migrate`), new `atool team` command group, and zero-overhead Individual Mode defaults.
  - `src/agentic_tooling/assets/core/skills/` & `assets/core/templates/` — Add Team Mode skill(s) and templates (architectural boundary/contract map, integration verification) plus conditional Team Mode guidance in existing lifecycle skills (`/agentic-roadmap`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`).

## 3. Proposed Breakdown & Ordering

- **Target Phase:** `--phase TEAM-MODE --phase-title "Optional Multi-Developer & Team Development Mode" --phase-milestone "Opt-in Individual vs Team modes with architectural feature isolation, contract/dependency governance, integration tracking, and multi-agent team workflows"`

| Order | Kind | Proposed Title | Depends On | Objective & Key Criteria |
|---:|---|---|---|---|
| 1 | `feature` | Development Modes Config, Team Roster & Opt-In Mode Switching (`individual` vs `team`) | None | Introduce `workflow.mode: individual | team` (default `individual`) + `workflow.team.*` config with non-destructive `atool upgrade` migration, interactive/flag mode selection in `atool init` / `atool migrate` (`--mode`, `--team`), Git-tracked `docs/team/roster.yaml` (id/handle, name, email, role `lead|developer|shared-owner`, optional squad), developer identity resolution (`--dev`, `ATOOL_DEVELOPER`, `git config user.email`), `atool team init/status/mode/member`, and zero-overhead Individual Mode guarantee. |
| 2 | `feature` | Architectural Feature Boundaries, Ownership & Shared Contracts Registry | `#1` | Define canonical hybrid low-conflict schemas under `docs/team/` (`docs/team/architecture-map.yaml` for module boundaries, shared components/services/utilities registry, and DB schema/migration ownership; `docs/team/contracts/<id>.md` for cross-feature API/data contracts with YAML frontmatter; `docs/team/features/<spec-id>.yaml` for isolated per-spec assignments/file globs/consumes/provides) plus deterministic `atool team validate` & `atool team assign` catching ownership overlaps, unowned shared primitives, concurrent DB schema conflicts, and undefined contracts before implementation begins. |
| 3 | `feature` | Cross-Feature Dependency Analysis, Contract Drift Locks & Boundary Conflict Guards | `#1`, `#2` | Detect cross-feature dependencies and shared contract prerequisites before task assignment/start; allow contract-first parallel spec starts once upstream shared contracts are approved while blocking undefined/draft contracts; extend `atool approve` and `atool check` with SHA-256 drift detection for `architecture-map` & `contracts/*`; enforce configurable `workflow.team.boundary_enforcement` (`strict|warn|off`, default `warn` exit `2` on dev/check and `strict` exit `1` on integration/verify) across file/directory globs, shared components, and DB migrations; enable owner-isolated parallel `IN PROGRESS` specs (1 active per developer unless `--allow-parallel`) with optional `workflow.git` auto-branching compatibility. |
| 4 | `feature` | Centralized Team Coordination Board, Extended Integration Lifecycle & Developer Views | `#1`, `#2`, `#3` | Add first-class Team Mode statuses `PENDING INTEGRATION` and `INTEGRATION COMPLETED` to `docs/roadmap/roadmap.yaml` (keeping Individual Mode unchanged on 5 statuses); auto-route verified features with integration points to `PENDING INTEGRATION` and gate `INTEGRATION COMPLETED` on `specs/<id>/integration.md` (all `[x]` criteria) + `atool verify` + zero contract drift + explicit human confirmation via `atool team integrate <id>`; aggregate per-spec state into generated `docs/team/BOARD.md` & `docs/roadmap/ROADMAP.md`; expose `atool team board`, `atool team my-work [--dev <id>]`, and Team Mode digests in `atool brief --json`. |
| 5 | `feature` | Dynamic Team Adapter Rules, `/agentic-team` Skill, SDD Skill Hooks & README Operating Guide | `#1`, `#2`, `#3`, `#4` | Compile dynamic `team-workflow` rule across all 6 adapters (`AGENTS.md`, Antigravity, Claude, Cursor, Copilot, Gemini) only when `workflow.mode == team` and auto-prune cleanly in `individual` mode; ship unified `/agentic-team` core skill + lightweight conditional Team Mode hooks in `/agentic-roadmap`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, and `/agentic-verify`; add an end-to-end Team Mode operating guide to `README.md` (per `FIX-001` lesson learned), update `docs/`, and deliver full Individual + Team E2E tests. |

## 4. Resolved Design Decisions

1. **Mode Config Schema & Init UX:** Configure development mode via `workflow.mode: individual | team` (default `individual`) alongside nested `workflow.team.*` settings in `.agentic/config.yaml` (non-destructively migrated by `atool upgrade`). Interactive `atool init` / `atool migrate` prompts the developer to select Individual vs Team Mode (defaulting to `individual` under `--non-interactive` / `-y`), and accepts explicit CLI flags `--mode <individual|team>` and shorthand `--team`.
2. **Hybrid Low-Conflict Canonical Storage Layout:** Store the architectural map, shared component/resource registry, DB schema ownership, and cross-feature API/data contracts under `docs/team/` (`docs/team/architecture-map.yaml`, `docs/team/contracts/<id>.md`), while storing per-feature ownership/assignment state in isolated per-spec files (`docs/team/features/<spec-id>.yaml`) to minimize Git merge conflicts across parallel developer branches; `atool` deterministically aggregates them into generated `docs/team/BOARD.md` and `docs/roadmap/ROADMAP.md`.
3. **Extended Team Status Lifecycle & Contract-First Parallelism:** Add `PENDING INTEGRATION` and `INTEGRATION COMPLETED` as first-class spec statuses in `docs/roadmap/roadmap.yaml` when in Team Mode (while Individual Mode remains untouched on its 5-status model where `IMPLEMENTED` is terminal). In Team Mode, a dependent feature (e.g., Feature B depending on Feature A) may unlock and start in parallel once Feature A's required **shared contract(s) are approved** (contract-first development), whereas transitioning into/completing cross-feature integration requires all upstream dependencies to be `IMPLEMENTED` (or `INTEGRATION COMPLETED`).
4. **Configurable Boundary Enforcement Policy:** Expose `workflow.team.boundary_enforcement: strict | warn | off` (defaulting to `warn`, emitting exit code `2` soft gate requiring explicit acknowledgement/override during development/check, and enforcing `strict` exit code `1` on integration/verify gates unless explicitly overridden).
5. **Shared Components & Database Migration Governance:** Shared components, services, utilities, and database schemas/tables declare an explicit owner/maintainer (or prerequisite foundation spec) in `docs/team/architecture-map.yaml`. Feature developers consume approved shared contracts read-only; modifying shared primitives or introducing concurrent database migrations requires either a prerequisite foundation spec or an explicit shared-owner/lead approval gate, with deterministic migration-path conflict checks.
6. **Developer Identity & Roster Resolution:** Maintain a Git-tracked roster in `docs/team/roster.yaml` defining members (`id`/handle, `name`, `email`, `role`: `lead` | `developer` | `shared-owner`, optional `team`/`squad`). Resolve the active developer deterministically via `--dev <id>` (highest priority) → `ATOOL_DEVELOPER` environment variable → automatic `git config user.email` match against `roster.yaml`.
7. **Parallel Specs & Optional Git Workflow Integration:** In Team Mode, automatically allow parallel `IN PROGRESS` specs across **distinct owners** while keeping a single active feature per developer by default (unless `--allow-parallel`) and blocking overlapping boundary ownership. When `workflow.git.enabled` is also `true`, auto-branch per feature (`feature/<spec-id>-<slug>`) and integrate cleanly with `gitflow`/PR merges without ever requiring Git when `workflow.git.enabled` is `false` or in non-Git repositories.
8. **Explicit Integration Verification Gate:** Upon passing feature-level `/agentic-verify`, specs in Team Mode with cross-feature contracts or dependencies automatically transition to `PENDING INTEGRATION` (standalone features without integration points may mark `INTEGRATION COMPLETED` directly). Transitioning `PENDING INTEGRATION` → `INTEGRATION COMPLETED` deterministically requires: (a) `specs/<id>/integration.md` with all `- [x]` criteria checked (contract compatibility + cross-feature integration evidence), (b) passing `atool verify`, (c) zero upstream contract/boundary drift, (d) all upstream dependencies `IMPLEMENTED` or `INTEGRATION COMPLETED`, and (e) explicit human sign-off via `atool team integrate <id>`.
9. **Unified AI Skill Surface & Zero-Overhead Individual Mode:** Ship a unified `/agentic-team` core skill covering architectural partitioning, boundary/contract authoring, task assignment, conflict audits, and integration verification, paired with lightweight conditional Team Mode hooks inside `/agentic-roadmap`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, and `/agentic-verify`. Compile a dynamic `team-workflow` rule across all 6 adapters **only** when `workflow.mode == team` and auto-prune it cleanly in Individual Mode so solo developers see zero extra rules or workflow friction.

## 5. Surgical Upstream Doc Deltas

- `docs/context/project-context.md`: Add Optional Multi-Developer & Team Development Mode to Section 3 (Target Users & Roles), Section 4 (Core Features & Business Rules), and Section 6 (External Integrations & Interfaces), then approve and run `atool roadmap sync-hashes` once `BATCH-002` is approved.
- `docs/architecture/overview.md`: Add the team/boundary/contract domain module(s), `commands/team_cmd.py`, extended roadmap/frontmatter integration states, and dynamic `team-workflow` adapter rule to the repository map and flows.
- `README.md` & `docs/{workflow-guide,cli-and-skills-reference,configuration}.md`: Document Individual vs Team Mode setup, architectural boundary & contract workflow, `atool team` command reference, and Team Mode slash-command operating guide.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
