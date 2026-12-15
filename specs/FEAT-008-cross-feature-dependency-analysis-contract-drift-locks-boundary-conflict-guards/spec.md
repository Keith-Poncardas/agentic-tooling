---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T13:13:15Z'
upstream_hashes:
  project_context: d7b2f05055cb5fda298a66b142da723c26e0b8ac136c32bb2e8be6fc81afb001
---

# Feature Specification (Fast-Track): FEAT-008 — Cross-Feature Dependency Analysis, Contract Drift Locks & Boundary Conflict Guards

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-008` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-002` approved v2)
- **Roadmap Phase:** `TEAM-MODE` (*Optional Multi-Developer & Team Development Mode*)
- **Depends On:** `FEAT-006` (`IMPLEMENTED`), `FEAT-007` (`IMPLEMENTED`)
- **Project Context Delta:** None (already covered by `docs/context/project-context.md` v3 & `ADR-007`).
- **Database Delta:** None (`workflow.database.enabled: false`; enforces DB migration boundary guards for target projects).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/frontmatter.py` (add `architecture-map` & `contract` to `VALID_ARTIFACTS`, `read_architecture_map_artifact()`, `approve_artifact()` support with Hard Ambiguity Gate on contracts, SHA-256 contract/architecture-map drift detection in `check_project_state()`, and contract hash recording on Team Mode `spec` approval)
  - `src/agentic_tooling/commands/check_cmd.py` (update `atool approve` help text for `architecture-map` & `contract`)
  - `src/agentic_tooling/team_guards.py` (new pure-Python module for `analyze_feature_dependencies()` and `check_boundary_violations()` with configurable `strict | warn | off` enforcement)
  - `src/agentic_tooling/roadmap.py` (update `start_spec()` for Team Mode owner-isolated parallel specs, `max_active_per_developer`, active boundary-overlap guard, contract-first dependency unlocking, and optional `workflow.git` auto-branch coordination — preserving Individual Mode 100% unchanged)
  - `src/agentic_tooling/commands/team_cmd.py` (add `atool team deps <spec_id>` and `atool team check <spec_id>`)
  - `tests/test_team_guards_and_drift.py` (new comprehensive test suite)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-002`, approved v2):
> "### 4. Cross-Feature Dependency and Integration Management
> The tool must also identify dependencies between features before tasks are assigned.
> For example, if Feature B depends on Feature A, the tool should recognize this relationship and establish the necessary implementation order, shared contracts, or integration requirements.
> It should prevent situations where:
> - A developer implements a feature based on outdated assumptions.
> - Two developers independently implement conflicting versions of the same functionality.
> - A required shared component is missing.
> - A feature depends on an API, service, or data structure that has not been defined.
> - Independently implemented features cannot integrate properly.
> - Important requirements are overlooked during task distribution."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Contract & Architecture-Map Approval + SHA-256 Drift Detection (`src/agentic_tooling/frontmatter.py`):**
   - Extend `VALID_ARTIFACTS` to include `"architecture-map"` and `"contract"`.
   - Add `read_architecture_map_artifact(path: Path) -> ArtifactState` hashing `{"modules": ..., "shared_resources": ...}` deterministically via `compute_payload_hash()`.
   - Extend `approve_artifact()`:
     - `atool approve architecture-map`: validates `docs/team/architecture-map.yaml` exists, bumps `version`, stamps `status: approved`, records current `upstream_hashes` (`project_context`, active `database`/`design`), writes UTF-8 LF.
     - `atool approve contract <contract-id>`: locates `docs/team/contracts/<contract-id>.md`, enforces the **Hard Ambiguity Gate** (rejects approval if unchecked `- [ ]` remains under `## Open Questions & Ambiguities` unless `--force`), preserves contract metadata fields (`artifact: contract`, `id`, `kind`, `owner`, `provider_module`, `consumers`), bumps `version`, stamps `status: approved`, records `upstream_hashes` (including `architecture_map` hash when present), writes UTF-8 LF.
     - When approving `spec` (`atool approve spec <spec-id>`) in **Team Mode** (`workflow.mode == "team"`), automatically record `architecture_map` hash (if `architecture-map.yaml` exists) and `contract:<id>` body hashes for every contract listed in `docs/team/features/<spec-id>.yaml` (`consumes_contracts` + `provides_contracts`) into `spec.md`'s `upstream_hashes`.
   - Extend `check_project_state()`:
     - Only inspects `architecture-map` and `contract:*` when `workflow.mode == "team"` (zero extra checks or warnings in Individual Mode).
     - Detects `upstream_drift` when `architecture-map.yaml` changes after a contract or active spec was approved, and when any consumed/provided `docs/team/contracts/<id>.md` body changes after an active (non-terminal) spec recorded its `contract:<id>` hash.
     - During `plan`, `implement`, or `verify` for a `--spec <spec-id>` in Team Mode, checks every contract in `consumes_contracts` (from `docs/team/features/<spec-id>.yaml`) and emits a `warn` finding (`unapproved_contract` or `missing_contract`) if any consumed contract is missing, `draft`, or still has unresolved open questions, plus checks `contract:<id>` hash drift against the spec's recorded `upstream_hashes`.

