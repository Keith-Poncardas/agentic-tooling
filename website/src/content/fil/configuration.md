---
title: Reference ng Configuration
description: Kumpleto at beginner-friendly na gabay sa .agentic/config.yaml—bawat setting, default value, pinapayagang opsyon, stack auto-detection rule, at atool config CLI command na beripikado sa src/agentic_tooling/config.py.
keywords: [configuration, config.yaml, atool config, workflow.mode, workflow.team, workflow.git, commands, agents.enabled, stack detection]
---

## Pangkalahatang-ideya ng `.agentic/config.yaml` {#overview}

Bawat repository na pinamamahalaan ng `atool` ay nagtatago ng mga setting sa iisang madaling basahing YAML file: **`.agentic/config.yaml`**.

Puwede mong i-edit ang `.agentic/config.yaml` nang direkta sa iyong editor at patakbuhin ang `atool sync`, **o** ligtas na baguhin ang kahit anong setting mula sa terminal gamit ang `atool config set` (na nagva-validate ng data type at awtomatikong nagpapatakbo ng `atool sync`!).

## Kumpletong Schema at Defaults {#full-schema}

Narito ang eksaktong v0.6.0 schema mula sa `src/agentic_tooling/config.py`:

```yaml title=".agentic/config.yaml"
project:
  name: my-project
  description: ""

agents:
  enabled:
    - antigravity
    - claude        # Suportado: antigravity, claude, cursor, copilot, gemini

workflow:
  mode: individual           # individual (default) | team (opt-in multi-developer mode)
  database:
    enabled: true            # Gawing false (--no-db) kung walang database ang proyekto
    paradigm: auto           # auto | relational | document | hybrid
  design:
    enabled: true            # Gawing false (--no-design) kung walang UI ang proyekto
    preferred_skill: ""      # Opsyonal na external o imported design skill name
    framework: auto          # Opsyonal na UI hint (hal., "tailwind", "shadcn", "mui")
  roadmap:
    allow_parallel_specs: false
  team:
    preset: lite                      # lite (default) | standard | strict
    boundary_enforcement: warn        # strict | warn | off
    allow_parallel_across_owners: true
    max_active_per_developer: 1
    require_integration_gate: false   # false sa lite; true sa standard/strict
    auto_branch_per_feature: false    # false sa lite; true sa standard/strict
    require_architecture_map: false   # false sa lite; true sa standard/strict
    require_lead: true                # nangangailangan ng >= 1 Lead Developer sa roster
    require_email: true               # nangangailangan ng unique valid email bawat member
    lead_only_completion: false       # true sa strict (Lead-only roadmap complete)
    allow_dev_bug_draft: false        # payagan ang Developers na mag-draft ng FIX-NNN para sa Lead triage
  git:
    enabled: false               # Opt-in Git Workflow at Release Management
    strategy: gitflow            # gitflow (main + develop) | github-flow (main only)
    production_branch: "main"
    development_branch: "develop"
    branch_per_spec: false
    branch_prefix: "spec/"
    feature_branch_prefix: "feature/"
    fix_branch_prefix: "fix/"
    refactor_branch_prefix: "refactor/"
    hotfix_branch_prefix: "hotfix/"
    remote: "origin"
    merge_mode: local            # local (--no-ff + guarded push) | pr (gh pr create)
    tag_prefix: "v"
    changelog: true
    version_files: []            # Bakante = auto-detect pyproject.toml, package.json, Cargo.toml, VERSION
    deploy:
      auto_deploy: false

commands:
  test: ""          # Pinatatakbo ng 'atool verify'
  lint: ""          # Pinatatakbo ng 'atool verify' at mabilisang 'atool git commit'
  typecheck: ""     # Pinatatakbo ng 'atool verify' at mabilisang 'atool git commit'
  build: ""         # Pinatatakbo ng 'atool verify'
  deploy_dev: ""    # Pinatatakbo LAMANG kapag may explicit na 'atool git deploy-prep --env dev --deploy'
  deploy_prod: ""   # Pinatatakbo LAMANG kapag may explicit na '--env prod --deploy --confirm-prod'
```

## Paliwanag ng Bawat Seksyon ng Settings {#settings-breakdown}

### `project` at `agents` {#section-project-agents}

| Key | Default | Pinapayagang Halaga at Paliwanag |
|---|---|---|
| `project.name` | Pangalan ng folder | Display name na lumalabas sa `AGENTS.md`, `ROADMAP.md`, at `atool status`. |
| `project.description` | `""` | Opsyonal na isang-linyang paglalarawan ng repository mo. |
| `agents.enabled` | `["antigravity", "claude"]` | Listahan ng alinman sa `antigravity`, `claude`, `cursor`, `copilot`, `gemini`. Ang `AGENTS.md` (`generic`) ay **laging** kino-compile nang awtomatiko. Kapag nagtanggal ka ng agent, malinis na nabubura ang lumang adapter files nito sa `atool sync`. |

### `workflow.mode`, `database`, `design` at `roadmap` {#section-workflow-core}

