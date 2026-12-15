---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T14:56:51Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Feature Specification (Fast-Track): FEAT-011 — Documentation Website Foundation, Bilingual Routing & Layout Shell

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-011` (`kind: feature`, Track: `Fast-Track`, Epic: `BATCH-003` / `ADR-008`)
- **Roadmap Phase:** `DOCS-SITE` (*Official Bilingual Documentation Website (EN / FIL)*)
- **Depends On:** None
- **Project Context Delta:** Already applied in `docs/context/project-context.md` v4 (`125622bb`).
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false` for the Python package; `website/` implements a self-contained indigo/slate Light/Dark developer-docs UI per `ADR-008`).
- **Affected Files:** Root `.gitignore`, new isolated `website/` frontend workspace (never entering `pyproject.toml` wheel/sdist).

## 2. Verbatim Raw Request
> Queued pickup of `FEAT-011` from approved `BATCH-003` (*Official Bilingual Documentation Website (EN / FIL)*):
> Scaffold React + Vite + TypeScript + Tailwind CSS v4 app in `website/` (isolated from Python packaging), implement locale-prefixed EN/FIL routing with `localStorage` persistence, Light/Dark theme with custom `atool` SVG logo, responsive Header/Sidebar/Breadcrumbs/Prev-Next/scrollspy TOC, and reusable code-copy, terminal, callout, and Mermaid diagram components.

## 3. Sanitized Scope & Functional Requirements

### In Scope
- Initialize standalone `website/` workspace using **React**, **Vite**, **TypeScript**, and **Tailwind CSS v4** (`@tailwindcss/vite`) managed with `npm`.
- Update root `.gitignore` to ignore `website/node_modules/` and `website/dist/` and verify `pyproject.toml` wheel/sdist rules keep `website/` excluded from Python distributions.
- **Bilingual Routing & i18n (`EN` / `FIL`):**
  - Default language `en` (English); secondary language `fil` (natural Filipino).
  - Locale-prefixed routes: `/en/:slug` and `/fil/:slug`, with `/` redirecting to the saved `localStorage` locale (`atool-docs-lang`) or `/en/introduction`, and a friendly bilingual Not-Found view for unknown slugs.
  - Visible **EN / FIL language switcher** in the header that preserves the current page slug and `#hash` anchor when toggling languages and persists selection in `localStorage`.
  - Typed UI translation dictionary (`website/src/i18n/ui.ts`) covering all navigation group labels, header controls, breadcrumbs, Prev/Next labels, TOC heading, copy/copied button labels, callout default titles, and 404 copy in both EN and FIL.
- **Visual Theme & Branding:**
  - Clean indigo/slate developer-docs palette supporting **Light** (default) and **Dark** modes toggled from the header and persisted in `localStorage` (`atool-docs-theme`), synced via `dark` class on `<html>` (with anti-flash inline bootstrap script in `index.html`).
  - Custom inline SVG logo mark + `agentic-tooling` / `atool` brand title in the header.
- **Responsive 3-Column Documentation Layout Shell:**
  - **Header:** Logo & name, `v0.4.0` version badge linking to `/:lang/changelog` (structured for future version dropdown extension), Search trigger button (`Ctrl+K` / `Cmd+K` shortcut hook for `FEAT-012`), `EN / FIL` switcher, Light/Dark toggle, GitHub repository link (`https://github.com/Keith-Poncardas/agentic-tooling`), and mobile sidebar drawer toggle.
  - **Sidebar:** Full grouped navigation tree in EN & FIL covering all planned sections (`Getting Started`, `Installation`, `Prerequisites`, `Quick Start`, `Core Concepts`, `Configuration`, `Development Workflows`, `Individual Development`, `Team Development`, `Feature Documentation`, `Commands & Usage`, `Troubleshooting`, `FAQ`, `Changelog`, `Deployment`), collapsible groups, active-route highlighting, and accessible mobile slide-over drawer (Escape key + backdrop dismiss).
  - **Main Content Area:** Breadcrumbs (`Section > Page Title`), semantic `<article>` prose typography, and Previous / Next page navigation cards computed automatically from the ordered navigation tree.
  - **Right Table of Contents (TOC):** Sticky desktop TOC auto-generated from page `h2`/`h3` headings (`TocItem[]`), active-section highlight via scrollspy (`IntersectionObserver`), and smooth anchor scrolling.
