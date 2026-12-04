---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-04T10:52:30Z'
upstream_hashes:
  project_context: 7696f6d84fc8ae61040e05db78acc7b073ce0ec7bae6ca45d4aa0c704dbf0162
---

# Feature Specification (Fast-Track): FEAT-001 — Opt-In Git Workflow Config, Repository Guard Rails & Preflight

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-001` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-001` approved v2)
- **Roadmap Phase:** `GIT-WORKFLOW` (*Optional Git Workflow & Release Management*)
- **Depends On:** None
- **Project Context Delta:** Deferred until final `GIT-WORKFLOW` completion or `project-context` approval (`docs/context/project-context.md` currently `status: draft`).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/config.py` (`default_config`, `validate_config`, `SUPPORTED_GIT_STRATEGIES`, `SUPPORTED_GIT_MERGE_MODES`)
  - `src/agentic_tooling/git_utils.py` (deterministic repository inspection & guard-rail preflight engine)
  - `src/agentic_tooling/commands/git_cmd.py` (new Typer subcommand group `atool git` with `status` and `preflight`)
  - `src/agentic_tooling/cli.py` (register `git_app` under `atool git`)
  - `tests/test_day2_changes.py` (update default `feature_branch_prefix` expectation if standardized to `feature/`, plus preserve test verifying existing custom `feat/` is retained)
  - `tests/test_git_guardrails.py` (new comprehensive test suite)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-001`, approved v2):
> "Add an optional **Git Workflow & Release Management Rules** feature to the tooling... Implement guard rails such as: Check whether the current directory is inside a valid Git repository; Check whether the repository has an initialized Git history; Detect whether a remote repository is configured; Verify that the expected remote (such as `origin`) exists before attempting to push; Check the current branch and working tree status; Detect uncommitted changes before switching branches or merging; Never assume that a GitHub repository or remote already exists; Distinguish between local-only Git workflows and remote-connected workflows; If the repository is local-only, allow local development, branching, and committing without requiring a remote; Only execute remote operations when the remote is properly configured; Provide clear, actionable error messages instead of failing halfway through a workflow."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Opt-In Configuration Schema (`workflow.git` & `commands.deploy_*` in `.agentic/config.yaml`):**
   - Extend `default_config()` and `validate_config()` in `src/agentic_tooling/config.py`:
     - `workflow.git.enabled`: `bool` (default `False` — 100% opt-in; existing projects remain unaffected unless explicitly enabled)
     - `workflow.git.strategy`: `"gitflow" | "github-flow"` (default `"gitflow"`)
     - `workflow.git.production_branch`: `str` (default `"main"`)
     - `workflow.git.development_branch`: `str` (default `"develop"`)
     - `workflow.git.branch_per_spec`: `bool` (default `False`, preserved)
     - `workflow.git.branch_prefix`: `str` (default `"spec/"`, preserved)
     - `workflow.git.feature_branch_prefix`: `str` (default `"feature/"`; existing projects with `"feat/"` in `.agentic/config.yaml` retain `"feat/"` untouched on `load_config` / `migrate_config_file`)
     - `workflow.git.fix_branch_prefix`: `str` (default `"fix/"`, preserved)
     - `workflow.git.refactor_branch_prefix`: `str` (default `"refactor/"`)
     - `workflow.git.hotfix_branch_prefix`: `str` (default `"hotfix/"`)
     - `workflow.git.remote`: `str` (default `"origin"`)
     - `workflow.git.merge_mode`: `"local" | "pr"` (default `"local"`)
     - `workflow.git.tag_prefix`: `str` (default `"v"`)
     - `workflow.git.changelog`: `bool` (default `True`)
     - `workflow.git.version_files`: `list[str]` (default `[]` — auto-detect manifests when empty)
     - `workflow.git.deploy`: `{"auto_deploy": False}`
     - `commands.deploy_dev`: `str` (default `""`)
     - `commands.deploy_prod`: `str` (default `""`)
   - Non-destructive config upgrade via existing `migrate_config_file()` automatically populates newly added keys without overwriting any existing user settings (including saved `feature_branch_prefix: "feat/"`).
   - Validation rejects unsupported `workflow.git.strategy` or `workflow.git.merge_mode` with a clear `ConfigError`.

