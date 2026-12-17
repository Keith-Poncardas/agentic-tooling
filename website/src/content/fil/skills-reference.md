---
title: Reference ng Slash Skills
description: Kumpletong gabay sa lahat ng 15 na built-in /agentic-* slash skills sa agentic-tooling v0.6.0—phases, roles, startup gates, Team Mode authorization checks, hard boundaries, arguments, outputs, at cross-IDE invocation.
keywords: [slash skills, skills reference, agentic-context, agentic-grill, agentic-db, agentic-design, agentic-roadmap, agentic-spec, agentic-plan, agentic-implement, agentic-verify, agentic-migrate, agentic-feature, agentic-fix, agentic-git, agentic-assign-team, agentic-team]
---

## Paano Gumagana ang Slash Skills sa Iba't Ibang AI Editor {#overview}

Habang ang mga `atool` CLI command ay tumatakbo nang lokal sa terminal (zero LLM calls), ang **slash skills** (`/agentic-*`) ay structured playbooks na tinatawag mo sa loob ng **AI coding agent chat**.

Tuwing nagpapatakbo ka ng `atool init`, `atool migrate`, o `atool sync`, lahat ng **15 na bundled core skills** (plus custom skills sa `.agentic/custom/skills/`) ay awtomatikong kino-compile sa eksaktong format ng AI editor mo:

| AI Editor / Agent | Paano Tatawagin ang Skill | Generated Source File |
|---|---|---|
| **Antigravity (App / CLI / IDE)** | I-type ang `/agentic-<name>` sa chat | `.agents/skills/agentic-<name>/SKILL.md` + `.agents/workflows/agentic-<name>.md` |
| **Claude Code** | I-type ang `/agentic-<name>` sa chat | `.claude/skills/agentic-<name>/SKILL.md` + `.claude/commands/agentic-<name>.md` |
| **Cursor** | I-type ang `/agentic-<name>` sa Agent chat | `.cursor/commands/agentic-<name>.md` |
| **GitHub Copilot** | Tawagin ang prompt `/agentic-<name>` | `.github/prompts/agentic-<name>.prompt.md` |
| **Gemini CLI** | I-type ang `/agentic-<name>` sa Gemini CLI | `.gemini/commands/agentic-<name>.toml` |
| **Generic / Ibang Agents** | Ipasunod ang `AGENTS.md` + `.agentic/core/skills/<name>/SKILL.md` | `AGENTS.md` |

## Kumpletong Listahan ng 15 na Bundled Skills {#skill-catalog}

| Skill | Phase | Agent Role(s) | Hard Boundary / Key Gate |
|---|---|---|---|
| `/agentic-migrate` | `1` | Requirements Analyst + System Planner | Code-first brownfield reconciliation; hindi nag-o-auto-approve ng migrated drafts |
| `/agentic-context` | `2` | Requirements Analyst | Itinatago nang verbatim ang raw input; gumagawa ng `project-context.md` (`status: draft`) |
| `/agentic-grill` | `3` | Requirements Analyst | **Zero source-code edits;** nililinaw ang lahat ng `- [ ]` open questions bago ang `atool approve` |
| `/agentic-db` | `4` | Database Architect | Kailangan ng approved `project-context.md` (`atool check --phase db`) |
| `/agentic-design` | `4` | Design Architect | Gumagamit ng `docs/design/references/` + `preferred_skill`; kailangan ng approved context |
| `/agentic-roadmap` | `5` | System Planner | Lead-gated sa Team Mode; nagva-validate ng DAG at owners (`atool roadmap validate`); collaborative `ROADMAP.md` |
| `/agentic-spec` | `6` | System Planner | Team Mode authz-gated (`spec.draft`); pinipili ang susunod na authorized spec (`atool roadmap next`) |
| `/agentic-plan` | `6` | System Planner | Kailangan ng approved `spec.md` + Team Mode ownership (`spec.plan`); gumagawa ng `plan.md` + `tasks.md` |
| `/agentic-implement` | `6` | Implementation Engineer | Kailangan ng approved `spec.md` / `fix.md` + Team Mode ownership (`spec.implement`); **hindi nagmamarka ng `IMPLEMENTED`** |
| `/agentic-verify` | `6` | Verification Reviewer | Team Mode authz-gated (`spec.verify` / `spec.complete`); `atool verify`; `IMPLEMENTED` pagkatapos lang ng sign-off |
| `/agentic-feature` | `7` | Requirements Analyst + System Planner | **Sanitize at Draft Lang (zero coding);** Lead-gated sa bagong features sa Team Mode; `FEAT-NNN` o `BATCH-NNN` |
| `/agentic-fix` | `7` | Implementation Engineer (read-only) + Analyst | **Diagnose at Draft Lang (zero coding);** Lead-gated by default (o draft-only kung `allow_dev_bug_draft: true`) |
| `/agentic-git` | `7` | Git Release Operator | Nagpapatakbo ng `atool git status` preflight; Conventional Commits at `--confirm-prod` |
| `/agentic-assign-team` | `8` | Team Coordinator | Interactive na paglilinaw ng members, unique emails, roles at responsibilities; Lead-gated pagkatapos ng bootstrap |
| `/agentic-team` | `8` | System Planner + Verification Reviewer | Namamahala ng Team Mode presets, guidelines, boundaries, contracts, assignments, guards at integration gate |

