---
title: Day-1 6-Phase Spec-Driven Development
description: Complete 9-part guide to agentic-tooling's flagship 6-phase Spec-Driven Development (SDD) workflow—from raw requirements to verified implementation with explicit approval gates and SHA-256 drift detection.
keywords: [day-1 sdd, 6-phase, spec-driven development, agentic-context, agentic-grill, agentic-roadmap, agentic-spec, agentic-plan, agentic-implement, agentic-verify]
---

## 1. What It Does {#what-it-does}

**Day-1 6-Phase Spec-Driven Development (SDD)** turns a plain-English (or Filipino) project idea into a fully structured, traceable software repository where every line of code maps back to an approved specification.

Instead of letting an AI coding agent improvise from vague chat prompts, `atool` splits project creation into six deterministic phases:
1. **Phase 1 — Init:** Scaffold `.agentic/`, `docs/`, `specs/`, and compile agent adapters (`atool init`).
2. **Phase 2 — Context:** Capture verbatim requirements into `docs/context/raw-requirements.md` and synthesize `docs/context/project-context.md` (`/agentic-context`).
3. **Phase 3 — Rigorous Grill:** Interrogate and clear every `## Open Questions & Ambiguities` item until approved (`/agentic-grill` → `atool approve project-context`).
4. **Phase 4 — Database & Design (Optional):** Design your database ERD/architecture (`/agentic-db`) and UI/UX design system (`/agentic-design`) when enabled.
5. **Phase 5 — Roadmap:** Generate a dependency-ordered DAG roadmap (`docs/roadmap/roadmap.yaml` → `docs/roadmap/ROADMAP.md`) via `/agentic-roadmap`.
6. **Phase 6 — Spec → Plan → Implement → Verify:** Deliver one specification at a time (`/agentic-spec` → `/agentic-plan` → `/agentic-implement` → `/agentic-verify` → `atool roadmap complete`).

## 2. Why It Exists {#why-it-exists}

When beginners or teams build with AI coding agents directly from long chat threads, three problems happen quickly:
- **Context amnesia:** Starting a new chat forgets earlier architectural choices.
- **Silent assumptions:** The AI guesses missing edge cases instead of asking you.
- **Premature "done" claims:** The AI says a feature is finished even when tests fail or requirements were missed.

The 6-phase SDD loop stores truth in Git-tracked Markdown/YAML files with **YAML frontmatter SHA-256 hashes** (`atool check`), forcing ambiguities to be resolved *before* code is written and proving completion with real test evidence.

## 3. When to Use It {#when-to-use}

- Starting a **new (greenfield)** web app, API, CLI tool, library, or mobile app from scratch.
- Rebuilding a prototype into a clean, maintainable production architecture.
- Onboarding an AI agent (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI) so it follows strict engineering standards from day one.

*(Have an existing codebase already? Use [Brownfield Project Migration](doc:features/brownfield-migration) first instead of starting blank.)*

## 4. How to Use It Step by Step {#step-by-step}

1. **Initialize the repository** in your terminal:
   ```bash
   atool init
   ```
2. **Capture your project context** in your AI coding agent chat:
   ```text
   /agentic-context Build a neighborhood library lending app where members can browse books, reserve copies, and track due dates.
   ```
3. **Grill and approve your context:**
   ```text
   /agentic-grill
   ```
   Answer the agent's clarifying questions until `## Open Questions & Ambiguities` is empty, then confirm approval:
   ```bash
   atool approve project-context
   ```
4. **Run optional Phase 4a/4b** (only if enabled in `.agentic/config.yaml`):
   - `/agentic-db` → confirm → `atool approve database`
   - `/agentic-design` → confirm → `atool approve design`
5. **Generate and approve the roadmap:**
   ```text
   /agentic-roadmap
   ```
   Validate and approve:
   ```bash
   atool roadmap validate
   atool approve roadmap
   ```
6. **Execute Phase 6 one spec at a time:**
   - `/agentic-spec` → review → `atool approve spec P1-S1`
   - `/agentic-plan` → review `plan.md` and `tasks.md`
   - `/agentic-implement` → code + automated tests
   - `/agentic-verify` → runs `atool verify P1-S1 --json` + fills `verification.md` → confirm sign-off → `atool roadmap complete P1-S1`

## 5. Required Inputs {#required-inputs}

- **Your project idea or requirements document:** Plain text pasted in chat or an existing file path (e.g., `requirements.md`).
- **Your answers during `/agentic-grill`:** Explicit decisions for each open question (tech stack, user roles, edge cases, constraints).
- **Your explicit approval confirmation** before running `atool approve ...` or `atool roadmap complete ...`.

## 6. Expected Outputs {#expected-outputs}

- **Immutable requirements archive:** `docs/context/raw-requirements.md`
- **Authoritative project context:** `docs/context/project-context.md` (`status: approved`)
- **Optional architecture docs:** `docs/database/{architecture,erd}.md` and `docs/design/design-system.md`
- **Dependency-ordered roadmap:** `docs/roadmap/roadmap.yaml` + auto-rendered `docs/roadmap/ROADMAP.md`
- **Per-spec traceable folders:** `specs/<spec-id>-<slug>/{spec,plan,tasks,verification}.md`

## 7. Example Usage {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Check project approval gates and find the next eligible spec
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

## 8. Common Mistakes {#common-mistakes}

- **Skipping `/agentic-grill`:** Running `atool approve project-context` while `- [ ]` open questions remain will deterministically fail.
- **Hand-editing `docs/roadmap/ROADMAP.md`:** `ROADMAP.md` is generated from `docs/roadmap/roadmap.yaml`. Always mutate statuses through `atool roadmap start|block|supersede|complete` and `atool roadmap render`.
- **Starting two specs at once in Individual Mode:** By default `allow_parallel_specs` is `false`. Complete your active spec first (or use `/agentic-fix` for urgent bugs).
- **Deleting YAML frontmatter:** Every core doc needs its `--- ... ---` header for SHA-256 drift tracking.

## 9. Troubleshooting {#troubleshooting}

| Symptom | Cause | Fix |
|---|---|---|
| `atool check` exits with code `2` (`unapproved_prerequisite`) | An upstream artifact (like `project-context.md`) is still `status: draft`. | Run `/agentic-grill`, resolve open questions, and run `atool approve project-context`. |
| `atool check` reports `upstream_drift` | You edited `project-context.md` after generating the roadmap or spec. | Re-approve the changed doc (`atool approve project-context`) and run `atool roadmap sync-hashes --include-active-specs`. |
| `atool roadmap complete P1-S1` fails with `missing verification.md` | `/agentic-verify` was skipped or `verification.md` still has unchecked `[ ]` items. | Run `/agentic-verify P1-S1`, ensure all acceptance criteria are `[x]` with evidence, then retry. |
