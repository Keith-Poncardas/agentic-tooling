# End-to-End 6-Phase Workflow Guide

`agentic-tooling` organizes AI-assisted development into six interconnected phases backed by deterministic `atool` checks.

---

## Phase 1 — Initialize & Configure (or Migrate an Existing Project)

For **greenfield** repositories:

```bash
atool init my-app --agent antigravity,claude
cd my-app
```

For **existing (brownfield)** repositories with existing source code, legacy specs/PRDs, or existing AI configs:

```bash
cd existing-app
atool migrate --scan-only
atool migrate --from context/project.md --agent antigravity,claude
```

Then run **`/agentic-migrate`** inside your AI coding agent. It reads `atool migrate --json`, reconciles legacy docs against the actual codebase (**code-first ground truth**), surfaces every legacy-vs-code discrepancy under `## 8. Open Questions & Ambiguities` in `docs/context/project-context.md`, drafts `docs/architecture/overview.md` and `.agentic/memory/*`, and builds a baseline `docs/roadmap/roadmap.yaml` + `ROADMAP.md` marking shipped capabilities as `IMPLEMENTED` with `origin: baseline` and `evidence:` paths. All migrated artifacts start as `status: draft` until you refine/approve them via `/agentic-grill` and `atool approve`.

Review `.agentic/config.yaml` and confirm your `commands.{test,lint,typecheck,build}` values.

---

## Phase 2 — Raw Project Requirements (`/agentic-context`)

Describe what you want to build naturally—either inline in your AI agent:

```text
/agentic-context

Build a multi-tenant invoice management API in Python + FastAPI + PostgreSQL.
Users belong to organizations, can create/send/void invoices, and export PDFs...
```

Or paste longer notes into `docs/context/raw-requirements.md` and run `/agentic-context`.

**Result:**
- `docs/context/raw-requirements.md` preserves your timestamped verbatim input.
- `docs/context/project-context.md` contains the structured `status: draft` specification with an `Open Questions & Ambiguities` section.

If you add new ideas later, re-running `/agentic-context` appends a new raw snapshot and merges additions non-destructively into `project-context.md`.

---

## Phase 3 — Interactive Grilling & Approval (`/agentic-grill`)

```text
/agentic-grill
```

The AI agent audits `docs/context/project-context.md` for missing business rules, conflicts, and technical uncertainties, asks focused thematic rounds of questions, updates `project-context.md` directly, and logs durable decisions into `.agentic/memory/decisions.md`.

Once you are satisfied and explicitly approve, the skill runs:

```bash
atool approve project-context
```

---

## Phase 4a — Database Architecture & ERD (`/agentic-db`)

```text
/agentic-db
```

- **Database-backed projects:** Adapts to Relational, NoSQL/Document, or Hybrid paradigms and writes design-only `docs/database/erd.md` (Mermaid `erDiagram`) and `docs/database/architecture.md`. Once reviewed and approved, runs `atool approve database`.
- **Database-free projects:** Confirm no database is needed (or run `atool config set workflow.database.enabled false`) so Phase 4a is marked `not-applicable` and Phase 5 proceeds cleanly.

---

## Phase 4b — UI/UX Design Architecture & Custom Design Skills (`/agentic-design`)

```text
/agentic-design
```

- **Custom design references:** Drop brand guidelines, color palettes, Tailwind/CSS theme snippets, screenshots/mockups, or Figma links into `docs/design/references/` before invoking `/agentic-design`.
- **Preferred design skill (3 modes):**
  1. Use the built-in `/agentic-design` skill out of the box.
  2. Import a local/team skill folder into the repo: `atool skill import ./path/to/my-design-skill --set-design` (syncs across all enabled agents).
  3. Delegate to an already-installed global agent skill: `atool config set workflow.design.preferred_skill frontend-design` (automatically compiles `design-preferences` rules into every enabled adapter).
- **UI-free projects:** Pass `--no-design` at `atool init` or run `atool config set workflow.design.enabled false` so Phase 4b is marked `not-applicable`.
- Once reviewed and approved, `/agentic-design` runs `atool approve design`.

---

## Phase 5 — Development Roadmap (`/agentic-roadmap`)

```text
/agentic-roadmap
```

Generates dependency-ordered phases and small, verifiable specifications in `docs/roadmap/roadmap.yaml`, runs `atool roadmap validate` and `atool roadmap render` to build `docs/roadmap/ROADMAP.md`, and upon approval runs `atool approve roadmap`.

---

## Phase 6 — Spec-to-Code Execution Loop

Execute **one specification at a time**:

