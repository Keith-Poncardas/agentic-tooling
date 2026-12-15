---
artifact: fix
status: approved
version: 2
updated_at: '2026-12-15T16:26:42Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Bug Fix: FIX-002 — Redesign README.md into a Polished Executive Docs Summary & Hub

## 1. Traceability & Context Links
- **Fix ID:** `FIX-002`
- **Related Spec / Feature:** `FEAT-016` (`DOCS-SITE`), `FIX-001` (`README.md` Git Workflow guide), `TEAM-MODE` (`v0.4.0`)
- **Affected Invariants:** `docs/context/project-context.md` (v4, `approved`), `tests/test_packaging_hygiene.py::test_readme_links_official_docs_website`, zero-auto-deploy & source-verified accuracy (no invented commands, flags, or fake live URLs).

## 2. Verbatim Raw Bug Report
> I update at ayusin mo yung @[c:\Users\keith\OneDrive\Documents\GitHub\agentic-tooling\README.md] gandahan mo ung docs dyan, para dyan na yung pinaka summarize ng docs or kung ano ung sa tingin mong magandang update para dyan sa readme, kasi mukang generic eh

## 3. Symptom & Reproduction
- **Observed Behavior:**
  1. `README.md` opens abruptly with plain Markdown text and two massive Mermaid flowcharts (lines 1–57) before showing badges, brand identity, value proposition, installation, or quick navigation—making the repository landing page feel generic and overwhelming for first-time visitors.
  2. The document grew organically to 399 lines with deep inline Git Workflow and Team Mode operating manuals jammed inside `## Quick Start` (sections 5 and 6), turning the root README into a dense wall of text instead of a sharp executive summary.
  3. The brand-new **Official Bilingual Documentation Website (`website/`, 44 EN + FIL pages)** is buried at line 365 near the very bottom instead of being highlighted as the flagship documentation hub.
- **Expected Behavior:**
  - `README.md` should present a polished, modern flagship GitHub landing page that acts as the **executive summary & front door** to the full documentation:
    - Centered hero header featuring the custom `atool` logo (`website/public/favicon.svg`), punchy tagline, Shields.io status badges (`v0.4.0`, `Python 3.11+`, `6 AI Agents`, `Docs: EN & FIL`, `License: MIT`), and a one-line Quick Jump navigation bar.
    - Clean **"Why `agentic-tooling`?"** comparison table (Ad-hoc Vibe Coding vs. `atool` SDD) + scannable capability matrix.
    - **60-Second Install & Quick Start** near the top (Windows PowerShell, macOS/Linux, `uvx` zero-install, plus Greenfield vs. Brownfield vs. Team Mode one-liners).
    - **Executive Visual Overview** of all 3 core workflows: **Day-1 6-Phase SDD**, **Day-2 Sanitize → Grill → Gate Loop**, and **v0.4.0 Individual vs. Team Mode** (with a concise side-by-side comparison table and clean Mermaid lifecycle diagram).
    - **Supported AI Agents** table (all 6 adapters) + **Project Architecture at a Glance** directory tree.
    - **Progressive Disclosure (`<details>` collapsible blocks)** for full cheat sheets (All 14 Slash Skills, Complete `atool` CLI Reference, Optional Git Workflow Cheat Sheet, Optional Team Mode Cheat Sheet) so visitors get zero-clutter scanning while power users still have every command one click away.
    - Prominent **Official Bilingual Documentation Website (English & Filipino)** showcase linking directly to `website/`, `website/vercel.json`, `website/src/content/en/deployment.md`, `website/src/content/fil/deployment.md`, and every major guide category, plus clean Repository Markdown Guides & Contributing footer.
- **Reproduction Steps:**
  1. Open `README.md` on GitHub or in an editor.
  2. Observe the lack of visual hero hierarchy, oversized inline diagrams before installation, buried docs website link, and 399 lines of uncollapsed reference tables.

## 4. Root Cause Analysis
- **Location:** `README.md` (lines 1–399)
- **Why It Happens:** Each major release (`v0.1.0` → `v0.2.0` → `v0.3.0` → `v0.4.0` → `DOCS-SITE`) appended new reference sections directly onto the existing `README.md` without re-architecting the top-to-bottom reader journey or using GitHub Markdown visual hierarchy (hero branding, badges, comparison tables, alerts, and `<details>` progressive disclosure).

