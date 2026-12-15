---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T16:13:08Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Feature Specification (Fast-Track): FEAT-016 — Vercel Production Config, Deployment Guide, README Integration & E2E Quality Verification

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-016` (`kind: feature`, Track: `Fast-Track`)
- **Roadmap Phase:** `DOCS-SITE` (*Official Bilingual Documentation Website (EN / FIL)* — final milestone; completes the `DOCS-SITE` phase)
- **Depends On:** `FEAT-011`, `FEAT-012`, `FEAT-013`, `FEAT-014`, `FEAT-015` (all `IMPLEMENTED`)
- **Batch Traceability:** `docs/changes/BATCH-003-official-bilingual-documentation-website.md` (`approved`, v2) & `ADR-008` in `.agentic/memory/decisions.md`
- **Project Context Delta:** None — `docs/context/project-context.md` (v4, `approved`) already reflects the isolated `website/` companion React + Vite + TypeScript + Tailwind CSS v4 documentation website deployed to Vercel with zero Python wheel/sdist leakage and zero auto-deploy.
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`; reuses the `FEAT-011` / `FEAT-012` responsive bilingual docs shell and Markdown primitives).

## 2. Verbatim Raw Request
> Prepare the documentation website for production deployment.
>
> Include:
> - Production build configuration.
> - Vite configuration.
> - Vercel configuration if necessary.
> - Environment variables if required.
> - SPA routing configuration.
> - GitHub repository integration.
> - Vercel deployment instructions.
> - Custom domain configuration.
> - Post-deployment verification.
>
> The website should be easy to update whenever new documentation is added.
>
> *(Queued from `BATCH-003` item #6: "Configure production-ready Vercel SPA routing and Vite build settings, author EN and FIL Deployment to Vercel documentation, link the website from root README.md, verify Python wheel/sdist cleanliness, and pass full website + Python verification suites.")*

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Production-Ready Vercel Configuration (`website/vercel.json`):**
   - Configure Vercel for the Vite React SPA inside `website/` (`framework: "vite"`, `buildCommand: "npm run build"`, `outputDirectory: "dist"`).
   - Add SPA fallback rewrite (`"source": "/(.*)"`, `"destination": "/index.html"`) so direct navigation and browser reloads on deep bilingual routes (e.g., `/en/team-development`, `/fil/features/git-workflow`, `/en/commands-and-usage#team`) always resolve cleanly without HTTP 404.
   - Add long-lived immutable cache headers (`Cache-Control: public, max-age=31536000, immutable`) for Vite's content-hashed `/assets/(.*)` output while keeping `index.html` fresh.
   - Respect `workflow.git.deploy.auto_deploy: false` — zero automatic deployment is triggered during build, commit, or verification.
2. **Complete Bilingual Deployment to Vercel Guide (`website/src/content/{en,fil}/deployment.md`):**
   - Replace the final remaining stub pair (completing **22 / 22** navigation routes = **44 / 44** full EN + FIL pages) with beginner-friendly, source-verified English and natural Filipino documentation carrying 100% matching `{#id}` heading anchors.
   - Cover all required topics grounded in actual repository files (`website/package.json`, `website/vite.config.ts`, `website/vercel.json`, `website/src/App.tsx`, `website/src/navigation/navConfig.ts`):
     1. **Production Build & Vite Configuration** (`npm run build`, `tsc --noEmit && vite build`, `outDir: "dist"`, manual vendor chunks `react-vendor`, `mermaid-vendor`, `prism-vendor`, local `npm run preview`).
     2. **Vercel Configuration & SPA Routing (`website/vercel.json`)** (explaining why client-side React Router routes need the `/(.*) -> /index.html` rewrite and immutable `/assets/*` caching).
     3. **Environment Variables** (explicitly stating that **no environment variables are required** for the static bilingual docs site, plus how to safely add optional future `VITE_*` variables in Vercel Project Settings without exposing secrets).
     4. **GitHub Repository Integration (Vercel Dashboard — Recommended for Beginners)** (importing `Keith-Poncardas/agentic-tooling`, setting **Root Directory = `website`**, Framework Preset = `Vite`, Build Command = `npm run build`, Output Directory = `dist`, Node.js 20/22, Preview vs Production branches).
     5. **Deploying via Vercel CLI (Windows PowerShell & macOS/Linux)** (`npm i -g vercel`, `cd website`, `vercel login`, `vercel` preview deploy, `vercel --prod` production deploy, with exact expected outputs and zero auto-deploy reminder).
     6. **Custom Domain Configuration** (adding apex `docs.example.com` or root domain in Vercel Domains, configuring `CNAME` / `A` DNS records, automatic HTTPS/SSL verification).
     7. **Post-Deployment Verification Checklist** (testing root redirect `/` → `/en/introduction`, deep links `/fil/team-development` on hard reload, EN ↔ FIL switcher preserving route + `#anchor`, Light/Dark theme persistence, `Ctrl+K` / `Cmd+K` search, Mermaid diagrams, copyable code blocks, and mobile drawer).
     8. **Maintaining & Extending Docs for Future Versions (`v0.5.0+`)** (step-by-step workflow for adding a new bilingual page to `website/src/navigation/navConfig.ts` + paired `website/src/content/{en,fil}/<slug>.md` with matching `{#id}` anchors and running `npm run typecheck`, `npm test`, and `npm run build`).
   - Include a clear Mermaid deployment flow diagram (GitHub push / CLI → Vercel `website/` root build → CDN + SPA rewrites → Custom Domain) and common Vercel deployment error fixes (forgot Root Directory `website`, 404 on reload, TypeScript build error).
3. **Root `README.md` Integration:**
   - Add a clear, concise **Official Documentation Website (English & Filipino)** section in root `README.md` linking to `website/`, showing local preview commands (`cd website; npm install; npm run dev` on Windows PowerShell and macOS/Linux), listing key highlights (22 bilingual guides, `v0.4.0` Team Mode walkthrough, `Ctrl+K` search, Light/Dark mode), and pointing to the Vercel deployment guide (`website/src/content/en/deployment.md`).
4. **Automated Quality, Packaging Hygiene & E2E Verification:**
   - Extend `website/src/__tests__/contentAndSearch.test.tsx` to verify:
     - Zero placeholder stub banners remain anywhere across all 44 EN + FIL pages (every single nav route is fully authored).
     - `deployment.md` (EN + FIL) covers Vite build, `vercel.json` SPA routing, environment variables, GitHub integration, Vercel CLI, custom domain, post-deployment verification, and future doc maintenance.
     - `website/vercel.json` is valid JSON containing `buildCommand`, `outputDirectory: "dist"`, and the `/(.*) -> /index.html` SPA rewrite rule.
   - Add a focused Python packaging hygiene test in `tests/test_packaging_hygiene.py` (or verify against `pyproject.toml` + `hatchling` build file discovery) confirming that `pyproject.toml` excludes `website/` from both `wheel` and `sdist` distributions, and run `uv build --out-dir <temp>` during implementation/verification to prove zero `website/` files appear in either `.whl` or `.tar.gz` without leaving stray files in the repo.
   - Run the complete end-to-end verification suite: `npm run typecheck`, `npm test`, `npm run build` in `website/`, and `atool verify FEAT-016 --json` (`uv run pytest` + `uv run ruff check src tests`).

### Out of Scope
- Automatically executing `vercel --prod` or provisioning a live Vercel project/domain (strictly prohibited by `workflow.git.deploy.auto_deploy: false`).
- Adding backend APIs, server-side rendering, or analytics scripts requiring external secrets.
- Changing any Python `atool` CLI behavior or bundling Node/web assets into the Python package.

### Requirements (Functional, Data & UI)
1. `website/vercel.json` MUST be valid JSON with `framework: "vite"`, `buildCommand: "npm run build"`, `outputDirectory: "dist"`, an immutable cache header rule for `/assets/(.*)`, and an SPA rewrite rule mapping `/(.*)` to `/index.html`.
2. `website/src/content/en/deployment.md` and `website/src/content/fil/deployment.md` MUST maintain 100% `{#id}` heading anchor parity, zero broken `doc:` internal links, and natural beginner-friendly English + Filipino prose (keeping standard technical terms like CLI, Git, Repository, Deployment, DNS, SSL, SPA, and Environment Variables in English where clearer).
3. All 22 navigation routes (44 paired EN + FIL files) MUST contain zero remaining stub/placeholder notices (`DOCS-SITE milestones (FEAT-013`).
4. Root `README.md` MUST link to the `website/` documentation app and provide copyable Windows PowerShell & macOS/Linux local run commands without duplicating the full docs site.
5. Python wheel and sdist builds MUST contain zero `website/` files.

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Create production-ready `website/vercel.json` (Vite build config, SPA `/(.*) -> /index.html` rewrite, `/assets/(.*)` immutable cache headers) and verify `website/vite.config.ts` build settings.
- [x] Task 2 — Author complete, source-verified English and natural Filipino `website/src/content/en/deployment.md` and `website/src/content/fil/deployment.md` with matching `{#id}` anchors, Mermaid deployment diagram, Windows PowerShell + macOS/Linux commands, custom domain & post-deployment verification checklist, and future `v0.5.0+` maintenance guide.
- [x] Task 3 — Update root `README.md` with an **Official Documentation Website (EN / FIL)** section linking to `website/`, local preview instructions, and Vercel deployment notes.
- [x] Task 4 — Add `FEAT-016` assertions to `website/src/__tests__/contentAndSearch.test.tsx` (deployment guide coverage, zero remaining stub notices across all 44 pages, and `website/vercel.json` schema/SPA rewrite validation) plus `tests/test_packaging_hygiene.py` verifying zero `website/` leakage into Python wheel/sdist builds.
- [x] Task 5 — Run full E2E verification (`npm run typecheck`, `npm test`, `npm run build` in `website/`, `uv build` wheel/sdist inspection into a temp directory, and `atool verify FEAT-016 --json`).

## 5. Acceptance Criteria
- [ ] `website/vercel.json` and Vite build produce a clean production SPA bundle (`website/dist/`) with working deep-link rewrites (`/(.*) -> /index.html`) and zero auto-deploy.
- [ ] EN and FIL **Deployment to Vercel** guide (`website/src/content/{en,fil}/deployment.md`) covers build/Vite config, `vercel.json` SPA routing, environment variables, GitHub integration, Vercel CLI, custom domain, post-deployment verification, and adding future docs—with 100% `{#id}` parity and zero remaining stubs across all 22 routes (44 files).
- [ ] Root `README.md` clearly documents and links to the official bilingual documentation website (`website/`).
- [ ] Full verification passes: `npm run typecheck`, `npm run build`, `npm test` (100% EN/FIL parity + zero broken links + UI smoke + `vercel.json` & zero-stub checks), `uv run pytest`, `uv run ruff check src tests`, and verified zero `website/` leakage into Python wheel & sdist archives.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
