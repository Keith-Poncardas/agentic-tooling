---
title: Deployment sa Vercel
description: Kumpleto at beginner-friendly na gabay sa pag-build, pag-configure ng SPA routing, pagkonekta sa GitHub, pagdagdag ng custom domain, at pag-deploy ng agentic-tooling documentation website sa Vercel.
keywords: [vercel, deployment, vite, spa, vercel.json, custom domain, github, production build, environment variables, maintaining docs]
---

## Pangkalahatang-ideya {#overview}

Ang opisyal na documentation website ng `agentic-tooling` (`atool` v0.4.0) ay isang static, client-rendered na **Single-Page Application (SPA)** na binuo gamit ang **React 19, Vite 6, TypeScript 5.8, at Tailwind CSS v4** sa loob ng hiwalay na `website/` folder ng repository.

Dahil ganap na nakahiwalay ang `website/` sa Python `atool` CLI package (`src/agentic_tooling/`):

- Ang pag-deploy o pag-update ng website ay **hindi kailanman nakakaapekto** sa Python CLI wheel o sdist package.
- **Walang kailangang backend server, database, o API keys** ang website—lahat ng pahina, search index, Mermaid diagrams, at EN/FIL translations ay kino-compile bilang mabibilis na static files sa loob ng `website/dist/`.
- Maaari mo itong i-deploy sa **Vercel** sa loob lamang ng ilang minuto gamit ang **Vercel Dashboard (GitHub integration)** o **Vercel CLI**.

:::important
**Zero Auto-Deploy Guarantee:** Naka-set ang `workflow.git.deploy.auto_deploy: false` sa `.agentic/config.yaml`. Ang pagpapatakbo ng `atool verify`, `atool git release`, o `npm run build` ay **hindi kailanman magde-deploy nang kusa**—ikaw mismo ang kusang magpapasimula ng deployment sa Vercel Dashboard o gamit ang `vercel --prod`.
:::

## Paano Gumagana ang Deployment {#deployment-architecture}

```mermaid
flowchart LR
    Repo["GitHub Repository\n(Root Directory: website)"] --> Build["Vercel Build Container\nnpm install + npm run build"]
    Build --> Bundle["Static Output\nwebsite/dist/"]
    Bundle --> CDN["Vercel Edge CDN\nImmutable /assets/* cache"]
    CDN --> SPA["SPA Rewrite Rule\n/(.*) -> /index.html"]
    SPA --> Domain["Live Site\n*.vercel.app o Custom Domain"]
```

Kapag binuksan ng user ang direktang link tulad ng `/fil/team-development` o `/en/features/git-workflow`, sine-serve muna ng Vercel ang mga static assets mula sa `website/dist/` at nire-route nang malinis ang URL papuntang `index.html` upang maipakita ng React Router ang eksaktong pahina nang walang `404 Not Found` error.

## Production Build at Vite Configuration {#production-build-and-vite}

Bago mag-deploy sa Vercel, tingnan muna kung paano binu-build nang lokal ang website gamit ang `website/package.json` at `website/vite.config.ts`.

### Mga Script sa `website/package.json` {#package-scripts}

| Script | Eksaktong Command | Layunin |
|---|---|---|
| `npm run dev` | `vite` | Pinatatakbo ang lokal na development server na may live reload (`http://localhost:5173`). |
| `npm run typecheck` | `tsc --noEmit` | Chine-check ang lahat ng TypeScript types sa `website/src/` nang hindi gumagawa ng output files. |
| `npm test` | `vitest run` | Pinatatakbo ang UI smoke tests, search tests, link checks, `vercel.json` checks, at 100% EN ↔ FIL parity validation. |
| `npm run build` | `tsc --noEmit && vite build` | Nagta-typecheck muna, saka gumagawa ng optimized production SPA bundle sa `website/dist/`. |
| `npm run preview` | `vite preview` | Sine-serve nang lokal ang na-build na `website/dist/` folder upang masubukan ang eksaktong production output. |

### Paliwanag sa Vite Configuration (`website/vite.config.ts`) {#vite-config-explained}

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

Ano ang ginagawa ng bawat setting:
- **`plugins: [react(), tailwindcss()]`** — Kino-compile ang React JSX/TSX at Tailwind CSS v4 utilities nang walang kumplikadong PostCSS setup.
- **`outDir: 'dist'`** — Nilalagay ang lahat ng production HTML, CSS, JS, at favicon files sa `website/dist/` (naka-gitignore ito at ina-upload ng Vercel).
- **`sourcemap: false`** — Pinapanatiling magaan at mabilis ang production bundle.
- **`manualChunks`** — Hinahati ang malalaking vendor libraries (`react-vendor`, `mermaid-vendor`, `prism-vendor`) sa hiwalay na chunks upang hindi na paulit-ulit na i-download ng browser ang hindi nagbagong code kapag nag-edit ka lang ng Markdown guide.

