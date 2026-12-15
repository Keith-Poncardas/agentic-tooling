# `agentic-tooling` (`atool`)

**Universal Spec-Driven Development (SDD) scaffolding, multi-agent adapter sync, and deterministic workflow CLI.**

`agentic-tooling` (`atool`) eliminates the repetitive work of setting up agent rules, skills, project contexts, memory files, and SDD workflows across repositories. Initialize once with `atool init`, configure `.agentic/config.yaml`, and execute a disciplined 6-phase workflow inside your favorite AI coding agent—with **zero LLM API keys** and **zero Bash/PowerShell script duplication**.

### Day-1 Workflow (0 → 1 Build: Initial 6-Phase SDD)

```mermaid
flowchart LR
    P1["1. atool init / sync"] --> P2["2. /agentic-context"]
    P2 --> P3["3. /agentic-grill + approve"]
    P3 --> P4A["4a. /agentic-db (or skip)"]
    P3 --> P4B["4b. /agentic-design (or skip)"]
    P4A --> P5["5. /agentic-roadmap"]
    P4B --> P5
    P5 --> P6["6. /agentic-spec -> /agentic-plan -> /agentic-implement -> /agentic-verify"]
    P6 -->|"atool roadmap complete (repeat next spec)"| P5
```

### Day-2 Workflow (1 → N: Future Features & Bug Fixes Loop)

Once your project is built or in progress, use `/agentic-feature` and `/agentic-fix` instead of re-running Phases 2–5. Even if your prompt is **raw or vague**, Day-2 follows the exact same zero-ambiguity discipline as Day-1: **Sanitize & Draft (zero coding) → `/agentic-grill <ID>` → Hard CLI Approval Gate → `/agentic-implement` → `/agentic-verify`**:

```mermaid
flowchart TD
    Start["Day-2 Vague Request in AI Agent"] --> Choice{"Feature or Bug Fix?"}

    Choice -->|"/agentic-feature (vague idea or batch)"| FSanitize["1. Sanitize & Draft Only (No Coding): atool brief + Impact Scan -> draft + Open Questions"]
    FSanitize --> FKind{"Single or Batch?"}

    FKind -->|"Single (FEAT-NNN draft)"| FGrill["2. /agentic-grill FEAT-NNN -> Clear ALL Open Questions -> atool approve spec FEAT-NNN"]
    FGrill --> FTier{"Tier 1 or Tier 2?"}
    FTier -->|"Tier 1: Small / Medium"| FImpl["3. /agentic-implement FEAT-NNN (embedded tasks)"]
    FTier -->|"Tier 2: Large Feature"| FPlan["3a. /agentic-plan FEAT-NNN -> 3b. /agentic-implement FEAT-NNN"]
    FImpl --> FVerify["4. /agentic-verify FEAT-NNN -> Sign-off -> atool roadmap complete"]
    FPlan --> FVerify

    FKind -->|"Batch / Epic (BATCH-NNN draft)"| FBGrill["2. /agentic-grill BATCH-NNN -> Approve -> Queue FEAT-001..N (PLANNED)"]
    FBGrill -->|"Loop 1 spec at a time"| FNext["/agentic-feature FEAT-NNN"]
    FNext --> FGrill

    FVerify -.->|"Next queued FEAT or new Day-2 request"| Start

    Choice -->|"/agentic-fix (vague bug or QA list)"| XSanitize["1. Sanitize & Diagnose Only (No Coding): atool brief + Root-Cause Scan -> draft + Open Questions"]
    XSanitize --> XKind{"Single or Batch?"}

    XKind -->|"Single (FIX-NNN draft, Hotfix Bypass)"| XGrill["2. /agentic-grill FIX-NNN (or direct approve if 0 Open Qs) -> atool approve fix FIX-NNN"]
    XGrill --> XImpl["3. /agentic-implement FIX-NNN (Surgical Patch + Regression Test)"]
    XImpl --> XVerify["4. /agentic-verify FIX-NNN -> Sign-off -> complete + memory add lessons"]

    XKind -->|"Batch QA Bugs (BATCH-NNN draft)"| XBGrill["2. /agentic-grill BATCH-NNN -> Approve -> Queue FIX-001..N (PLANNED)"]
    XBGrill -->|"Loop 1 fix at a time"| XNext["/agentic-fix FIX-NNN"]
    XNext --> XGrill

    XVerify -.->|"Next queued FIX or return to active feature"| Start
```

