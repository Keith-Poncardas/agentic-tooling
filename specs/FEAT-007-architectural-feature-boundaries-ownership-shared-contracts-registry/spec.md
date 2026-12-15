---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T13:01:28Z'
upstream_hashes:
  project_context: d7b2f05055cb5fda298a66b142da723c26e0b8ac136c32bb2e8be6fc81afb001
---

# Feature Specification (Fast-Track): FEAT-007 — Architectural Feature Boundaries, Ownership & Shared Contracts Registry

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-007` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-002` approved v2)
- **Roadmap Phase:** `TEAM-MODE` (*Optional Multi-Developer & Team Development Mode*)
- **Depends On:** `FEAT-006` (`IMPLEMENTED`)
- **Project Context Delta:** None (already covered by `docs/context/project-context.md` v3 & `ADR-007`).
- **Database Delta:** None (`workflow.database.enabled: false` in `agentic-tooling`; supports DB schema & migration ownership validation for target projects).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/team_boundaries.py` (new pure-Python domain module for `architecture-map.yaml`, `contracts/<id>.md`, `features/<spec-id>.yaml`, path/glob overlap engine, and `validate_team_boundaries()`)
  - `src/agentic_tooling/team.py` (extend `ensure_team_workspace()` to optionally scaffold starter `architecture-map.yaml` non-destructively)
  - `src/agentic_tooling/commands/team_cmd.py` (add `atool team contract new|list`, `atool team assign`, `atool team unassign`, `atool team validate`, and enrich `atool team status`)
  - `src/agentic_tooling/assets/core/templates/contract.md` (new canonical starter template for cross-feature contract documents)
  - `tests/test_team_boundaries_and_contracts.py` (new comprehensive test suite)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-002`, approved v2):
> "### 2. Feature Isolation and Task Distribution
> In Team Mode, the tool must provide a structured way to divide project requirements and implementation tasks among developers without creating conflicts... Each developer should have clearly defined responsibilities, implementation boundaries, and dependencies. The tool must ensure that one developer's implementation does not unintentionally interfere with another developer's assigned features.
>
> ### 3. Conflict Prevention and Feature Independence
> The tool should establish clear boundaries between features before implementation begins. It should account for:
> - Feature ownership and responsibility assignments.
> - Separation of concerns between modules and features.
> - Shared components, services, utilities, and resources.
> - API contracts and integration points between features.
> - Database schema ownership and potential migration conflicts.
> - Dependencies between features.
> - File and directory ownership where appropriate.
> - Integration requirements to ensure independently developed features work together.
>
> **Most importantly, task distribution must happen at the architectural and specification level, not simply by splitting a list of coding tasks.**"

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Hybrid Low-Conflict Canonical Team Schemas (`src/agentic_tooling/team_boundaries.py`):**
   - **A. Architectural Boundary & Shared Resource Map (`docs/team/architecture-map.yaml`):**
     - `metadata`: `artifact: architecture-map`, `status: draft | approved`, `version: int`, `updated_at: ISO-UTC`, `upstream_hashes: dict[str, str]`.
     - `modules`: list of architectural module boundaries:
       - `id` (unique lowercase slug `^[a-z0-9][a-z0-9_-]*$`)
       - `name` (non-empty display title)
       - `owner` (developer/squad ID from `docs/team/roster.yaml`)
       - `responsibilities` (`list[str]`, optional)
       - `paths` (`list[str]`, POSIX file/directory globs owned by the module)
       - `db_schemas` (`list[str]`, optional tables/collections/schemas owned)
       - `migration_paths` (`list[str]`, optional DB migration file/directory globs owned)
       - `provides_contracts` (`list[str]`, optional contract IDs provided)
       - `consumes_contracts` (`list[str]`, optional contract IDs consumed)
     - `shared_resources`: list of shared components, services, utilities, or schemas:
       - `id` (unique lowercase slug)
       - `kind`: `"component" | "service" | "utility" | "resource" | "schema"`
       - `name` (non-empty display title)
       - `owner` (valid member ID from `roster.yaml`, e.g., `lead` or `shared-owner`)
       - `paths` (`list[str]`, non-empty POSIX file/directory globs)
       - `foundation_spec` (`str`, optional prerequisite roadmap spec ID)
       - `contract` (`str`, optional contract ID in `docs/team/contracts/<id>.md`)
       - `read_only_for_consumers` (`bool`, default `True`)
   - **B. Versioned Cross-Feature Contracts (`docs/team/contracts/<contract-id>.md`):**
     - Canonical starter template in `src/agentic_tooling/assets/core/templates/contract.md`.
     - Standard YAML frontmatter parsed/rendered via `agentic_tooling.frontmatter`:
       - `artifact: contract`, `id`, `kind` (`api | service | data | event | ui | schema`), `owner`, `provider_module` (optional), `consumers` (`list[str]`), `status` (`draft | approved`), `version`, `updated_at`, `upstream_hashes`.
     - Markdown body with structured sections (Overview, Interface/Schema Contract, Versioning & Compatibility, Integration Verification Expectations, and `## Open Questions & Ambiguities`).
   - **C. Isolated Per-Spec Feature Assignments (`docs/team/features/<spec-id>.yaml`):**
     - Keeps parallel developer assignments isolated in per-spec files to prevent Git merge conflicts.
     - Fields: `metadata` (`artifact: team-feature`, `spec_id`, `version`, `updated_at`), `spec_id`, `owner`, `module` (optional), `owned_paths` (`list[str]`), `shared_resources_used` (`list[str]`), `provides_contracts` (`list[str]`), `consumes_contracts` (`list[str]`), `db_schemas` (`list[str]`), `migration_paths` (`list[str]`), `integration_points` (`list[str]`).
   - All persisted YAML and Markdown files must be written with UTF-8 encoding and Unix LF (`\n`) line endings.

