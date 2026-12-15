---
title: Gabay sa Pag-install (Installation)
description: Kumpleto at beginner-friendly na tutorial sa pag-install ng agentic-tooling (atool) sa Windows PowerShell, macOS, at Linux—kasama ang plug-and-play installer, uvx, pipx, source install, environment variables, verification, at solusyon sa mga karaniwang error.
keywords: [installation, pag-install, install.ps1, install.sh, uv, uvx, pipx, path, windows powershell, macos, linux, atool init]
---

## 1. Ihanda ang Iyong Development Environment {#prepare-environment}

Bago magpatakbo ng anumang command, siguraduhing natapos mo ang checklist sa [Prerequisites](doc:prerequisites):

- **Saan dapat patakbuhin ang installation commands:** Magbukas ng bagong **Windows PowerShell** (Windows) o **Terminal** (macOS/Linux). Maaari kang nasa **kahit anong folder** (tulad ng home directory mo na `C:\Users\<PangalanMo>` o `~`) habang ini-install ang `atool` nang global.
- Kumpirmahing nakainstall ang Git upang ma-download ng installer ang `agentic-tooling` mula sa GitHub:

```terminal
# shell: PowerShell
# caption: Patakbuhin sa kahit anong folder para tiyaking handa ang Git
git --version
---output---
git version 2.49.0.windows.1
```

:::note
Tatlong magaan na Python package lang (`typer`, `rich`, `pyyaml`) ang kailangan ng `atool`. **Hindi** mo kailangang i-install ang mga ito nang manu-mano—awtomatiko itong dina-download at inihihiwalay ng `uv`, `pipx`, o `pip`.
:::

## 2. Piliin ang Paraan ng Pag-install {#install-methods}

Piliin ang opsyong pinakabagay sa iyo. Ang **Option 1** ang pinakamabilis at pinakamadali para sa mga baguhan sa Windows, macOS, at Linux.

### Option 1: One-Line Plug-and-Play Installer (Inirerekomenda) {#option-one-line}

**Saan patatakbuhin:** Sa kahit anong **Windows PowerShell** window (Windows) o **Terminal** (macOS/Linux).

**Windows (PowerShell):**

```terminal
# shell: PowerShell
# caption: Nag-i-install ng uv (kung wala pa), atool, at awtomatikong inaayos ang PATH
irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
---output---
==> Installing agentic-tooling (atool)...
==> Installing atool from git+https://github.com/Keith-Poncardas/agentic-tooling.git
Successfully installed: atool 0.4.0
Ready to use right now (no PATH setup or IDE restart required):
  atool init my-project --agent antigravity,claude
  atool init --here --agent antigravity
```

Ano ang eksaktong ginagawa ng `install.ps1` (batay sa aktwal na `install.ps1` script):
1. Sinusuri kung nakainstall na ang `uv` at awtomatikong ini-install ito kung wala pa.
2. Pinatatakbo ang `uv tool install --reinstall --upgrade git+https://github.com/Keith-Poncardas/agentic-tooling.git`.
3. Sini-save ang `%USERPROFILE%\.local\bin` sa Windows User `PATH` **at** sa parehong Windows PowerShell 5.1 at PowerShell 7 `$PROFILE`, at agad ding dinaragdag sa `$env:PATH` ng **kasalukuyang bukas na terminal**—kaya gumagana agad ang `atool` nang hindi kailangang mag-restart ng IDE.

**macOS / Linux (Bash / Zsh):**

```terminal
# shell: Bash
# caption: I-install ang uv (kung wala pa) at atool sa macOS o Linux
curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh
---output---
==> Installing agentic-tooling (atool)...
==> Installing atool from git+https://github.com/Keith-Poncardas/agentic-tooling.git
Successfully installed: atool 0.4.0
```

:::tip Pag-pin ng Eksaktong Bersyon (`ATOOL_REF`)
Gusto mo bang mag-install ng partikular na release tag gaya ng `v0.4.0`? Itakda muna ang `ATOOL_REF` bago patakbuhin ang installer:
- **Windows PowerShell:** `$env:ATOOL_REF = "v0.4.0"; irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex`
- **macOS / Linux:** `ATOOL_REF=v0.4.0 curl -LsSf https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.sh | sh`
:::

