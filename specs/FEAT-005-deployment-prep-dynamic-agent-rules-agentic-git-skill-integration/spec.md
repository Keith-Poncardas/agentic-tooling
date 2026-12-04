---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-04T11:43:54Z'
upstream_hashes:
  project_context: 7696f6d84fc8ae61040e05db78acc7b073ce0ec7bae6ca45d4aa0c704dbf0162
---

# Feature Specification (Fast-Track): FEAT-005 — Deployment Prep, Dynamic Agent Rules & `/agentic-git` Skill Integration

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-005` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-001` approved v2)
- **Roadmap Phase:** `GIT-WORKFLOW` (*Optional Git Workflow & Release Management* — final spec in phase)
- **Depends On:** `FEAT-001`, `FEAT-002`, `FEAT-003`, `FEAT-004` (all `IMPLEMENTED`)
- **Project Context Delta:** Surgical update to `docs/context/project-context.md` & `docs/architecture/overview.md` after epic completion (or during next context approval).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/git_release.py` (add `DeployPrepResult`, `prepare_deployment()`, and opt-in `execute_deploy` integration with `prepare_release()`)
  - `src/agentic_tooling/commands/git_cmd.py` (add `atool git deploy-prep` and opt-in `--deploy` flag on `atool git release`)
  - `src/agentic_tooling/adapters/__init__.py` (add `_inject_dynamic_git_workflow_rule(assets, config)` compiled when `workflow.git.enabled: true` and auto-pruned when `false`)
  - `src/agentic_tooling/commands/init_cmd.py` & `src/agentic_tooling/commands/migrate_cmd.py` (add opt-in `--git-workflow` flag)
  - `src/agentic_tooling/assets/core/skills/agentic-git/SKILL.md` (**NEW** built-in core skill, `phase: 7`, LF line endings)
  - `tests/test_adapters_sync.py` (update expected Gemini TOML skill count `12` → `13` and assert `agentic-git` compiles across Antigravity skills/workflows)
  - `tests/test_git_deploy_and_rules.py` (**NEW** test suite)
  - `README.md`, `docs/cli-and-skills-reference.md`, `docs/workflow-guide.md`, `docs/configuration.md` (document optional Git Workflow & Release Management module)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-001`, approved v2):
> "5. **Deployment Workflow** — Provide a standardized process for preparing changes for deployment. Ensure production releases are properly versioned and tagged. Do not automatically deploy unless the deployment workflow explicitly requires it and the necessary configuration is available. Keep development and production release processes separate."
> "Design Considerations: This should be an **optional feature**, not something that every project is forced to use. Keep it modular and reusable across different projects. Make the workflow configurable through project-level rules or configuration files. Provide simple commands that abstract away the complexity of Git operations."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Deployment Readiness & Safe Opt-In Execution (`prepare_deployment()` in `src/agentic_tooling/git_release.py`):**
   - Environments supported: `dev` (`commands.deploy_dev`, expects `development_branch` in `gitflow` or current non-dirty branch in `github-flow`) and `prod` (`commands.deploy_prod`, strictly requires `production_branch` `main` AND a SemVer tag pointing directly at `HEAD`!).
   - Runs preflight (`require_repo=True`, `require_commits=True`, `require_clean=True`, `forbid_detached_head=True`).
   - Validates branch separation (`dev` vs `prod`) and ensures production deployments have an exact SemVer tag on `HEAD` (`code="missing_release_tag"` if `HEAD` is untagged on `prod`).
   - Runs full `run_configured_checks(root, commands, check_names=CHECK_ORDER)` (`test`, `lint`, `typecheck`, `build`); fails with `code="deploy_checks_failed"` if any check fails.
   - **Zero Auto-Deploy Guarantee:**
     - By default (`execute_deploy=False`), `prepare_deployment()` NEVER runs `commands.deploy_dev` or `commands.deploy_prod` — it returns a structured readiness report (`ready=True`, `deployed=False`, `deploy_command_configured=bool`, `tag`, `environment`).
     - Only executes the target deploy command when `execute_deploy=True` (`--deploy`) AND:
       - `commands.deploy_<env>` is configured (otherwise fails cleanly with `code="deploy_command_not_configured"` and actionable config hint).
       - For `prod`, explicit `confirm_prod=True` (`--confirm-prod`) is also supplied (otherwise fails with `code="prod_deploy_confirmation_required"`).
   - Wire optional `--deploy` flag on `atool git release` (strictly respecting `confirm_prod` and configured `commands.deploy_dev` / `commands.deploy_prod`; never runs unless `--deploy` is passed!).