#### Day-2 Command Loop Cheat Sheet

| Scenario | Exact Command Sequence (Loop) |
|---|---|
| **Small / Medium Feature (Tier 1)** | `/agentic-feature <vague idea>` *(draft only)* → `/agentic-grill FEAT-NNN` *(clear ambiguities & approve)* → `/agentic-implement FEAT-NNN` → `/agentic-verify FEAT-NNN` |
| **Large Feature (Tier 2)** | `/agentic-feature <vague big idea>` *(draft only)* → `/agentic-grill FEAT-NNN` *(approve + surgical doc sync)* → `/agentic-plan FEAT-NNN` → `/agentic-implement FEAT-NNN` → `/agentic-verify FEAT-NNN` |
| **Multiple Features / Epic (Tier 3)** | `/agentic-feature <list of features or epic>` *(writes `BATCH-NNN` draft)* → `/agentic-grill BATCH-NNN` *(approves & queues `FEAT-001..N`)* → repeat `/agentic-feature FEAT-001` → `/agentic-grill FEAT-001` → `/agentic-implement` → `/agentic-verify` one by one |
| **Single Bug Fix (Mode A)** | `/agentic-fix <vague bug>` *(diagnoses & writes `fix.md` draft)* → `/agentic-grill FIX-NNN` *(or direct approve if 0 open questions)* → `/agentic-implement FIX-NNN` → `/agentic-verify FIX-NNN` *(+ auto memory lesson)* |
| **Batch QA Bugs (Mode B)** | `/agentic-fix <list of bugs>` *(writes `BATCH-NNN` draft grouped by root cause)* → `/agentic-grill BATCH-NNN` *(approves & queues `FIX-001..N`)* → repeat `/agentic-fix FIX-001` → `/agentic-grill FIX-001` → `/agentic-implement FIX-001` → `/agentic-verify FIX-001` one by one |

> **Hard Ambiguity Gate:** `atool approve spec|fix|batch <ID>` deterministically rejects approval if any unchecked `- [ ]` item remains under `## Open Questions & Ambiguities`, and `atool check --phase implement --spec <ID>` blocks coding until `status: approved`. If a prompt is already crystal-clear (0 open questions), you can confirm immediate approval after reviewing the sanitized draft and jump straight to `/agentic-implement <ID>` (or `/agentic-plan <ID>`).

---

## Core Capabilities

