---
title: Introduction to agentic-tooling (atool)
description: Discover what agentic-tooling (atool) is, the problems it solves, how it works with AI coding agents, and how Individual Mode and v0.4.0 Team Mode organize software projects from idea to verified release.
badge: v0.4.0
keywords: [atool, introduction, sdd, spec-driven development, ai coding agent, overview, individual mode, team mode, v0.4.0]
---

## What is agentic-tooling (atool)? {#what-is-atool}

`agentic-tooling`—run from the terminal using the short command **`atool`**—is a free, open-source Python command-line tool that gives you and your AI coding agent a clear, repeatable blueprint for building software.

If you are new to programming or AI-assisted coding, think of `atool` as **a project architect's binder combined with an automated quality inspector**:

- Instead of typing vague requests into an AI chat and hoping the code works, `atool` helps you capture what you want to build, resolve every unclear detail *before* writing code, organize features in the right order, and verify every feature with automated checks.
- Instead of copying and pasting instructions across different AI editors, `atool` stores your rules and workflows in one central `.agentic/` folder and automatically compiles native files for **Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, and **agent-neutral `AGENTS.md`**.

:::tip
You can switch this documentation between **English (EN)** and **Filipino (FIL)** at any time using the toggle in the top bar—you will stay on the exact same page and section.
:::

## What Problems Does It Solve? {#problems-solved}

Building software with AI coding agents is fast, but without structure it commonly runs into five painful problems:

1. **Vague prompts create hidden bugs and rework:** Jumping straight from a rough idea into code forces the AI agent to guess business rules, edge cases, and folder structures.
2. **Context gets lost between sessions:** As projects grow, AI agents forget earlier architectural decisions, naming conventions, and lessons learned from past bug fixes.
3. **Duplicated agent setup across editors:** Maintaining separate `CLAUDE.md`, `.cursor/rules/`, `.agents/`, `.github/copilot-instructions.md`, and `GEMINI.md` files by hand causes instructions to drift out of sync.
4. **Fragile shell scripts across operating systems:** Hand-written `.sh` and `.ps1` helper scripts frequently break between Windows PowerShell, macOS, and Linux.
5. **Multi-developer collisions in team projects:** When multiple people build features in parallel with AI agents, two developers can accidentally edit the same files, break shared components or database migrations, or build against outdated API assumptions.

## Why It Was Created & Main Capabilities {#main-capabilities}

`agentic-tooling` was created to make **Spec-Driven Development (SDD)** effortless on Day-1 (brand-new projects), on Brownfield repositories (existing codebases), and on Day-2 (ongoing features and bug fixes).

| Capability | What It Gives You |
|---|---|
| **One-Command Scaffolding & Migration** | Start a new project (`atool init`) or safely onboard an existing codebase (`atool migrate`) without overwriting your existing code or docs. |
| **Multi-Agent Adapter Compiler** | Write rules and workflows once in `.agentic/` and run `atool sync` to generate native skills, workflows, prompts, and rules for up to 6 AI agent formats simultaneously. |
| **Deterministic Approval Gates & Drift Checks** | Every core document carries YAML frontmatter and a SHA-256 fingerprint. `atool check` and `atool approve` catch unapproved specs, unanswered open questions, and outdated downstream docs instantly. |
| **Living Development Roadmap** | `docs/roadmap/roadmap.yaml` tracks every feature, dependency order, and completion status, automatically rendering a readable `docs/roadmap/ROADMAP.md`. |
| **Day-2 Sanitize → Grill → Gate Loop** | Turn vague feature ideas (`/agentic-feature`) or bug reports (`/agentic-fix`) into clear specs or multi-feature `BATCH-NNN` plans before touching any source code. |
| **Optional Git Workflow & Releases** | Opt-in guarded branching (`gitflow` or `github-flow`), Conventional Commits, SemVer tags, `CHANGELOG.md` syncing, conflict-safe merges, and deployment prep via `atool git` and `/agentic-git`. |
| **Optional Multi-Developer Team Mode (v0.4.0)** | Opt-in team roster, architectural feature boundaries, shared component & database migration ownership, versioned cross-feature contracts, `docs/team/BOARD.md`, and gated integration via `atool team` and `/agentic-team`. |

## Who Should Use It? {#who-should-use}

- **Complete beginners & students:** Follow clear step-by-step checklists where the AI asks clarifying questions first and explains what happens next at every stage.
- **Solo developers & indie builders:** Stay fast in lightweight [Individual Mode](doc:individual-development) with zero team configuration overhead, while keeping specs, memory, and automated verification disciplined.
- **Software teams & multi-agent organizations:** Keep every developer aligned across different AI IDEs using one `.agentic/` source of truth, and opt into [Team Mode](doc:team-development) to isolate feature ownership and prevent merge and integration conflicts.

## How It Differs from Traditional Workflows {#traditional-vs-sdd}

