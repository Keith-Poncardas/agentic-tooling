---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T15:20:24Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Feature Specification (Fast-Track): FEAT-013 — Beginner-Friendly Onboarding, Architecture & Configuration Docs (EN + FIL)

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-013` (`kind: feature`, Track: `Fast-Track`, Epic: `BATCH-003` / `ADR-008`)
- **Roadmap Phase:** `DOCS-SITE` (*Official Bilingual Documentation Website (EN / FIL)*)
- **Depends On:** `FEAT-011`, `FEAT-012` (both `IMPLEMENTED`)
- **Project Context Delta:** None.
- **Database Delta:** None.
- **Design System Delta:** None.
- **Affected Files:** 12 Markdown files (`website/src/content/{en,fil}/{introduction,prerequisites,installation,quick-start,core-concepts,configuration}.md`) + Vitest parity/link/search verification.

## 2. Verbatim Raw Request
> Queued pickup of `FEAT-013` from approved `BATCH-003` (*Official Bilingual Documentation Website (EN / FIL)*):
> Author source-verified, beginner-friendly English and natural Filipino documentation for Introduction, Prerequisites, Installation (Windows PowerShell/macOS/Linux), Quick Start end-to-end tutorial, Core Concepts & Architecture, and Configuration.

## 3. Sanitized Scope & Functional Requirements

### In Scope
Author 6 complete, source-verified, beginner-friendly documentation guides in **both English (`en`) and natural Filipino (`fil`)** with 100% identical canonical `{#id}` heading anchors and zero broken internal links:

1. **Introduction (`introduction.md` — EN + FIL):**
   - Plain-language explanation of what `agentic-tooling` (`atool`) is, problems solved, why it was created, main capabilities, and who should use it (beginners, solo developers, and multi-developer teams).
   - How Spec-Driven Development (SDD) differs from traditional ad-hoc prompting, and how `atool` pairs deterministic Python helpers (zero LLM API keys) with AI coding agents.
   - Supported development modes (`Individual Mode` vs `v0.4.0 Team Mode`), supported operating systems (Windows PowerShell, macOS, Linux), Python 3.11+ runtime, 6 compiled agent adapters, and auto-detected project stacks (`pyproject.toml`, `package.json`, `go.mod`, `Cargo.toml`).
   - Clear Mermaid overview diagram of the end-to-end development workflow.
2. **Prerequisites (`prerequisites.md` — EN + FIL):**
   - Detailed beginner breakdown of every real prerequisite verified from `pyproject.toml`, `install.ps1`, `install.sh`, and `docs/installation.md`: Terminal/Shell basics, Python 3.11+, package runner (`uv` recommended, or `pipx`/`pip`), Git (optional except for Git workflow/branching), and a supported AI coding agent (Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, or `AGENTS.md`-compatible agent).
   - For every prerequisite: **What it is**, **Why it is needed**, **How to check if installed**, **How to install (Windows PowerShell + macOS/Linux)**, and **How to verify success** with copyable `terminal` blocks and expected outputs.
3. **Installation Guide (`installation.md` — EN + FIL):**
   - Complete 8-part tutorial: preparing the environment, installing dependencies, obtaining/installing `atool` (Option 1: one-line `install.ps1` / `install.sh`; Option 2: zero-install `uvx`; Option 3: `uv tool` / `pipx`; Option 4: `git clone` + `uv sync` editable install), environment variables (`PATH` & optional `ATOOL_DEVELOPER`), initializing a project (`atool init` greenfield vs `atool migrate` brownfield), verifying installation (`atool --version`, `atool status`), and common installation errors + fixes (including Windows `PATH` in open IDE terminals and Windows Application Control `os error 4551`).
   - Clearly specifies **where** to run every command (home/any terminal vs inside the project folder).
4. **Quick Start Guide (`quick-start.md` — EN + FIL):**
   - End-to-end practical beginner tutorial walking through a realistic sample project (`campus-notes-app`) from scratch: `atool init`, capturing raw requirements via `/agentic-context`, clarifying ambiguities via `/agentic-grill` + `atool approve project-context`, generating or skipping database ERD (`/agentic-db`) and UI design (`/agentic-design`), building the roadmap (`/agentic-roadmap`), executing a full spec cycle (`/agentic-spec` → `/agentic-plan` → `/agentic-implement` → `/agentic-verify` → `atool roadmap complete`), and maintaining project context/memory on Day-2.
5. **Core Concepts & Architecture (`core-concepts.md` — EN + FIL):**
   - Beginner-accessible explanation of every real module in `src/agentic_tooling/` (`cli.py`, `paths.py`, `config.py`, `manifest.py`, `frontmatter.py`, `roadmap.py`, `brief.py`, `migrate.py`, `memory.py`, `git_utils.py`, `git_release.py`, `team*.py`, `adapters/`, `commands/`, `assets/`), directory ownership map (`.agentic/core/` vs `.agentic/custom/` vs `.agentic/manifest.json` vs `.agentic/memory/` vs `docs/` vs `specs/`), YAML frontmatter + SHA-256 drift detection, Hard Ambiguity Gate, exit code contract (`0`/`1`/`2`), managed `<!-- ATOOL:BEGIN/END -->` marker blocks, and a themed Mermaid architecture diagram.
6. **Configuration (`configuration.md` — EN + FIL):**
   - Full annotated `.agentic/config.yaml` schema verified against `src/agentic_tooling/config.py`, explaining every section (`project`, `agents.enabled`, `workflow.mode`, `workflow.database`, `workflow.design`, `workflow.roadmap`, `workflow.team`, `workflow.git`, `commands`), `atool config show|get|set`, stack auto-detection table, and safe non-destructive migration via `atool upgrade`.

### Out of Scope
- Feature-by-feature guides & v0.4.0 Individual/Team Mode deep-dive (`FEAT-014`).
- Exhaustive CLI/Skills reference, Troubleshooting, FAQ, Changelog (`FEAT-015`).
- Vercel deployment config & guide (`FEAT-016`).

### Requirements (Functional, Data & UI)
1. Zero invented commands, flags, requirements, or config keys — every technical claim verified directly against `src/agentic_tooling/`, `pyproject.toml`, `install.ps1`, and `install.sh`.
2. Natural, beginner-friendly Filipino (keeping technical terms like CLI, Git, Repository, Configuration, Dependencies, Roadmap, Branch in English where clearer) with equal depth and completeness to English.
3. 100% EN ↔ FIL heading-ID parity and zero broken internal links verified automatically by `contentValidator.ts` (`npm test`), plus clean `npm run typecheck`, `npm run build`, and `atool verify`.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Author complete EN + FIL `introduction.md` and `prerequisites.md` with matching `{#id}` anchors, Windows/macOS/Linux `terminal` blocks + expected outputs, callouts, and workflow Mermaid diagram.
- [x] Task 2 — Author complete EN + FIL `installation.md` and `quick-start.md` (with the `campus-notes-app` end-to-end tutorial across all 6 SDD phases and explicit "where to run this command" instructions).
- [x] Task 3 — Author complete EN + FIL `core-concepts.md` and `configuration.md` verified against `src/agentic_tooling/config.py` and `docs/architecture/overview.md`, with architecture Mermaid diagram and complete config reference table.
- [x] Task 4 — Verify EN ↔ FIL parity, zero broken links, search ranking for new onboarding/config terms, TypeScript typecheck, production Vite build, and `atool verify`.

## 5. Acceptance Criteria
- [ ] Introduction, Prerequisites, Installation, Quick Start, Core Concepts & Architecture, and Configuration are complete and equally detailed in both EN and natural FIL.
- [ ] All commands, paths, prerequisites, config keys, and expected outputs match `src/agentic_tooling/` ground truth with explicit Windows PowerShell + macOS/Linux instructions.
- [ ] Practical end-to-end tutorial and themed workflow/architecture diagrams guide beginners from zero to completed spec, and all automated checks (`npm run typecheck`, `npm test` including parity & link validation, `npm run build`, and `atool verify`) pass.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
