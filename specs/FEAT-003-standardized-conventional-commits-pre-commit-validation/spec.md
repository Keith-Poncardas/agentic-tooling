---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-04T11:19:32Z'
upstream_hashes:
  project_context: 7696f6d84fc8ae61040e05db78acc7b073ce0ec7bae6ca45d4aa0c704dbf0162
---

# Feature Specification (Fast-Track): FEAT-003 — Standardized Conventional Commits & Pre-Commit Validation

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-003` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-001` approved v2)
- **Roadmap Phase:** `GIT-WORKFLOW` (*Optional Git Workflow & Release Management*)
- **Depends On:** `FEAT-001` (`IMPLEMENTED`), `FEAT-002` (`IMPLEMENTED`)
- **Project Context Delta:** None (covered under `BATCH-001` deferred surgical doc sync).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/commands/verify_cmd.py` (extract reusable `run_configured_checks(root, commands, check_names=...)` helper shared by `atool verify`, `atool git commit`, and future `FEAT-004` merge/release gates)
  - `src/agentic_tooling/git_utils.py` (add Conventional Commit constants/parser/formatter, deterministic diff-summary suggestion generator, and guarded `create_conventional_commit()`)
  - `src/agentic_tooling/commands/git_cmd.py` (add `atool git commit` command supporting explicit flags, full Conventional Commit message, `--all`/`-a` staging, `--auto` deterministic diff-summary fallback, interactive builder in TTY, `--dry-run`, `--no-verify` on non-prod branches, and `--json`)
  - `tests/test_git_commits.py` (new comprehensive test suite)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-001`, approved v2):
