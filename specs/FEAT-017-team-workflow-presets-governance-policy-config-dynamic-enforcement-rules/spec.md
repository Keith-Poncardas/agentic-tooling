---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-17T07:39:14Z'
upstream_hashes:
  project_context: a5d952ff3d953ce8627f0f7d9fb7ce658b86c4e8e0056babf73b70d3ba824d0e
---

# Feature Specification (Fast-Track): FEAT-017 — Team Workflow Presets, Governance Policy Config & Dynamic Enforcement Rules

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-017` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-004` approved v2)
- **Roadmap Phase:** `TEAM-GOVERNANCE` (*Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap*)
- **Depends On:** None
- **Project Context Delta:** Already applied and approved in `docs/context/project-context.md` (v5, hash `a5d952ff`) and ADR-009 in `.agentic/memory/decisions.md`.
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/config.py` (`SUPPORTED_TEAM_PRESETS`, `TEAM_PRESET_PROFILES`, `apply_team_preset()`, `default_config()`, `validate_config()`, `set_config_value()`, `migrate_config_file()`)
  - `src/agentic_tooling/paths.py` (`team_guidelines_file` property → `docs/team/guidelines.md`)
  - `src/agentic_tooling/team.py` (`ensure_team_workspace()` preset-aware scaffolding for `docs/team/guidelines.md` and conditional `architecture-map.yaml`, plus `read_team_guidelines()`)
  - `src/agentic_tooling/commands/team_cmd.py` (`atool team preset <lite|standard|strict>`, `--preset` option on `atool team init`, enhanced `atool team status` showing preset, governance policy flags, and `guidelines.md` state)
  - `src/agentic_tooling/commands/init_cmd.py` & `src/agentic_tooling/commands/migrate_cmd.py` (`--team-preset <lite|standard|strict>` flag + interactive preset prompt when Team Mode is selected)
  - `src/agentic_tooling/adapters/__init__.py` (upgrade `_inject_dynamic_team_workflow_rule(assets, config, paths)` to compile preset, governance permissions, Lead vs. Developer authority matrix, feature access vs. authorization rules, and optional `docs/team/guidelines.md` across all 6 adapters; auto-prune cleanly in Individual Mode)
  - `src/agentic_tooling/frontmatter.py` (respect `workflow.team.require_architecture_map` so `lite` teams without `architecture-map.yaml` get zero false-positive drift/approval findings)
  - `src/agentic_tooling/brief.py` (include `docs/team/guidelines.md` in `recommended_read_order` in Team Mode when present)
  - `tests/test_team_presets_and_governance_rules.py` (new test suite) + backward-compatibility updates in `tests/test_team_mode_config_and_roster.py`, `tests/test_team_board_and_integration.py`, and `tests/test_team_rules_skill_and_e2e.py` where `standard` preset integration gates are exercised.

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-004`, approved v2):
> "## 1. Configure the Team Workflow
>
> First, I should be able to configure the entire development workflow as a team.
>
> This includes defining:
> - Team members
> - Team roles and responsibilities
> - Development rules and restrictions
> - Feature assignment and ownership rules
> - Collaboration guidelines
> - Lead developer authority and permissions
>
> The team configuration should establish the rules that all AI agents must follow throughout the development process."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Progressive Team Presets & Governance Config Schema (`src/agentic_tooling/config.py`):**
   - Define `SUPPORTED_TEAM_PRESETS: tuple[str, ...] = ("lite", "standard", "strict")`.
   - Define `TEAM_PRESET_PROFILES: dict[str, dict[str, Any]]`:
     - **`lite`** *(default for new Team Mode setups — lightweight role-governed team workflow)*:
       - `boundary_enforcement`: `"warn"`
       - `allow_parallel_across_owners`: `True`
       - `max_active_per_developer`: `1`
       - `require_integration_gate`: `False`
       - `auto_branch_per_feature`: `False`
       - `require_architecture_map`: `False`
       - `require_lead`: `True`
       - `require_email`: `True`
       - `lead_only_completion`: `False`
       - `allow_dev_bug_draft`: `False`
     - **`standard`** *(full v0.4.0-compatible collaborative boundaries + contracts + integration gate + role governance)*:
       - `boundary_enforcement`: `"warn"`
       - `allow_parallel_across_owners`: `True`
       - `max_active_per_developer`: `1`
       - `require_integration_gate`: `True`
       - `auto_branch_per_feature`: `True`
       - `require_architecture_map`: `True`
       - `require_lead`: `True`
       - `require_email`: `True`
       - `lead_only_completion`: `False`
       - `allow_dev_bug_draft`: `False`
     - **`strict`** *(high-rigor governance with strict boundaries and Lead-only completion sign-off)*:
       - `boundary_enforcement`: `"strict"`
       - `allow_parallel_across_owners`: `True`
       - `max_active_per_developer`: `1`
       - `require_integration_gate`: `True`
       - `auto_branch_per_feature`: `True`
       - `require_architecture_map`: `True`
       - `require_lead`: `True`
       - `require_email`: `True`
       - `lead_only_completion`: `True`
       - `allow_dev_bug_draft`: `False`
   - Extend `default_config(..., team_preset: str = "lite")` so `workflow.team` includes `"preset"` plus all 10 keys above initialized from `TEAM_PRESET_PROFILES[preset]`.
   - Update `validate_config(data)`:
     - Validate `workflow.team.preset` against `SUPPORTED_TEAM_PRESETS` (raise `ConfigError` on unsupported value).
     - **Legacy v0.4.0 upgrade inference:** When `data["workflow"]["team"]` omits `"preset"` AND explicitly sets `require_integration_gate: true`, infer `"standard"` as the base profile so upgraded v0.4.0 repos retain `standard` behavior without silently altering any existing boolean/string flag. Otherwise default base profile to `"lite"`.
     - Overlay every explicitly provided key in `data["workflow"]["team"]` on top of the selected preset profile, validating `boundary_enforcement`, `max_active_per_developer >= 1`, and boolean governance flags (`require_architecture_map`, `require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`, `require_integration_gate`, `allow_parallel_across_owners`, `auto_branch_per_feature`).
   - Add `apply_team_preset(config: dict[str, Any], preset: str) -> dict[str, Any]` which validates `preset` and sets `workflow.team` to `{"preset": norm_preset, **TEAM_PRESET_PROFILES[norm_preset]}` (returning validated config).
   - Update `set_config_value(config, key, value)` so setting `workflow.team.preset` delegates to `apply_team_preset()` (updating all preset-managed flags cleanly in one deterministic step), while individual `workflow.team.<flag>` overrides remain supported via `atool config set`.
   - Verify `migrate_config_file()` (`atool upgrade`) non-destructively adds missing `workflow.team.*` keys without modifying any user-customized settings.

