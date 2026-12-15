---
title: Day-2 Features, Fixes at Batches
description: Kumpletong 9-part guide para sa Day-2 incremental changes—atool brief, /agentic-feature, /agentic-fix, /agentic-grill, BATCH-NNN multi-item triage, Fast-Track vs Full-SDD specs, hotfix bypass, at surgical hash syncing.
keywords: [day-2, agentic-feature, agentic-fix, agentic-grill, atool brief, batch, feat, fix, hotfix bypass, sync-hashes]
---

## 1. Ano ang Ginagawa Nito {#what-it-does}

Nagbibigay ang **Day-2 Features, Bug Fixes at Batches** ng mahigpit at zero-ambiguity na proseso para sa bawat pagbabago *pagkatapos* ng unang MVP o brownfield onboarding:

- **`atool brief --json`:** Zero-LLM context summary na nagpapakita ng canonical docs, roadmap progress, recent project memory, recommended read order, Team Mode state, at drift findings sa iisang command.
- **`/agentic-feature` (Sanitize at Draft Lang):** Ginagawang context-anchored `status: draft` specification (`FEAT-NNN` sa `specs/FEAT-NNN-<slug>/spec.md`) o multi-item epic brief (`docs/changes/BATCH-NNN-<slug>.md`) ang malabong ideya nang **walang code edits**.
- **`/agentic-fix` (Diagnose, Sanitize at Draft Lang):** Hinahanap ang root cause ng bug report at gumagawa ng `status: draft` surgical fix brief (`FIX-NNN` sa `specs/FIX-NNN-<slug>/fix.md`) o batch brief—**walang code edits** din at may awtomatikong **sequential-lock bypass** para hindi maabala ang in-progress feature.
- **`/agentic-grill <ID>` + `atool approve`:** Tinatanong at nililinaw ang bawat `## Open Questions & Ambiguities`, tapos deterministikong nila-lock ang approval (`atool approve spec|fix|batch <ID>`).

## 2. Bakit Ito Nilikha {#why-it-exists}

Kadalasang magulo ang Day-2 requests ("dagdagan ng dark mode at export sa CSV", "minsan nagbe-break ang login sa mobile"). Kapag dumiretso ang AI coding agent sa pag-edit ng files, manghuhula lang ito at posibleng masira ang architecture.

Pinipilit ng **Sanitize → Grill → Hard Gate → Execute** ang malinaw na hangganan:
- Ang intake skills (`/agentic-feature`, `/agentic-fix`) ay **hindi kailanman gagalaw ng source code**.
- Deterministikong hinaharang ng `atool approve spec|fix|batch` ang approval habang may unchecked `- [ ]` open question pa.
- Hinahati sa maayos na `BATCH-NNN` brief ang maramihang request para maisagawa nang sunod-sunod ang bawat `FEAT-NNN` at `FIX-NNN`.

## 3. Kailan Ito Gagamitin {#when-to-use}

- **Isang malinaw na maliit/katamtamang feature (Tier 1 Fast-Track):** Gamitin ang `/agentic-feature <ideya>` na may naka-embed nang plan & tasks sa loob mismo ng `spec.md`.
- **Malaki o cross-cutting na feature (Tier 2 Full-SDD):** Gamitin ang `/agentic-feature <ideya>` → `/agentic-grill` → `/agentic-plan` → `/agentic-implement` → `/agentic-verify`.
- **Urgent bug report (kahit may ginagawa kang feature):** Gamitin ang `/agentic-fix <sintomas>`—ligtas na lumulusot ang `FIX-NNN` sa single-active-spec lock!
- **Maramihan o magkahalong request ("epic"):** I-paste lahat sa `/agentic-feature` o `/agentic-fix` para makabuo muna ng `BATCH-NNN` triage brief.

## 4. Paano Gamitin Step by Step {#step-by-step}

1. **Tingnan ang kasalukuyang context (zero LLM cost):**
   ```bash
   atool brief --json
   ```
2. **I-sanitize ang request (walang code edits):**
   - Para sa feature: `/agentic-feature Magdagdag ng CSV export para sa monthly expense reports`
   - Para sa bug: `/agentic-fix Nasira ang columns kapag may kuwit sa description ng exported CSV`
3. **I-grill at linawin ang lahat ng ambiguities:**
   ```text
   /agentic-grill FEAT-001
   ```
   *(O `/agentic-grill FIX-001` o `/agentic-grill BATCH-001`.)*
