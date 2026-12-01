---
name: sdd-workflow
description: Universal 6-phase Spec-Driven Development workflow rules and mandatory approval gates.
always_apply: true
---

# Spec-Driven Development (SDD) Workflow Rules

1. **Shared Project Context Is Authoritative.** All architectural, database, roadmap, and implementation decisions MUST align with `docs/context/project-context.md` (and `docs/database/architecture.md` when enabled).
2. **Run Deterministic Gate Checks First.** Before starting Phases 3–6, execute `atool check --phase <phase> --json`. If exit code is `2` (unapproved prerequisite or upstream SHA-256 drift), pause, report the exact findings to the developer, and obtain explicit confirmation before proceeding.
3. **Never Auto-Approve Major Gates.** Do not run `atool approve` or `atool roadmap complete` until the developer has explicitly confirmed approval.
4. **Sequential Specification Execution.** Implement one specification at a time following `docs/roadmap/roadmap.yaml` dependency order (unless `workflow.roadmap.allow_parallel_specs` is enabled or `--allow-parallel` is requested).
5. **No Premature Completion.** Never mark a specification `IMPLEMENTED` merely because code was written. Complete `/agentic.verify` (acceptance evidence in `verification.md` + configured automated checks via `atool verify <spec-id>` + explicit developer sign-off).
6. **Preserve Developer Customizations.** Never overwrite `.agentic/custom/` or `docs/context/raw-requirements.md`. Record durable architectural decisions and lessons in `.agentic/memory/` via `atool memory add`.
