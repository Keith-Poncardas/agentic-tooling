---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T12:27:18Z'
upstream_hashes:
  project_context: d7b2f05055cb5fda298a66b142da723c26e0b8ac136c32bb2e8be6fc81afb001
---

# Feature Specification (Fast-Track): FEAT-006 — Development Modes Config, Team Roster & Opt-In Mode Switching

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-006` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-002` approved v2)
- **Roadmap Phase:** `TEAM-MODE` (*Optional Multi-Developer & Team Development Mode*)
- **Depends On:** None
- **Project Context Delta:** Already applied and approved in `docs/context/project-context.md` (v3, hash `d7b2f050`) and ADR-007 in `.agentic/memory/decisions.md`.
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/config.py` (`SUPPORTED_WORKFLOW_MODES`, `SUPPORTED_BOUNDARY_ENFORCEMENTS`, `default_config`, `validate_config`, `_coerce_value` integer support)
  - `src/agentic_tooling/paths.py` (canonical `docs/team/` path properties on `ProjectPaths`)
  - `src/agentic_tooling/team.py` (new pure-Python team mode & roster domain module: `TeamError`, `TeamMember`, `DeveloperResolution`, roster load/save/validate/CRUD, workspace scaffolding, developer identity resolution)
  - `src/agentic_tooling/commands/team_cmd.py` (new Typer subcommand group `atool team` with `status`, `mode`, `init`, `whoami`, and `member add|list|remove`)
  - `src/agentic_tooling/commands/init_cmd.py` (add `--mode` / `--team` flags, interactive mode prompt defaulting to `individual`, conditional Team Mode scaffolding)
  - `src/agentic_tooling/commands/migrate_cmd.py` (add `--mode` / `--team` flags, interactive mode prompt defaulting to `individual`, conditional Team Mode scaffolding)
  - `src/agentic_tooling/cli.py` (register `team_app` under `atool team`)
  - `tests/test_team_mode_config_and_roster.py` (new comprehensive test suite covering config schema/migration, init/migrate Individual vs Team flows, roster CRUD/validation, developer resolution, and CLI `--json` contracts)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-002`, approved v2):
> "The tool should support both **individual development and collaborative team development**, with team collaboration being an optional mode that users can enable when initializing or configuring a project.
>
> ### 1. Development Modes
> The tool should offer two development modes:
> - **Individual Mode** – For solo developers who manage and implement all project features themselves.
> - **Team Mode** – For projects involving multiple developers or development teams, where responsibilities and implementation tasks are distributed among team members.
> Users should be able to choose their preferred mode. Team collaboration should not be mandatory...
> The team development functionality should be modular and optional, ensuring that Individual Mode remains lightweight and straightforward for solo developers."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Development Mode & Team Configuration Schema (`src/agentic_tooling/config.py`):**
   - Define `SUPPORTED_WORKFLOW_MODES: tuple[str, ...] = ("individual", "team")` and `SUPPORTED_BOUNDARY_ENFORCEMENTS: tuple[str, ...] = ("strict", "warn", "off")`.
   - Extend `default_config(...)` with optional `workflow_mode: str = "individual"` and add the following validated keys under `workflow`:
     - `workflow.mode`: `"individual" | "team"` (default `"individual"`).
     - `workflow.team.boundary_enforcement`: `"strict" | "warn" | "off"` (default `"warn"`).
     - `workflow.team.allow_parallel_across_owners`: `bool` (default `True`).
     - `workflow.team.max_active_per_developer`: `int` (default `1`, must be `>= 1`).
     - `workflow.team.require_integration_gate`: `bool` (default `True`).
     - `workflow.team.auto_branch_per_feature`: `bool` (default `True`).
   - Update `validate_config()` to normalize and validate `workflow.mode`, `workflow.team.boundary_enforcement`, booleans, and `workflow.team.max_active_per_developer >= 1` (raising `ConfigError` on invalid values).
   - Update `_coerce_value()` in `config.py` to coerce `int` config values (checking `bool` before `int` so booleans remain unaffected) so `atool config set workflow.team.max_active_per_developer 2` works deterministically.
   - Ensure `migrate_config_file()` / `atool upgrade` non-destructively populates `workflow.mode: "individual"` and `workflow.team.*` on existing repositories without altering any saved user settings.

2. **Canonical Team Workspace Paths (`src/agentic_tooling/paths.py`):**
   - Add read-only path properties on `ProjectPaths`:
     - `team_dir` → `docs/team`
     - `team_roster_file` → `docs/team/roster.yaml`
     - `team_architecture_map_file` → `docs/team/architecture-map.yaml`
     - `team_contracts_dir` → `docs/team/contracts`
     - `team_features_dir` → `docs/team/features`
     - `team_board_file` → `docs/team/BOARD.md`
   - **Zero-Overhead Individual Mode Guarantee:** `scaffold_project_directories()` must **not** create `docs/team/` when `workflow.mode == "individual"`.

