---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-17T13:02:58Z'
upstream_hashes:
  project_context: a5d952ff3d953ce8627f0f7d9fb7ce658b86c4e8e0056babf73b70d3ba824d0e
---

# Feature Specification (Fast-Track): FEAT-021 — Multi-Developer E2E Verification, README Operating Guide & Bilingual Docs Sync

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-021` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-004` approved v2)
- **Roadmap Phase:** `TEAM-GOVERNANCE` (*Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap*)
- **Depends On:** `FEAT-017` (`IMPLEMENTED`), `FEAT-018` (`IMPLEMENTED`), `FEAT-019` (`IMPLEMENTED`), `FEAT-020` (`IMPLEMENTED`)
- **Project Context Delta:** Already applied and approved in `docs/context/project-context.md` (v5, hash `a5d952ff`) and ADR-009 in `.agentic/memory/decisions.md`.
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`). Website edits preserve existing React + Vite + Tailwind CSS v4 visual tokens, canonical `{#id}` headings, and 100% EN↔FIL structural parity.
- **Affected Existing Code & Docs:**
  - `tests/test_team_governance_e2e.py` (**new** comprehensive multi-developer E2E test suite simulating `1 Lead + 2 Developers` end-to-end across `FEAT-017`–`FEAT-020` + Individual Mode zero-regression)
  - `README.md` (upgrade version badge/summary to `v0.5.0`, update Built-In Slash Skills from 14 → 15 adding `/agentic-assign-team`, upgrade Team Mode section & cheat sheet for presets, `/agentic-assign-team`, role authorization, and Team-Oriented Roadmaps)
  - `docs/{cli-and-skills-reference,configuration,workflow-guide,troubleshooting}.md` (sync `v0.5.0` CLI commands, presets/governance config keys, `/agentic-assign-team`, authorization troubleshooting, and collaborative team roadmap workflow)
  - `website/src/content/{en,fil}/{skills-reference,commands-and-usage,team-development,configuration,changelog,faq,troubleshooting}.md` (complete `v0.5.0` EN + FIL sync across all `FEAT-017`–`FEAT-020` capabilities with 100% EN↔FIL heading-ID parity and zero broken internal links)
  - `website/src/__tests__/contentAndSearch.test.tsx` (update built-in skills assertion from 14 → 15 adding `skill-assign-team` and verify new `v0.5.0` Team Governance headings across EN + FIL)

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-004`, approved v2):
> "## 5. Overall Objective
>
> The main objective is to transform our existing tool from a single-developer agentic workflow into a structured, team-based agentic development system.
>
> I want the tool to enforce actual development responsibilities and permissions, not just document who is responsible for what.
>
> The AI agents must understand:
> - Who has authority over the project.
> - Who is allowed to make development decisions.
> - Which features belong to each developer.
> - What each team member is authorized to implement.
> - Which actions are restricted based on their assigned roles.
>
> **The Lead Developer should act as the primary authority for feature distribution and development coordination, while Developers should operate within their assigned responsibilities.**
>
> The system should make collaborative AI-assisted development more organized, predictable, and resistant to conflicts, especially when multiple developers and AI agents are working on the same codebase."
>
> Resolved Decision #8 (`BATCH-004` v2):
> "Full Documentation & Bilingual Website Sync Included: `BATCH-004` includes updating `README.md`, `docs/`, and the official bilingual documentation website (`website/src/content/en/` and `website/src/content/fil/`, verified with `npm run typecheck`, `npm run build`, and `npm test` EN/FIL parity + broken-link checks) in Spec #5 so all user-facing docs match the upgraded Team-Based Agentic Workflow."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Multi-Developer End-to-End Verification Suite (`tests/test_team_governance_e2e.py`):**
   - **Scenario 1 — Complete `1 Lead + 2 Developers` Team Lifecycle (`lite` → `standard` → `strict`):**
     - Initialize a Team Mode repo (`atool init --mode team`), customize `docs/team/guidelines.md`, sync all 6 adapters (`antigravity`, `claude`, `cursor`, `copilot`, `gemini`, `generic`), and confirm compiled `team-workflow` rules + `/agentic-assign-team` + upgraded `/agentic-roadmap` exist with Unix LF line endings.
     - Bootstrap Lead (`keith`) via `atool team member add` (auto-derived ID from email), add Developers (`john`, `maria`) with unique emails and `responsibilities`, verify `atool team validate-roster --json` passes, and confirm post-bootstrap roster edits by a Developer fail closed (`exit 1`).
     - Author a collaborative roadmap via Lead (`P1-S1` Lead foundation, `P1-S2` John high-priority feature, `P1-S3` Maria dependent feature, `P1-S4` unassigned backlog) with priorities, coordination, and conflict risks; verify `atool roadmap render` generates Lead vs. per-Developer tables, unassigned backlog, and conflict risks.
     - Verify **Fail-Closed Identity & Non-Bypassable Unauthorized Blocks** across the full workflow:
       - Unresolved identity fails closed (`exit 1`) on mutations (`roadmap add`, `roadmap start`, `approve`, `team assign`, `team preset`).
       - Developer `john` is deterministically blocked (even with `--force`!) from creating new features (`roadmap add --kind feature`), creating bug fixes by default (`roadmap add --kind fix`), claiming unassigned `P1-S4`, starting/blocking/completing `maria`'s `P1-S3` or `keith`'s `P1-S1`, approving `roadmap` or `spec`, or changing team presets/roster.
       - Developer `john` IS authorized on his own assigned `P1-S2` (`atool team authorize spec.implement --spec P1-S2`, `atool check --phase implement --spec P1-S2`, `atool roadmap start P1-S2`, `atool roadmap complete P1-S2` when `lead_only_completion: false`), and blocked from completing when switched to `strict` (`lead_only_completion: true`).
     - Verify **Role-Filtered Actionable Views:** `atool roadmap next`, `atool team my-work`, and `atool brief --json` show `john` strictly his assigned `P1-S2`, show `maria` zero actionable tasks while `P1-S3` waits on `P1-S1` (until `P1-S1` completes or shared contract is approved), and show `keith` full team distribution + unassigned `P1-S4`.
     - Verify **Lead Reassignment & Contract-First Parallel Unlock:** Lead completes `P1-S1`, assigns `P1-S4` to `maria` (syncing `roadmap.yaml` + `docs/team/features/P1-S4.yaml`), and both `john` and `maria` execute distinct assigned specs concurrently without collision.
   - **Scenario 2 — Opt-In Bug Draft Triage (`allow_dev_bug_draft: true`) & Git Identity Matching:**
     - Verify `git config user.email` resolves Lead vs. Developer identity automatically without `ATOOL_DEVELOPER`.
     - Verify when `allow_dev_bug_draft: true`, a Developer can register a draft `FIX-NNN` without `--start` for Lead triage, is blocked from passing `--start`, and can execute it once the Lead assigns ownership.
   - **Scenario 3 — Individual Mode Zero-Overhead Regression & Clean Mode Switch:**
     - Verify Individual Mode repo (`workflow.mode: individual`) runs full `init` → `roadmap` → `start` → `approve` → `complete` with zero `docs/team/` artifacts, zero `team-workflow` rules, zero team headings in `ROADMAP.md`, and zero identity prompts.
     - Verify switching a Team Mode repo back to `individual` (`atool team mode individual` as Lead) preserves `docs/team/` files on disk while pruning dynamic `team-workflow` adapter rules and returning `ROADMAP.md` to clean solo rendering.

2. **Root `README.md` & Repo `docs/` Operating Guide Sync:**
   - Update `README.md`:
     - Update version badge/references to `v0.5.0` (note: do not change `pyproject.toml` version manually unless part of a release; keep docs accurate to shipped `v0.5.0` capabilities on `develop`).
     - Update Built-In Slash Skills table from 14 → **15 built-in skills**, adding `/agentic-assign-team` and updating `/agentic-roadmap` and `/agentic-team` descriptions.
     - Upgrade the Team Mode section (`Individual vs. Team Mode (v0.5.0)`): document progressive presets (`lite` default / `standard` / `strict`), `/agentic-assign-team`, enforced Lead Developer vs. Developer feature authorization (codebase access ≠ feature authorization), Team-Oriented Roadmaps, and updated `atool team` + `atool roadmap` cheat sheet commands (`preset`, `member update`, `validate-roster`, `authorize`, `roadmap next --dev`, `roadmap add --owner/--priority/--coordination/--conflict-risk`).
   - Update repo Markdown references in `docs/cli-and-skills-reference.md`, `docs/configuration.md`, `docs/workflow-guide.md`, and `docs/troubleshooting.md` so they match `src/agentic_tooling/` 100%.

3. **Official Bilingual Documentation Website Sync (`website/src/content/{en,fil}/` + Tests):**
   - Synchronize **both English (`en/`) and natural Filipino (`fil/`)** with 100% identical canonical `{#id}` headings and zero broken internal links across:
     - `skills-reference.md`: Update 14 → **15 built-in slash skills**; add full `{#skill-assign-team}` section for `/agentic-assign-team`; update `{#skill-roadmap}`, `{#skill-feature}`, `{#skill-fix}`, `{#skill-spec}`, `{#skill-plan}`, `{#skill-implement}`, `{#skill-verify}`, and `{#skill-team}` for Team Mode authorization gates and collaborative roadmap planning.
     - `commands-and-usage.md`: Add full source-verified reference for `atool team member update`, `atool team validate-roster`, `atool team authorize`, `atool roadmap next --dev`, and `atool roadmap add --owner|--priority|--coordination|--parallelizable|--coordination-notes|--conflict-risk` (keeping existing `atool team preset` docs accurate).
     - `team-development.md`: Expand with dedicated canonical sections for `/agentic-assign-team` interactive onboarding, Lead Developer vs. Developer authorization matrix (codebase access vs. feature authorization, fail-closed identity, non-bypassable blocks), and Team-Oriented Roadmaps (collaborative metadata, Lead vs. per-Developer `ROADMAP.md`, role-filtered `next`/`my-work`/`brief`), updating `{#implemented-vs-planned}` so `v0.5.0` shipped capabilities are accurately marked implemented.
     - `configuration.md`: Confirm all `workflow.team.*` governance toggles (`preset`, `require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`, `require_architecture_map`, `require_integration_gate`) and `docs/team/guidelines.md` are completely and accurately documented in EN + FIL.
     - `changelog.md`: Complete the `v0.5.0` entry in EN + FIL summarizing all shipped `BATCH-004` capabilities (`FEAT-017`–`FEAT-021`).
     - `faq.md` & `troubleshooting.md`: Add practical Team Governance Q&A and troubleshooting entries (e.g., unauthorized developer block, unresolved identity fail-closed, missing Lead Developer, unknown roadmap owner, `allow_dev_bug_draft` / `lead_only_completion` behavior) in EN + FIL.
   - Update `website/src/__tests__/contentAndSearch.test.tsx` to assert all **15 built-in skills** (adding `skill-assign-team`) and the new `v0.5.0` Team Governance sections across EN + FIL.

4. **End-to-End Quality & Packaging Verification:**
   - Run `atool verify FEAT-021 --json` (`uv run pytest` including `tests/test_team_governance_e2e.py` and `tests/test_packaging_hygiene.py`, plus `uv run ruff check src tests`).
   - Run full website verification inside `website/`: `npm run typecheck`, `npm test` (100% EN↔FIL parity, heading-ID parity, zero broken links, search & shell smoke tests), and `npm run build`.

### Out of Scope
- Modifying Python runtime CLI behavior or introducing new CLI commands (already completed and verified in `FEAT-017`–`FEAT-020`).
- Running `atool git release`, tagging `v0.5.0`, pushing to remote, or deploying `website/` to Vercel (user-initiated release workflow via `/agentic-git`).

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Create `tests/test_team_governance_e2e.py` simulating 1 Lead + 2 Developers across presets (`lite`/`standard`/`strict`), `/agentic-assign-team` roster validation & bootstrap gating, fail-closed identity (`git config user.email` + `ATOOL_DEVELOPER`), non-bypassable unauthorized-action blocking across features/specs/fixes, collaborative team roadmap rendering & role-filtered views, `allow_dev_bug_draft`, and Individual Mode zero-overhead regression.
- [x] Task 2 — Update root `README.md` and `docs/{cli-and-skills-reference,configuration,workflow-guide,troubleshooting}.md` to accurately document `v0.5.0` presets, all 15 built-in skills (including `/agentic-assign-team`), role-based authorization, and Team-Oriented Roadmaps.
- [x] Task 3 — Synchronize bilingual website documentation (`website/src/content/{en,fil}/{skills-reference,commands-and-usage,team-development,configuration,changelog,faq,troubleshooting}.md`) and update `website/src/__tests__/contentAndSearch.test.tsx` to verify all 15 skills, 100% EN↔FIL heading parity, and zero broken links.
- [x] Task 4 — Run full cross-stack verification: `atool verify FEAT-021 --json` (`uv run pytest` including `tests/test_packaging_hygiene.py` + `uv run ruff check src tests`) and in `website/`: `npm run typecheck`, `npm test`, and `npm run build`.

## 5. Acceptance Criteria
- [ ] End-to-end `pytest` suite (`tests/test_team_governance_e2e.py`) verifies multi-developer (`1 Lead + 2 Developers`) presets, roster validation & bootstrap gating, fail-closed identity, non-bypassable role/ownership authorization enforcement, collaborative team roadmap generation & role-filtered views, and Individual Mode zero-regression.
- [ ] Root `README.md`, `docs/*.md`, and bilingual `website/src/content/{en,fil}/*.md` accurately document `v0.5.0` Team Workflow presets, `/agentic-assign-team` (15th built-in skill), Lead vs. Developer feature authorization, new CLI subcommands/flags, and Team-Oriented Roadmaps with 100% EN↔FIL parity and zero broken internal links.
- [ ] Full verification passes cleanly with zero regressions: `uv run pytest` (including `tests/test_packaging_hygiene.py`), `uv run ruff check src tests`, and inside `website/`: `npm run typecheck`, `npm test`, and `npm run build`.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
