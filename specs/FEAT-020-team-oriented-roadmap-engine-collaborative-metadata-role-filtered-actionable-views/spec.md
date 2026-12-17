---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-17T12:38:01Z'
upstream_hashes:
  project_context: a5d952ff3d953ce8627f0f7d9fb7ce658b86c4e8e0056babf73b70d3ba824d0e
---

# Feature Specification (Fast-Track): FEAT-020 — Team-Oriented Roadmap Engine, Collaborative Metadata & Role-Filtered Actionable Views

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-020` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-004` approved v2)
- **Roadmap Phase:** `TEAM-GOVERNANCE` (*Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap*)
- **Depends On:** `FEAT-017` (`IMPLEMENTED`), `FEAT-018` (`IMPLEMENTED`), `FEAT-019` (`IMPLEMENTED`)
- **Project Context Delta:** Already applied and approved in `docs/context/project-context.md` (v5, hash `a5d952ff`) and ADR-009 in `.agentic/memory/decisions.md`.
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/roadmap.py` (extend `validate_roadmap_data`, `add_change_spec`, `save_roadmap`, `render_roadmap_markdown`, `start_spec`, and add `get_eligible_specs` / Team Mode role-filtered `get_team_next_work` + owner sync helper `sync_roadmap_owner`)
  - `src/agentic_tooling/commands/roadmap_cmd.py` (add optional planning flags `--owner`, `--priority`, `--coordination`, `--parallelizable/--no-parallelizable`, `--coordination-notes`, `--conflict-risk` to `atool roadmap add`; add read-only `--dev` and role-filtered output to `atool roadmap next`; pass `config`/roster context into `validate` and `render`)
  - `src/agentic_tooling/team_boundaries.py` (synchronize `docs/roadmap/roadmap.yaml` `owner` and re-render `ROADMAP.md` on `assign_feature()` and `unassign_feature()`)
  - `src/agentic_tooling/team_board.py` (resolve owner cleanly from `docs/team/features/<spec-id>.yaml` with fallback to `roadmap.yaml` `owner`; surface `priority`, `coordination`, `parallelizable`, `coordination_notes`, and merged `conflict_risks` in `build_team_board_data()`, `render_team_board_markdown()`, and `build_developer_view()`; include `actionable_next` and Lead-only `lead_overview` in `atool team my-work`)
  - `src/agentic_tooling/commands/team_cmd.py` (display enriched `actionable_next`, priority/coordination/conflict signals, and Lead overview cleanly in `atool team my-work` Rich output)
  - `src/agentic_tooling/brief.py` (role-filter `roadmap.next_eligible` in Team Mode and expose `actionable_next`, `my_assigned_specs`, `conflict_risks`, and Lead-only `team_distribution` / `unassigned_backlog` under `team` digest in `atool brief --json`)
  - `src/agentic_tooling/assets/core/templates/roadmap.yaml` (document optional Team Mode planning fields cleanly as comments)
  - `src/agentic_tooling/assets/core/skills/agentic-roadmap/SKILL.md` (add mandatory Team Mode Lead authorization gate and full collaborative conflict-minimized team roadmap authoring workflow; sync via `atool upgrade`)
  - `tests/test_team_roadmap.py` (**new** focused unit + CLI test suite verifying collaborative schema validation, `roadmap.yaml` ↔ `features/<spec-id>.yaml` owner sync, Team Mode vs. Individual Mode `ROADMAP.md` rendering, role-filtered `roadmap next` / `team my-work` / `brief`, and `/agentic-roadmap` adapter sync)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-004`, approved v2):
