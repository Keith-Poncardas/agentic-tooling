---
title: Opsyonal na Git Workflow at Release Management
description: Kumpletong 9-part guide sa opt-in Git guard rails (atool git at /agentic-git)—preflight checks, protected production branches, Conventional Commits, SemVer releases, CHANGELOG syncing, conflict-safe merges, local-only safety, at zero auto-deploy.
keywords: [git workflow, atool git, agentic-git, gitflow, github-flow, conventional commits, semver, release, merge, deploy-prep, preflight]
---

## 1. Ano ang Ginagawa Nito {#what-it-does}

Ang **Optional Git Workflow at Release Management** (`atool git` + `/agentic-git`) ay isang opt-in safety engine (`workflow.git.enabled: true`) na gumagabay sa developers at AI coding agents mula sa paggawa ng branch hanggang sa Semantic Versioning releases:

- **Preflight at Status (`atool git status`, `atool git preflight`):** Chine-check kung may Git, kung Git repo ba ang folder, kung may initial commit na, kung malinis ang working tree, kung naka-detached HEAD o nasa production branch, at kung `local-only` o `remote-connected` ang repository.
- **Protected Branching (`atool git init-branches`, `atool git start`):** Suportado ang `gitflow` (`main` + `develop`) at `github-flow` (`main` lang), gumagawa ng standardized na `feature/*`, `fix/*`, `refactor/*`, at `hotfix/*` branches mula sa tamang base (`hotfix` ay laging galing sa `main`), at hinaharang ang paglipat kapag may uncommitted changes.
- **Conventional Commits (`atool git commit`):** Nagva-validate ng `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf` (kasama ang opsyonal na scope, body, `--breaking`), nagpapatakbo ng magaan na lint/typecheck pre-commit checks, at hinaharang ang direktang commit sa `main`.
- **Safe Merges, SemVer Releases at Guarded Push (`atool git version`, `atool git merge`, `atool git release`, `atool git push`):** Nagpapatakbo ng full `atool verify` checks bago mag-merge/release, ligtas na nag-a-abort sa merge conflicts nang walang nawawalang gawa, nagba-back-merge ng hotfix sa `develop`, nag-a-update ng version files at `CHANGELOG.md`, gumagawa ng `vMAJOR.MINOR.PATCH` tags (at `-alpha`/`-beta`/`-rc` pre-releases sa `develop`), at humihingi ng `--confirm-prod` para sa `main`.
- **Opt-In Deployment Prep (`atool git deploy-prep`):** Nagve-verify ng branch separation, release tags, at checks—**hindi kailanman nag-o-auto-deploy** maliban kung sadyang may `--deploy` (at `--confirm-prod` sa `prod`) at naka-configure ang `commands.deploy_dev` / `commands.deploy_prod`.

## 2. Bakit Ito Nilikha {#why-it-exists}

Madalas magkamali sa Git ang beginners pati ang autonomous AI agents: diretsong nagko-commit ng hilaw na code sa `main`, nagsusulat ng malabong `"fix stuff"` commit messages, nagpu-push kahit local-only ang repo, nakakalimot mag-test bago mag-merge, o aksidenteng nakakapag-deploy sa production.

Binalot ng Optional Git Workflow ang bawat delikadong Git action sa deterministic guard rails at kino-compile ang dynamic **`git-workflow` rule** sa lahat ng enabled AI adapters kapag `workflow.git.enabled: true`.

## 3. Kailan Ito Gagamitin {#when-to-use}

- Kapag gusto mo ng malinis na Conventional Commits, awtomatikong SemVer calculation, `CHANGELOG.md` generation, at protektadong `main` / `develop` branches.
- Sobrang bagay kasama ng **Team Mode (v0.4.0)**—kapag naka-`true` ang `workflow.git.enabled` at `workflow.team.auto_branch_per_feature`, awtomatikong gumagawa ng hiwalay na feature branch tuwing magpapatakbo ng `atool roadmap start <spec-id>`.
- Gumagana nang maayos sa **local-only repos** (wala pang GitHub remote) at **remote-connected repos** (may `origin` at opsyonal na `merge_mode: pr` gamit ang `gh` CLI).

## 4. Paano Gamitin Step by Step {#step-by-step}

1. **I-enable ang module** (sa `atool init --git-workflow` o gamit ang `atool config set`):
   ```bash
   atool config set workflow.git.enabled true
   ```
   *(Awtomatikong kino-compile ang dynamic `git-workflow` rule sa lahat ng enabled AI adapters.)*
2. **I-initialize ang `develop` branch** (kung `strategy: gitflow` ang gamit):
   ```bash
   atool git status
   atool git init-branches
   ```
3. **Magsimula ng malinis na work branch** (huwag mag-code nang direkta sa `main`):
   ```bash
   atool git start feature user-profile
   ```
