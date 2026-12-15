---
title: Day-1 6-Phase Spec-Driven Development
description: Kumpletong 9-part guide sa 6-phase Spec-Driven Development (SDD) workflow ng agentic-tooling—mula sa hilaw na ideya hanggang verified implementation na may malinaw na approval gates at SHA-256 drift detection.
keywords: [day-1 sdd, 6-phase, spec-driven development, agentic-context, agentic-grill, agentic-roadmap, agentic-spec, agentic-plan, agentic-implement, agentic-verify]
---

## 1. Ano ang Ginagawa Nito {#what-it-does}

Binabago ng **Day-1 6-Phase Spec-Driven Development (SDD)** ang isang simpleng ideya sa English o Filipino tungo sa isang maayos at traceable na software repository kung saan bawat linya ng code ay may katumbas na approved specification.

Sa halip na manghula lang ang AI coding agent mula sa malabong prompt, hinahati ng `atool` ang paggawa ng project sa anim na malinaw na yugto:
1. **Phase 1 — Init:** I-scaffold ang `.agentic/`, `docs/`, `specs/`, at i-compile ang agent adapters (`atool init`).
2. **Phase 2 — Context:** Itago nang verbatim ang requirements sa `docs/context/raw-requirements.md` at buuin ang `docs/context/project-context.md` (`/agentic-context`).
3. **Phase 3 — Rigorous Grill:** Tanungin at linawin ang lahat ng nasa `## Open Questions & Ambiguities` hanggang maaprubahan (`/agentic-grill` → `atool approve project-context`).
4. **Phase 4 — Database at Design (Opsyonal):** Idisenyo ang database ERD/architecture (`/agentic-db`) at UI/UX design system (`/agentic-design`) kapag naka-enable.
5. **Phase 5 — Roadmap:** Bumuo ng dependency-ordered DAG roadmap (`docs/roadmap/roadmap.yaml` → `docs/roadmap/ROADMAP.md`) gamit ang `/agentic-roadmap`.
6. **Phase 6 — Spec → Plan → Implement → Verify:** Gawin nang isa-isa ang bawat spec (`/agentic-spec` → `/agentic-plan` → `/agentic-implement` → `/agentic-verify` → `atool roadmap complete`).

## 2. Bakit Ito Nilikha {#why-it-exists}

Kapag diretsong nagpapa-code sa AI coding agent gamit lang ang mahabang chat, tatlong problema ang madalas mangyari:
- **Context amnesia:** Pagbukas ng bagong chat, nakakalimutan ang naunang architecture decisions.
- **Tahimik na hula:** Hinuhulaan ng AI ang kulang na detalye sa halip na magtanong muna sa iyo.
- **Maling "tapos na":** Sinasabi ng AI na tapos na kahit bagsak ang tests o may nakaligtaang requirement.

Pinapanatili ng 6-phase SDD ang lahat ng katotohanan sa Git-tracked Markdown/YAML files na may **YAML frontmatter SHA-256 hashes** (`atool check`), kaya sigurado kang malinaw ang plano *bago* mag-code at may tunay na test evidence bago markahang tapos.

## 3. Kailan Ito Gagamitin {#when-to-use}

- Kapag magsisimula ng **bagong (greenfield)** web app, API, CLI tool, library, o mobile app mula sa wala.
- Kapag gagawa ng malinis at production-ready na bersyon ng isang prototype.
- Kapag gusto mong sumunod agad ang AI coding agent (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI) sa maayos na engineering workflow mula unang araw.

*(May existing code na ba ang folder mo? Gamitin muna ang [Brownfield Migration](doc:features/brownfield-migration) sa halip na magsimula sa blangko.)*

## 4. Paano Gamitin Step by Step {#step-by-step}

1. **I-initialize ang repository** sa terminal:
   ```bash
   atool init
   ```
2. **I-capture ang project context** sa AI coding agent chat:
   ```text
   /agentic-context Gumawa ng neighborhood library lending app kung saan puwedeng mag-browse ng libro, mag-reserve ng kopya, at mag-track ng due dates ang mga miyembro.
   ```
3. **I-grill at i-approve ang context:**
   ```text
   /agentic-grill
   ```
   Sagutin ang mga tanong hanggang mawala lahat ng item sa `## Open Questions & Ambiguities`, tapos kumpirmahin ang approval:
   ```bash
   atool approve project-context
   ```
