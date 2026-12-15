---
title: Installation Guide
description: Complete beginner-friendly installation tutorial for agentic-tooling (atool) on Windows PowerShell, macOS, and Linux—covering plug-and-play installers, uvx, pipx, source install, environment variables, verification, and common errors.
keywords: [installation, install.ps1, install.sh, uv, uvx, pipx, path, windows powershell, macos, linux, atool init, verify]
---

## 1. Prepare Your Development Environment {#prepare-environment}

Before running any command, confirm you completed the [Prerequisites](doc:prerequisites) checklist:

- **Where to run installation commands:** Open a fresh **Windows PowerShell** (Windows) or **Terminal** (macOS/Linux). You can be in **any folder** (such as your home directory `C:\Users\<YourName>` or `~`) while installing `atool` globally.
- Confirm Git is available so the installer can download `agentic-tooling` from GitHub:

```terminal
# shell: PowerShell
# caption: Run from any folder to confirm Git is ready
git --version
---output---
git version 2.49.0.windows.1
```

:::note
`atool` only requires 3 lightweight Python runtime dependencies (`typer`, `rich`, `pyyaml`). You do **not** need to install them manually—`uv`, `pipx`, or `pip` downloads and isolates them automatically during installation.
:::

## 2. Choose Your Installation Method {#install-methods}

Pick the option that best fits how you work. **Option 1** is the fastest and easiest for beginners on Windows, macOS, and Linux.

### Option 1: One-Line Plug-and-Play Installer (Recommended) {#option-one-line}

**Where to run:** Any **Windows PowerShell** window (Windows) or **Terminal** (macOS/Linux).

**Windows (PowerShell):**

```terminal
# shell: PowerShell
# caption: Install uv (if missing), install atool, and configure PATH immediately
irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
---output---
==> Installing agentic-tooling (atool)...
==> Installing atool from git+https://github.com/Keith-Poncardas/agentic-tooling.git
Successfully installed: atool 0.4.0
Ready to use right now (no PATH setup or IDE restart required):
  atool init my-project --agent antigravity,claude
  atool init --here --agent antigravity
```

What `install.ps1` does behind the scenes (verified from `install.ps1`):
1. Checks whether `uv` is installed and installs it automatically if missing.
2. Runs `uv tool install --reinstall --upgrade git+https://github.com/Keith-Poncardas/agentic-tooling.git`.
3. Persists `%USERPROFILE%\.local\bin` to your Windows User `PATH` **and** both Windows PowerShell 5.1 and PowerShell 7 `$PROFILE` scripts, and updates `$env:PATH` in your **currently open terminal immediately** so `atool` works right away without restarting your IDE.

**macOS / Linux (Bash / Zsh):**

```terminal
# shell: Bash
# caption: Install uv (if missing) and atool on macOS or Linux
curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh
---output---
==> Installing agentic-tooling (atool)...
==> Installing atool from git+https://github.com/Keith-Poncardas/agentic-tooling.git
Successfully installed: atool 0.4.0
```

:::tip Pinning a Specific Version (`ATOOL_REF`)
Want to install an exact release tag such as `v0.4.0`? Set `ATOOL_REF` before running the installer:
- **Windows PowerShell:** `$env:ATOOL_REF = "v0.4.0"; irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex`
- **macOS / Linux:** `ATOOL_REF=v0.4.0 curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh`
:::

### Option 2: Zero-Install One-Shot (`uvx`) {#option-uvx}

If you already have `uv` and want to try `atool` without installing it globally or touching `PATH`, run it from **inside your target project folder**:

```terminal
# shell: PowerShell
# caption: Run atool directly inside a project folder without global installation
uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool init --here --agent antigravity
```

### Option 3: Manual `uv tool` or `pipx` Install {#option-uv-pipx}

**Where to run:** Any terminal window (once `uv` or `pipx` is installed):

```terminal
# shell: PowerShell
# caption: Install globally with uv tool (or pipx)
uv tool install git+https://github.com/Keith-Poncardas/agentic-tooling.git
uv tool update-shell
```

Or with `pipx`:

```terminal
# shell: Bash
# caption: Alternative global install using pipx
pipx install git+https://github.com/Keith-Poncardas/agentic-tooling.git
```

### Option 4: Clone Repository & Local Editable Install (Contributors) {#option-source}

Use this option if you want to inspect the source code, run `pytest`, or contribute to `agentic-tooling`:

**Where to run:** Inside the parent folder where you keep your code repositories (for example `C:\Users\<YourName>\Documents\GitHub` or `~/projects`):

```terminal
# shell: PowerShell
# caption: Clone agentic-tooling and set up local dev environment with uv
git clone https://github.com/Keith-Poncardas/agentic-tooling.git
cd agentic-tooling
uv sync
uv run atool --version
---output---
atool 0.4.0
```

## 3. Environment Variables & `PATH` {#environment-variables}

`atool` requires **zero API keys** and **zero mandatory environment variables** to run. Only three optional environment variables exist in the codebase:

| Environment Variable | Required? | Purpose |
|---|---|---|
| `PATH` | Auto-configured | Must include `%USERPROFILE%\.local\bin` (Windows) or `$HOME/.local/bin` (macOS/Linux) so typing `atool` works from any directory. `install.ps1` and `install.sh` configure this automatically. |
| `ATOOL_REF` | Optional (installer only) | Pins the Git tag or branch installed by `install.ps1` / `install.sh` (for example `v0.4.0`). |
| `ATOOL_DEVELOPER` | Optional (Team Mode only) | Overrides your active developer ID in [Team Mode](doc:team-development) if you do not want to pass `--dev <id>` or rely on `git config user.email`. |

## 4. Initialize Your First Project {#initialize-tool}

Decide whether you are starting a **brand-new folder** (Greenfield) or adding `atool` to an **existing project** (Brownfield):

### New Project (Greenfield) {#init-greenfield}

**Where to run:** Inside your projects parent folder (e.g. `cd C:\Users\<YourName>\Projects`):

```terminal
# shell: PowerShell
# caption: Create and scaffold a new project folder interactively
atool init my-first-app --agent antigravity,claude
---output---
Initialized agentic-tooling workspace at my-first-app
Enabled agents: antigravity, claude
Workflow mode: individual
Synced 14 skills and adapter rules cleanly.
```

You can also pass flags directly to skip interactive prompts (`--non-interactive` / `-y`):

```terminal
# shell: PowerShell
# caption: Non-interactive setup for a CLI tool (no DB, no UI)
atool init my-cli --no-db --no-design --agent antigravity,claude --non-interactive
```

### Existing Project (Brownfield) {#init-brownfield}

**Where to run:** Inside the root folder of your **existing repository** (`cd path/to/your-existing-repo`):

```terminal
# shell: PowerShell
# caption: First preview what atool detects without modifying any files
atool migrate --scan-only
```

Then initialize non-destructively (preserving all your code and existing docs):

```terminal
# shell: PowerShell
# caption: Non-destructively onboard an existing repo and snapshot legacy docs
atool migrate --from README.md --agent antigravity,claude
```

## 5. Verify Everything Works {#verify-installation}

Run these two checks to be 100% certain `atool` is installed and your project is healthy:

**1. Check the CLI version (from any folder):**

```terminal
# shell: PowerShell
# caption: Verify atool executable and version
atool --version
---output---
atool 0.4.0
```

**2. Check your initialized project status (from inside your project folder):**

```terminal
# shell: PowerShell
# caption: Navigate into your project and inspect status
cd my-first-app
atool status
---output---
Project: my-first-app (mode: individual)
Agents: antigravity, claude
Project Context: missing (run /agentic-context)
Roadmap: missing (run /agentic-roadmap)
```

Seeing the version number and project status table confirms your installation is completely working!

## 6. Common Installation Errors & Solutions {#common-errors}

### Error: `atool : The term 'atool' is not recognized` (Windows PowerShell) {#error-not-recognized}

- **Cause:** Your currently open terminal has not picked up `%USERPROFILE%\.local\bin` on `PATH` yet (common if you installed via `uv tool install` instead of `install.ps1`).
- **Fix (immediate, current window):**

```terminal
# shell: PowerShell
# caption: Add .local\bin to the current PowerShell session and verify
$env:PATH = "$env:USERPROFILE\.local\bin;$env:PATH"
atool --version
```

- **Permanent fix:** Run `uv tool update-shell` or re-run `install.ps1`, then open a new terminal window.

### Error: PowerShell Execution Policy Blocks Scripts {#error-execution-policy}

- **Cause:** Windows may restrict running local `$PROFILE` scripts with `UnauthorizedAccess` / `PSSecurityException`.
- **Fix:** Allow signed/local user scripts safely for your current user account only:

```terminal
# shell: PowerShell
# caption: Enable RemoteSigned execution policy for current user
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### Error: `os error 4551` on Windows Application Control (Contributors) {#error-4551}

- **Cause:** On managed Windows laptops with Windows Defender Application Control, `uv` spawning isolated trampoline subprocesses can trigger `os error 4551`.
- **Fix:** Run the local virtual environment Python directly inside your cloned repo:

```terminal
# shell: PowerShell
# caption: Invoke atool and pytest directly via .venv on restricted Windows machines
.\.venv\Scripts\python.exe -m agentic_tooling.cli --version
.\.venv\Scripts\python.exe -m pytest -v
```

### Error: `git` Not Found During `uv tool install` {#error-git-missing}

- **Cause:** Installing from `git+https://github.com/...` requires the `git` executable on `PATH`.
- **Fix:** Install Git following the [Prerequisites](doc:prerequisites#git) section, reopen your terminal, and re-run the installer.

For more error scenarios, check the full [Troubleshooting Guide](doc:troubleshooting). Next, build your first real project step-by-step in the [Quick Start Guide](doc:quick-start).
