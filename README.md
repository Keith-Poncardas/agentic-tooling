<div align="center">

<img src="website/public/favicon.svg" width="76" height="76" alt="agentic-tooling (atool) logo" />

# `agentic-tooling` (`atool`)

**Universal Spec-Driven Development (SDD) CLI, Multi-Agent Adapter Compiler & Optional Team Architecture Engine**

*Write project context, rules, and skills once — compile natively across 6 AI coding agents, enforce deterministic ambiguity & drift gates, and scale seamlessly from solo builds to conflict-free multi-developer teams.*

<p>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/version-v0.6.0-4F46E5?style=flat-square" alt="Version v0.6.0" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" /></a>
  <a href="#supported-ai-coding-agents"><img src="https://img.shields.io/badge/AI%20Agents-6%20Adapters-10B981?style=flat-square" alt="6 AI Coding Agents" /></a>
  <a href="#official-bilingual-documentation-website"><img src="https://img.shields.io/badge/Docs-EN%20%26%20FIL%20(44%20Guides)-6366F1?style=flat-square" alt="Bilingual Docs EN & FIL" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/license-MIT-slate?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <a href="#install-in-30-seconds"><strong>Install</strong></a> ·
  <a href="#quick-start"><strong>Quick Start</strong></a> ·
  <a href="#how-atool-works"><strong>Workflows</strong></a> ·
  <a href="#individual-vs-team-mode-v060"><strong>v0.6.0 Team Mode</strong></a> ·
  <a href="#optional-git-workflow--releases"><strong>Git Workflow</strong></a> ·
  <a href="#official-bilingual-documentation-website"><strong>Bilingual Docs</strong></a> ·
  <a href="#cli-command-index"><strong>CLI Reference</strong></a>
</p>

</div>

---

> [!TIP]
> **Official Bilingual Documentation Website (English & Filipino):** Explore 22 paired EN + FIL beginner-friendly guides (44 pages total) with instant `Ctrl+K` search, Mermaid diagrams, copyable PowerShell/macOS/Linux commands, and a full **v0.6.0 Team-Based Agentic Workflow** walkthrough inside [`website/`](website/) — ready to preview locally or deploy to Vercel.

---

## Why `agentic-tooling`?

AI coding agents are fast, but ad-hoc prompting breaks down as repositories grow: agents hallucinate requirements, drift from architecture docs, duplicate rules across IDEs, and collide when multiple developers work in parallel.

`atool` fixes this with **zero LLM API keys** and **zero per-IDE rule duplication**:

| Without `atool` (Ad-Hoc Prompting) | With `agentic-tooling` (`atool`) |
|---|---|
| Vague prompts jump straight to code and silent assumptions | **Hard Ambiguity Gate:** `atool approve` blocks implementation while any `- [ ]` open question remains |
| Copy-pasting rules across `CLAUDE.md`, `.cursor/`, `.agents/`, Copilot & Gemini | **Write Once, Sync Everywhere:** `.agentic/core/` + `.agentic/custom/` compiles cleanly to **6 AI agents** via `atool sync` |
| Stale specs & architecture docs silently rot after changes | **SHA-256 Drift Detection:** `atool check` catches upstream context, schema, design, or contract drift deterministically |
| Brownfield repos require rewriting legacy docs from scratch | **Code-First Brownfield Onboarding:** `atool migrate` + `/agentic-migrate` reconciles real code vs. legacy PRDs safely |
| Multiple developers trigger overlapping edits & unauthorized changes | **v0.6.0 Team Mode:** Progressive presets (`lite`/`standard`/`strict`), `/agentic-assign-team`, Lead vs. Developer feature authorization, collaborative roadmaps & boundary guards |
| Agents run reckless Git commands or push directly to `main` | **Optional Git Guard Rails:** Protected `main`, Conventional Commits, SemVer releases, conflict abort & zero auto-deploy |

---

## Install in 30 Seconds

**Prerequisites:** Python **3.11+** · Optional **Git** · Any supported AI coding agent.

### Windows (PowerShell) — 1-line plug-and-play *(auto-configures `PATH`)*

```powershell
irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
```

### macOS / Linux

```bash
curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh
```

