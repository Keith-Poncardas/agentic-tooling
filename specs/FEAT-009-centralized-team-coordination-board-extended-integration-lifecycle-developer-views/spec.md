---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T13:28:24Z'
upstream_hashes:
  project_context: d7b2f05055cb5fda298a66b142da723c26e0b8ac136c32bb2e8be6fc81afb001
---

# Feature Specification (Fast-Track): FEAT-009 — Centralized Team Coordination Board, Extended Integration Lifecycle & Developer Views

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-009` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-002` approved v2)
- **Roadmap Phase:** `TEAM-MODE` (*Optional Multi-Developer & Team Development Mode*)
- **Depends On:** `FEAT-006`, `FEAT-007`, `FEAT-008` (all `IMPLEMENTED`)
- **Project Context Delta:** None (already covered by `docs/context/project-context.md` v3 & `ADR-007`).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/assets/core/templates/integration.md` (new canonical starter template for `specs/<id>-<slug>/integration.md` verification gate)
  - `src/agentic_tooling/roadmap.py` (add `PENDING INTEGRATION` and `INTEGRATION COMPLETED` to `VALID_SPEC_STATUSES`, update `compute_phase_status`, `get_next_eligible_spec`, `complete_spec` Team Mode auto-routing, and backward-compatible `render_roadmap_markdown`)
  - `src/agentic_tooling/commands/roadmap_cmd.py` (pass `config` into `complete_spec` and display actual transitioned status `IMPLEMENTED` vs `PENDING INTEGRATION`)
  - `src/agentic_tooling/team_board.py` (new pure-Python module for `integrate_feature()`, `build_team_board_data()`, `render_team_board_markdown()`, `save_team_board()`, and `build_developer_view()`)
  - `src/agentic_tooling/commands/team_cmd.py` (add `atool team board`, `atool team my-work`, and `atool team integrate`)
  - `src/agentic_tooling/brief.py` (include Team Mode digest + `docs/team/` files in `recommended_read_order` when `workflow.mode == "team"`, keeping Individual Mode output lightweight)
  - `tests/test_team_board_and_integration.py` (new comprehensive test suite)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-002`, approved v2):
> "### 5. Team Coordination and Implementation Tracking
> The tool should provide a centralized way to track the development progress of all assigned features.
> It should distinguish between:
> - Not Started
> - In Progress
> - Implemented
> - Pending Integration
> - Integration Completed
> - Blocked
> It should also help developers understand which features are assigned to them, which shared components they can use, and which dependencies must be completed before their implementation can proceed."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Extended Team Mode Status Lifecycle (`src/agentic_tooling/roadmap.py` & `commands/roadmap_cmd.py`):**
   - Extend `VALID_SPEC_STATUSES` with `"PENDING INTEGRATION"` and `"INTEGRATION COMPLETED"` alongside `"PLANNED"`, `"IN PROGRESS"`, `"IMPLEMENTED"`, `"BLOCKED"`, and `"SUPERSEDED"`.
   - Update `compute_phase_status(specs)`:
     - Phase rolls up to `"IMPLEMENTED"` only when every non-`SUPERSEDED` spec is in `{"IMPLEMENTED", "INTEGRATION COMPLETED"}`.
     - Any `"PENDING INTEGRATION"` spec keeps the phase `"IN PROGRESS"` (never prematurely `"IMPLEMENTED"`).
     - Preserves exact existing Individual Mode behavior.
   - Update `get_next_eligible_spec(data)`:
     - Treats upstream dependencies in `{"IMPLEMENTED", "INTEGRATION COMPLETED"}` as satisfied.
   - Update `complete_spec(paths, spec_id, force=False, config=None)`:
     - Automatically loads `config` from `paths.config_file` if not explicitly passed and `paths.config_file.is_file()`.
     - **Individual Mode:** 100% unchanged — marks spec `"IMPLEMENTED"`.
     - **Team Mode (`workflow.mode == "team"` and `workflow.team.require_integration_gate` is `True`):**
       - Detects whether `<spec_id>` has cross-feature integration points (non-empty `depends_on`, OR another roadmap spec depends on `<spec_id>`, OR `docs/team/features/<spec_id>.yaml` declares non-empty `consumes_contracts`, `provides_contracts`, or `integration_points`).
       - If it has integration points → transitions to `"PENDING INTEGRATION"` (recording `implemented_at = now`).
       - If standalone (no integration points) → transitions to `"IMPLEMENTED"` (recording `completed_at = now`).
     - Update `roadmap_complete` in `commands/roadmap_cmd.py` to print the actual resulting `res.status` (`IMPLEMENTED` or `PENDING INTEGRATION`).
   - Update `render_roadmap_markdown(data)`:
     - Count both `"IMPLEMENTED"` and `"INTEGRATION COMPLETED"` as completed in overall progress percentage (`done/total_active`).
     - Include `PENDING INTEGRATION` and `INTEGRATION COMPLETED` rows in the summary status table **only** when either count is `> 0`, keeping Individual Mode `ROADMAP.md` clean and backward-compatible.
     - Render `integrated_at` / `implemented_at` timestamps when present and mark acceptance criteria `[x]` for `"IMPLEMENTED"`, `"PENDING INTEGRATION"`, and `"INTEGRATION COMPLETED"`.

