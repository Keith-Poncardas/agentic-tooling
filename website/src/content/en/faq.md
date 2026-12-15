---
title: Frequently Asked Questions (FAQ)
description: Beginner-friendly answers to the most common questions about agentic-tooling (atool v0.4.0)—zero-LLM CLI design, AI IDE compatibility, solo vs team workflows, upgrades, and safety guard rails.
keywords: [faq, beginner questions, zero-llm, api keys, pricing, individual vs team, upgrade, custom skills, git, windows]
---

## General & Getting Started {#general}

### Do I need to be an experienced programmer to use `agentic-tooling`? {#need-experience}

No! `agentic-tooling` (`atool`) is specifically helpful for beginners because it guides your AI coding assistant step by step. Instead of expecting you to know every technical detail upfront, `/agentic-grill` asks clear, plain-language questions until every requirement is crystal clear before any code is written. Start with our [Prerequisites](doc:prerequisites) and [Quick Start](doc:quick-start) guides.

### Does `atool` call an LLM or cost API tokens? {#does-it-cost-tokens}

**No.** The `atool` CLI itself is 100% **zero-LLM**, local-first Python. It never sends your code anywhere, needs no API keys, and costs nothing to run. You bring whichever AI coding editor you already use (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, etc.) to run the `/agentic-*` slash skills.

### Which AI coding agents and operating systems are supported? {#supported-agents-os}

- **AI Agents (6 built-in adapters):** Antigravity (App/CLI/IDE), Claude Code, Cursor, GitHub Copilot, Gemini CLI, plus universal `AGENTS.md` for any other AI coding tool.
- **Operating Systems:** Windows (PowerShell 5.1 / 7), macOS, and Linux—requiring only Python `3.11+` (`uv` recommended) and optional Git.

---

## Workflows, Modes & Existing Projects {#workflows-and-modes}

### Can I use `atool` on an existing project that already has code? {#existing-project}

**Yes!** Never run a blank Day-1 workflow on an existing codebase—use [Brownfield Project Migration](doc:features/brownfield-migration) (`atool migrate --from README.md` followed by `/agentic-migrate`). It scans your repository non-destructively, treats your shipped code as ground truth, preserves legacy docs verbatim, and builds a baseline roadmap without touching your source files.

### Do I have to use Team Mode if I'm working alone? {#need-team-mode}

**No.** Team Mode (`v0.4.0`) is 100% optional. Every new project defaults to **Individual Mode** (`workflow.mode: individual`), which creates zero `docs/team/` files and keeps your workflow lightweight. You can opt into Team Mode anytime later with a single non-destructive command (`atool team init`).

### Can I turn off the Database or UI Design phases? {#disable-db-design}

**Yes.** Pass `--no-db` and/or `--no-design` during `atool init` or `atool migrate`, or toggle them later with:
```bash
atool config set workflow.database.enabled false
atool config set workflow.design.enabled false
```
Disabled phases automatically report `not-applicable` in `atool status` and `atool check`.

---

## Safety, Upgrades & Git {#safety-and-git}

### Will `atool upgrade` overwrite my custom skills, specs, or `README.md`? {#upgrade-safety}

**No.** `atool upgrade` only updates unmodified files inside `.agentic/core/` and appends missing defaults to `.agentic/config.yaml`. It **never** overwrites:
- Your custom skills, rules, agents, or prompts in `.agentic/custom/`
- Your immutable raw requirements (`docs/context/raw-requirements.md`) or design assets (`docs/design/references/`)
- Your specs (`specs/`), roadmap (`docs/roadmap/`), memory (`.agentic/memory/`), or team files (`docs/team/`)
- Your handwritten prose outside `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->` in `AGENTS.md` or `CLAUDE.md`

### Can I use `atool` without GitHub or without Git at all? {#without-git}

**Yes.** Pass `--no-git` on `atool init` / `atool migrate` if you do not use Git. And if you *do* use Git locally without a GitHub remote yet, the Optional Git Workflow (`atool git`) explicitly detects `local-only` mode and works cleanly without ever failing on a missing `origin`.

### Does `atool git release` automatically deploy my app to production? {#auto-deploy}

**Never.** By design (`workflow.git.deploy.auto_deploy: false`), `atool git release` only bumps versions, updates `CHANGELOG.md`, and creates an annotated Git tag. Deployment commands (`commands.deploy_dev` / `commands.deploy_prod`) **only** execute when you configure them and explicitly pass `--deploy` (plus `--confirm-prod` for production).

---

## Bilingual Docs & Contributing {#bilingual-docs}

### How do I switch between English and Filipino on this documentation website? {#language-switch}

Click the **`EN | FIL`** switcher in the top header bar anytime. Your current page and section anchor (`#...`) stay preserved, and your choice is remembered in your browser (`localStorage`). You can also search using English CLI commands like `atool team check` or `boundary` even while browsing in Filipino mode!
