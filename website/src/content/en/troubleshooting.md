---
title: Troubleshooting Guide
description: Step-by-step solutions for every common agentic-tooling (atool v0.6.0) issue—installation, Windows PowerShell quirks, PATH, config, AI agent adapters, drift & ambiguity gates, Team Mode authorization & boundaries, Git conflicts, and integration failures.
keywords: [troubleshooting, errors, windows, powershell, os error 4551, command not found, upstream_drift, exit code 2, team mode, git merge conflict, integration.md]
---

## How to Use This Troubleshooting Guide {#overview}

Every issue below follows the same four-part format so you can diagnose and confirm the fix quickly:
1. **Symptoms** — the exact error or behavior you see.
2. **Possible Causes** — why it happened.
3. **Step-by-Step Solutions** — exact commands to fix it.
4. **Verification Steps** — how to confirm the problem is completely resolved.

---

## 1. `atool` Command Not Recognized After Installing {#command-not-recognized}

- **Symptoms:** Typing `atool --version` prints `'atool' is not recognized as the name of a cmdlet...` (Windows PowerShell) or `command not found: atool` (macOS/Linux).
- **Possible Causes:**
  1. Your IDE terminal was already open before installation, so it does not yet have `%USERPROFILE%\.local\bin` (Windows) or `~/.local/bin` (macOS/Linux) in `PATH`.
  2. You installed with `uv tool install` without updating your shell `PATH`.
- **Step-by-Step Solutions:**
  1. **Windows PowerShell (recommended):** Re-run the plug-and-play installer—it updates the current terminal, User `PATH`, and PowerShell `$PROFILE` automatically:
     ```powershell
     irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
     ```
  2. **macOS / Linux:** Add `~/.local/bin` to your shell profile (`~/.zshrc` or `~/.bashrc`) and reload it:
     ```bash
     export PATH="$HOME/.local/bin:$PATH"
     ```
  3. **Zero-install fallback:** Run `atool` anytime without global `PATH` changes:
     ```bash
     uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool --version
     ```
- **Verification Steps:** Open a fresh terminal and run `atool --version`. Expected output: `atool 0.4.0`.

## 2. Installation Failures, Missing Dependencies & Windows `os error 4551` {#installation-and-windows}

- **Symptoms:**
  - `uv` or `python` is missing during installation.
  - On Windows corporate/protected laptops, `uv run pytest` or isolated tool execution fails with **`os error 4551`** (Windows Application Control policy).
  - PowerShell 5.1 rejects commands chained with `&&`.
- **Possible Causes:**
  1. Python `3.11+` or `uv` is not installed.
  2. Windows Smart App Control / Application Control blocks `uv` trampoline binaries.
  3. Windows PowerShell 5.1 uses `;` instead of `&&`.
- **Step-by-Step Solutions:**
  1. Check Python version (`python --version` must be `3.11+`) and install `uv` from the [Prerequisites Guide](doc:prerequisites).
  2. If you hit **`os error 4551`** when running tests or CLI in a local clone, invoke the virtual environment's Python directly:
     ```powershell
     .\.venv\Scripts\python.exe -m agentic_tooling.cli --version
     .\.venv\Scripts\python.exe -m pytest -v
     uv run --no-sync ruff check src tests
     ```
  3. In Windows PowerShell 5.1, replace `&&` with `; if ($LASTEXITCODE -eq 0) { ... }`.
- **Verification Steps:** Run `atool --version` (or `.\.venv\Scripts\python.exe -m agentic_tooling.cli --version`) and confirm exit code `0`.

## 3. Initialization & Project Structure Errors {#init-and-structure}

- **Symptoms:**
  - `ProjectNotInitializedError: Could not find '.agentic/config.yaml'`
  - `Project already initialized at '...'`
  - `Pass either a target directory OR --here, not both.`
- **Possible Causes:**
  1. You ran `atool status` / `atool roadmap` outside an initialized project folder.
  2. You ran `atool init` inside a folder that already has `.agentic/config.yaml`.
- **Step-by-Step Solutions:**
  1. Check your working directory (`pwd` / `Get-Location`) and `cd` into your project root.
  2. For a brand-new folder, run `atool init my-app`. For the current folder, run `atool init --here` (or `atool migrate` if code already exists).
  3. If `.agentic/` already exists and you want newer core skills, run `atool upgrade` instead of `atool init --force`.
- **Verification Steps:** Run `atool status` in your project root and confirm the summary panel prints without errors.

## 4. Environment Configuration & Invalid `config.yaml` {#config-errors}

- **Symptoms:** `ConfigError` when running any `atool` command, or `atool verify` skips tests you expected to run.
- **Possible Causes:**
  1. Manual YAML typo in `.agentic/config.yaml` (bad indentation or unsupported enum value like `workflow.mode: solo`).
  2. `commands.test` / `commands.lint` is empty (`""`) because stack auto-detection didn't recognize a custom script.