| Key | Default | Pinapayagang Halaga at Paliwanag |
|---|---|---|
| `workflow.mode` | `individual` | `individual` (magaan na solo default, walang `docs/team/`) o `team` (ina-activate ang v0.6.0 Team Mode at dynamic `team-workflow` rule). |
| `workflow.database.enabled` | `true` | Gawing `false` para sa mga proyektong walang database (CLI tools, libraries, static sites) upang mamarkahang `not-applicable` ang Phase 4a. |
| `workflow.database.paradigm` | `auto` | `auto`, `relational`, `document`, o `hybrid`. Gabay para sa `/agentic-db`. |
| `workflow.design.enabled` | `true` | Gawing `false` para sa mga proyektong walang UI upang mamarkahang `not-applicable` ang Phase 4b. |
| `workflow.design.preferred_skill` | `""` | Pangalan ng external/global o imported design skill (hal. `frontend-design`, `ui-ux-pro-max`). Kapag may laman, nagco-compile ang `atool sync` ng dynamic `design-preferences` rule sa lahat ng enabled agents. |
| `workflow.design.framework` | `auto` | Opsyonal na UI framework hint (`tailwind`, `shadcn`, `mui`, atbp.). |
| `workflow.roadmap.allow_parallel_specs` | `false` | Nagpapahintulot ng higit sa isang `IN PROGRESS` spec sa Individual Mode nang hindi naglalagay ng `--allow-parallel`. |

### `workflow.team` (Aktibo Kapag `workflow.mode: team`) {#section-workflow-team}

| Key | Default (`lite`) | Paliwanag |
|---|---|---|
| `workflow.team.preset` | `lite` | Progressive Team Mode profile: `lite` (magaan na role-governed team workflow), `standard` (buong v0.4.0 boundaries, architecture map at integration gate), o `strict` (strict boundaries + Lead-only completion). Ina-apply ng `atool team preset <name>` o `atool config set workflow.team.preset <name>` ang profile defaults habang puwede pa ring i-override ang indibidwal na flags. Awtomatikong `standard` ang mga na-upgrade na v0.4.0 Team Mode repos. |
| `workflow.team.boundary_enforcement` | `warn` | `strict` (exit `1` agad sa kahit anong boundary violation; default sa `strict` preset), `warn` (exit `2` sa `dev`/`check`, strict exit `1` sa `verify`/`integrate` maliban kung may `--override`), o `off`. |
| `workflow.team.allow_parallel_across_owners` | `true` | Nagbibigay-daan sa magkakaibang developer na sabay magkaroon ng `IN PROGRESS` spec sa Team Mode habang pinipigilan ang magkaparehong trabaho. |
| `workflow.team.max_active_per_developer` | `1` | Pinakamaraming sabay na `IN PROGRESS` feature spec bawat developer (minimum `1`). |
| `workflow.team.require_integration_gate` | `false` (`true` sa `standard`/`strict`) | Awtomatikong nagpapadala ng na-verify na Team Mode features na may dependencies, contracts, o integration points sa `PENDING INTEGRATION` hanggang pumasa sa `atool team integrate <spec>`. |
| `workflow.team.auto_branch_per_feature` | `false` (`true` sa `standard`/`strict`) | Nakikipag-ugnayan sa `workflow.git` para sa per-feature branch naming kapag naka-enable din ang Git workflow. |
| `workflow.team.require_architecture_map` | `false` (`true` sa `standard`/`strict`) | Kumokontrol kung gagawin ang `docs/team/architecture-map.yaml` sa init at i-che-check sa `atool check`. |
| `workflow.team.require_lead` | `true` | Governance policy na nangangailangan ng kahit isang `lead` member sa `docs/team/roster.yaml`. |
| `workflow.team.require_email` | `true` | Governance policy na nangangailangan ng unique at valid na email address bawat miyembro ng roster. |
| `workflow.team.lead_only_completion` | `false` (`true` sa `strict`) | Kapag `true`, Lead Developer lang ang puwedeng magpatakbo ng `atool roadmap complete <spec-id>`. |
| `workflow.team.allow_dev_bug_draft` | `false` | Kapag `true`, puwedeng mag-draft ang Developers ng `FIX-NNN` bug report (`status: draft`) para sa Lead triage; kapag `false`, Lead-assigned ang mga bug fix. |

### `workflow.git` (Opsyonal na Git Workflow at Releases) {#section-workflow-git}