> "## 4. Team-Oriented Development Roadmap
>
> The roadmap generation process must also be upgraded to support team-based development.
>
> When the project is operating in Team Mode, the generated roadmap should be designed specifically for collaborative development rather than treating the project as a single-developer workflow.
>
> The roadmap must clearly identify:
>
> - All project features and their specifications.
> - Features assigned to the Lead Developer.
> - Features assigned to individual Developers.
> - Feature ownership and responsibilities.
> - Dependencies between features.
> - Development priorities.
> - Tasks that can be developed independently.
> - Tasks that require coordination with other team members.
> - Potential conflicts between concurrent development tasks.
>
> For example, if the team consists of one Lead Developer and two Developers, the roadmap should clearly distinguish which features belong to each team member.
>
> The Lead Developer should have their own assigned responsibilities, while Developers should only see their authorized implementation assignments as actionable tasks.
>
> The roadmap should also be structured to minimize code conflicts, overlapping responsibilities, duplicated implementations, and integration problems."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Optional Collaborative Planning Metadata in `docs/roadmap/roadmap.yaml` (`src/agentic_tooling/roadmap.py` & `commands/roadmap_cmd.py`):**
   - Define canonical constants:
     - `VALID_SPEC_PRIORITIES: tuple[str, ...] = ("critical", "high", "medium", "low")` (rank order: `critical=0`, `high=1`, `medium=2`, `low=3`, unset=`4`).
     - `VALID_SPEC_COORDINATION: tuple[str, ...] = ("independent", "coordinated")`.
   - Extend `validate_roadmap_data(data, *, known_members: set[str] | None = None)` with strict validation of optional per-spec planning fields (all 100% optional so existing Individual Mode and v0.4.0 roadmaps remain valid):
     - `owner`: optional non-empty lowercase member handle matching `^[a-z0-9][a-z0-9_-]*$` (when `known_members` is provided and non-empty in Team Mode, reject unknown owners not present in `docs/team/roster.yaml`).
     - `priority`: optional string in `VALID_SPEC_PRIORITIES` (case-insensitive).
     - `coordination`: optional string in `VALID_SPEC_COORDINATION` (case-insensitive).
     - `parallelizable`: optional boolean (`isinstance(val, bool)` — reject strings/ints).
     - `coordination_notes`: optional string.
     - `conflict_risks`: optional list of strings (`list[str]`).
   - Add deterministic classification helper `resolve_spec_coordination(spec, assignment=None) -> tuple[str, bool]`:
     - Determines effective `(coordination_mode, parallelizable)`:
       - Uses explicit `spec["coordination"]` if present; otherwise infers `"independent"` if `parallelizable is True`, `"coordinated"` if `parallelizable is False`, or `"coordinated"` when any of `depends_on`, `conflict_risks`, `coordination_notes`, `consumes_contracts`, `provides_contracts`, `shared_resources_used`, or `integration_points` is non-empty (else `"independent"`).
       - Uses explicit `spec["parallelizable"]` if present; otherwise defaults to `True` when `coordination_mode == "independent"` else `False`.
   - Extend `add_change_spec()` and `atool roadmap add` CLI with optional flags:
     - `--owner`, `--priority`, `--coordination`, `--parallelizable/--no-parallelizable`, `--coordination-notes`, and repeatable `--conflict-risk`.
     - When `workflow.mode == "team"` and `--owner` is supplied to `atool roadmap add`, validate that the owner exists in `docs/team/roster.yaml` and sync an isolated `docs/team/features/<spec-id>.yaml` assignment cleanly if none exists yet.
   - Update `atool roadmap validate` to pass `known_members` from `docs/team/roster.yaml` when in Team Mode (if roster has members) so misspelled spec owners fail validation deterministically.