### Alternative: `uv` / `uvx` / `pipx`

```bash
# Global tool install (recommended for uv users)
uv tool install git+https://github.com/Keith-Poncardas/agentic-tooling.git

# Zero-install one-shot run (no PATH changes needed)
uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool init --here --agent antigravity

# Or via pipx
pipx install git+https://github.com/Keith-Poncardas/agentic-tooling.git
```

Verify installation:

```bash
atool --version
```

---

## Quick Start

Pick the path that matches your project:

### 1. Start a New Project (Greenfield)

```bash
atool init my-project --agent antigravity,claude
# Optional flags: --no-db | --no-design | --design-skill <name> | --git-workflow | --team
```

Then open `my-project` in your AI coding agent and start with `/agentic-context`.

### 2. Onboard an Existing Repository (Brownfield)

Already have working code and legacy docs (`PRD.md`, `README.md`, `.cursorrules`, etc.)?

```bash
atool migrate --scan-only                                       # Dry-run scan (zero file changes)
atool migrate --from docs/PRD.md --agent antigravity,claude     # Non-destructive init + verbatim snapshot
```

Then run **`/agentic-migrate`** inside your AI agent to reconcile real codebase truth against legacy docs, surface discrepancies under `Open Questions`, and generate a baseline `roadmap.yaml` (`origin: baseline`).

### 3. Upgrade an Existing `atool` Repository

```bash
atool upgrade          # Safely updates .agentic/core/, migrates missing config defaults & re-syncs all agents
# Equivalent shortcut: atool sync --upgrade
```

> [!NOTE]
> `atool upgrade` tracks `.agentic/core/` via SHA-256 hashes in `.agentic/manifest.json` and **never** overwrites `.agentic/custom/`, `docs/context/raw-requirements.md`, or `docs/design/references/`.

---

## How `atool` Works

### Day-1 Workflow (0 → 1: Structured 6-Phase SDD)

```mermaid
flowchart LR
    P1["1. atool init / sync"] --> P2["2. /agentic-context"]
    P2 --> P3["3. /agentic-grill + approve"]
    P3 --> P4A["4a. /agentic-db (opt)"]
    P3 --> P4B["4b. /agentic-design (opt)"]
    P4A --> P5["5. /agentic-roadmap"]
    P4B --> P5
    P5 --> P6["6. /agentic-spec -> /agentic-plan -> /agentic-implement -> /agentic-verify"]
    P6 -->|"atool roadmap complete"| P5
```

### Day-2 Workflow (1 → N: Features, Epics & Bug Fixes)

Once a project is active, never re-run Phases 2–5. Even rough or vague prompts follow one disciplined loop: **Sanitize & Draft (zero coding) → `/agentic-grill <ID>` → Hard CLI Approval → `/agentic-implement` → `/agentic-verify`**:

| Scenario | Exact Slash-Command Loop |
|---|---|
| **Small / Medium Feature (Tier 1)** | `/agentic-feature <idea>` → `/agentic-grill FEAT-NNN` → `/agentic-implement FEAT-NNN` → `/agentic-verify FEAT-NNN` |
| **Large Cohesive Feature (Tier 2)** | `/agentic-feature <big idea>` → `/agentic-grill FEAT-NNN` → `/agentic-plan FEAT-NNN` → `/agentic-implement FEAT-NNN` → `/agentic-verify FEAT-NNN` |
| **Multi-Feature Epic (Tier 3)** | `/agentic-feature <list / epic>` *(writes `BATCH-NNN`)* → `/agentic-grill BATCH-NNN` *(queues `FEAT-001..N`)* → execute 1 spec at a time |
| **Urgent Bug Fix (Hotfix Bypass)** | `/agentic-fix <bug>` *(diagnoses & drafts `fix.md`)* → `/agentic-grill FIX-NNN` → `/agentic-implement FIX-NNN` → `/agentic-verify FIX-NNN` *(logs lesson)* |
| **Batch QA Bug Dump** | `/agentic-fix <bug list>` *(groups by root cause in `BATCH-NNN`)* → `/agentic-grill BATCH-NNN` *(queues `FIX-001..N`)* → fix 1 at a time |