2. **Optional Team Collaboration Guidelines (`paths.py`, `team.py`, `brief.py`):**
   - Add `team_guidelines_file` property on `ProjectPaths` → `docs/team/guidelines.md`.
   - Add `starter_team_guidelines_markdown() -> str` and `read_team_guidelines(paths: ProjectPaths) -> str` in `src/agentic_tooling/team.py` (returns stripped body or `""` when absent/empty; never fails if missing).
   - Update `ensure_team_workspace(paths, seed_from_git=False, config=None)`:
     - Always create `docs/team/`, `docs/team/contracts/`, `docs/team/features/`, and starter `docs/team/roster.yaml` if absent.
     - Scaffold a concise, human-editable starter `docs/team/guidelines.md` (UTF-8, Unix LF `\n`) if absent (never overwriting an existing file).
     - Only scaffold starter `docs/team/architecture-map.yaml` when `require_architecture_map` is `True` (from `config["workflow"]["team"]`, defaulting to `False` when `config` is `lite`) — preserving any existing `architecture-map.yaml` untouched when switching presets or modes.
   - Update `build_project_brief()` in `src/agentic_tooling/brief.py` to include `docs/team/guidelines.md` in `recommended_read_order` in Team Mode when the file exists.

3. **CLI Preset & Policy Ergonomics (`commands/team_cmd.py`, `commands/init_cmd.py`, `commands/migrate_cmd.py`):**
   - Add `atool team preset <lite|standard|strict> [--sync/--no-sync] [--json]` subcommand:
     - Applies the requested preset via `apply_team_preset()`, saves `.agentic/config.yaml`, calls `ensure_team_workspace()` when `workflow.mode == "team"` (so upgrading from `lite` → `standard`/`strict` automatically scaffolds `architecture-map.yaml` if absent), and re-runs `sync_all_adapters()` when `--sync` is true.
   - Add `--preset <lite|standard|strict>` (default `"lite"`) option on `atool team init`.
   - Add `--team-preset <lite|standard|strict>` option on `atool init` and `atool migrate` (validated against `SUPPORTED_TEAM_PRESETS`, default `"lite"`; prompted interactively when Team Mode is chosen and `--team-preset` was not explicitly passed).
   - Update `atool team status [--dev <id>] [--json]` to report `preset`, `workspace.guidelines_exists`, `workspace.guidelines_path`, and all governance toggles in both JSON and Rich output.