- **Step-by-Step Solutions:**
  1. Inspect `.agentic/config.yaml` or run `atool config show`.
  2. Fix invalid keys using `atool config set` (which validates types automatically):
     ```bash
     atool config set workflow.mode individual
     atool config set commands.test "npm test"
     ```
  3. Run `atool upgrade` if older configs are missing newly introduced v0.4.0 keys.
- **Verification Steps:** Run `atool config show` and `atool verify` and confirm exit code `0`.

## 5. AI Agent Integration & Missing Slash Commands {#ai-agent-issues}

- **Symptoms:** Typing `/agentic-context` or `/agentic-team` does not appear in your AI IDE's `/` autocomplete menu, or edits you made to `.agents/rules/` disappeared.
- **Possible Causes:**
  1. Your IDE adapter is not listed under `agents.enabled` in `.agentic/config.yaml`.
  2. Standalone Antigravity IDE reads `.agents/workflows/*.md` (requiring Unix LF line endings), which are generated by `atool sync`.
  3. You edited a generated adapter file directly instead of `.agentic/custom/`.
- **Step-by-Step Solutions:**
  1. Enable your IDE adapter and re-sync:
     ```bash
     atool config set agents.enabled "antigravity,claude,cursor"
     atool sync
     ```
  2. Reload/restart your AI IDE window so it rescans `.agents/workflows/`, `.claude/commands/`, or `.cursor/commands/`.
  3. Move custom rules or skill tweaks into `.agentic/custom/` and run `atool sync`.
- **Verification Steps:** Run `atool skill list` and confirm all 14 `/agentic-*` skills appear; verify `.agents/workflows/agentic-team.md` exists when `antigravity` is enabled.

## 6. Specification Approval & Open Questions Gate Failures {#spec-and-ambiguity-gates}

- **Symptoms:** `atool approve project-context`, `atool approve spec FEAT-001`, or `atool approve contract auth-api` fails with `unresolved Open Questions & Ambiguities`.
- **Possible Causes:** One or more unchecked `- [ ]` checkboxes still exist under `## Open Questions & Ambiguities` (or `## 5. Open Questions & Ambiguities` in contracts).
- **Step-by-Step Solutions:**
  1. Run `/agentic-grill <ID>` (or `/agentic-grill` for `project-context.md`) in your AI agent.
  2. Answer every open question explicitly until all `- [ ]` items are removed and replaced with `None — all ambiguities resolved.`
  3. Re-run `atool approve <artifact> [id]`.
- **Verification Steps:** Run `atool check --phase implement --spec <ID> --json` and confirm `"exit_code": 0` and `"findings": []`.

## 7. Missing Project Context or `upstream_drift` (Exit Code `2`) {#missing-context-and-drift}

- **Symptoms:** `atool check` exits with code `2` reporting `missing_artifact`, `unapproved_prerequisite`, or `upstream_drift`.
- **Possible Causes:**
  1. You tried to run `/agentic-roadmap` or `/agentic-spec` before approving `docs/context/project-context.md`.
  2. You edited `project-context.md`, `docs/database/architecture.md`, `docs/team/architecture-map.yaml`, or a contract after downstream docs were approved.
- **Step-by-Step Solutions:**
  1. Inspect exact details: `atool check --json`.
  2. If `project-context.md` is missing or `draft`, complete `/agentic-context` → `/agentic-grill` → `atool approve project-context`.
  3. If an intentional Day-2 edit caused `upstream_drift`, re-approve the changed upstream doc and sync hashes:
     ```bash
     atool approve project-context
     atool roadmap sync-hashes --include-active-specs
     ```
- **Verification Steps:** Run `atool check --json` and verify `exit_code: 0` with zero findings.

## 8. Feature Dependency Conflicts & Sequential Lock {#dependency-conflicts}

- **Symptoms:**
  - `atool roadmap start FEAT-002` fails with `Sequential mode active: spec(s) FEAT-001 are already IN PROGRESS`.
  - Or fails with `unmet dependencies` / `Circular specification dependency detected`.
- **Possible Causes:**
  1. Individual Mode enforces 1 active feature spec at a time by default.
  2. An upstream `depends_on` spec is not yet `IMPLEMENTED` (or lacks an approved shared contract in Team Mode).
  3. Two specs in `docs/roadmap/roadmap.yaml` depend on each other in a cycle.
- **Step-by-Step Solutions:**
  1. Complete the active feature first, or use `/agentic-fix` (`FIX-*` bypasses the sequential lock automatically).
  2. For Team Mode parallel work, create and approve a shared contract between provider and consumer (`atool team contract new` → `atool approve contract <id>`), then verify with `atool team deps <spec-id>`.
  3. Fix circular `depends_on` references in `docs/roadmap/roadmap.yaml` and run `atool roadmap validate`.
- **Verification Steps:** Run `atool roadmap validate` and `atool roadmap next` (or `atool team deps <spec-id>` in Team Mode).

## 9. Team Mode Assignment, Identity & Boundary Violations {#team-mode-issues}