2. **Deterministic Path/Glob Overlap & Architectural Boundary Validator (`validate_team_boundaries()`):**
   - Pure Python POSIX path/glob overlap detector `paths_overlap(pattern_a: str, pattern_b: str) -> bool`:
     - Normalizes backslashes to `/` and strips leading `./`.
     - Accurately detects exact matches (`src/auth/**` vs `src/auth/**`), directory containment (`src/**` vs `src/auth/**`, `src/auth/**` vs `src/auth/service.py`), wildcard overlaps (`src/auth/*.py` vs `src/auth/**`), and treats disjoint sibling paths (`src/auth/**` vs `src/users/**`) as non-overlapping.
   - `BoundaryFinding(level, code, message, hint, items)` and `TeamValidationReport(valid, exit_code, findings, summary)`.
   - Deterministic checks run by `validate_team_boundaries(paths, config)`:
     1. `unknown_owner` (`error`): Any `owner` in `architecture-map.yaml`, `contracts/*.md`, or `features/*.yaml` missing from `docs/team/roster.yaml`.
     2. `module_path_overlap` (`error`): Overlapping `paths` between two distinct modules in `architecture-map.yaml`.
     3. `feature_path_overlap` (`error`): Overlapping `owned_paths` between two active (non-`IMPLEMENTED`, non-`INTEGRATION COMPLETED`, non-`SUPERSEDED`) feature assignments owned by different developers.
     4. `shared_path_collision` (`error`): Module `paths` or feature `owned_paths` overlapping a `shared_resources` path owned by a different owner.
     5. `db_schema_conflict` (`error`): Duplicate `db_schemas` ownership claimed across two distinct modules or two active feature assignments with different owners.
     6. `db_migration_path_overlap` (`error`): Overlapping `migration_paths` across distinct modules or active feature assignments with different owners.
     7. `unowned_shared_resource` / `empty_shared_resource_paths` / `unknown_shared_resource` / `unknown_foundation_spec` (`error`): Shared resource integrity and governance validation.
     8. `missing_contract` (`error`): Any contract ID listed in `provides_contracts`, `consumes_contracts`, or `shared_resources[].contract` lacking a matching `docs/team/contracts/<id>.md`.
     9. `duplicate_contract_provider` (`error`): Two distinct modules or distinct active features claiming to provide the same contract ID.
     10. `invalid_contract_frontmatter` (`error`): Malformed or incomplete contract YAML frontmatter.
     11. `unapproved_consumed_contract` (`warn`): A module or feature consumes a contract whose `status` is still `draft` or still contains unchecked `- [ ]` open questions.
     12. `unknown_roadmap_spec` / `unknown_module` (`error`): Feature assignment references a spec ID not in `docs/roadmap/roadmap.yaml` (when roadmap exists) or a module ID not in `architecture-map.yaml`.
   - Exit codes: `0` = valid with 0 warnings, `2` = valid with warnings only, `1` = one or more `error` findings.