2. **Deterministic Owner & Assignment Synchronization (`roadmap.yaml` ↔ `docs/team/features/<spec-id>.yaml`):**
   - **Precedence Rule:** `docs/team/features/<spec-id>.yaml` remains authoritative for `owner`, `module`, `owned_paths`, `shared_resources_used`, `provides_contracts`, `consumes_contracts`, `db_schemas`, `migration_paths`, and `integration_points`; when no per-spec file exists (e.g., `lite` preset or newly authored `/agentic-roadmap`), `spec.get("owner")` in `docs/roadmap/roadmap.yaml` supplies the owner.
   - Add `sync_roadmap_owner(paths, config, spec_id, owner: str | None) -> bool` in `src/agentic_tooling/roadmap.py`:
     - Updates `spec["owner"] = owner` (or removes `owner` when `owner is None`) in `docs/roadmap/roadmap.yaml` if the file and `spec_id` exist, and re-renders `docs/roadmap/ROADMAP.md` cleanly.
   - Wire `sync_roadmap_owner()` into `assign_feature()` and `unassign_feature()` in `src/agentic_tooling/team_boundaries.py` so `roadmap.yaml`, `ROADMAP.md`, and `docs/team/features/<spec-id>.yaml` stay synchronized automatically.
   - Update `start_spec()` in `src/agentic_tooling/roadmap.py` and `build_team_board_data()` in `src/agentic_tooling/team_board.py` to resolve effective owner via `features/<spec-id>.yaml` first, falling back to `spec.get("owner")` in `roadmap.yaml` so `lite` preset owner-isolated parallelism, `atool team board`, and `atool team my-work` work consistently even before manual `atool team assign` calls.

3. **Team-Oriented `docs/roadmap/ROADMAP.md` Rendering (`src/agentic_tooling/roadmap.py`):**
   - Preserve `render_roadmap_markdown(data, team_context=None)` backward compatibility:
     - **Individual Mode (`team_context is None`):** Produces the exact clean solo roadmap with zero team sections (only rendering `- **Priority:**` if a solo user explicitly added `priority:` on a spec).
     - **Team Mode (`save_roadmap(paths, data, config=None)` automatically detects `workflow.mode == "team"` and supplies `team_context`):** Renders a collaborative roadmap containing:
       1. Header metadata showing `- **Workflow Mode:** \`team\` (preset: \`<preset>\`)` and `- **Lead Developer(s):** ...`.
       2. **`## Team Ownership & Responsibilities`** section:
          - **`### Lead Developer Responsibilities`:** Lists registered `lead` member(s) with their `responsibilities` (when set), plus a Markdown table of features assigned to Lead Developer(s) (`Spec`, `Title`, `Owner`, `Priority`, `Status`, `Depends On`, `Execution Mode`, `Conflict Risks`).
          - **`### Developer Assignments`:** Dedicated subsection per non-Lead member (`developer` / `shared-owner`) displaying their name, handle, role, `responsibilities`, and a Markdown table of ONLY their assigned features (or `_No features currently assigned._`).
          - **`### Unassigned Backlog (Lead Triage Required)`:** Table of active (`PLANNED`, `IN PROGRESS`, `BLOCKED`) specs with no owner, explicitly noting Lead assignment is required before Developers can start work.
       3. **`## Coordination & Conflict Risk Map`** section:
          - **`### Independent / Parallelizable Tasks`:** Active specs classified as `independent` (or `parallelizable: true` with no hard blockers) that can proceed concurrently across distinct owners.
          - **`### Tasks Requiring Coordination`:** Active specs classified as `coordinated` (explicitly or due to dependencies, contracts, shared resources, or coordination notes), listing `Spec`, `Owner`, `Depends On`, `Contracts / Shared`, and `Coordination Notes`.
          - **`### Potential Concurrent Conflict Risks`:** Unified list/table combining explicit `conflict_risks` from `roadmap.yaml` AND deterministic automatic conflict signals derived from `docs/team/features/*.yaml` / `architecture-map.yaml` (overlapping `owned_paths`, shared `shared_resources_used`, or shared `module`/`db_schemas` across concurrent non-terminal specs).
       4. **`## Phase Details`** (enriched per-spec metadata bullets in Team Mode):
          - `- **Owner:** \`<owner>\` (<role>)` or `_Unassigned (Lead triage required)_`
          - `- **Priority:** \`<priority>\`` (when set)
          - `- **Execution Mode:** \`<independent|coordinated>\` (parallelizable: \`yes|no\`)` + optional `- **Coordination Notes:** ...`
          - `- **Conflict Risks:** ...` (when present)

