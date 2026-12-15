---
title: Prerequisites
description: A beginner-friendly checklist of every tool and environment requirement needed before installing agentic-tooling (atool), with check, install, and verify commands for Windows PowerShell, macOS, and Linux.
keywords: [prerequisites, python, uv, pipx, git, powershell, terminal, requirements, windows, macos, linux, ai agent]
---

## Overview of Required vs Optional Tools {#overview}

Before installing `agentic-tooling` (`atool`), make sure your computer has the small set of real requirements verified from `pyproject.toml`, `install.ps1`, and `install.sh`. Nothing extra is invented or hidden:

| Tool | Required? | Purpose |
|---|---|---|
| **Terminal (PowerShell / Bash / Zsh)** | **Required** | Where you type `atool` commands. Already built into Windows, macOS, and Linux. |
| **Python 3.11+** | **Required** | Runtime language that runs `atool` (Note: `uv` can even download Python 3.11+ automatically if missing!). |
| **Package Runner (`uv`, `pipx`, or `pip`)** | **Required** | Installs and runs `atool`. **`uv` is strongly recommended** and is installed automatically by our one-line `install.ps1` / `install.sh` scripts. |
| **Git** | **Recommended (Required for GitHub install & Git Workflow)** | Used by `uv`/`pipx` to install `atool` from GitHub, and required if you enable `workflow.git` or `branch_per_spec`. |
| **AI Coding Agent** | **Recommended** | Executes the `/agentic-*` slash skills (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, or any `AGENTS.md`-compatible agent). |

:::tip
If you use our one-line installer (`install.ps1` on Windows or `install.sh` on macOS/Linux) in the [Installation Guide](doc:installation), it will automatically install **`uv`** for you if it is missing! You still want **Git** installed so `uv` can download `atool` from GitHub.
:::

## 1. Terminal (Command Line) {#terminal}

### What It Is & Why You Need It {#terminal-why}

A **terminal** (also called a shell or command prompt) is a text window where you type commands for your computer to run. You will use it to install `atool`, initialize projects, and check project status.

