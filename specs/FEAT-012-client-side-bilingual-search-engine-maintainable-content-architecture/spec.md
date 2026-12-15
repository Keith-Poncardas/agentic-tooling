---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T15:09:52Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Feature Specification (Fast-Track): FEAT-012 — Client-Side Bilingual Search Engine & Maintainable Content Architecture

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-012` (`kind: feature`, Track: `Fast-Track`, Epic: `BATCH-003` / `ADR-008`)
- **Roadmap Phase:** `DOCS-SITE` (*Official Bilingual Documentation Website (EN / FIL)*)
- **Depends On:** `FEAT-011` (`IMPLEMENTED`)
- **Project Context Delta:** None (already aligned with `docs/context/project-context.md` v4).
- **Database Delta:** None.
- **Design System Delta:** None (`website/` extends the `FEAT-011` Light/Dark indigo/slate developer-docs UI).
- **Affected Files:** `website/package.json`, `website/src/content/{en,fil}/**/*.md`, `website/src/content/{markdownParser,registry,searchIndex,contentValidator}.ts`, `website/src/components/{MarkdownRenderer,SearchModal,DocsLayout}.tsx`, `website/src/App.tsx`, `website/src/i18n/ui.ts`, `website/src/__tests__/`.

## 2. Verbatim Raw Request
> Queued pickup of `FEAT-012` from approved `BATCH-003` (*Official Bilingual Documentation Website (EN / FIL)*):
> Implement per-locale Markdown content loading (`website/src/content/en` and `fil`) with typed navigation registry, instant `Ctrl+K`/`Cmd+K` bilingual search modal (supporting English CLI terms in FIL mode), and automated EN/FIL parity and broken-link validators.

## 3. Sanitized Scope & Functional Requirements

### In Scope
- **Per-Locale Markdown Content Architecture:**
  - Load all Markdown files under `website/src/content/en/**/*.md` and `website/src/content/fil/**/*.md` statically via Vite `import.meta.glob` (`?raw`, `eager: true`) with zero runtime network fetches.
  - Parse YAML-like frontmatter (`title`, `description`, optional `badge`, optional `keywords`) and extract `h2`/`h3` headings (`TocItem[]`) supporting explicit canonical heading IDs (`## Heading Title {#canonical-id}`) so switching EN ↔ FIL preserves exact section anchor links even when headings are translated.
  - Render Markdown cleanly via `MarkdownRenderer.tsx` (`react-markdown` + `remark-gfm`) wired directly into `FEAT-011` components:
    - ` ```mermaid ` → `<MermaidDiagram />`
    - ` ```terminal ` (supporting `shell=...`, `caption=...`, and `---output---` divider) → `<TerminalBlock />`
    - All other fenced code blocks (supporting optional `title=...` info meta) → `<CodeBlock />` with syntax highlighting and copy button
    - Custom callout blocks (`:::note`, `:::tip`, `:::warning`, `:::important` with optional custom title) → `<Callout />`
    - Responsive horizontally-scrollable tables, deterministic heading `id`s, SPA `<Link />` for internal links, and safe external links.
- **Typed Content Registry & Initial Seed Markdown Files:**
  - Provide paired EN + FIL Markdown files for all 22 navigation slugs in `NAV_SECTIONS` (migrating the `introduction` showcase from `SeedDocs.tsx` and retiring `SeedDocs.tsx`) so every route renders from real Markdown files ready for `FEAT-013`–`FEAT-015` full chapter authoring.
- **Client-Side Bilingual Search Engine & `SearchModal`:**
  - Replace the `DocsLayout.tsx` search stub with an interactive instant-search modal triggered by `Ctrl+K` / `Cmd+K` or the Header search button.
  - Build a client-side weighted search index across page titles, descriptions, section titles, frontmatter keywords, `h2`/`h3` headings (with section anchor links), inline CLI commands, and body excerpts.
  - Support **cross-language technical term matching**: in Filipino (`fil`) mode, searching English CLI commands or technical terms (e.g., `atool team`, `installation`, `troubleshooting`, `roadmap`) still surfaces the corresponding Filipino pages via paired-slug keyword cross-indexing.
  - Support full keyboard navigation (`ArrowDown`, `ArrowUp`, `Enter` to navigate directly to the result page/anchor, `Escape` to close), query highlighting, localized labels/empty states, and click-outside dismissal.
