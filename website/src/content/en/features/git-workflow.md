---
title: Optional Git Workflow & Release Management
description: Complete 9-part guide to opt-in Git guard rails (atool git & /agentic-git)—preflight checks, protected production branches, Conventional Commits, SemVer releases, CHANGELOG syncing, conflict-safe merges, local-only safety, and zero auto-deploy.
keywords: [git workflow, atool git, agentic-git, gitflow, github-flow, conventional commits, semver, release, merge, deploy-prep, preflight]
---

## 1. What It Does {#what-it-does}

**Optional Git Workflow & Release Management** (`atool git` + `/agentic-git`) is an opt-in safety engine (`workflow.git.enabled: true`) that guides developers and AI coding agents through clean, repeatable Git practices from branch creation to Semantic Versioning releases:

- **Preflight & Status (`atool git status`, `atool git preflight`):** Detects missing Git, non-Git folders, unborn HEAD, dirty working trees, detached HEAD, production branch checkouts, and `local-only` vs `remote-connected` repositories.
- **Protected Branching (`atool git init-branches`, `atool git start`):** Supports both `gitflow` (`main` + `develop`) and `github-flow` (`main` only), creates standardized `feature/*`, `fix/*`, `refactor/*`, and `hotfix/*` branches from the right base (`hotfix` always roots from `main`), and blocks dirty-tree switches.
- **Conventional Commits (`atool git commit`):** Validates `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf` (with optional scope, body, `--breaking`), runs lightweight lint/typecheck pre-commit checks, and blocks unguarded commits on `main`.
- **Safe Merges, SemVer Releases & Guarded Push (`atool git version`, `atool git merge`, `atool git release`, `atool git push`):** Runs full `atool verify` checks before merges/releases, safely aborts merge conflicts without discarding work, back-merges hotfixes into `develop`, bumps SemVer version files & `CHANGELOG.md`, tags `vMAJOR.MINOR.PATCH` (plus `-alpha`/`-beta`/`-rc` pre-releases on `develop`), and requires `--confirm-prod` for `main`.
- **Opt-In Deployment Prep (`atool git deploy-prep`):** Verifies branch separation, release tags, and checks—**never auto-deploys** unless you explicitly pass `--deploy` (plus `--confirm-prod` for `prod`) and configure `commands.deploy_dev` / `commands.deploy_prod`.

## 2. Why It Exists {#why-it-exists}

Beginners and autonomous AI agents frequently make risky Git mistakes: committing half-finished code straight onto `main`, writing vague `"fix stuff"` commit messages, trying to `git push` on a local-only repo without a remote, forgetting to run tests before merging, or accidentally triggering a production deploy.

The Optional Git Workflow wraps every risky Git action in deterministic guard rails and compiles a dynamic **`git-workflow` rule** across all enabled AI adapters whenever `workflow.git.enabled: true`.

## 3. When to Use It {#when-to-use}

- Whenever you want clean Conventional Commits, automatic SemVer version calculation, `CHANGELOG.md` generation, and protected `main` / `develop` branches.
- Especially valuable alongside **Team Mode (v0.4.0)**—setting `workflow.git.enabled: true` + `workflow.team.auto_branch_per_feature: true` automatically creates isolated feature branches whenever developers run `atool roadmap start <spec-id>`.
- Works identically on **local-only repos** (no GitHub remote yet) and **remote-connected repos** (with `origin` and optional `merge_mode: pr` via `gh` CLI).

## 4. How to Use It Step by Step {#step-by-step}

1. **Enable the module** (during `atool init --git-workflow` or anytime via `atool config set`):
   ```bash
   atool config set workflow.git.enabled true
   ```
   *(Automatically compiles the dynamic `git-workflow` rule to all enabled AI adapters.)*
2. **Initialize your `develop` branch** (if using `strategy: gitflow`):
   ```bash
   atool git status
   atool git init-branches
   ```
3. **Start a clean work branch** (never code directly on `main`):
   ```bash
   atool git start feature user-profile
   ```
