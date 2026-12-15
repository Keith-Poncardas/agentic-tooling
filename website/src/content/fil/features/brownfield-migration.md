---
title: Brownfield Project Migration
description: Kumpletong 9-part guide sa pag-onboard ng existing codebases gamit ang atool migrate at /agentic-migrate—zero-LLM scanning, idempotent legacy context snapshots, baseline roadmap evidence, at code-first reconciliation.
keywords: [brownfield, migration, atool migrate, agentic-migrate, existing codebase, baseline roadmap, scan-only, legacy docs]
---

## 1. Ano ang Ginagawa Nito {#what-it-does}

Ligtas na ipinapasok ng **Brownfield Project Migration** (`atool migrate` + `/agentic-migrate`) ang isang **existing codebase** sa Spec-Driven Development nang hindi binabago ang kahit isang linya ng application code mo at hindi binubura ang lumang docs.

Gumagana ito sa dalawang magkatuwang na layer:
1. **Deterministic CLI (`atool migrate`):** Zero-LLM scanner na sumusuri sa mga programming language, bilang ng source/test files, database signals, UI framework signals, test/lint/build commands, legacy documentation files, at existing AI configs (`.cursorrules`, `CLAUDE.md`, atbp.). Non-destructive nitong ini-initialize ang `.agentic/` at sina-snapshot nang verbatim ang legacy docs sa `docs/context/raw-requirements.md`.
2. **AI Onboarding Skill (`/agentic-migrate`):** Binabasa ang scan inventory at aktwal na source code, pinagtutugma ang **code-first truth** laban sa lumang docs, nagda-draft ng `project-context.md` (at opsyonal na `database/` & `design/`), at bumubuo ng baseline `roadmap.yaml` kung saan ang mga gumagana nang feature ay markadong `IMPLEMENTED` na may `origin: baseline` at totoong `evidence:` file paths.

## 2. Bakit Ito Nilikha {#why-it-exists}

Karamihan sa totoong repositories ay may mga buwan nang code, hiwa-hiwalay na `README.md` o PRD files, at minsan ay lumang notes. Kung magsisimula ka sa blangkong `/agentic-context`, mababalewala ang gumagana nang code o mapagkakamalang totoo ang lumang dokumento. Tinitiyak ng brownfield migration na **aktwal na code ang basehan ng katotohanan** at inililitaw ang lahat ng pagkakaiba sa `## Open Questions & Ambiguities`.

## 3. Kailan Ito Gagamitin {#when-to-use}

- Kapag gagamitin mo ang `agentic-tooling` sa **existing project** na may source code na.
- Kapag ipapasok ang existing team repository sa v0.4.0 Team Mode (`atool migrate --team`).
- Kapag gusto mong makita muna ang madedetect ng `atool` *bago* gumawa ng anumang file (`atool migrate --scan-only`).

## 4. Paano Gamitin Step by Step {#step-by-step}

1. **I-preview nang ligtas ang repository (read-only):**
   ```bash
   atool migrate --scan-only
   ```
2. **I-initialize ang `.agentic/` at i-snapshot ang legacy requirements/docs:**
   ```bash
   atool migrate --from README.md --from docs/PRD.md
   ```
   *(Magdagdag ng `--team` kung gusto mo agad ng Team Mode, `--git-workflow` para sa opt-in Git rules, o `-y` para tanggapin agad ang auto-detected recommendations.)*
3. **Patakbuhin ang `/agentic-migrate` sa loob ng AI coding agent:**
   Babasahin ng agent ang aktwal na codebase at scan output, at magda-draft ng `docs/context/project-context.md` (`status: draft`) at baseline `docs/roadmap/roadmap.yaml`.
4. **Linawin ang mga doc-vs-code conflicts gamit ang `/agentic-grill`:**
   I-review ang bawat pagkakaiba sa `## Open Questions & Ambiguities` at magpasya kung alin ang susundin.
