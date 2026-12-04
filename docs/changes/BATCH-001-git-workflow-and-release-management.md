---
artifact: batch
status: approved
version: 2
updated_at: '2026-12-04T10:48:05Z'
upstream_hashes:
  project_context: 7696f6d84fc8ae61040e05db78acc7b073ce0ec7bae6ca45d4aa0c704dbf0162
---

# Batch Change Intake: BATCH-001 — Optional Git Workflow & Release Management Module

## 1. Verbatim Raw Request

> Add an optional **Git Workflow & Release Management Rules** feature to the tooling. This should follow professional production and development team standards for deployment, versioning, branching, committing, and merging.
>
> ### Goal
>
> I want a centralized workflow where a simple command can manage the entire Git workflow whenever I build a new feature, fix a bug, make improvements, or prepare a release.
>
> The tooling should automatically handle the appropriate Git operations instead of requiring me to manually create branches, manage commits, determine version numbers, and merge changes.
>
> ### Expected Capabilities
>
> 1. **Automated Branch Management**
>    - Automatically create the appropriate branch based on the type of work.
>    - Follow a consistent naming convention, such as:
>      - `feature/<feature-name>`
>      - `fix/<issue-name>`
>      - `refactor/<description>`
>      - `hotfix/<issue-name>`
>    - Maintain a clean separation between development and production branches.
>    - Never perform feature development directly on the production branch.
>
> 2. **Standardized Commit Management**
>    - Follow Conventional Commits.
>    - Automatically generate meaningful commit messages based on the changes.
>    - Support commit types such as `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, and `perf`.
>    - Ensure changes are properly reviewed and validated before committing.
>
> 3. **Automated Versioning**
>    - Follow Semantic Versioning (SemVer): `MAJOR.MINOR.PATCH`.
>    - Automatically determine the appropriate version increment based on the changes.
>    - Maintain consistent version tags and release history.
>    - Support development, pre-release, and production release workflows.
>
> 4. **Merge and Release Management**
>    - Establish a proper development-to-production workflow.
>    - Automatically manage merging between the appropriate branches.
>    - Run relevant tests and validation before allowing merges.
>    - Prevent accidental merges into production.
>    - Handle merge conflicts safely without automatically overwriting or discarding existing changes.
>    - Support hotfix workflows for urgent production fixes.
>
> 5. **Deployment Workflow**
>    - Provide a standardized process for preparing changes for deployment.
>    - Ensure production releases are properly versioned and tagged.
>    - Do not automatically deploy unless the deployment workflow explicitly requires it and the necessary configuration is available.
>    - Keep development and production release processes separate.
>
> ### Important: Git Repository Guard Rails
>
> I specifically want safeguards against common Git workflow mistakes.
>
> For example, there may be situations where I try to commit or push changes to `origin`, but the local project has not been connected to a remote Git repository yet, or the `origin` remote has not been configured.
>
> The tooling must detect these situations before executing Git operations.
>
> Implement guard rails such as:
>
> - Check whether the current directory is inside a valid Git repository.
> - Check whether the repository has an initialized Git history.
> - Detect whether a remote repository is configured.
> - Verify that the expected remote (such as `origin`) exists before attempting to push.
> - Check the current branch and working tree status.
> - Detect uncommitted changes before switching branches or merging.
> - Never assume that a GitHub repository or remote already exists.
> - Distinguish between local-only Git workflows and remote-connected workflows.
> - If the repository is local-only, allow local development, branching, and committing without requiring a remote.
> - Only execute remote operations when the remote is properly configured.
> - Provide clear, actionable error messages instead of failing halfway through a workflow.
>
> ### Design Considerations
>
> This should be an **optional feature**, not something that every project is forced to use.
>
> - Keep it modular and reusable across different projects.
> - Follow the existing architecture and conventions of this tooling.
> - Make the workflow configurable through project-level rules or configuration files.
> - Provide simple commands that abstract away the complexity of Git operations.
> - Follow established industry practices rather than inventing an unnecessarily complicated Git workflow.
> - Keep the default workflow practical for solo developers and small development teams while remaining scalable for larger teams.
>
> **Most importantly:** Study and implement a proper end-to-end Git workflow. I want the tooling to make the correct decisions about branching, committing, versioning, merging, and releases while maintaining strict safeguards against accidental production changes, invalid remote operations, and loss of existing work.
>
> Treat this as an optional, reusable workflow module that can be enabled whenever a project needs standardized development and release management.

## 2. Context Impact Scan

- **Project Context Alignment:** Directly aligns with `docs/context/project-context.md` Sections 4–7:
  - Must remain **100% opt-in / optional** (`workflow.git.enabled: false` by default, mirroring `workflow.database.enabled` and `workflow.design.enabled`).
  - Must preserve the **zero-LLM deterministic Python CLI + AI Skill** boundary (ADR-001): deterministic Git inspection, guard rails, branch/commit/merge/version/tag execution in Python (`atool git ...`), and AI-assisted diff summarization / Conventional Commit message authoring / workflow orchestration in a skill (`/agentic-git`).
  - Must preserve **100% pure Python cross-platform execution** (Windows PowerShell 5.1, macOS, Linux; LF line endings on generated rules/skills) and **zero silent overwrites** of user customizations.
- **Database Impact:** None (`workflow.database.enabled: false` in `agentic-tooling`).
- **Design / UI Impact:** None (`workflow.design.enabled: false` in `agentic-tooling`).
- **Related Specs & Code:**
  - `src/agentic_tooling/git_utils.py` — Currently minimal (`is_git_available`, `is_git_repo`, `init_git_repo`, `ensure_spec_branch`); needs modular expansion or a dedicated `git_workflow.py` service layer.
  - `src/agentic_tooling/config.py` — Already defines `workflow.git.{branch_per_spec, branch_prefix, feature_branch_prefix, fix_branch_prefix}` and `migrate_config_file()` for non-destructive config upgrades; will need opt-in Git workflow settings (branches, prefixes, remote, versioning, deploy hooks).
  - `src/agentic_tooling/commands/verify_cmd.py` — Existing check runner (`test`, `lint`, `typecheck`, `build`) to reuse for pre-commit / pre-merge validation gates.
  - `src/agentic_tooling/adapters/__init__.py` & `src/agentic_tooling/adapters/base.py` — Existing dynamic generated-rule injection pattern (used for `design-preferences`) can emit a dynamic `git-workflow` rule across all 6 enabled adapters when `workflow.git.enabled: true` and auto-prune it when disabled.
  - `src/agentic_tooling/cli.py`, `commands/init_cmd.py`, `commands/migrate_cmd.py`, `roadmap.py` — Wire new `atool git` command group, optional `--git-workflow` init/migrate opt-in, and compatibility with `branch_per_spec`.
  - `src/agentic_tooling/assets/core/skills/` — Add canonical `/agentic-git` skill (compiled into `.agents/skills/`, `.agents/workflows/`, `.claude/skills/`, `.cursor/commands/`, `.github/prompts/`, `.gemini/commands/`).

## 3. Proposed Breakdown & Ordering

- **Target Phase:** `--phase GIT-WORKFLOW --phase-title "Optional Git Workflow & Release Management" --phase-milestone "Opt-in end-to-end Git guard rails, branching, Conventional Commits, SemVer releases, and deployment prep"`

| Order | Kind | Proposed Title | Depends On | Objective & Key Criteria |
|---:|---|---|---|---|
| 1 | `feature` | Opt-In Git Workflow Config, Repository Guard Rails & Preflight (`atool git status/preflight`) | None | Extend `.agentic/config.yaml` (`workflow.git.enabled: false` default) with non-destructive migration; implement deterministic Git preflight guard rails (repo validity, commit history, working-tree status, current branch, remote/origin presence, local-only vs remote-connected detection, actionable errors); expose `atool git status` & `atool git preflight --json`. |
| 2 | `feature` | Automated Branch Management & Production Branch Protection (`atool git start`) | `#1` | Create/switch branches cleanly by work type (`feature/`, `fix/`, `refactor/`, `hotfix/`) from the right base branch (`develop` vs `main`), block uncommitted dirty-tree switches and direct feature/fix work on production, and integrate cleanly with `atool roadmap start`. |
| 3 | `feature` | Standardized Conventional Commits & Pre-Commit Validation (`atool git commit`) | `#1`, `#2` | Validate and execute Conventional Commits (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, optional scope & breaking marker), block unguarded commits directly on production, enforce pre-commit review/validation gates, and respect local-only vs remote-connected mode. |
| 4 | `feature` | SemVer Versioning, Safe Merge Engine, Hotfix & Release Management (`atool git version/merge/release`) | `#2`, `#3` | Compute SemVer increments (`MAJOR.MINOR.PATCH` + pre-release) from Conventional Commits, maintain version files/tags/release history, automate validated dev-to-prod & hotfix merges with mandatory test gates, prevent accidental prod merges, handle merge conflicts safely without overwriting work, and guard all remote pushes. |
| 5 | `feature` | Deployment Prep, Dynamic Agent Rules & `/agentic-git` Skill Integration | `#1`, `#2`, `#3`, `#4` | Add standardized deployment-readiness prep (`atool git deploy-prep`, never auto-deploying unless explicitly configured & requested), compile dynamic `git-workflow` rules across all 6 agent adapters when enabled (auto-pruned when disabled), add `/agentic-git` core skill, and update docs & E2E tests. |