> [!IMPORTANT]
> **Hard Ambiguity Gate:** `atool approve spec|fix|batch <ID>` deterministically rejects approval if any unchecked `- [ ]` item remains under `## Open Questions & Ambiguities`, and `atool check --phase implement --spec <ID>` blocks coding until `status: approved`. If a draft already has zero ambiguities, confirm approval and jump straight to implementation.

<details>
<summary><strong>Browse All 15 Built-In Slash Skills (click to expand)</strong></summary>

| Skill | Phase / Scope | What It Does |
|---|---|---|
| `/agentic-migrate` | Brownfield | Scans existing codebase + legacy docs, reconciles code-first truth, drafts aligned SDD baseline. |
| `/agentic-context` | Phase 2 | Captures raw vision into immutable `docs/context/raw-requirements.md` and drafts `docs/context/project-context.md`. |
| `/agentic-grill` | Phase 3 / Day-2 | Interactively clears every `- [ ]` ambiguity in `project-context.md`, `FEAT-NNN`, `FIX-NNN`, or `BATCH-NNN` before approval. |
| `/agentic-db` | Phase 4a | Designs paradigm-adaptive Mermaid ERD (`docs/database/erd.md`) + `architecture.md` (or marks `not-applicable`). |
| `/agentic-design` | Phase 4b | Builds `docs/design/design-system.md` (+ optional `tokens.json`) using `docs/design/references/` and any `preferred_skill`. |
| `/agentic-roadmap` | Phase 5 | Generates dependency-ordered `docs/roadmap/roadmap.yaml`, validates DAG order, and renders `ROADMAP.md` (including collaborative team ownership & conflict maps in Team Mode). |
| `/agentic-spec` | Phase 6a | Starts the next roadmap item (`atool roadmap start`) and drafts unambiguous `specs/<id>-<slug>/spec.md`. |
| `/agentic-plan` | Phase 6b | Produces technical `plan.md` and ordered `tasks.md` for an approved Full-SDD specification. |
| `/agentic-implement` | Phase 6c / Day-2 | Executes approved `tasks.md`, Fast-Track `spec.md`, or surgical `fix.md` with tests (hard-gated on approval & Team Mode assignment). |
| `/agentic-verify` | Phase 6d / Day-2 | Audits acceptance evidence into `verification.md`, runs `atool verify`, stamps `IMPLEMENTED`, logs fix lessons. |
| `/agentic-feature` | Day-2 Intake | **Sanitize & Draft only (zero coding):** runs `atool brief --json` + impact scan and creates `FEAT-NNN` or `BATCH-NNN` (Lead-gated in Team Mode). |
| `/agentic-fix` | Day-2 Intake | **Diagnose & Draft only (zero coding):** isolates root cause and drafts `FIX-NNN` (hotfix bypass) or `BATCH-NNN`. |
| `/agentic-git` | Optional Git | Orchestrates guarded branching, AI-authored Conventional Commits, SemVer releases, safe merges & deploy prep. |
| `/agentic-assign-team` | Optional Team | Interactively parses team members, emails, roles & responsibilities, clarifies ambiguities, validates conflicts, and updates `docs/team/roster.yaml`. |
| `/agentic-team` | Optional Team | Configures presets/guidelines, partitions `architecture-map.yaml`, authors cross-feature contracts, assigns specs conflict-free & verifies integration. |

</details>

---

## Individual vs. Team Mode (`v0.6.0`)

`agentic-tooling` defaults to lightweight **Individual Mode** (`workflow.mode: individual`) with zero team files and zero overhead. When collaborating across multiple developers or squads, opt into **Team Mode** with progressive governance presets (`lite` default / `standard` / `strict`), interactive `/agentic-assign-team` onboarding, enforced Lead Developer vs. Developer feature authorization, and collaborative Team-Oriented Roadmaps:

| Capability | Individual Mode *(Default)* | Team Mode *(Opt-In `v0.6.0`)* |
|---|---|---|
| **Setup & Presets** | Default (`atool init`) — zero `docs/team/` artifacts | `atool init --team [--team-preset lite\|standard\|strict]` or `atool team init --preset lite` (start lightweight, scale up anytime via `atool team preset`) |
| **Team Roster & Guidelines** | None | Interactive `/agentic-assign-team` enforcing unique emails, roles (`lead\|developer\|shared-owner`), `responsibilities`, `>= 1` Lead + optional `docs/team/guidelines.md` |
| **Role Authorization** | Single developer has full control | **Codebase access ≠ feature authorization:** fail-closed mutations (`git user.email` / `ATOOL_DEVELOPER`), Lead-only feature creation/assignment/approval, zero `--force` bypass for Developers |
| **Collaborative Roadmap** | Single-queue `ROADMAP.md` | `roadmap.yaml` `owner`, `priority`, `coordination`/`parallelizable`, `conflict_risks` rendered into Lead + per-Developer sections; role-filtered `atool roadmap next`, `my-work` & `brief` |
| **Boundaries & Contracts** | Handled inside single specs | Optional (`standard`/`strict`) `architecture-map.yaml`, versioned `docs/team/contracts/<id>.md` with SHA-256 drift locks, and `atool team check` boundary guards |
| **Progress & Integration** | 5-state `ROADMAP.md` | 6-state `docs/team/BOARD.md` + `integration.md` gate (`PENDING INTEGRATION` → `INTEGRATION COMPLETED`) when enabled |

```mermaid
flowchart LR
    T0["0. atool init --team + /agentic-assign-team"] --> T1["1. Lead: /agentic-roadmap (owners, priorities, risks)"]
    T1 --> T2["2. Lead: atool team assign / approve roadmap"]
    T2 --> T3["3. Devs: atool roadmap next & my-work (authorized queue only)"]
    T3 --> T4["4. Parallel Dev + authz & boundary guards"]
    T4 --> T5["5. /agentic-verify -> IMPLEMENTED or PENDING INTEGRATION"]
    T5 --> T6["6. (standard/strict) integration.md -> atool team integrate"]
```

<details>
<summary><strong>Team Mode Cheat Sheet (<code>atool team</code>, <code>/agentic-assign-team</code> &amp; <code>/agentic-team</code>)</strong></summary>

```bash
# Enable Team Mode, pick a preset (lite | standard | strict), or switch back to solo
atool team init --preset lite                          # Lightweight Team Mode (Lead authz + collaborative roadmap)
atool team preset standard                             # Upgrade to boundaries, contracts & integration gate
atool team mode individual                             # Switch back to Solo (preserves docs/team/, prunes team rules)

# Roster, validation & identity (or use /agentic-assign-team in your AI agent)
atool team member add --name "Keith" --role lead --email keith@acme.dev --responsibilities "Architecture & assignments"
atool team member add --name "John" --role developer --email john@acme.dev --responsibilities "Auth & profiles"
atool team member update john --responsibilities "Auth, profiles & settings"
atool team validate-roster                             # Verify >= 1 Lead, unique valid emails & zero conflicts
atool team whoami                                      # Resolves --dev (read-only) -> ATOOL_DEVELOPER -> git user.email
atool team authorize spec.implement --spec P1-S2       # Read-only authorization preflight (exit 0 allowed, 1 denied)

# Collaborative roadmap & ownership (synced with docs/team/features/<spec-id>.yaml)
atool roadmap add --kind feature --title "User Login" --owner john --priority high --coordination independent
atool team assign P1-S2 --owner john --path "src/auth/**"
atool roadmap render                                   # Renders Lead + per-Developer ROADMAP.md + conflict risk map
atool roadmap next --dev john                          # Role-filtered actionable tasks (Developers see own specs only)

# Optional boundaries, contracts, board & integration gate (standard / strict presets)
atool approve architecture-map                         # Lock disjoint module boundaries & shared_resources
atool team contract new auth-api --owner keith         # Scaffold docs/team/contracts/auth-api.md
atool approve contract auth-api                        # Approve contract & unlock dependent parallel work
atool team validate                                    # Check disjoint globs, DB migrations & contract completeness
atool team deps P1-S3                                  # Check contract-first parallel readiness
atool team check P1-S2 --context dev                   # Guard edited files & upstream contract hashes
atool team board                                       # Refresh docs/team/BOARD.md (all 6 states)
atool team my-work --dev john                          # Personal view: assigned specs, actionable next & risks
atool team integrate P1-S3                             # Enforce specs/P1-S3-*/integration.md + verify -> INTEGRATION COMPLETED
```

