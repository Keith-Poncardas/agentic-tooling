---
title: Database at Design Workflows (Phase 4a & 4b)
description: Kumpletong 9-part guide sa Phase 4a paradigm-adaptive database design (/agentic-db) at Phase 4b pluggable UI/UX design systems (/agentic-design, --design-skill, docs/design/references/, at tokens.json).
keywords: [database, erd, agentic-db, design system, agentic-design, design-skill, tokens.json, references, phase 4]
---

## 1. Ano ang Ginagawa Nito {#what-it-does}

Nagbibigay ang Phase 4 ng **dalawang hiwalay at opsyonal na architecture modules** sa pagitan ng approved `project-context.md` at paggawa ng roadmap:

- **Phase 4a — Database Architecture (`/agentic-db`):** Nagdidisenyo ng paradigm-adaptive data model (`auto`, `relational`, `document`, o `hybrid`), Mermaid ERD (`docs/database/erd.md`), at storage/indexing/migration strategy (`docs/database/architecture.md`)—o malinis na minamarkahang `not-applicable` para sa projects na walang database (`--no-db`).
- **Phase 4b — UI/UX Design System (`/agentic-design`):** Bumubuo ng visual design system (`docs/design/design-system.md` + opsyonal na `docs/design/tokens.json`), gumagamit ng mga reference screenshot, brand guide, o CSS sa `docs/design/references/`, at nakikipagtulungan sa **kahit anong paboritong external o custom design skill** (`workflow.design.preferred_skill` / `--design-skill`)—o puwedeng i-skip sa backend/CLI apps (`--no-design`).

## 2. Bakit Ito Nilikha {#why-it-exists}

Kapag dumiretso sa coding mula sa requirements, dalawang klasikong problema ang lumalabas:
- **Magulong schema:** Paiba-iba ang paggawa ng tables, foreign keys, at indexes sa bawat feature.
- **UI drift:** Iba-iba ang kulay, button style, spacing, at font sa bawat screen—o hindi nasusunod ang brand kit at paborito mong design skill (tulad ng `frontend-design` o `ui-ux-pro-max`).

Nila-lock ng Phase 4 ang parehong architectural contract *bago* hatiin ng roadmap ang trabaho sa maliliit na spec, at itinatala ang SHA-256 hashes para mahuli agad ang drift.

## 3. Kailan Ito Gagamitin {#when-to-use}

- **I-enable ang Phase 4a (`workflow.database.enabled: true`):** Kapag nagse-save ng data ang app mo sa SQL (PostgreSQL, SQLite, MySQL), NoSQL (MongoDB, Firestore, DynamoDB), o hybrid store. Gamitin ang `--no-db` para sa static sites, pure CLIs, o stateless libraries.
- **I-enable ang Phase 4b (`workflow.design.enabled: true`):** Kapag may user interface ang app mo (web, mobile, desktop). Gamitin ang `--no-design` para sa APIs, backend workers, o CLI packages.

## 4. Paano Gamitin Step by Step {#step-by-step}

1. **I-configure ang Phase 4 toggles** sa `atool init` (o gamit ang `atool config set`):
   ```bash
   atool config set workflow.database.enabled true
   atool config set workflow.database.paradigm relational
   atool config set workflow.design.enabled true
   atool config set workflow.design.framework tailwind
   ```
2. **Opsyonal — Maglagay ng custom design references** sa `docs/design/references/` (screenshots, Figma exports, logo SVGs, palette notes). **Immutable** ang folder na ito—hindi ito buburahin ng `atool`.
3. **Opsyonal — Ikabit ang paborito mong design skill:**
   - **External/global skill na naka-install na sa IDE mo:**
     ```bash
     atool config set workflow.design.preferred_skill frontend-design
     ```
   - **Local skill file o folder na ii-import sa repo:**
     ```bash
     atool skill import ./path/to/ui-ux-pro-max --set-design
     ```
   Kapag may `preferred_skill`, awtomatikong gumagawa ang `atool sync` ng dynamic `design-preferences` rule sa lahat ng enabled AI adapters!
4. **Patakbuhin ang `/agentic-db` (kung enabled):** I-review ang `docs/database/erd.md` at `docs/database/architecture.md`, tapos i-approve:
   ```bash
   atool approve database
   ```
5. **Patakbuhin ang `/agentic-design` (kung enabled):** I-review ang `docs/design/design-system.md` (at opsyonal na `tokens.json`), tapos i-approve:
   ```bash
   atool approve design
   ```

## 5. Mga Kailangang Input {#required-inputs}

- Approved na `docs/context/project-context.md` (chine-check muna ito ng `atool check --phase db` / `--phase design`).
- Opsyonal na brand references sa `docs/design/references/`.
- Opsyonal na pangalan ng `workflow.design.preferred_skill` o imported skill folder.

## 6. Inaasahang Output {#expected-outputs}

- **Phase 4a:** `docs/database/architecture.md` at `docs/database/erd.md` (may YAML frontmatter `status: approved` at Mermaid ERD).
- **Phase 4b:** `docs/design/design-system.md` (at opsyonal na `docs/design/tokens.json`), plus dynamic `design-preferences` rule sa bawat enabled agent adapter kapag may `preferred_skill`.
- Parehong nagpapasa ng SHA-256 hashes sa `docs/roadmap/roadmap.yaml` at sa bawat kasunod na `spec.md`.

## 7. Halimbawa ng Paggamit {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Mag-import ng custom design skill at itakda ito bilang preferred_skill sa isang command
atool skill import ./my-design-skill/SKILL.md --name acme-ui --set-design
---output---
Imported skill /acme-ui (1 file(s)) into .agentic/custom/skills/acme-ui/
Set as preferred design skill: acme-ui
Synced to adapters: generic, antigravity, claude
```

## 8. Mga Karaniwang Pagkakamali {#common-mistakes}

- **Naka-enable ang Phase 4a/4b kahit pure CLI o backend API lang ang project:** Magpapatigil ito ng hindi kailangang approval gates. Gamitin ang `--no-db` o `--no-design` (o `enabled: false`) para `not-applicable` ang lumabas sa `atool check`.
- **Pagtakbo ng `/agentic-db` o `/agentic-design` bago i-approve ang `project-context.md`:** Mag-e-exit `2` ang `atool check` hangga't hindi pa approved ang `project-context.md`.
- **Paglalagay ng brand assets sa `.agentic/core/` sa halip na `docs/design/references/`:** Laging sa `docs/design/references/` ilagay para manatiling ligtas kapag nag-`atool upgrade`.

## 9. Pag-aayos ng Problema (Troubleshooting) {#troubleshooting}

| Sintomas | Posibleng Sanhi | Solusyon |
|---|---|---|
| Hinaharang ng `atool check --phase roadmap` dahil kulang ang `database` o `design` | Naka-`true` ang `workflow.database.enabled` o `workflow.design.enabled` pero wala pang approved Phase 4 doc. | Tapusin ang `/agentic-db` / `/agentic-design` + `atool approve`, o i-disable gamit ang `atool config set workflow.database.enabled false`. |
| Lumalabas pa rin ang dynamic `design-preferences` rule kahit binura na ang `preferred_skill` | Mano-manong inedit ang `.agentic/config.yaml` nang hindi nag-`atool sync`. | Patakbuhin ang `atool sync` para awtomatikong mabura ang lumang `design-preferences` adapter file. |
| Gustong palitan ang DB paradigm mula `auto` patungong `document` | Ibang default ang na-detect. | Patakbuhin ang `atool config set workflow.database.paradigm document` at patakbuhin ulit ang `/agentic-db`. |
