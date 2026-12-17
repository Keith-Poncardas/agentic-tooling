---
title: Pag-aayos ng Problema (Troubleshooting)
description: Step-by-step na solusyon para sa bawat karaniwang problema sa agentic-tooling (atool v0.6.0)—installation, Windows PowerShell quirks, PATH, config, AI agent adapters, drift at ambiguity gates, Team Mode authorization at boundaries, Git conflicts, at integration failures.
keywords: [troubleshooting, errors, windows, powershell, os error 4551, command not found, upstream_drift, exit code 2, team mode, git merge conflict, integration.md]
---

## Paano Gamitin ang Troubleshooting Guide {#overview}

Bawat problema sa ibaba ay nakaayos sa apat na malinaw na bahagi para mabilis mong makita at ma-verify ang solusyon:
1. **Mga Sintomas (Symptoms)** — ang eksaktong error o gawi na nakikita mo.
2. **Mga Posibleng Sanhi (Possible Causes)** — bakit ito nangyari.
3. **Step-by-Step na Solusyon** — eksaktong commands na ipapatakbo.
4. **Verification Steps** — paano makumpirma na ayos na talaga ang problema.

---

## 1. Hindi Nakikilala ang `atool` Command Pagkatapos Mag-install {#command-not-recognized}

- **Mga Sintomas:** Lumalabas ang `'atool' is not recognized as the name of a cmdlet...` (Windows PowerShell) o `command not found: atool` (macOS/Linux).
- **Mga Posibleng Sanhi:**
  1. Bukas na ang IDE terminal mo bago pa mag-install kaya hindi pa naka-load sa `PATH` ang `%USERPROFILE%\.local\bin` (Windows) o `~/.local/bin` (macOS/Linux).
  2. Nag-install ka gamit ang `uv tool install` nang hindi na-refresh ang shell `PATH`.
- **Step-by-Step na Solusyon:**
  1. **Windows PowerShell (inirerekomenda):** Patakbuhin ulit ang plug-and-play installer—awtomatiko nitong ina-update ang kasalukuyang terminal, User `PATH`, at PowerShell `$PROFILE`:
     ```powershell
     irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
     ```
  2. **macOS / Linux:** Idagdag ang `~/.local/bin` sa shell profile (`~/.zshrc` o `~/.bashrc`) at i-reload:
     ```bash
     export PATH="$HOME/.local/bin:$PATH"
     ```
  3. **Zero-install fallback:** Puwedeng patakbuhin ang `atool` anumang oras kahit hindi global:
     ```bash
     uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool --version
     ```
- **Verification Steps:** Magbukas ng bagong terminal at magpatakbo ng `atool --version`. Inaasahang output: `atool 0.4.0`.

## 2. Installation Failures, Kulang na Dependencies at Windows `os error 4551` {#installation-and-windows}

- **Mga Sintomas:**
  - Nawawala ang `uv` o `python` habang nag-i-install.
  - Sa ilang Windows laptop na may Application Control, nabibigo ang `uv run pytest` nang may **`os error 4551`**.
  - Nag-e-error ang PowerShell 5.1 sa mga command na pinagsama gamit ang `&&`.
- **Mga Posibleng Sanhi:**
  1. Wala pang Python `3.11+` o `uv`.
  2. Hinarang ng Windows Smart App Control / Application Control ang `uv` trampoline binary.
  3. Gumagamit ang Windows PowerShell 5.1 ng `;` sa halip na `&&`.
- **Step-by-Step na Solusyon:**
  1. I-check ang Python (`python --version` dapat `3.11+`) at i-install ang `uv` gamit ang [Mga Kailangan (Prerequisites)](doc:prerequisites).
  2. Kung makaranas ng **`os error 4551`** sa local clone, tawagin nang direkta ang Python sa loob ng `.venv`:
     ```powershell
     .\.venv\Scripts\python.exe -m agentic_tooling.cli --version
     .\.venv\Scripts\python.exe -m pytest -v
     uv run --no-sync ruff check src tests
     ```
  3. Sa Windows PowerShell 5.1, palitan ang `&&` ng `; if ($LASTEXITCODE -eq 0) { ... }`.
- **Verification Steps:** Patakbuhin ang `atool --version` (o `.\.venv\Scripts\python.exe -m agentic_tooling.cli --version`) at tiyaking exit code `0`.

## 3. Initialization at Project Structure Errors {#init-and-structure}

- **Mga Sintomas:**
  - `ProjectNotInitializedError: Could not find '.agentic/config.yaml'`
  - `Project already initialized at '...'`
  - `Pass either a target directory OR --here, not both.`
