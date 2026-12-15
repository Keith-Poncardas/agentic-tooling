---
title: Brownfield Project Migration
description: Complete 9-part guide to onboarding existing codebases with atool migrate and /agentic-migrate—zero-LLM scanning, idempotent legacy context snapshots, baseline roadmap evidence, and code-first reconciliation.
keywords: [brownfield, migration, atool migrate, agentic-migrate, existing codebase, baseline roadmap, scan-only, legacy docs]
---

## 1. What It Does {#what-it-does}

**Brownfield Project Migration** (`atool migrate` + `/agentic-migrate`) safely brings an **already-existing codebase** into Spec-Driven Development without touching a single line of your application code or deleting your old documentation.

It works in two coordinated layers:
1. **Deterministic CLI (`atool migrate`):** Zero-LLM scanner that inspects your repository's languages, source/test file counts, database signals, UI framework signals, test/lint/build commands, legacy documentation files, and existing AI config files (`.cursorrules`, `CLAUDE.md`, etc.). It initializes `.agentic/` non-destructively and snapshots legacy docs verbatim into `docs/context/raw-requirements.md`.
2. **AI Onboarding Skill (`/agentic-migrate`):** Reads the verified scan inventory and real source code, reconciles **code-first truth** against legacy docs, drafts `project-context.md` (and optional `database/` & `design/`), and builds a baseline `roadmap.yaml` where already-shipped features are marked `IMPLEMENTED` with `origin: baseline` and real `evidence:` file paths.

## 2. Why It Exists {#why-it-exists}

Most real-world repositories already have months of code, scattered `README.md` or PRD files, and maybe outdated wiki notes. Starting from an empty `/agentic-context` would either ignore shipped behavior or treat outdated docs as fact. Brownfield migration guarantees that **shipped code is treated as ground truth** and any conflict between old docs and current code is surfaced clearly under `## Open Questions & Ambiguities`.

## 3. When to Use It {#when-to-use}

- Adopting `agentic-tooling` on an **existing project** with source files already written.
- Bringing an existing team repository into v0.4.0 Team Mode (`atool migrate --team`).
- Auditing what `atool` detects in a repository *before* writing any files (`atool migrate --scan-only`).

## 4. How to Use It Step by Step {#step-by-step}

1. **Preview the repository safely (read-only):**
   ```bash
   atool migrate --scan-only
   ```
2. **Initialize `.agentic/` and snapshot legacy requirements/docs:**
   ```bash
   atool migrate --from README.md --from docs/PRD.md
   ```
   *(Pass `--team` if you want Team Mode enabled right away, `--git-workflow` for opt-in Git rules, or `-y` to accept all auto-detected recommendations without prompts.)*
3. **Run `/agentic-migrate` inside your AI coding agent:**
   The agent reads your actual codebase + scan output and drafts `docs/context/project-context.md` (status: `draft`) plus a baseline `docs/roadmap/roadmap.yaml`.
4. **Resolve doc-vs-code conflicts via `/agentic-grill`:**
   Review every discrepancy flagged under `## Open Questions & Ambiguities` and decide whether code or legacy doc intent wins.
5. **Explicitly approve your baseline artifacts:**
   ```bash
   atool approve project-context
   atool roadmap validate
   atool approve roadmap
   ```
   You are now ready for Day-2 features (`/agentic-feature`) and bug fixes (`/agentic-fix`)!

## 5. Required Inputs {#required-inputs}

- An existing repository directory (Git or non-Git; pass `--no-git` if you do not want `git init`).
- Optional `--from <path>` file paths (repeatable) for any existing `README.md`, PRD, architecture doc, or notes you want preserved verbatim in `docs/context/raw-requirements.md`.
- Optional override flags: `--agent <name>`, `--db` / `--no-db`, `--design` / `--no-design`, `--design-skill <name>`, `--mode individual|team`, `--team`, `--git-workflow`.

## 6. Expected Outputs {#expected-outputs}

- **Zero edits to existing source code or legacy docs** (legacy files stay untouched).
- `.agentic/config.yaml` populated with auto-detected languages, DB paradigm, UI framework, and `commands.{test,lint,typecheck,build}`.
- Verbatim timestamped snapshots appended idempotently to `docs/context/raw-requirements.md` (duplicate runs skip already-snapshotted files cleanly).
- Draft `docs/context/project-context.md` and baseline `docs/roadmap/roadmap.yaml` containing `origin: baseline` items with `[BASELINE]` badges in `ROADMAP.md` and `evidence:` source/test file lists.

## 7. Example Usage {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Scan an existing repo non-destructively and snapshot legacy README.md
atool migrate --from README.md -y
---output---
╭───────────────────────────── atool migrate ─────────────────────────────╮
│ Initialized `.agentic/` for brownfield migration in C:/projects/shop-api│
│ • Languages: Python | Source files: 24 | Test files: 9                  │
│ • Recommended Database: enabled (relational) — sqlalchemy, alembic      │
│ • Recommended Design: not-applicable (no UI framework signals detected) │
│ • Legacy Docs Found: 3 | Legacy AI Configs: 1                           │
│ • Snapshotted into raw-requirements.md: README.md                       │
│                                                                         │
│ Next step: Open your AI coding agent and run /agentic-migrate to draft  │
│ aligned SDD artifacts and a baseline roadmap for review.                │
╰─────────────────────────────────────────────────────────────────────────╯
```

## 8. Common Mistakes {#common-mistakes}

- **Trusting outdated legacy docs over real code:** Never skip verifying what the code actually does; `/agentic-migrate` enforces code-first truth and logs conflicts as open questions.
- **Passing conflicting flags:** Passing both `--no-db` and `--db` (or `--mode individual` and `--team`) fails fast with a validation error.
- **Auto-approving migrated drafts:** Never approve `project-context.md` or `roadmap.yaml` until you have reviewed the baseline items and evidence paths yourself.

## 9. Troubleshooting {#troubleshooting}

| Symptom | Cause | Fix |
|---|---|---|
| `atool migrate` mis-detected DB or UI as enabled/disabled | Your project uses an uncommon framework or keeps frontend in another repo. | Pass `--no-db` / `--db` or `--no-design` / `--design`, or adjust later with `atool config set`. |
| Running `atool migrate --from README.md` a second time says `skipped_duplicates` | Snapshot deduplication prevents duplicate verbatim copies. | Expected safe behavior! Edit or pass a new file path if you want to snapshot another legacy doc. |
| Want automatic conversion of `.cursorrules` into `.agentic/custom/rules/` | `--import-rules` (`P5-S1`) is a planned `PHASE-5` enhancement, not yet shipped in v0.4.0. | Copy desired prose manually into `.agentic/custom/rules/<name>.md` and run `atool sync`. |