1. **Draft & approve spec:** `/agentic-spec`
   - Calls `atool roadmap start <spec-id>` (sets `IN PROGRESS`, creates `specs/<id>-<slug>/`, optionally creates Git branch).
   - Writes `spec.md` and runs `atool approve spec <spec-id>` after your sign-off.
2. **Plan & task breakdown:** `/agentic-plan <spec-id>`
   - Writes `plan.md` and ordered `tasks.md`.
3. **Implement:** `/agentic-implement <spec-id>`
   - Implements `tasks.md` sequentially with tests.
   - If blocked, records the reason via `atool roadmap block <spec-id> --reason "..."`.
4. **Verify & complete:** `/agentic-verify <spec-id>`
   - Audits every acceptance criterion into `verification.md` with concrete code/test evidence.
   - Runs `atool verify <spec-id> --json` across configured `test`, `lint`, `typecheck`, and `build` commands.
   - After your explicit confirmation, runs `atool roadmap complete <spec-id>`, stamping `IMPLEMENTED`, rolling up the phase status, and regenerating `docs/roadmap/ROADMAP.md`.

---

## Day-2 Changes — Sanitize → `/agentic-grill <ID>` → Hard Gate → Execute

Once your MVP is underway or shipped, you do not need to re-run Phases 2–5—yet vague prompts are still rigorously sanitized before any code is written.

### New Features & Enhancements (`/agentic-feature`)

```text
# Single vague feature
/agentic-feature Add 24-hour disappearing Stories like Facebook

# Or multiple vague features / epic in one prompt (auto-creates BATCH-NNN draft)
/agentic-feature Add Stories, Post Bookmarks, and a Notification Bell
```

1. **Sanitize & Draft Only (zero coding):** Runs `atool brief --json` and `atool check --phase feature --json`, reads canonical docs + codebase, preserves your verbatim raw prompt, and writes a sanitized `status: draft` artifact (`specs/FEAT-NNN-<slug>/spec.md` for single features, or `docs/changes/BATCH-NNN-<slug>.md` for 2+ features / epics) with explicit `## Open Questions & Ambiguities` (`- [ ]`).
2. **Rigorous Grill & Hard Approval Gate (`/agentic-grill <FEAT-NNN | BATCH-NNN>`):** Interrogates every open ambiguity round-by-round, updates the draft directly, applies any confirmed surgical Context/DB/Design deltas (`atool approve` + `atool roadmap sync-hashes`), and stamps `atool approve spec FEAT-NNN` or `atool approve batch BATCH-NNN` (which deterministically rejects approval if any `- [ ]` open question remains). For approved batches, deterministically queues clean `FEAT-001..N` entries into `roadmap.yaml`.
3. **Execute & Verify:**
   - **Tier 1 (Small / Medium Fast-Track):** `/agentic-implement FEAT-NNN` (follows embedded tasks in approved `spec.md`) → `/agentic-verify FEAT-NNN`.
   - **Tier 2 (Large Feature):** `/agentic-plan FEAT-NNN` → `/agentic-implement FEAT-NNN` → `/agentic-verify FEAT-NNN`.
   - **Zero-Ambiguity Shortcut:** If the sanitized draft already has 0 open questions, confirm immediate approval and proceed directly to `/agentic-implement` or `/agentic-plan`.

### Bug Fixes & Regressions (`/agentic-fix`)

```text
# Single vague bug
/agentic-fix Uploading a big photo sometimes fails with a 500 error

# Or batch QA bug list (auto-creates BATCH-NNN draft grouped by root cause)
/agentic-fix Fix 500 on >5MB upload, dark mode flicker on reload, and broken mobile menu scroll
```

1. **Diagnose & Draft Only (zero coding):** Runs `atool brief --json` + `atool check --phase fix --json`, inspects actual code/tests/logs to isolate root cause, and writes `specs/FIX-NNN-<slug>/fix.md` (`status: draft`, hotfix sequential-lock bypass) or `docs/changes/BATCH-NNN-<slug>.md` with Verbatim Raw Report, Root Cause Analysis, Surgical Fix Plan, Regression Test Plan, and `## Open Questions & Ambiguities`.
2. **Grill & Approve (`/agentic-grill <FIX-NNN | BATCH-NNN>`):** Resolves every open question and stamps `atool approve fix FIX-NNN` (or `atool approve batch BATCH-NNN` + queues `FIX-001..N`). If 0 open questions exist, confirm immediate approval right away.
3. **Surgical Patch, Regression Test & Memory Lesson:** Run `/agentic-implement FIX-NNN` (hard-gated on `status: approved`), then `/agentic-verify FIX-NNN` (runs `atool verify`, writes `verification.md`, stamps `IMPLEMENTED` after sign-off, and records the root-cause takeaway via `atool memory add lessons`).