### Option 2: Zero-Install One-Shot (`uvx`) {#option-uvx}

Kung may `uv` ka na at gusto mong subukan ang `atool` nang hindi ito ini-install nang global o ginagalaw ang `PATH`, patakbuhin ito sa **loob ng folder ng iyong proyekto**:

```terminal
# shell: PowerShell
# caption: Patakbuhin agad ang atool sa loob ng project folder nang walang global install
uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool init --here --agent antigravity
```

### Option 3: Manu-manong `uv tool` o `pipx` Install {#option-uv-pipx}

**Saan patatakbuhin:** Kahit anong terminal window (kapag nakainstall na ang `uv` o `pipx`):

```terminal
# shell: PowerShell
# caption: Global install gamit ang uv tool
uv tool install git+https://github.com/Keith-Poncardas/agentic-tooling.git
uv tool update-shell
```

O gamit ang `pipx`:

```terminal
# shell: Bash
# caption: Alternatibong global install gamit ang pipx
pipx install git+https://github.com/Keith-Poncardas/agentic-tooling.git
```

### Option 4: I-clone ang Repository at Local Editable Install (Para sa Contributors) {#option-source}

Gamitin ito kung gusto mong basahin ang source code, magpatakbo ng `pytest`, o mag-contribute sa `agentic-tooling`:

**Saan patatakbuhin:** Sa loob ng folder kung saan mo nilalagay ang iyong repositories (halimbawa `C:\Users\<PangalanMo>\Documents\GitHub` o `~/projects`):

```terminal
# shell: PowerShell
# caption: I-clone ang agentic-tooling at i-setup ang local dev environment gamit ang uv
git clone https://github.com/Keith-Poncardas/agentic-tooling.git
cd agentic-tooling
uv sync
uv run atool --version
---output---
atool 0.4.0
```

## 3. Environment Variables at `PATH` {#environment-variables}

Walang kinakailangang **API keys** at walang mandatory environment variables para patakbuhin ang `atool`. Tatlong opsyonal na environment variable lang ang ginagamit sa codebase:

| Environment Variable | Kailangan Ba? | Gamit Nito |
|---|---|---|
| `PATH` | Auto-configured | Dapat kasama ang `%USERPROFILE%\.local\bin` (Windows) o `$HOME/.local/bin` (macOS/Linux) upang gumana ang `atool` sa kahit anong folder. Awtomatiko itong inaayos ng `install.ps1` at `install.sh`. |
| `ATOOL_REF` | Opsyonal (installer lang) | Nagtatakda ng eksaktong Git tag o branch na ii-install ng `install.ps1` / `install.sh` (halimbawa `v0.4.0`). |
| `ATOOL_DEVELOPER` | Opsyonal (Team Mode lang) | Nagtatakda ng aktibong developer ID sa [Team Mode](doc:team-development) kung ayaw mong laging maglagay ng `--dev <id>` o umasa sa `git config user.email`. |

## 4. I-initialize ang Una Mong Proyekto {#initialize-tool}

Piliin kung magsisimula ka sa **bagong folder** (Greenfield) o magdaragdag ng `atool` sa **kasalukuyang proyekto** (Brownfield):

### Bagong Proyekto (Greenfield) {#init-greenfield}

**Saan patatakbuhin:** Sa loob ng parent folder ng mga proyekto mo (hal. `cd C:\Users\<PangalanMo>\Projects`):

```terminal
# shell: PowerShell
# caption: Gumawa at mag-scaffold ng bagong project folder nang interactive
atool init my-first-app --agent antigravity,claude
---output---
Initialized agentic-tooling workspace at my-first-app
Enabled agents: antigravity, claude
Workflow mode: individual
Synced 14 skills and adapter rules cleanly.
```

Puwede ka ring maglagay ng flags para laktawan ang interactive prompts (`--non-interactive` / `-y`):

```terminal
# shell: PowerShell
# caption: Non-interactive setup para sa CLI tool (walang DB, walang UI)
atool init my-cli --no-db --no-design --agent antigravity,claude --non-interactive
```

### Kasalukuyang Proyekto (Brownfield) {#init-brownfield}

