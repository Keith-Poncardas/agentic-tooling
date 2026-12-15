---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T16:00:11Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Feature Specification (Fast-Track): FEAT-015 — Complete CLI & Skills Reference, Troubleshooting, FAQ & Changelog (EN + FIL)

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-015` (`kind: feature`, Track: `Fast-Track`, Epic: `BATCH-003` / `ADR-008`)
- **Roadmap Phase:** `DOCS-SITE` (*Official Bilingual Documentation Website (EN / FIL)*)
- **Depends On:** `FEAT-011`, `FEAT-012`, `FEAT-013` (all `IMPLEMENTED`; `FEAT-014` also `IMPLEMENTED`)
- **Project Context Delta:** None.
- **Database Delta:** None.
- **Design System Delta:** None.
- **Affected Files:** 10 Markdown files (`website/src/content/{en,fil}/{commands-and-usage,skills-reference,troubleshooting,faq,changelog}.md`) + automated coverage/parity assertions in `website/src/__tests__/contentAndSearch.test.tsx`.

## 2. Verbatim Raw Request
> Queued pickup of `FEAT-015` from approved `BATCH-003` (*Official Bilingual Documentation Website (EN / FIL)*):
> Audit all 12 CLI command modules and 14 bundled skills to author exhaustive EN and FIL Commands & CLI Reference, Slash Skills Reference, Troubleshooting Guide, Beginner FAQ, and Changelog (v0.1.0–v0.4.0).

## 3. Sanitized Scope & Functional Requirements

### In Scope
Author 5 comprehensive, source-verified, beginner-friendly reference & support pages in **both English (`en`) and natural Filipino (`fil`)** (10 Markdown files total) with 100% `{#id}` heading parity and zero broken internal links:

1. **Commands & CLI Reference (`commands-and-usage.md` — EN + FIL):**
   - Audited directly against `src/agentic_tooling/cli.py` and all 12 command modules in `src/agentic_tooling/commands/*.py`:
     - Global flag (`atool --version` / `-V`) and standard exit codes (`0` OK, `1` Error, `2` Warning / Unapproved Gate / Drift).
     - Grouped logically by purpose:
       1. **Project Setup & Synchronization:** `atool init`, `atool migrate`, `atool sync`, `atool upgrade`, `atool config show|get|set`.
       2. **Context, Gates & Verification:** `atool status`, `atool brief`, `atool check`, `atool approve`, `atool verify`.
       3. **Roadmap Lifecycle:** `atool roadmap validate|render|next|start|block|supersede|complete|add|sync-hashes`.
       4. **Team Mode (v0.4.0):** `atool team status|init|mode|whoami|member add|member list|member remove|contract new|contract list|assign|unassign|validate|deps|check|board|my-work|integrate`.
       5. **Custom Skills & Project Memory:** `atool skill new|import|list`, `atool memory add|list`.
       6. **Optional Git Workflow & Releases:** `atool git status|preflight|init-branches|start|commit|version|merge|release|push|deploy-prep`.
     - For every command group/command: syntax, description, required & optional arguments/options, expected behavior, realistic example command, expected output, and common errors (zero invented flags or parameters).
2. **Slash Skills Reference (`skills-reference.md` — EN + FIL):**
   - Audited directly against all 14 bundled skills in `src/agentic_tooling/assets/core/skills/*/SKILL.md`:
     - `/agentic-migrate`, `/agentic-context`, `/agentic-grill`, `/agentic-db`, `/agentic-design`, `/agentic-roadmap`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`, `/agentic-feature`, `/agentic-fix`, `/agentic-git`, `/agentic-team`.
   - Documents each skill's phase/layer, purpose, hard boundaries (e.g., zero coding during `/agentic-feature` & `/agentic-fix`; never auto-approving), exact startup gates, expected inputs/outputs, and IDE invocation notes across all 6 adapters.
3. **Troubleshooting Guide (`troubleshooting.md` — EN + FIL):**
   - Covers every problem area requested in the prompt plus real issues logged in `docs/troubleshooting.md` and `.agentic/memory/lessons-learned.md`:
     - Installation failures (`uv`/`pip`, PowerShell execution policy, Windows Application Control `os error 4551`), missing dependencies, `atool` command not recognized (fresh terminal PATH refresh), environment configuration errors, initialization & project structure errors, AI agent integration issues (Antigravity `.agents/workflows/*.md`, IDE reload, `agents.enabled`), specification generation & ambiguity gate failures, missing/drifted project context (`exit_code: 2`), feature dependency conflicts, Team Mode assignment/boundary/shared-resource issues, Git & merge conflicts (local-only remote errors, dirty tree, `--confirm-prod`), and integration gate failures (`integration.md` / `atool team integrate`).
   - Every entry explicitly provides: **Symptoms**, **Possible Causes**, **Step-by-Step Solutions**, and **Verification Steps**.
4. **Beginner FAQ (`faq.md` — EN + FIL):**
   - Practical, jargon-free answers to common first-time questions: Do I need to know coding/Git/CLI first? Does `atool` call an LLM or cost API tokens? Which AI editors work? Can I use it on an existing project? Individual Mode vs Team Mode? Will `atool upgrade` overwrite my edits? Can I disable Database or Design phases? Does `atool git release` auto-deploy? Can I switch languages or add custom skills?
5. **Changelog & Version History (`changelog.md` — EN + FIL):**
   - Strictly grounded in root `CHANGELOG.md` and repository roadmap history: **`v0.4.0`**, **`v0.3.0`**, **`v0.2.0`**, and **`v0.1.0`**.
   - Clearly documents what was added, changed, and improved in each release, plus **upgrade instructions & backward-compatibility notes** for existing users (`atool upgrade` / `atool sync --upgrade` migrates `.agentic/config.yaml` non-destructively while keeping `workflow.mode: individual` default).

### Out of Scope
- Vercel production config (`website/vercel.json`), Deployment to Vercel guide, root `README.md` link, and Python wheel cleanliness check (`FEAT-016`).

### Requirements (Functional, Data & UI)
1. Every CLI command, subcommand, flag, default, and exit code matches `src/agentic_tooling/commands/*.py` with zero invented parameters.
2. All 14 bundled slash skills and all 4 shipped versions (`v0.1.0`–`v0.4.0`) are accurately documented in both English and natural Filipino.
3. 100% EN ↔ FIL heading-ID parity, zero broken internal links, `npm run typecheck`, `npm test`, `npm run build`, and `atool verify` all pass.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Audit remaining CLI modules (`init_cmd.py`, `config_cmd.py`, `verify_cmd.py`) and all 14 `SKILL.md` files + `docs/troubleshooting.md` + `.agentic/memory/lessons-learned.md`.
- [x] Task 2 — Author EN + FIL `commands-and-usage.md` and `skills-reference.md` covering every shipped command, subcommand, flag, exit code, and all 14 skills.
- [x] Task 3 — Author EN + FIL `troubleshooting.md`, `faq.md`, and `changelog.md` (`v0.1.0`–`v0.4.0` + upgrade guide).
- [x] Task 4 — Add automated `FEAT-015` coverage tests in `contentAndSearch.test.tsx` and verify `npm run typecheck`, `npm test`, `npm run build`, and `atool verify`.

## 5. Acceptance Criteria
- [ ] Every `atool` command, subcommand, argument, option, exit code, example, and expected output is verified against `src/agentic_tooling/commands/*.py`.
- [ ] All 14 built-in slash skills and extensive Troubleshooting (Symptoms, Causes, Step-by-Step Solutions, Verification Steps — including Windows quirks, Team Mode, Git, and integration issues) plus beginner FAQ are complete in EN + FIL.
- [ ] Changelog accurately documents `v0.1.0` through `v0.4.0` with upgrade guidance grounded in `CHANGELOG.md`, and all automated checks (`npm run typecheck`, `npm test`, `npm run build`, `atool verify`) pass.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
