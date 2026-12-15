---
title: Custom Skills at Project Memory
description: Kumpletong 9-part guide sa pagpapalawak ng agentic-tooling gamit ang upgrade-safe custom skills/overrides (.agentic/custom/, atool skill new|import|list) at Git-tracked durable project memory (.agentic/memory/, atool memory add|list).
keywords: [custom skills, atool skill, project memory, atool memory, decisions, conventions, glossary, lessons-learned, .agentic/custom]
---

## 1. Ano ang Ginagawa Nito {#what-it-does}

Pinapayagan ka ng **Custom Skills at Project Memory** na i-customize ang `agentic-tooling` ayon sa sariling pamantayan ng team mo habang nananatiling 100% ligtas sa bawat `atool upgrade`:

- **Custom Skills at Overrides (`atool skill new|import|list`):** Maglagay ng sariling slash skills (hal., `/myteam-release`, `/security-audit`) o ligtas na override ng built-in skills/rules sa **`.agentic/custom/`**. Tuwing nagpapatakbo ng `atool sync`, laging panalo ang `.agentic/custom/` laban sa `.agentic/core/` at kino-compile ito sa lahat ng 6 na AI agents.
- **Git-Tracked Project Memory (`atool memory add|list`):** Magtala ng mahahalagang desisyon at aral sa apat na Markdown ledger sa **`.agentic/memory/`**:
  - `decisions.md` — Architectural Decision Records (ADRs)
  - `conventions.md` — Coding, naming, testing, at styling conventions
  - `glossary.md` — Mga domain term para hindi malito ang AI agents sa business terms mo
  - `lessons-learned.md` — Mga root cause at prevention notes pagkatapos mag-ayos ng bug (`/agentic-verify` sa `FIX-NNN`)

## 2. Bakit Ito Nilikha {#why-it-exists}

- **Bakit may `.agentic/custom/`?** Kapag direkta mong in-edit ang `.agentic/core/`, magkakaroon ng conflict sa `atool upgrade`. Ang paghihiwalay ng `core/` (hawak ng tool) at `custom/` (hawak ng developer) ay nagsisigurong laging maayos ang upgrades.
- **Bakit may `.agentic/memory/`?** Nawawala ang lumang chat history at nagpapalit-palit ang developers. Dahil nasa Git ang ADRs, conventions, glossary, at lessons learned, awtomatikong ipinapakita ng `atool brief --json` ang mga ito sa bawat bagong AI agent session.

## 3. Kailan Ito Gagamitin {#when-to-use}

- **Gumawa ng custom skill (`atool skill new`)** kapag may paulit-ulit na workflow ang team mo (hal., `/db-seed`, `/release-notes`, `/api-review`) o gusto mong i-override ang built-in skill nang hindi ginagalaw ang `.agentic/core/`.
- **Mag-import ng external skill (`atool skill import`)** kapag gagamit ka ng community o company `SKILL.md` (kasama ang design skills gamit ang `--set-design`) pati ang companion files nito (`references/`, `templates/`).
- **Magtala sa project memory (`atool memory add`)** tuwing may mahalagang architectural decision, bagong coding convention, domain term, o malalim na bug na naayos.

## 4. Paano Gamitin Step by Step {#step-by-step}

### Paggamit ng Custom Skills {#skills-steps}

1. **Gumawa ng bagong custom skill:**
   ```bash
   atool skill new myteam-review --description "Patakbuhin ang team security at accessibility checklist bago mag-PR"
   ```
2. **I-edit ang `.agentic/custom/skills/myteam-review/SKILL.md`** at ilagay ang eksaktong instructions, tapos mag-sync:
   ```bash
   atool sync
   ```
3. **O mag-import ng existing skill folder/file:**
   ```bash
   atool skill import ./shared-skills/api-linter
   ```
4. **Tingnan ang lahat ng active skills at kung saang layer (`core` vs `custom`) galing ang bawat isa:**
   ```bash
   atool skill list
   ```