- **Mga Posibleng Sanhi:**
  1. Nagpatakbo ka ng `atool status` / `atool roadmap` sa labas ng initialized project folder.
  2. Nagpatakbo ka ng `atool init` sa folder na may `.agentic/config.yaml` na.
- **Step-by-Step na Solusyon:**
  1. I-check ang kasalukuyang folder (`pwd` / `Get-Location`) at lumipat sa project root (`cd`).
  2. Para sa bagong folder, gamitin ang `atool init my-app`. Para sa kasalukuyang folder, `atool init --here` (o `atool migrate` kung may existing code na).
  3. Kung initialized na at gusto mo ng mas bagong core skills, gumamit ng `atool upgrade` sa halip na `atool init --force`.
- **Verification Steps:** Patakbuhin ang `atool status` sa project root at tiyaking lumalabas ang summary panel nang walang error.

## 4. Environment Configuration at Invalid na `config.yaml` {#config-errors}

- **Mga Sintomas:** `ConfigError` sa pagtakbo ng `atool`, o nilalaktawan ng `atool verify` ang tests mo.
- **Mga Posibleng Sanhi:**
  1. Typo o maling indentation sa mano-manong edit ng `.agentic/config.yaml` (hal., `workflow.mode: solo`).
  2. Blangko (`""`) ang `commands.test` / `commands.lint` dahil custom ang script ng project.
- **Step-by-Step na Solusyon:**
  1. Tingnan ang config gamit ang `atool config show`.
  2. Ayusin ang keys gamit ang `atool config set` (may built-in validation ito):
     ```bash
     atool config set workflow.mode individual
     atool config set commands.test "npm test"
     ```
  3. Patakbuhin ang `atool upgrade` kung kulang ang bagong v0.4.0 defaults sa lumang config.
- **Verification Steps:** Patakbuhin ang `atool config show` at `atool verify` at kumpirmahing exit code `0`.

## 5. AI Agent Integration at Nawawalang Slash Commands {#ai-agent-issues}

- **Mga Sintomas:** Hindi lumalabas ang `/agentic-context` o `/agentic-team` sa `/` autocomplete ng AI IDE mo, o nawala ang in-edit mo sa `.agents/rules/`.
- **Mga Posibleng Sanhi:**
  1. Wala sa `agents.enabled` ng `.agentic/config.yaml` ang IDE adapter mo.
  2. Binabasa ng Standalone Antigravity IDE ang `.agents/workflows/*.md` (Unix LF), na nililikha ng `atool sync`.
  3. Direktang in-edit ang generated adapter file sa halip na `.agentic/custom/`.
- **Step-by-Step na Solusyon:**
  1. I-enable ang IDE adapter mo at mag-sync:
     ```bash
     atool config set agents.enabled "antigravity,claude,cursor"
     atool sync
     ```
  2. I-reload ang AI IDE window para mabasa ulit ang `.agents/workflows/`, `.claude/commands/`, o `.cursor/commands/`.
  3. Ilipat ang sarili mong rules/skills sa `.agentic/custom/` at patakbuhin ang `atool sync`.
- **Verification Steps:** Patakbuhin ang `atool skill list` at tiyaking kumpleto ang 14 na `/agentic-*` skills; siguraduhing nasa disk ang `.agents/workflows/agentic-team.md` kapag enabled ang `antigravity`.

## 6. Nabigong Specification Approval at Open Questions Gate {#spec-and-ambiguity-gates}

- **Mga Sintomas:** Nabibigo ang `atool approve project-context`, `atool approve spec FEAT-001`, o `atool approve contract auth-api` dahil `unresolved Open Questions & Ambiguities`.
- **Mga Posibleng Sanhi:** May natitira pang unchecked `- [ ]` checkbox sa `## Open Questions & Ambiguities` (o `## 5. Open Questions & Ambiguities` sa contracts).
- **Step-by-Step na Solusyon:**
  1. Patakbuhin ang `/agentic-grill <ID>` (o `/agentic-grill` para sa `project-context.md`) sa AI agent mo.
  2. Sagutin lahat ng open questions hanggang maalis lahat ng `- [ ]` at mapalitan ng `None — all ambiguities resolved.`
  3. Patakbuhin ulit ang `atool approve <artifact> [id]`.
- **Verification Steps:** Patakbuhin ang `atool check --phase implement --spec <ID> --json` at tiyaking `"exit_code": 0` at `"findings": []`.

## 7. Kulang na Project Context o `upstream_drift` (Exit Code `2`) {#missing-context-and-drift}