3. **Git-Tracked Team Roster & Developer Identity Resolution (`src/agentic_tooling/team.py`):**
   - Pure Python stdlib + `pyyaml` module (zero LLM calls, zero new runtime dependencies).
   - `SUPPORTED_MEMBER_ROLES: tuple[str, ...] = ("lead", "developer", "shared-owner")`.
   - `TeamError(ValueError)` for invalid roster schemas, duplicate/unknown member IDs, invalid roles, or invalid handles.
   - `TeamMember` dataclass:
     - `id: str` (normalized lowercase slug matching `^[a-z0-9][a-z0-9_-]*$`, unique in roster)
     - `name: str` (non-empty display name)
     - `email: str = ""` (optional, trimmed)
     - `role: str = "developer"` (must be in `SUPPORTED_MEMBER_ROLES`)
     - `team: str = ""` (optional sub-team / squad label)
     - `to_dict() -> dict[str, Any]`
   - `DeveloperResolution` dataclass:
     - `resolved: bool`
     - `member: TeamMember | None`
     - `source: str` (`"flag"` | `"env"` | `"git-email"` | `"none"`)
     - `hint: str = ""`
     - `to_dict() -> dict[str, Any]`
   - `docs/team/roster.yaml` structure (always written UTF-8 with Unix LF `\n`):
     ```yaml
     metadata:
       artifact: team-roster
       version: 1
       updated_at: "2026-12-15T12:00:00Z"
     members: []
     ```
   - `ensure_team_workspace(paths: ProjectPaths, seed_from_git: bool = False) -> dict[str, Any]`:
     - Non-destructively creates `docs/team/`, `docs/team/contracts/`, `docs/team/features/`, and a starter `docs/team/roster.yaml` if absent (never overwrites existing files).
     - When `seed_from_git=True` and `roster.yaml` is newly created, optionally inspects `git config user.name` & `git config user.email` (safely ignoring missing `git` binary or unset values) and seeds an initial `lead` member if both name and email are available.
   - Roster CRUD functions: `load_roster()`, `save_roster()`, `validate_roster_data()`, `add_member()`, `remove_member()`, `list_members(role=..., team=...)`.
   - `resolve_active_developer(paths: ProjectPaths, explicit_dev: str | None = None, env: Mapping[str, str] | None = None) -> DeveloperResolution`:
     - Deterministic priority order:
       1. `explicit_dev` (`--dev <id>`): looks up exact ID in `roster.yaml` (raises `TeamError` with available IDs if not found).
       2. `ATOOL_DEVELOPER` environment variable: looks up ID in `roster.yaml` (raises `TeamError` if set to an unknown ID).
       3. `git config user.email` (safe subprocess call; gracefully returns `None` when Git is unavailable or not configured): case-insensitive match against `member.email` in `roster.yaml` (if multiple members share an email, emits `TeamError` asking for `--dev <id>`).
       4. Fallback: returns `DeveloperResolution(resolved=False, member=None, source="none", hint=...)`.

4. **`atool init` & `atool migrate` Mode Selection (`init_cmd.py`, `migrate_cmd.py`):**
   - Add `--mode <individual|team>` (`-m` not used to avoid collisions; `--mode` long option) and boolean shorthand `--team` to both `init_command` and `migrate_command`.
   - Reject conflicting `--mode individual --team` with exit code `1` and a clear error message.
   - Reject invalid `--mode <other>` via `ConfigError` / `fail()` with exit code `1`.
   - In interactive mode (when neither `--mode` nor `--team` is explicitly passed), prompt for development mode (`individual` or `team`, default `"individual"`).
   - Under `--non-interactive` / `-y`, defaults to `"individual"` unless `--mode team` or `--team` is passed.
   - When `workflow.mode == "team"`, call `ensure_team_workspace(paths)` non-destructively; when `workflow.mode == "individual"`, create zero `docs/team/` directories or files.
   - Include `"workflow_mode": config["workflow"]["mode"]` in the `--json` output of `atool init` and `atool migrate`, and show the selected development mode in Rich summary panels.