2. **Deterministic Git Repository Inspection & Guard-Rail Engine (`src/agentic_tooling/git_utils.py`):**
   - Pure Python stdlib `subprocess` wrappers with zero external dependencies and zero LLM calls.
   - `GitGuardFinding(level, code, message, hint)`: structured finding (`error` | `warn` | `info`) with an actionable remediation `hint`.
   - `GitRepoSnapshot` dataclass capturing:
     - `git_available: bool`
     - `is_repo: bool`
     - `repo_root: str | None`
     - `has_commits: bool` (distinguishes unborn `HEAD` / freshly `git init`'d repo with 0 commits from initialized history)
     - `current_branch: str | None` (handles detached `HEAD` cleanly via `is_detached_head: bool`)
     - `is_detached_head: bool`
     - `is_dirty: bool`
     - `staged_files: list[str]`, `unstaged_files: list[str]`, `untracked_files: list[str]`
     - `remotes: dict[str, str]` (remote name → fetch URL)
     - `expected_remote: str` (from `workflow.git.remote`, default `"origin"`)
     - `expected_remote_configured: bool`
     - `workflow_mode: str` (`"no-git"` | `"local-only"` | `"remote-connected"`)
     - `local_branches: list[str]`
     - `is_on_production_branch: bool`
     - `is_on_development_branch: bool`
   - `inspect_git_repo(root: Path, git_config: dict[str, Any] | None = None) -> GitRepoSnapshot`
   - `evaluate_git_preflight(snapshot: GitRepoSnapshot, *, require_repo: bool = True, require_commits: bool = False, require_clean: bool = False, require_remote: bool = False, remote_name: str | None = None, forbid_production_branch: bool = False, forbid_detached_head: bool = False) -> GitPreflightReport`:
     - Evaluates all requested guard rails deterministically before any Git mutation runs.
     - Never fails halfway: collects every failing check with a stable error `code` (`git_missing`, `not_a_git_repo`, `no_commits`, `dirty_working_tree`, `detached_head`, `missing_remote`, `on_production_branch`) and an actionable human `hint` (e.g., `Run 'git remote add origin <url>' or omit --push for local-only mode.`).
     - In local-only mode (`require_remote=False`, `expected_remote_configured=False`), emits an informational notice (`local_only_mode`) and passes cleanly (`ok=True`, exit code `0`) so local development, branching, and committing work without any remote.
     - When `require_remote=True` and the expected remote (e.g., `origin`) is missing, fails with `code="missing_remote"`, `ok=False`, and exit code `1`.

3. **CLI Command Group (`atool git status` & `atool git preflight`):**
   - Create `src/agentic_tooling/commands/git_cmd.py` exposing `git_app = typer.Typer(...)` registered as `app.add_typer(git_app, name="git")` in `src/agentic_tooling/cli.py`.
   - `atool git status [--json]`:
     - Works inside initialized `atool` projects (reading `.agentic/config.yaml`) and also falls back gracefully to default Git settings when run outside an initialized repo (reporting `git_workflow_enabled: false` clearly).
     - Displays Rich dashboard (or `--json` payload) showing Git workflow enabled state, strategy, branch roles, current branch, working-tree cleanliness, local-only vs remote-connected classification, configured remotes, and production-branch warning if currently checked out on `main`.
   - `atool git preflight [--remote <name>] [--require-commits] [--require-clean] [--require-remote] [--forbid-prod] [--forbid-detached] [--json]`:
     - Evaluates guard rails and returns exit code `0` when all requested guards pass, `1` when any blocking guard rail fails (with structured findings + remediation hints in Rich or JSON output).

### Out of Scope (Handled in Subsequent Queued Specs)
- Creating/switching branches (`atool git start` → `FEAT-002`)
- Conventional Commit creation (`atool git commit` → `FEAT-003`)
- SemVer calculation, merging, tagging, hotfixes, and releases (`FEAT-004`)
- Deployment prep, dynamic `git-workflow` adapter rule, and `/agentic-git` skill (`FEAT-005`)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Extend `workflow.git` and `commands.deploy_{dev,prod}` defaults and validation in `src/agentic_tooling/config.py`, ensuring existing `.agentic/config.yaml` files migrate non-destructively while keeping saved `feature_branch_prefix` values intact.
- [x] Task 2 — Implement `GitGuardFinding`, `GitRepoSnapshot`, `GitPreflightReport`, `inspect_git_repo()`, and `evaluate_git_preflight()` in `src/agentic_tooling/git_utils.py`.
- [x] Task 3 — Create `src/agentic_tooling/commands/git_cmd.py` (`atool git status` & `atool git preflight` with Rich + `--json` output) and register `git_app` in `src/agentic_tooling/cli.py`.
- [x] Task 4 — Add comprehensive tests in `tests/test_git_guardrails.py` (non-Git dir, unborn repo with 0 commits, local-only repo vs remote-connected repo, missing `origin` remote failure, dirty working tree detection, detached HEAD, production-branch guard, config migration & backward compatibility) and update `tests/test_day2_changes.py` for the standardized `feature/` default.

## 5. Acceptance Criteria
- [ ] `workflow.git.enabled` defaults to `false` and `atool upgrade` / `migrate_config_file()` adds all new `workflow.git.*` and `commands.deploy_*` keys non-destructively without overwriting existing user config values (including saved `feature_branch_prefix: "feat/"`).
- [ ] `atool git status --json` and `atool git preflight --json` accurately detect non-Git directories, unborn repositories (0 commits), dirty working trees (staged/unstaged/untracked), detached HEAD, current branch vs `production_branch`/`development_branch`, and configured remotes.
- [ ] Local-only repositories (no remote configured) report `workflow_mode: "local-only"` and pass `atool git preflight` (exit `0`) when `--require-remote` is not set.
- [ ] Requesting `--require-remote` when `origin` (or `--remote <name>`) is missing fails deterministically (exit `1`) with `code: "missing_remote"` and an actionable remediation hint.
- [ ] All existing tests + new `tests/test_git_guardrails.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
