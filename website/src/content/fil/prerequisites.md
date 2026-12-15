---
title: Mga Kailangan (Prerequisites)
description: Beginner-friendly na checklist ng bawat tool at environment requirement bago i-install ang agentic-tooling (atool), kasama ang check, install, at verify commands para sa Windows PowerShell, macOS, at Linux.
keywords: [prerequisites, mga kailangan, python, uv, pipx, git, powershell, terminal, windows, macos, linux, ai agent]
---

## Buod ng mga Kailangan vs Opsyonal na Tool {#overview}

Bago i-install ang `agentic-tooling` (`atool`), siguraduhing handa sa iyong computer ang mga aktuwal na requirement na nakabatay mismo sa `pyproject.toml`, `install.ps1`, at `install.sh`. Walang imbento o dagdag na hidden requirement:

| Tool | Kailangan Ba? | Gamit Nito |
|---|---|---|
| **Terminal (PowerShell / Bash / Zsh)** | **Kailangan** | Dito mo ita-type ang mga `atool` command. Nakainstall na ito nang built-in sa Windows, macOS, at Linux. |
| **Python 3.11+** | **Kailangan** | Programming runtime na nagpapatakbo sa `atool` (Tandaan: kaya rin ng `uv` na mag-download ng Python 3.11+ nang awtomatiko kung wala pa!). |
| **Package Runner (`uv`, `pipx`, o `pip`)** | **Kailangan** | Ginagamit upang i-install at patakbuhin ang `atool`. **Pinakarekomendado ang `uv`** at awtomatiko itong ini-install ng one-line `install.ps1` / `install.sh` scripts. |
| **Git** | **Inirerekomenda (Kailangan sa GitHub install at Git Workflow)** | Ginagamit ng `uv`/`pipx` para i-download ang `atool` mula sa GitHub, at kailangan kung gagamitin ang `workflow.git` o `branch_per_spec`. |
| **AI Coding Agent** | **Inirerekomenda** | Nagpapatakbo ng mga `/agentic-*` slash skills (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, o kahit anong agent na nagbabasa ng `AGENTS.md`). |

:::tip
Kung gagamitin mo ang one-line installer (`install.ps1` sa Windows o `install.sh` sa macOS/Linux) sa [Gabay sa Pag-install](doc:installation), awtomatiko na nitong ii-install ang **`uv`** kung wala ka pa nito! Maganda pa ring nakainstall ang **Git** para makuha ng `uv` ang `atool` mula sa GitHub.
:::

## 1. Terminal (Command Line) {#terminal}

### Ano Ito at Bakit Mo Ito Kailangan {#terminal-why}

Ang **terminal** (tinatawag ding shell o command prompt) ay isang text window kung saan ka nagta-type ng mga command na ipapagawa mo sa computer. Dito mo ii-install ang `atool`, gagawa ng proyekto, at susuriin ang status nito.