- **One-Command Greenfield & Brownfield Setup + Migration:** `atool init <dir>`, `atool init --here`, or `atool migrate [--from <legacy-doc>]` scaffolds `.agentic/`, `docs/`, `specs/`, auto-detects stack/DB/UI/legacy docs/AI configs, snapshots legacy context verbatim with provenance, and pairs with `/agentic-migrate` to build code-first SDD baselines (`origin: baseline` in `roadmap.yaml`).
- **Multi-Agent Adapter Compiler (`atool sync`):** Write skills and rules once in `.agentic/core/` + `.agentic/custom/` and compile them natively for **Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, and **agent-neutral `AGENTS.md`** simultaneously.
- **Brownfield-Safe Root Files & Upgrades:** Shared root files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) use `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->` marker blocks, while `atool upgrade` tracks `.agentic/core/` via SHA-256 hashes in `.agentic/manifest.json` so your customizations are never silently overwritten.
- **Deterministic Gates, Ambiguity Lock & Drift Detection:** Standardized YAML frontmatter (`status`, `version`, `upstream_hashes`), `atool check --spec <ID> --json`, and `atool approve` catch unapproved prerequisites, unresolved `Open Questions & Ambiguities`, and stale downstream artifacts immediately (skipping historical `IMPLEMENTED`/`SUPERSEDED` specs).
- **Day-2 Features & Bug Fixes (`/agentic-feature`, `/agentic-fix`, `/agentic-grill <ID>`):** Strictly separates **Sanitize & Draft** (zero coding) from **Rigorous Grilling & Approval** and **Execution**—backed by `atool brief --json`, `BATCH-NNN` intake briefs, hotfix sequential-lock bypass, and `atool roadmap add|sync-hashes`.
- **Living Development Roadmap:** Machine-readable `docs/roadmap/roadmap.yaml` with DAG validation, sequential locking, automatic phase rollups, and auto-rendered `docs/roadmap/ROADMAP.md`.
- **Pluggable UI/UX Design Skills & Custom Design Context:** Supports built-in `/agentic-design`, importing external/team design skills via `atool skill import <path> --set-design`, delegating to already-installed global agent skills (`--design-skill frontend-design`), and ingesting custom references dropped into `docs/design/references/`—or skipping cleanly with `--no-design` for UI-free apps.
- **Optional Git Workflow & Release Management (`atool git` + `/agentic-git`):** 100% opt-in (`--git-workflow` or `workflow.git.enabled: true`) end-to-end Git guard rails (`local-only` vs `remote-connected`, dirty-tree & prod-branch protection), standardized branching (`feature/`, `fix/`, `refactor/`, `hotfix/`), Conventional Commits, SemVer manifest/changelog/tag releases, conflict-safe merges with hotfix back-merge, and opt-in deployment prep.
- **Optional Multi-Developer & Team Development Mode (`workflow.mode: individual | team`, `atool team` + `/agentic-team`):** 100% opt-in Team Mode (`--mode team` / `--team` or `atool team init`) alongside a zero-overhead Individual Mode default. Establishes disjoint module & file/directory ownership (`docs/team/architecture-map.yaml`), read-only shared resources & DB migration governance, versioned cross-feature contracts (`docs/team/contracts/<id>.md`) with SHA-256 drift locks, low-conflict isolated per-spec assignments (`docs/team/features/<spec-id>.yaml`), contract-first parallel execution, configurable boundary guards (`strict | warn | off`), 6-state integration tracking (`PENDING INTEGRATION` → `INTEGRATION COMPLETED` gated on `integration.md`), centralized `docs/team/BOARD.md`, developer views (`atool team my-work`), and dynamic `team-workflow` adapter rules auto-pruned in Individual Mode.
- **Git-Tracked Memory System:** Structured Markdown files under `.agentic/memory/` (`decisions.md`, `conventions.md`, `glossary.md`, `lessons-learned.md`) with `atool memory add|list`.

---

## Prerequisites

- **Python 3.11+**
- Optional: **Git** (all `atool` workflows work cleanly with or without Git)
- One or more AI coding agents: **Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, or any agent supporting `AGENTS.md`

---

## Installation (Plug-and-Play)

### Windows (PowerShell) — 1-line plug-and-play (auto-configures PATH for current & future terminals)

```powershell
irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex

# Or install with uv:
uv tool install git+https://github.com/Keith-Poncardas/agentic-tooling.git
# From a local checkout:
uv tool install .
```

### macOS / Linux

```bash
curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh
```

### Zero-Install One-Shot Run (`uvx` — no PATH setup needed)

```bash
uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool init --here --agent antigravity
```

### Manual `uv` / `pipx` / `pip`

```bash
uv tool install git+https://github.com/Keith-Poncardas/agentic-tooling.git
# or: pipx install git+https://github.com/Keith-Poncardas/agentic-tooling.git
```

Verify installation:

```bash
atool --version
```

---

## Quick Start

### 1. Initialize a project (Phase 1)

```bash
# Greenfield project
atool init my-project --agent antigravity,claude

# Or inside an existing repository (brownfield-safe)
cd existing-repo
atool init --here --agent antigravity,claude,cursor
```

### 2. Run Phases 2–6 inside your AI coding agent