4. **I-lock ang approval kapag kumpirmado na ang lahat ng desisyon:**
   ```bash
   atool approve spec FEAT-001
   # o: atool approve fix FIX-001
   # o: atool approve batch BATCH-001
   ```
   *(Kung nagkaroon ng surgical update sa `project-context.md`, i-approve ang `project-context` at patakbuhin ang `atool roadmap sync-hashes --include-active-specs` para manatiling drift-free ang active specs habang buo ang historical `IMPLEMENTED` specs.)*
5. **Isagawa at i-verify:**
   - `/agentic-plan FEAT-001` *(para lang sa Tier 2 Full-SDD; laktawan sa Fast-Track specs at `FIX-NNN`)*
   - `/agentic-implement FEAT-001` *(magsulat ng code + tests)*
   - `/agentic-verify FEAT-001` *(i-audit ang acceptance criteria + `atool verify`)*
   - Kumpirmahin ang sign-off → `atool roadmap complete FEAT-001`

## 5. Mga Kailangang Input {#required-inputs}

- Hilaw na feature request, bug report, error logs, o listahan ng mga gusto (itinatago nang verbatim sa draft).
- Malinaw na sagot sa `/agentic-grill` para malutas ang bawat open question.
- Explicit developer confirmation bago mag-`atool approve` at `atool roadmap complete`.

## 6. Inaasahang Output {#expected-outputs}

- **Feature spec:** `specs/FEAT-NNN-<slug>/spec.md` (plus `plan.md`, `tasks.md` kung Tier 2, at `verification.md` pagkatapos ng verification) na rehistrado sa `docs/roadmap/roadmap.yaml` (default phase: `FEATURES`, o custom phase gamit ang `--phase`).
- **Bug fix spec:** `specs/FIX-NNN-<slug>/fix.md` + `verification.md` na rehistrado sa `docs/roadmap/roadmap.yaml` (default phase: `FIXES`), plus bagong aral sa `.agentic/memory/lessons-learned.md`.
- **Multi-item batch brief:** `docs/changes/BATCH-NNN-<slug>.md` na may maayos na listahan ng child `FEAT-NNN` / `FIX-NNN`.

## 7. Halimbawa ng Paggamit {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Magrehistro at agad simulan ang urgent Day-2 bug fix (lumulusot sa active feature lock!)
atool roadmap add --kind fix --title "Escape commas in CSV export" --objective "Unquoted commas break columns -> use stdlib csv.writer with QUOTE_MINIMAL" --start
---output---
Added & started FIX-001 -> IN PROGRESS (phase FIXES: IN PROGRESS)
  Workspace: specs/FIX-001-escape-commas-in-csv-export
```

## 8. Mga Karaniwang Pagkakamali {#common-mistakes}

- **Pag-uutos sa `/agentic-feature` o `/agentic-fix` na mag-code agad:** Strictly Sanitize at Draft Only ang mga ito. Linisin muna ang ambiguities sa `/agentic-grill` at i-approve bago mag-`/agentic-implement`.
- **Pagkalimot sa `atool roadmap sync-hashes` matapos mag-update ng `project-context.md`:** Magbababala ng `upstream_drift` ang active specs hanggang ma-sync ang hashes.
- **Paglaktaw sa regression tests sa `FIX-NNN`:** Kailangan ng bawat bug fix ng regression test para hindi na bumalik ang bug.

## 9. Pag-aayos ng Problema (Troubleshooting) {#troubleshooting}

| Sintomas | Posibleng Sanhi | Solusyon |
|---|---|---|
| Nabigo ang `atool approve spec FEAT-001` dahil `unresolved Open Questions & Ambiguities` | May isa o higit pang `- [ ]` checkbox pa sa `## Open Questions & Ambiguities`. | Patakbuhin ang `/agentic-grill FEAT-001`, lutasin lahat, at palitan ng `None — all ambiguities resolved.` |
| Nabigo ang `atool roadmap add --kind feature --start` dahil `Sequential mode active` | May isa pang `IN PROGRESS` na feature sa Individual Mode. | Tapusin muna ang active feature, i-queue nang walang `--start`, o magdagdag ng `--allow-parallel`. |
| Nagbababala ang `atool check` ng `upstream_drift` sa `roadmap.yaml` | Binago ang `project-context.md` sa gitna ng Day-2 work. | Patakbuhin ang `atool approve project-context` at `atool roadmap sync-hashes --include-active-specs`. |