4. **Commit with Conventional Commits + pre-commit checks** (or run `/agentic-git` in your AI agent to draft the message from your diff):
   ```bash
   atool git commit -m "feat(users): add profile bio editor" --all
   ```
5. **Merge safely with full verification gate:**
   ```bash
   atool git merge --delete-branch
   ```
6. **Preview & cut a SemVer release:**
   ```bash
   atool git version
   # Pre-release on develop:
   atool git release --pre rc
   # Production release on main (requires explicit --confirm-prod):
   atool git release --confirm-prod
   ```
7. **Guarded push & optional deployment prep:**
   ```bash
   atool git push --tags
   atool git deploy-prep --env prod
   ```

## 5. Required Inputs {#required-inputs}

- Git installed and initialized in the repository (`git --version`), with at least one commit before branching or releasing.
- `workflow.git.enabled: true` in `.agentic/config.yaml` (plus your preferred `strategy`: `gitflow` or `github-flow`, and `merge_mode`: `local` or `pr`).
- Explicit `--confirm-prod` flag whenever merging into, releasing on, or deploying `main`.

## 6. Expected Outputs {#expected-outputs}

- Standardized branches (`feature/*`, `fix/*`, `refactor/*`, `hotfix/*`—or custom prefixes configured in `.agentic/config.yaml`).
- Validated Conventional Commit history.
- Synced version manifests (`pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION`, or explicit `version_files`), updated `CHANGELOG.md`, and annotated `vX.Y.Z` Git tags.
- Dynamic `git-workflow` rule compiled into all enabled adapters (and automatically pruned if you later set `workflow.git.enabled` back to `false`).

## 7. Example Usage {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Check repository mode and calculate the next SemVer version from Conventional Commits
atool git status
atool git version
---output---
╭─────────────────────────── atool git status ───────────────────────────╮
│ • Git Workflow Module: enabled                                         │
│ • Strategy: gitflow (prod: main, dev: develop, merge mode: local)      │
│ • Repository Mode: remote-connected (commits: yes)                     │
│ • Current Branch: develop | Working Tree: clean                        │
│ • Remotes: origin -> https://github.com/acme/teampulse.git             │
╰────────────────────────────────────────────────────────────────────────╯
╭────────────────────────── atool git version ───────────────────────────╮
│ • Current Version: 0.3.0 (tag: v0.3.0)                                 │
│ • Recommended Bump: minor (4 commit(s) analyzed)                       │
│ • Next Version: 0.4.0 (tag: v0.4.0)                                    │
│ • Version Files Detected: pyproject.toml                               │
╰────────────────────────────────────────────────────────────────────────╯
```

## 8. Common Mistakes {#common-mistakes}

- **Developing directly on `main`:** `atool git commit` blocks unguarded production commits by default. Always branch first via `atool git start <feature|fix|refactor|hotfix> <name>`.
- **Trying to push in a local-only repository:** `atool git push` and `--push` fail fast when `origin` is absent instead of throwing confusing raw Git errors. Add a remote first (`git remote add origin <url>`) or omit `--push` for local work.
- **Expecting `atool git release` to auto-deploy:** By design (`workflow.git.deploy.auto_deploy: false`), `atool` **never deploys automatically**. You must configure `commands.deploy_prod` and explicitly pass `--deploy --confirm-prod`.

## 9. Troubleshooting {#troubleshooting}

| Symptom | Cause | Fix |
|---|---|---|
| `atool git start` refuses to create a branch (`dirty_working_tree`) | You have uncommitted staged, unstaged, or untracked edits. | Commit your changes (`atool git commit`) or stash them (`git stash`) before switching branches. |
| `atool git merge` aborts with a conflict warning | Both branches modified overlapping lines; `atool` safely aborted the merge without discarding your files. | Pull/rebase the target branch manually, resolve conflict markers in your editor, re-run tests, and retry `atool git merge`. |
| `atool git release` fails with missing `--confirm-prod` | You are cutting a final production release on `main`, which requires explicit confirmation. | Preview first with `atool git release --dry-run`, then re-run with `--confirm-prod`. |