2. **Cross-Feature Dependency Analysis & Contract-First Unlocking (`src/agentic_tooling/team_guards.py`):**
   - `DependencyStatus(dep_id, status, mode, shared_contracts, blocking_reason, hint)` where `mode` is `"satisfied" | "contract_ready" | "blocked"`.
   - `DependencyAnalysisReport(spec_id, owner, can_start, dependencies, missing_contracts, unapproved_contracts, missing_foundation_specs, hints)`.
   - `analyze_feature_dependencies(paths, config, spec_id)`:
     - Reads `roadmap.yaml`, `docs/team/features/<spec-id>.yaml` (if assigned), `docs/team/architecture-map.yaml`, and `docs/team/contracts/*.md`.
     - For every `dep_id` in `spec.depends_on`:
       - If `dep_id` status is `IMPLEMENTED` or `INTEGRATION COMPLETED` → `mode = "satisfied"`.
       - Else, if in Team Mode and the target spec (or its module) consumes one or more contracts provided by `dep_id` (or `dep_id`'s module) AND every such shared contract exists, has `status == "approved"`, and has `0` unresolved ambiguities → `mode = "contract_ready"` (unlocking **contract-first parallel development**!).
       - Else → `mode = "blocked"` with an actionable explanation (missing contract, draft/ambiguous contract, or incomplete upstream spec).
     - Checks all `consumes_contracts` of the target spec: flags any missing (`missing_contracts`) or draft/ambiguous (`unapproved_contracts`) contract as blocking start.
     - Checks all `shared_resources_used`: if a shared resource declares a `foundation_spec` whose roadmap status is not `IMPLEMENTED` / `INTEGRATION COMPLETED`, adds it to `missing_foundation_specs` (blocking start so developers never build against missing shared primitives).
     - `can_start` is `True` iff all dependencies are `satisfied` or `contract_ready`, `missing_contracts` is empty, `unapproved_contracts` is empty, and `missing_foundation_specs` is empty.

3. **Owner-Isolated Parallel Spec Execution & Contract-First Start (`src/agentic_tooling/roadmap.py`):**
   - **Individual Mode (`workflow.mode == "individual"`):** 100% preserved unchanged (sequential lock, strict `depends_on == IMPLEMENTED` check).
   - **Team Mode (`workflow.mode == "team"`):**
     - **Owner-Isolated Parallelism:** When `workflow.team.allow_parallel_across_owners` is `True` (default) and the target spec has an assigned `owner` in `docs/team/features/<spec-id>.yaml`:
       - Allows distinct owners to hold `IN PROGRESS` specs concurrently without requiring `--allow-parallel`.
       - Enforces `workflow.team.max_active_per_developer` (default `1`) per owner unless `--allow-parallel` or `--force` is passed.
       - Rejects starting a spec whose `owned_paths`, `db_schemas`, or `migration_paths` overlap any other currently `IN PROGRESS` spec owned by a different developer (unless `--force`).
       - If a spec is unassigned in Team Mode, falls back to standard sequential lock unless `--allow-parallel` / `--force` is passed.
     - **Contract-First Dependency Unlocking:** Uses `analyze_feature_dependencies()` when `not force`: allows starting when `can_start == True` (even if an upstream dependency is still `PLANNED`/`IN PROGRESS`, provided shared contracts are approved and foundation specs are complete), and fails with clear actionable details when blocked by draft/missing contracts, missing foundation specs, or incomplete dependencies.
     - **Optional Git Auto-Branch Coordination:** When `workflow.mode == "team"`, `workflow.git.enabled` is `True`, `workflow.team.auto_branch_per_feature` is `True`, and the project is a Git repo with commits (`is_git_repo` + `has_commits`), `start_spec()` invokes `start_work_branch()` cleanly (never breaking non-Git or unborn repos).

4. **Working-Tree / Changed-File Boundary Conflict Guard (`src/agentic_tooling/team_guards.py`):**
   - `BoundaryViolation(level, code, file_path, message, hint)` and `BoundaryGuardReport(spec_id, owner, policy, context, ok, exit_code, checked_files, violations, contract_drift)`.
   - `check_boundary_violations(paths, config, spec_id, *, changed_files: list[str] | None = None, context: str = "dev", override: bool = False)`:
     - Collects changed files from `changed_files` if provided, else from `inspect_git_repo(paths.root)` (`staged_files + unstaged_files + untracked_files`, empty in non-Git dirs).
     - Ignores canonical SDD tracking files (`docs/roadmap/**`, `docs/team/features/<spec-id>.yaml`, `specs/<spec-id>-*/**`, `.agentic/memory/**`).
     - Detects violations against the assigned spec's boundaries:
       1. `other_developer_boundary_violation`: file matches another active feature's `owned_paths` or another owner's module `paths`.
       2. `shared_resource_unauthorized_edit`: file matches a `shared_resources` path whose owner differs from the spec's owner (unless spec is that resource's `foundation_spec` OR the spec owner holds role `lead` or `shared-owner` in `docs/team/roster.yaml`).
       3. `db_migration_boundary_violation`: file matches another owner's `migration_paths`.
       4. `outside_declared_boundary`: spec declares non-empty `owned_paths` and a modified file falls outside `owned_paths` and `migration_paths` (and is not an ignored SDD artifact).
     - Enforces `workflow.team.boundary_enforcement` (`strict | warn | off`):
       - `"off"` → `ok=True`, `exit_code=0`.
       - `"warn"` (default) → on `context in {"dev", "check"}` emits soft gate (`exit_code=2`, `ok=False` unless `override=True`); on `context in {"verify", "integrate"}` enforces strict hard block (`exit_code=1`, `ok=False` unless `override=True`).
       - `"strict"` → always hard block (`exit_code=1`, `ok=False` unless `override=True`).

