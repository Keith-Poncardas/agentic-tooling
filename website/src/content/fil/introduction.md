---
title: Panimula sa agentic-tooling (atool)
description: Alamin kung ano ang agentic-tooling (atool), ano ang mga problemang nilulutas nito, paano ito gumagana kasama ang AI coding agents, at paano pinapadali ng Individual Mode at v0.4.0 Team Mode ang pag-build ng software.
badge: v0.4.0
keywords: [atool, panimula, introduction, sdd, spec-driven development, ai coding agent, individual mode, team mode, v0.4.0]
---

## Ano ang agentic-tooling (atool)? {#what-is-atool}

Ang `agentic-tooling`—na tinatakbo sa terminal gamit ang maikling command na **`atool`**—ay isang libre at open-source na Python command-line tool (CLI) na nagbibigay sa iyo at sa iyong AI coding agent ng malinaw at paulit-ulit na sistema sa paggawa ng software.

Kung baguhan ka pa lang sa programming o AI-assisted coding, isipin ang `atool` bilang **isang blueprint binder ng arkitekto na may kasamang awtomatikong quality inspector**:

- Sa halip na mag-type ng malabong prompt sa AI chat at umasang gagana ang code, tinutulungan ka ng `atool` na itala muna ang gusto mong gawin, linawin ang lahat ng tanong *bago* magsulat ng code, ayusin ang pagkakasunod-sunod ng mga feature, at i-verify ang bawat gawa gamit ang automated checks.
- Sa halip na mag-copy-paste ng instructions sa iba't ibang AI editor, itinatago ng `atool` ang iyong rules at workflows sa isang `.agentic/` folder at awtomatikong nagco-compile ng native files para sa **Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, at **agent-neutral na `AGENTS.md`**.

:::tip
Maaari mong palitan ang wika ng documentation sa pagitan ng **English (EN)** at **Filipino (FIL)** anumang oras gamit ang switcher sa itaas—mananatili ka sa eksaktong pahina at seksyon na binabasa mo.
:::

## Ano ang mga Problemang Nilulutas Nito? {#problems-solved}

Mabilis mag-code ang AI coding agents, ngunit kung walang malinaw na proseso, karaniwang nangyayari ang limang problemang ito:

1. **Nagdudulot ng bug at ulit-ulit na gawa ang malabong prompt:** Kapag dumiretso agad sa coding mula sa hilaw na ideya, napipilitan ang AI na hulaan ang business rules, edge cases, at folder structure.
2. **Nawawala ang context sa paglipas ng sesyon:** Habang lumalaki ang proyekto, nakakalimutan ng AI ang naunang architectural decisions, naming conventions, at mga aral mula sa naayos nang bug.
3. **Paulit-ulit at hindi tugmang setup sa iba't ibang editor:** Mahirap panatilihing magkatugma nang manu-mano ang `CLAUDE.md`, `.cursor/rules/`, `.agents/`, `.github/copilot-instructions.md`, at `GEMINI.md`.
4. **Madaling masirang shell scripts sa iba't ibang OS:** Ang mga manu-manong `.sh` at `.ps1` script ay madalas magka-error sa pagitan ng Windows PowerShell, macOS, at Linux.
5. **Nagbabanggaan ang gawa ng maraming developer sa team projects:** Kapag sabay-sabay na nagtatrabaho ang mga developer gamit ang AI agents, maaaring magkabanggaan ang edit sa parehong file, masira ang shared components o database migrations, o gumamit ng lumang API assumptions.

## Bakit Ito Ginawa at Mga Pangunahing Kakayahan {#main-capabilities}

Ginawa ang `agentic-tooling` upang gawing madali ang **Spec-Driven Development (SDD)** sa Day-1 (bagong proyekto), sa Brownfield repositories (kasalukuyang codebase), at sa Day-2 (mga bagong feature at bug fix).

