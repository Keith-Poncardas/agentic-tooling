# Verification Report: FEAT-017 — Team Workflow Presets, Governance Policy Config & Dynamic Enforcement Rules

## 1. Acceptance Criteria Audit
- [x] `workflow.team.preset` (`lite` | `standard` | `strict`) and all governance flags (`require_architecture_map`, `require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`) validate cleanly, support individual overrides, and migrate non-destructively via `atool upgrade` while preserving existing v0.4.0 Team Mode repos as `standard`. — *Evidence: `src/agentic_tooling/config.py` (`SUPPORTED_TEAM_PRESETS`, `TEAM_PRESET_PROFILES`, `default_config`, `validate_config`, `apply_team_preset`, `set_config_value`, `migrate_config_file`); verified by `tests/test_team_presets_and_governance_rules.py::test_team_preset_profiles_overrides_and_v04_migration` and `tests/test_team_mode_config_and_roster.py::test_workflow_mode_config_defaults_validation_int_coercion_and_migration`.*
- [x] `atool init --team`, `atool migrate --team`, `atool team init`, and `atool team preset <lite|standard|strict>` apply presets deterministically, scaffold `docs/team/guidelines.md` non-destructively, and skip `architecture-map.yaml` boilerplate in `lite` preset while preserving/scaffolding it in `standard`/`strict`. — *Evidence: `src/agentic_tooling/paths.py` (`team_guidelines_file`), `src/agentic_tooling/team.py` (`starter_team_guidelines_markdown`, `read_team_guidelines`, `ensure_team_workspace`), `src/agentic_tooling/brief.py`, `src/agentic_tooling/frontmatter.py`, `src/agentic_tooling/commands/team_cmd.py` (`team_init`, `team_preset_command`, `team_status`), `src/agentic_tooling/commands/init_cmd.py`, and `src/agentic_tooling/commands/migrate_cmd.py`; verified by `tests/test_team_presets_and_governance_rules.py::test_init_migrate_and_team_preset_cli_scaffolding_and_lite_check_cleanliness`.*
- [x] `atool sync` compiles the upgraded `team-workflow` rule (governance flags, Lead vs. Developer authority matrix, Feature Access vs. Authorization rule, and inline `docs/team/guidelines.md` content) across all 6 adapters (`AGENTS.md`, Antigravity, Claude, Cursor, Copilot, Gemini) with Unix LF endings in Team Mode, and auto-prunes cleanly with zero overhead in Individual Mode. — *Evidence: `src/agentic_tooling/adapters/__init__.py` (`_inject_dynamic_team_workflow_rule`); verified by `tests/test_team_presets_and_governance_rules.py::test_dynamic_team_workflow_rule_compiles_governance_and_guidelines_across_all_6_adapters` and `tests/test_team_rules_skill_and_e2e.py::test_dynamic_team_workflow_rule_compiles_across_all_adapters_and_prunes_in_individual_mode`.*
- [x] Full `pytest` suite and `ruff check src tests` pass with zero regressions. — *Evidence: `atool verify FEAT-017 --json` (`exit_code: 0`, 68 passed in 111.26s, `ruff check src tests`: `All checks passed!`).*

## 2. Design Compliance Audit *(UI-scoped specs only; mark N/A if non-UI)*
N/A — non-UI (`workflow.design.enabled: false`; Python CLI / adapter specification).

## 3. Automated Check Results (`atool verify FEAT-017`)
| Check | Command | Status | Notes |
|---|---|---|---|
| Test | `uv run pytest` | Passed (`0`) | 68 passed in 111.26s (`tests/test_team_presets_and_governance_rules.py` + full suite including wheel hygiene) |
| Lint | `uv run ruff check src tests` | Passed (`0`) | `All checks passed!` (0.113s) |
| Typecheck | *(not configured)* | Skipped (`0`) | `commands.typecheck` is empty in `.agentic/config.yaml` |
| Build | *(not configured)* | Skipped (`0`) | `commands.build` is empty in `.agentic/config.yaml` |

## 4. Risks & Follow-Ups
- Runtime CLI RBAC enforcement (`team_auth.py`), `/agentic-assign-team`, Team-Oriented Roadmap rendering, and bilingual docs website sync are scoped to `FEAT-018`–`FEAT-021` as planned in `BATCH-004`.

## 5. Developer Sign-Off
- **Confirmed by Developer:** Yes
- **Date:** 2026-12-17
