---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-04T11:31:42Z'
upstream_hashes:
  project_context: 7696f6d84fc8ae61040e05db78acc7b073ce0ec7bae6ca45d4aa0c704dbf0162
---

# Feature Specification (Fast-Track): FEAT-004 — SemVer Versioning, Safe Merge Engine, Hotfix & Release Management

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-004` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-001` approved v2)
- **Roadmap Phase:** `GIT-WORKFLOW` (*Optional Git Workflow & Release Management*)
- **Depends On:** `FEAT-002` (`IMPLEMENTED`), `FEAT-003` (`IMPLEMENTED`)
- **Project Context Delta:** None (covered under `BATCH-001` deferred surgical doc sync).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/git_release.py` (**NEW** modular domain service for SemVer parsing/calculation, polyglot version-file syncing, `CHANGELOG.md` updates, safe merge + hotfix back-merge engine, PR mode helper, and guarded release/pre-release tagging + push)
  - `src/agentic_tooling/commands/git_cmd.py` (add `atool git version`, `atool git merge`, `atool git release`, and guarded `atool git push`)
  - `tests/test_git_release.py` (**NEW** comprehensive unit & end-to-end Git workflow test suite using real temp Git repos and bare remotes)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-001`, approved v2):
> "3. **Automated Versioning** — Follow Semantic Versioning (SemVer): `MAJOR.MINOR.PATCH`. Automatically determine the appropriate version increment based on the changes. Maintain consistent version tags and release history. Support development, pre-release, and production release workflows.
> 4. **Merge and Release Management** — Establish a proper development-to-production workflow. Automatically manage merging between the appropriate branches. Run relevant tests and validation before allowing merges. Prevent accidental merges into production. Handle merge conflicts safely without automatically overwriting or discarding existing changes. Support hotfix workflows for urgent production fixes."
> Resolved Decisions (#4, #5, #6, #7 in `BATCH-001`):
> - Strict full `atool verify` suite (`test`, `lint`, `typecheck`, `build`) before merges/releases with NO bypass on production.
> - Auto-detect & sync known version files (`pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION`, plus `workflow.git.version_files`) alongside annotated `v`-prefixed tags and default `CHANGELOG.md` generation (`workflow.git.changelog: true|false`).
> - Local `--no-ff` merges + guarded `--push` (blocked if remote missing), plus optional `workflow.git.merge_mode: pr` (`gh pr create` when `gh` is available).
> - Pre-releases (`v1.2.0-rc.1`, `-beta.1`, `-alpha.1`) tagged on `develop`, final production releases tagged on `main`.

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **SemVer Analysis & Version Calculation (`src/agentic_tooling/git_release.py`):**
   - `SemVer(major, minor, patch, prerelease=None)` with `parse_semver()`, `format(tag_prefix)`, and `bump(level, pre_id=None)`.
   - `analyze_next_version(root, git_config, *, bump="auto", pre_id=None)`:
     - Locates the latest SemVer tag matching `tag_prefix` (or falls back to version detected in manifests / `0.0.0` if no tags exist).
     - Reads commits since the last tag (`git log <last_tag>..HEAD --format=%H%x1f%B%x1e`) and classifies every Conventional Commit:
       - Any `breaking=True` (`!` or `BREAKING CHANGE:`) → `major`
       - Else any `feat` → `minor`
       - Else any `fix`, `perf`, `refactor`, or other commit → `patch`
       - If zero commits since last tag and `bump == "auto"` → reports `bump="none"` (no release needed unless explicit `--bump` is passed).
     - Handles pre-release increments cleanly (`1.2.0` + `--pre rc` → `1.3.0-rc.1`; `1.3.0-rc.1` + `--pre rc` → `1.3.0-rc.2`; `1.3.0-rc.2` without `--pre` → final `1.3.0`).
   - Polyglot version-file discovery & syncing (`sync_version_files(root, new_version, configured_files)`):
     - Auto-detects `pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION` (and `__init__.py` `__version__` if present in `src/*/__init__.py`) when `workflow.git.version_files` is empty, or updates the explicit list in `workflow.git.version_files`.
   - `CHANGELOG.md` updater (`update_changelog(root, version_tag, commits)`):
     - Prepends a clean dated Markdown release section grouped by Conventional Commit type (`Breaking Changes`, `Features`, `Bug Fixes`, `Performance & Refactoring`, `Other Changes`) idempotently without duplicating existing release headings.

2. **Safe Merge & Hotfix Engine (`merge_branch()` in `src/agentic_tooling/git_release.py`):**
   - Preflight guard rails: `require_repo=True`, `require_commits=True`, `require_clean=True`, `forbid_detached_head=True`.
   - Automatic target-branch routing when `--target` is omitted:
     - `feature/*`, `fix/*`, `refactor/*` → `develop` (in `gitflow`) or `main` (in `github-flow`)
     - `develop` → `main` (production merge)
     - `hotfix/*` → `main` (production merge) **PLUS automatic back-merge into `develop`** when `strategy == "gitflow"` and `develop` exists!
   - **Accidental Production Merge Prevention:**
     - Merging into `production_branch` (`main`) requires explicit `confirm_prod=True` (`--confirm-prod`); otherwise fails safely with `code="prod_merge_confirmation_required"` and clear hint before switching branches.
   - **Mandatory Pre-Merge Validation Gate:**
     - Runs full configured `run_configured_checks(root, commands, check_names=CHECK_ORDER)` (`test`, `lint`, `typecheck`, `build`).
     - If any check fails, aborts cleanly (`code="pre_merge_checks_failed"`) without performing any merge.
     - Zero bypass allowed for production merges (`--no-verify` / skip is not supported for prod).
   - **Safe Merge-Conflict Handling (Zero Data Loss):**
     - Runs `git merge --no-ff <source> -m "merge: ..."` on the target branch.
     - If merge fails due to conflicts: inspects conflicting files (`git diff --name-only --diff-filter=U`), immediately executes `git merge --abort` to leave the repository completely clean and untouched (never auto-overwriting or discarding work), switches back to the original branch, and returns `code="merge_conflict"` listing exact conflicting paths and manual resolution instructions!
   - **PR Mode (`workflow.git.merge_mode == "pr"` or `--pr`):**
     - Runs preflight with `require_remote=True`, pushes source branch to configured remote, and if `gh` CLI is installed creates a PR (or returns the exact `gh pr create ...` command when `gh` is absent / `--dry-run`).
   - **Guarded Remote Push (`--push`):**
     - Only executes `git push` when explicitly requested (`--push`) AND remote preflight (`require_remote=True`) passes — fails fast BEFORE mutating if `origin` is missing!

3. **Release & Pre-Release Manager (`prepare_release()` in `src/agentic_tooling/git_release.py`):**
   - Supports both **Pre-Releases (`--pre alpha|beta|rc`)** on `development_branch` (`develop`, or `main` in `github-flow`) and **Production Releases** on `production_branch` (`main`).
   - Production releases require explicit `--confirm-prod` (preventing accidental prod releases) and full passing `atool verify` checks.
   - In `gitflow` mode, if releasing to production from `develop` (or `develop` is ahead of `main`), safely merges `develop` → `main` first (using the exact same conflict-safe merge gate!).
   - Bumps detected/configured version files, updates `CHANGELOG.md` (unless `workflow.git.changelog: false` or `--no-changelog`), creates a standardized Conventional release commit (`chore(release): vX.Y.Z`), and creates an annotated Git tag (`git tag -a vX.Y.Z -m "Release vX.Y.Z"`).
   - Never auto-deploys (`FEAT-005` handles explicit `--deploy` prep); optionally pushes branch + tag only when `--push` is passed AND remote preflight passes.
   - Supports `--dry-run` (computes exact next version, files to sync, changelog preview, and tag without touching Git or disk).

4. **CLI Commands (`src/agentic_tooling/commands/git_cmd.py`):**
   - `atool git version [--bump auto|major|minor|patch] [--pre alpha|beta|rc] [--json]`
   - `atool git merge [--source <branch>] [--target <branch>] [--confirm-prod] [--delete-branch] [--push] [--pr] [--json]`
   - `atool git release [--bump auto|major|minor|patch] [--pre alpha|beta|rc] [--confirm-prod] [--no-changelog] [--push] [--dry-run] [--json]`
   - `atool git push [--remote <name>] [--tags] [--json]` (guarded remote push failing cleanly with `missing_remote` on local-only repos).

### Out of Scope (Next Spec `FEAT-005`)
- Deployment preparation (`atool git deploy-prep` & explicit `--deploy` execution)
- Dynamic `git-workflow` adapter rules across all 6 agents and `/agentic-git` core skill

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Create `src/agentic_tooling/git_release.py` implementing `SemVer`, Conventional Commit bump analyzer, polyglot version-file syncer, `CHANGELOG.md` updater, conflict-safe `merge_branch()` (with hotfix back-merge & PR mode), `prepare_release()`, and guarded `push_guarded()`.
- [x] Task 2 — Add `atool git version`, `atool git merge`, `atool git release`, and `atool git push` commands (Rich + `--json`) in `src/agentic_tooling/commands/git_cmd.py`.
- [x] Task 3 — Add comprehensive tests in `tests/test_git_release.py` covering SemVer `major`/`minor`/`patch`/pre-release calculation, manifest + `CHANGELOG.md` syncing, pre-merge check failure blocking, accidental prod-merge blocking (`--confirm-prod`), safe merge-conflict abort with zero data loss, hotfix merge into `main` + back-merge into `develop`, local-only push rejection (`missing_remote`), real bare-remote guarded push, and `--dry-run`.

## 5. Acceptance Criteria
- [ ] `atool git version` accurately computes SemVer bumps (`major` for breaking, `minor` for `feat`, `patch` for `fix`/`perf`/`refactor`, plus pre-release increments like `-rc.1` → `-rc.2` → final) from Conventional Commit history.
- [ ] `atool git merge` enforces full configured `atool verify` checks (`test`, `lint`, `typecheck`, `build`), blocks accidental production merges unless `--confirm-prod` is passed, aborts merge conflicts cleanly (`git merge --abort`) without overwriting/discarding changes, and back-merges `hotfix/*` into `develop` in `gitflow` mode.
- [ ] `atool git release` separates pre-releases (`develop`) from production releases (`main`), syncs detected/configured version files + `CHANGELOG.md`, creates annotated `v`-prefixed tags, and supports `--dry-run`.
- [ ] `atool git push` and `--push` on `merge`/`release` fail fast with `missing_remote` on local-only repos and push cleanly when `origin` is configured.
- [ ] All existing tests + new `tests/test_git_release.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