| Phase | Slash Command | What Happens |
|---|---|---|
| **Phase 2** | `/agentic-context` | Captures raw vision (inline or file) into immutable `docs/context/raw-requirements.md` and drafts `docs/context/project-context.md`. |
| **Phase 3 / Day-2** | `/agentic-grill` | Critically grills ambiguities and stamps approval on `project-context.md`, `FEAT-NNN`, `FIX-NNN`, or `BATCH-NNN` (queuing approved batches into `roadmap.yaml`). |
| **Phase 4a** | `/agentic-db` | Designs a paradigm-adaptive Mermaid ERD (`docs/database/erd.md`) + `docs/database/architecture.md` (or marks `not-applicable` for DB-free apps). |
| **Phase 4b** | `/agentic-design` | Builds `docs/design/design-system.md` (+ optional `tokens.json`), ingesting `docs/design/references/` and any configured `workflow.design.preferred_skill` (or marks `not-applicable` for UI-free apps). |
| **Phase 5** | `/agentic-roadmap` | Builds a dependency-ordered `docs/roadmap/roadmap.yaml`, validates DAG order, and renders `docs/roadmap/ROADMAP.md`. |
| **Phase 6a** | `/agentic-spec` | Starts the next roadmap spec (`atool roadmap start`), drafts `specs/<id>-<slug>/spec.md`, and approves it. |
| **Phase 6b** | `/agentic-plan` | Generates `plan.md` and ordered `tasks.md` for the active specification. |
| **Phase 6c / Day-2** | `/agentic-implement` | Implements an approved `tasks.md` (Full-SDD), Fast-Track `spec.md`, or surgical `fix.md` (hard-gated on `status: approved` + 0 open ambiguities). |
| **Phase 6d / Day-2** | `/agentic-verify` | Audits acceptance/regression criteria into `verification.md`, runs `atool verify`, stamps `IMPLEMENTED`, and logs bug-fix lessons to memory. |
| **Brownfield Migration** | `/agentic-migrate` | Scans an existing codebase (`atool migrate --json`), reconciles legacy docs against real code, surfaces conflicts under `Open Questions`, and drafts aligned SDD docs + baseline `roadmap.yaml` (`origin: baseline`). |
| **Day-2 Intake** | `/agentic-feature` | **Sanitize & Draft only (zero coding):** runs `atool brief --json` + impact scan and creates a `FEAT-NNN` or `BATCH-NNN` draft with explicit `Open Questions` for `/agentic-grill`. |
| **Day-2 Intake** | `/agentic-fix` | **Diagnose & Draft only (zero coding):** isolates root cause and creates a `FIX-NNN` (with hotfix bypass) or `BATCH-NNN` draft with explicit `Open Questions` for `/agentic-grill`. |
| **Optional Git Workflow** | `/agentic-git` | Centralized Git & release assistant using `atool git` guard rails (local-only & remote-safe branching, AI-authored Conventional Commits, SemVer releases, conflict-safe merges, and deployment prep). |
| **Optional Team Mode** | `/agentic-team` | Multi-developer architecture & coordination assistant (roster, `architecture-map.yaml` boundaries, cross-feature contracts, conflict-free `atool team assign`, boundary checks, `BOARD.md`, and `integration.md` sign-off). |

### 3. Migrating an Existing (Brownfield) Project into SDD

Already have a working codebase or legacy spec/PRD docs (e.g., `context/project.md`, `PRD.md`, `.cursorrules`)? Run `atool migrate` inside your repo:

```bash
# Dry-run scan first (zero file changes)
atool migrate --scan-only

# Non-destructive init + verbatim snapshot of legacy docs
atool migrate --from context/project.md --agent antigravity,claude
```

Then run **`/agentic-migrate`** inside your AI coding agent. It inspects the real codebase + snapshotted legacy docs, drafts aligned SDD artifacts (`docs/context/project-context.md`, `docs/architecture/overview.md`, `.agentic/memory/*`, and a baseline `docs/roadmap/roadmap.yaml` with `origin: baseline` for shipped capabilities), surfaces every legacy-vs-code conflict under `## Open Questions & Ambiguities`, and pauses for `/agentic-grill` + explicit human approval.