- **Mga Sintomas:** Exit code `2` ang `atool check` at nagre-report ng `missing_artifact`, `unapproved_prerequisite`, o `upstream_drift`.
- **Mga Posibleng Sanhi:**
  1. Sinubukan mong mag-`/agentic-roadmap` o `/agentic-spec` bago ma-approve ang `docs/context/project-context.md`.
  2. Binago mo ang `project-context.md`, `docs/database/architecture.md`, `docs/team/architecture-map.yaml`, o isang contract matapos ma-approve ang downstream docs.
- **Step-by-Step na Solusyon:**
  1. Tingnan ang eksaktong detalye: `atool check --json`.
  2. Kung kulang o `draft` pa ang `project-context.md`, tapusin ang `/agentic-context` → `/agentic-grill` → `atool approve project-context`.
  3. Kung sadya ang Day-2 edit na nagdulot ng `upstream_drift`, i-approve muli ang binagong upstream doc at i-sync ang hashes:
     ```bash
     atool approve project-context
     atool roadmap sync-hashes --include-active-specs
     ```
- **Verification Steps:** Patakbuhin ang `atool check --json` at tiyaking `exit_code: 0` at walang findings.

## 8. Feature Dependency Conflicts at Sequential Lock {#dependency-conflicts}

- **Mga Sintomas:**
  - Nabibigo ang `atool roadmap start FEAT-002` dahil `Sequential mode active: spec(s) FEAT-001 are already IN PROGRESS`.
  - O dahil sa `unmet dependencies` / `Circular specification dependency detected`.
- **Mga Posibleng Sanhi:**
  1. Isa lang na active feature spec ang pinapayagan sa Individual Mode bilang default.
  2. Hindi pa `IMPLEMENTED` ang upstream `depends_on` spec (o wala pang approved shared contract sa Team Mode).
  3. Nag-ikot (cycle) ang `depends_on` ng dalawang spec sa `docs/roadmap/roadmap.yaml`.
- **Step-by-Step na Solusyon:**
  1. Tapusin muna ang active feature, o gamitin ang `/agentic-fix` (awtomatikong lumulusot ang `FIX-*` sa sequential lock).
  2. Sa Team Mode parallel work, gumawa at mag-approve ng shared contract sa pagitan ng provider at consumer (`atool team contract new` → `atool approve contract <id>`), tapos i-check gamit ang `atool team deps <spec-id>`.
  3. Ayusin ang circular `depends_on` sa `docs/roadmap/roadmap.yaml` at patakbuhin ang `atool roadmap validate`.
- **Verification Steps:** Patakbuhin ang `atool roadmap validate` at `atool roadmap next` (o `atool team deps <spec-id>` sa Team Mode).

## 9. Team Mode Assignment, Identity at Boundary Violations {#team-mode-issues}

- **Mga Sintomas:**
  - Exit code `2` ang `atool team my-work` (`Active developer unresolved`).
  - Nabibigo ang `atool team assign` dahil nagpapatong ang `paths` o `db_schemas`.
  - Nagbababala ang `atool team check` ng `shared_resource_unauthorized_edit` o `other_developer_boundary_violation`.
- **Mga Posibleng Sanhi:**
  1. Hindi tugma ang `git config user.email` mo sa alinmang `email` sa `docs/team/roster.yaml`.
  2. Nagpapatong ang file globs o DB tables ng dalawang module o spec.
  3. Nag-edit ang isang `developer` sa read-only `shared_resources` path o files ng ibang developer.
- **Step-by-Step na Solusyon:**
  1. Irehistro ang sarili sa roster o i-set ang identity nang direkta:
     ```powershell
     $env:ATOOL_DEVELOPER="bob"
     atool team whoami
     ```
  2. Patakbuhin ang `atool team validate` para makita ang bawat overlap, ayusin ang `docs/team/architecture-map.yaml`, at mag-`atool approve architecture-map`.
  3. Ibalik ang unauthorized edits sa shared/other-owner files, makipag-ugnayan sa `shared-owner` / `lead` o gumawa ng `foundation_spec`, at mag-recheck.
- **Verification Steps:** Patakbuhin ang `atool team validate` at `atool team check <spec-id> --context verify` — dapat parehong exit `0`.

## 10. Git Guard-Rail at Merge Conflict Errors {#git-and-merge-conflicts}

- **Mga Sintomas:**
  - Nabibigo ang `atool git start` (`dirty_working_tree`).
  - Nabibigo ang `atool git push` (`missing_remote`).
  - Nag-a-abort ang `atool git merge` dahil sa conflict.
  - Ayaw magpatuloy ng `atool git release` nang walang `--confirm-prod`.