---

## Day-1 at Brownfield Skills (Phases 1–5) {#day1-skills}

### `/agentic-migrate` *(Phase 1 — Brownfield Onboarding)* {#skill-migrate}
- **Argument hint:** `[optional legacy doc path(s), e.g., context/project.md or PRD.md]`
- **Ginagawa nito:** Nagpapatakbo ng `atool migrate --scan-only` / `--from`, sinusuri ang totoong source/test files, pinagtutugma ang code-first truth laban sa lumang docs, nagda-draft ng `docs/context/project-context.md` + opsyonal na Phase 4 docs + baseline `docs/roadmap/roadmap.yaml` (`origin: baseline` + `evidence:`), at inililista ang doc-vs-code conflicts sa `## Open Questions & Ambiguities`.

### `/agentic-context` *(Phase 2 — Project Context)* {#skill-context}
- **Argument hint:** `[raw requirements text or path to notes file]`
- **Ginagawa nito:** Itinatago nang verbatim na may timestamp ang input mo sa `docs/context/raw-requirements.md` at ginagawa itong structured `docs/context/project-context.md` (`status: draft`) kasama ang listahan ng open questions para sa Phase 3.

### `/agentic-grill` *(Phase 3 at Universal — Zero-Ambiguity Interrogation)* {#skill-grill}
- **Argument hint:** `[optional focus area, FEAT-NNN, FIX-NNN, or BATCH-NNN]`
- **Hard boundary:** **Hindi kailanman nag-e-edit ng application source code.**
- **Ginagawa nito:** Tinatanong at nililinaw ang bawat open question sa `project-context.md`, `FEAT-NNN`, `FIX-NNN`, `BATCH-NNN`, o Team Mode contracts hanggang mawala lahat ng `- [ ]` checkbox at kumpirmahin mo ang `atool approve`.

### `/agentic-db` *(Phase 4a — Database Architecture at ERD)* {#skill-db}
- **Argument hint:** `[optional paradigm override: relational|document|hybrid]`
- **Startup gate:** `atool check --phase db --json`
- **Ginagawa nito:** Gumagawa ng paradigm-adaptive `docs/database/erd.md` (Mermaid ERD) at `docs/database/architecture.md` (indexing, migrations, constraints), o minamarkahang `not-applicable` kapag `workflow.database.enabled: false`.

### `/agentic-design` *(Phase 4b — UI/UX Design System)* {#skill-design}
- **Argument hint:** `[optional design direction note or reference path]`
- **Startup gate:** `atool check --phase design --json`
- **Ginagawa nito:** Kinukuha ang assets sa `docs/design/references/` at sinusunod ang naka-configure na `workflow.design.preferred_skill` para mabuo ang `docs/design/design-system.md` (at opsyonal na `docs/design/tokens.json`).

### `/agentic-roadmap` *(Phase 5 — Development Roadmap)* {#skill-roadmap}
- **Argument hint:** `[optional re-plan note]`
- **Startup gate:** `atool check --phase roadmap --json` (at `atool team authorize approve.project --json` sa Team Mode—Lead Developer lang)
- **Ginagawa nito:** Hinahati ang approved project context (+ DB/Design) sa dependency-ordered phases at specifications sa `docs/roadmap/roadmap.yaml`, nagva-validate ng DAG acyclicity (`atool roadmap validate`), at nire-render ang `docs/roadmap/ROADMAP.md`. Sa Team Mode, hinahati nito ang Lead vs. per-Developer ownership, priorities, independent vs. coordinated tracks, at concurrent conflict risks para maiwasan ang banggaan.

---

## Phase 6 Execution Skills {#phase6-skills}

### `/agentic-spec` *(Phase 6a — Specification Authoring)* {#skill-spec}
- **Argument hint:** `[spec-id (optional; defaults to next eligible roadmap spec)]`
- **Ginagawa nito:** Nagpapatakbo ng `atool check --phase spec --json` + `atool roadmap next`, inililipat ang spec sa `IN PROGRESS`, at nagda-draft ng malinaw na `specs/<id>-<slug>/spec.md` na naka-angkla sa upstream hashes.

### `/agentic-plan` *(Phase 6b — Technical Plan at Tasks)* {#skill-plan}
- **Argument hint:** `[spec-id]`
- **Ginagawa nito:** Kailangan ng approved `spec.md` (`atool check --phase plan --spec <id>`), tapos gumagawa ng `specs/<id>-<slug>/plan.md` (architecture, file changes, testing strategy) at ordered checklist na `tasks.md`. *(Nilalaktawan sa Day-2 Tier 1 Fast-Track specs at `FIX-NNN`.)*