### 4. Synchronizing Existing Projects After Updating `atool`

Already initialized a repo with an older version of `atool`? Update the CLI, then run **one command** inside your project to pull new core skills/templates/rules, non-destructively add new `.agentic/config.yaml` defaults, and recompile all enabled IDE/agent slash commands:

```bash
atool upgrade
# Equivalent shortcut:
atool sync --upgrade
```

*(If you run plain `atool sync` on a project whose `.agentic/core/` is behind your installed `atool` version, it will automatically alert you with a tip to run `atool upgrade`.)*

### 5. Optional Git Workflow & Release Management (`atool git` + `/agentic-git`)

`agentic-tooling` includes an **optional, opt-in** Git workflow and release management module that standardizes branching, Conventional Commits, SemVer versioning, conflict-safe merges, and deployment prep—while enforcing repository guard rails for both **local-only** and **remote-connected** repos.

#### A. Enable the Module (Opt-In)

```bash
# New project
atool init my-project --agent antigravity,claude --git-workflow

# Existing (brownfield) project
atool migrate --git-workflow

# Already-initialized project
atool upgrade
atool config set workflow.git.enabled true
```

Enabling `workflow.git.enabled: true` automatically compiles dynamic `git-workflow` rules across all enabled AI agents (and prunes them automatically if you disable it later).

- **Default strategy (`gitflow`):** `main` (production) + `develop` (integration). `feature/*`, `fix/*`, and `refactor/*` branch off `develop`; `hotfix/*` branches off `main`.
- **Simpler solo strategy (`github-flow`):** `atool config set workflow.git.strategy github-flow` (`main` + short-lived branches).
- **Pull Request mode (protected remote branches):** `atool config set workflow.git.merge_mode pr` (pushes branch and invokes/emits `gh pr create`).

#### B. End-to-End Git Lifecycle

```mermaid
flowchart LR
    G0["0. atool git status / preflight"] --> G1["1. atool git start feature|fix|refactor|hotfix"]
    G1 --> G2["2. /agentic-git commit (or atool git commit)"]
    G2 --> G3["3. atool git merge (full verify + conflict abort)"]
    G3 -->|"hotfix/* back-merges to develop"| G4["4. atool git version + release (--pre or --confirm-prod)"]
    G4 --> G5["5. atool git deploy-prep (opt-in --deploy only)"]
```

#### C. Operating via AI Agent (`/agentic-git`)

Use `/agentic-git` inside Antigravity, Claude Code, Cursor, Copilot, or Gemini CLI so the agent runs preflight checks, reads `git diff --staged`, writes clean Conventional Commit messages, and orchestrates `atool git` commands safely:

```text
/agentic-git start feature user-auth
/agentic-git commit
/agentic-git merge
/agentic-git release
/agentic-git push
/agentic-git deploy-prep
```

#### D. Complete Terminal CLI Cheat Sheet (`atool git`)

