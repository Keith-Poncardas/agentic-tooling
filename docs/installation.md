# Installation & Setup Guide

## Prerequisites

- **Python 3.11 or newer** (`python --version`)
- **Package runner** (one of):
  - [`uv`](https://docs.astral.sh/uv/) (recommended)
  - [`pipx`](https://pipx.pypa.io/)
  - `pip` inside a virtual environment
- **Optional:** Git (`git --version`) — required only if you want `atool init` to initialize Git or use `workflow.git.branch_per_spec: true`.

---

## Installing `atool` (Plug-and-Play)

### Option 1: One-Line Plug-and-Play Installer (Recommended)

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
```
Installs `uv` if missing, installs `atool` from GitHub, persists `%USERPROFILE%\.local\bin` to Windows User `PATH` and your PowerShell `$PROFILE`, and injects it into the **current terminal session immediately**—so `atool` works right away with zero manual `$env:PATH` editing and zero IDE restart.

**macOS / Linux:**
```bash
curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh
```

### Option 2: Zero-Install One-Shot (`uvx`)

Run directly without installing globally or touching `PATH`:
```bash
uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool init --here --agent antigravity
```

### Option 3: Manual `uv tool` / `pipx`

```bash
uv tool install git+https://github.com/Keith-Poncardas/agentic-tooling.git
uv tool update-shell
# Or with pipx:
pipx install git+https://github.com/Keith-Poncardas/agentic-tooling.git
```

### Option 4: Local Editable Install (for contributors)

```bash
git clone https://github.com/Keith-Poncardas/agentic-tooling.git
cd agentic-tooling
uv sync
uv run atool --version
```

---

## Initializing Projects

### Greenfield (New Directory)

```bash
atool init my-service
```

When run in an interactive terminal, `atool init` prompts for:
1. Project name
2. Enabled AI coding agents (`antigravity,claude,cursor,copilot,gemini`)
3. Whether the project uses a database (Phase 4)
4. Whether to auto-create a Git branch per specification in Phase 6

For scripting or CI, pass `--non-interactive` (`-y`) and explicit flags:

```bash
atool init my-service --agent antigravity,claude,cursor --non-interactive
```

For UI apps with a preferred external/global design skill (e.g., `frontend-design` or `ui-ux-pro-max`):

```bash
atool init my-web-app --agent antigravity,claude --design-skill frontend-design --non-interactive
```

For database-free & UI-free projects (CLI tools, libraries, SDKs):

```bash
atool init my-cli --no-db --no-design --agent antigravity,claude --non-interactive
```

### Brownfield (Existing Repository)

```bash
cd /path/to/existing-repo
atool init --here --agent claude,copilot
```

Brownfield safety guarantees:
- Existing application code is **never touched**.
- Common manifests (`pyproject.toml`, `package.json`, `go.mod`, `Cargo.toml`) are inspected to suggest `commands.test`, `commands.lint`, `commands.typecheck`, and `commands.build` in `.agentic/config.yaml`.
- Pre-existing `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md` files keep all existing prose outside the `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->` managed block.