Inside your AI agent, run `/agentic-assign-team` to configure members interactively, `/agentic-roadmap` (as Lead) to generate a collaborative roadmap, and `/agentic-team` for presets, boundaries, contracts, assignments, board, and integration.

</details>

---

## Optional Git Workflow & Releases

100% opt-in (`--git-workflow` or `atool config set workflow.git.enabled true`) standardized Git & SemVer release engine supporting both **`gitflow`** (`main` + `develop`) and **`github-flow`** (`main` + short-lived branches):

- **Local-Only Safe:** Full branching, committing, merging, and tagging without requiring a remote; remote push commands fail fast with actionable guidance when `origin` is absent.
- **Protected Production (`main`):** Blocks direct feature work and unguarded commits on `main`; production merges/releases require `--confirm-prod` and full passing `atool verify`.
- **Zero-Data-Loss Conflict Handling:** Any merge conflict triggers `git merge --abort` immediately and reports conflicting files cleanly.
- **Zero Auto-Deploy:** Releases stop at "tagged & deployment-ready" unless you explicitly pass `--deploy` (plus `--confirm-prod` for production) with configured deploy hooks.

<details>
<summary><strong>Optional Git Workflow Diagram &amp; Cheat Sheet (<code>atool git</code> &amp; <code>/agentic-git</code>)</strong></summary>

```mermaid
flowchart LR
    G0["0. atool git status / preflight"] --> G1["1. atool git start feature|fix|refactor|hotfix"]
    G1 --> G2["2. /agentic-git commit (Conventional)"]
    G2 --> G3["3. atool git merge (verify + conflict abort)"]
    G3 -->|"hotfix back-merges to develop"| G4["4. atool git version + release"]
    G4 --> G5["5. atool git deploy-prep (opt-in --deploy)"]
```

| Step | Command | Behavior |
|---|---|---|
| **Enable** | `atool init --git-workflow` / `atool config set workflow.git.enabled true` | Compiles dynamic `git-workflow` rules across all enabled AI agents. |
| **Preflight** | `atool git status` / `atool git preflight [--require-clean] [--require-remote]` | Detects `no-git`, `local-only`, or `remote-connected`, dirty tree, branch & remote. |
| **Branch** | `atool git start <feature\|fix\|refactor\|hotfix> "<name>"` | Roots work branches off `develop` (or `main` for `hotfix/` / `github-flow`). |
| **Commit** | `atool git commit -a -m "feat(auth): add login"` *(or `/agentic-git commit`)* | Validates Conventional Commit syntax, runs `lint`/`typecheck`, blocks unguarded `main`. |
| **Merge** | `atool git merge [--delete-branch] [--confirm-prod] [--push] [--pr]` | Full `atool verify`, safe conflict abort, auto hotfix back-merge to `develop`. |
| **Release** | `atool git version` → `atool git release --pre rc` / `--confirm-prod` | SemVer bump, syncs manifests (`pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION`) + `CHANGELOG.md`, tags `vX.Y.Z`. |
| **Push / Deploy** | `atool git push [--tags]` / `atool git deploy-prep --env <dev\|prod> [--deploy]` | Guarded push & opt-in deployment verification (`auto_deploy: false`). |

</details>

---

## Supported AI Coding Agents

Write or customize skills once in `.agentic/custom/` and compile them natively across every enabled adapter via `atool sync`:

| Adapter Key | AI Coding Agent | Generated Target Files |
|---|---|---|
| `generic` *(always on)* | Agent-Neutral | `AGENTS.md` *(managed marker block)* |
| `antigravity` | Google Antigravity | `.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md` |
| `claude` | Claude Code | `CLAUDE.md` *(managed block)*, `.claude/skills/*/SKILL.md` |
| `cursor` | Cursor | `.cursor/rules/*.mdc`, `.cursor/commands/*.md` |
| `copilot` | GitHub Copilot | `.github/copilot-instructions.md` *(managed block)*, `.github/prompts/*.prompt.md` |
| `gemini` | Gemini CLI | `GEMINI.md` *(managed block)*, `.gemini/commands/*.toml` |