| Step | Command | What Happens |
|---|---|---|
| **Inspect & Guard Rails** | `atool git status` / `atool git preflight [--require-clean] [--require-remote]` | Detects `no-git`, `local-only`, or `remote-connected`, commit history, dirty tree, detached `HEAD`, prod branch, and `origin` remote. |
| **Init `develop` Branch** | `atool git init-branches` | Creates `develop` off `main` in `gitflow` mode cleanly (no-op in `github-flow`). |
| **Start Work Branch** | `atool git start <feature\|fix\|refactor\|hotfix> "<name>"` | Roots `feature/`, `fix/`, `refactor/` off `develop` (auto-bootstrapping `develop` from `main` if absent) and `hotfix/` off `main`. Blocks dirty trees. |
| **Conventional Commit** | `atool git commit -a -m "feat(auth): add login"` *(or `--auto`)* | Validates Conventional Commit syntax (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, scopes, `!`), runs lightweight `lint`/`typecheck`, and blocks direct commits on `main`. |
| **Merge Branch** | `atool git merge [--delete-branch] [--confirm-prod] [--push] [--pr]` | Auto-routes `feature/* → develop`, `develop → main`, and `hotfix/* → main` (+ auto back-merge to `develop`). Runs full `atool verify` and aborts cleanly on conflicts. |
| **Check Next SemVer** | `atool git version [--bump auto\|major\|minor\|patch] [--pre alpha\|beta\|rc]` | Analyzes Conventional Commits since the last tag and previews the next SemVer version, tag, and detected version files. |
| **Pre-Release (Dev)** | `atool git release --pre rc [--push]` | Bumps manifests + `CHANGELOG.md` and creates an annotated pre-release tag (`vX.Y.Z-rc.1`) on `develop`. |
| **Production Release** | `atool git release --dry-run` → `atool git release --confirm-prod [--push]` | Merges `develop → main`, syncs detected version files (`pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION`) + `CHANGELOG.md`, tags `vX.Y.Z` on `main`. |
| **Guarded Push** | `atool git push [--remote origin] [--tags]` | Verifies the expected remote exists before pushing; fails fast with actionable setup instructions on local-only repos. |
| **Deployment Prep** | `atool git deploy-prep --env <dev\|prod> [--deploy --confirm-prod]` | Verifies branch separation, SemVer tag on `HEAD` (for `prod`), and passing checks. **Never** deploys unless `--deploy` is passed and `commands.deploy_dev` / `commands.deploy_prod` is configured. |

#### E. Built-In Guard Rails & Safety Guarantees

- **Local-Only Safe:** Repositories without a remote (`origin`) support full local branching, committing, merging, and tagging. Remote push commands fail fast with `missing_remote` and exact setup hints instead of crashing halfway.
- **Production Branch Protection:** Direct feature work and unguarded commits on `main` are blocked; production merges and releases require explicit `--confirm-prod` and full passing `atool verify` checks (`test`, `lint`, `typecheck`, `build`).
- **Zero-Data-Loss Conflict Handling:** Any merge conflict immediately triggers `git merge --abort`, restores your branch cleanly, and lists conflicting files for safe manual resolution.
- **Zero Auto-Deploy:** `atool git release` and `atool git deploy-prep` stop at "tagged & deployment-ready" unless you explicitly pass `--deploy` (plus `--confirm-prod` for production) and have configured `commands.deploy_dev` / `commands.deploy_prod`.

### 6. Optional Multi-Developer & Team Development Mode (`atool team` + `/agentic-team`)

Projects default to lightweight **Individual Mode** (`workflow.mode: individual`), creating zero `docs/team/` files and zero team rules so solo developers experience no extra overhead. When collaborating across multiple developers or squads, opt in to **Team Mode** to distribute features **at the architectural and specification level** before coding begins.

#### A. Enable Team Mode (Opt-In)

```bash
# New greenfield project
atool init my-project --agent antigravity,claude --team

# Existing (brownfield) project
atool migrate --mode team

# Already-initialized project (non-destructive)
atool team init                 # sets workflow.mode = team, scaffolds docs/team/ (seeds lead from git config)
atool team mode individual      # switch back to Individual Mode (preserves docs/team/, prunes team-workflow rule)
```

Enabling `workflow.mode: team` automatically compiles dynamic `team-workflow` rules across all enabled AI agents (and prunes them automatically if you switch back to `individual`).

#### B. End-to-End Architecture-First Team Lifecycle

```mermaid
flowchart LR
    T0["0. atool team init + member add"] --> T1["1. /agentic-team architect -> architecture-map.yaml + approve"]
    T1 --> T2["2. atool team contract new -> approve contract"]
    T2 --> T3["3. atool team assign + deps (contract-first unlock)"]
    T3 --> T4["4. Parallel Dev (distinct owners) + atool team check"]
    T4 --> T5["5. /agentic-verify -> PENDING INTEGRATION"]
    T5 --> T6["6. specs/<id>/integration.md -> atool team integrate -> INTEGRATION COMPLETED"]
```

#### C. Operating via AI Agent (`/agentic-team`)