5. **CLI Subcommands (`src/agentic_tooling/commands/team_cmd.py` & `check_cmd.py`):**
   - `atool team deps <spec_id> [--json]`: runs `analyze_feature_dependencies()`, displaying Rich table or structured JSON (exit `0` if `can_start`, exit `2` if blocked).
   - `atool team check <spec_id> [--file <path> ...] [--context dev|verify|integrate] [--override] [--json]`: runs `check_boundary_violations()` + contract drift check for `<spec_id>` (exit `0` / `2` / `1` per enforcement policy).
   - Update `atool approve` CLI help text in `commands/check_cmd.py` to document `architecture-map` and `contract`.

### Out of Scope (Handled in Subsequent Queued Specs)
- `PENDING INTEGRATION` / `INTEGRATION COMPLETED` roadmap statuses, `specs/<id>/integration.md`, `atool team integrate`, `atool team board`, `atool team my-work`, and `atool brief --json` team digest (`FEAT-009`)
- Dynamic `team-workflow` adapter rule, `/agentic-team` skill, SDD skill hooks, and `README.md` operating guide (`FEAT-010`)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Extend `src/agentic_tooling/frontmatter.py` (`architecture-map` & `contract` approvals with Hard Ambiguity Gate, contract/map SHA-256 drift checks in Team Mode, contract hashes stamped on Team Mode `spec` approval) and update `atool approve` help text in `src/agentic_tooling/commands/check_cmd.py`.
- [x] Task 2 — Create `src/agentic_tooling/team_guards.py` implementing `analyze_feature_dependencies()` (contract-first readiness + foundation spec checks) and `check_boundary_violations()` (file/module/shared-resource/DB-migration conflict guards with configurable `strict | warn | off` enforcement).
- [x] Task 3 — Update `start_spec()` in `src/agentic_tooling/roadmap.py` for Team Mode owner-isolated parallel execution (`allow_parallel_across_owners`, `max_active_per_developer`, active boundary overlap check), contract-first dependency unlocking, and optional `workflow.git` auto-branching while keeping Individual Mode 100% unchanged.
- [x] Task 4 — Add `atool team deps <spec_id>` and `atool team check <spec_id>` subcommands to `src/agentic_tooling/commands/team_cmd.py` (Rich + `--json` output, exit codes `0`/`2`/`1`).
- [x] Task 5 — Write comprehensive isolated tests in `tests/test_team_guards_and_drift.py` covering `atool approve architecture-map` & `contract` (including Hard Ambiguity Gate), contract/map SHA-256 drift in `atool check`, contract-first parallel `atool roadmap start` vs blocking on draft/missing contracts & incomplete foundation specs, owner-isolated parallel `IN PROGRESS` specs & `max_active_per_developer`, working-tree/explicit `--file` boundary guards (`strict`/`warn`/`off` + `dev` vs `verify` + `--override` + shared-owner role), and Individual Mode zero-regression verification.

## 5. Acceptance Criteria
- [ ] `atool approve architecture-map` and `atool approve contract <id>` enforce the Hard Ambiguity Gate on contracts, bump versions, preserve contract frontmatter, and `atool check` detects SHA-256 drift on `architecture-map.yaml` and `docs/team/contracts/*.md` in Team Mode (with zero noise in Individual Mode).
- [ ] `atool team deps <spec_id> --json` and `atool roadmap start <spec_id>` unlock dependent features for contract-first parallel work once required shared contracts are approved (and required shared resource `foundation_spec` items are complete), while blocking undefined/draft contracts or missing shared primitives.
- [ ] In Team Mode, `atool roadmap start` permits distinct owners to run parallel `IN PROGRESS` specs without `--allow-parallel`, enforces `max_active_per_developer` per owner, and rejects overlapping active boundaries, while Individual Mode retains its sequential single-active-spec lock unchanged.
- [ ] `atool team check <spec_id> --json` detects edits crossing another developer's boundary, unauthorized edits to shared resources (allowing `lead`/`shared-owner` or the resource's `foundation_spec`), DB migration path collisions, and out-of-boundary edits, enforcing `workflow.team.boundary_enforcement` (`off` → `0`, `warn` → `2` on `dev` / `1` on `verify`, `strict` → `1`, overrideable via `--override`).
- [ ] All existing tests plus `tests/test_team_guards_and_drift.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
