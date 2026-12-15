---
title: Database & Design Workflows (Phase 4a & 4b)
description: Complete 9-part guide to Phase 4a paradigm-adaptive database design (/agentic-db) and Phase 4b pluggable UI/UX design systems (/agentic-design, --design-skill, docs/design/references/, and tokens.json).
keywords: [database, erd, agentic-db, design system, agentic-design, design-skill, tokens.json, references, phase 4]
---

## 1. What It Does {#what-it-does}

Phase 4 provides **two independently optional architecture modules** that sit between approved `project-context.md` and roadmap generation:

- **Phase 4a — Database Architecture (`/agentic-db`):** Designs a paradigm-adaptive data model (`auto`, `relational`, `document`, or `hybrid`), Mermaid ERD (`docs/database/erd.md`), and storage/indexing/migration strategy (`docs/database/architecture.md`)—or cleanly marks `not-applicable` for database-free projects (`--no-db`).
- **Phase 4b — UI/UX Design System (`/agentic-design`):** Establishes your visual design system (`docs/design/design-system.md` + optional `docs/design/tokens.json`), ingests developer-supplied screenshots, brand guides, or CSS files from `docs/design/references/`, and integrates seamlessly with **any preferred external or custom design skill** (`workflow.design.preferred_skill` / `--design-skill`)—or cleanly skips for backend/CLI apps (`--no-design`).

## 2. Why It Exists {#why-it-exists}

Jumping straight from requirements to coding causes two classic failures:
- **Schema churn:** Tables, foreign keys, and indexes get invented inconsistently across different features.
- **UI drift:** Each new screen invents different button styles, colors, spacing, and typography—or ignores your existing brand kit and favorite design skill (like `frontend-design` or `ui-ux-pro-max`).

Phase 4 locks both architectural contracts *before* the roadmap splits work into individual specs, and records their SHA-256 hashes so downstream specs catch drift automatically.

## 3. When to Use It {#when-to-use}

- **Enable Phase 4a (`workflow.database.enabled: true`):** Whenever your app stores persistent data in SQL (PostgreSQL, SQLite, MySQL), NoSQL (MongoDB, Firestore, DynamoDB), or a hybrid store. Skip with `--no-db` for static sites, pure CLIs, or stateless libraries.
- **Enable Phase 4b (`workflow.design.enabled: true`):** Whenever your app has a user interface (web, mobile, desktop). Skip with `--no-design` for APIs, backend workers, or CLI packages.

## 4. How to Use It Step by Step {#step-by-step}

1. **Configure Phase 4 toggles** during `atool init` (or update anytime via `atool config set`):
   ```bash
   atool config set workflow.database.enabled true
   atool config set workflow.database.paradigm relational
   atool config set workflow.design.enabled true
   atool config set workflow.design.framework tailwind
   ```
2. **Optional — Drop custom design references** into `docs/design/references/` (screenshots, Figma exports, logo SVGs, brand palette notes). `atool` treats this folder as **immutable** and never overwrites it.
3. **Optional — Attach your favorite design skill:**
   - **External/global skill already installed in your IDE:**
     ```bash
     atool config set workflow.design.preferred_skill frontend-design
     ```
   - **Local skill file or folder imported into the repo:**
     ```bash
     atool skill import ./path/to/ui-ux-pro-max --set-design
     ```
   Setting `preferred_skill` automatically synthesizes a dynamic `design-preferences` rule across all enabled AI adapters!
4. **Run `/agentic-db` (if enabled):** Review `docs/database/erd.md` and `docs/database/architecture.md`, then confirm approval:
   ```bash
   atool approve database
   ```
5. **Run `/agentic-design` (if enabled):** Review `docs/design/design-system.md` (and optional `tokens.json`), then confirm approval:
   ```bash
   atool approve design
   ```

## 5. Required Inputs {#required-inputs}

- Approved `docs/context/project-context.md` (`atool check --phase db` / `--phase design` verifies this gate first).
- Optional brand references placed under `docs/design/references/`.
- Optional `workflow.design.preferred_skill` name or imported skill folder.

## 6. Expected Outputs {#expected-outputs}

- **Phase 4a:** `docs/database/architecture.md` and `docs/database/erd.md` (with YAML frontmatter `status: approved` and Mermaid ERD).
- **Phase 4b:** `docs/design/design-system.md` (and optional `docs/design/tokens.json`), plus dynamic `design-preferences` rule compiled into every enabled agent adapter when `preferred_skill` is set.
- Both artifacts feed SHA-256 hashes into `docs/roadmap/roadmap.yaml` and every downstream `spec.md`.

## 7. Example Usage {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Import a custom design skill and set it as preferred_skill in one command
atool skill import ./my-design-skill/SKILL.md --name acme-ui --set-design
---output---
Imported skill /acme-ui (1 file(s)) into .agentic/custom/skills/acme-ui/
Set as preferred design skill: acme-ui
Synced to adapters: generic, antigravity, claude
```

## 8. Common Mistakes {#common-mistakes}

- **Enabling Phase 4a/4b on a pure CLI or backend API:** Forces unnecessary approval gates. Pass `--no-db` or `--no-design` (or set `enabled: false` in `.agentic/config.yaml`) so `atool check` cleanly reports `not-applicable`.
- **Running `/agentic-db` or `/agentic-design` before approving `project-context.md`:** `atool check --phase db` / `--phase design` will exit with code `2` until `project-context.md` is approved.
- **Putting brand files inside `.agentic/core/` instead of `docs/design/references/`:** Always store design inspiration and assets in `docs/design/references/` so they stay safe across `atool upgrade`.

## 9. Troubleshooting {#troubleshooting}

| Symptom | Cause | Fix |
|---|---|---|
| `atool check --phase roadmap` blocks on missing `database` or `design` | `workflow.database.enabled` or `workflow.design.enabled` is `true`, but the Phase 4 doc has not been created/approved yet. | Either complete `/agentic-db` / `/agentic-design` + `atool approve`, or disable the unused phase with `atool config set workflow.database.enabled false`. |
| Dynamic `design-preferences` rule still shows up after clearing `preferred_skill` | You edited `.agentic/config.yaml` manually without running `atool sync`. | Run `atool sync` so `atool` automatically prunes the old `design-preferences` adapter file. |
| Want to change DB paradigm from `auto` to `document` | Auto-detection picked a different default. | Run `atool config set workflow.database.paradigm document` and re-run `/agentic-db`. |