- **Windows:** Pindutin ang **Windows key**, i-type ang **PowerShell**, at i-click ang **Windows PowerShell** (o buksan ang integrated terminal sa loob ng VS Code / Antigravity / Cursor gamit ang `` Ctrl+` ``).
- **macOS:** Pindutin ang `Cmd + Space`, i-type ang **Terminal**, at pindutin ang Enter.
- **Linux:** Pindutin ang `Ctrl + Alt + T` o buksan ang Terminal app sa desktop mo.

:::note
Sa Windows PowerShell 5.1, gumamit ng `;` (semicolon) sa halip na `&&` kung pagdudugtungin mo ang dalawang command sa iisang linya—o mas simple, patakbuhin ang isang command sa bawat linya. Lahat ng halimbawa sa docs na ito ay handa para sa Windows PowerShell!
:::

## 2. Python 3.11 o Mas Bago {#python}

### Ano Ito at Bakit Mo Ito Kailangan {#python-why}

Ang **Python** ang programming language kung saan ginawa ang `agentic-tooling` (`atool`). Kinakailangan sa `pyproject.toml` ang **Python 3.11 o mas bago** (`requires-python = ">=3.11"`, nasubukan sa 3.11, 3.12, at 3.13).

### Suriin Kung Nakainstall Na ang Python {#python-check}

Buksan ang iyong terminal at patakbuhin ang:

```terminal
# shell: PowerShell
# caption: Suriin ang bersyon ng Python sa Windows
python --version
---output---
Python 3.13.2
```

```terminal
# shell: Bash
# caption: Suriin ang bersyon ng Python sa macOS / Linux
python3 --version
---output---
Python 3.12.8
```

Kung lumabas ang `Python 3.11.x`, `3.12.x`, o `3.13.x`, handa ka na!

### I-install ang Python (Kung Wala Pa o Mas Luma sa 3.11) {#python-install}

- **Windows (PowerShell gamit ang WinGet):**

```terminal
# shell: PowerShell
# caption: I-install ang Python 3.12 gamit ang winget
winget install --id Python.Python.3.12 -e --source winget
```

O i-download ang opisyal na installer sa [python.org/downloads](https://www.python.org/downloads/)—siguraduhing may check ang **"Add python.exe to PATH"** sa ibaba ng unang screen ng installer.

- **macOS (Homebrew) / Ubuntu Linux:**

```terminal
# shell: Bash
# caption: I-install ang Python sa macOS (Homebrew) o Ubuntu/Debian
# macOS:
brew install python@3.12

# Ubuntu / Debian:
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
```

### I-verify ang Pag-install ng Python {#python-verify}

Isara at buksan muli ang iyong terminal, pagkatapos ay patakbuhin ang `python --version` (Windows) o `python3 --version` (macOS/Linux) at kumpirmahing `3.11` o mas mataas ang bersyon.

## 3. Package Runner (`uv` ang Inirerekomenda) {#uv}

### Ano Ito at Bakit Mo Ito Kailangan {#uv-why}

Ang **`uv`** ay isang mabilis at modernong Python package at tool manager mula sa Astral. Ini-install nito ang `atool` sa hiwalay na environment upang hindi ito magka-conflict sa ibang Python project mo—at kaya rin nitong kumuha ng tamang bersyon ng Python nang awtomatiko. (Mga alternatibo: `pipx` o `pip` sa loob ng virtual environment.)

### Suriin Kung Nakainstall Na ang `uv` {#uv-check}

```terminal
# shell: PowerShell
# caption: Suriin kung nakainstall na ang uv
uv --version
---output---
uv 0.6.10
```

### I-install ang `uv` (Kung Wala Pa) {#uv-install}

```terminal
# shell: PowerShell
# caption: I-install ang uv sa Windows PowerShell
irm https://astral.sh/uv/install.ps1 | iex
```

```terminal
# shell: Bash
# caption: I-install ang uv sa macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### I-verify ang Pag-install ng `uv` {#uv-verify}

Patakbuhin ang `uv --version` sa iyong terminal (i-restart ang terminal kung sinabing `uv is not recognized` sa Windows) at kumpirmahing lumabas ang bersyon.

## 4. Git {#git}

### Ano Ito at Bakit Mo Ito Kailangan {#git-why}

Ang **Git** ay isang version control system na nagse-save ng snapshots (commits) ng proyekto mo at nagpapahintulot sa mga developer na magtrabaho sa hiwa-hiwalay na branch nang ligtas.

- **Bakit kailangan sa pag-install:** Kinukuha ang `atool` mula sa GitHub repository nito (`git+https://github.com/Keith-Poncardas/agentic-tooling.git`), kaya ginagamit ng `uv` / `pipx` ang Git sa pag-download.
- **Bakit kailangan sa development:** Gumagana ang `atool` kahit walang Git sa isang folder (`atool init --no-git`), **ngunit** kailangan ang Git kung gagamitin mo ang `atool git` ([Opsyonal na Git Workflow](doc:features/git-workflow)), `branch_per_spec`, o boundary checks ng [Team Mode](doc:team-development).

### Suriin Kung Nakainstall Na ang Git {#git-check}

```terminal
# shell: PowerShell
# caption: Suriin ang bersyon ng Git (Windows, macOS, at Linux)
git --version
---output---
git version 2.49.0.windows.1
```

### I-install ang Git (Kung Wala Pa) {#git-install}

```terminal
# shell: PowerShell
# caption: I-install ang Git sa Windows gamit ang winget
winget install --id Git.Git -e --source winget
```

O i-download mula sa [git-scm.com/downloads](https://git-scm.com/downloads). Sa macOS, patakbuhin ang `xcode-select --install` (o `brew install git`); sa Ubuntu/Debian, patakbuhin ang `sudo apt install -y git`.

### I-verify at I-set ang Iyong Git Identity {#git-verify}

Matapos mag-install ng Git, i-restart ang terminal, kumpirmahin ang `git --version`, at itakda ang iyong pangalan at email (ito rin ang paraan kung paano ka awtomatikong nakikilala ng Team Mode!):

```terminal
# shell: PowerShell
# caption: Itakda ang global Git name at email mo
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global --list
---output---
user.name=Your Name
user.email=you@example.com
```

## 5. AI Coding Agent {#ai-agent}

### Ano Ito at Bakit Mo Ito Kailangan {#ai-agent-why}

Ang **AI coding agent** ay ang AI assistant sa loob ng iyong code editor o terminal na nagbabasa ng project context mo at nagpapatakbo ng slash commands tulad ng `/agentic-context`, `/agentic-grill`, `/agentic-implement`, at `/agentic-verify`.

Pumili ng **kahit isa** sa mga suportadong agent (puwede kang mag-enable ng higit sa isa sa `.agentic/config.yaml`):

| Agent Key (`--agent`) | Pangalan ng Tool | Native Files na Kino-compile ng `atool sync` |
|---|---|---|
| `antigravity` | **Google Antigravity** (App, CLI, Standalone IDE) | `.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md` |
| `claude` | **Claude Code** | `CLAUDE.md`, `.claude/skills/*/SKILL.md` |
| `cursor` | **Cursor IDE** | `.cursor/rules/*.mdc`, `.cursor/commands/*.md` |
| `copilot` | **GitHub Copilot** (VS Code) | `.github/copilot-instructions.md`, `.github/prompts/*.prompt.md` |
| `gemini` | **Gemini CLI** | `GEMINI.md`, `.gemini/commands/*.toml` |
| *(laging kasama)* | **Kahit anong agent na nagbabasa ng `AGENTS.md`** (Windsurf, Cline, Codex CLI, OpenCode) | `AGENTS.md` |

:::note
Hindi mo kailangang mag-install ng lahat ng limang agent. Piliin lang ang gamit mo na (halimbawa `--agent antigravity` o `--agent claude`). Puwede kang magdagdag o magbawas ng agent anumang oras gamit ang `atool config set agents.enabled ...`.
:::

## Handa Nang Mag-install? {#next-steps}

Kapag handa na ang **Python 3.11+** (o **`uv`**) at **Git**, magpatuloy sa [Gabay sa Pag-install](doc:installation) para sa step-by-step na tutorial.
