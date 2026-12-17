---
title: Slash Skills Reference
description: Complete guide to all 15 built-in /agentic-* slash skills in agentic-tooling v0.6.0—phases, roles, startup gates, Team Mode authorization checks, hard boundaries, arguments, outputs, and cross-IDE invocation.
keywords: [slash skills, skills reference, agentic-context, agentic-grill, agentic-db, agentic-design, agentic-roadmap, agentic-spec, agentic-plan, agentic-implement, agentic-verify, agentic-migrate, agentic-feature, agentic-fix, agentic-git, agentic-assign-team, agentic-team]
---

## How Slash Skills Work Across AI Editors {#overview}

While `atool` CLI commands run deterministically in your terminal (zero LLM calls), **slash skills** (`/agentic-*`) are structured playbooks you invoke inside your **AI coding agent chat**.

When you run `atool init`, `atool migrate`, or `atool sync`, all **15 bundled core skills** (plus any custom skills in `.agentic/custom/skills/`) are compiled into the exact format your AI editor expects:

| AI Editor / Agent | How You Invoke a Skill | Generated Source File |
|---|---|---|
| **Antigravity (App / CLI / IDE)** | Type `/agentic-<name>` in chat | `.agents/skills/agentic-<name>/SKILL.md` + `.agents/workflows/agentic-<name>.md` |
| **Claude Code** | Type `/agentic-<name>` in chat | `.claude/skills/agentic-<name>/SKILL.md` + `.claude/commands/agentic-<name>.md` |
| **Cursor** | Type `/agentic-<name>` in Agent chat | `.cursor/commands/agentic-<name>.md` |
| **GitHub Copilot** | Invoke prompt `/agentic-<name>` | `.github/prompts/agentic-<name>.prompt.md` |
| **Gemini CLI** | Type `/agentic-<name>` in Gemini CLI | `.gemini/commands/agentic-<name>.toml` |
| **Generic / Other Agents** | Ask agent to follow `AGENTS.md` + `.agentic/core/skills/<name>/SKILL.md` | `AGENTS.md` |

## Complete Catalog of All 15 Bundled Skills {#skill-catalog}

| Skill | Phase | Agent Role(s) | Hard Boundary / Key Gate |
|---|---|---|---|
| `/agentic-migrate` | `1` | Requirements Analyst + System Planner | Code-first brownfield reconciliation; never auto-approves migrated drafts |
| `/agentic-context` | `2` | Requirements Analyst | Appends verbatim raw input; drafts `project-context.md` (`status: draft`) |
| `/agentic-grill` | `3` | Requirements Analyst | **Zero source-code edits;** clears all `- [ ]` open questions before `atool approve` |
| `/agentic-db` | `4` | Database Architect | Requires approved `project-context.md` (`atool check --phase db`) |
| `/agentic-design` | `4` | Design Architect | Ingests `docs/design/references/` + `preferred_skill`; requires approved context |
| `/agentic-roadmap` | `5` | System Planner | Lead-gated in Team Mode; validates DAG & owners (`atool roadmap validate`); renders collaborative `ROADMAP.md` |
| `/agentic-spec` | `6` | System Planner | Team Mode authz-gated (`spec.draft`); picks next authorized spec (`atool roadmap next`) and drafts `spec.md` |
| `/agentic-plan` | `6` | System Planner | Requires approved `spec.md` + Team Mode ownership (`spec.plan`); produces `plan.md` + `tasks.md` |
| `/agentic-implement` | `6` | Implementation Engineer | Requires approved `spec.md` / `fix.md` + Team Mode ownership (`spec.implement`); **never stamps `IMPLEMENTED`** |
| `/agentic-verify` | `6` | Verification Reviewer | Team Mode authz-gated (`spec.verify` / `spec.complete`); runs `atool verify`; stamps `IMPLEMENTED` only after sign-off |
| `/agentic-feature` | `7` | Requirements Analyst + System Planner | **Sanitize & Draft Only (zero coding);** Lead-gated for new features in Team Mode; drafts `FEAT-NNN` or `BATCH-NNN` |
| `/agentic-fix` | `7` | Implementation Engineer (read-only) + Analyst | **Diagnose & Draft Only (zero coding);** Lead-gated by default (or draft-only with `allow_dev_bug_draft: true`) |
| `/agentic-git` | `7` | Git Release Operator | Runs `atool git status` preflight; enforces Conventional Commits & `--confirm-prod` |
| `/agentic-assign-team` | `8` | Team Coordinator | Interactively clarifies members, unique emails, roles & responsibilities; validates conflicts; Lead-gated after bootstrap |
| `/agentic-team` | `8` | System Planner + Verification Reviewer | Orchestrates Team Mode presets, guidelines, boundaries, contracts, assignments, guards & integration gate |