2. **Explicit Integration Verification Gate (`src/agentic_tooling/assets/core/templates/integration.md` & `src/agentic_tooling/team_board.py`):**
   - Canonical starter template `src/agentic_tooling/assets/core/templates/integration.md` covering Contract Compatibility Audit, Cross-Feature Integration Evidence, Boundary & Drift Check, Automated Check Summary, and Developer Sign-Off (UTF-8 LF).
   - `integrate_feature(paths, config, spec_id, *, run_verify=True, force=False) -> IntegrationResult`:
     - Validates `<spec_id>` exists in `roadmap.yaml` and currently has status `"PENDING INTEGRATION"` or `"IMPLEMENTED"` (unless `force`).
     - Unless `force`:
       1. Verifies all upstream `depends_on` specs are in `{"IMPLEMENTED", "INTEGRATION COMPLETED"}` (enforcing clean bottom-up integration order).
       2. Verifies `specs/<spec_id>-*/integration.md` exists, contains zero unchecked `- [ ]` boxes, and contains at least one verified `- [x]` criterion.
       3. Verifies zero upstream contract or architecture-map drift via `check_project_state(paths, config, phase="verify", spec_id=spec_id)` (blocking on `upstream_drift`, `unapproved_contract`, `missing_contract`).
       4. When `run_verify=True`, executes configured verification checks via `run_configured_checks(paths.root, config.get("commands", {}))` and blocks if any check fails.
     - Transitions `<spec_id>` to `"INTEGRATION COMPLETED"`, records `integrated_at = now` (and `completed_at = now` if unset), saves `roadmap.yaml` + renders `ROADMAP.md`, and regenerates `docs/team/BOARD.md`.

3. **Centralized Team Coordination Board (`docs/team/BOARD.md`) & Developer Views (`src/agentic_tooling/team_board.py`):**
   - Status display mapping:
     - `PLANNED` → `Not Started`
     - `IN PROGRESS` → `In Progress`
     - `IMPLEMENTED` → `Implemented`
     - `PENDING INTEGRATION` → `Pending Integration`
     - `INTEGRATION COMPLETED` → `Integration Completed`
     - `BLOCKED` → `Blocked`
     - `SUPERSEDED` → `Superseded`
   - `build_team_board_data(paths, config)` deterministically aggregates `roadmap.yaml`, `docs/team/roster.yaml`, `docs/team/architecture-map.yaml`, `docs/team/contracts/*.md`, and all `docs/team/features/*.yaml` files into:
     - `status_counts` (all 6 active states + `SUPERSEDED`)
     - `features`: list of per-feature entries (`spec_id`, `title`, `phase_id`, `status`, `display_status`, `owner`, `module`, `depends_on`, `can_start`, `blocking_reasons`, `owned_paths`, `provides_contracts`, `consumes_contracts`, `shared_resources_used`, `integration_points`)
     - `by_developer`: per-member breakdown of assigned features + unassigned list
     - `integration_queue`: `PENDING INTEGRATION` features annotated with `ready_to_integrate` (`bool`) and unmet upstream integration dependencies
     - `shared_resources`: all declared shared components/services/utilities with `id`, `kind`, `name`, `owner`, `foundation_spec`, `foundation_status`, `available_for_use` (`bool`), `contract`, `paths`
   - `render_team_board_markdown(board_data) -> str` & `save_team_board(paths, config) -> Path`:
     - Deterministically writes UTF-8 LF `docs/team/BOARD.md` with Status Summary, Feature Coordination Matrix, Integration Queue, Shared Resources Catalog, and Developer Workload sections.
   - `build_developer_view(paths, config, *, explicit_dev=None)`:
     - Resolves active developer via `resolve_active_developer()` (`--dev` → `ATOOL_DEVELOPER` → `git config user.email`).
     - Returns the developer's `assigned_features` (with status, `can_start`, blocking dependencies, owned paths, integration readiness), `available_shared_resources`, `relevant_contracts` (provided & consumed with status/path), and `blocking_dependencies`.