## 5. Surgical Fix Plan & Scope Boundaries
### In Scope (Files & Changes)
- `README.md`: Redesign and polish from top to bottom as the authoritative **executive summary & documentation hub** for `agentic-tooling` (`atool` v0.4.0):
  1. **Hero Header (`<div align="center">`):** Embed `website/public/favicon.svg`, title, concise value prop, Shields.io badges (`v0.4.0`, `Python 3.11+`, `License: MIT`, `AI Agents: 6`, `Docs: EN / FIL`), and Quick Navigation links.
  2. **Why `atool`? & Core Highlights:** Crisp problem-vs-solution table + GitHub Alert (`> [!TIP]`) highlighting the **Official Bilingual Documentation Website (English & Filipino)** right near the top.
  3. **Install in 30 Seconds:** Clean Windows PowerShell, macOS/Linux, `uvx`, and `uv tool` install + `atool --version` verification.
  4. **Quick Start by Scenario:** Side-by-side quick starts for **New Project (Greenfield)**, **Existing Repo (Brownfield `atool migrate`)**, and **Upgrading Existing `atool` Repos (`atool upgrade`)**.
  5. **How `atool` Works (Executive Workflow Summary):** Crisp Day-1 6-Phase Mermaid diagram, Day-2 Loop summary table (Tier 1/2/3 features & Mode A/B fixes + Hard Ambiguity Gate alert), and **All 14 Slash Skills** cleanly organized inside a scannable table/collapsible reference.
  6. **v0.4.0 Individual vs. Team Mode:** Clean comparison table + Architecture-First Team Mode Mermaid flow + collapsible `atool team` & `/agentic-team` cheat sheet.
  7. **Optional Git Workflow & Releases:** Concise highlight summary (guard rails, Conventional Commits, SemVer, zero auto-deploy) + collapsible `atool git` & `/agentic-git` cheat sheet (preserving all `FIX-001` value without cluttering the main scroll).
  8. **Supported AI Coding Agents (6 Adapters) & Generated Layout:** Clean table + compact repository layout tree.
  9. **Official Bilingual Documentation Website & Complete Docs Index:** Dedicated hub table mapping all major topics directly to `website/` (22 EN + 22 FIL guides), local run/build commands, Vercel deployment (`website/vercel.json`, `website/src/content/en/deployment.md`, `website/src/content/fil/deployment.md`), and `docs/*.md` fallback links.
  10. **CLI Reference (`<details>` collapsible) & Development / Contributing:** Clean full CLI command summary + `uv` dev workflow.
- `tests/test_packaging_hygiene.py`: Preserve existing assertions (`Official Bilingual Documentation Website`, `website/vercel.json`, `website/src/content/en/deployment.md`) and add regression assertions verifying that `README.md` retains key hero/branding (`website/public/favicon.svg`), `v0.4.0` Team Mode summary, Optional Git Workflow summary, and zero broken local relative markdown links (`docs/...`, `website/...`).

### Out of Scope
- No changes to Python CLI code under `src/agentic_tooling/`.
- No changes to `website/` React/Vite application code or the 44 bilingual docs pages.
- No fabricated live deployment URL (links use verified repository paths until deployed to a live Vercel domain).

## 6. Regression Test Plan & Verification Criteria
- [ ] `README.md` features a polished hero header (`website/public/favicon.svg`, badges, quick nav), clear executive summaries of all `v0.4.0` capabilities, progressive disclosure (`<details>`) for deep cheat sheets, and prominent bilingual docs hub links
- [ ] Every command, slash skill, adapter, and relative file link in `README.md` is verified against the actual codebase (zero broken local links)
- [ ] Regression test in `tests/test_packaging_hygiene.py` verifies `README.md` hero branding, bilingual docs links, Team Mode + Git Workflow presence, and zero broken relative file links
- [ ] Full automated suite passes via `atool verify FIX-002 --json` (`uv run pytest` + `uv run ruff check src tests`) with zero regressions

## 7. Open Questions & Ambiguities

None — all ambiguities resolved.