---

## Day-1 & Brownfield Skills (Phases 1–5) {#day1-skills}

### `/agentic-migrate` *(Phase 1 — Brownfield Onboarding)* {#skill-migrate}
- **Argument hint:** `[optional legacy doc path(s), e.g., context/project.md or PRD.md]`
- **What it does:** Runs `atool migrate --scan-only` / `--from`, inspects real source/test files, reconciles code-first truth against legacy docs, drafts `docs/context/project-context.md` + optional Phase 4 docs + baseline `docs/roadmap/roadmap.yaml` (`origin: baseline` + `evidence:`), and surfaces doc-vs-code conflicts under `## Open Questions & Ambiguities`.

### `/agentic-context` *(Phase 2 — Project Context)* {#skill-context}
- **Argument hint:** `[raw requirements text or path to notes file]`
- **What it does:** Preserves your verbatim input with timestamp in `docs/context/raw-requirements.md` and transforms it into a structured, agent-ready `docs/context/project-context.md` (`status: draft`) listing explicit ambiguities for Phase 3.

### `/agentic-grill` *(Phase 3 & Universal — Zero-Ambiguity Interrogation)* {#skill-grill}
- **Argument hint:** `[optional focus area, FEAT-NNN, FIX-NNN, or BATCH-NNN]`
- **Hard boundary:** **Never edits application source code.**
- **What it does:** Interrogates every open question in `project-context.md`, `FEAT-NNN`, `FIX-NNN`, `BATCH-NNN`, or Team Mode contracts in focused rounds until all `- [ ]` checkboxes are resolved and you explicitly confirm `atool approve`.

### `/agentic-db` *(Phase 4a — Database Architecture & ERD)* {#skill-db}
- **Argument hint:** `[optional paradigm override: relational|document|hybrid]`
- **Startup gate:** `atool check --phase db --json`
- **What it does:** Generates paradigm-adaptive `docs/database/erd.md` (Mermaid ERD) and `docs/database/architecture.md` (indexing, migrations, constraints), or marks `not-applicable` when `workflow.database.enabled: false`.

### `/agentic-design` *(Phase 4b — UI/UX Design System)* {#skill-design}
- **Argument hint:** `[optional design direction note or reference path]`
- **Startup gate:** `atool check --phase design --json`
- **What it does:** Ingests assets from `docs/design/references/` and follows any configured `workflow.design.preferred_skill` to produce `docs/design/design-system.md` (and optional `docs/design/tokens.json`).

### `/agentic-roadmap` *(Phase 5 — Development Roadmap)* {#skill-roadmap}
- **Argument hint:** `[optional re-plan note]`
- **Startup gate:** `atool check --phase roadmap --json` (and `atool team authorize approve.project --json` in Team Mode—Lead Developer only)
- **What it does:** Breaks your approved project context (+ DB/Design) into dependency-ordered phases and specifications in `docs/roadmap/roadmap.yaml`, validates DAG acyclicity (`atool roadmap validate`), and renders `docs/roadmap/ROADMAP.md`. In Team Mode, partitions Lead vs. per-Developer ownership, priorities, independent vs. coordinated tracks, and concurrent conflict risks to minimize overlap.

---

## Phase 6 Execution Skills {#phase6-skills}

### `/agentic-spec` *(Phase 6a — Specification Authoring)* {#skill-spec}
- **Argument hint:** `[spec-id (optional; defaults to next eligible roadmap spec)]`
- **What it does:** Runs `atool check --phase spec --json` + `atool roadmap next`, transitions the chosen spec to `IN PROGRESS`, and drafts an unambiguous `specs/<id>-<slug>/spec.md` anchored to upstream hashes.

### `/agentic-plan` *(Phase 6b — Technical Plan & Tasks)* {#skill-plan}
- **Argument hint:** `[spec-id]`
- **What it does:** Requires an approved `spec.md` (`atool check --phase plan --spec <id>`), then creates `specs/<id>-<slug>/plan.md` (architecture, file changes, testing strategy) and ordered checklist `tasks.md`. *(Skipped for Day-2 Tier 1 Fast-Track specs and `FIX-NNN`.)*

