---
artifact: fix
status: approved
version: 2
updated_at: '2026-12-04T14:48:56Z'
upstream_hashes:
  project_context: 8ce92ceabcd5064d8e430d7737e5c3c9d040d357a9e32017262b55de66869936
---

# Bug Fix: FIX-001 — Add Optional Git Workflow Operating Guide to README.md

## 1. Traceability & Context Links
- **Fix ID:** `FIX-001` (`kind: fix`, Phase: `FIXES`)
- **Related Spec / Feature:** `FEAT-001`–`FEAT-005` (`GIT-WORKFLOW`, `BATCH-001`)
- **Affected Invariants:** `docs/context/project-context.md` Section 4 (item #7 — Optional Git Workflow & Release Management)

## 2. Verbatim Raw Bug Report
> Paki update yung @[c:\Users\keith\OneDrive\Documents\GitHub\agentic-tooling\README.md] ilagay mo dyan ung mga instruction or guide pano i operate ung git workflow kung pano sya gamitin, para may guide ung developer na gagamit including me

## 3. Symptom & Reproduction
- **Observed Behavior:** `README.md` currently mentions the Optional Git Workflow & Release Management feature only as three scattered one-liners (line 82 bullet under Core Capabilities, line 164 row in the skills table, and line 218 single-line CLI summary), and omits `[--git-workflow]` from the `atool init` and `atool migrate` command summaries (lines 209–210). A developer reading `README.md` has no step-by-step operating guide on how to enable, configure, or operate `/agentic-git` and `atool git` day to day.
- **Expected Behavior:** `README.md` includes a clear, self-contained **Optional Git Workflow & Release Management** operating guide covering opt-in activation, branching strategy (`gitflow` vs `github-flow`), AI agent usage (`/agentic-git`), terminal CLI workflow cheat sheet (`status`, `preflight`, `init-branches`, `start`, `commit`, `version`, `merge`, `release`, `push`, `deploy-prep`), local-only vs remote-connected guard rails, and deployment safety rules—matching actual `v0.3.0` CLI flags and behavior.
- **Reproduction Steps:**
  1. Open `README.md` and read from `## Quick Start` (line 135) through `## Key atool CLI Commands` (line 223).
  2. Observe there is no dedicated section explaining how to enable or operate the Git workflow end-to-end.

## 4. Root Cause Analysis
- **Location:** `README.md` (lines 135–223)
- **Why It Happens:** During `FEAT-005`, detailed Git workflow documentation was added to `docs/workflow-guide.md`, `docs/cli-and-skills-reference.md`, and `docs/configuration.md`, while `README.md` only received brief 1-line summary bullets instead of a complete developer operating guide.

## 5. Surgical Fix Plan & Scope Boundaries
### In Scope (Files & Changes)
- `README.md`:
  1. Add a dedicated **`### 5. Optional Git Workflow & Release Management (`atool git` + `/agentic-git`)`** section under `## Quick Start` containing:
     - **A. How to Opt In** (new project `atool init --git-workflow`, brownfield `atool migrate --git-workflow`, existing repo `atool upgrade && atool config set workflow.git.enabled true`, plus optional single-branch `atool config set workflow.git.strategy github-flow` and optional PR mode `workflow.git.merge_mode pr`).
     - **B. Lifecycle Flow Diagram** (Mermaid flowchart showing `preflight/status` → `start` → `commit` → `merge` → `release` → `deploy-prep`).
     - **C. Operating via AI Agent (`/agentic-git`)** with concrete copy-paste examples (`start`, `commit`, `merge`, `release`, `push`, `deploy-prep`).
     - **D. Complete Terminal CLI Cheat Sheet (`atool git ...`)** table with exact commands, flags, and what each step does (`status`, `preflight`, `init-branches`, `start`, `commit`, `version`, `merge`, `release`, `push`, `deploy-prep`).
     - **E. Built-In Guard Rails & Safety Guarantees** callout (local-only vs remote-connected `origin` detection, dirty-tree & unborn-repo blocking, production `main` protection + `--confirm-prod`, safe `git merge --abort` on conflicts, hotfix back-merge to `develop`, and zero auto-deploy unless `--deploy` is passed & configured).
  2. Update `atool init` and `atool migrate` bullets under `## Key atool CLI Commands` (lines 209–210) to include `[--git-workflow]`.

### Out of Scope
- No Python source code changes (`src/agentic_tooling/`).
- No changes to `/agentic-git` skill behavior (if Autopilot mode is desired, that belongs in a separate `/agentic-feature`).
- No edits to `docs/workflow-guide.md` or `docs/configuration.md`.

## 6. Regression Test Plan & Verification Criteria
- [ ] `README.md` contains a dedicated Optional Git Workflow & Release Management operating guide with opt-in setup, Mermaid lifecycle diagram, `/agentic-git` examples, full `atool git` CLI table (all 10 subcommands), strategy/PR configuration tips, and guard-rail safety guarantees.
- [ ] Every documented CLI subcommand and flag in `README.md` accurately matches `src/agentic_tooling/commands/git_cmd.py`, `init_cmd.py`, and `migrate_cmd.py`.
- [ ] `atool verify FIX-001 --json` (`uv run pytest` and `uv run ruff check src tests`) passes with zero regressions.

## 7. Open Questions & Ambiguities
None — all ambiguities resolved.