> "2. **Standardized Commit Management** — Follow Conventional Commits. Automatically generate meaningful commit messages based on the changes. Support commit types such as `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, and `perf`. Ensure changes are properly reviewed and validated before committing."
> Resolved Decisions (#3 & #4 in `BATCH-001`):
> - Preserve ADR-001 zero-LLM CLI: `/agentic-git` authors AI commit messages from `git diff --staged` and passes them to `atool git commit`; running `atool git commit` directly supports an interactive builder and deterministic diff-summary fallback.
> - Two-tier validation: `atool git commit` runs lightweight checks (`commands.lint` & `commands.typecheck` when configured, allowing `--no-verify` on non-production branches only) and blocks unguarded commits directly on the production branch.

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Reusable Check Runner (`src/agentic_tooling/commands/verify_cmd.py`):**
   - Extract `run_configured_checks(root: Path, commands: dict[str, Any], check_names: tuple[str, ...] = CHECK_ORDER) -> tuple[bool, list[dict[str, Any]]]` so both `atool verify` (all 4 checks) and `atool git commit` (`("lint", "typecheck")`) reuse the exact same execution and result schema.

2. **Conventional Commit Validation, Formatting & Deterministic Suggestion (`src/agentic_tooling/git_utils.py`):**
   - `CONVENTIONAL_COMMIT_TYPES: tuple[str, ...] = ("feat", "fix", "refactor", "docs", "test", "chore", "perf", "build", "ci", "style", "revert")` (ensuring all 7 required core types `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf` are first-class).
   - `ParsedConventionalCommit(commit_type, scope, breaking, description, body, footer)` + `parse_conventional_commit(message: str) -> ParsedConventionalCommit`:
     - Validates strict Conventional Commits v1.0.0 header: `<type>[(<scope>)][!]: <description>` (non-empty lowercase type in allowed set, non-empty description, optional `BREAKING CHANGE:` footer also sets `breaking=True`).
   - `format_conventional_commit(commit_type, description, *, scope=None, breaking=False, body=None, breaking_note=None) -> str`:
     - Produces clean, validated Conventional Commit message string (`<type>(<scope>)!: <description>` + optional body + optional `BREAKING CHANGE: <note>`).
   - `suggest_conventional_commit(root: Path, staged_files: list[str], branch_name: str | None = None) -> tuple[str, str | None, str]`:
     - Zero-LLM deterministic heuristic fallback when `--auto` is requested (or as interactive default): infers commit type (`test` if only test files, `docs` if only docs/markdown, `fix` if branch starts with `fix/`/`hotfix/`, `refactor` if `refactor/`, `feat` if `feature/`/`feat/` or new source files, otherwise `chore`), optional scope from top module/folder, and a concise file-aware description.

3. **Guarded Commit Execution (`create_conventional_commit()` in `src/agentic_tooling/git_utils.py`):**
   - Runs preflight (`require_repo=True`, `forbid_detached_head=True`, `forbid_production_branch=True` unless explicit `allow_prod=True` — note: production branch guard blocks direct commits on `main` by default, while allowing initial commit on unborn repo if `allow_prod=True` or on non-prod branches!).
   - Optionally stages all changes (`stage_all=True` → `git add -A`) before checking staged diff.
   - Verifies at least one staged change exists (`git diff --cached --name-only`); if nothing is staged, fails cleanly with `code="nothing_staged"` and hint `Stage files with 'git add <paths>' or pass --all (-a).`.
   - Validates the resolved Conventional Commit message (rejecting invalid format with `code="invalid_commit_message"` and clear examples).
   - Runs lightweight pre-commit checks (`commands.lint` & `commands.typecheck` when non-empty in `.agentic/config.yaml`) unless `no_verify=True`.
     - If `snapshot.is_on_production_branch` is `True`, `--no-verify` is strictly rejected (`code="no_verify_blocked_on_prod"`).
     - If any configured pre-commit check fails, aborts before committing (`code="pre_commit_checks_failed"`) with full check failure output.
   - Supports `dry_run=True` (validates guard rails, commit message, staged files, and checks without creating a commit).
   - Executes `git commit -m <header> [-m <body>]` locally — **never pushes** and works 100% cleanly in `local-only` repositories with zero remotes!
   - Returns structured `CommitResult(ok, commit_sha, message, commit_type, scope, breaking, staged_files, checks, dry_run, workflow_mode, findings)`.

4. **CLI Command (`atool git commit` in `src/agentic_tooling/commands/git_cmd.py`):**
   ```text
   atool git commit [-m "<full conventional message>"]
                    [--type <feat|fix|refactor|docs|test|chore|perf>]
                    [--scope <scope>] [--description "<text>"] [--body "<text>"]
                    [--breaking] [--breaking-note "<text>"]
                    [--auto] [--all / -a] [--no-verify] [--allow-prod]
                    [--dry-run] [--json]
   ```
   - Supports 3 ergonomic input modes:
     1. Direct Conventional Commit message (`-m "feat(git): add preflight checks"` — primary mode used by `/agentic-git` AI skill & power users)
     2. Structured flags (`--type feat --scope git --description "add preflight checks" [--breaking]`)
     3. `--auto` deterministic diff-summary fallback (or interactive prompt when running in a TTY with no message flags)
   - Emits Rich summary panel or `--json` payload with exit code `0` (success) or `1` (guard rail / validation / check failure).

### Out of Scope (Subsequent Queued Specs)
- SemVer calculation, merging, hotfix back-merge, tagging, changelog, and releases (`FEAT-004`)
- Deployment prep, dynamic `git-workflow` adapter rules, and `/agentic-git` skill (`FEAT-005`)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Extract reusable `run_configured_checks()` in `src/agentic_tooling/commands/verify_cmd.py` while keeping `atool verify` behavior and output identical.
- [x] Task 2 — Add Conventional Commit constants, `parse_conventional_commit()`, `format_conventional_commit()`, `suggest_conventional_commit()`, `CommitResult`, and `create_conventional_commit()` in `src/agentic_tooling/git_utils.py`.
- [x] Task 3 — Add `atool git commit` CLI command (Rich + `--json` + interactive TTY builder) in `src/agentic_tooling/commands/git_cmd.py`.
- [x] Task 4 — Add comprehensive tests in `tests/test_git_commits.py` covering valid/invalid Conventional Commit parsing (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, scopes, `!` & `BREAKING CHANGE`), production-branch commit blocking, nothing-staged error, `--auto` diff suggestion, lightweight `lint`/`typecheck` pre-commit pass/fail & `--no-verify` behavior, `--dry-run`, and local-only repo commits.

## 5. Acceptance Criteria
- [ ] `atool git commit` validates Conventional Commit syntax across `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, and `perf` (with optional scope and breaking markers), rejecting malformed messages cleanly before running `git commit`.
- [ ] Direct commits on the configured `production_branch` (`main`) are blocked by default (`on_production_branch`), and `--no-verify` is never permitted on the production branch.
- [ ] Configured lightweight checks (`commands.lint`, `commands.typecheck`) execute before committing; failing checks abort the commit cleanly, while `--no-verify` skips them on non-production branches.
- [ ] `--auto` generates a valid deterministic Conventional Commit message from staged files and branch context; commits succeed cleanly in `local-only` repositories without requiring any remote.
- [ ] All existing tests + new `tests/test_git_commits.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