**Saan patatakbuhin:** Sa loob ng root folder ng iyong **kasalukuyang repository** (`cd path/to/your-existing-repo`):

```terminal
# shell: PowerShell
# caption: I-preview muna ang nade-detect ng atool nang walang binabagong file
atool migrate --scan-only
```

Pagkatapos ay i-initialize nang ligtas (walang mabuburang code o lumang docs):

```terminal
# shell: PowerShell
# caption: Ligtas na i-onboard ang kasalukuyang repo at i-snapshot ang lumang docs
atool migrate --from README.md --agent antigravity,claude
```

## 5. I-verify Kung Gumagana ang Lahat {#verify-installation}

Patakbuhin ang dalawang check na ito upang makasigurong 100% gumagana ang iyong setup:

**1. Suriin ang CLI version (sa kahit anong folder):**

```terminal
# shell: PowerShell
# caption: I-verify ang atool executable at bersyon
atool --version
---output---
atool 0.4.0
```

**2. Suriin ang status ng na-initialize na proyekto (sa loob ng folder ng proyekto):**

```terminal
# shell: PowerShell
# caption: Pumasok sa folder ng proyekto at tingnan ang status
cd my-first-app
atool status
---output---
Project: my-first-app (mode: individual)
Agents: antigravity, claude
Project Context: missing (run /agentic-context)
Roadmap: missing (run /agentic-roadmap)
```

Kapag lumabas ang bersyon at status table, tapos at handa na ang iyong installation!

## 6. Mga Karaniwang Error sa Pag-install at Solusyon {#common-errors}

### Error: `atool : The term 'atool' is not recognized` (Windows PowerShell) {#error-not-recognized}

- **Sanhi:** Hindi pa na-load ng kasalukuyang bukas na terminal ang `%USERPROFILE%\.local\bin` sa `PATH` (madalas mangyari kung ginamit ang `uv tool install` sa halip na `install.ps1`).
- **Solusyon (agad-agad sa kasalukuyang window):**

```terminal
# shell: PowerShell
# caption: Idagdag ang .local\bin sa kasalukuyang PowerShell session at i-verify
$env:PATH = "$env:USERPROFILE\.local\bin;$env:PATH"
atool --version
```

- **Permanenteng solusyon:** Patakbuhin ang `uv tool update-shell` o ulitin ang `install.ps1`, pagkatapos ay magbukas ng bagong terminal.

### Error: Hinaharang ng PowerShell Execution Policy ang Scripts {#error-execution-policy}

- **Sanhi:** Maaaring naka-restrict ang Windows sa pagpapatakbo ng local `$PROFILE` scripts (`UnauthorizedAccess` / `PSSecurityException`).
- **Solusyon:** Pahintulutan ang local user scripts para sa kasalukuyang user account lamang:

```terminal
# shell: PowerShell
# caption: Payagan ang RemoteSigned execution policy para sa kasalukuyang user
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### Error: `os error 4551` sa Windows Application Control (Contributors) {#error-4551}

- **Sanhi:** Sa mga managed Windows laptop na may Windows Defender Application Control, maaaring mag-error ng `os error 4551` kapag nag-spawn ng trampoline subprocess ang `uv`.
- **Solusyon:** Direktang gamitin ang Python sa loob ng `.venv` ng na-clone na repository:

```terminal
# shell: PowerShell
# caption: Patakbuhin nang direkta ang atool at pytest gamit ang .venv
.\.venv\Scripts\python.exe -m agentic_tooling.cli --version
.\.venv\Scripts\python.exe -m pytest -v
```

### Error: Hindi Mahanap ang `git` Habang Nag-i-install Gamit ang `uv` {#error-git-missing}

- **Sanhi:** Kailangan ng `git` sa `PATH` para makapag-install mula sa `git+https://github.com/...`.
- **Solusyon:** I-install ang Git gamit ang gabay sa [Prerequisites](doc:prerequisites#git), isara at buksan muli ang terminal, at ulitin ang installer.

Para sa mas maraming solusyon, tingnan ang [Gabay sa Troubleshooting](doc:troubleshooting). Susunod, bumuo ng una mong proyekto mula simula sa [Mabilisang Simula (Quick Start)](doc:quick-start).