<details>
<summary><strong>Generated Project Structure at a Glance</strong></summary>

```text
your-project/
├── .agentic/
│   ├── config.yaml                  # Central workflow, agent, verify, git & team config
│   ├── manifest.json                # SHA-256 hashes protecting core upgrades vs customizations
│   ├── core/                        # Managed skills, templates, agents & rules (updated by atool upgrade)
│   ├── custom/                      # Your overrides & imported skills (never overwritten)
│   └── memory/                      # Git-tracked decisions, conventions, glossary & lessons-learned
├── docs/
│   ├── context/                     # raw-requirements.md (immutable) + project-context.md (authoritative)
│   ├── database/                    # Optional erd.md + architecture.md
│   ├── design/                      # Optional design-system.md, tokens.json & references/
│   ├── roadmap/                     # roadmap.yaml (source of truth) -> ROADMAP.md (rendered)
│   ├── changes/                     # Day-2 BATCH-NNN-*.md multi-item intake briefs
│   └── team/                        # Optional (Team Mode only): roster.yaml, architecture-map.yaml, contracts/, features/, BOARD.md
├── specs/
│   ├── <SPEC-ID>-<slug>/            # spec.md, plan.md, tasks.md, verification.md (+ integration.md in Team Mode)
│   └── FIX-NNN-<slug>/              # fix.md + verification.md
└── AGENTS.md (+ enabled agent folders)
```

</details>

---

## Official Bilingual Documentation Website

A complete, beginner-friendly **React 19 + Vite 6 + TypeScript + Tailwind CSS v4** documentation platform lives in [`website/`](website/) (completely isolated from the Python wheel/sdist package) with **44 full Markdown guides** (**22 English + 22 Filipino**):

- **Bilingual Experience:** Visible **EN / FIL** header switcher preserving exact page route & `#anchor`, natural Filipino prose keeping technical terms clear, and 100% automated heading-ID parity validation.
- **Modern Docs UX:** Instant `Ctrl+K` / `Cmd+K` client-side search (with cross-language technical term matching), Light/Dark theme toggle, scrollspy Table of Contents, Mermaid diagrams, copyable code & terminal-output blocks, and mobile drawer navigation.
- **Production-Ready for Vercel:** Pre-configured [`website/vercel.json`](website/vercel.json) with SPA deep-link rewrites (`/(.*) -> /index.html`) and immutable `/assets/*` caching.

### Run Locally or Deploy to Vercel

```powershell
# Windows PowerShell (local preview at http://localhost:5173)
cd website; npm install; npm run dev

# Validate & build production bundle
cd website; npm run typecheck; npm test; npm run build
```

```bash
# macOS / Linux
cd website && npm install && npm run dev
```

To deploy to Vercel, import this repository with **Root Directory = `website`** (or run `cd website; vercel --prod` manually). See the full step-by-step guides: [Deployment to Vercel (EN)](website/src/content/en/deployment.md) · [Deployment sa Vercel (FIL)](website/src/content/fil/deployment.md).

### Complete Documentation Map

