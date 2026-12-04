# Verification Report: FEAT-001 — Opt-In Git Workflow Config, Repository Guard Rails & Preflight

## 1. Acceptance Criteria Audit
- [x] `workflow.git.enabled` defaults to `false` and `atool upgrade` / `migrate_config_file()` adds all new `workflow.git.*` and `commands.deploy_*` keys non-destructively without overwriting existing user config values (including saved `feature_branch_prefix: "feat/"`). — *Evidence: `src/agentic_tooling/config.py` (`default_config`, `validate_config`, `migrate_config_file`), verified by `tests/test_git_guardrails.py::test_git_workflow_config_defaults_validation_and_backward_compat_migration` and `tests/test_day2_changes.py::test_existing_project_sync_detects_upgrade_and_migrates_config_safely`.*
- [x] `atool git status --json` and `atool git preflight --json` accurately detect non-Git directories, unborn repositories (0 commits), dirty working trees (staged/unstaged/untracked), detached HEAD, current branch vs `production_branch`/`development_branch`, and configured remotes. — *Evidence: `src/agentic_tooling/git_utils.py` (`inspect_git_repo`, `evaluate_git_preflight`), `src/agentic_tooling/commands/git_cmd.py` (`git_status`, `git_preflight`), verified by `tests/test_git_guardrails.py::test_git_status_and_preflight_on_non_git_and_unborn_repo` and `test_git_preflight_guards_dirty_tree_prod_branch_and_detached_head`.*
- [x] Local-only repositories (no remote configured) report `workflow_mode: "local-only"` and pass `atool git preflight` (exit `0`) when `--require-remote` is not set. — *Evidence: `src/agentic_tooling/git_utils.py` (`evaluate_git_preflight` `local_only_mode`), verified by `tests/test_git_guardrails.py::test_git_preflight_distinguishes_local_only_and_remote_connected_repos`.*
- [x] Requesting `--require-remote` when `origin` (or `--remote <name>`) is missing fails deterministically (exit `1`) with `code: "missing_remote"` and an actionable remediation hint. — *Evidence: `src/agentic_tooling/git_utils.py` (`missing_remote` guard finding + `git remote add <remote> <repo-url>` hint), verified by `tests/test_git_guardrails.py::test_git_preflight_distinguishes_local_only_and_remote_connected_repos`.*
- [x] All existing tests + new `tests/test_git_guardrails.py` pass under `pytest` and `ruff check src tests` reports 0 errors. — *Evidence: `atool verify FEAT-001 --json` passed (`35 passed in 18.47s`, `All checks passed!`).*

## 2. Design Compliance Audit *(UI-scoped specs only; mark N/A if non-UI)*
N/A — non-UI (`workflow.design.enabled: false`; CLI-only specification).

## 3. Automated Check Results (`atool verify FEAT-001`)
| Check | Command | Status | Notes |
|---|---|---|---|
| Test | `uv run pytest` | **PASSED** (`exit 0`) | 35 passed in 18.47s (duration: 18.97s) |
| Lint | `uv run ruff check src tests` | **PASSED** (`exit 0`) | `All checks passed!` (0 errors, duration: 0.10s) |
| Typecheck | *(not configured)* | Skipped | Empty in `.agentic/config.yaml` |
| Build | *(not configured)* | Skipped | Empty in `.agentic/config.yaml` |

## 4. Developer Sign-Off
- **Confirmed by Developer:** Yes
- **Date:** 2026-12-04