| Kakayahan | Ano ang Maitutulong Nito sa Iyo |
|---|---|
| **One-Command Scaffolding at Migration** | Magsimula ng bagong proyekto (`atool init`) o ligtas na i-onboard ang kasalukuyang codebase (`atool migrate`) nang hindi sinisira ang iyong code o lumang docs. |
| **Multi-Agent Adapter Compiler** | Isulat nang isang beses ang rules at workflows sa `.agentic/` at patakbuhin ang `atool sync` upang gumawa ng native files para sa hanggang 6 na AI coding agent nang sabay-sabay. |
| **Deterministic Approval Gates at Drift Checks** | Bawat pangunahing dokumento ay may YAML frontmatter at SHA-256 fingerprint. Agad nahuhuli ng `atool check` at `atool approve` ang hindi pa aprubadong spec, hindi pa nasasagot na tanong, at lumang dokumento. |
| **Living Development Roadmap** | Sinusubaybayan ng `docs/roadmap/roadmap.yaml` ang bawat feature, dependency order, at status, at awtomatikong gumagawa ng madaling basahing `docs/roadmap/ROADMAP.md`. |
| **Day-2 Sanitize → Grill → Gate Loop** | Ginagawang malinaw na spec o multi-feature `BATCH-NNN` plan ang malabong feature idea (`/agentic-feature`) o bug report (`/agentic-fix`) bago pa galawin ang source code. |
| **Opsyonal na Git Workflow at Releases** | Opt-in na guarded branching (`gitflow` o `github-flow`), Conventional Commits, SemVer tags, `CHANGELOG.md` sync, ligtas na merges, at deployment prep gamit ang `atool git` at `/agentic-git`. |
| **Opsyonal na Multi-Developer Team Mode (v0.4.0)** | Opt-in na team roster, feature boundaries, shared component at database migration ownership, versioned cross-feature contracts, `docs/team/BOARD.md`, at gated integration gamit ang `atool team` at `/agentic-team`. |

## Sino ang Dapat Gumamit Nito? {#who-should-use}

- **Mga baguhan at estudyante:** Sundan ang malinaw na step-by-step checklists kung saan nagtatanong muna ang AI para linawin ang plano at ipinapaliwanag ang susunod na hakbang.
- **Solo developers at indie builders:** Manatiling mabilis sa magaan na [Individual Mode](doc:individual-development) na walang dagdag na team configuration, habang disiplinado pa rin ang specs, memory, at automated verification.
- **Software teams at multi-agent groups:** Panatilihing iisa ang standards ng buong team kahit iba-iba ang gamit na AI IDE, at i-enable ang [Team Mode](doc:team-development) upang paghiwalayin ang feature ownership at iwasan ang merge at integration conflicts.

## Paano Ito Naiiba sa Tradisyonal na Workflow? {#traditional-vs-sdd}

| Aspeto | Tradisyonal / Ad-Hoc AI Coding | Spec-Driven Development gamit ang `atool` |
|---|---|---|
| **Pagsisimula ng feature** | Mag-prompt at dumiretso agad sa pagsusulat ng code | Kunin ang requirements → linawin lahat ng tanong (`/agentic-grill`) → aprubahan ang spec → i-implement |
| **Paghawak ng malabong detalye** | Tahimik na hinuhulaan ng AI kaya nagkaka-error kalaunan | Hinaharang ng **Hard Ambiguity Gate** ang `atool approve` habang may `- [ ]` open question pa |
| **Pag-track ng progress** | Kalat-kalat na chat history o mano-manong listahan | Machine-validated na `docs/roadmap/roadmap.yaml` + auto-rendered `ROADMAP.md` (at `BOARD.md` sa Team Mode) |
| **Verification** | Mano-manong hula kung okay na ang code | Dual gate: ebidensya sa `verification.md` + automated `atool verify` + malinaw na human sign-off |
| **Pagpapanatili ng docs** | Mabilis maluma ang documentation matapos mag-edit ng code | Awtomatikong nahuhuli ng SHA-256 `upstream_hashes` ang drift sa `atool check` |

## Paano Ito Gumagana Kasama ang AI Coding Agents? {#how-it-works-with-agents}

Isang pangunahing prinsipyo ng `agentic-tooling` ang **Zero LLM API Keys sa loob ng `atool`**:

- Ang **`atool` (Python CLI)** ang gumagawa ng lahat ng **deterministic** na trabaho sa iyong computer: paggawa ng folders, pag-validate ng YAML, pagkuha ng SHA-256 hash, pagsuri ng roadmap dependencies, pagtakbo ng tests/linters, pagsuri ng Team Mode ownership boundaries, at pag-compile ng adapter files. Naglalabas ito ng malinaw na terminal output at `--json` para sa AI agents.
- Ang **iyong AI Coding Agent** (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, atbp.) ang nagpapatakbo ng **15 built-in `/agentic-*` slash skills** para sa pag-iisip, pag-grill ng requirements, pagsusulat ng spec, pag-code, at pag-verify ng acceptance criteria.