| Topic | Bilingual Website Guide (EN / FIL) | Repo Markdown Reference |
|---|---|---|
| **Onboarding & Setup** | [Introduction](website/src/content/en/introduction.md) · [Prerequisites](website/src/content/en/prerequisites.md) · [Installation](website/src/content/en/installation.md) · [Quick Start](website/src/content/en/quick-start.md) | [docs/installation.md](docs/installation.md) |
| **Architecture & Config** | [Core Concepts](website/src/content/en/core-concepts.md) · [Configuration](website/src/content/en/configuration.md) | [docs/configuration.md](docs/configuration.md) |
| **Workflows & v0.6.0 Team Mode** | [Workflows](website/src/content/en/development-workflows.md) · [Individual Mode](website/src/content/en/individual-development.md) · [**Team Mode v0.6.0**](website/src/content/en/team-development.md) ([FIL](website/src/content/fil/team-development.md)) | [docs/workflow-guide.md](docs/workflow-guide.md) |
| **Feature-by-Feature Guides** | [Day-1 SDD](website/src/content/en/features/day1-sdd.md) · [Brownfield Migrate](website/src/content/en/features/brownfield-migration.md) · [Day-2 Intake](website/src/content/en/features/day2-features-fixes.md) · [Multi-Agent Sync](website/src/content/en/features/multi-agent-sync.md) · [DB & Design](website/src/content/en/features/database-and-design.md) · [Skills & Memory](website/src/content/en/features/custom-skills-memory.md) · [Git Workflow](website/src/content/en/features/git-workflow.md) | [docs/custom-skills.md](docs/custom-skills.md) |
| **CLI, Skills & Reference** | [CLI Reference](website/src/content/en/commands-and-usage.md) · [15 Slash Skills](website/src/content/en/skills-reference.md) · [Changelog](website/src/content/en/changelog.md) | [docs/cli-and-skills-reference.md](docs/cli-and-skills-reference.md) · [CHANGELOG.md](CHANGELOG.md) |
| **Support & Deployment** | [Troubleshooting](website/src/content/en/troubleshooting.md) · [Beginner FAQ](website/src/content/en/faq.md) · [Vercel Deployment](website/src/content/en/deployment.md) | [docs/troubleshooting.md](docs/troubleshooting.md) |

---

## CLI Command Index

<details>
<summary><strong>View All <code>atool</code> CLI Command Groups (click to expand)</strong></summary>

- `atool init [dir] [--here] [--agent ...] [--no-db] [--no-design] [--design-skill <name>] [--git-workflow] [--mode <individual|team>] [--team] [--team-preset <lite|standard|strict>] [--no-git]` — Scaffold & configure a project
- `atool migrate [--from <path> ...] [--scan-only] [--agent ...] [--no-db|--db] [--no-design|--design] [--git-workflow] [--mode <individual|team>] [--team] [--team-preset <lite|standard|strict>] [--json]` — Brownfield scan, non-destructive setup & verbatim legacy doc snapshot
- `atool sync [--upgrade] [--force]` — Recompile `.agentic/core/` + `.agentic/custom/` into enabled agent adapters
- `atool upgrade [--force]` — Safely upgrade `.agentic/core/`, migrate missing config defaults & re-sync adapters
- `atool status [--json]` — Inspect artifact approvals, SHA-256 drift warnings & roadmap progress
- `atool brief [--json]` — Emit deterministic project context manifest for Day-2 changes (role-filtered in Team Mode)
- `atool check [--phase <name>] [--spec <id>] [--json]` — Gate, ambiguity, Team Mode authorization & SHA-256 drift validator (`0` ok, `2` warn/drift, `1` error/unauthorized)
- `atool approve <project-context|database|design|roadmap|architecture-map|contract|spec|fix|batch> [id] [--force]` — Stamp explicit approval (rejects unresolved Open Questions; Lead-gated in Team Mode)
- `atool config show|get|set` — Inspect or update `.agentic/config.yaml`
- `atool roadmap validate|render|next|add|start|block|supersede|complete|sync-hashes` — Manage `roadmap.yaml` & `ROADMAP.md` (with Team Mode planning metadata & role-filtered `next --dev`)
- `atool verify [spec-id] [--json]` — Run configured `test`, `lint`, `typecheck` & `build` checks
- `atool team status|init|mode|preset|whoami|authorize|validate-roster|member|contract|assign|unassign|validate|deps|check|board|my-work|integrate` — Optional Multi-Developer Team Mode (`v0.6.0`)
- `atool git status|preflight|init-branches|start|commit|version|merge|release|push|deploy-prep` — Optional Git Workflow & SemVer Releases
- `atool memory add|list` — Manage `.agentic/memory/` entries (`decisions`, `conventions`, `glossary`, `lessons-learned`)
- `atool skill new|import|list` — Create, import, or list custom & design skills across all enabled agents

</details>

---

## Development & Contributing

```bash
# Python CLI development & tests
uv sync
uv run pytest -v
uv run ruff check src tests
uv build

# Documentation website tests & build
cd website && npm install && npm run typecheck && npm test && npm run build
```

Contributions, custom agent adapters, and bilingual documentation improvements are welcome! See [CHANGELOG.md](CHANGELOG.md) for release history (`v0.1.0`–`v0.6.0`).