4. **Patakbuhin ang opsyonal na Phase 4a/4b** (kung naka-enable sa `.agentic/config.yaml`):
   - `/agentic-db` → kumpirmahin → `atool approve database`
   - `/agentic-design` → kumpirmahin → `atool approve design`
5. **Bumuo at mag-approve ng roadmap:**
   ```text
   /agentic-roadmap
   ```
   I-validate at i-approve:
   ```bash
   atool roadmap validate
   atool approve roadmap
   ```
6. **Isagawa ang Phase 6 nang isang spec bawat pagkakataon:**
   - `/agentic-spec` → i-review → `atool approve spec P1-S1`
   - `/agentic-plan` → i-review ang `plan.md` at `tasks.md`
   - `/agentic-implement` → mag-code at magsulat ng automated tests
   - `/agentic-verify` → patakbuhin ang `atool verify P1-S1 --json` + punan ang `verification.md` → kumpirmahin ang sign-off → `atool roadmap complete P1-S1`

## 5. Mga Kailangang Input {#required-inputs}

- **Ideya o requirements document ng project:** Plain text sa chat o path ng file (hal., `requirements.md`).
- **Mga sagot mo sa `/agentic-grill`:** Malinaw na desisyon para sa bawat open question (tech stack, user roles, edge cases, constraints).
- **Explicit approval confirmation mo** bago patakbuhin ang `atool approve ...` o `atool roadmap complete ...`.

## 6. Inaasahang Output {#expected-outputs}

- **Immutable requirements archive:** `docs/context/raw-requirements.md`
- **Authoritative project context:** `docs/context/project-context.md` (`status: approved`)
- **Opsyonal na architecture docs:** `docs/database/{architecture,erd}.md` at `docs/design/design-system.md`
- **Dependency-ordered roadmap:** `docs/roadmap/roadmap.yaml` + auto-rendered na `docs/roadmap/ROADMAP.md`
- **Per-spec traceable folders:** `specs/<spec-id>-<slug>/{spec,plan,tasks,verification}.md`

## 7. Halimbawa ng Paggamit {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: I-check ang approval gates at tingnan ang susunod na eligible spec
atool status
atool roadmap next
---output---
╭────────────────────────────── atool status ──────────────────────────────╮
│ library-app  (C:/projects/library-app)                                   │
│ Agents: generic, antigravity, claude | Database: enabled | Design: enabled│
╰──────────────────────────────────────────────────────────────────────────╯
P1-S1 — Core Book Catalog & Search API (PHASE-1: Core MVP)
  Objective: Expose searchable catalog endpoints and seed book records.
```

## 8. Mga Karaniwang Pagkakamali {#common-mistakes}

- **Nilalaktawan ang `/agentic-grill`:** Deterministikong mabibigo ang `atool approve project-context` habang may `- [ ]` open questions pa.
- **Direktang ine-edit ang `docs/roadmap/ROADMAP.md`:** Awtomatikong nire-render ang `ROADMAP.md` mula sa `docs/roadmap/roadmap.yaml`. Laging gamitin ang `atool roadmap start|block|supersede|complete` at `atool roadmap render`.
- **Sabay na pagsisimula ng dalawang spec sa Individual Mode:** Default na `false` ang `allow_parallel_specs`. Tapusin muna ang active spec (o gamitin ang `/agentic-fix` para sa urgent bug).
- **Pagbura sa YAML frontmatter:** Kailangan ng bawat core doc ang `--- ... ---` header nito para sa SHA-256 drift tracking.

## 9. Pag-aayos ng Problema (Troubleshooting) {#troubleshooting}

| Sintomas | Posibleng Sanhi | Solusyon |
|---|---|---|
| Exit code `2` sa `atool check` (`unapproved_prerequisite`) | `status: draft` pa ang upstream artifact (tulad ng `project-context.md`). | Patakbuhin ang `/agentic-grill`, lutasin ang open questions, at i-run ang `atool approve project-context`. |
| Nagbababala ang `atool check` ng `upstream_drift` | Binago mo ang `project-context.md` pagkatapos gawin ang roadmap o spec. | I-approve ulit ang binagong doc (`atool approve project-context`) at i-run ang `atool roadmap sync-hashes --include-active-specs`. |
| Nabibigo ang `atool roadmap complete P1-S1` dahil `missing verification.md` | Hindi pa natatakbo ang `/agentic-verify` o may unchecked `[ ]` pa sa `verification.md`. | Patakbuhin ang `/agentic-verify P1-S1`, siguraduhing `[x]` lahat na may ebidensya, tapos ulitin. |