5. **Kumpirmahin at i-approve ang baseline artifacts:**
   ```bash
   atool approve project-context
   atool roadmap validate
   atool approve roadmap
   ```
   Handa ka na para sa Day-2 features (`/agentic-feature`) at bug fixes (`/agentic-fix`)!

## 5. Mga Kailangang Input {#required-inputs}

- Existing repository folder (may Git man o wala; magpasa ng `--no-git` kung ayaw mong mag-`git init`).
- Opsyonal na `--from <path>` file paths (puwedeng ulitin) para sa existing `README.md`, PRD, architecture doc, o notes na gusto mong itago nang verbatim sa `docs/context/raw-requirements.md`.
- Opsyonal na override flags: `--agent <name>`, `--db` / `--no-db`, `--design` / `--no-design`, `--design-skill <name>`, `--mode individual|team`, `--team`, `--git-workflow`.

## 6. Inaasahang Output {#expected-outputs}

- **Walang nababago sa existing source code o lumang docs** (mananatiling buo ang lahat).
- `.agentic/config.yaml` na may auto-detected languages, DB paradigm, UI framework, at `commands.{test,lint,typecheck,build}`.
- Timestamped verbatim snapshots na idempotent na idinadagdag sa `docs/context/raw-requirements.md` (hindi dinudoble kapag inulit).
- Draft `docs/context/project-context.md` at baseline `docs/roadmap/roadmap.yaml` na may `origin: baseline`, `[BASELINE]` badge sa `ROADMAP.md`, at listahan ng `evidence:` files.

## 7. Halimbawa ng Paggamit {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: I-scan ang existing repo nang ligtas at i-snapshot ang README.md
atool migrate --from README.md -y
---output---
╭───────────────────────────── atool migrate ─────────────────────────────╮
│ Initialized `.agentic/` for brownfield migration in C:/projects/shop-api│
│ • Languages: Python | Source files: 24 | Test files: 9                  │
│ • Recommended Database: enabled (relational) — sqlalchemy, alembic      │
│ • Recommended Design: not-applicable (no UI framework signals detected) │
│ • Legacy Docs Found: 3 | Legacy AI Configs: 1                           │
│ • Snapshotted into raw-requirements.md: README.md                       │
│                                                                         │
│ Next step: Open your AI coding agent and run /agentic-migrate to draft  │
│ aligned SDD artifacts and a baseline roadmap for review.                │
╰─────────────────────────────────────────────────────────────────────────╯
```

## 8. Mga Karaniwang Pagkakamali {#common-mistakes}

- **Pagtitiwala agad sa lumang docs kaysa sa totoong code:** Laging i-verify kung ano ang aktuwal na ginagawa ng code; ipinapatupad ng `/agentic-migrate` ang code-first truth.
- **Magkasalungat na flags:** Ang sabay na `--no-db` at `--db` (o `--mode individual` at `--team`) ay agad magbibigay ng error.
- **Pag-auto-approve ng migrated drafts:** Huwag i-approve ang `project-context.md` o `roadmap.yaml` hangga't hindi mo nasusuri ang baseline items at evidence paths.

## 9. Pag-aayos ng Problema (Troubleshooting) {#troubleshooting}

| Sintomas | Posibleng Sanhi | Solusyon |
|---|---|---|
| Maling na-detect ng `atool migrate` kung may DB o UI | Hindi karaniwan ang framework o nasa ibang repo ang frontend. | Gumamit ng `--no-db` / `--db` o `--no-design` / `--design`, o baguhin sa `atool config set`. |
| Nagpakita ng `skipped_duplicates` nang ulitin ang `atool migrate --from README.md` | Pinipigilan ng snapshot deduplication ang dobleng kopya. | Normal at ligtas ito! Magpasa ng bagong file path kung may iba ka pang legacy doc. |
| Gustong awtomatikong i-convert ang `.cursorrules` sa `.agentic/custom/rules/` | Planado pa lang sa `PHASE-5` (`P5-S1`) ang `--import-rules` at wala pa sa v0.4.0. | Kopyahin muna nang mano-mano ang rules sa `.agentic/custom/rules/<name>.md` at mag-`atool sync`. |
