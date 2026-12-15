---
title: Deployment to Vercel
description: Complete beginner-friendly guide to building, configuring SPA routing, connecting GitHub, adding custom domains, and deploying the agentic-tooling documentation website to Vercel.
keywords: [vercel, deployment, vite, spa, vercel.json, custom domain, github, production build, environment variables, maintaining docs]
---

## Overview {#overview}

The official `agentic-tooling` (`atool` v0.4.0) documentation website is a static, client-rendered **Single-Page Application (SPA)** built with **React 19, Vite 6, TypeScript 5.8, and Tailwind CSS v4** inside the isolated `website/` directory of the repository.

Because `website/` is completely separated from the Python `atool` CLI package (`src/agentic_tooling/`):

- Deploying or updating the website **never modifies** the Python CLI wheel or sdist distribution.
- The website requires **no backend server, no database, and no API keys**—every page, search index entry, Mermaid diagram, and EN/FIL translation is compiled directly into fast static files under `website/dist/`.
- You can deploy it to **Vercel** in minutes using either the **Vercel Dashboard (GitHub integration)** or the **Vercel CLI**.

:::important
**Zero Auto-Deploy Guarantee:** `agentic-tooling` keeps `workflow.git.deploy.auto_deploy: false` in `.agentic/config.yaml`. Running `atool verify`, `atool git release`, or `npm run build` **never deploys automatically**—you always trigger deployment intentionally through Vercel Dashboard or `vercel --prod`.
:::

## How Deployment Works {#deployment-architecture}

```mermaid
flowchart LR
    Repo["GitHub Repository\n(Root Directory: website)"] --> Build["Vercel Build Container\nnpm install + npm run build"]
    Build --> Bundle["Static Output\nwebsite/dist/"]
    Bundle --> CDN["Vercel Edge CDN\nImmutable /assets/* cache"]
    CDN --> SPA["SPA Rewrite Rule\n/(.*) -> /index.html"]
    SPA --> Domain["Live Site\n*.vercel.app or Custom Domain"]
```

When a visitor opens a deep link such as `/fil/team-development` or `/en/features/git-workflow`, Vercel serves the static assets from `website/dist/` and routes page URLs cleanly to `index.html` so React Router renders the exact bilingual page without a `404 Not Found` error.

## Production Build & Vite Configuration {#production-build-and-vite}

Before deploying to Vercel, understand how the website builds locally using `website/package.json` and `website/vite.config.ts`.

### Scripts in `website/package.json` {#package-scripts}

| Script | Exact Command | Purpose |
|---|---|---|
| `npm run dev` | `vite` | Starts the local hot-reloading development server (`http://localhost:5173`). |
| `npm run typecheck` | `tsc --noEmit` | Verifies strict TypeScript types across `website/src/` without emitting files. |
| `npm test` | `vitest run` | Runs all UI smoke tests, search tests, link checks, `vercel.json` checks, and 100% EN ↔ FIL parity validation. |
| `npm run build` | `tsc --noEmit && vite build` | Typechecks first, then compiles the optimized production SPA bundle into `website/dist/`. |
| `npm run preview` | `vite preview` | Serves the built `website/dist/` folder locally so you can test the exact production output. |

### Vite Configuration Explained (`website/vite.config.ts`) {#vite-config-explained}

```ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { resolve } from 'node:path';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'mermaid-vendor': ['mermaid'],
          'prism-vendor': ['prism-react-renderer'],
        },
      },
    },
  },
});
```

What each setting does:
- **`plugins: [react(), tailwindcss()]`** — Compiles React JSX/TSX and Tailwind CSS v4 utilities with zero PostCSS boilerplate.
- **`outDir: 'dist'`** — Emits all production HTML, CSS, JS, and favicon files into `website/dist/` (which is gitignored and uploaded by Vercel).
- **`sourcemap: false`** — Keeps production bundles lean and fast.
- **`manualChunks`** — Splits heavy vendor libraries (`react-vendor`, `mermaid-vendor`, `prism-vendor`) into separate cacheable chunks so returning visitors do not re-download unchanged code when you only edit a Markdown guide.