### Subukan ang Production Build nang Lokal {#local-production-preview}

Laging i-verify muna ang production build sa sarili mong computer bago i-push sa Vercel. Patakbuhin ang mga command na ito mula sa **repository root** (`agentic-tooling/`).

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

Upang makita sa browser ang eksaktong production build, patakbuhin ang:

```terminal
npm run preview
---output---
  ➜  Local:   http://localhost:4173/
```

Buksan ang `http://localhost:4173/` at kumpirmahing kusa itong nagre-redirect sa `/en/introduction`.

## Vercel Configuration at SPA Routing (`website/vercel.json`) {#vercel-config-and-spa-routing}

May kasama nang production-ready na `website/vercel.json` file sa repository:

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

Bakit mahalaga ang file na ito:
1. **SPA Deep-Link Routing (`rewrites`):** Gumagamit ang website ng client-side routes tulad ng `/en/team-development` at `/fil/commands-and-usage`. Kung walang `rewrites`, magbabalik ng `404` kapag ni-refresh ang browser sa kahit anong sub-page. Inuuna ng Vercel ang mga totoong static files (`/assets/*`, `/favicon.svg`) at nire-rewrite ang lahat ng ibang path papuntang `/index.html` para ma-load ito nang maayos ng React Router.
2. **Immutable Asset Caching (`headers`):** Nilalagyan ng Vite ng content hash ang bawat file sa `/assets/` (halimbawa, `index-a1b2c3d4.js`). Ang `max-age=31536000, immutable` ay nagpapabilis ng loading sa browser at Vercel CDN nang hanggang 1 taon, habang awtomatikong kinukuha ang bagong filename sa bawat deploy.
3. **Malinaw na Build Settings:** Tinitiyak ng `framework`, `buildCommand`, at `outputDirectory` na parehong sinusunod ng Vercel Dashboard at Vercel CLI ang `tsc --noEmit && vite build`.

## Environment Variables {#environment-variables}

**Walang kinakailangang Environment Variables** upang mai-build, ma-preview, o mai-deploy ang `agentic-tooling` documentation website. Lahat—Markdown content, EN/FIL UI labels, search index, at theme switcher—ay tumatakbo nang 100% client-side nang walang external API keys.

:::tip
**Pagdagdag ng Opsyonal na Environment Variables sa Hinaharap:** Kung gusto mong dagdagan ang website balang araw (halimbawa, feedback URL o public analytics ID):
1. Simulan sa `VITE_` ang pangalan ng variable na gagamitin sa browser (hal. `VITE_DOCS_FEEDBACK_URL`). Hindi isinasama ng Vite ang mga variable na walang `VITE_` prefix para sa seguridad.
2. Ilagay ito sa **Vercel Dashboard → Project Settings → Environment Variables** (piliin ang Production, Preview, at/o Development).
3. Huwag kailanman maglagay ng private secret o API token sa `VITE_*` variables—makikita ito sa pampublikong browser JavaScript.
:::

## Option A: GitHub Repository Integration (Vercel Dashboard) {#github-integration}

Ang pagkonekta ng iyong GitHub repository sa Vercel ang pinakamadaling paraan para sa mga baguhan dahil awtomatikong gumagawa ang Vercel ng preview links sa pull requests at ina-update ang live site kapag nag-merge sa production branch.