## 4. Resolved Design Decisions

1. **Branching Strategy (`gitflow` default + configurable `github-flow`):** When `workflow.git.enabled: true`, default to two-branch `gitflow` (`main` production + `develop` integration; `feature/*`, `fix/*`, `refactor/*` branched from `develop`; `hotfix/*` branched from `main`), with configurable `workflow.git.strategy: github-flow` (`main` + short-lived branches) in `.agentic/config.yaml` for simpler solo repos.
2. **Branch Prefix Standardization & Compatibility:** Standardize new defaults to `feature/`, `fix/`, `refactor/`, and `hotfix/`, while preserving any existing project's custom `feature_branch_prefix` (such as `feat/`) already saved in `.agentic/config.yaml`.
3. **Zero-LLM Commit Message Generation:** Preserve ADR-001 zero-LLM CLI boundaries — `/agentic-git` inspects `git diff --staged` via the developer's AI coding agent to author meaningful Conventional Commit messages and executes `atool git commit`; running `atool git commit` directly from a terminal provides an interactive Conventional Commit builder / deterministic diff-summary fallback.
4. **Two-Tier Validation Gates:** `atool git commit` runs lightweight checks (`commands.lint` & `commands.typecheck` when configured, allowing `--no-verify` on non-production branches), whereas `atool git merge` and `atool git release` strictly require the full `atool verify` suite (`test`, `lint`, `typecheck`, `build`) with **no bypass** allowed for production merges/releases.
5. **SemVer Version Storage & Changelog:** Auto-detect and sync known version files (`pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION`, plus configurable `workflow.git.version_files`) alongside annotated Git tags, AND generate/update `CHANGELOG.md` by default (configurable `workflow.git.changelog: true|false`).
6. **Local Merge + Optional PR Mode:** Default to local Git merges (`--no-ff` default, configurable) + guarded `git push` (only when remote exists and `--push` is explicitly requested), PLUS optional `workflow.git.merge_mode: pr` (pushes branch and generates/runs `gh pr create` when `gh` CLI is available) for teams with protected remote branches.
7. **Pre-Release & Tag Naming Conventions:** Default tag format `vMAJOR.MINOR.PATCH` (configurable `workflow.git.tag_prefix: "v"`) with SemVer pre-release identifiers (`v1.2.0-rc.1`, `-beta.1`, `-alpha.1`); pre-releases are tagged on `develop` (development/staging), while final production releases are tagged on `main`.
8. **Deployment Workflow Safety Contract:** Declare optional `commands.deploy_dev` and `commands.deploy_prod` in `.agentic/config.yaml` with `workflow.git.deploy.auto_deploy: false` by default; `atool git release` ALWAYS stops at "tagged & deployment-ready" unless `--deploy` is explicitly passed AND the target environment's deploy command is configured (paired with a dedicated `atool git deploy-prep` verification command).

## 5. Surgical Upstream Doc Deltas

- `docs/context/project-context.md`: Add optional Git Workflow & Release Management module to Section 4 (Core Features & Business Rules) and Section 6 (External Integrations & Interfaces), then approve and run `atool roadmap sync-hashes` once `BATCH-001` is approved.
- `docs/architecture/overview.md`: Add the new Git workflow domain module, `commands/git_cmd.py`, and dynamic `git-workflow` adapter rule to the repository map and control flows.
- `README.md` & `docs/{workflow-guide,cli-and-skills-reference,configuration}.md`: Document opt-in `workflow.git`, `atool git` subcommands, and `/agentic-git` skill.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
