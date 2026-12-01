# `agentic-tooling` (`atool`)

**Universal Spec-Driven Development (SDD) scaffolding, multi-agent adapter sync, and deterministic workflow CLI.**

`agentic-tooling` (`atool`) eliminates the repetitive work of setting up agent rules, skills, project contexts, memory files, and SDD workflows across repositories. Initialize once with `atool init`, configure `.agentic/config.yaml`, and execute a disciplined 6-phase workflow inside your favorite AI coding agent—with **zero LLM API keys** and **zero Bash/PowerShell script duplication**.

```mermaid
flowchart LR
    P1["1. atool init / sync"] --> P2["2. /agentic-context"]
    P2 --> P3["3. /agentic-grill + approve"]
    P3 --> P4A["4a. /agentic-db (or skip)"]
    P3 --> P4B["4b. /agentic-design (or skip)"]
    P4A --> P5["5. /agentic-roadmap"]
    P4B --> P5
    P5 --> P6["6. /agentic-spec -> plan -> implement -> verify"]
    P6 -->|"atool roadmap complete"| P5
```

---

## Core Capabilities

- **One-Command Greenfield & Brownfield Setup:** `atool init <dir>` or `atool init --here` scaffolds `.agentic/`, `docs/`, `specs/`, and auto-detects project test/lint/build commands (`pyproject.toml`, `package.json`, `go.mod`, `Cargo.toml`).
- **Multi-Agent Adapter Compiler (`atool sync`):** Write skills and rules once in `.agentic/core/` + `.agentic/custom/` and compile them natively for **Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, and **agent-neutral `AGENTS.md`** simultaneously.
- **Brownfield-Safe Root Files & Upgrades:** Shared root files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) use `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->` marker blocks, while `atool upgrade` tracks `.agentic/core/` via SHA-256 hashes in `.agentic/manifest.json` so your customizations are never silently overwritten.
- **Deterministic Gates & Drift Detection:** Standardized YAML frontmatter (`status`, `version`, `upstream_hashes`) + `atool check --json` catch unapproved prerequisites and stale downstream artifacts immediately.
- **Living Development Roadmap:** Machine-readable `docs/roadmap/roadmap.yaml` with DAG validation, sequential locking, automatic phase rollups, and auto-rendered `docs/roadmap/ROADMAP.md`.
- **Pluggable UI/UX Design Skills & Custom Design Context:** Supports built-in `/agentic-design`, importing external/team design skills via `atool skill import <path> --set-design`, delegating to already-installed global agent skills (`--design-skill frontend-design`), and ingesting custom references dropped into `docs/design/references/`—or skipping cleanly with `--no-design` for UI-free apps.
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
| **Phase 3** | `/agentic-grill` | Critically grills ambiguities, refines `project-context.md`, and runs `atool approve project-context` once you approve. |
| **Phase 4a** | `/agentic-db` | Designs a paradigm-adaptive Mermaid ERD (`docs/database/erd.md`) + `docs/database/architecture.md` (or marks `not-applicable` for DB-free apps). |
| **Phase 4b** | `/agentic-design` | Builds `docs/design/design-system.md` (+ optional `tokens.json`), ingesting `docs/design/references/` and any configured `workflow.design.preferred_skill` (or marks `not-applicable` for UI-free apps). |
| **Phase 5** | `/agentic-roadmap` | Builds a dependency-ordered `docs/roadmap/roadmap.yaml`, validates DAG order, and renders `docs/roadmap/ROADMAP.md`. |
| **Phase 6a** | `/agentic-spec` | Starts the next roadmap spec (`atool roadmap start`), drafts `specs/<id>-<slug>/spec.md`, and approves it. |
| **Phase 6b** | `/agentic-plan` | Generates `plan.md` and ordered `tasks.md` for the active specification. |
| **Phase 6c** | `/agentic-implement` | Implements `tasks.md` sequentially with tests and conventions. |
| **Phase 6d** | `/agentic-verify` | Audits acceptance criteria into `verification.md`, runs `atool verify`, and stamps `IMPLEMENTED` via `atool roadmap complete` after your confirmation. |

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

- `atool init [dir] [--here] [--agent ...] [--no-db] [--no-design] [--design-skill <name>] [--no-git]` — Scaffold & configure a project
- `atool sync` — Recompile `.agentic/core/` + `.agentic/custom/` into enabled agent adapters
- `atool upgrade [--force]` — Safely upgrade `.agentic/core/` without overwriting local edits
- `atool status [--json]` — View artifact approvals, drift warnings, and roadmap progress
- `atool check [--phase <name>] [--json]` — Deterministic gate & SHA-256 drift validator (`0` ok, `2` warn/drift, `1` error)
- `atool approve <project-context|database|design|roadmap|spec> [spec-id]` — Explicitly approve an artifact
- `atool config show|get|set` — Inspect or update `.agentic/config.yaml`
- `atool roadmap validate|render|next|start|block|supersede|complete` — Manage `roadmap.yaml` & `ROADMAP.md`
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