3. **Non-Destructive Scaffolding & CLI Subcommands (`src/agentic_tooling/commands/team_cmd.py`):**
   - Update `ensure_team_workspace(paths)` so it also creates a starter `docs/team/architecture-map.yaml` if absent (never overwriting an existing file; Individual Mode still creates zero `docs/team/` files).
   - Add `atool team contract` subgroup:
     - `atool team contract new <contract_id> --owner <member_id> [--kind api|service|data|event|ui|schema] [--provider <module_id>] [--consumer <module_or_spec> ...] [--title "<title>"] [--json]`: creates `docs/team/contracts/<contract_id>.md` (`status: draft`, validated owner, rejects duplicate IDs).
     - `atool team contract list [--status draft|approved] [--owner <member_id>] [--json]`: lists all contracts with status, version, owner, provider, consumers, and unresolved ambiguity count.
   - Add `atool team assign <spec_id> --owner <member_id> [--module <module_id>] [--path <glob> ...] [--shared <res_id> ...] [--provides <contract_id> ...] [--consumes <contract_id> ...] [--db-schema <name> ...] [--migration-path <glob> ...] [--integration-point <text> ...] [--force] [--json]`:
     - Requires Team Mode (`workflow.mode == "team"`), valid `spec_id` in `roadmap.yaml`, and valid `owner` in `roster.yaml`.
     - If `--module <module_id>` is supplied, validates it exists in `architecture-map.yaml` and automatically inherits its `paths`, `db_schemas`, `migration_paths`, `provides_contracts`, and `consumes_contracts` when those explicit CLI options are omitted.
     - Pre-validates boundary/ownership/DB/contract conflicts before saving `docs/team/features/<spec_id>.yaml`; blocks on error findings unless `--force`, and surfaces warnings (e.g., draft consumed contract) clearly in output.
   - Add `atool team unassign <spec_id> [--json]`: removes `docs/team/features/<spec_id>.yaml` (errors cleanly if not assigned).
   - Add `atool team validate [--json]`: runs `validate_team_boundaries(paths, config)` and outputs Rich findings table or structured JSON with exit code `0`, `2`, or `1`.
   - Enrich `atool team status --json` with workspace & architecture summary counts (`architecture_map_exists`, `modules_count`, `shared_resources_count`, `contracts_total`, `contracts_approved`, `assigned_features_count`).

### Out of Scope (Handled in Subsequent Queued Specs)
- Cross-feature dependency graph unlocking (`atool roadmap start` contract-first checks), `atool approve architecture-map|contract`, `atool check` SHA-256 contract/map drift, and working-tree/diff boundary enforcement guards (`FEAT-008`)
- `PENDING INTEGRATION` / `INTEGRATION COMPLETED` roadmap statuses, `specs/<id>/integration.md`, `atool team integrate`, `atool team board`, `atool team my-work`, and `atool brief --json` team digest (`FEAT-009`)
- Dynamic `team-workflow` adapter rule, `/agentic-team` skill, SDD skill hooks, and full `README.md` operating guide (`FEAT-010`)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Create `src/agentic_tooling/assets/core/templates/contract.md` canonical starter template for cross-feature contracts (UTF-8 LF).
- [x] Task 2 — Create `src/agentic_tooling/team_boundaries.py` implementing `architecture-map.yaml`, `contracts/<id>.md`, and `features/<spec-id>.yaml` schemas, load/save/CRUD helpers, POSIX glob `paths_overlap()`, and `validate_team_boundaries()` with all 12 deterministic checks.
- [x] Task 3 — Update `ensure_team_workspace()` in `src/agentic_tooling/team.py` to non-destructively scaffold starter `docs/team/architecture-map.yaml` when absent (preserving Individual Mode zero-overhead).
- [x] Task 4 — Extend `src/agentic_tooling/commands/team_cmd.py` with `atool team contract new|list`, `atool team assign`, `atool team unassign`, `atool team validate`, and enriched `atool team status` (Rich + `--json` output, exit codes `0`/`1`/`2`).
- [x] Task 5 — Write comprehensive isolated tests in `tests/test_team_boundaries_and_contracts.py` covering starter scaffolding, contract creation/listing/frontmatter validation, module/feature path overlaps, shared resource path collisions, DB schema & migration path conflicts, duplicate contract providers, missing/draft consumed contracts, `atool team assign` (with module inheritance, conflict blocking, and `--force`), `atool team unassign`, and `atool team validate` exit codes (`0`/`2`/`1`).

## 5. Acceptance Criteria
- [ ] Canonical `docs/team/` schemas store `architecture-map.yaml` (modules, shared resources, DB schemas/migrations), `contracts/<id>.md` (YAML frontmatter + contract body), and isolated per-spec `features/<spec-id>.yaml` with UTF-8 LF line endings, while Individual Mode still creates zero `docs/team/` files.
- [ ] `atool team contract new|list` creates and lists versioned contracts under `docs/team/contracts/<id>.md`, validating owners against `roster.yaml` and rejecting duplicate contract IDs.
- [ ] `atool team validate --json` deterministically detects unknown owners, overlapping module/feature file globs, shared-resource path collisions, conflicting DB schemas & migration paths, unowned shared primitives, duplicate contract providers, missing contract files (exit `1`), and draft/ambiguous consumed contracts (exit `2`), passing cleanly (exit `0`) when boundaries and contracts are valid and approved.
- [ ] `atool team assign` validates Team Mode, roadmap spec existence, roster membership, module inheritance, ownership boundaries, and contract existence before persisting `docs/team/features/<spec-id>.yaml`, blocking conflicting assignments unless `--force` is passed.
- [ ] All existing tests plus `tests/test_team_boundaries_and_contracts.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