- **Symptoms:**
  - `atool team my-work` exits `2` (`Active developer unresolved`).
  - `atool team assign` fails with overlapping `paths` or `db_schemas`.
  - `atool team check` reports `shared_resource_unauthorized_edit` or `other_developer_boundary_violation`.
- **Possible Causes:**
  1. Your `git config user.email` does not match any `email` in `docs/team/roster.yaml`.
  2. Two modules or specs claim overlapping file globs or DB tables.
  3. A `developer` modified a read-only `shared_resources` path or another developer's files.
- **Step-by-Step Solutions:**
  1. Register your member or set identity explicitly:
     ```powershell
     $env:ATOOL_DEVELOPER="bob"
     atool team whoami
     ```
  2. Run `atool team validate` to list every overlapping glob/schema, fix `docs/team/architecture-map.yaml`, and re-approve with `atool approve architecture-map`.
  3. Revert unauthorized edits to shared/other-owner files, coordinate through the `shared-owner` / `lead` or a `foundation_spec`, and re-check.
- **Verification Steps:** Run `atool team validate` and `atool team check <spec-id> --context verify` — both must exit `0`.

## 10. Git Guard-Rail & Merge Conflict Errors {#git-and-merge-conflicts}

- **Symptoms:**
  - `atool git start` fails (`dirty_working_tree`).
  - `atool git push` fails (`missing_remote`).
  - `atool git merge` aborts with a conflict warning.
  - `atool git release` refuses without `--confirm-prod`.
- **Possible Causes:** Uncommitted files in working tree, local-only repository with no `origin`, overlapping edits on two branches, or production-branch safety guard.
- **Step-by-Step Solutions:**
  1. Run `atool git status` to see exact repo mode and dirty files.
  2. Commit (`atool git commit`) or `git stash` before branching.
  3. For local-only repos, omit `--push` until you add a remote (`git remote add origin <url>`).
  4. On merge conflicts (remember `atool git merge` safely ran `git merge --abort` so zero work was lost), pull/rebase the target branch manually, resolve conflict markers in your editor, re-run tests, and retry `atool git merge`.
  5. Preview releases with `atool git release --dry-run` before passing `--confirm-prod`.
- **Verification Steps:** Run `atool git preflight --require-clean` and confirm `Git preflight passed`.

## 11. Integration Gate Failures (`atool team integrate`) {#integration-failures}

- **Symptoms:** `atool team integrate FEAT-002` fails with `missing integration.md`, `still has unchecked '[ ]' criteria`, `upstream dependencies not yet completed/integrated`, or `configured checks failed`.
- **Possible Causes:** Upstream spec is still `IN PROGRESS`, `specs/<id>-<slug>/integration.md` was not created or still has `- [ ]` items, a contract changed (`upstream_drift`), or tests failed after merging features together.
- **Step-by-Step Solutions:**
  1. Check `atool team board` to confirm all upstream `depends_on` specs are `IMPLEMENTED` or `INTEGRATION COMPLETED`.
  2. Create/update `specs/<id>-<slug>/integration.md` with verified `[x]` cross-feature & contract-compatibility test evidence (zero `[ ]` remaining).
  3. Fix any contract drift (`atool check --phase verify --spec <id>`) and confirm `atool verify <id>` exits `0`.
  4. Re-run `atool team integrate <id>`.
- **Verification Steps:** Run `atool team board` and confirm the feature displays `Integration Completed` (`INTEGRATION COMPLETED`) and `docs/team/BOARD.md` refreshed cleanly.

## 12. Team Mode Authorization & Role Blocks (`exit 1`) {#team-authorization-errors}

- **Symptoms:**
  - Mutating commands (`atool roadmap add|start|complete`, `atool approve`, `atool team assign|preset|member`) fail with `exit 1` (`identity_unresolved`, `missing_lead`, `spec_unassigned`, `spec_owned_by_other`, `lead_only_action`, `lead_only_completion`, or `force_requires_lead`).
  - `atool roadmap validate` fails because a spec's `owner` is not registered in `docs/team/roster.yaml`.
- **Possible Causes:**
  1. Neither `ATOOL_DEVELOPER` nor `git config user.email` matches an entry in `docs/team/roster.yaml` (`--dev` only works on read-only views).
  2. A Developer attempted a Lead-only action (creating features, approving artifacts, changing presets/roster, or using `--force`) or tried to work on an unassigned / peer-owned spec.
  3. `workflow.team.lead_only_completion: true` (`strict` preset) requires a Lead to finalize completion/integration.
- **Step-by-Step Solutions:**
  1. Configure your Git email (`git config user.email "you@company.dev"`) or set `ATOOL_DEVELOPER`, then verify with `atool team whoami` and `atool team validate-roster`.
  2. Inspect your authorized work queue with `atool roadmap next` and `atool team my-work`.
  3. Ask a Lead Developer to assign the spec (`atool team assign <SPEC-ID> --owner <your-id>`) or finalize completion when `lead_only_completion: true`.
- **Verification Steps:** Run `atool team authorize spec.implement --spec <SPEC-ID> --json` and confirm `allowed: true` (`exit 0`).
