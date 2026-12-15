---
title: Day-2 Features, Bug Fixes & Batches
description: Complete 9-part guide to Day-2 incremental changes—atool brief, /agentic-feature, /agentic-fix, /agentic-grill, BATCH-NNN multi-item triage, Fast-Track vs Full-SDD specs, hotfix bypass, and surgical hash syncing.
keywords: [day-2, agentic-feature, agentic-fix, agentic-grill, atool brief, batch, feat, fix, hotfix bypass, sync-hashes]
---

## 1. What It Does {#what-it-does}

**Day-2 Features, Bug Fixes & Batches** give you a strict, zero-ambiguity intake loop for every change *after* your initial MVP or brownfield onboarding:

- **`atool brief --json`:** Zero-LLM context digest surfacing canonical docs, roadmap progress, recent project memory, recommended read order, active Team Mode state, and any drift findings in one command.
- **`/agentic-feature` (Sanitize & Draft Only):** Turns vague feature idea(s) into a context-anchored `status: draft` specification (`FEAT-NNN` in `specs/FEAT-NNN-<slug>/spec.md`) or a multi-item epic brief (`docs/changes/BATCH-NNN-<slug>.md`) with **zero code edits**.
- **`/agentic-fix` (Diagnose, Sanitize & Draft Only):** Investigates the root cause of bug report(s) and produces a `status: draft` surgical fix brief (`FIX-NNN` in `specs/FIX-NNN-<slug>/fix.md`) or batch brief—also with **zero code edits** and automatic **sequential-lock bypass** so urgent fixes never collide with an in-progress feature.
- **`/agentic-grill <ID>` + `atool approve`:** Interrogates and clears every `## Open Questions & Ambiguities` item, then locks approval deterministically (`atool approve spec|fix|batch <ID>`).

## 2. Why It Exists {#why-it-exists}

Day-2 requests are usually messy ("add dark mode and export to CSV", "login breaks sometimes on mobile"). If an AI coding agent jumps straight into editing files, it silently guesses half the requirements and breaks existing architecture.

The **Sanitize → Grill → Hard Gate → Execute** pattern forces a clean boundary:
- Intake skills (`/agentic-feature`, `/agentic-fix`) **never touch source code**.
- `atool approve spec|fix|batch` **deterministically blocks approval** while any unchecked `- [ ]` open question remains.
- Multi-item dumps are triaged into an ordered `BATCH-NNN` brief so each child `FEAT-NNN` or `FIX-NNN` gets executed cleanly in dependency order.

## 3. When to Use It {#when-to-use}

- **Single focused feature (Tier 1 Fast-Track):** Use `/agentic-feature <idea>` when adding a self-contained capability that embeds its concise plan & tasks right inside `spec.md`.
- **Large / cross-cutting feature (Tier 2 Full-SDD):** Use `/agentic-feature <idea>` followed by `/agentic-grill`, `/agentic-plan`, `/agentic-implement`, and `/agentic-verify`.
- **Urgent bug report (even mid-feature):** Use `/agentic-fix <symptom>`—`FIX-NNN` safely bypasses the single-active-spec lock!
- **Mixed or multi-item request ("epic"):** Paste the entire request into `/agentic-feature` or `/agentic-fix` to produce a `BATCH-NNN` triage brief first.

## 4. How to Use It Step by Step {#step-by-step}

1. **Inspect current context (zero LLM cost):**
   ```bash
   atool brief --json
   ```
2. **Sanitize the request (zero code edits):**
   - For a feature: `/agentic-feature Add CSV export for monthly expense reports`
   - For a bug: `/agentic-fix Exporting expenses with commas in descriptions shifts columns`
3. **Interrogate & clear all ambiguities:**
   ```text
   /agentic-grill FEAT-001
   ```
   *(Or `/agentic-grill FIX-001` or `/agentic-grill BATCH-001`.)*
4. **Lock approval once you confirm every decision:**
   ```bash
   atool approve spec FEAT-001
   # or: atool approve fix FIX-001
   # or: atool approve batch BATCH-001
   ```
   *(If the Day-2 change required a surgical update to `project-context.md`, approve `project-context` and run `atool roadmap sync-hashes --include-active-specs` so active specs remain drift-free while historical `IMPLEMENTED` specs stay untouched.)*
5. **Execute & verify:**
   - `/agentic-plan FEAT-001` *(only for Tier 2 Full-SDD; skipped for Fast-Track specs & `FIX-NNN`)*
   - `/agentic-implement FEAT-001` *(writes code + tests)*
   - `/agentic-verify FEAT-001` *(audits acceptance criteria + runs `atool verify`)*
   - Confirm sign-off → `atool roadmap complete FEAT-001`

## 5. Required Inputs {#required-inputs}

- Your raw feature request, bug report, error logs, or multi-item wish list (preserved verbatim in the draft).
- Explicit answers during `/agentic-grill` to resolve every open question.
- Explicit developer confirmation before `atool approve` and `atool roadmap complete`.

## 6. Expected Outputs {#expected-outputs}

- **Feature spec:** `specs/FEAT-NNN-<slug>/spec.md` (plus `plan.md`, `tasks.md` if Tier 2, and `verification.md` after verification) registered in `docs/roadmap/roadmap.yaml` (default phase: `FEATURES`, or custom named phase via `--phase`).
- **Bug fix spec:** `specs/FIX-NNN-<slug>/fix.md` + `verification.md` registered in `docs/roadmap/roadmap.yaml` (default phase: `FIXES`), plus a durable lesson recorded in `.agentic/memory/lessons-learned.md`.
- **Multi-item batch brief:** `docs/changes/BATCH-NNN-<slug>.md` with ordered child `FEAT-NNN` / `FIX-NNN` breakdown.

## 7. Example Usage {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Register and immediately start an urgent Day-2 bug fix (bypasses active feature lock!)
atool roadmap add --kind fix --title "Escape commas in CSV export" --objective "Unquoted commas break columns -> use stdlib csv.writer with QUOTE_MINIMAL" --start
---output---
Added & started FIX-001 -> IN PROGRESS (phase FIXES: IN PROGRESS)
  Workspace: specs/FIX-001-escape-commas-in-csv-export
```

## 8. Common Mistakes {#common-mistakes}

- **Asking `/agentic-feature` or `/agentic-fix` to write code immediately:** Those skills are strictly Sanitize & Draft Only. Always clear ambiguities with `/agentic-grill` and lock approval before `/agentic-implement`.
- **Forgetting `atool roadmap sync-hashes` after a Day-2 `project-context.md` edit:** Active specs will report `upstream_drift` until you re-baseline hashes.
- **Skipping regression tests on `FIX-NNN`:** Every bug fix must add a regression test proving the bug cannot quietly return.

## 9. Troubleshooting {#troubleshooting}

| Symptom | Cause | Fix |
|---|---|---|
| `atool approve spec FEAT-001` fails with `unresolved Open Questions & Ambiguities` | One or more `- [ ]` checkboxes still exist under `## Open Questions & Ambiguities`. | Run `/agentic-grill FEAT-001`, resolve every item, and replace the section with `None — all ambiguities resolved.` |
| `atool roadmap add --kind feature --start` fails with `Sequential mode active` | Another feature spec is still `IN PROGRESS` in Individual Mode. | Finish the active feature first, queue the new feature without `--start`, or pass `--allow-parallel`. |
| `atool check` warns about `upstream_drift` on `roadmap.yaml` | `project-context.md` was updated during a Day-2 change. | Run `atool approve project-context` followed by `atool roadmap sync-hashes --include-active-specs`. |