4. **Upgraded Dynamic `team-workflow` Adapter Rules (`src/agentic_tooling/adapters/__init__.py`):**
   - Update `_inject_dynamic_team_workflow_rule(assets, config, paths)` (keeping `paths` optional for backward-compatible direct callers) so when `workflow.mode == "team"`, it compiles a clear, authoritative `team-workflow` rule across all 6 enabled adapters (`AGENTS.md`, Antigravity, Claude, Cursor, Copilot, Gemini) containing:
     1. **Team Governance Profile Summary:** Active `preset`, `boundary_enforcement`, `require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`, `require_architecture_map`, `require_integration_gate`, `allow_parallel_across_owners`, and `max_active_per_developer`.
     2. **Feature Access vs. Feature Authorization (Hard Rule):** Explicitly instructs every AI agent that repository/codebase read access does NOT grant implementation permission; agents MUST verify developer identity (`git config user.email` / `ATOOL_DEVELOPER`) and assignment authorization before creating features, drafting/modifying specs, claiming tasks, or writing code, and MUST refuse unauthorized actions with a clear explanation.
     3. **Lead Developer vs. Developer Authority Matrix:**
        - Lead Developer (`lead`): full authority over team roster (`/agentic-assign-team`), roadmap & feature creation, task assignment/reassignment, and project-wide approvals.
        - Developer (`developer` / `shared-owner`): strictly scoped to explicitly assigned specs (`spec`, `plan`, `implement`, `verify`, self-`block`); forbidden from creating features, claiming unassigned specs, or modifying specs/code owned by other developers; accurately reflects `lead_only_completion` and `allow_dev_bug_draft`.
     4. **Conditional Architecture & Integration Rules:** Include architecture-map, contract-first, and `PENDING INTEGRATION` / `specs/<id>/integration.md` rules cleanly when `require_architecture_map` / `require_integration_gate` are enabled, while keeping `lite` teams focused on role governance, roster, and per-spec ownership.
     5. **Team Collaboration Guidelines:** When `docs/team/guidelines.md` exists and has non-empty content, append its Markdown content under `## Team Collaboration Guidelines` inside the compiled `team-workflow` rule so every AI agent automatically sees custom team norms on every turn.
   - **Zero-Overhead Individual Mode Guarantee:** When `workflow.mode == "individual"`, `_inject_dynamic_team_workflow_rule()` emits nothing and `atool sync` auto-prunes any previously compiled `team-workflow` rule across all 6 adapters.

5. **Preset-Aware Gate Cleanliness (`src/agentic_tooling/frontmatter.py`):**
   - When `workflow.mode == "team"` and `workflow.team.require_architecture_map` is `False`, `check_project_state()` must not require `docs/team/architecture-map.yaml` to exist or be approved; when `architecture-map.yaml` IS present and `require_architecture_map` is `True`, preserve full v0.4.0 drift & approval checks unchanged.

### Out of Scope
- `/agentic-assign-team` skill and strict email/Lead roster validation (delivered in `FEAT-018`).
- Runtime CLI RBAC enforcement engine `team_auth.py` and SDD skill authorization hooks (delivered in `FEAT-019`).
- Team-Oriented Roadmap schema extensions and `ROADMAP.md` collaborative views (delivered in `FEAT-020`).
- Full README/bilingual docs website rewrite (delivered in `FEAT-021`).

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Extend `src/agentic_tooling/config.py` with `SUPPORTED_TEAM_PRESETS`, `TEAM_PRESET_PROFILES`, `apply_team_preset()`, preset-aware `default_config()` / `validate_config()` / `set_config_value()` / legacy v0.4.0 migration inference.
- [x] Task 2 — Add `team_guidelines_file` in `src/agentic_tooling/paths.py`, implement `starter_team_guidelines_markdown()`, `read_team_guidelines()`, and preset-aware `ensure_team_workspace()` in `src/agentic_tooling/team.py`, and include `guidelines.md` in `src/agentic_tooling/brief.py`.
- [x] Task 3 — Add `atool team preset`, `--preset` on `atool team init`, `--team-preset` on `atool init` & `atool migrate`, and expanded `atool team status` reporting across `team_cmd.py`, `init_cmd.py`, and `migrate_cmd.py`.
- [x] Task 4 — Upgrade `_inject_dynamic_team_workflow_rule()` in `src/agentic_tooling/adapters/__init__.py` to compile governance policy, Lead vs. Developer authority matrix, Feature Access vs. Authorization rules, conditional architecture/integration clauses, and `docs/team/guidelines.md` across all 6 adapters (auto-pruned in Individual Mode), and verify `frontmatter.py` respects `require_architecture_map`.
- [x] Task 5 — Add comprehensive unit/CLI tests in `tests/test_team_presets_and_governance_rules.py` and update existing v0.4.0 tests (`test_team_mode_config_and_roster.py`, `test_team_board_and_integration.py`, `test_team_rules_skill_and_e2e.py`) to pass `--team-preset standard` where full v0.4.0 integration-gate flows are verified; run full `pytest` and `ruff check src tests`.

## 5. Acceptance Criteria
- [ ] `workflow.team.preset` (`lite` | `standard` | `strict`) and all governance flags (`require_architecture_map`, `require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`) validate cleanly, support individual overrides, and migrate non-destructively via `atool upgrade` while preserving existing v0.4.0 Team Mode repos as `standard`.
- [ ] `atool init --team`, `atool migrate --team`, `atool team init`, and `atool team preset <lite|standard|strict>` apply presets deterministically, scaffold `docs/team/guidelines.md` non-destructively, and skip `architecture-map.yaml` boilerplate in `lite` preset while preserving/scaffolding it in `standard`/`strict`.
- [ ] `atool sync` compiles the upgraded `team-workflow` rule (governance flags, Lead vs. Developer authority matrix, Feature Access vs. Authorization rule, and inline `docs/team/guidelines.md` content) across all 6 adapters (`AGENTS.md`, Antigravity, Claude, Cursor, Copilot, Gemini) with Unix LF endings in Team Mode, and auto-prunes cleanly with zero overhead in Individual Mode.
- [ ] Full `pytest` suite and `ruff check src tests` pass with zero regressions.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