---

## Optional Module — Git Workflow & Release Management (`/agentic-git` & `atool git`)

Opt in per project via `atool init --git-workflow`, `atool migrate --git-workflow`, or:

```bash
atool config set workflow.git.enabled true
```

Enabling `workflow.git.enabled: true` automatically compiles dynamic `git-workflow` rules across all enabled AI agent adapters (and prunes them cleanly if disabled).

- **Local-Only & Remote Guard Rails:** `atool git status` and `atool git preflight` verify repo validity, commit history, clean working tree, branch protection, and `local-only` vs `remote-connected` (`origin`) mode—allowing full local branching/committing without remotes while failing fast with actionable errors if a remote push is attempted without `origin`.
- **Standardized Branching (`atool git start`):** Creates `feature/`, `fix/`, `refactor/` from `develop` (auto-bootstrapping `develop` from `main` in `gitflow`, or off `main` in `github-flow`) and `hotfix/` directly from `main`.
- **Conventional Commits (`atool git commit` / `/agentic-git`):** Validates `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, blocks unguarded commits on `main`, and runs lightweight `lint`/`typecheck` checks.
- **SemVer Releases & Conflict-Safe Merges (`atool git version|merge|release|push`):** Computes `MAJOR.MINOR.PATCH` + pre-release bumps (`develop` pre-releases vs `main` prod releases), syncs manifests + `CHANGELOG.md`, tags `v`-prefixed releases, requires full `atool verify` + `--confirm-prod` for production, aborts merge conflicts cleanly without data loss, and back-merges hotfixes into `develop`.
- **Safe Opt-In Deployment Prep (`atool git deploy-prep`):** Verifies branch separation, SemVer tag on `HEAD`, and passing checks without ever auto-deploying unless `--deploy` (and `--confirm-prod` for prod) is explicitly passed and `commands.deploy_dev` / `commands.deploy_prod` is configured.

---

## Optional Module — Multi-Developer & Team Development Mode (`/agentic-assign-team`, `/agentic-team` & `atool team`)

Opt in per project via `atool init --team [--team-preset lite|standard|strict]`, `atool migrate --mode team`, or `atool team init --preset lite` (default `workflow.mode: individual` remains zero-overhead for solo developers).

Enabling `workflow.mode: team` compiles dynamic `team-workflow` rules (including your optional `docs/team/guidelines.md`) across all enabled AI agent adapters and prunes them cleanly if switched back to `individual`.

- **Progressive Presets (`atool team preset <lite|standard|strict>`):** Start with `lite` (Lead Developer governance, role-based feature authorization, and collaborative roadmaps without mandatory `architecture-map.yaml` or integration gates) and upgrade to `standard` or `strict` as your team grows.
- **Interactive Team Assignment (`/agentic-assign-team`):** Parse natural-language member assignments, clarify missing emails/roles/responsibilities interactively, validate `>= 1` Lead Developer and zero conflicts (`atool team validate-roster`), and persist to `docs/team/roster.yaml` (Lead-gated after bootstrap).
- **Enforced Lead Authority & Feature Authorization (`atool team authorize`):** Codebase access ≠ feature authorization. Team Mode mutations fail closed (`exit 1`) without a verified identity (`ATOOL_DEVELOPER` or `git config user.email`; `--dev` is read-only). Leads control feature creation, assignments, roadmap governance, and approvals; Developers are strictly authorized only on their explicitly assigned specs with zero `--force` bypass.
- **Team-Oriented Roadmaps (`/agentic-roadmap`, `atool roadmap render|next`):** Author optional `owner`, `priority`, `coordination`/`parallelizable`, `coordination_notes`, and `conflict_risks` in `docs/roadmap/roadmap.yaml` (synced with isolated `docs/team/features/<spec-id>.yaml`). `ROADMAP.md` displays Lead vs. per-Developer tables, unassigned backlog, and conflict risks, while `atool roadmap next`, `atool team my-work`, and `atool brief --json` filter Developers' actionable queues strictly to their authorized specs.
- **Architecture-First Boundaries, Contracts & Integration Gate (`standard` / `strict`):** Partition disjoint file/directory globs, read-only `shared_resources`, and DB schema ownership in `docs/team/architecture-map.yaml`, lock versioned contracts in `docs/team/contracts/<id>.md`, guard edits via `atool team check`, render `docs/team/BOARD.md`, and verify `specs/<id>/integration.md` via `atool team integrate`.