- **Mga Posibleng Sanhi:** May uncommitted edits sa working tree, local-only ang repo (walang `origin`), may overlapping lines ang dalawang branch, o production-branch safety guard.
- **Step-by-Step na Solusyon:**
  1. Patakbuhin ang `atool git status` para makita ang repo mode at dirty files.
  2. Mag-commit (`atool git commit`) o `git stash` bago lumipat ng branch.
  3. Para sa local-only repos, huwag munang gumamit ng `--push` hanggang magdagdag ng remote (`git remote add origin <url>`).
  4. Kapag may merge conflict (ligtas na nag-`git merge --abort` ang `atool` kaya walang nawalang gawa), mag-pull/rebase nang mano-mano, ayusin ang conflict markers sa editor, mag-test, at ulitin ang `atool git merge`.
  5. Mag-preview muna gamit ang `atool git release --dry-run` bago magpasa ng `--confirm-prod`.
- **Verification Steps:** Patakbuhin ang `atool git preflight --require-clean` at tiyaking `Git preflight passed`.

## 11. Integration Gate Failures (`atool team integrate`) {#integration-failures}

- **Mga Sintomas:** Nabibigo ang `atool team integrate FEAT-002` dahil `missing integration.md`, `still has unchecked '[ ]' criteria`, `upstream dependencies not yet completed/integrated`, o `configured checks failed`.
- **Mga Posibleng Sanhi:** `IN PROGRESS` pa ang upstream spec, kulang o may unchecked `[ ]` pa ang `specs/<id>-<slug>/integration.md`, may contract `upstream_drift`, o bumagsak ang tests matapos pagsamahin ang features.
- **Step-by-Step na Solusyon:**
  1. I-check sa `atool team board` na lahat ng upstream `depends_on` specs ay `IMPLEMENTED` o `INTEGRATION COMPLETED`.
  2. Gumawa o kumpletuhin ang `specs/<id>-<slug>/integration.md` na may verified `[x]` cross-feature at contract test evidence (zero `[ ]`).
  3. Ayusin ang anumang contract drift (`atool check --phase verify --spec <id>`) at tiyaking pasado ang `atool verify <id>`.
  4. Patakbuhin ulit ang `atool team integrate <id>`.
- **Verification Steps:** Patakbuhin ang `atool team board` at kumpirmahing `Integration Completed` (`INTEGRATION COMPLETED`) ang feature at na-update ang `docs/team/BOARD.md`.

## 12. Team Mode Authorization at Role Blocks (`exit 1`) {#team-authorization-errors}

- **Mga Sintomas:**
  - Nabibigo na may `exit 1` ang mutating commands (`atool roadmap add|start|complete`, `atool approve`, `atool team assign|preset|member`) dahil sa `identity_unresolved`, `missing_lead`, `spec_unassigned`, `spec_owned_by_other`, `lead_only_action`, `lead_only_completion`, o `force_requires_lead`.
  - Nabibigo ang `atool roadmap validate` dahil wala sa `docs/team/roster.yaml` ang `owner` ng isang spec.
- **Mga Posibleng Sanhi:**
  1. Walang tugmang entry sa `docs/team/roster.yaml` ang `ATOOL_DEVELOPER` o `git config user.email` (read-only lang ang `--dev`).
  2. Sinubukan ng Developer ang aksyong para lang sa Lead (paggawa ng feature, pag-approve, pagpalit ng preset/roster, o paggamit ng `--force`) o sinubukang galawin ang unassigned / ibang developer's spec.
  3. Naka-enable ang `workflow.team.lead_only_completion: true` (`strict` preset) kaya Lead lang ang puwedeng mag-finalize ng completion/integration.
- **Step-by-Step na Solusyon:**
  1. I-set ang Git email (`git config user.email "you@company.dev"`) o `ATOOL_DEVELOPER`, tapos i-verify gamit ang `atool team whoami` at `atool team validate-roster`.
  2. Tingnan ang sarili mong authorized work queue gamit ang `atool roadmap next` at `atool team my-work`.
  3. Hilingin sa Lead Developer na i-assign ang spec (`atool team assign <SPEC-ID> --owner <your-id>`) o i-finalize ang completion kapag `lead_only_completion: true`.
- **Verification Steps:** Patakbuhin ang `atool team authorize spec.implement --spec <SPEC-ID> --json` at tiyaking `allowed: true` (`exit 0`).
