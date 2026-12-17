---
title: Mga Madalas Itanong (FAQ)
description: Simple at beginner-friendly na mga sagot sa pinakakaraniwang tanong tungkol sa agentic-tooling (atool v0.4.0)—zero-LLM CLI design, AI IDE compatibility, solo vs team workflows, upgrades, at safety guard rails.
keywords: [faq, madalas itanong, beginner questions, zero-llm, api keys, pricing, individual vs team, upgrade, custom skills, git, windows]
---

## Pangkalahatan at Pagsisimula {#general}

### Kailangan ko bang maging eksperto sa programming para magamit ang `agentic-tooling`? {#need-experience}

Hindi! Malaking tulong ang `agentic-tooling` (`atool`) lalo na sa beginners dahil ginagabayan nito nang step by step ang AI coding assistant mo. Sa halip na kailangan mong malaman lahat ng teknikal na detalye agad, magtatanong muna ang `/agentic-grill` sa malinaw na salita hanggang maging malinaw ang bawat requirement bago magsulat ng code. Magsimula sa [Mga Kailangan (Prerequisites)](doc:prerequisites) at [Mabilisang Simula (Quick Start)](doc:quick-start).

### Gumagamit ba ng LLM o nagbabawas ba ng API tokens ang `atool` CLI? {#does-it-cost-tokens}

**Hindi.** Ang mismong `atool` CLI ay 100% **zero-LLM**, local-first Python. Hindi ito nagpapadala ng code sa labas, walang kailangang API key, at libre itong patakbuhin. Ang gamit mong AI coding editor (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, atbp.) ang nagpapatakbo ng `/agentic-*` slash skills.

### Aling AI coding agents at operating systems ang suportado? {#supported-agents-os}

- **AI Agents (6 na built-in adapters):** Antigravity (App/CLI/IDE), Claude Code, Cursor, GitHub Copilot, Gemini CLI, at universal `AGENTS.md` para sa ibang AI coding tools.
- **Operating Systems:** Windows (PowerShell 5.1 / 7), macOS, at Linux—Python `3.11+` lang ang kailangan (`uv` ang inirerekomenda) at opsyonal ang Git.

---

## Mga Workflow, Mode at Existing Projects {#workflows-and-modes}

### Puwede ko bang gamitin ang `atool` sa existing project na may code na? {#existing-project}

**Oo!** Huwag magsimula sa blangkong Day-1 workflow—gamitin ang [Brownfield Migration](doc:features/brownfield-migration) (`atool migrate --from README.md` kasunod ang `/agentic-migrate`). Non-destructive nitong sini-scan ang repository, itinuturing ang aktwal na code bilang ground truth, itinatago nang buo ang lumang docs, at bumubuo ng baseline roadmap nang hindi ginagalaw ang source files mo.

### Kailangan ko bang gumamit ng Team Mode kung mag-isa lang ako? {#need-team-mode}

**Hindi.** 100% opsyonal ang Team Mode (`v0.4.0`). Lahat ng bagong project ay nagsisimula sa **Individual Mode** (`workflow.mode: individual`), kaya walang ginagawang `docs/team/` files at nananatiling magaan ang workflow mo. Puwede kang lumipat sa Team Mode anumang oras gamit ang isang ligtas na command (`atool team init`).

### Puwede bang patayin ang Database o UI Design phases? {#disable-db-design}

**Oo.** Magpasa ng `--no-db` at/o `--no-design` sa `atool init` o `atool migrate`, o i-toggle mamaya gamit ang:
```bash
atool config set workflow.database.enabled false
atool config set workflow.design.enabled false
```
Awtomatikong `not-applicable` ang lalabas para sa disabled phases sa `atool status` at `atool check`.

---

## Kaligtasan, Upgrades at Git {#safety-and-git}

### Mabubura ba ng `atool upgrade` ang custom skills, specs, o `README.md` ko? {#upgrade-safety}

