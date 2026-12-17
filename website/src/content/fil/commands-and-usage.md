---
title: Mga Command at CLI Reference
description: Kumpleto at source-verified na CLI reference para sa bawat atool v0.6.0 command, subcommand, argument, flag, exit code, halimbawa, expected output, at karaniwang error—sinuri nang direkta sa src/agentic_tooling/commands/*.py.
keywords: [cli reference, commands, atool init, atool migrate, atool sync, atool upgrade, atool status, atool brief, atool check, atool approve, atool verify, atool config, atool roadmap, atool team, atool skill, atool memory, atool git, exit codes]
---

## Global Options at Exit Codes {#global-options}

Lahat ng `atool` command ay tumatakbo nang lokal sa purong Python nang **walang LLM API calls** at sumusuporta sa `--json` para sa structured machine-readable output (ginagamit ng AI coding agents at CI scripts).

- **Tingnan ang installed version:** `atool --version` (o `atool -V`) → nagpapakita ng `atool 0.4.0`.
- **Tingnan ang built-in help ng kahit anong command:** `atool --help` o `atool <group> <command> --help`.

| Exit Code | Constant | Kahulugan |
|---|---|---|
| `0` | `EXIT_OK` | Nagtagumpay ang command nang walang blocking findings. |
| `1` | `EXIT_ERROR` | Validation error, hindi pa initialized ang project, bagsak na checks, strict boundary violation, o tinanggihang operasyon. |
| `2` | `EXIT_WARN` | Non-fatal warning, unapproved prerequisite gate, natitirang ambiguity, upstream SHA-256 drift, o `warn`-mode boundary finding. |

---

## 1. Project Setup, Sync at Configuration {#setup-and-config}

### `atool init` {#cmd-init}

I-initialize ang bago o existing folder na may `.agentic/`, `docs/`, `specs/`, at compiled AI agent adapters.

- **Syntax:** `atool init [TARGET_DIR] [OPTIONS]`
- **Required:** Alinman sa `TARGET_DIR` (pangalan ng bagong folder) **o** `--here` (kasalukuyang folder; ligtas sa brownfield). Hindi puwedeng pareho.
- **Options:**
  - `--here` — Mag-initialize sa loob ng kasalukuyang folder.
  - `--agent, -a TEXT` *(puwedeng ulitin o comma-separated)* — Target AI agents (`antigravity`, `claude`, `cursor`, `copilot`, `gemini`; default: `antigravity,claude`).
  - `--no-db` — I-disable ang Phase 4a database workflow.
  - `--no-design` — I-disable ang Phase 4b UI/UX design workflow.
  - `--design-skill TEXT` — Preferred external o custom design skill name.
  - `--branch-per-spec` — Awtomatikong gumawa ng Git branch sa `atool roadmap start`.
  - `--git-workflow` — I-enable ang Optional Git Workflow rules (`workflow.git.enabled: true`).
  - `--mode TEXT` — Development mode: `individual` *(default)* o `team`.
  - `--team` — Shortcut para sa `--mode team` (nag-i-scaffold din ng `docs/team/`).
  - `--team-preset TEXT` — Team Mode governance preset: `lite` *(default)*, `standard`, o `strict`.
  - `--no-git` — Laktawan ang `git init`.
  - `--non-interactive, -y` — Tanggapin ang defaults/flags nang walang tanong.
  - `--force` — I-overwrite ang existing `.agentic/config.yaml`.
  - `--json` — Maglabas ng structured JSON.
- **Karaniwang errors:** Sabay na pagpasa ng `TARGET_DIR` at `--here`; pagtakbo sa initialized folder nang walang `--force` (`atool upgrade` ang gamitin); sabay na `--mode individual` at `--team`.

```terminal
# shell: PowerShell / Bash
# caption: Mag-initialize ng bagong TypeScript/React project sa Individual Mode
atool init my-web-app --agent antigravity,claude -y
---output---
╭────────────────────────────── atool init ───────────────────────────────╮
│ Initialized agentic environment in C:/projects/my-web-app               │
│ • Development mode: individual                                          │
│ • Agents enabled: generic, antigravity, claude                          │
│ • Core assets installed: 29                                             │
│ • Skills compiled: 14 (/agentic-context, ..., /agentic-verify)          │
╰─────────────────────────────────────────────────────────────────────────╯
```

### `atool migrate` {#cmd-migrate}

I-scan ang existing (brownfield) codebase, i-initialize nang ligtas ang `.agentic/`, at i-snapshot nang verbatim ang legacy docs sa `docs/context/raw-requirements.md`.

- **Syntax:** `atool migrate [OPTIONS]`
- **Options:**
  - `--from, -f TEXT` *(puwedeng ulitin)* — Legacy PRD/README/doc path(s) na isa-snapshot nang verbatim (idempotent deduplication).
  - `--scan-only` — Suriin ang repository at ipakita ang scan report nang walang binabagong file.
  - `--agent, -a TEXT` — I-override ang auto-recommended AI agents.
  - `--db` / `--no-db` — Sapilitang i-enable o i-disable ang Phase 4a (mutually exclusive).
  - `--design` / `--no-design` — Sapilitang i-enable o i-disable ang Phase 4b (mutually exclusive).
  - `--design-skill TEXT` — Preferred design skill name.
  - `--git-workflow` — I-enable ang Optional Git Workflow (`workflow.git.enabled: true`).
  - `--mode TEXT` / `--team` — Piliin ang `individual` *(default)* o `team`.
  - `--team-preset TEXT` — Team Mode governance preset: `lite` *(default)*, `standard`, o `strict`.
  - `--no-git`, `--non-interactive, -y`, `--json`.
- **Karaniwang errors:** Sabay na `--db` at `--no-db`; maling `--from` file path.

### `atool sync` at `atool upgrade` {#cmd-sync-upgrade}

- **`atool sync [--upgrade|-u] [--force] [--json]`:** Kino-compile ang `.agentic/core/` + `.agentic/custom/` + dynamic rules (`design-preferences`, `git-workflow`, `team-workflow`) sa lahat ng enabled AI adapters, ina-update ang managed `ATOOL:BEGIN/END` blocks, at nililinis ang orphaned files. Ang `--upgrade` ay katumbas ng `atool upgrade`.
- **`atool upgrade [--force] [--json]`:** Ligtas na nagdadagdag ng kulang na config defaults sa `.agentic/config.yaml`, nag-a-upgrade ng hindi binagong files sa `.agentic/core/`, gumagawa ng `.new` sidecars kapag may local conflict (maliban kung may `--force`), at awtomatikong nagpapatakbo ng `atool sync`.

### `atool config show | get | set` {#cmd-config}

- **`atool config show [--json]`:** Ipinapakita ang buong validated `.agentic/config.yaml`.
- **`atool config get <KEY> [--json]`:** Binabasa ang isang dotted key (hal., `atool config get workflow.mode`).
- **`atool config set <KEY> <VALUE> [--sync/--no-sync] [--json]`:** Binabago ang dotted key (booleans: `true`/`false`; lists: comma-separated, hal., `antigravity,claude,cursor`) at awtomatikong nag-`atool sync` para sa `agents.*`, `workflow.*`, at `project.*`.

---

## 2. Context, Approval Gates at Verification {#gates-and-verify}

### `atool status` {#cmd-status}

- **Syntax:** `atool status [--json]`
- **Gawi:** Ipinapakita ang enabled agents, database/design status, `status`/`version`/SHA-256 hash ng bawat workflow artifact, progreso ng roadmap phases, active `IN PROGRESS` specs, at anumang gate/drift findings.

### `atool brief` {#cmd-brief}

- **Syntax:** `atool brief [--memory-limit INT] [--json]`
- **Options:** `--memory-limit` (`1`–`100`, default `10`) para sa bilang ng recent memory entries bawat category.
- **Gawi:** Zero-LLM context manifest para sa Day-2 skills—nagbabalik ng canonical doc status, roadmap counts, `next_ids`, recent `.agentic/memory/` entries, `recommended_read_order`, `drift_findings`, at (sa Team Mode) nakalakip na `team` digest.

### `atool check` {#cmd-check}

- **Syntax:** `atool check [--phase|-p PHASE] [--spec|-s ID] [--json]`
- **Valid `--phase` values:** `context`, `grill`, `db`, `design`, `roadmap`, `spec`, `plan`, `implement`, `verify`, `feature`, `fix`.
- **Gawi:** Chine-check ang prerequisite approval gates, natitirang `## Open Questions & Ambiguities`, at upstream SHA-256 drift (kasama ang `architecture-map.yaml` at `docs/team/contracts/*.md` sa Team Mode). Exit `0` kapag malinis, `2` kapag may unapproved o drifted prerequisite.

### `atool approve` {#cmd-approve}

- **Syntax:** `atool approve <ARTIFACT> [TARGET_ID] [--force] [--json]`
- **Valid `ARTIFACT` values:** `project-context`, `database`, `design`, `roadmap`, `architecture-map`, `contract`, `spec`, `fix`, `batch`.
- **Required `TARGET_ID`:** Kailangan para sa `spec`, `fix`, `batch`, at `contract` (hal., `atool approve spec FEAT-015`, `atool approve contract auth-session-v1`).
- **Gawi:** Deterministikong hinaharang ang approval kapag may unchecked `- [ ]` pa sa `## Open Questions & Ambiguities` (maliban kung may `--force`). Nagtatatak ng `status: approved`, nagtataas ng `version`, at nagre-record ng `upstream_hashes`.

### `atool verify` {#cmd-verify}

- **Syntax:** `atool verify [SPEC_ID] [--json]`
- **Gawi:** Pinapatakbo ang bawat nakatakdang command sa `.agentic/config.yaml` sa eksaktong order: `commands.test` → `commands.lint` → `commands.typecheck` → `commands.build`. Ang blangkong command ay `skipped`. Exit `0` kung lahat pasado, `1` kung may bumagsak.

```terminal
# shell: PowerShell / Bash
# caption: Patakbuhin ang configured test at lint checks para sa isang spec
atool verify FEAT-015
---output---
                         atool verify (FEAT-015)
┏━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━┓
┃ Check     ┃ Command                   ┃ Status  ┃ Duration ┃
┡━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━┩
│ test      │ uv run pytest             │ PASSED  │ 107.4s   │
│ lint      │ uv run ruff check src ... │ PASSED  │ 0.11s    │
│ typecheck │ (not configured)          │ SKIPPED │ -        │
│ build     │ (not configured)          │ SKIPPED │ -        │
└───────────┴───────────────────────────┴─────────┴──────────┘
```

---

## 3. Roadmap Lifecycle (`atool roadmap`) {#cmd-roadmap}

Lahat ng pagbabago ay sa `docs/roadmap/roadmap.yaml` (single source of truth), nagva-validate ng DAG acyclicity, nagro-roll up ng phase statuses, at awtomatikong nire-render ang `docs/roadmap/ROADMAP.md`.

| Subcommand | Syntax at Key Options | Gawi at Karaniwang Errors |
|---|---|---|
| `validate` | `atool roadmap validate [--json]` | Chine-check ang schema, unique IDs, valid statuses, collaborative fields (`owner`, `priority`, `coordination`, `parallelizable`, `conflict_risks`), roster owner check sa Team Mode, at walang circular dependencies (`depends_on`). |
| `render` | `atool roadmap render [--json]` | Nagva-validate muli, nagko-compute ng phase rollups, at nire-regenerate ang `docs/roadmap/ROADMAP.md` (may Lead + per-Developer tables, unassigned backlog, at conflict-risk map sa Team Mode). |
| `next` | `atool roadmap next [--dev ID] [--json]` | Ipinapakita ang susunod na eligible `PLANNED` spec. Sa Team Mode, naka-filter lang sa authorized assigned specs ng developer (kita ng Lead ang buong team queue + unassigned backlog; exit `2` kung unresolved). |
| `start` | `atool roadmap start <SPEC_ID> [--allow-parallel] [--force] [--json]` | Minamarkahang `IN PROGRESS`, gumagawa ng `specs/<id>-<slug>/`, at nag-o-auto-branch kung naka-configure. Sa Team Mode, ipinapatupad ang owner/Lead authorization (walang `--force` bypass para sa Developer). |
| `add` | `atool roadmap add --kind <feature\|fix> --title TEXT [-o OBJECTIVE] [-p PHASE] [--phase-title TEXT] [--phase-milestone TEXT] [-d DEP]... [-c CRITERIA]... [--owner DEV] [--priority critical\|high\|medium\|low] [--coordination independent\|coordinated] [--parallelizable\|--no-parallelizable] [--coordination-notes TEXT] [--conflict-risk TEXT]... [--start] [--allow-parallel] [--json]` | Gumagawa ng susunod na `FEAT-NNN` o `FIX-NNN` (Lead-only sa Team Mode maliban sa draft-only fixes kapag `allow_dev_bug_draft: true`). Ang `--owner` sa Team Mode ay nagse-sync ng `docs/team/features/<spec-id>.yaml`. |
| `block` | `atool roadmap block <SPEC_ID> --reason|-r TEXT [--json]` | Minamarkahang `BLOCKED` na may malinaw na `blocked_reason`. Mabibigo kung walang `--reason`. |
| `supersede` | `atool roadmap supersede <SPEC_ID> --by <NEW_ID> [--json]` | Minamarkahang `SUPERSEDED` habang iniingatan ang history. Mabibigo kung wala ang `<NEW_ID>` o pareho ito sa `<SPEC_ID>`. |
| `complete` | `atool roadmap complete <SPEC_ID> [--force] [--json]` | Chine-check na ang `specs/<id>/verification.md` ay may `>=1` `[x]` at `0` `[ ]`, tapos minamarkahang `IMPLEMENTED` (o `PENDING INTEGRATION` sa Team Mode kapag connected at naka-on ang `require_integration_gate`). |
| `sync-hashes` | `atool roadmap sync-hashes [--include-active-specs] [--json]` | Ina-update ang upstream SHA-256 hashes sa `roadmap.yaml` (at opsyonal na `PLANNED`/`IN PROGRESS` specs) nang hindi ginagalaw ang historical `IMPLEMENTED` specs. |

---

## 4. Team Mode (`atool team`, v0.6.0) {#cmd-team}

Pamahalaan ang Individual vs Team Mode, progressive presets (`lite` | `standard` | `strict`), collaboration guidelines, roster, boundaries, contracts, dependencies, guards, board, at integration gates.

| Subcommand | Syntax at Key Options | Gawi |
|---|---|---|
| `status` | `atool team status [--dev ID] [--json]` | Ipinapakita ang mode (`individual`\|`team`), aktibong `preset`, governance toggles, estado ng `docs/team/guidelines.md`, dami ng miyembro sa roster, buod ng architecture/contracts, at aktibong developer. |
| `init` | `atool team init [--preset lite\|standard\|strict] [--seed-git/--no-seed-git] [--sync/--no-sync] [--json]` | Ine-enable ang `workflow.mode: team`, opsyonal na nag-a-apply ng preset (`lite` default sa bagong repo), nag-i-scaffold ng `docs/team/` (`roster.yaml`, `guidelines.md`, at `architecture-map.yaml` kapag `require_architecture_map: true`), nagse-seed ng initial `lead` mula sa `git config`, at nagsi-sync ng adapters. |
| `preset` | `atool team preset <lite\|standard\|strict> [--sync/--no-sync] [--json]` | Nag-a-apply ng progressive Team Mode preset (`lite`, `standard`, o `strict`), nag-i-scaffold ng `architecture-map.yaml` kapag lumipat sa `standard`/`strict`, at nagre-resync ng dynamic `team-workflow` rules sa lahat ng enabled adapters. |
| `mode` | `atool team mode <individual\|team> [--sync/--no-sync] [--json]` | Nagpapalit ng mode nang ligtas (iniingatan ang `docs/team/` kapag lumipat sa `individual`). |
| `whoami` | `atool team whoami [--dev ID] [--json]` | Ipinapakita ang resolved developer (`--dev` read-only → `ATOOL_DEVELOPER` → `git config user.email`). Exit `2` kapag unresolved. |
| `authorize` | `atool team authorize <ACTION> [--spec SPEC_ID] [--dev ID] [--json]` | Read-only authorization check kung pinapayagan ang aktibong developer sa `<ACTION>` (hal., `roadmap.create_feature`, `spec.implement`, `approve.project`). Exit `0` kung allowed, `1` kung denied. |
| `validate-roster` | `atool team validate-roster [--json]` | Sinusuri ang `docs/team/roster.yaml` para sa `>= 1` Lead Developer, unique valid emails, wastong roles, at zero conflicts. Exit `0` (valid), `2` (warnings), o `1` (errors). |
| `member add` | `atool team member add [ID] --name|-n TEXT [--role|-r lead\|developer\|shared-owner] [--email|-e TEXT] [--team|-t SQUAD] [--responsibilities TEXT] [--json]` | Nagdadagdag ng miyembro sa `docs/team/roster.yaml` (awtomatikong gumagawa ng lowercase ID mula sa email o pangalan kapag walang ID; Lead-gated kapag may `>= 1` Lead na). |
| `member update` | `atool team member update <ID> [--name|-n TEXT] [--role|-r ROLE] [--email|-e TEXT] [--team|-t SQUAD] [--responsibilities TEXT] [--json]` | Nag-a-update ng pangalan, role, email, squad, o responsibilities ng miyembro (hinaharang ang pag-demote sa huling Lead kapag `require_lead: true`). |
| `member list` | `atool team member list [--role|-r ROLE] [--team|-t SQUAD] [--json]` | Nagpapakita ng rehistradong miyembro kasama ang roles, emails, squads, at responsibilities. |
| `member remove` | `atool team member remove <ID> [--json]` | Tinatanggal ang miyembro sa `docs/team/roster.yaml` (Lead-gated; hinaharang ang pagbura sa huling Lead kapag `require_lead: true`). |
| `contract new` | `atool team contract new <ID> --owner|-o DEV [--kind|-k api\|service\|data\|event\|ui\|schema] [--provider|-p MOD] [--consumer|-c MOD]... [--title|-t TEXT] [--json]` | Gumagawa ng `docs/team/contracts/<id>.md` (`status: draft`) na may frontmatter at open-question checklist (Lead-gated). |
| `contract list` | `atool team contract list [--status|-s draft\|approved] [--owner|-o DEV] [--json]` | Naglilista ng contracts, owners, provider modules, status, at bilang ng open questions. |
| `assign` | `atool team assign <SPEC_ID> --owner|-o DEV [--module|-m MOD] [--path|-p GLOB]... [--shared RES]... [--provides CID]... [--consumes CID]... [--db-schema TABLE]... [--migration-path GLOB]... [--integration-point NOTE]... [--force] [--json]` | Lead-gated: dry-run nagva-validate ng boundaries/contracts, nagse-save ng isolated `docs/team/features/<spec-id>.yaml`, at nagsi-sync ng `owner` sa `docs/roadmap/roadmap.yaml` + `ROADMAP.md`. |
| `unassign` | `atool team unassign <SPEC_ID> [--json]` | Lead-gated: binubura ang `docs/team/features/<spec-id>.yaml` at tinatanggal ang `owner` sa `docs/roadmap/roadmap.yaml` + `ROADMAP.md`. |
| `validate` | `atool team validate [--json]` | Nagva-validate ng `architecture-map.yaml`, contracts, disjoint file globs, DB schemas/migrations, shared resources, at assignments. Exit `0`, `1` (errors), o `2` (warnings). |
| `deps` | `atool team deps <SPEC_ID> [--json]` | Sinusuri ang upstream dependencies (`satisfied`, `contract_ready`, o `blocked`), kulang/unapproved contracts, at hindi pa tapos na `foundation_spec`. Exit `0` kung ready, `2` kung blocked. |
| `check` | `atool team check <SPEC_ID> [--file|-f PATH]... [--context|-c dev\|check\|verify\|integrate] [--override] [--json]` | Chine-check ang Git working tree (o `--file` paths) + contract drift laban sa declared boundaries (`strict\|warn\|off`). Nagiging `ERROR` (`1`) sa `verify`/`integrate` contexts. |
| `board` | `atool team board [--render/--no-render] [--owner|-o DEV] [--status|-s STATUS] [--json]` | Ipinapakita ang centralized 6-state coordination board at nire-render ang `docs/team/BOARD.md`. |
| `my-work` | `atool team my-work [--dev ID] [--json]` | Personal view: mga naka-assign na features sa iyo, start readiness, magagamit na shared components, relevant contracts, at blockers. |
| `integrate` | `atool team integrate <SPEC_ID> [--skip-verify] [--force] [--json]` | Ipinapatupad ang upstream completion, checked `specs/<id>/integration.md`, zero contract/architecture drift, at pasadong `atool verify`, tapos minamarkahang `INTEGRATION COMPLETED` at ina-update ang `docs/team/BOARD.md`. |

---

## 5. Custom Skills at Project Memory (`atool skill`, `atool memory`) {#cmd-skill-memory}

### `atool skill new | import | list` {#cmd-skill}

- **`atool skill new <NAME> [--description|-d TEXT] [--force] [--json]`:** Gumagawa ng `.agentic/custom/skills/<name>/SKILL.md` (`^[a-z0-9][a-z0-9._-]*$`) at nagpapatakbo ng `atool sync`.
- **`atool skill import <SOURCE> [--name|-n NAME] [--set-design] [--force] [--json]`:** Nag-i-import ng local `.md` file o directory na may `SKILL.md` (pati companion files) sa `.agentic/custom/skills/<name>/`. Ang `--set-design` ay nag-e-enable din ng Phase 4b at nagtatakda ng `workflow.design.preferred_skill`.
- **`atool skill list [--json]`:** Nagpapakita ng lahat ng active skills ayon sa phase, at kung `core` o `custom` layer.

### `atool memory add | list` {#cmd-memory}

- **`atool memory add <KIND> --title|-t TEXT --body|-b TEXT [--tags CSV] [--json]`:** Nagdadagdag ng dated, tagged entry sa `.agentic/memory/<kind>.md`. Valid `KIND`: `decisions`, `conventions`, `glossary`, `lessons-learned`.
- **`atool memory list [KIND] [--json]`:** Ipinapakita ang lahat ng memory entries (o naka-filter sa category).

---

## 6. Opsyonal na Git Workflow at Releases (`atool git`) {#cmd-git}

Kailangan ng naka-install na Git; gumagana nang malinis sa parehong `local-only` at `remote-connected` repositories.

| Subcommand | Syntax at Key Options | Gawi at Safeguards |
|---|---|---|
| `status` | `atool git status [--json]` | Ipinapakita ang enabled state, strategy (`gitflow`\|`github-flow`), repo mode (`local-only`\|`remote-connected`), current branch, working tree status, at remotes. |
| `preflight` | `atool git preflight [--remote NAME] [--require-commits] [--require-clean] [--require-remote] [--forbid-prod] [--forbid-detached] [--json]` | Deterministic repository guard checks bago mag-mutate ng Git. |
| `init-branches` | `atool git init-branches [--json]` | Gumagawa/nagtitiyak ng integration branch (hal., `develop`) mula sa `main` sa `gitflow` mode. |
| `start` | `atool git start <feature\|fix\|refactor\|hotfix> <NAME> [--base BRANCH] [--json]` | Gumagawa o lumilipat sa standardized branch mula sa `develop` (o `main` sa `hotfix`/`github-flow`). Hinaharang ang dirty working tree. |
| `commit` | `atool git commit [-m MSG] [-t TYPE] [-s SCOPE] [-d DESC] [--body TEXT] [--breaking] [--breaking-note TEXT] [--auto] [--all|-a] [--no-verify] [--allow-prod] [--dry-run] [--json]` | Nagva-validate ng Conventional Commits (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`), nagpapatakbo ng lint/typecheck pre-commit checks, hinaharang ang unguarded `main` commits, at may interactive TTY builder. |
| `version` | `atool git version [--bump auto\|major\|minor\|patch] [--pre alpha\|beta\|rc] [--json]` | Sinusuri ang Conventional Commits mula sa huling tag at kino-compute ang susunod na SemVer version at tag. |
| `merge` | `atool git merge [--source BR] [--target BR] [--confirm-prod] [--delete-branch] [--push] [--pr] [--json]` | Nagpapatakbo ng full `atool verify`, nagme-merge nang malinis (`--no-ff` o `gh` PR), ligtas na nag-a-abort sa conflict nang walang nawawalang gawa, at nagba-back-merge ng `hotfix/*` sa `develop`. |
| `release` | `atool git release [--bump auto\|major\|minor\|patch] [--pre alpha\|beta\|rc] [--confirm-prod] [--no-changelog] [--push] [--deploy] [--dry-run] [--json]` | Nagpapatakbo ng full verification, nag-a-update ng version files at `CHANGELOG.md`, gumagawa ng annotated tag, at humihingi ng `--confirm-prod` sa `main`. Hindi nag-o-auto-deploy nang walang `--deploy`. |
| `push` | `atool git push [--remote NAME] [--tags] [--json]` | Nagpu-push ng branch (at opsyonal na tags) matapos lamang tiyaking may configured remote. |
| `deploy-prep` | `atool git deploy-prep [--env dev\|prod] [--deploy] [--confirm-prod] [--json]` | Nagve-verify ng release tags, branch separation, at checks; nagpapatakbo lang ng `commands.deploy_dev`/`deploy_prod` kapag may explicit `--deploy` (at `--confirm-prod` sa `prod`). |