- **Reusable Documentation Components:**
  - `CodeBlock`: syntax-highlighted code (light/dark aware) with language pill, optional title/filename, and one-click Copy button with localized copied feedback.
  - `TerminalBlock`: styled terminal frame with shell/OS badge (e.g. `PowerShell`, `bash`), copyable command input, and optional styled **Expected Output** pane.
  - `Callout`: `note`, `tip`, `warning`, and `important` callouts with semantic icons, color accents, and localized default headings.
  - `MermaidDiagram`: live theme-aware Mermaid SVG renderer that adapts to Light/Dark mode with an accessible caption and safe source fallback if rendering fails.
  - `VersionBadge`: reusable version indicator badge (`v0.4.0`, `New in v0.4.0`, etc.).
- **Seed Pages & Automated Verification:**
  - Minimal EN/FIL seed pages so all routes render cleanly and showcase the layout shell + components before `FEAT-012`–`FEAT-015` populate full Markdown content.
  - Vitest + React Testing Library unit/component test suite verifying routing, EN ↔ FIL page-preserving switch, theme persistence, sidebar/breadcrumbs/prev-next/TOC rendering, and code-copy + callout + terminal components.

### Out of Scope
- Full Markdown file loader, instant `Ctrl+K` search index/modal, and EN/FIL parity validator (deferred to `FEAT-012`).
- Full authored documentation chapters (deferred to `FEAT-013`, `FEAT-014`, `FEAT-015`).
- Production `vercel.json` deployment guide & root `README.md` updates (deferred to `FEAT-016`).

### Requirements (Functional, Data & UI)
1. `npm run typecheck` (`tsc --noEmit`), `npm run build` (`vite build`), and `npm test` (`vitest run`) inside `website/` must all pass cleanly with zero TypeScript or bundler errors.
2. Switching between `EN` and `FIL` on `/en/quick-start#step-1` navigates to `/fil/quick-start#step-1` (and vice versa) while updating every chrome label (header, sidebar, breadcrumbs, TOC label, Prev/Next, code-copy buttons).
3. Mobile viewports (`<1024px`) hide the static sidebar and expose a header menu button opening an accessible drawer; desktop viewports (`>=1280px`) display Sidebar + Content + sticky Right TOC cleanly.
4. `uv run pytest` and `uv run ruff check src tests` continue passing with zero regressions, and `website/` is never packaged into the Python wheel.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Update root `.gitignore` for `website/node_modules/` and `website/dist/`, and scaffold `website/` (`package.json`, `vite.config.ts`, `tsconfig.json`, `index.html`, `src/styles/index.css` with Tailwind CSS v4 `@tailwindcss/vite`, `vitest.config.ts`) and install dependencies via `npm install`.
- [x] Task 2 — Build typed i18n & navigation modules (`src/types/docs.ts`, `src/i18n/ui.ts`, `src/i18n/LocaleContext.tsx`, `src/theme/ThemeContext.tsx`, `src/navigation/navConfig.ts`) supporting `/en/:slug`, `/fil/:slug`, `/` redirect, `localStorage` persistence, and localized navigation groups.
- [x] Task 3 — Build responsive documentation shell components (`src/components/Logo.tsx`, `Header.tsx`, `Sidebar.tsx`, `Breadcrumbs.tsx`, `TableOfContents.tsx`, `PrevNextNav.tsx`, `DocsLayout.tsx`).
- [x] Task 4 — Build reusable documentation primitives (`src/components/CodeBlock.tsx`, `TerminalBlock.tsx`, `Callout.tsx`, `MermaidDiagram.tsx`, `VersionBadge.tsx`) and seed EN/FIL placeholder page renderer + `App.tsx` router.
- [x] Task 5 — Add Vitest + Testing Library tests (`website/src/__tests__/`) covering EN/FIL switching & URL/anchor preservation, Light/Dark theme persistence, responsive layout shell (Header, Sidebar, Breadcrumbs, Prev/Next, TOC), and doc primitives (`CodeBlock` copy, `TerminalBlock`, `Callout`, `VersionBadge`), then run `npm run typecheck`, `npm run build`, `npm test`, and Python `uv run pytest` + `ruff`.

## 5. Acceptance Criteria
- [ ] `website/` builds cleanly with `npm` + Vite + TypeScript + Tailwind CSS v4 (`npm run typecheck`, `npm run build`, `npm test` all pass) and leaks zero files into Python wheel/sdist.
- [ ] EN/FIL switcher preserves current page and hash anchor across `/en/*` and `/fil/*` routes, persists language in `localStorage`, and Light/Dark theme toggle persists cleanly.
- [ ] Responsive Header (logo/name, `v0.4.0` badge, EN/FIL switcher, search trigger, theme toggle, GitHub link), collapsible Sidebar + mobile drawer, Breadcrumbs, Prev/Next navigation, auto-generated scrollspy TOC, copyable syntax-highlighted code blocks, terminal blocks, callouts, and theme-aware Mermaid renderer work smoothly.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