4. **CLI Subcommands (`src/agentic_tooling/commands/team_cmd.py`) & `atool brief` Team Digest (`src/agentic_tooling/brief.py`):**
   - `atool team board [--render/--no-render] [--owner <id>] [--status <status>] [--json]`:
     - Aggregates team coordination board, writes `docs/team/BOARD.md` when `--render` (default `True` in Team Mode), optionally filters displayed rows by `--owner` or `--status`, and prints Rich dashboard or structured JSON.
   - `atool team my-work [--dev <id>] [--json]`:
     - Displays the resolved developer's assigned features, consumable shared resources, relevant contracts, and blocking dependencies (exits `2` if developer unresolved, `1` if explicit `--dev` unknown).
   - `atool team integrate <spec_id> [--skip-verify] [--force] [--json]`:
     - Runs `integrate_feature()` and prints confirmation or actionable blocking reasons (exit `0` on success, `1` on gate failure).
   - Extend `src/agentic_tooling/brief.py`:
     - Update `_collect_roadmap_digest()` to include `pending_integration` and `integration_completed` buckets alongside existing buckets.
     - When `workflow.mode == "team"`, attach a compact `"team"` digest (`roster_count`, `status_counts`, `pending_integration`, `shared_resources`, `contracts_summary`, `assigned_features_count`) and add existing `docs/team/architecture-map.yaml`, `docs/team/roster.yaml`, and `docs/team/BOARD.md` to `recommended_read_order` (omitted completely in Individual Mode).

### Out of Scope (Handled in Subsequent Queued Spec)
- Dynamic `team-workflow` adapter rule, `/agentic-team` core skill, conditional Team Mode hooks in existing SDD skills, and end-to-end `README.md` Team Mode operating guide (`FEAT-010`)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Create `src/agentic_tooling/assets/core/templates/integration.md` canonical integration verification template (UTF-8 LF).
- [x] Task 2 — Update `src/agentic_tooling/roadmap.py` and `src/agentic_tooling/commands/roadmap_cmd.py` with `PENDING INTEGRATION` & `INTEGRATION COMPLETED` statuses, phase rollups, Team Mode `complete_spec()` auto-routing, and backward-compatible `ROADMAP.md` rendering.
- [x] Task 3 — Create `src/agentic_tooling/team_board.py` implementing `integrate_feature()`, `build_team_board_data()`, `render_team_board_markdown()`, `save_team_board()`, and `build_developer_view()`.
- [x] Task 4 — Add `atool team board`, `atool team my-work`, and `atool team integrate` to `src/agentic_tooling/commands/team_cmd.py`, and add Team Mode digest + `recommended_read_order` entries to `src/agentic_tooling/brief.py`.
- [x] Task 5 — Write comprehensive isolated tests in `tests/test_team_board_and_integration.py` covering all 6 Team Mode statuses & Individual Mode 5-status backward compatibility, `complete_spec` auto-routing to `PENDING INTEGRATION` vs standalone `IMPLEMENTED`, `atool team integrate` gate enforcement (`integration.md`, `atool verify`, contract drift, upstream deps, `--force`), `atool team board` + generated `docs/team/BOARD.md` (Unix LF), `atool team my-work`, and `atool brief --json` Team vs Individual mode output.

## 5. Acceptance Criteria
- [ ] Team Mode tracks all 6 active states (`PLANNED` / Not Started, `IN PROGRESS`, `IMPLEMENTED`, `PENDING INTEGRATION`, `INTEGRATION COMPLETED`, `BLOCKED`) in `roadmap.yaml` with accurate phase rollups, while Individual Mode remains strictly backward-compatible (completing directly to `IMPLEMENTED` with unchanged `ROADMAP.md` summary table).
- [ ] In Team Mode (`require_integration_gate: true`), `atool roadmap complete <id>` automatically transitions specs with dependencies/contracts/integration points to `PENDING INTEGRATION`, while standalone specs complete to `IMPLEMENTED`.
- [ ] `atool team integrate <id>` enforces `specs/<id>/integration.md` (all `- [x]`, zero `- [ ]`), passing configured `atool verify` checks, zero upstream contract/architecture-map drift, and completed upstream dependencies before marking `<id>` `INTEGRATION COMPLETED` and updating `ROADMAP.md` + `docs/team/BOARD.md`.
- [ ] `atool team board`, `atool team my-work`, generated `docs/team/BOARD.md` (UTF-8 LF), and `atool brief --json` (Team Mode only) accurately show developer assignments, consumable shared components (with foundation readiness), contracts, integration queue, and blocking dependencies.
- [ ] All existing tests plus `tests/test_team_board_and_integration.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