### Test the Production Build Locally {#local-production-preview}

Always verify the production build on your machine before pushing to Vercel. Run these commands from the **repository root** (`agentic-tooling/`).

**Windows PowerShell:**

```terminal
cd website; npm install; npm run typecheck; npm test; npm run build
---output---
✓ src/__tests__/docsShell.test.tsx (6 tests)
✓ src/__tests__/contentAndSearch.test.tsx (7 tests)
Test Files  2 passed (2)
dist/index.html                  1.42 kB
dist/assets/index-*.css         42.10 kB
dist/assets/react-vendor-*.js  165.40 kB
✓ built in 4.21s
```

**macOS / Linux:**

```bash
cd website && npm install && npm run typecheck && npm test && npm run build
```

To preview the exact production bundle in your browser, run:

```terminal
npm run preview
---output---
  ➜  Local:   http://localhost:4173/
```

Open `http://localhost:4173/` and confirm it redirects to `/en/introduction`.

## Vercel Configuration & SPA Routing (`website/vercel.json`) {#vercel-config-and-spa-routing}

The repository already includes a production-ready `website/vercel.json` file:

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": "vite",
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "headers": [
    {
      "source": "/assets/(.*)",
      "headers": [
        {
          "key": "Cache-Control",
          "value": "public, max-age=31536000, immutable"
        }
      ]
    }
  ],
  "rewrites": [
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ]
}
```

Why this file matters:
1. **SPA Deep-Link Routing (`rewrites`):** This docs website uses client-side routes like `/en/team-development` and `/fil/commands-and-usage`. Without `rewrites`, refreshing the browser on any sub-page returns a server `404`. Vercel serves real static files (`/assets/*`, `/favicon.svg`) first, and rewrites all non-file paths to `/index.html` so React Router loads the page cleanly.
2. **Immutable Asset Caching (`headers`):** Vite appends content hashes to every built file under `/assets/` (for example, `index-a1b2c3d4.js`). Setting `max-age=31536000, immutable` lets browsers and Vercel's global CDN cache assets for up to 1 year while instantly picking up new filenames after each deploy.
3. **Explicit Build Settings:** Declaring `framework`, `buildCommand`, and `outputDirectory` ensures both Vercel Dashboard and Vercel CLI run the exact `tsc --noEmit && vite build` pipeline.

## Environment Variables {#environment-variables}

**No environment variables are required** to build, preview, or deploy the `agentic-tooling` documentation website. Everything—Markdown content, bilingual UI labels, search index, and theme switching—runs 100% client-side with zero external API keys.

:::tip
**Adding Optional Environment Variables in the Future:** If you later extend the website (for example, adding a custom feedback URL or public analytics ID):
1. Prefix any browser-visible variable with `VITE_` (e.g., `VITE_DOCS_FEEDBACK_URL`). Vite ignores non-`VITE_` variables in client code for safety.
2. Add it in **Vercel Dashboard → Project Settings → Environment Variables** (select Production, Preview, and/or Development).
3. Never place private secrets or API tokens in `VITE_*` variables—they are embedded in public browser JavaScript.
:::

## Option A: GitHub Repository Integration (Vercel Dashboard) {#github-integration}

Connecting your GitHub repository to Vercel is the easiest method for beginners because Vercel automatically builds preview links for pull requests and updates your live site whenever you merge to your production branch.

1. **Push your repository to GitHub** (for example, `https://github.com/Keith-Poncardas/agentic-tooling`).
2. Sign in to [vercel.com](https://vercel.com) with your GitHub account.
3. Click **Add New… → Project** and click **Import** next to your `agentic-tooling` repository.
4. **CRITICAL — Set the Root Directory:**
   - Under **Root Directory**, click **Edit**, select **`website`**, and click **Continue**.
   - Without setting Root Directory to `website`, Vercel will look at the Python repository root and fail to find `package.json`.
5. **Confirm Build & Output Settings** (Vercel auto-detects these from `website/vercel.json`):

| Vercel Setting | Required Value |
|---|---|
| **Root Directory** | `website` |
| **Framework Preset** | `Vite` |
| **Build Command** | `npm run build` |
| **Output Directory** | `dist` |
| **Install Command** | `npm install` (default) |
| **Node.js Version** | `20.x` or `22.x` *(Project Settings → General)* |

6. Leave **Environment Variables** empty.
7. Click **Deploy**.
8. Wait ~30–60 seconds for Vercel to install dependencies, run `tsc --noEmit && vite build`, and publish your site to `https://<your-project>.vercel.app`.

:::note
**Preview vs. Production Branches:** By default, pushes to `main` deploy to your **Production** URL, while pushes to `develop` or feature/PR branches generate isolated **Preview** URLs so your team can review documentation edits before going live.
:::

## Option B: Deploy via Vercel CLI {#vercel-cli-deployment}

If you prefer deploying manually from your terminal (matching `atool`'s explicit, zero-auto-deploy philosophy), use the official Vercel CLI.

### 1. Install and Log In {#cli-install-login}

**Windows PowerShell or macOS/Linux:**

```terminal
npm install -g vercel
vercel login
---output---
Vercel CLI 41.x
> Success! Email authentication complete.
```

### 2. Deploy a Preview Build First {#cli-preview-deploy}

Always run `vercel` **inside the `website/` folder** (not the Python repo root):

**Windows PowerShell:**

```terminal
cd website; vercel
---output---
? Set up and deploy "...\agentic-tooling\website"? yes
? Which scope should contain your project? your-scope
? Link to existing project? no
? What's your project's name? agentic-tooling-docs
? In which directory is your code located? ./
Auto-detected Project Settings (Vite):
- Build Command: npm run build
- Output Directory: dist
🔍  Inspect: https://vercel.com/...
✅  Preview: https://agentic-tooling-docs-xxxx.vercel.app
```

### 3. Promote to Production {#cli-prod-deploy}

Once you have verified the Preview URL in your browser, deploy to production:

```terminal
vercel --prod
---output---
✅  Production: https://agentic-tooling-docs.vercel.app
```

:::warning
Make sure `.vercel/` (created locally by `vercel link` / `vercel`) is not committed to Git if it appears inside `website/.vercel/`. Add `website/.vercel/` to `.gitignore` if you keep a local CLI link.
:::

## Custom Domain Configuration {#custom-domain}

To host the documentation on your own domain (such as `docs.your-domain.com` or `your-domain.com`):

1. Open your project in **Vercel Dashboard → Settings → Domains**.
2. Enter your desired domain (e.g., `docs.example.com`) and click **Add**.
3. Open your DNS provider (Cloudflare, Namecheap, GoDaddy, Route 53, etc.) and create the record Vercel displays:
   - **Subdomain (`docs.example.com` — Recommended):** Add a **`CNAME`** record pointing `docs` → `cname.vercel-dns.com`.
   - **Apex / Root Domain (`example.com`):** Add an **`A`** record pointing `@` → `76.76.21.21` (or the current IP shown in Vercel's Domains panel).
4. Return to Vercel and wait for **Valid Configuration** (typically 1–10 minutes; up to 24 hours for global DNS propagation).
5. Vercel automatically provisions and renews a free **HTTPS / SSL certificate** (Let's Encrypt) once DNS resolves.

## Post-Deployment Verification Checklist {#post-deployment-verification}

After your Vercel deployment succeeds, open your live URL and run through every item below:

| # | What to Test | Expected Result |
|---|---|---|
| 1 | **Root Redirect:** Visit `https://<your-domain>/` | Automatically redirects to `/en/introduction` (or your saved `fil` preference). |
| 2 | **Deep-Link Hard Reload:** Open `/fil/team-development` and press `Ctrl+R` / `F5` | Loads the Filipino Team Mode page with HTTP 200 (no `404` page). |
| 3 | **Nested Route Reload:** Open `/en/features/git-workflow` and reload | Loads the Git Workflow feature guide cleanly with breadcrumbs intact. |
| 4 | **EN ↔ FIL Language Switcher:** Click `FIL` while on `/en/commands-and-usage#cmd-team` | Switches immediately to `/fil/commands-and-usage#cmd-team`, preserving both the page and `#anchor`. |
| 5 | **Light / Dark Theme Toggle:** Click the theme button and refresh the page | Theme switches smoothly (including Mermaid diagrams) and persists across reloads. |
| 6 | **Search Modal (`Ctrl+K` / `Cmd+K`):** Search `atool init` in EN and `boundary` in FIL | Instant ranked results appear; pressing `Enter` navigates to the matching page. |
| 7 | **Code Copy Buttons & Terminal Output:** Click **Copy** on any command block | Copies cleanly to clipboard and displays a confirmation state. |
| 8 | **Mobile Navigation:** Resize browser to mobile width (`< 768px`) | Hamburger menu opens/closes the responsive sidebar drawer without horizontal overflow. |
| 9 | **Version Badge & GitHub Link:** Click `v0.4.0` and the GitHub icon in the header | `v0.4.0` opens `/en/changelog` (or `/fil/changelog`); GitHub icon opens the repository in a new tab. |

## Maintaining & Extending Docs for Future Versions (`v0.5.0+`) {#maintaining-and-extending-docs}

The documentation website is designed so adding new pages or documenting future releases (`v0.5.0`, `v1.0.0`, etc.) takes only four deterministic steps:

1. **Register the route in `website/src/navigation/navConfig.ts`:**
   - Add a new item `{ slug: 'my-new-guide', title: { en: 'My New Guide', fil: 'Bagong Gabay' } }` under the appropriate sidebar section.
2. **Create paired English and Filipino Markdown files:**
   - `website/src/content/en/my-new-guide.md`
   - `website/src/content/fil/my-new-guide.md`
   - Include YAML frontmatter (`title`, `description`, `keywords`) and give every `##` and `###` heading an **identical explicit `{#id}` anchor** in both languages (for example, `## Setup {#setup}` in EN and `## Pag-setup {#setup}` in FIL).
3. **Update the version badge when releasing a new version:**
   - Update `DOC_VERSION` in `website/src/types/docs.ts`, update `version` in `website/package.json`, and add the new release notes section to both `en/changelog.md` and `fil/changelog.md`.
4. **Run the automated quality & parity gate before committing:**

```terminal
cd website; npm run typecheck; npm test; npm run build
---output---
✓ 100% EN <-> FIL page parity, heading-ID parity, and zero broken internal links
✓ built in 4.10s
```

If any heading anchor differs between English and Filipino, or if any `doc:<slug>` link points to a missing route, `npm test` fails immediately and tells you the exact file and anchor to fix.

## Troubleshooting Vercel Deployments {#troubleshooting-deployment}

### Build Fails With "No `package.json` Found" or "Python Project Detected" {#trouble-root-directory}
- **Cause:** Vercel's **Root Directory** was left at `/` (the Python repository root) instead of `website`.
- **Fix:** Go to **Vercel Dashboard → Settings → General → Root Directory**, set it to **`website`**, save, and trigger a **Redeploy**.

### Refreshing `/en/team-development` Returns Vercel `404: NOT_FOUND` {#trouble-spa-404}
- **Cause:** `website/vercel.json` is missing or Vercel did not read it because Root Directory was misconfigured.
- **Fix:** Verify `website/vercel.json` exists with `"rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]` and Root Directory is set to `website`.

### Build Fails With TypeScript Errors (`tsc --noEmit`) {#trouble-typecheck}
- **Cause:** `npm run build` runs `tsc --noEmit && vite build`, so any TypeScript error blocks deployment intentionally.
- **Fix:** Run `cd website; npm run typecheck` locally, resolve the reported error, verify `npm test` passes, and push again.

### Node.js Version Mismatch on Vercel {#trouble-node-version}
- **Cause:** React 19 and Vite 6 require **Node.js 20.x or 22.x** (older Node 18 runtimes may fail during Vite/Tailwind v4 bundling).
- **Fix:** In **Vercel Dashboard → Settings → General → Node.js Version**, select **20.x** or **22.x** and redeploy.

For CLI and workflow issues outside of Vercel, see the main [Troubleshooting Guide](doc:troubleshooting) or return to [Introduction](doc:introduction).