4. **Mag-commit gamit ang Conventional Commits + pre-commit checks** (o patakbuhin ang `/agentic-git` sa AI agent para ito ang mag-draft ng commit message mula sa diff mo):
   ```bash
   atool git commit -m "feat(users): add profile bio editor" --all
   ```
5. **Mag-merge nang ligtas na may full verification gate:**
   ```bash
   atool git merge --delete-branch
   ```
6. **I-preview at gumawa ng SemVer release:**
   ```bash
   atool git version
   # Pre-release sa develop:
   atool git release --pre rc
   # Production release sa main (kailangan ng explicit --confirm-prod):
   atool git release --confirm-prod
   ```
7. **Guarded push at opsyonal na deployment prep:**
   ```bash
   atool git push --tags
   atool git deploy-prep --env prod
   ```

## 5. Mga Kailangang Input {#required-inputs}

- Naka-install at naka-initialize ang Git sa repository (`git --version`), at may kahit isang initial commit bago mag-branch o mag-release.
- `workflow.git.enabled: true` sa `.agentic/config.yaml` (plus ang napiling `strategy`: `gitflow` o `github-flow`, at `merge_mode`: `local` o `pr`).
- Explicit `--confirm-prod` flag tuwing magme-merge, magre-release, o magde-deploy sa `main`.

## 6. Inaasahang Output {#expected-outputs}

- Standardized na mga branch (`feature/*`, `fix/*`, `refactor/*`, `hotfix/*`—o custom prefixes mula sa `.agentic/config.yaml`).
- Validated Conventional Commit history.
- Updated version files (`pyproject.toml`, `package.json`, `Cargo.toml`, `VERSION`, o explicit `version_files`), updated `CHANGELOG.md`, at annotated `vX.Y.Z` Git tags.
- Dynamic `git-workflow` rule sa lahat ng enabled adapters (at awtomatikong tatanggalin kung ibalik sa `false` ang `workflow.git.enabled`).

## 7. Halimbawa ng Paggamit {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: I-check ang repository mode at i-compute ang susunod na SemVer version mula sa Conventional Commits
atool git status
atool git version
---output---
╭─────────────────────────── atool git status ───────────────────────────╮
│ • Git Workflow Module: enabled                                         │
│ • Strategy: gitflow (prod: main, dev: develop, merge mode: local)      │
│ • Repository Mode: remote-connected (commits: yes)                     │
│ • Current Branch: develop | Working Tree: clean                        │
│ • Remotes: origin -> https://github.com/acme/teampulse.git             │
╰────────────────────────────────────────────────────────────────────────╯
╭────────────────────────── atool git version ───────────────────────────╮
│ • Current Version: 0.3.0 (tag: v0.3.0)                                 │
│ • Recommended Bump: minor (4 commit(s) analyzed)                       │
│ • Next Version: 0.4.0 (tag: v0.4.0)                                    │
│ • Version Files Detected: pyproject.toml                               │
╰────────────────────────────────────────────────────────────────────────╯
```

## 8. Mga Karaniwang Pagkakamali {#common-mistakes}

- **Direktang pagde-develop sa `main`:** Hinaharang ng `atool git commit` ang unguarded commits sa production branch. Laging gumawa muna ng branch gamit ang `atool git start <feature|fix|refactor|hotfix> <name>`.
- **Pagsubok mag-push sa local-only repository:** Agad magbababala ang `atool git push` at `--push` kapag walang `origin` sa halip na maglabas ng nakakalitong raw Git error. Magdagdag muna ng remote (`git remote add origin <url>`) o huwag gumamit ng `--push` habang local lang.
- **Pag-aakalang nag-o-auto-deploy ang `atool git release`:** Sadya itong naka-off (`workflow.git.deploy.auto_deploy: false`). Hindi kailanman magde-deploy ang `atool` maliban kung naka-set ang `commands.deploy_prod` at sadyang ipinasa ang `--deploy --confirm-prod`.

## 9. Pag-aayos ng Problema (Troubleshooting) {#troubleshooting}

| Sintomas | Posibleng Sanhi | Solusyon |
|---|---|---|
| Ayaw gumawa ng branch ng `atool git start` (`dirty_working_tree`) | May uncommitted staged, unstaged, o untracked files sa repo. | I-commit muna (`atool git commit`) o i-stash (`git stash`) bago lumipat ng branch. |
| Nag-abort ang `atool git merge` dahil sa conflict | Parehong binago ng dalawang branch ang parehong linya; ligtas na nag-abort ang `atool` nang walang naburang file. | I-pull/rebase nang mano-mano ang target branch, ayusin ang conflict markers sa editor, mag-test, tapos ulitin ang `atool git merge`. |
| Nabigo ang `atool git release` dahil kulang ang `--confirm-prod` | Gumagawa ka ng production release sa `main`, na kailangan ng explicit confirmation. | Mag-preview muna gamit ang `atool git release --dry-run`, tapos patakbuhin ulit nang may `--confirm-prod`. |