Use `/agentic-team` inside Antigravity, Claude Code, Cursor, Copilot, or Gemini CLI to partition modules, author contracts, assign specs without overlaps, audit boundary compliance, and verify cross-feature integration:

```text
/agentic-team architect          # Partition modules, shared resources & DB schemas in docs/team/architecture-map.yaml
/agentic-team contract auth-api  # Author & approve docs/team/contracts/auth-api.md
/agentic-team assign             # Distribute specs into isolated docs/team/features/<spec-id>.yaml files
/agentic-team check FEAT-002     # Verify working-tree edits against declared boundaries & contract hashes
/agentic-team board              # Refresh docs/team/BOARD.md & review integration queue
/agentic-team integrate FEAT-002 # Audit specs/FEAT-002-*/integration.md and stamp INTEGRATION COMPLETED
```

#### D. Complete Terminal CLI Cheat Sheet (`atool team`)

| Step | Command | What Happens |
|---|---|---|
| **Mode & Status** | `atool team init` / `atool team mode <individual\|team>` / `atool team status [--dev <id>]` | Switches modes non-destructively, scaffolds `docs/team/` (`roster.yaml`, `architecture-map.yaml`), and inspects roster/contracts/active developer. |
| **Roster & Identity** | `atool team member add\|list\|remove` / `atool team whoami [--dev <id>]` | Manages `docs/team/roster.yaml` (`lead`, `developer`, `shared-owner`, optional `--team` squad) and resolves identity (`--dev` → `ATOOL_DEVELOPER` → `git config user.email`). |
| **Contracts** | `atool team contract new <id> --owner <dev>` / `atool team contract list` / `atool approve contract <id>` | Creates & lists versioned `docs/team/contracts/<id>.md` files and locks approval with the Hard Ambiguity Gate + SHA-256 drift tracking. |
| **Boundaries & Assign** | `atool approve architecture-map` / `atool team assign <spec> --owner <dev> [--module <mod>]` / `atool team validate` | Validates disjoint file/dir globs, read-only shared resources, DB schema & migration ownership, and contract completeness before persisting isolated `docs/team/features/<spec>.yaml`. |
| **Deps & Guards** | `atool team deps <spec>` / `atool team check <spec> [--context dev\|verify\|integrate] [--override]` | Checks contract-first parallel readiness & shared `foundation_spec` locks; enforces `workflow.team.boundary_enforcement` (`strict \| warn \| off`) against changed files & contract drift. |
| **Board & Views** | `atool team board [--owner <dev>] [--status <state>]` / `atool team my-work [--dev <id>]` | Aggregates all 6 states (`Not Started`, `In Progress`, `Implemented`, `Pending Integration`, `Integration Completed`, `Blocked`), renders `docs/team/BOARD.md`, and shows each developer's assigned specs, usable shared components, and blockers. |
| **Integration Gate** | `atool team integrate <spec> [--skip-verify] [--force]` | Enforces `specs/<id>/integration.md` (all `[x]`), passing `atool verify`, zero contract drift, and completed upstream dependencies before stamping `INTEGRATION COMPLETED`. |

#### E. Built-In Conflict-Prevention & Solo Guarantees

- **Zero-Overhead Individual Mode:** Default `workflow.mode: individual` creates zero `docs/team/` artifacts, emits zero `team-workflow` rules, keeps `atool brief --json` compact, and preserves the classic 5-status roadmap lifecycle.
- **Merge-Conflict-Safe Storage:** Per-feature assignments live in isolated `docs/team/features/<spec-id>.yaml` files and per-interface contracts live in `docs/team/contracts/<id>.md`, avoiding noisy Git conflicts across parallel feature branches.
- **Contract-First Parallelism:** Dependent features unlock for parallel development across distinct developers once upstream shared contracts are approved (`atool approve contract <id>`), while enforcing `max_active_per_developer` and blocking overlapping active boundaries.
- **Shared Primitive & DB Migration Governance:** Feature developers consume `shared_resources` read-only; modifying shared primitives or another module's DB migrations is flagged (`warn` exit `2` in `dev`, `strict` exit `1` in `verify`/`integrate`) unless performed by a `shared-owner`/`lead` or the resource's `foundation_spec`.