1. **I-push ang iyong repository sa GitHub** (halimbawa, `https://github.com/Keith-Poncardas/agentic-tooling`).
2. Mag-sign in sa [vercel.com](https://vercel.com) gamit ang iyong GitHub account.
3. I-click ang **Add New… → Project** at i-click ang **Import** sa tabi ng iyong `agentic-tooling` repository.
4. **NAPAKAHALAGA — I-set ang Root Directory:**
   - Sa ilalim ng **Root Directory**, i-click ang **Edit**, piliin ang **`website`**, at i-click ang **Continue**.
   - Kung hindi mo ito ise-set sa `website`, titingnan ng Vercel ang Python repository root at mabibigo dahil walang `package.json` doon.
5. **Kumpirmahin ang Build & Output Settings** (awtomatiko itong madedetect mula sa `website/vercel.json`):

| Vercel Setting | Tamang Value |
|---|---|
| **Root Directory** | `website` |
| **Framework Preset** | `Vite` |
| **Build Command** | `npm run build` |
| **Output Directory** | `dist` |
| **Install Command** | `npm install` (default) |
| **Node.js Version** | `20.x` o `22.x` *(Project Settings → General)* |

6. Iwanang blangko ang **Environment Variables**.
7. I-click ang **Deploy**.
8. Maghintay ng ~30–60 segundo habang ini-install ng Vercel ang dependencies, pinatatakbo ang `tsc --noEmit && vite build`, at inilalathala ang site sa `https://<your-project>.vercel.app`.

:::note
**Preview vs. Production Branches:** Bilang default, ang mga push sa `main` ay nagde-deploy sa **Production** URL, samantalang ang mga push sa `develop` o feature/PR branches ay gumagawa ng hiwalay na **Preview** URLs upang ma-review muna ng team bago ilabas nang live.
:::

## Option B: Pag-deploy gamit ang Vercel CLI {#vercel-cli-deployment}

Kung mas gusto mong mag-deploy nang manual mula sa terminal (tugma sa explicit at zero-auto-deploy na prinsipyo ng `atool`), gamitin ang opisyal na Vercel CLI.

### 1. Mag-install at Mag-log In {#cli-install-login}

**Windows PowerShell o macOS/Linux:**

```terminal
npm install -g vercel
vercel login
---output---
Vercel CLI 41.x
> Success! Email authentication complete.
```

### 2. Mag-deploy Muna ng Preview Build {#cli-preview-deploy}

Laging patakbuhin ang `vercel` **sa loob ng `website/` folder** (hindi sa Python repo root):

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

### 3. I-promote sa Production {#cli-prod-deploy}

Kapag nasuri mo na ang Preview URL sa browser, i-deploy na ito sa production:

```terminal
vercel --prod
---output---
✅  Production: https://agentic-tooling-docs.vercel.app
```

:::warning
Siguraduhing hindi ma-commit sa Git ang `.vercel/` folder (na ginagawa nang lokal ng `vercel`) kung lumitaw ito sa loob ng `website/.vercel/`. Idagdag ang `website/.vercel/` sa `.gitignore` kung magpapanatili ka ng lokal na CLI link.
:::

## Custom Domain Configuration {#custom-domain}

Upang gamitin ang sarili mong domain para sa documentation (halimbawa, `docs.your-domain.com` o `your-domain.com`):

1. Buksan ang iyong project sa **Vercel Dashboard → Settings → Domains**.
2. I-type ang nais mong domain (hal. `docs.example.com`) at i-click ang **Add**.
3. Buksan ang iyong DNS provider (Cloudflare, Namecheap, GoDaddy, Route 53, atbp.) at idagdag ang record na ipinapakita ng Vercel:
   - **Subdomain (`docs.example.com` — Inirerekomenda):** Magdagdag ng **`CNAME`** record na nakaturo ang `docs` → `cname.vercel-dns.com`.
   - **Apex / Root Domain (`example.com`):** Magdagdag ng **`A`** record na nakaturo ang `@` → `76.76.21.21` (o ang kasalukuyang IP na ipinapakita sa Domains panel ng Vercel).
4. Bumalik sa Vercel at hintaying lumabas ang **Valid Configuration** (karaniwang 1–10 minuto; hanggang 24 oras para sa buong DNS propagation).
5. Awtomatikong nagbibigay at nagre-renew ang Vercel ng libreng **HTTPS / SSL certificate** (Let's Encrypt) kapag na-verify na ang DNS.

## Checklist ng Post-Deployment Verification {#post-deployment-verification}

Pagkatapos ng matagumpay na deployment sa Vercel, buksan ang live URL at suriin ang bawat item sa ibaba:

| # | Ano ang Susubukan | Inaasahang Resulta |
|---|---|---|
| 1 | **Root Redirect:** Buksan ang `https://<your-domain>/` | Awtomatikong nagre-redirect sa `/en/introduction` (o sa naka-save mong `fil` preference). |
| 2 | **Deep-Link Hard Reload:** Buksan ang `/fil/team-development` at pindutin ang `Ctrl+R` / `F5` | Naglo-load nang maayos ang Filipino Team Mode page na may HTTP 200 (walang `404`). |
| 3 | **Nested Route Reload:** Buksan ang `/en/features/git-workflow` at i-reload | Naglo-load nang malinis ang Git Workflow feature guide kasama ang breadcrumbs. |
| 4 | **EN ↔ FIL Language Switcher:** I-click ang `FIL` habang nasa `/en/commands-and-usage#cmd-team` | Lumilipat agad sa `/fil/commands-and-usage#cmd-team`, nananatili ang parehong pahina at `#anchor`. |
| 5 | **Light / Dark Theme Toggle:** I-click ang theme button at i-refresh ang pahina | Maayos na nagbabago ang tema (pati Mermaid diagrams) at nananatili kahit i-reload. |
| 6 | **Search Modal (`Ctrl+K` / `Cmd+K`):** Maghanap ng `atool init` sa EN at `boundary` sa FIL | Mabilis na lumalabas ang mga resulta; ang `Enter` ay direktang pupunta sa napiling pahina. |
| 7 | **Code Copy Buttons at Terminal Output:** I-click ang **Copy** sa anumang command block | Nakokopya nang malinis sa clipboard at nagpapakita ng confirmation. |
| 8 | **Mobile Navigation:** Paliitin ang browser sa mobile size (`< 768px`) | Maayos na bumubukas at sumasara ang sidebar drawer nang walang horizontal scroll. |
| 9 | **Version Badge at GitHub Link:** I-click ang `v0.4.0` at ang GitHub icon sa header | Binubuksan ng `v0.4.0` ang `/en/changelog` (o `/fil/changelog`); binubuksan ng GitHub icon ang repository sa bagong tab. |

## Pagpapanatili at Pagdagdag ng Docs para sa Susunod na Bersyon (`v0.5.0+`) {#maintaining-and-extending-docs}

Idinisenyo ang documentation website upang madali itong mapalawak sa mga susunod na release (`v0.5.0`, `v1.0.0`, atbp.) sa apat na malinaw na hakbang:

1. **Irehistro ang ruta sa `website/src/navigation/navConfig.ts`:**
   - Magdagdag ng bagong item `{ slug: 'my-new-guide', title: { en: 'My New Guide', fil: 'Bagong Gabay' } }` sa angkop na seksyon ng sidebar.
2. **Gumawa ng magkapares na English at Filipino Markdown files:**
   - `website/src/content/en/my-new-guide.md`
   - `website/src/content/fil/my-new-guide.md`
   - Lagyan ng YAML frontmatter (`title`, `description`, `keywords`) at bigyan ang bawat `##` at `###` heading ng **magkaparehong `{#id}` anchor** sa dalawang wika (halimbawa, `## Setup {#setup}` sa EN at `## Pag-setup {#setup}` sa FIL).
3. **I-update ang version badge kapag naglabas ng bagong bersyon:**
   - I-update ang `DOC_VERSION` sa `website/src/types/docs.ts`, i-update ang `version` sa `website/package.json`, at idagdag ang bagong release notes sa `en/changelog.md` at `fil/changelog.md`.
4. **Patakbuhin ang automated quality at parity gate bago mag-commit:**

```terminal
cd website; npm run typecheck; npm test; npm run build
---output---
✓ 100% EN <-> FIL page parity, heading-ID parity, and zero broken internal links
✓ built in 4.10s
```

Kung may hindi tugmang heading anchor sa pagitan ng English at Filipino, o may `doc:<slug>` link na nakaturo sa maling pahina, agad na magfa-fail ang `npm test` at ipapakita ang eksaktong file at anchor na kailangang ayusin.

## Pag-aayos ng Problema sa Vercel Deployment {#troubleshooting-deployment}

### Nabigo ang Build: "No `package.json` Found" o "Python Project Detected" {#trouble-root-directory}
- **Sanhi:** Naiwan sa `/` (Python repository root) ang **Root Directory** sa Vercel sa halip na `website`.
- **Solusyon:** Pumunta sa **Vercel Dashboard → Settings → General → Root Directory**, palitan ng **`website`**, i-save, at i-click ang **Redeploy**.

### Nagbabalik ng Vercel `404: NOT_FOUND` Kapag Ni-refresh ang `/fil/team-development` {#trouble-spa-404}
- **Sanhi:** Nawawala ang `website/vercel.json` o hindi ito nabasa ng Vercel dahil mali ang Root Directory.
- **Solusyon:** Tiyaking nasa `website/vercel.json` ang `"rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]` at naka-set sa `website` ang Root Directory.

### Nabigo ang Build Dahil sa TypeScript Error (`tsc --noEmit`) {#trouble-typecheck}
- **Sanhi:** Pinatatakbo ng `npm run build` ang `tsc --noEmit && vite build`, kaya sadyang pinipigilan ng TypeScript error ang deployment.
- **Solusyon:** Patakbuhin ang `cd website; npm run typecheck` nang lokal, ayusin ang ipinakitang error, tiyaking pasado ang `npm test`, at i-push muli.

### Hindi Tugma ang Bersyon ng Node.js sa Vercel {#trouble-node-version}
- **Sanhi:** Kailangan ng React 19 at Vite 6 ang **Node.js 20.x o 22.x** (maaaring mabigo ang mas lumang Node 18 sa Vite/Tailwind v4 bundling).
- **Solusyon:** Sa **Vercel Dashboard → Settings → General → Node.js Version**, piliin ang **20.x** o **22.x** at mag-redeploy.

Para sa mga problema sa CLI o workflow na labas sa Vercel, tingnan ang pangunahing [Troubleshooting Guide](doc:troubleshooting) o bumalik sa [Introduction](doc:introduction).