4. **Role- and Authorization-Aware Actionable Views (`atool roadmap next`, `atool team my-work`, `atool brief --json`):**
   - **`atool roadmap next [--dev <id>] [--json]` (`roadmap.py` + `roadmap_cmd.py`):**
     - **Individual Mode:** Preserves exact existing behavior and JSON schema (`{"status": "ok", "next": nxt}`), with stable priority sorting within each phase when `priority` is present.
     - **Team Mode:**
       - Accepts read-only `--dev <id>` (resolving via `resolve_active_developer(paths, explicit_dev=dev)`).
       - Evaluates dependency readiness with Team Mode contract-first `analyze_feature_dependencies()` so specs whose upstream contracts are approved are recognized as actionable.
       - **Unresolved identity:** Emits `status: "warn"`, `exit_code: 2`, `next: None`, `eligible: []`, and clear identity setup hint (matching `atool team my-work`).
       - **Developer (`developer` / `shared-owner`):** Actionable `next` and `eligible` include **ONLY** `PLANNED` specs explicitly assigned to `actor.id` (never unassigned or other developers' specs). Also includes `in_progress_owned` and `blocked_owned` so Developers see why their actionable queue may be empty.
       - **Lead Developer (`lead`):** Sees full collaborative visibility: `lead_own_eligible` (their own ready specs), `team_eligible` (all ready specs across the team with owners), `unassigned_backlog` (unassigned active specs requiring assignment), and `next` (first Lead-owned ready spec if any, otherwise first team-wide ready spec).
   - **`atool team my-work [--dev <id>] [--json]` (`team_board.py` + `team_cmd.py`):**
     - Enriches each assigned feature row with `priority`, `coordination`, `parallelizable`, `coordination_notes`, and `conflict_risks` (explicit + auto-detected).
     - Adds `actionable_next` (only ready-to-start `PLANNED` specs explicitly assigned to `member.id`, priority-ordered within phases).
     - For `lead` actors only, includes `lead_overview` (`unassigned_backlog`, `team_distribution`, `all_conflict_risks`); for non-Lead Developers, strictly scopes `assigned_features` and `actionable_next` to `member.id` only.
   - **`atool brief --json` (`brief.py`):**
     - In Individual Mode: unchanged.
     - In Team Mode:
       - `roadmap.next_eligible` is role-filtered using the active developer (Developer sees only their own next authorized ready spec or `None`; Lead sees their own or team-wide next eligible spec; unresolved sees `None`).
       - Under `team`, includes `actionable_next`, `my_assigned_specs`, `conflict_risks`, and (when actor is a Lead) `team_distribution` and `unassigned_backlog`.

5. **Upgraded `/agentic-roadmap` Skill & Template (`assets/core/skills/agentic-roadmap/SKILL.md` + `assets/core/templates/roadmap.yaml`):**
   - Document optional Team Mode planning fields (`owner`, `priority`, `coordination`, `parallelizable`, `coordination_notes`, `conflict_risks`) as commented examples in `src/agentic_tooling/assets/core/templates/roadmap.yaml`.
   - Upgrade `src/agentic_tooling/assets/core/skills/agentic-roadmap/SKILL.md` with:
     - Mandatory Team Mode Lead authorization startup gate (`atool team authorize approve.project --json` + `atool check --phase roadmap --json`, blocking non-Lead Developers immediately with a clear explanation).
     - Dedicated **Team Mode Collaborative Roadmap Planning** instructions guiding the Lead Developer's AI agent to read `docs/team/roster.yaml`, `docs/team/guidelines.md`, and `docs/team/architecture-map.yaml`, assign Lead vs. per-Developer responsibilities cleanly, set `owner`/`priority`/`coordination`/`parallelizable`/`coordination_notes`/`conflict_risks`, minimize overlapping code/module conflict zones, and validate/render via `atool roadmap validate`, `atool roadmap render`, and `atool team assign` / `atool team board`.
   - Keep `SKILL.md` frontmatter compliant (kebab-case `name: agentic-roadmap`, single-line `description:`, integer `phase: 5`, Unix LF `\n`) and sync via `atool upgrade`.

### Out of Scope
- Multi-developer full E2E suite (`1 Lead + 2 Developers` end-to-end across all `BATCH-004` features), `README.md`, and bilingual `website/src/content/{en,fil}/` documentation updates — deferred to `FEAT-021`.
- Changing Individual Mode 5-status lifecycle or introducing any new runtime dependencies beyond `typer`, `rich`, `pyyaml`.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Extend `src/agentic_tooling/roadmap.py` with collaborative metadata validation (`owner`, `priority`, `coordination`, `parallelizable`, `coordination_notes`, `conflict_risks`), deterministic coordination/conflict-risk helpers, `sync_roadmap_owner()`, `get_eligible_specs()` / role-filtered `get_team_next_work()`, owner-fallback in `start_spec()`, and Team Mode `render_roadmap_markdown()` (preserving zero-noise Individual Mode rendering).
- [x] Task 2 — Update `src/agentic_tooling/commands/roadmap_cmd.py` (`atool roadmap add` optional planning flags, `atool roadmap validate` Team Mode roster owner check, `atool roadmap render` config-aware rendering, and `atool roadmap next --dev` role-filtered JSON + Rich output).
- [x] Task 3 — Wire bidirectional owner sync (`assign_feature` / `unassign_feature` → `sync_roadmap_owner`) in `src/agentic_tooling/team_boundaries.py`, enrich `src/agentic_tooling/team_board.py` & `src/agentic_tooling/commands/team_cmd.py` (`my-work` & `board` with `roadmap.yaml` owner fallback, `actionable_next`, `priority`/`coordination`/`conflict_risks`, and Lead-only `lead_overview`), and update `src/agentic_tooling/brief.py` with role-filtered `next_eligible` and collaborative team digest fields.
- [x] Task 4 — Upgrade `src/agentic_tooling/assets/core/templates/roadmap.yaml` and `src/agentic_tooling/assets/core/skills/agentic-roadmap/SKILL.md` for collaborative Team Mode planning + Lead authorization gate, and run `atool upgrade` to propagate to `.agentic/core/` and all compiled agent adapters with Unix LF line endings.
- [x] Task 5 — Add comprehensive tests in `tests/test_team_roadmap.py` covering collaborative schema validation, owner sync, Team Mode vs. Individual Mode `ROADMAP.md` rendering, auto-detected + explicit conflict risks, role-filtered `roadmap next` / `team my-work` / `brief --json` (Lead vs. Developer A vs. Developer B vs. unresolved identity), and `/agentic-roadmap` adapter compilation; run full `pytest` and `ruff check src tests`.

## 5. Acceptance Criteria
- [ ] `docs/roadmap/roadmap.yaml` validates and supports optional `owner`, `priority` (`critical|high|medium|low`), `coordination` (`independent|coordinated`), `parallelizable` (`bool`), `coordination_notes`, and `conflict_risks` fields, with `atool team assign` / `unassign` and `atool roadmap add --owner` keeping `roadmap.yaml` and isolated `docs/team/features/<spec-id>.yaml` synchronized while Individual Mode remains backward-compatible.
- [ ] `atool roadmap render` in Team Mode generates `docs/roadmap/ROADMAP.md` clearly displaying Lead Developer responsibilities, per-Developer assigned feature tables, unassigned backlog, priorities, dependencies, independent vs. coordination-required tasks, and explicit + auto-detected concurrent conflict risks, while Individual Mode `ROADMAP.md` renders with zero team noise.
- [ ] `atool roadmap next [--dev <id>] [--json]`, `atool team my-work [--dev <id>] [--json]`, and `atool brief --json` are role- and authorization-aware: Developers see ONLY their explicitly assigned authorized tasks as actionable work (never unassigned or other developers' specs), Leads see both their own responsibilities and full team distribution/unassigned backlog, and unresolved identities fail safely with actionable guidance.
- [ ] `/agentic-roadmap` skill enforces the Team Mode Lead authorization gate and instructs collaborative conflict-minimized roadmap authoring, compiling cleanly across all 6 adapters (including Antigravity workflows with Unix LF).
- [ ] Dedicated tests in `tests/test_team_roadmap.py`, full `uv run pytest`, and `uv run ruff check src tests` pass with zero regressions.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