### `/agentic-implement` *(Phase 6c / Day-2 Execute — Guided Implementation)* {#skill-implement}
- **Argument hint:** `[spec-id or FIX-NNN]`
- **Startup gate:** `atool check --phase implement --spec <id> --json` (mahigpit na harang kung `status: draft` o may open questions pa).
- **Ginagawa nito:** Sunod-sunod na ginagawa ang tasks sa `tasks.md` (Full-SDD), embedded tasks sa `spec.md` (Fast-Track), o surgical fix steps sa `fix.md` (`FIX-NNN`), nagsusulat ng automated tests, nagpapatakbo ng `atool verify <id> --json` (at `atool team check <id> --context dev` sa Team Mode), at **hindi kailanman** nagmamarka ng `IMPLEMENTED` nang mag-isa.

### `/agentic-verify` *(Phase 6d / Day-2 Verify — Dual Verification Gate)* {#skill-verify}
- **Argument hint:** `[spec-id or FIX-NNN]`
- **Startup gate:** `atool check --phase verify --spec <id> --json`
- **Ginagawa nito:** Sinusuri ang bawat acceptance criterion laban sa totoong files/tests, nagpapatakbo ng `atool verify <id> --json` (at strict `atool team check <id> --context verify` sa Team Mode), nagsusulat ng `specs/<id>-<slug>/verification.md`, humihingi ng explicit sign-off mo, tapos nagpapatakbo ng `atool roadmap complete <id>` (at nagtatala sa `.agentic/memory/lessons-learned.md` para sa `FIX-NNN`).

---

## Day-2, Git at Team Mode Skills (Phases 7–8) {#day2-git-team-skills}

### `/agentic-feature` *(Phase 7 — Day-2 Feature Intake)* {#skill-feature}
- **Argument hint:** `[vague feature idea(s), epic notes, file path, or queued FEAT-NNN ID]`
- **Hard boundary:** **Zero source-code edits.** Nagpapatakbo ng `atool brief --json` + `atool check --phase feature --json`, inuuri kung queued pickup / Tier 1 Fast-Track / Tier 2 Full-SDD / Tier 3 `BATCH-NNN`, gumagawa ng `status: draft` spec o batch brief na may verbatim raw request, at ipinapasa sa `/agentic-grill`.

### `/agentic-fix` *(Phase 7 — Day-2 Bug Fix Intake)* {#skill-fix}
- **Argument hint:** `[vague bug symptom(s), QA bug list, error trace, or queued FIX-NNN ID]`
- **Hard boundary:** **Zero source-code edits.** Read-only na nagda-diagnose ng root cause, gumagawa ng `status: draft` surgical `fix.md` (`FIX-NNN`, ligtas na lumulusot sa sequential lock) o `BATCH-NNN` brief, at ipinapasa sa `/agentic-grill`.

### `/agentic-git` *(Phase 7 — Opsyonal na Git Workflow)* {#skill-git}
- **Argument hint:** `[start|commit|merge|release|push|deploy-prep|status] [details]`
- **Ginagawa nito:** Nagpapatakbo muna ng `atool git status --json` preflight, pinoprotektahan ang `main`, tumutulong magsulat ng Conventional Commits gamit ang `atool git commit`, nagpapatakbo ng verified merges/SemVer releases na may `--confirm-prod`, gumagana nang maayos sa local-only repos, at hindi nag-o-auto-deploy.

### `/agentic-assign-team` *(Phase 8 — Interactive na Pag-assign ng Team)* {#skill-assign-team}
- **Argument hint:** `[natural-language na listahan ng team members, roles, emails, at responsibilities]`
- **Startup gate:** `atool team status --json` at `atool team validate-roster --json` (Lead-gated kapag may `>= 1` Lead Developer na; bukas sa bootstrap kung 0 Lead pa)
- **Ginagawa nito:** Binabasa ang natural-language na utos (pangalan, unique valid emails, roles `lead | developer | shared-owner`, at responsibilities), awtomatikong bumubuo ng malinis na member IDs, nagtatanong ng follow-up kapag may kulang o malabo, nagpapakita ng preview table bago kumpirmahin, at isinusulat sa `docs/team/roster.yaml` gamit ang `atool team member add|update` at `atool team validate-roster`.

### `/agentic-team` *(Phase 8 — Multi-Developer Team Mode)* {#skill-team}
- **Argument hint:** `[setup|preset|architect|contract|assign|deps|check|board|my-work|integrate] [details]`
- **Ginagawa nito:** Namamahala ng buong Team Mode lifecycle—`atool team init --preset <lite|standard|strict>`, presets at `docs/team/guidelines.md`, disjoint module/shared/DB boundaries sa `docs/team/architecture-map.yaml`, `docs/team/contracts/<id>.md`, Lead-gated na `atool team assign` at `deps`, `atool team authorize` at `atool team check`, `atool team board` / `my-work`, at `specs/<id>/integration.md` + `atool team integrate <id>`.
