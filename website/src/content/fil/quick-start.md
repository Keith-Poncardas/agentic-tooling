---
title: Mabilisang Simula (Quick Start)
description: Praktikal at step-by-step na tutorial para sa baguhan na bubuo ng isang halimbawang proyekto (campus-notes-app) mula atool init hanggang project context, grilling, opsyonal na database/UI design, roadmap, feature implementation, verification, at Day-2 maintenance.
keywords: [quick start, mabilisang simula, tutorial, atool init, agentic-context, agentic-grill, agentic-db, agentic-design, agentic-roadmap, agentic-spec, agentic-plan, agentic-implement, agentic-verify]
---

## Ano ang Bubuuin Mo sa Tutorial na Ito {#what-you-will-build}

Sa gabay na ito, bubuo ka ng isang bagong halimbawang web app—**`campus-notes-app`** (isang simpleng app kung saan puwedeng mag-upload at maghanap ng study notes ang mga estudyante)—mula sa bakanteng folder hanggang sa unang na-plan, na-implement, at na-verify na feature.

Sa bawat hakbang, malinaw na nakasaad:
- **Saan ito patatakbuhin** (sa Terminal o sa AI Coding Agent chat),
- **Ano ang eksaktong command na ita-type**, at
- **Ano ang mga file na gagawin ng `atool` at ng iyong AI agent**.

```mermaid caption="Ang kumpletong Day-1 workflow mo sa campus-notes-app"
flowchart LR
  S1["1. atool init"] --> S2["2. /agentic-context"]
  S2 --> S3["3. /agentic-grill + approve"]
  S3 --> S4["4a. /agentic-db at 4b. /agentic-design"]
  S4 --> S5["5. /agentic-roadmap"]
  S5 --> S6["6. /agentic-spec -> plan -> implement -> verify"]
```

## Hakbang 1: I-initialize ang Proyekto (`atool init`) {#step-1-init}

**Saan patatakbuhin:** Sa iyong **Terminal** (Windows PowerShell, macOS, o Linux), sa loob ng projects folder mo (halimbawa `C:\Users\<PangalanMo>\Projects`).

```terminal
# shell: PowerShell
# caption: I-scaffold ang campus-notes-app na may Antigravity at Claude Code adapters
atool init campus-notes-app --agent antigravity,claude
---output---
Project name [campus-notes-app]: campus-notes-app
Enable Database Architecture phase (Phase 4a)? [Y/n]: y
Enable UI/UX Design phase (Phase 4b)? [Y/n]: y
Development mode (individual / team) [individual]: individual
Enable Optional Git Workflow? [y/N]: n

Initialized agentic-tooling workspace at campus-notes-app
Synced 15 skills across: antigravity, claude, generic (AGENTS.md)
```

Ngayon, buksan ang bagong `campus-notes-app` folder sa iyong AI coding editor (Antigravity, Claude Code, Cursor, VS Code + Copilot, atbp.) at pumasok dito sa iyong terminal:

```terminal
# shell: PowerShell
# caption: Pumasok sa bagong project folder at suriin ang status
cd campus-notes-app
atool status
---output---
Project: campus-notes-app (mode: individual)
Agents: antigravity, claude
Project Context: missing
Database Design: missing (enabled)
UI Design System: missing (enabled)
Roadmap: missing
```

:::tip Walang Database o Walang UI?
Kung pure CLI tool o backend library lang ang ginagawa mo, maglagay ng `--no-db` at/o `--no-design` habang nag-`atool init` (o baguhin sa `.agentic/config.yaml` kalaunan). Malinis na lalaktawan ng `atool` ang mga phase na iyon bilang `not-applicable`.
:::

## Hakbang 2: Ibigay ang Raw Requirements at Gumawa ng Project Context (`/agentic-context`) {#step-2-context}

**Saan patatakbuhin:** Sa iyong **AI Coding Agent chat** sa loob ng `campus-notes-app`.

I-type ang `/agentic-context` kasunod ng iyong simpleng ideya (puwede sa English o Taglish)—kahit hindi pa ito kumpleto:

```markdown title="Prompt sa AI Agent Chat"
/agentic-context

Gusto kong gumawa ng Campus Notes, isang web app kung saan puwedeng gumawa ng account
ang mga estudyante, mag-upload ng study notes na naka-group ayon sa course code, maghanap
ng notes gamit ang keyword, at mag-bookmark ng paboritong notes. Backend ay Python FastAPI
na may PostgreSQL at frontend ay React + Tailwind CSS.
```