- **Windows:** Press the **Windows key**, type **PowerShell**, and click **Windows PowerShell** (or open the integrated terminal inside VS Code / Antigravity / Cursor with `` Ctrl+` ``).
- **macOS:** Press `Cmd + Space`, type **Terminal**, and press Enter.
- **Linux:** Press `Ctrl + Alt + T` or open your desktop's Terminal app.

:::note
In Windows PowerShell 5.1, separate multiple commands on one line with `;` (semicolon) instead of `&&`, or simply run one command per line. All examples in this documentation are written to work cleanly in Windows PowerShell!
:::

## 2. Python 3.11 or Newer {#python}

### What It Is & Why You Need It {#python-why}

**Python** is the programming language `agentic-tooling` (`atool`) is written in. `pyproject.toml` requires **Python 3.11 or newer** (`requires-python = ">=3.11"`, tested across 3.11, 3.12, and 3.13).

### Check If Python Is Already Installed {#python-check}

Open your terminal and run:

```terminal
# shell: PowerShell
# caption: Check Python version on Windows
python --version
---output---
Python 3.13.2
```

```terminal
# shell: Bash
# caption: Check Python version on macOS / Linux
python3 --version
---output---
Python 3.12.8
```

If you see `Python 3.11.x`, `3.12.x`, or `3.13.x`, you are already set!

### Install Python (If Missing or Older Than 3.11) {#python-install}

- **Windows (PowerShell via WinGet):**

```terminal
# shell: PowerShell
# caption: Install Python 3.12 using Windows Package Manager (winget)
winget install --id Python.Python.3.12 -e --source winget
```

Or download the official installer from [python.org/downloads](https://www.python.org/downloads/)—make sure to check **"Add python.exe to PATH"** at the bottom of the first installer screen.

- **macOS (Homebrew) / Ubuntu Linux:**

```terminal
# shell: Bash
# caption: Install Python on macOS (Homebrew) or Ubuntu/Debian
# macOS:
brew install python@3.12

# Ubuntu / Debian:
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
```

### Verify Python Installation {#python-verify}

Close and reopen your terminal, then run `python --version` (Windows) or `python3 --version` (macOS/Linux) and confirm the version is `3.11` or higher.

## 3. Package Runner (`uv` Recommended) {#uv}

### What It Is & Why You Need It {#uv-why}

**`uv`** is a fast, modern Python package and tool manager created by Astral. It installs `atool` into an isolated environment so it never conflicts with your other Python projects—and it can even fetch a compatible Python 3.11+ runtime automatically. (Alternatives: `pipx` or `pip` inside a virtual environment.)

### Check If `uv` Is Installed {#uv-check}

```terminal
# shell: PowerShell
# caption: Check whether uv is installed
uv --version
---output---
uv 0.6.10
```

### Install `uv` (If Missing) {#uv-install}

```terminal
# shell: PowerShell
# caption: Install uv on Windows PowerShell
irm https://astral.sh/uv/install.ps1 | iex
```

```terminal
# shell: Bash
# caption: Install uv on macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Verify `uv` Installation {#uv-verify}

Run `uv --version` in your terminal (restart the terminal if Windows says `uv is not recognized`) and confirm a version number prints cleanly.

## 4. Git {#git}

### What It Is & Why You Need It {#git-why}

**Git** is a version control system that saves snapshots (commits) of your project and lets developers work on separate branches safely.

- **Why you need it for installation:** `atool` is installed from its GitHub repository (`git+https://github.com/Keith-Poncardas/agentic-tooling.git`), so `uv` / `pipx` uses Git under the hood to fetch the source.
- **Why you need it during development:** `atool` works even without Git in a folder (`atool init --no-git`), **but** Git is required if you use `atool git` ([Optional Git Workflow](doc:features/git-workflow)), `branch_per_spec`, or [Team Mode](doc:team-development) working-tree boundary checks.

### Check If Git Is Installed {#git-check}

```terminal
# shell: PowerShell
# caption: Check Git version (works on Windows, macOS, and Linux)
git --version
---output---
git version 2.49.0.windows.1
```

### Install Git (If Missing) {#git-install}

```terminal
# shell: PowerShell
# caption: Install Git on Windows via winget
winget install --id Git.Git -e --source winget
```

Or download from [git-scm.com/downloads](https://git-scm.com/downloads). On macOS, run `xcode-select --install` (or `brew install git`); on Ubuntu/Debian, run `sudo apt install -y git`.

### Verify & Configure Your Git Identity {#git-verify}

After installing Git, restart your terminal, confirm `git --version`, and set your name and email (this is also how Team Mode automatically recognizes who you are!):

```terminal
# shell: PowerShell
# caption: Set your global Git name and email
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global --list
---output---
user.name=Your Name
user.email=you@example.com
```

## 5. AI Coding Agent {#ai-agent}

### What It Is & Why You Need It {#ai-agent-why}

An **AI coding agent** is the AI assistant inside your code editor or terminal that reads your project context and executes slash commands like `/agentic-context`, `/agentic-grill`, `/agentic-implement`, and `/agentic-verify`.

Choose **at least one** of the supported agents (you can enable multiple at once in `.agentic/config.yaml`):

| Agent Key (`--agent`) | Tool Name | Native Files Compiled by `atool sync` |
|---|---|---|
| `antigravity` | **Google Antigravity** (App, CLI, Standalone IDE) | `.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md` |
| `claude` | **Claude Code** | `CLAUDE.md`, `.claude/skills/*/SKILL.md` |
| `cursor` | **Cursor IDE** | `.cursor/rules/*.mdc`, `.cursor/commands/*.md` |
| `copilot` | **GitHub Copilot** (VS Code) | `.github/copilot-instructions.md`, `.github/prompts/*.prompt.md` |
| `gemini` | **Gemini CLI** | `GEMINI.md`, `.gemini/commands/*.toml` |
| *(always on)* | **Any `AGENTS.md`-compatible agent** (Windsurf, Cline, Codex CLI, OpenCode) | `AGENTS.md` |

:::note
You do **not** need all five agents. Pick the one you already use (for example `--agent antigravity` or `--agent claude`). You can add or remove agents later anytime with `atool config set agents.enabled ...`.
:::

## Ready to Install? {#next-steps}

Once you have **Python 3.11+** (or **`uv`**) and **Git** ready, move on to the [Installation Guide](doc:installation) for step-by-step installation instructions.