2. **Dynamic `git-workflow` Adapter Rules (`src/agentic_tooling/adapters/__init__.py`):**
   - Add `_inject_dynamic_git_workflow_rule(assets, config)` invoked by `sync_all_adapters()` alongside `_inject_dynamic_design_rule()`:
     - When `workflow.git.enabled` is `True` (and no custom override `git-workflow` exists in `.agentic/custom/rules/`), injects a generated `CanonicalAsset` rule named `git-workflow` documenting the exact project-configured strategy, protected production & development branches, branch prefixes, Conventional Commit standards, SemVer tagging, local-only vs remote guard rails, and deploy opt-in contract.
     - Automatically compiles into all 6 adapters (`.agents/rules/git-workflow.md`, `.cursor/rules/git-workflow.mdc`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`).
     - When `workflow.git.enabled` is toggled back to `False` (`atool config set workflow.git.enabled false`), `sync_all_adapters()` automatically prunes generated `git-workflow` rule files!

3. **Built-In Core Skill `/agentic-git` (`src/agentic_tooling/assets/core/skills/agentic-git/SKILL.md`):**
   - Kebab-case skill (`name: agentic-git`, `phase: 7`, single-line `description:`, Unix LF endings) that acts as the single centralized AI workflow assistant for Git operations:
     - Inspects repo via `atool git status --json` and `atool git preflight --json` first (never assumes `origin` exists).
     - Guides and executes `atool git start <feature|fix|refactor|hotfix> <name>`.
     - Reads `git diff --staged` (and `git status --short`) to author meaningful Conventional Commit messages and calls `atool git commit -m "<msg>"` (preserving ADR-001 zero-LLM CLI).
     - Orchestrates `atool git version`, `atool git merge`, `atool git release`, `atool git push`, and `atool git deploy-prep`, always pausing for explicit developer confirmation before `--confirm-prod`, `--push`, or `--deploy`.

4. **CLI Flags & Documentation:**
   - Add `atool git deploy-prep [--env dev|prod] [--deploy] [--confirm-prod] [--json]` and `--deploy` on `atool git release` in `src/agentic_tooling/commands/git_cmd.py`.
   - Add opt-in `--git-workflow` flag on `atool init` (`init_cmd.py`) and `atool migrate` (`migrate_cmd.py`).
   - Update `README.md`, `docs/cli-and-skills-reference.md`, `docs/workflow-guide.md`, and `docs/configuration.md`.

### Out of Scope
- Implementing external CI/CD provider APIs (handled via user-configured `commands.deploy_dev` / `commands.deploy_prod` hooks)

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Add `DeployPrepResult` and `prepare_deployment()` in `src/agentic_tooling/git_release.py`, plus opt-in `execute_deploy` support on `prepare_release()`.
- [x] Task 2 — Add `atool git deploy-prep` and `--deploy` on `atool git release` in `src/agentic_tooling/commands/git_cmd.py`, plus opt-in `--git-workflow` flag on `init_cmd.py` and `migrate_cmd.py`.
- [x] Task 3 — Add `_inject_dynamic_git_workflow_rule()` in `src/agentic_tooling/adapters/__init__.py` and create `src/agentic_tooling/assets/core/skills/agentic-git/SKILL.md`.
- [x] Task 4 — Update docs (`README.md`, `docs/cli-and-skills-reference.md`, `docs/workflow-guide.md`, `docs/configuration.md`), update `tests/test_adapters_sync.py` (13 skills), and add comprehensive tests in `tests/test_git_deploy_and_rules.py`.

## 5. Acceptance Criteria
- [ ] `atool git deploy-prep --env prod` requires a clean working tree on `production_branch` (`main`), a SemVer tag on `HEAD`, and passing `atool verify` checks; by default it NEVER executes deploy commands unless `--deploy` + `--confirm-prod` are passed and `commands.deploy_prod` is configured.
- [ ] `atool git release` never auto-deploys by default; passing `--deploy` runs the configured target deploy command (`deploy_dev` for pre-release, `deploy_prod` for prod) and fails cleanly if unconfigured.
- [ ] Enabling `workflow.git.enabled: true` (via `--git-workflow` or `atool config set`) compiles dynamic `git-workflow` rules across all enabled adapters (including `.agents/rules/git-workflow.md` and `.cursor/rules/git-workflow.mdc`), and disabling it prunes those generated files cleanly.
- [ ] `/agentic-git` core skill compiles cleanly across all 6 adapters (including Antigravity `.agents/skills/agentic-git/SKILL.md` and `.agents/workflows/agentic-git.md` with LF line endings).
- [ ] All existing tests + new `tests/test_git_deploy_and_rules.py` pass under `pytest` and `ruff check src tests` reports 0 errors.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