**Hindi.** Ang mga hindi binagong file lang sa `.agentic/core/` ang ina-update ng `atool upgrade` at nagdadagdag lang ito ng kulang na defaults sa `.agentic/config.yaml`. **Hindi kailanman** nito mao-overwrite ang:
- Mga custom skill, rule, agent, o prompt mo sa `.agentic/custom/`
- Immutable raw requirements (`docs/context/raw-requirements.md`) at design references (`docs/design/references/`)
- Mga spec (`specs/`), roadmap (`docs/roadmap/`), memory (`.agentic/memory/`), at team files (`docs/team/`)
- Sarili mong notes sa labas ng `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->` sa `AGENTS.md` o `CLAUDE.md`

### Puwede ko bang gamitin ang `atool` nang walang GitHub o kahit walang Git? {#without-git}

**Oo.** Magpasa ng `--no-git` sa `atool init` / `atool migrate` kung hindi ka gumagamit ng Git. At kung local Git lang ang gamit mo (wala pang GitHub remote), awtomatikong nade-detect ng Optional Git Workflow (`atool git`) ang `local-only` mode at gumagana nang maayos nang walang `origin` error.

### Awtomatiko bang nagde-deploy sa production ang `atool git release`? {#auto-deploy}

**Hindi kailanman.** Sadyang naka-off ito (`workflow.git.deploy.auto_deploy: false`). Ang `atool git release` ay nagba-bump lang ng version, nag-a-update ng `CHANGELOG.md`, at gumagawa ng annotated Git tag. Tumatakbo lang ang `commands.deploy_dev` / `commands.deploy_prod` kapag naka-configure ang mga ito at sadyang ipinasa mo ang `--deploy` (plus `--confirm-prod` sa production).

---

## Bilingual Documentation {#bilingual-docs}

### Paano magpalit sa pagitan ng English at Filipino sa documentation website na ito? {#language-switch}

I-click lang ang **`EN | FIL`** switcher sa header sa itaas anumang oras. Mananatili ka sa parehong pahina at section anchor (`#...`), at tatandaan ng browser (`localStorage`) ang pinili mo. Puwede ka ring mag-search gamit ang English CLI commands tulad ng `atool team check` o `boundary` kahit naka-Filipino mode ka!

---

## Team Governance at Role Authorization (v0.6.0) {#team-governance-faq}

### Bakit nababasa ng Developer ang lahat ng spec sa Git pero hinaharang kapag susubukang i-implement ang isa? {#faq-access-vs-authorization}

Sa **Team Mode (`v0.6.0`)**, sadyang magkahiwalay ang codebase access at feature authorization. Nababasa ng lahat ng miyembro ang codebase at specs, pero tanging **Lead Developer (`role: lead`)** lang ang puwedeng gumawa ng bagong features, mag-approve ng specs/roadmaps, o mag-assign ng ownership (`atool team assign`). Ang mga Developer ay puwede lang mag-start, mag-implement, o mag-verify ng specs na tahasang naka-assign sa kanila—at hindi makakadaan gamit ang `--force`. Patakbuhin ang `atool roadmap next` o `atool team my-work` para makita ang authorized tasks mo lang.

### Kailan gagamitin ang `/agentic-assign-team` kumpara sa `/agentic-team`? {#faq-assign-team-vs-team-skill}

Gamitin ang **`/agentic-assign-team`** para mag-onboard o mag-update ng team roster (`docs/team/roster.yaml`) gamit ang natural na utos—interactive nitong nililinaw ang kulang na emails, roles, at responsibilities, tinitiyak ang `>= 1` Lead Developer, at nagse-save lang pagkatapos ng kumpirmasyon. Gamitin ang **`/agentic-team`** para sa tuloy-tuloy na Team Mode operations: pagpalit ng presets (`lite` | `standard` | `strict`), pag-set ng `architecture-map.yaml`, paggawa ng contracts, pag-assign ng specs, pagtingin sa `BOARD.md`, at pagpapatakbo ng integration gates.