| Key | Default | Paliwanag |
|---|---|---|
| `workflow.git.enabled` | `false` | Ina-activate ang `atool git` guard rails at nagco-compile ng dynamic `git-workflow` rule sa lahat ng enabled adapters sa `atool sync`. |
| `workflow.git.strategy` | `gitflow` | `gitflow` (`main` + `develop`) o `github-flow` (`main` lang). |
| `workflow.git.production_branch` / `development_branch` | `main` / `develop` | Pangalan ng protected production branch at integration branch. |
| `workflow.git.branch_per_spec` | `false` | Awtomatikong gumagawa ng branch kapag pinatakbo ang `atool roadmap start <spec>`. |
| `workflow.git.*_prefix` | `spec/`, `feature/`, `fix/`, `refactor/`, `hotfix/` | Nako-customize na branch naming prefixes. |
| `workflow.git.remote` | `origin` | Inaasahang remote name; gumagana nang malinis ang local-only repos para sa lahat ng local commands kahit walang remote. |
| `workflow.git.merge_mode` | `local` | `local` (`--no-ff` merge + guarded push) o `pr` (gumagawa ng PR gamit ang GitHub CLI `gh`). |
| `workflow.git.tag_prefix` / `changelog` / `version_files` | `v` / `true` / `[]` | Kumokontrol sa SemVer tags (`v0.4.0`), `CHANGELOG.md` updates, at version manifest syncing. |
| `workflow.git.deploy.auto_deploy` | `false` | Safety lock—hindi kailanman nag-a-auto-deploy ang `atool` maliban kung sadyang maglagay ka ng `--deploy` (at `--confirm-prod` para sa production). |

### `commands` (Verification at Deployment Hooks) {#section-commands}

| Key | Sino ang Nagpapatakbo? | Halimbawa |
|---|---|---|
| `commands.test` | `atool verify` | `"uv run pytest"` o `"npm test"` |
| `commands.lint` | `atool verify`, `atool git commit` | `"uv run ruff check src tests"` o `"npm run lint"` |
| `commands.typecheck` | `atool verify`, `atool git commit` | `"uv run mypy ."` o `"npm run typecheck"` |
| `commands.build` | `atool verify` | `"npm run build"` o `"cargo build"` |
| `commands.deploy_dev` / `deploy_prod` | `atool git deploy-prep --deploy` | Custom shell command (bakante sa default; hindi kailanman awtomatikong tumatakbo). |

## Pagtingin at Pag-update ng Config Gamit ang CLI (`atool config`) {#cli-config}

Hindi mo kailangang hulaan ang YAML syntax—gamitin ang `atool config` sa loob ng iyong project folder:

```terminal
# shell: PowerShell
# caption: Tingnan ang config, basahin ang isang key, at mag-update na may auto-sync
atool config show
atool config get workflow.mode
atool config set workflow.database.enabled false
atool config set agents.enabled antigravity,claude,cursor
atool config set commands.test "uv run pytest"
---output---
Updated commands.test = "uv run pytest"
Synced adapters cleanly.
```

:::tip May Built-in Type Coercion
Awtomatikong kino-convert ng `atool config set` ang mga halaga ayon sa uri ng key (`true`/`false`/`yes`/`no`/`1`/`0` para sa booleans, pinaghiwalay ng kuwit tulad ng `antigravity,claude` para sa lists, at integer para sa `max_active_per_developer`). Magdagdag ng `--no-sync` kung marami kang ie-edit bago mag-`atool sync` nang isang beses.
:::

## Mga Panuntunan ng Stack Auto-Detection {#stack-auto-detection}

Kapag nagpatakbo ka ng `atool init` o `atool migrate` sa repository na may manifest file na, awtomatikong nagmumungkahi ng default `commands.*` ang `config.py` (`detect_project_commands`):

| Na-detect na Manifest | Auto-Detected na Verification Commands |
|---|---|
| **`pyproject.toml`** | `pytest` (may `uv run ` sa unahan kung may `uv.lock` o `dependency-groups`), `ruff check .`, `mypy .` o `pyright`. |
| **`package.json`** | Nade-detect ang `pnpm`, `yarn`, `bun run`, o `npm` mula sa lockfile, at iniuugnay ang umiiral na `test`, `lint`, `typecheck` (o `type-check`), at `build` scripts. |
| **`go.mod`** | `go test ./...`, `go vet ./...`, `go build ./...`. |
| **`Cargo.toml`** | `cargo test`, `cargo clippy --all-targets`, `cargo build`. |

## Ligtas na Pag-upgrade (`atool upgrade`) {#upgrade-migration}

Kapag nag-install ka ng mas bagong bersyon ng `atool` (halimbawa mula `v0.3.0` patungong `v0.4.0`), patakbuhin ang `atool upgrade` sa loob ng iyong proyekto:

```terminal
# shell: PowerShell
# caption: Ligtas na magdagdag ng bagong config defaults at mag-update ng unmodified core skills
atool upgrade
---output---
Upgraded .agentic/core/ assets (0 user customizations overwritten)
Migrated new config defaults into .agentic/config.yaml: workflow.mode, workflow.team.*
Synced adapters cleanly.
```

Ang mga dati mong setting sa `.agentic/config.yaml` ay **hindi kailanman ino-overwrite**—tanging mga bagong key lang ang idinaragdag na may ligtas na default values!

## Mga Susunod na Babasahin {#next-steps}

Tingnan kung paano gumagana ang lahat ng setting na ito sa solo at team projects sa [Buod ng mga Development Workflow](doc:development-workflows), [Individual Mode](doc:individual-development), at [Team Mode (v0.6.0)](doc:team-development).
