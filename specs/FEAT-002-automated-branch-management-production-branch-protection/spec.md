---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-04T11:07:28Z'
upstream_hashes:
  project_context: 7696f6d84fc8ae61040e05db78acc7b073ce0ec7bae6ca45d4aa0c704dbf0162
---

# Feature Specification (Fast-Track): FEAT-002 — Automated Branch Management & Production Branch Protection

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-002` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-001` approved v2)
- **Roadmap Phase:** `GIT-WORKFLOW` (*Optional Git Workflow & Release Management*)
- **Depends On:** `FEAT-001` (`IMPLEMENTED`)
- **Project Context Delta:** None (covered under `BATCH-001` deferred surgical doc sync).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/git_utils.py` (add `SUPPORTED_WORK_TYPES`, `BranchStartResult`, `resolve_branch_plan()`, `start_work_branch()`, `ensure_integration_branch()`, and safe slugify helper)
  - `src/agentic_tooling/commands/git_cmd.py` (add `atool git start <work-type> <name>` and `atool git init-branches`)
  - `src/agentic_tooling/roadmap.py` (when `workflow.git.branch_per_spec` is `true` AND `workflow.git.enabled` is `true`, route `start_spec` branch creation through the safe branch manager so `develop`/`main` base rules and dirty-tree guards apply cleanly while remaining backward-compatible when `workflow.git.enabled` is `false`)
  - `tests/test_git_branching.py` (new comprehensive test suite)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-001`, approved v2):
> "1. **Automated Branch Management** — Automatically create the appropriate branch based on the type of work. Follow a consistent naming convention, such as: `feature/<feature-name>`, `fix/<issue-name>`, `refactor/<description>`, `hotfix/<issue-name>`. Maintain a clean separation between development and production branches. Never perform feature development directly on the production branch."
> Plus guard rails: "Check the current branch and working tree status. Detect uncommitted changes before switching branches or merging. If the repository is local-only, allow local development, branching, and committing without requiring a remote."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Work-Type Branch Naming & Base-Branch Resolution (`src/agentic_tooling/git_utils.py`):**
   - Support 4 canonical work types (`SUPPORTED_WORK_TYPES = ("feature", "fix", "refactor", "hotfix")`) plus optional `spec` alias for roadmap compatibility:
     - `feature` → `workflow.git.feature_branch_prefix` (default `feature/`, preserving any custom `feat/` in `.agentic/config.yaml`)
     - `fix` → `workflow.git.fix_branch_prefix` (default `fix/`)
     - `refactor` → `workflow.git.refactor_branch_prefix` (default `refactor/`)
     - `hotfix` → `workflow.git.hotfix_branch_prefix` (default `hotfix/`)
   - Sanitize `<name>` into a URL/Git-safe lowercase kebab-case slug (stripping leading/trailing hyphens and rejecting empty slugs or branch names colliding with `production_branch` / `development_branch`).
   - Resolve the required base branch deterministically according to `workflow.git.strategy`:
     - **`gitflow` (default):** `feature`, `fix`, and `refactor` root from `development_branch` (`develop`); `hotfix` ALWAYS roots from `production_branch` (`main`).
     - **`github-flow`:** All work types root from `production_branch` (`main`).
   - Auto-bootstrap `development_branch` (`develop`) cleanly from `production_branch` (`main`) when `strategy == "gitflow"` and `develop` does not yet exist locally (never touching remotes or losing commits), recording `bootstrapped_base_branch: true` in the result.

2. **Preflight-Guarded Branch Creation & Switching (`start_work_branch()`):**
   - Runs `inspect_git_repo()` + `evaluate_git_preflight(require_repo=True, require_commits=True, require_clean=True, forbid_detached_head=False)` BEFORE executing any `git checkout`:
     - Refuses to create/switch branches if not a Git repo (`not_a_git_repo`), unborn 0-commit repo (`no_commits`), or working tree has uncommitted staged/unstaged/untracked changes (`dirty_working_tree`).
     - Works 100% locally in `local-only` repositories (never requires `origin`).
   - If the target branch already exists locally: safely checks it out (`created=False`, `switched=True`) without overwriting or resetting it.
   - If the target branch does not exist: verifies base branch exists (bootstrapping `develop` from `main` in `gitflow` if needed; failing cleanly if `production_branch` itself is missing), then creates and checks out `<prefix><slug>` directly from `<base_branch>` (`git checkout -b <branch> <base_branch>`).
   - Never leaves the user on `production_branch` for feature/fix/refactor/hotfix work.
   - Supports optional `--from-branch <branch>` override (rejected if someone tries to target `production_branch` directly as the work branch name).