### `/agentic-implement` *(Phase 6c / Day-2 Execute — Guided Implementation)* {#skill-implement}
- **Argument hint:** `[spec-id or FIX-NNN]`
- **Startup gate:** `atool check --phase implement --spec <id> --json` (hard block if `status: draft` or open questions remain).
- **What it does:** Implements tasks sequentially from `tasks.md` (Full-SDD), embedded tasks in `spec.md` (Fast-Track), or surgical fix steps in `fix.md` (`FIX-NNN`), writes automated tests, runs `atool verify <id> --json` (plus `atool team check <id> --context dev` in Team Mode), and **never** marks a spec `IMPLEMENTED` on its own.

### `/agentic-verify` *(Phase 6d / Day-2 Verify — Dual Verification Gate)* {#skill-verify}
- **Argument hint:** `[spec-id or FIX-NNN]`
- **Startup gate:** `atool check --phase verify --spec <id> --json`
- **What it does:** Audits every acceptance criterion against real files/tests, runs `atool verify <id> --json` (plus strict `atool team check <id> --context verify` in Team Mode), writes `specs/<id>-<slug>/verification.md`, asks for your explicit sign-off, then runs `atool roadmap complete <id>` (and logs a lesson via `atool memory add lessons-learned` for `FIX-NNN`).

---

## Day-2, Git & Team Mode Skills (Phases 7–8) {#day2-git-team-skills}

### `/agentic-feature` *(Phase 7 — Day-2 Feature Intake)* {#skill-feature}
- **Argument hint:** `[vague feature idea(s), epic notes, file path, or queued FEAT-NNN ID]`
- **Hard boundary:** **Zero source-code edits.** Runs `atool brief --json` + `atool check --phase feature --json`, classifies queued pickup / Tier 1 Fast-Track / Tier 2 Full-SDD / Tier 3 `BATCH-NNN`, writes a `status: draft` spec or batch brief preserving your verbatim request, and hands off to `/agentic-grill`.

### `/agentic-fix` *(Phase 7 — Day-2 Bug Fix Intake)* {#skill-fix}
- **Argument hint:** `[vague bug symptom(s), QA bug list, error trace, or queued FIX-NNN ID]`
- **Hard boundary:** **Zero source-code edits.** Diagnoses root cause read-only, writes a `status: draft` surgical `fix.md` (`FIX-NNN`, bypassing the sequential active-spec lock safely) or `BATCH-NNN` brief, and hands off to `/agentic-grill`.

### `/agentic-git` *(Phase 7 — Optional Git Workflow)* {#skill-git}
- **Argument hint:** `[start|commit|merge|release|push|deploy-prep|status] [details]`
- **What it does:** Runs `atool git status --json` preflight first, protects `main`, authors AI-assisted Conventional Commits via `atool git commit`, executes verified merges/SemVer releases with `--confirm-prod` confirmation, respects local-only repos cleanly, and never auto-deploys.

### `/agentic-assign-team` *(Phase 8 — Interactive Team Assignment)* {#skill-assign-team}
- **Argument hint:** `[natural-language team member assignments, roles, emails, and responsibilities]`
- **Startup gate:** `atool team status --json` and `atool team validate-roster --json` (Lead-gated once `>= 1` Lead Developer exists; bootstrap open when 0 Leads exist)
- **What it does:** Parses natural-language instructions (names, unique valid emails, roles `lead | developer | shared-owner`, and responsibilities), auto-derives clean member handles, asks targeted follow-up questions when any detail is missing or ambiguous, previews the full roster table for explicit confirmation, and writes `docs/team/roster.yaml` via `atool team member add|update` + `atool team validate-roster`.

### `/agentic-team` *(Phase 8 — Multi-Developer Team Mode)* {#skill-team}
- **Argument hint:** `[setup|preset|architect|contract|assign|deps|check|board|my-work|integrate] [details]`
- **What it does:** Orchestrates Team Mode end-to-end—enables `atool team init --preset <lite|standard|strict>`, manages presets & `docs/team/guidelines.md`, designs disjoint module/shared/DB boundaries in `docs/team/architecture-map.yaml`, drafts & locks `docs/team/contracts/<id>.md`, runs Lead-gated `atool team assign` & `deps`, checks `atool team authorize` & `atool team check`, refreshes `atool team board` / `my-work`, and guides `specs/<id>/integration.md` + `atool team integrate <id>`.