### Paggamit ng Project Memory {#memory-steps}

1. **Magdagdag ng entry** sa alinman sa apat na category (`decisions`, `conventions`, `glossary`, `lessons-learned`):
   ```bash
   atool memory add decisions --title "ADR-001: Use PostgreSQL JSONB for Audit Payloads" --body "Nagbibigay ng flexible event schemas habang pinapanatili ang transactional integrity." --tags "database,architecture"
   ```
2. **I-list ang mga naitalang memory entries** (lahat o naka-filter):
   ```bash
   atool memory list
   atool memory list lessons-learned
   ```

## 5. Mga Kailangang Input {#required-inputs}

- **Para sa `atool skill new`:** Valid lowercase skill name (`^[a-z0-9][a-z0-9._-]*$`) at opsyonal na `--description` / `--force`.
- **Para sa `atool skill import`:** Path sa local `.md` file o directory na may `SKILL.md`, plus opsyonal na `--name`, `--set-design`, `--force`.
- **Para sa `atool memory add`:** Category (`decisions`, `conventions`, `glossary`, o `lessons-learned`), `--title`, `--body`, at opsyonal na comma-separated `--tags`.

## 6. Inaasahang Output {#expected-outputs}

- **Custom skill:** `.agentic/custom/skills/<name>/SKILL.md` (at anumang imported companion files) na awtomatikong naka-compile sa lahat ng enabled AI adapters.
- **Memory entry:** May petsa at structured Markdown section na idinagdag sa `.agentic/memory/<kind>.md` at awtomatikong lumalabas sa `atool brief --json`.

## 7. Halimbawa ng Paggamit {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Magtala ng bug-fix lesson at tingnan ang project memory
atool memory add lessons-learned --title "Normalize Windows CRLF in Frontmatter Tests" --body "Always write Markdown specs with newline='\n' so SHA-256 hashes match across Windows and Linux." --tags "windows,testing"
atool memory list lessons-learned
---output---
Recorded in lessons-learned: Normalize Windows CRLF in Frontmatter Tests
                        Project Memory
┏━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┓
┃ Category        ┃ Heading                                     ┃ Date       ┃ Tags            ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━┩
│ lessons-learned │ Normalize Windows CRLF in Frontmatter Tests │ 2026-12-15 │ windows, testing│
└─────────────────┴─────────────────────────────────────────────┴────────────┴─────────────────┘
```

## 8. Mga Karaniwang Pagkakamali {#common-mistakes}

- **Paggamit ng malalaking letra o espasyo sa pangalan ng custom skill:** Kailangang tumugma sa `^[a-z0-9][a-z0-9._-]*$` (at kino-compile sa strict kebab-case para sa Agent Skills compatibility).
- **Pagkalimot sa `atool sync` matapos ang manual edit sa `.agentic/custom/`:** Awtomatikong nagsi-sync ang `atool skill new` / `import`, pero kung direktang in-edit mo ang files sa editor, mag-`atool sync` pagkatapos.
- **Maling memory category:** Tanggap lang ang `decisions`, `conventions`, `glossary`, at `lessons-learned`.

## 9. Pag-aayos ng Problema (Troubleshooting) {#troubleshooting}

| Sintomas | Posibleng Sanhi | Solusyon |
|---|---|---|
| Nabigo ang `atool skill new` dahil `Custom skill already exists` | May folder na may parehong pangalan sa `.agentic/custom/skills/`. | I-edit ang existing file, pumili ng ibang pangalan, o magpasa ng `--force`. |
| Nabigo ang `atool skill import` dahil `must contain a 'SKILL.md' file` | Walang `SKILL.md` sa root ng folder na itinuro mo. | Ituro nang direkta sa `.md` file o siguraduhing may `SKILL.md` sa loob ng folder. |
| Hindi lumalabas ang mas lumang memory entries sa `atool brief` | Lumampas sa default na `--memory-limit 10`. | Magpasa ng `atool brief --memory-limit 25` (hanggang `100`) para makita ang mas maraming entries. |
