---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T15:44:20Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Feature Specification (Fast-Track): FEAT-014 — Feature-by-Feature Guides & v0.4.0 Individual vs Team Mode Deep-Dive (EN + FIL)

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-014` (`kind: feature`, Track: `Fast-Track`, Epic: `BATCH-003` / `ADR-008`)
- **Roadmap Phase:** `DOCS-SITE` (*Official Bilingual Documentation Website (EN / FIL)*)
- **Depends On:** `FEAT-011`, `FEAT-012`, `FEAT-013` (all `IMPLEMENTED`)
- **Project Context Delta:** None.
- **Database Delta:** None.
- **Design System Delta:** None.
- **Affected Files:** 20 Markdown files (`website/src/content/{en,fil}/{development-workflows,individual-development,team-development}.md` and `website/src/content/{en,fil}/features/{day1-sdd,brownfield-migration,day2-features-fixes,multi-agent-sync,database-and-design,custom-skills-memory,git-workflow}.md`) + automated parity/link/search/build verification.

## 2. Verbatim Raw Request
> Queued pickup of `FEAT-014` from approved `BATCH-003` (*Official Bilingual Documentation Website (EN / FIL)*):
> Author 9-part EN and FIL feature documentation for every shipped capability plus comprehensive v0.4.0 Individual Mode and Team Mode guides featuring the 3-developer Auth/User Management/Dashboard walkthrough, shared-resource conflict handling, and implemented-vs-planned matrix.

## 3. Sanitized Scope & Functional Requirements

### In Scope
Author 10 complete, source-verified, beginner-friendly guides in **both English (`en`) and natural Filipino (`fil`)** (20 Markdown files total) with 100% `{#id}` heading parity and zero broken internal links:

1. **Development Workflows Overview (`development-workflows.md` — EN + FIL):**
   - Decision guide comparing Day-1 Greenfield SDD, Brownfield Migration, Day-2 Features/Fixes/Batches, Optional Git Workflow, and Individual vs Team Mode, with a clear Mermaid decision flowchart.
2. **Individual Development Mode (`individual-development.md` — EN + FIL):**
   - Solo developer setup (`workflow.mode: individual`, default zero `docs/team/` overhead), sequential single-spec focus with `FIX-*` hotfix bypass, optional `--allow-parallel`, and non-destructive upgrade path to Team Mode later.
3. **v0.4.0 Team Development Mode Deep-Dive (`team-development.md` — EN + FIL):**
   - Verified directly against `src/agentic_tooling/{team,team_boundaries,team_guards,team_board}.py` and `commands/team_cmd.py`:
     - Choosing Individual vs Team Mode, enabling Team Mode (`--mode team`/`--team`, `atool team mode team`, `atool team init`).
     - Team roster & roles (`lead`, `developer`, `shared-owner`, optional `team` squad) and identity resolution (`--dev` → `ATOOL_DEVELOPER` → `git config user.email`).
     - Architectural feature boundaries (`docs/team/architecture-map.yaml`), isolated per-spec assignments (`docs/team/features/<spec-id>.yaml`), shared primitives & `foundation_spec`, DB schema & migration ownership, versioned cross-feature contracts (`docs/team/contracts/<id>.md` + SHA-256 drift locks).
     - Dependency analysis (`atool team deps`), contract-first parallel execution, configurable boundary guards (`atool team check` with `strict | warn | off`), centralized board (`docs/team/BOARD.md`, `atool team board`), personal developer view (`atool team my-work`), and 6-state integration lifecycle (`PLANNED`, `IN PROGRESS`, `IMPLEMENTED`, `PENDING INTEGRATION`, `INTEGRATION COMPLETED`, `BLOCKED` + `specs/<id>/integration.md` via `atool team integrate`).
   - **Realistic 3-Developer Walkthrough:**
     - **Developer A (`alice`):** Authentication (`FEAT-AUTH`)
     - **Developer B (`bob`):** User Management (`FEAT-USERS`, depends on `FEAT-AUTH` + consumes `auth-session-v1`)
     - **Developer C (`carol`):** Dashboard (`FEAT-DASHBOARD`, consumes `auth-session-v1` & `user-profile-v1`)
     - Concrete commands, how Developer B works independently without breaking Developer A's authentication code, and exact step-by-step handling when two features need to modify the same shared resource (read-only consumer block → `shared-owner` / `foundation_spec` / contract update flow).
   - **Explicit Implemented-in-v0.4.0 vs Recommended Workflows vs Planned Roadmap Capabilities Matrix** (never presenting planned items like `PHASE-5` or cloud/real-time dashboards as already implemented).
4. **7 Dedicated Feature-by-Feature Guides (EN + FIL — every page follows the complete 9-part structure: 1. What it does, 2. Why it exists, 3. When to use it, 4. Step-by-step usage, 5. Required inputs, 6. Expected outputs, 7. Example usage, 8. Common mistakes, 9. Troubleshooting):**
   - `features/day1-sdd.md` — Day-1 6-Phase Spec-Driven Development
   - `features/brownfield-migration.md` — Brownfield Project Migration (`atool migrate` & `/agentic-migrate`)
   - `features/day2-features-fixes.md` — Day-2 Features, Bug Fixes & `BATCH-NNN` Triage (`atool brief`, `/agentic-feature`, `/agentic-fix`, `/agentic-grill`)
   - `features/multi-agent-sync.md` — Multi-Agent Adapter Sync (`atool sync`, `atool upgrade`, 6 adapters, marker blocks, dynamic rules)
   - `features/database-and-design.md` — Phase 4a Database & Phase 4b Pluggable Design Workflows (`/agentic-db`, `/agentic-design`, `--design-skill`, `docs/design/references/`)
   - `features/custom-skills-memory.md` — Custom Skills & Project Memory (`atool skill`, `atool memory`, `.agentic/custom/`, `.agentic/memory/`)
   - `features/git-workflow.md` — Optional Git Workflow & Release Management (`atool git`, `/agentic-git`, `gitflow`/`github-flow`, Conventional Commits, SemVer, conflict-safe merges, opt-in deploy prep)

### Out of Scope
- Exhaustive Commands & CLI Reference, Slash Skills Reference, Troubleshooting hub, FAQ, and Changelog (`FEAT-015`).
- Vercel production config & deployment guide (`FEAT-016`).

### Requirements (Functional, Data & UI)
1. Every command, flag, file path, status name, and guard behavior matches `src/agentic_tooling/` ground truth with zero invented behavior.
2. Every feature guide contains all 9 structured subsections in both English and natural Filipino with matching `{#id}` headings.
3. 100% EN ↔ FIL heading-ID parity, zero broken internal links, `npm run typecheck`, `npm test`, `npm run build`, and `atool verify` all pass.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Author EN + FIL `development-workflows.md`, `individual-development.md`, and the comprehensive v0.4.0 `team-development.md` (including Mermaid diagrams, 3-developer walkthrough, shared-resource conflict walkthrough, and implemented-vs-planned matrix).
- [x] Task 2 — Author EN + FIL 9-part feature guides for `features/day1-sdd.md`, `features/brownfield-migration.md`, `features/day2-features-fixes.md`, and `features/multi-agent-sync.md`.
- [x] Task 3 — Author EN + FIL 9-part feature guides for `features/database-and-design.md`, `features/custom-skills-memory.md`, and `features/git-workflow.md`.
- [x] Task 4 — Verify 100% EN ↔ FIL parity, zero broken internal links, search indexing for Team Mode & feature terms, `npm run typecheck`, `npm test`, `npm run build`, and `atool verify`.

## 5. Acceptance Criteria
- [ ] Every shipped feature (Day-1 SDD, Brownfield Migrate, Day-2 Feature/Fix/Batch, Multi-Agent Sync, DB & Design Skills, Custom Skills & Memory, Git Workflow) has a complete 9-part EN + FIL page.
- [ ] Individual Mode and v0.4.0 Team Mode docs include the realistic 3-developer walkthrough (Auth, User Management, Dashboard), contract-first parallelism, shared-resource governance, and 6-state integration gate.
- [ ] Explicitly distinguishes v0.4.0 implemented capabilities from recommended workflows and planned roadmap items, and all automated checks (`npm run typecheck`, `npm test`, `npm run build`, `atool verify`) pass.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