---

## Supported AI Coding Agents

| Adapter Key | Agent | Generated Files |
|---|---|---|
| `generic` *(always on)* | Agent-Neutral | `AGENTS.md` (managed marker block) |
| `antigravity` | Google Antigravity | `.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md` |
| `claude` | Claude Code | `CLAUDE.md` (managed block), `.claude/skills/*/SKILL.md` |
| `cursor` | Cursor | `.cursor/rules/*.mdc`, `.cursor/commands/*.md` |
| `copilot` | GitHub Copilot | `.github/copilot-instructions.md` (managed block), `.github/prompts/*.prompt.md` |
| `gemini` | Gemini CLI | `GEMINI.md` (managed block), `.gemini/commands/*.toml` |

---

## Key `atool` CLI Commands

- `atool init [dir] [--here] [--agent ...] [--no-db] [--no-design] [--design-skill <name>] [--git-workflow] [--mode <individual|team>] [--team] [--no-git]` — Scaffold & configure a project
- `atool migrate [--from <path> ...] [--scan-only] [--agent ...] [--no-db|--db] [--no-design|--design] [--git-workflow] [--mode <individual|team>] [--team] [--json]` — Scan an existing repository, initialize `.agentic/` non-destructively using smart stack/DB/UI detection, and snapshot legacy docs into `docs/context/raw-requirements.md`
- `atool sync [--upgrade] [--force]` — Recompile `.agentic/core/` + `.agentic/custom/` into enabled agent adapters (detects outdated core assets; `--upgrade` upgrades first)
- `atool upgrade [--force]` — Safely upgrade `.agentic/core/`, non-destructively migrate missing config defaults, and re-sync all adapters
- `atool status [--json]` — View artifact approvals, drift warnings, and roadmap progress
- `atool brief [--json]` — Emit a deterministic project context manifest (canonical docs, roadmap, memory, and drift) for Day-2 changes
- `atool check [--phase <name>] [--spec <id>] [--json]` — Deterministic gate, spec/fix ambiguity check & SHA-256 drift validator (`0` ok, `2` warn/drift, `1` error)
- `atool approve <project-context|database|design|roadmap|architecture-map|contract|spec|fix|batch> [id] [--force]` — Explicitly approve an artifact (rejects if unchecked `Open Questions` remain unless `--force`)
- `atool config show|get|set` — Inspect or update `.agentic/config.yaml`
- `atool git status|preflight|init-branches|start|commit|version|merge|release|push|deploy-prep` — Optional Git guard rails, branching, Conventional Commits, SemVer releases, safe merges, and opt-in deployment prep
- `atool team status|init|mode|whoami|member|contract|assign|unassign|validate|deps|check|board|my-work|integrate` — Optional Individual vs Team Mode, architectural boundaries, shared contracts, conflict guards, `BOARD.md`, and integration verification gate
- `atool roadmap validate|render|next|add|start|block|supersede|complete|sync-hashes` — Manage `roadmap.yaml`, Day-2 changes, and `ROADMAP.md`
- `atool verify [spec-id] [--json]` — Execute configured `test`, `lint`, `typecheck`, `build` commands
- `atool memory add|list` — Manage `.agentic/memory/` entries
- `atool skill new|import|list` — Create or import custom/design skills into `.agentic/custom/skills/` and sync across all agents

---

## Documentation

- [Installation & Setup Guide](docs/installation.md)
- [6-Phase Workflow Guide](docs/workflow-guide.md)
- [CLI & Skills Reference](docs/cli-and-skills-reference.md)
- [Configuration & Directory Structure](docs/configuration.md)
- [Custom Skills, Overrides & Adapters](docs/custom-skills.md)
- [Troubleshooting Guide](docs/troubleshooting.md)

---

## Development & Contributing

```bash
uv sync
uv run pytest -v
uv run ruff check src tests
uv build
```