5. **CLI Command Group (`atool team`, `src/agentic_tooling/commands/team_cmd.py` & `cli.py`):**
   - Register `team_app = typer.Typer(...)` as `app.add_typer(team_app, name="team")` in `src/agentic_tooling/cli.py`, with nested `member_app` registered under `team_app.add_typer(member_app, name="member")`.
   - `atool team status [--dev <id>] [--json]`:
     - Displays `workflow.mode`, `workflow.team.*` settings, team workspace presence (`docs/team/`, `roster.yaml`), member count & role summary, and active developer resolution.
     - Works cleanly in both `individual` and `team` modes (in `individual` mode, clearly reports Individual Mode is active and gives the exact opt-in command `atool team mode team` / `atool team init`).
   - `atool team init [--seed-git/--no-seed-git] [--sync/--no-sync] [--json]`:
     - Switches `workflow.mode` to `"team"`, scaffolds `docs/team/` + `roster.yaml` non-destructively (default `--seed-git` seeds initial lead from Git identity only when creating a fresh `roster.yaml`), and runs `atool sync` (when `--sync` is true).
   - `atool team mode <individual|team> [--sync/--no-sync] [--json]`:
     - Switches `workflow.mode` in `.agentic/config.yaml` and validates; if switching to `team`, calls `ensure_team_workspace(paths)` non-destructively; if switching to `individual`, preserves any existing `docs/team/` artifacts untouched; runs `atool sync` when `--sync` is true.
   - `atool team whoami [--dev <id>] [--json]`:
     - Resolves active developer via `resolve_active_developer()` and prints member details + resolution source (or exit code `2` with actionable hint when unresolved, exit code `1` if an explicitly passed `--dev` / `ATOOL_DEVELOPER` is unknown).
   - `atool team member add <member_id> --name <name> [--role developer|lead|shared-owner] [--email <email>] [--team <squad>] [--json]`:
     - Auto-ensures `docs/team/roster.yaml` exists if in Team Mode (or fails with actionable hint if `workflow.mode == "individual"` and roster doesn't exist, guiding user to run `atool team init` first).
   - `atool team member list [--role <role>] [--team <squad>] [--json]`:
     - Lists roster members in a Rich table or structured JSON array.
   - `atool team member remove <member_id> [--json]`:
     - Removes member by ID (fails cleanly with exit code `1` if unknown).

### Out of Scope (Handled in Subsequent Queued Specs)
- `docs/team/architecture-map.yaml`, `docs/team/contracts/<id>.md`, `docs/team/features/<spec-id>.yaml`, `atool team validate`, and `atool team assign` (`FEAT-007`)
- Cross-feature dependency analysis, contract SHA-256 drift locks, boundary conflict guards, and owner-isolated parallel spec execution (`FEAT-008`)
- `PENDING INTEGRATION` / `INTEGRATION COMPLETED` roadmap statuses, `specs/<id>/integration.md`, `atool team integrate`, `atool team board`, `atool team my-work`, and `atool brief --json` team digest (`FEAT-009`)
- Dynamic `team-workflow` adapter rule, `/agentic-team` skill, SDD skill hooks, and `README.md` operating guide (`FEAT-010`)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Extend `src/agentic_tooling/config.py` with `SUPPORTED_WORKFLOW_MODES`, `SUPPORTED_BOUNDARY_ENFORCEMENTS`, `workflow.mode`, `workflow.team.*`, integer coercion in `_coerce_value()`, and validation/migration support.
- [x] Task 2 — Add canonical `docs/team/` path properties to `ProjectPaths` in `src/agentic_tooling/paths.py` without altering Individual Mode directory scaffolding.
- [x] Task 3 — Create `src/agentic_tooling/team.py` implementing `TeamError`, `TeamMember`, `DeveloperResolution`, `ensure_team_workspace()`, roster validation/CRUD (`docs/team/roster.yaml`), and deterministic developer identity resolution (`--dev` → `ATOOL_DEVELOPER` → `git config user.email`).
- [x] Task 4 — Create `src/agentic_tooling/commands/team_cmd.py` (`atool team status|init|mode|whoami` and `atool team member add|list|remove` with Rich + `--json` output) and register `team_app` in `src/agentic_tooling/cli.py`.
- [x] Task 5 — Add `--mode` / `--team` flags, interactive mode prompt (defaulting to `individual`), conditional Team Mode workspace scaffolding, and JSON/Rich mode reporting to `src/agentic_tooling/commands/init_cmd.py` and `src/agentic_tooling/commands/migrate_cmd.py`.
- [x] Task 6 — Write comprehensive isolated tests in `tests/test_team_mode_config_and_roster.py` covering config defaults/validation/int coercion/non-destructive `atool upgrade` migration, `atool init` & `atool migrate` Individual (zero `docs/team/`) vs Team Mode flows, roster CRUD & duplicate/invalid guards, developer identity resolution priority (`--dev`, `ATOOL_DEVELOPER`, `git config user.email`, non-Git fallback), and mode switching round-trips.

## 5. Acceptance Criteria
- [ ] `workflow.mode` defaults to `"individual"` and `atool upgrade` / `migrate_config_file()` non-destructively adds `workflow.mode` and all `workflow.team.*` defaults to existing `.agentic/config.yaml` files without overwriting saved settings.
- [ ] `atool config set` validates `workflow.mode` (`individual | team`), `workflow.team.boundary_enforcement` (`strict | warn | off`), and integer `workflow.team.max_active_per_developer >= 1`, rejecting invalid values with `ConfigError`.
- [ ] `atool init` and `atool migrate` support `--mode <individual|team>`, `--team`, and interactive mode selection (defaulting to `individual` under `-y`); Individual Mode creates zero `docs/team/` files while Team Mode scaffolds `docs/team/` and `docs/team/roster.yaml` non-destructively.
- [ ] `atool team init`, `atool team mode <individual|team>`, `atool team status --json`, `atool team whoami --json`, and `atool team member add|list|remove --json` work deterministically with Unix LF (`\n`) YAML output and preserve existing `docs/team/` files when switching back to `individual` mode.
- [ ] Active developer identity resolves strictly in priority order `--dev <id>` → `ATOOL_DEVELOPER` → `git config user.email` (gracefully handling non-Git directories and missing Git config), returning clear errors for unknown explicit/env IDs and exit code `2` when unresolved on `whoami`.
- [ ] All existing tests plus `tests/test_team_mode_config_and_roster.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