**Ano ang awtomatikong mangyayari:**
1. Sine-save nang **eksakto (verbatim)** ang orihinal mong prompt sa `docs/context/raw-requirements.md` (hindi kailanman binubura).
2. Gagawa ang iyong AI agent ng maayos at structured na **`docs/context/project-context.md`** (`status: draft`) na may Vision, User Roles, Core Features, Technology Stack, Non-Functional Requirements, at malinaw na **`## Open Questions & Ambiguities`** checklist para sa lahat ng hindi pa malinaw (halimbawa: file upload size limit, moderation rules, o login method).

## Hakbang 3: Linawin ang Requirements at Aprubahan ang Project Context (`/agentic-grill`) {#step-3-grill}

**Saan patatakbuhin:** Sa iyong **AI Coding Agent chat**.

```markdown title="Prompt sa AI Agent Chat"
/agentic-grill
```

**Ano ang mangyayari:**
- Magtatanong ang iyong AI agent ng piling-piling clarifying questions nang pa-round (3–5 tanong bawat round)—halimbawa: *"Markdown text lang ba ang puwedeng i-upload na notes, o pati PDF attachments?"* o *"Kailangan ba ng `.edu` email sa pag-sign up?"*
- Habang sinasagot mo ang bawat round, ina-update ng agent ang `docs/context/project-context.md`, inaalis ang nasagot nang tanong, at itinatala ang mahahalagang architectural decisions sa `.agentic/memory/decisions.md`.
- Kapag wala nang natitirang malabong detalye, hihingi ang agent ng malinaw mong kumpirmasyon at patatakbuhin ang:

```terminal
# shell: PowerShell
# caption: I-lock ang project-context.md bilang approved (pagkatapos ng iyong kumpirmasyon)
atool approve project-context
---output---
Approved project-context (status: approved, version: 2, hash: a81f3c20)
```

:::important Bakit Mahalaga ang Approval?
Kumukuha ang `atool` ng SHA-256 fingerprint ng `project-context.md`. Itinatala ng bawat kasunod na dokumento (database design, roadmap, specs) ang hash na iyon. Kung magbago man ang requirements kalaunan, agad kang babalaan ng `atool check` tungkol sa upstream drift!
:::

## Hakbang 4: Database Architecture at UI Design System (`/agentic-db` at `/agentic-design`) {#step-4-db-design}

### Phase 4a — Database Architecture at Mermaid ERD (`/agentic-db`) {#step-4a-db}

**Saan patatakbuhin:** Sa iyong **AI Coding Agent chat** (dahil naka-`true` ang `workflow.database.enabled`):

```markdown title="Prompt sa AI Agent Chat"
/agentic-db
```

Babasahin ng agent ang aprubadong `project-context.md`, bubuuin ang **`docs/database/architecture.md`** (mga table, index, relasyon, migration conventions) at **`docs/database/erd.md`** (Mermaid Entity-Relationship Diagram), at hihingi ng iyong approval:

```terminal
# shell: PowerShell
# caption: Aprubahan ang database architecture at ERD
atool approve database
```

### Phase 4b — UI/UX Design System (`/agentic-design`) {#step-4b-design}

**Saan patatakbuhin:** Sa iyong **AI Coding Agent chat** (dahil naka-`true` ang `workflow.design.enabled`):

```markdown title="Prompt sa AI Agent Chat"
/agentic-design
```

*(Opsyonal: Maglagay muna ng screenshots, wireframes, o brand guide sa `docs/design/references/`—awtomatiko itong babasahin ng agent!)* Bubuuin ng agent ang **`docs/design/design-system.md`** (at opsyonal na `docs/design/tokens.json`) at hihingi ng iyong approval:

```terminal
# shell: PowerShell
# caption: Aprubahan ang UI/UX design system
atool approve design
```

## Hakbang 5: Gumawa ng Development Roadmap (`/agentic-roadmap`) {#step-5-roadmap}

**Saan patatakbuhin:** Sa iyong **AI Coding Agent chat**.

```markdown title="Prompt sa AI Agent Chat"
/agentic-roadmap
```

**Ano ang mangyayari:**
1. Susuriin ng agent ang aprubadong `project-context.md`, database ERD, at design system.
2. Gagawa ito ng **`docs/roadmap/roadmap.yaml`**—ang single source of truth na naglilista ng mga phase at tamang dependency order ng bawat spec (halimbawa: `P1-S1` *Project Foundation & Auth*, `P1-S2` *Notes CRUD & Course Filtering*, `P1-S3` *Search & Bookmarks*).
3. Patatakbuhin nito ang `atool roadmap validate` (sumusuri kung may circular dependency) at `atool roadmap render` (gumagawa ng malinis na **`docs/roadmap/ROADMAP.md`**).
4. Kapag kinumpirma mo ang pagkakasunod-sunod, aprubahan ito:

```terminal
# shell: PowerShell
# caption: Aprubahan ang roadmap bago magsimula ng specs
atool approve roadmap
```

## Hakbang 6: I-build at I-verify ang Una Mong Feature (Phase 6 Loop) {#step-6-implement}

Ngayon ay gagawin mo ang **isang specification bawat pagkakataon** ayon sa dependency order:

1. **I-draft ang Specification (`/agentic-spec`):**
   - Pinatatakbo ang `atool roadmap next` at `atool roadmap start P1-S1`.
   - Gumagawa ng `specs/P1-S1-project-foundation-and-auth/spec.md` (`status: draft`) na may eksaktong functional requirements, edge cases, at nasusuring Acceptance Criteria.
   - Suriin kung may natitirang tanong (patakbuhin ang `/agentic-grill P1-S1` kung kailangan), at aprubahan (`atool approve spec P1-S1`).
2. **Gumawa ng Technical Plan at Task Checklist (`/agentic-plan`):**
   - Nagsusulat ng `specs/P1-S1-.../plan.md` (architecture, mga file na gagawin/ie-edit, test strategy) at `specs/P1-S1-.../tasks.md` (sunod-sunod na `- [ ]` checklist).
3. **Magsulat ng Code at Tests (`/agentic-implement`):**
   - Pinatatakbo ang `atool check --phase implement --spec P1-S1 --json` (hindi magko-code hangga't hindi `approved` ang `spec.md` at 0 ang open questions).
   - Ini-implement ang bawat task sa `tasks.md`, nagsusulat ng automated tests, tsini-check ang `- [x]`, at pinatatakbo ang configured tests/linters/build gamit ang `atool verify P1-S1`.
4. **I-verify at I-update ang Status (`/agentic-verify`):**
   - Sinusuri ang bawat Acceptance Criterion na may aktwal na ebidensya ng file at test sa `specs/P1-S1-.../verification.md`.
   - Pinatatakbo ang `atool verify P1-S1 --json` upang patunayang pumasa lahat ng automated check.
   - Hihingi ng malinaw mong sign-off, saka patatakbuhin ang:

```terminal
# shell: PowerShell
# caption: Markahan ang P1-S1 bilang IMPLEMENTED at i-update ang ROADMAP.md
atool roadmap complete P1-S1
---output---
Completed spec P1-S1 -> status: IMPLEMENTED
Updated docs/roadmap/ROADMAP.md
```

Ulitin ang Hakbang 6 para sa `P1-S2`, `P1-S3`, at mga kasunod na spec!

## Hakbang 7: Panatilihin ang Context, Bagong Feature, at Bug Fixes sa Day-2 {#step-7-day2}

Kapag tumatakbo na ang proyekto mo, hindi mo na kailangang ulitin mula Phase 2:

- **Pagdaragdag ng bagong feature (kahit malabo pa ang ideya):** Patakbuhin ang `/agentic-feature <ideya mo>` → linawin at aprubahan sa `/agentic-grill FEAT-001` → `/agentic-implement FEAT-001` → `/agentic-verify FEAT-001`.
- **Pag-aayos ng bug:** Patakbuhin ang `/agentic-fix <deskripsyon ng bug>` (nakaka-bypass sa sequential spec lock kaya hindi kailangang maghintay ng urgent hotfix!) → `/agentic-grill FIX-001` → `/agentic-implement FIX-001` → `/agentic-verify FIX-001`.
- **Pagtatala ng kaalaman ng proyekto:** I-save ang mga desisyon, conventions, glossary, at bug lessons sa `.agentic/memory/` gamit ang `atool memory add`.
- **Pag-sync matapos baguhin ang context:** Kung may Day-2 feature na nag-update sa `project-context.md`, aprubahan muli ito (`atool approve project-context`) at patakbuhin ang `atool roadmap sync-hashes` upang walang drift ang active docs habang hindi nagagalaw ang natapos nang specs.

## Ano ang Susunod na Babasahin? {#next-steps}

- Alamin ang bawat folder, module, at guard rail sa [Mga Konsepto at Architecture](doc:core-concepts).
- I-customize ang `.agentic/config.yaml` sa [Configuration](doc:configuration).
- May kasamang ibang developer sa proyekto? Basahin ang [Gabay sa Team Mode (v0.6.0)](doc:team-development).