3. **CLI Commands (`src/agentic_tooling/commands/git_cmd.py`):**
   - `atool git start <work-type> <name> [--base <branch>] [--json]`:
     - Validates `work_type` (`feature | fix | refactor | hotfix`), runs guarded `start_work_branch()`, emits structured JSON (`branch`, `base_branch`, `work_type`, `created`, `bootstrapped_base_branch`, `workflow_mode`) or Rich summary panel.
     - Fails with exit code `1` and actionable guard-rail hints on dirty tree, unborn repo, invalid work type, or missing production branch.
   - `atool git init-branches [--json]`:
     - Ensures the configured development branch (`develop`) exists cleanly off `production_branch` (`main`) in `gitflow` mode (no-op in `github-flow` mode), guarded by preflight (`require_repo`, `require_commits`, `require_clean`).

4. **Safe `atool roadmap start` Integration (`src/agentic_tooling/roadmap.py`):**
   - When `workflow.git.branch_per_spec` is `true` AND `workflow.git.enabled` is `true`: `start_spec()` uses `start_work_branch()` (respecting dirty-tree guard and `develop`/`main` base branch rules, honoring custom `feature_branch_prefix` / `fix_branch_prefix` / `branch_prefix`).
   - When `workflow.git.enabled` is `false` (default): `start_spec()` keeps existing `ensure_spec_branch()` behavior unchanged for 100% backward compatibility.

### Out of Scope (Subsequent Queued Specs)
- Conventional Commit creation (`atool git commit` → `FEAT-003`)
- SemVer versioning, merging, hotfix back-merge, and releases (`FEAT-004`)
- Deployment prep, dynamic `git-workflow` adapter rule, and `/agentic-git` skill (`FEAT-005`)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Add `SUPPORTED_WORK_TYPES`, `BranchStartResult`, `resolve_branch_plan()`, `ensure_integration_branch()`, and `start_work_branch()` in `src/agentic_tooling/git_utils.py`.
- [x] Task 2 — Add `atool git start` and `atool git init-branches` commands (Rich + `--json`) in `src/agentic_tooling/commands/git_cmd.py`.
- [x] Task 3 — Wire `start_spec()` in `src/agentic_tooling/roadmap.py` to use `start_work_branch()` when both `workflow.git.enabled` and `workflow.git.branch_per_spec` are `true`, preserving legacy behavior when `workflow.git.enabled` is `false`.
- [x] Task 4 — Add comprehensive unit & CLI tests in `tests/test_git_branching.py` covering `gitflow` (`develop` auto-bootstrap, `feature/`/`fix/`/`refactor/` from `develop`, `hotfix/` from `main`), `github-flow`, custom `feat/` prefix preservation, dirty-tree blocking, unborn-repo blocking, local-only repo operation, existing branch checkout, `init-branches`, and `roadmap start` integration.

## 5. Acceptance Criteria
- [ ] `atool git start feature|fix|refactor <name>` roots from `develop` in `gitflow` mode (auto-bootstrapping `develop` from `main` if missing) or `main` in `github-flow` mode, while `atool git start hotfix <name>` always roots from `main`.
- [ ] `atool git start` refuses to switch/create branches when the working tree is dirty (`dirty_working_tree`), when the repo has 0 commits (`no_commits`), or when outside a Git repo (`not_a_git_repo`), and works cleanly in local-only repositories with zero remotes.
- [ ] Existing custom `workflow.git.feature_branch_prefix` (e.g., `feat/`) is honored by both `atool git start feature` and `atool roadmap start`.
- [ ] `atool git init-branches` cleanly creates `develop` from `main` in `gitflow` mode without modifying `main` or losing uncommitted work.
- [ ] All existing tests + new `tests/test_git_branching.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
