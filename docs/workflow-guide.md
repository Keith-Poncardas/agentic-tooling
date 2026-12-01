# End-to-End 6-Phase Workflow Guide

`agentic-tooling` organizes AI-assisted development into six interconnected phases backed by deterministic `atool` checks.

---

## Phase 1 — Initialize & Configure

```bash
atool init my-app --agent antigravity,claude
cd my-app
```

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