- **Automated Content Parity & Link Validator:**
  - Implement `contentValidator.ts` and Vitest tests that fail fast if:
    1. Any `NAV_SECTIONS` slug is missing an `en` or `fil` Markdown file (or has empty `title`/`description`/body).
    2. Any orphaned Markdown file exists outside `NAV_SECTIONS`.
    3. Any paired EN/FIL page diverges in heading count or canonical heading `id` list.
    4. Any internal Markdown link points to a non-existent slug or invalid heading `#anchor`.

### Out of Scope
- Writing the exhaustive final documentation chapters for Onboarding/Architecture (`FEAT-013`), Feature Guides & Team Mode (`FEAT-014`), CLI/Troubleshooting/FAQ/Changelog (`FEAT-015`), and Vercel Deployment (`FEAT-016`).

### Requirements (Functional, Data & UI)
1. Adding a new page or version chapter in the future requires only adding paired `en/<slug>.md` + `fil/<slug>.md` files and one entry in `navConfig.ts` — TOC, Prev/Next, Breadcrumbs, Search Index, and Parity Validator update automatically.
2. `SearchModal` opens with `Ctrl+K` / `Cmd+K` or header click, filters results instantaneously on keystroke, supports keyboard navigation, and navigates to `/:locale/:slug` or `/:locale/:slug#heading-id`.
3. `npm run typecheck`, `npm test`, `npm run build` in `website/` and `atool verify FEAT-012 --json` all pass cleanly.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Add `react-markdown` and `remark-gfm` to `website/package.json` and install via `npm install`.
- [x] Task 2 — Implement `website/src/content/markdownParser.ts` (frontmatter parsing, `{#id}` heading extraction, custom `:::callout` preprocessing, `terminal` block parsing, plain-text stripping) and `website/src/components/MarkdownRenderer.tsx` integrating `CodeBlock`, `TerminalBlock`, `Callout`, `MermaidDiagram`, responsive tables, and React Router links.
- [x] Task 3 — Create paired EN + FIL Markdown files under `website/src/content/en/` and `website/src/content/fil/` for all 22 navigation routes (migrating `introduction` showcase content) and implement `website/src/content/registry.ts` + wire `App.tsx` (retiring `SeedDocs.tsx`).
- [x] Task 4 — Implement `website/src/content/searchIndex.ts` (weighted bilingual search + cross-language technical term matching) and `website/src/components/SearchModal.tsx` (instant results, snippet preview, keyboard navigation, localized EN/FIL UI strings), wired into `DocsLayout.tsx`.
- [x] Task 5 — Implement `website/src/content/contentValidator.ts` and comprehensive Vitest tests (`website/src/__tests__/contentAndSearch.test.tsx`) validating 100% EN ↔ FIL page & heading parity, zero broken internal links, Markdown custom blocks rendering, and bilingual + cross-language search behavior; run `npm run typecheck`, `npm test`, `npm run build`, and `atool verify`.

## 5. Acceptance Criteria
- [ ] Structured per-locale Markdown files (`website/src/content/en/` and `website/src/content/fil/`) load via typed registry with frontmatter, automatic headings TOC extraction (`{#id}` anchor stability across languages), and custom callout, terminal, code-copy, and Mermaid blocks.
- [ ] Instant `Ctrl+K`/`Cmd+K` search modal indexes titles, headings, CLI commands, and snippets across EN and FIL with cross-language technical term matching and keyboard navigation.
- [ ] Automated validation test verifies 100% EN-to-FIL page/heading parity and zero broken internal links, and all website (`typecheck`, `test`, `build`) and Python (`atool verify`) checks pass.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