:::important
Dahil hindi kailanman tumatawag ng LLM API ang `atool` nang direkta, **hindi mo kailangang bumili o mag-setup** ng OpenAI, Anthropic, o Gemini API key para ma-install at magamit ang `atool`. Lahat ay tumatakbo sa loob ng AI coding agent na gamit mo na.
:::

## Mga Suportadong Development Mode {#development-modes}

Simula sa **v0.4.0** at pinahusay ng kumpletong role governance sa **v0.6.0**, may dalawang opt-in development mode ang `agentic-tooling` na kinokontrol ng `workflow.mode` sa `.agentic/config.yaml`:

1. **Individual Mode (`workflow.mode: individual`, default):** Para sa solo developers. Walang ginagawang `docs/team/` folder at walang dagdag na team rules, kaya mananatiling magaan ang repository habang isang spec muna bawat pagkakataon ang ginagawa (may bypass para sa urgent `FIX-*` hotfix). Alamin pa sa [Individual Development](doc:individual-development).
2. **Team Mode (`workflow.mode: team`, opt-in):** Para sa 2 o higit pang developer o squad. Nagdaragdag ng progressive governance presets (`lite` | `standard` | `strict`), interactive `/agentic-assign-team` onboarding, ipinapatupad na Lead Developer vs. Developer feature authorization (`team_auth.py`), collaborative Team-Oriented Roadmaps na may role-filtered queues, plus `docs/team/` boundaries, versioned cross-feature contracts, at 6-state integration gate. Alamin pa sa [Team Development (v0.6.0)](doc:team-development).

## Mga Suportadong Teknolohiya at Environment {#supported-environments}

Batay mismo sa `pyproject.toml`, `src/agentic_tooling/config.py`, at `src/agentic_tooling/adapters/`:

- **Operating Systems:** Windows (kasama ang Windows PowerShell 5.1 at PowerShell 7+), macOS, at Linux.
- **Python Runtime:** Python **3.11 o mas bago** (suportado ang 3.11, 3.12, 3.13+).
- **Runtime Dependencies:** 3 magaan na Python package lamang (`typer`, `rich`, `pyyaml`) na awtomatikong ini-install ng `uv`, `pipx`, o `pip`.
- **Mga Suportadong AI Coding Agent (Compiled Adapters):**
  - **Google Antigravity** (`.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md`)
  - **Claude Code** (`CLAUDE.md`, `.claude/skills/*/SKILL.md`)
  - **Cursor** (`.cursor/rules/*.mdc`, `.cursor/commands/*.md`)
  - **GitHub Copilot** (`.github/copilot-instructions.md`, `.github/prompts/*.prompt.md`)
  - **Gemini CLI** (`GEMINI.md`, `.gemini/commands/*.toml`)
  - **Agent-Neutral (`AGENTS.md`)** — laging kasama kaya gumagana rin agad sa Windsurf, Cline, Codex CLI, OpenCode, at iba pang agent.
- **Auto-Detected na Project Stacks:** Bagama't gumagana ang `atool` sa **kahit anong** programming language, awtomatikong nade-detect ng `atool init` at `atool migrate` ang verification commands (`test`, `lint`, `typecheck`, `build`) para sa **Python** (`pyproject.toml`), **Node.js / TypeScript** (`package.json` gamit ang `npm`, `pnpm`, `yarn`, o `bun`), **Go** (`go.mod`), at **Rust** (`Cargo.toml`).

## Buod ng Buong Development Workflow {#workflow-overview}

```mermaid caption="Pangkalahatang daloy ng Day-1 at Day-2 Spec-Driven Development gamit ang agentic-tooling (atool)"
flowchart LR
  P1["1. Setup: atool init o atool migrate"] --> P2["2. Context: /agentic-context"]
  P2 --> P3["3. Grill at Approve: /agentic-grill"]
  P3 --> P4["4. Opsyonal DB at UI: /agentic-db at /agentic-design"]
  P4 --> P5["5. Roadmap: /agentic-roadmap"]
  P5 --> P6["6. Spec -> Plan -> Implement -> Verify"]
  P6 -->|"atool roadmap complete"| P5
  P6 -.->|"Mga kasunod na gawain"| D2["Day-2: /agentic-feature at /agentic-fix"]
```

Handa nang ihanda ang iyong computer? Magpatuloy sa [Prerequisites](doc:prerequisites) o dumiretso sa [Gabay sa Pag-install](doc:installation).