| Aspect | Traditional / Ad-Hoc AI Coding | Spec-Driven Development with `atool` |
|---|---|---|
| **Starting a feature** | Type a prompt and immediately generate code | Capture requirements → clarify all open questions (`/agentic-grill`) → approve spec → implement |
| **Handling ambiguity** | AI guesses silently, causing surprises later | **Hard Ambiguity Gate** blocks `atool approve` while any `- [ ]` open question remains |
| **Tracking progress** | Scattered chat history or manual TODO lists | Machine-validated `docs/roadmap/roadmap.yaml` + auto-rendered `ROADMAP.md` (and `BOARD.md` in Team Mode) |
| **Verification** | "Looks good to me" manual guessing | Dual gate: acceptance evidence in `verification.md` + automated `atool verify` + explicit human sign-off |
| **Keeping docs in sync** | Docs go stale immediately after code changes | SHA-256 `upstream_hashes` detect drift automatically via `atool check` |

## How It Works with AI Coding Agents {#how-it-works-with-agents}

A core design principle of `agentic-tooling` is **Zero LLM API Keys inside `atool`**:

- **`atool` (Python CLI)** handles all **deterministic** work locally on your computer: creating folders, validating YAML, computing SHA-256 hashes, checking roadmap dependency graphs, running tests/linters, checking Team Mode ownership boundaries, and compiling adapter files. It outputs both human-friendly terminal tables and machine-readable `--json` for AI agents.
- **Your AI Coding Agent** (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, etc.) executes the **15 built-in `/agentic-*` slash skills** for reasoning, asking grilling questions, writing specs, authoring code, and reviewing acceptance evidence.

:::important
Because `atool` never calls any LLM API directly, you **do not** need to buy or configure OpenAI, Anthropic, or Gemini API keys to install or run `atool`. Everything runs inside the AI coding agent you already use.
:::

## Supported Development Modes {#development-modes}

Starting in **v0.4.0** and upgraded with full role governance in **v0.6.0**, `agentic-tooling` offers two opt-in development modes controlled by `workflow.mode` in `.agentic/config.yaml`:

1. **Individual Mode (`workflow.mode: individual`, default):** Built for solo developers. Creates zero `docs/team/` files and zero team rules, keeping your repository clean and lightweight while enforcing sequential one-spec-at-a-time focus (with hotfix `FIX-*` bypass). Learn more in [Individual Development](doc:individual-development).
2. **Team Mode (`workflow.mode: team`, opt-in):** Built for 2+ developers or squads. Adds progressive governance presets (`lite` | `standard` | `strict`), interactive `/agentic-assign-team` onboarding, enforced Lead Developer vs. Developer feature authorization (`team_auth.py`), collaborative Team-Oriented Roadmaps with role-filtered actionable queues, plus `docs/team/` architectural boundaries, versioned cross-feature contracts, and a 6-state integration gate. Learn more in [Team Development (v0.6.0)](doc:team-development).

## Supported Technologies & Environments {#supported-environments}

Based directly on `pyproject.toml`, `src/agentic_tooling/config.py`, and `src/agentic_tooling/adapters/`:

- **Operating Systems:** Windows (including Windows PowerShell 5.1 & PowerShell 7+), macOS, and Linux.
- **Python Runtime:** Python **3.11 or newer** (supports 3.11, 3.12, 3.13+).
- **Runtime Dependencies:** Only 3 lightweight Python packages (`typer`, `rich`, `pyyaml`) installed automatically by `uv`, `pipx`, or `pip`.
- **Supported AI Coding Agents (Compiled Adapters):**
  - **Google Antigravity** (`.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md`)
  - **Claude Code** (`CLAUDE.md`, `.claude/skills/*/SKILL.md`)
  - **Cursor** (`.cursor/rules/*.mdc`, `.cursor/commands/*.md`)
  - **GitHub Copilot** (`.github/copilot-instructions.md`, `.github/prompts/*.prompt.md`)
  - **Gemini CLI** (`GEMINI.md`, `.gemini/commands/*.toml`)
  - **Agent-Neutral (`AGENTS.md`)** — always generated so Windsurf, Cline, Codex CLI, OpenCode, and other tools work out of the box.
- **Auto-Detected Target Project Stacks:** While `atool` works with **any** programming language, `atool init` and `atool migrate` automatically detect verification commands (`test`, `lint`, `typecheck`, `build`) for **Python** (`pyproject.toml`), **Node.js / TypeScript** (`package.json` with `npm`, `pnpm`, `yarn`, `bun`), **Go** (`go.mod`), and **Rust** (`Cargo.toml`).

## Complete Development Workflow Overview {#workflow-overview}

```mermaid caption="High-level Day-1 and Day-2 Spec-Driven Development flow with agentic-tooling (atool)"
flowchart LR
  P1["1. Setup: atool init or atool migrate"] --> P2["2. Context: /agentic-context"]
  P2 --> P3["3. Grill & Approve: /agentic-grill"]
  P3 --> P4["4. Optional DB & UI: /agentic-db & /agentic-design"]
  P4 --> P5["5. Roadmap: /agentic-roadmap"]
  P5 --> P6["6. Spec -> Plan -> Implement -> Verify"]
  P6 -->|"atool roadmap complete"| P5
  P6 -.->|"Ongoing work"| D2["Day-2: /agentic-feature & /agentic-fix"]
```

Ready to prepare your computer? Continue to [Prerequisites](doc:prerequisites) or jump straight to the [Installation Guide](doc:installation).
