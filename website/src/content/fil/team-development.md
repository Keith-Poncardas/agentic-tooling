---
title: Team Mode (Multi-Developer v0.6.0)
description: Kumpletong gabay sa Team Mode para sa multi-developer collaboration—progressive governance presets (lite/standard/strict), team guidelines, dynamic authorization rules, architectural boundaries, shared resource governance, versioned cross-feature contracts, 6-state integration tracking, 3-developer walkthrough, at implemented-vs-planned matrix.
badge: v0.6.0
keywords: [team mode, v0.6.0, v0.4.0, preset, lite, standard, strict, guidelines, governance, multi-developer, pangkat, atool team, boundaries, contracts, shared resources, integration, architecture-map, roster, board, my-work]
---

## Bakit May Team Mode {#overview}

Karamihan sa problema ng mga development team ay nangyayari **bago pa man may magsulat ng code**—kapag hinati lang ang listahan ng coding tasks nang hindi muna nililinaw kung paano magkakaugnay ang bawat feature. Nagdudulot ito ng anim na paulit-ulit na sakit ng ulo:

1. Gumagawa ang isang developer base sa **lumang assumption** tungkol sa ibang module.
2. Dalawang developer ang nakakagawa ng **magkasalungat na bersyon** ng parehong helper, component, o logic.
3. Nagsisimula ang feature kahit **kulang pa ang kailangang shared component**.
4. Nagko-code ang consumer laban sa **hindi pa klarong API, service, o data structure**.
5. Nagbabanggaan ang dalawang branch sa **database migrations** o parehong shared file.
6. Ayos ang bawat feature nang mag-isa pero **sira kapag pinagsama na (integration)**.

Sinasagot ito ng **Team Mode**—ipinakilala sa **v0.4.0** at pinalawak na may kumpletong role governance sa **v0.6.0**—gamit ang progressive presets (`lite` | `standard` | `strict`), interactive `/agentic-assign-team` onboarding, ipinapatupad na Lead Developer vs. Developer feature authorization, collaborative Team-Oriented Roadmaps, file/database/shared-resource boundaries, versioned cross-feature contracts, at opsyonal na integration verification gate.

:::note 100% Opsyonal at Modular
Opsyonal lang ang Team Mode (`workflow.mode: individual` pa rin ang default). Walang dagdag na `docs/team/` files o rules sa solo projects. Puwede mong i-enable ang Team Mode sa unang araw pa lang, o idagdag na lang kapag dumami na ang developers.
:::

## Pagpili ng Individual Mode vs Team Mode {#individual-vs-team}

| Aspeto | Individual Mode (`individual`) | Team Mode (`team`, v0.6.0) |
|---|---|---|
| **Pinakamainam para sa** | Solo developer na mag-isang gumagawa ng lahat | 2 o higit pang developers / squads na sabay nagtatrabaho |
| **Default config** | Default sa `atool init` / `atool migrate` | Opt-in gamit ang `--team`, `--mode team`, o `atool team init` (default ang magaan na `lite` preset) |
| **Workspace files** | Wala (hindi ginagawa ang `docs/team/`) | `docs/team/{roster.yaml, guidelines.md, features/, BOARD.md}` (+ `architecture-map.yaml`, `contracts/` sa `standard`/`strict`) |
| **Role authorization** | Solo developer ang may buong kontrol | Ipinapatupad na Lead Developer authority vs. Developer assigned-spec scope (`team_auth.py`, fail-closed mutations) |
| **Parallel specs** | 1 active feature spec lang (`FIX-*` puwedeng sumingit) | Owner-isolated parallel specs para sa magkakaibang developer (`allow_parallel_across_owners: true`) |
| **Dependency readiness** | Kailangang `IMPLEMENTED` muna ang upstream spec | Puwedeng `satisfied` **o** `contract_ready` kapag `approved` na ang shared contract |
| **Feature lifecycle** | 5 states (`PLANNED`, `IN PROGRESS`, `IMPLEMENTED`, `BLOCKED`, `SUPERSEDED`) | 6 active states (may dagdag na `PENDING INTEGRATION` → `INTEGRATION COMPLETED`) |
| **Dynamic agent rules** | Awtomatikong tinatanggal ang `team-workflow` rule | Awtomatikong kino-compile ang `team-workflow` rule sa lahat ng enabled AI adapters |

## Pag-enable ng Team Mode at Pag-scaffold ng `docs/team/` {#enable-team-mode}

May tatlong ligtas (non-destructive) na paraan para i-enable ang Team Mode:

1. **Sa bagong project:**
   ```bash
   atool init --team                        # Default ang magaan na 'lite' preset
   atool init --team --team-preset standard # Buong architecture-map + integration gate
   ```
2. **Sa existing project (brownfield migration):**
   ```bash
   atool migrate --team --from README.md
   atool migrate --team --team-preset standard --from README.md
   ```
3. **Sa project na naka-initialize na sa `atool`:**
   ```terminal
   # shell: PowerShell / Bash
   # caption: I-enable ang Team Mode sa default 'lite' preset at i-scaffold nang ligtas ang docs/team/
   atool team init
   ---output---
   ╭─────────────────────────── atool team init ────────────────────────────╮
   │ Enabled Team Mode (`workflow.mode = team`, preset: `lite`)             │
   │ • Workspace: `docs/team/` (3 dir(s), 2 file(s) created)                │
   │ • Seeded initial lead: alice (Alice Reyes <alice@acme.dev>)            │
   │ • Adapters synced: True                                                │
   │                                                                        │
   │ Next step: Add team members with                                       │
   │ `atool team member add <id> --name "..." --email "..."`.               │
   ╰────────────────────────────────────────────────────────────────────────╯
   ```

Narito ang mga Git-tracked files na ginagawa ng `atool team init`:

```text
docs/team/
├── roster.yaml              # Listahan ng developers, roles, emails, at squads
├── guidelines.md            # Nae-edit na collaboration guidelines na kino-compile sa AI agent rules
├── architecture-map.yaml    # Hiwa-hiwalay na modules, file globs, shared resources at DB ownership (ginagawa sa standard/strict)
├── contracts/               # Versioned cross-feature API/service/data/event/UI/schema contracts
├── features/                # Tig-iisang <spec-id>.yaml kada assigned spec (iwas Git merge conflicts!)
└── BOARD.md                 # Generated centralized coordination board (huwag i-hand-edit)
```

### Progressive Team Presets at Governance Rules (`lite` | `standard` | `strict`) {#team-presets}

Sa halip na pilitin ang bawat team na i-configure agad ang lahat ng setting, may tatlong progressive presets (`workflow.team.preset`) ang `atool` na puwede mong palitan anumang oras gamit ang `atool team preset <lite|standard|strict>`:

| Preset | Pinakamainam Para Sa | Architecture Map | Integration Gate | Boundary Check | Lead-Only Completion |
|---|---|---|---|---|---|
| **`lite`** *(default sa bagong team)* | Maliliit na team (2–5 devs) na gusto ng malinaw na role governance at ownership nang walang mabigat na YAML boilerplate | Opsyonal (`false`) | Naka-off (`false`) | `warn` | `false` |
| **`standard`** *(auto-inferred sa upgraded v0.4.0 repos)* | Mga team na gumagamit ng disjoint modules, shared contracts, at 6-state integration tracking | Kailangan (`true`) | Naka-on (`true`) | `warn` | `false` |
| **`strict`** | High-rigor / regulated teams na kailangan ng strict boundaries at Lead-only completion sign-off | Kailangan (`true`) | Naka-on (`true`) | `strict` | `true` |

```bash
atool team preset standard    # Mag-upgrade mula lite -> standard (gagawa ng architecture-map.yaml at magre-resync)
atool team preset strict      # I-enable ang strict boundary enforcement + Lead-only completion sign-off
```

Kino-compile din ng bawat preset ang pinahusay na dynamic `team-workflow` rule sa lahat ng 6 AI adapters—kabilang ang **Feature Access != Feature Authorization** (ang pagkakaroon ng access sa codebase ay hindi pahintulot na baguhin ang hindi naka-assign na feature), ang Lead Developer vs. Developer authority matrix, at anumang custom rules na isinulat mo sa `docs/team/guidelines.md`. Puwede pa ring i-override nang hiwalay ang mga flag (`workflow.team.allow_dev_bug_draft`, `workflow.team.lead_only_completion`, `workflow.team.boundary_enforcement`, atbp.) gamit ang `atool config set`.

:::tip Ligtas Magpalit ng Mode Anumang Oras
Patakbuhin ang `atool team mode individual` kung gusto mong i-pause ang Team Mode at tanggalin ang dynamic `team-workflow` adapter rule—hindi mabubura ang `docs/team/` files mo para puwede mo itong ibalik gamit ang `atool team mode team`.
:::

## Pagrehistro ng Team Members, Roles at Active Identity {#roster-and-identity}

Lahat ng developer o squad na nagtatrabaho sa repository ay nakarehistro sa `docs/team/roster.yaml` gamit ang lowercase slug ID (`alice`, `bob`, `dev-a`, `auth-squad`).

### Mga Suportadong Role (`src/agentic_tooling/team.py`) {#roster-roles}

| Role | Kahulugan at Pahintulot |
|---|---|
| `developer` | Default role. May-ari ng assigned modules/features; **read-only** consumer lang sa `shared_resources` maliban kung ginagawa niya ang nakatalagang `foundation_spec`. |
| `shared-owner` | Tagapangalaga ng shared components, services, utilities, o core schemas. Pinapayagan ng boundary guards na mag-edit sa `shared_resources` paths. |
| `lead` | Technical lead / architect. Pinapayagang mag-coordinate ng architecture maps, contracts, integration sign-offs, at privileged edits sa `shared_resources`. |

### Pagdagdag ng Miyembro at Pag-check ng Identity {#roster-commands}

```terminal
# shell: PowerShell / Bash
# caption: Magdagdag ng developers at tingnan ang team roster
atool team member add alice --name "Alice Reyes" --role lead --email "alice@acme.dev" --team core
atool team member add bob --name "Bob Santos" --role developer --email "bob@acme.dev" --team users
atool team member add carol --name "Carol Cruz" --role shared-owner --email "carol@acme.dev" --team ui
atool team member list
---output---
            Team Roster (docs/team/roster.yaml)
┏━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ ID    ┃ Name        ┃ Role         ┃ Email          ┃ Team / Squad ┃
┡━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ alice │ Alice Reyes │ lead         │ alice@acme.dev │ core         │
│ bob   │ Bob Santos  │ developer    │ bob@acme.dev   │ users        │
│ carol │ Carol Cruz  │ shared-owner │ carol@acme.dev │ ui           │
└───────┴─────────────┴──────────────┴────────────────┴──────────────┘
```

### Paano Nakikilala ng `atool` Kung Sino Ka (`atool team whoami`) {#identity-resolution}

Awtomatikong hinahanap ng `atool team my-work` at `atool team status` ang aktibong developer sa eksaktong order na ito:

1. **Explicit flag:** `--dev <id>` (hal., `atool team my-work --dev bob`)
2. **Environment variable:** `ATOOL_DEVELOPER=<id>` (PowerShell: `$env:ATOOL_DEVELOPER="bob"`, Bash: `export ATOOL_DEVELOPER=bob`)
3. **Git email match:** Itinutugma ang `git config user.email` (case-insensitive) sa `email` sa `docs/team/roster.yaml`

I-check ang identity mo anumang oras:

```terminal
# shell: PowerShell / Bash
# caption: Tingnan kung sinong developer handle ang na-detect sa computer mo
atool team whoami
---output---
bob — Bob Santos <bob@acme.dev> (role: developer | team: users, source: `git-email`)
```

## Architectural Boundaries, Shared Resources at DB Ownership {#architecture-and-boundaries}

Bago mag-assign ng kahit anong feature, hinahati muna ng lead (o gamit ang `/agentic-team`) ang buong system sa **`docs/team/architecture-map.yaml`**. May YAML `metadata` ito (`status: draft | approved`, `version`, `updated_at`, `upstream_hashes`) para awtomatikong ma-detect ng `atool check` ang SHA-256 drift.

### Module at File/Directory Ownership {#module-boundaries}

Bawat entry sa `modules:` ay nagtatakda ng isang malinaw na architectural boundary:
- `id` at `name`: Unique lowercase slug at malinaw na pangalan (hal., `auth`, `users`, `dashboard`).
- `owner`: Rehistradong member ID mula sa `roster.yaml`.
- `responsibilities`: Malinaw na listahan ng sakop ng module (separation of concerns).
- `paths`: POSIX glob patterns (`src/auth/**`, `tests/auth/**`) na eksklusibong pagmamay-ari ng module.
- `provides_contracts` / `consumes_contracts`: Mga contract ID na ibinibigay o ginagamit ng module.

Gumagamit ang `atool team validate` ng glob-overlap analysis (`paths_overlap()`) para **deterministikong harangin ang nagpapatong na file/directory ownership** ng magkaibang owner bago pa magsimula ang coding.

### Shared Components, Services, Utilities at `foundation_spec` {#shared-resources}

Ang mga shared code (UI kit, HTTP client, logging helper, shared types) ay nilalagay sa `shared_resources:` sa halip na sa loob lang ng iisang feature module:

- Mga suportadong `kind`: `component`, `service`, `utility`, `resource`, `schema`.
- `owner`: Rehistradong roster member (karaniwang `shared-owner` o `lead`).
- `paths`: Eksaktong file/directory globs ng shared primitive.
- `foundation_spec` *(opsyonal)*: Roadmap spec ID na gagawa sa shared component na ito. Kung hindi pa ito `IMPLEMENTED` / `INTEGRATION COMPLETED`, mamarkahang **blocked** ng `atool team deps` ang anumang feature na nakadepende rito para walang mag-code sa wala pa.
- `read_only_for_consumers: true`: Puwedeng **gamitin/i-import** ng feature developers ang shared code, pero hindi nila ito puwedeng basta baguhin habang gumagawa ng feature.

### Database Schema at Migration Ownership {#db-ownership}

Para hindi magbanggaan ang dalawang developer sa parehong table o migration folder:
- Mag-declare ng `db_schemas:` (hal., `["auth_sessions", "refresh_tokens"]`) at `migration_paths:` (hal., `["migrations/auth/**"]`) sa bawat module o feature assignment.
- Hinaharang ng `atool team validate` ang nagpapatong na DB schema ownership at `migration_paths` sa pagitan ng magkaibang developer.
- Habang nagde-develop, maglalabas ang `atool team check` ng `db_migration_boundary_violation` kung may developer na mag-edit sa migration folder ng iba.

### Pag-validate at Pag-approve ng Architecture Map {#validate-architecture}

```terminal
# shell: PowerShell / Bash
# caption: I-validate ang lahat ng boundaries at i-lock ang architecture map kapag malinis na
atool team validate
atool approve architecture-map
---output---
Team boundaries valid (3 module(s), 2 shared resource(s), 2/2 approved contract(s), 3 assigned feature(s)).
Approved architecture-map (v2, hash 7c3a91e4)
  • Updated docs/team/architecture-map.yaml
```

## Versioned Cross-Feature Contracts at SHA-256 Drift Locks {#contracts-and-drift}

Tuwing kailangan ng Feature B ang API endpoint, service method, data payload, event, UI prop, o shared schema mula sa Feature A, gumawa ng **versioned contract** sa `docs/team/contracts/<contract-id>.md`.

Mga suportadong `--kind`: `api`, `service`, `data`, `event`, `ui`, `schema`.

```terminal
# shell: PowerShell / Bash
# caption: Gumawa ng cross-feature API contract at tingnan ang listahan ng contracts
atool team contract new auth-session-v1 --owner alice --kind api --provider auth --consumer users --consumer dashboard --title "Auth Session & Token Contract"
atool team contract list
---output---
Created contract auth-session-v1 (docs/team/contracts/auth-session-v1.md, owner: alice, status: draft)
                 Team Contracts (docs/team/contracts/)
┏━━━━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━━━┳━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━┓
┃ ID              ┃ Kind ┃ Status ┃ Owner ┃ Provider ┃ Open Qs ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━━━╇━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━┩
│ auth-session-v1 │ api  │ draft  │ alice │ auth     │       1 │
└─────────────────┴──────┴────────┴───────┴──────────┴─────────┘
```

Nagsisimula ang bawat contract sa `status: draft` at may checklist sa `## 5. Open Questions & Ambiguities`.
1. Pinagkakasunduan ng provider (`alice`) at consumers (`bob`, `carol`) ang eksaktong request/response format, error cases, at compatibility rules sa `docs/team/contracts/auth-session-v1.md`.
2. Linawin at tanggalin ang lahat ng `- [ ]` open questions (gamit ang `/agentic-grill` o direktang review).
3. I-lock ang contract gamit ang:
   ```bash
   atool approve contract auth-session-v1
   ```
   *(Deterministic gate: hihinto ang `atool approve contract` kung may natitira pang `- [ ]` open question.)*
4. **Awtomatikong SHA-256 Drift Detection:** Kapag ginagamit ng isang spec ang approved contract, bina-hash ng `atool check` at `atool team check` ang `docs/team/contracts/<id>.md` at `docs/team/architecture-map.yaml`. Kapag binago ng provider ang `auth-session-v1.md`, agad magbababala ng `upstream_drift` ang `atool check` sa bawat consumer para walang mag-code base sa lumang impormasyon!

## Paghahati ng Requirements, Pag-assign ng Features at Dependency Analysis {#assignments-and-dependencies}

### Isolated Per-Spec Assignment Files (`docs/team/features/`) {#isolated-assignments}

Sa halip na ilagay lahat ng assignment sa iisang malaking file (na madalas magdulot ng Git merge conflicts), gumagawa ang `atool team assign` ng tig-iisang maliit na file bawat spec sa **`docs/team/features/<spec-id>.yaml`**.

Kapag ginamit mo ang `--module <id>`, awtomatikong **namamana** ng `atool team assign` ang `paths`, `db_schemas`, `migration_paths`, `provides_contracts`, at `consumes_contracts` ng module na iyon—at nagpapatakbo muna ng dry-run `validate_team_boundaries()` bago mag-save para harangin agad ang anumang conflict:

```terminal
# shell: PowerShell / Bash
# caption: I-assign ang feature spec sa developer kasama ang module boundaries nito
atool team assign FEAT-002 --owner bob --module users --shared shared-ui-kit --integration-point "Validate JWT via auth-session-v1 middleware"
---output---
Assigned FEAT-002 -> bob (docs/team/features/FEAT-002.yaml)
```

### Contract-First Parallel Execution (`atool team deps`) {#contract-first-parallel}

Sa Individual Mode, kung nakadepende ang `FEAT-002` sa `FEAT-001`, kailangang hintayin munang matapos (`IMPLEMENTED`) ang `FEAT-001`.

Sa **Team Mode**, sinusuri ng `atool team deps <spec-id>` kung may **approved shared contract** na nag-uugnay sa provider at consumer:
- **`satisfied`**: Tapos na (`IMPLEMENTED` o `INTEGRATION COMPLETED`) ang upstream spec.
- **`contract_ready`**: `PLANNED` o `IN PROGRESS` pa ang upstream spec, **pero** `approved` na ang lahat ng shared contract na nag-uugnay sa kanila (0 open questions) at tapos na ang lahat ng `foundation_spec`. Puwedeng magsimula agad nang sabay si Developer B gamit ang naka-lock na contract!
- **`blocked`**: Hindi pa tapos ang upstream spec **at** kulang, `draft` pa, o may open questions pa ang shared contract (o hindi pa tapos ang kailangang `foundation_spec`).

Kapag nagpatakbo ng `atool roadmap start <spec-id>` sa Team Mode:
- Puwedeng sabay-sabay na `IN PROGRESS` ang magkakaibang developer (`allow_parallel_across_owners: true`).
- Protektado pa rin ang bawat developer para hindi malunod sa sabay-sabay na specs (`max_active_per_developer: 1` bilang default).
- Awtomatikong hinaharang ang boundary overlap laban sa ibang kasalukuyang `IN PROGRESS` specs.
- Kung naka-on din ang `workflow.git.enabled: true` at `workflow.team.auto_branch_per_feature: true` (at malinis ang Git tree), awtomatikong gumagawa o lumilipat ng feature branch ang `atool roadmap start`!

## Pag-iwas sa Overlapping Edits Gamit ang Boundary Guards (`atool team check`) {#boundary-guards}

Habang nagko-code, patakbuhin ang `atool team check <spec-id>` (o magpasa ng `--file <path>` para mag-dry-run ng partikular na file). Sinusuri nito ang Git working tree mo (staged, unstaged, at untracked files) at contract drift gamit ang apat na guard rules:

| Violation Code | Kailan Umaandar | Paano Ayusin |
|---|---|---|
| `shared_resource_unauthorized_edit` | Nag-edit ang isang `developer` sa `shared_resources` path na pag-aari ng iba (labas sa `foundation_spec`). | Ipa-update sa `shared-owner`/`lead` o gumawa ng `foundation_spec`. |
| `db_migration_boundary_violation` | May file na tumatama sa `migration_paths` ng ibang developer o module. | Panatilihin ang migrations sa sariling `migration_paths` o i-coordinate sa shared foundation spec. |
| `other_developer_boundary_violation` | Ang file ay sakop ng active feature o module `paths` ng ibang developer. | Makipag-ugnayan gamit ang approved contract sa halip na i-edit ang files nila. |
| `outside_declared_boundary` | Nasa labas ng `owned_paths` ng spec ang file (maliban sa SDD metadata tulad ng `specs/<id>-*/`, `docs/roadmap/`, o `.agentic/memory/`). | Panatilihin ang edits sa `owned_paths` o i-update ang `docs/team/features/<spec-id>.yaml`. |

### Configurable Policy (`workflow.team.boundary_enforcement`) {#enforcement-policy}

| Setting | Gawi sa `--context dev` / `check` | Gawi sa `--context verify` / `integrate` |
|---|---|---|
| `warn` *(default)* | Nagpapakita ng table ng warnings, exit code `2` (`EXIT_WARN`) | Awtomatikong nagiging **blocking error** (exit code `1`) |
| `strict` | Hinaharang agad bilang `ERROR` (exit code `1`) | Hinaharang bilang `ERROR` (exit code `1`) |
| `off` | Ipinapakita lang bilang `INFO`, exit code `0` | Ipinapakita lang bilang `INFO`, exit code `0` |

*(Kung kailangan ng sadya at coordinated na override sa isang espesyal na refactor, magdagdag ng `--override` sa `atool team check`.)*

## Centralized Tracking Board, Developer Views at 6-State Integration Gate {#coordination-and-integration}

### Ang 6 na Team Mode Feature States {#six-states}

Malinis na nagma-map ang mga status ng `roadmap.yaml` sa 6 na team coordination states:

| Board State | `roadmap.yaml` Status | Kahulugan |
|---|---|---|
| **Not Started** | `PLANNED` | Nakalista sa roadmap; tingnan ang `can_start` kung handa na ang dependencies/contracts |
| **In Progress** | `IN PROGRESS` | Kasalukuyang ginagawa ng naka-assign na developer |
| **Implemented** | `IMPLEMENTED` | Verified standalone feature na walang cross-feature dependencies/contracts/integration points (o naka-off ang `require_integration_gate`) |
| **Pending Integration** | `PENDING INTEGRATION` | Pumasa na sa `/agentic-verify` at `atool roadmap complete`, at naghihintay na ng cross-feature integration verification (`specs/<id>/integration.md`) |
| **Integration Completed** | `INTEGRATION COMPLETED` | Pumasa sa `atool team integrate <spec-id>`: tapos ang upstream deps, kumpleto ang `integration.md`, zero contract drift, at pasado ang `atool verify` |
| **Blocked** | `BLOCKED` | Nakahinto na may malinaw na `blocked_reason` gamit ang `atool roadmap block` |

*(Ang mga napalitang lumang spec ay nakatago pa rin sa history bilang `SUPERSEDED`.)*

### `atool team board` at `atool team my-work` {#board-and-my-work}

- **`atool team board`**: Ipinapakita ang centralized summary ng buong team—owner, module, status, dependencies, readiness, Pending Integration Queue, at mga available na shared component—at awtomatikong nire-render ang **`docs/team/BOARD.md`** (puwedeng i-filter gamit ang `--owner <id>` o `--status <STATUS>`).
- **`atool team my-work`**: Personal na dashboard ng aktibong developer: mga naka-assign na features sa iyo, alin ang puwede nang simulan, aling shared components ang handa nang gamitin, mga relevant contracts, at anumang blocking dependencies.
- **`atool brief --json`**: Awtomatikong nagsasama ng `team` digest kapag naka-Team Mode para agad makita ng AI coding agent ang assignments, boundaries, at contracts mo.

### Pag-validate ng Integration (`integration.md` + `atool team integrate`) {#integration-gate}

Kapag `workflow.team.require_integration_gate: true` (default) at may dependencies, provided/consumed contracts, o `integration_points` ang spec, ililipat muna ito ng `atool roadmap complete <spec-id>` sa **`PENDING INTEGRATION`** sa halip na direktang tapos agad.

Para umusad sa **`INTEGRATION COMPLETED`**:
1. I-merge o i-pull ang tapos nang code ng upstream dependency.
2. Patakbuhin ang cross-feature contract at integration tests at itala ang verified `[x]` checkboxes sa **`specs/<spec-id>-<slug>/integration.md`**.
3. Patakbuhin ang:
   ```terminal
   # shell: PowerShell / Bash
   # caption: Patakbuhin ang deterministic integration verification gate
   atool team integrate FEAT-002
   ---output---
   Integrated FEAT-002 -> INTEGRATION COMPLETED (phase CORE-APP: IN PROGRESS)
   Updated docs/team/BOARD.md
   ```
Deterministikong tinitiyak ng `atool team integrate` ang **lahat ng apat na gate** bago markahang `INTEGRATION COMPLETED`:
1. Lahat ng upstream `depends_on` specs ay `IMPLEMENTED` o `INTEGRATION COMPLETED`.
2. Mayroong `specs/<spec-id>-<slug>/integration.md` na may kahit isang `[x]` at walang natitirang unchecked `[ ]`.
3. Zero SHA-256 drift sa contracts at `architecture-map.yaml`.
4. Pasado ang lahat ng configured `atool verify` checks (maliban kung sadyang may `--skip-verify`).

## Makatotohanang 3-Developer Walkthrough (Auth, User Management at Dashboard) {#three-dev-walkthrough}

Tingnan natin ang aktwal na halimbawa ng 3-developer team na gumagawa ng SaaS web app na **TeamPulse**:

- **Developer A (`alice`, role: `lead`)** — Nakatalaga sa **Authentication (`FEAT-001`)**
- **Developer B (`bob`, role: `developer`)** — Nakatalaga sa **User Management (`FEAT-002`)**
- **Developer C (`carol`, role: `shared-owner`)** — Nakatalaga sa **Dashboard (`FEAT-003`)** at sa shared UI/HTTP kit (`shared-ui-kit`)

### Mapa ng Architecture at Dependencies {#walkthrough-architecture}

```mermaid caption="TeamPulse 3-developer architectural boundaries, shared contracts, at dependencies"
flowchart LR
    subgraph Shared["Shared Primitives (Owner: carol / shared-owner)"]
        UI["shared-ui-kit<br/>src/shared/ui/**<br/>(Read-only sa consumers)"]
    end

    subgraph DevA["Developer A: alice (auth)"]
        A["FEAT-001: Authentication<br/>src/auth/** | migrations/auth/**"]
    end

    subgraph Contracts["Approved Contracts (SHA-256 Locked)"]
        C1["auth-session-v1<br/>(api, owner: alice)"]
        C2["user-profile-v1<br/>(api, owner: bob)"]
    end

    subgraph DevB["Developer B: bob (users)"]
        B["FEAT-002: User Management<br/>src/users/** | migrations/users/**"]
    end

    subgraph DevC["Developer C: carol (dashboard)"]
        C["FEAT-003: Dashboard<br/>src/dashboard/**"]
    end

    A -->|provides| C1
    C1 -->|consumes| B
    C1 -->|consumes| C
    B -->|provides| C2
    C2 -->|consumes| C
    UI -. "read-only import" .-> A
    UI -. "read-only import" .-> B
    UI -. "read-only import" .-> C
```

### Step 1–4: Roster, Architecture Map, Contracts at Feature Assignments {#walkthrough-setup}

#### Step 1: I-enable ang Team Mode at Irehistro ang 3 Developers

```bash
atool team init --no-seed-git
atool team member add alice --name "Alice (Dev A)" --role lead --email "alice@teampulse.dev"
atool team member add bob   --name "Bob (Dev B)"   --role developer --email "bob@teampulse.dev"
atool team member add carol --name "Carol (Dev C)" --role shared-owner --email "carol@teampulse.dev"
```

#### Step 2: Itakda ang Hiwa-hiwalay na Boundaries sa `docs/team/architecture-map.yaml`

```yaml title="docs/team/architecture-map.yaml"
metadata:
  artifact: architecture-map
  status: draft
  version: 1
  updated_at: '2026-12-15T09:00:00Z'
  upstream_hashes: {}
modules:
  - id: auth
    name: Authentication
    owner: alice
    responsibilities:
      - Login, signup, password hashing, JWT session issuance at verification middleware
    paths:
      - src/auth/**
      - tests/auth/**
    db_schemas:
      - auth_sessions
      - refresh_tokens
    migration_paths:
      - migrations/auth/**
    provides_contracts:
      - auth-session-v1
    consumes_contracts: []

  - id: users
    name: User Management
    owner: bob
    responsibilities:
      - User profiles, roles, invitations, at account settings CRUD
    paths:
      - src/users/**
      - tests/users/**
    db_schemas:
      - user_profiles
      - user_roles
    migration_paths:
      - migrations/users/**
    provides_contracts:
      - user-profile-v1
    consumes_contracts:
      - auth-session-v1

  - id: dashboard
    name: Analytics & Home Dashboard
    owner: carol
    responsibilities:
      - Overview widgets, activity feeds, at KPI summary cards
    paths:
      - src/dashboard/**
      - tests/dashboard/**
    db_schemas: []
    migration_paths: []
    provides_contracts: []
    consumes_contracts:
      - auth-session-v1
      - user-profile-v1

shared_resources:
  - id: shared-ui-kit
    kind: component
    name: Shared UI Kit & HTTP Client
    owner: carol
    paths:
      - src/shared/ui/**
      - src/shared/http/**
    foundation_spec: ""
    contract: ""
    read_only_for_consumers: true
```

#### Step 3: Gumawa at Mag-lock ng Cross-Feature Contracts

```bash
# Ginagawa ni Alice ang Authentication contract na gagamitin nina Bob at Carol
atool team contract new auth-session-v1 --owner alice --kind api --provider auth --consumer users --consumer dashboard --title "Auth Session & Middleware Contract"

# Ginagawa ni Bob ang User Profile contract na gagamitin ni Carol
atool team contract new user-profile-v1 --owner bob --kind api --provider users --consumer dashboard --title "User Profile Read API Contract"
```

Pagkatapos punan ang eksaktong payloads sa `docs/team/contracts/auth-session-v1.md` at `docs/team/contracts/user-profile-v1.md` at linisin ang kanilang `## 5. Open Questions & Ambiguities`, i-lock ang dalawang contract at ang architecture map:

```bash
atool approve contract auth-session-v1
atool approve contract user-profile-v1
atool team validate
atool approve architecture-map
```

#### Step 4: Idagdag ang Specs sa Roadmap at I-assign sa Bawat Developer

```bash
# Idagdag ang 3 features kasama ang dependencies
atool roadmap add --kind feature --title "Authentication" --phase CORE --phase-title "Core Platform"
atool roadmap add --kind feature --title "User Management" --phase CORE --depends-on FEAT-001
atool roadmap add --kind feature --title "Dashboard" --phase CORE --depends-on FEAT-001 --depends-on FEAT-002

# I-assign ang bawat spec (awtomatikong namamana ang globs, DB schemas at contracts ng module!)
atool team assign FEAT-001 --owner alice --module auth --shared shared-ui-kit
atool team assign FEAT-002 --owner bob --module users --shared shared-ui-kit --integration-point "Protect /api/users/* with auth-session-v1 requireAuth()"
atool team assign FEAT-003 --owner carol --module dashboard --shared shared-ui-kit --integration-point "Render greeting and role badge from auth-session-v1 + user-profile-v1"
```

### Paano Nakakatrabaho Nang Independent si Developer B Nang Hindi Nasisira ang Code ni Developer A {#walkthrough-independence}

Tingnan ang nangyayari kapag sinimulan ni **Developer B (`bob`)** ang User Management (`FEAT-002`) habang ginagawa pa ni **Developer A (`alice`)** ang Authentication (`FEAT-001`):

1. **Contract-First Readiness:** Pinapatakbo ni Bob ang `atool team deps FEAT-002`:
   ```terminal
   # shell: PowerShell / Bash
   # caption: Chine-check ni Bob kung puwede nang simulan nang sabay ang FEAT-002 habang ginagawa ni Alice ang FEAT-001
   atool team deps FEAT-002
   ---output---
   READY TO START — FEAT-002 (owner: bob)
                             Upstream Dependencies
   ┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
   ┃ Dependency ┃ Roadmap Status ┃ Readiness      ┃ Shared Contracts┃ Details                                   ┃
   ┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
   │ FEAT-001   │ IN PROGRESS    │ contract_ready │ auth-session-v1 │ Contract-first parallel start unlocked... │
   └────────────┴────────────────┴────────────────┴─────────────────┴───────────────────────────────────────────┘
   ```
   Dahil `approved` na ang `auth-session-v1` (0 open questions), puwedeng patakbuhin agad ni Bob ang `atool roadmap start FEAT-002`! Gumagamit siya ng stub/mock ng `auth-session-v1` sa loob ng `src/users/` at `tests/users/`.
2. **Hiwalay na File at Migration Isolation:** Pag-aari lang ni Bob ang `src/users/**`, `tests/users/**`, at `migrations/users/**`. Kung aksidenteng galawin ni Bob (o ng AI coding agent niya!) ang `src/auth/jwt.ts` o `migrations/auth/001_sessions.sql`, agad itong mahuhuli ng `atool team check FEAT-002`:
   ```terminal
   # shell: PowerShell / Bash
   # caption: Pinipigilan ng boundary guard si Bob na galawin ang authentication files ni Alice
   atool team check FEAT-002 --file src/auth/jwt.ts
   ---output---
       Boundary Violations — FEAT-002 (policy: warn, context: dev)
   ┏━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
   ┃ Level ┃ Code                             ┃ File            ┃ Message                                     ┃
   ┡━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
   │ WARN  │ other_developer_boundary_violation│ src/auth/jwt.ts │ File 'src/auth/jwt.ts' belongs to active    │
   │       │                                  │                 │ feature 'FEAT-001' (owner 'alice').         │
   └───────┴──────────────────────────────────┴─────────────────┴─────────────────────────────────────────────┘
   ```
   At bago ang verification (`--context verify`), awtomatiko itong nagiging **blocking `ERROR`**.
3. **Walang Tahimik na Assumption Drift:** Kung kailangan ni Alice na magdagdag ng `tenantId` sa JWT payload, ia-update niya ang `docs/team/contracts/auth-session-v1.md` at ia-approve muli (`v2`). Sa susunod na patakbuhin ni Bob ang `atool check` o `atool team check FEAT-002`, maglalabas agad ang `atool` ng `upstream_drift` para mai-adjust agad ni Bob ang code bago mag-merge.

### Ano ang Nangyayari Kapag Dalawang Feature ang Kailangang Magbago ng Parehong Shared Resource {#walkthrough-shared-conflict}

Halimbawa, parehong kailangan nina **Bob (`FEAT-002`) at Carol (`FEAT-003`)** ng bagong `AvatarBadge` variant sa loob ng `src/shared/ui/Avatar.tsx` (bahagi ng `shared-ui-kit`, na pag-aari ni `carol`).

Narito ang eksaktong prosesong ipinapatupad ng `atool`:

1. **Nahuhuli ang Direktang Edit ng Consumer:** Kung direkta itong i-edit ni Bob habang nasa `FEAT-002`, magbababala ang `atool team check FEAT-002` ng `shared_resource_unauthorized_edit` dahil `developer` si Bob (read-only consumer ng `shared-ui-kit`).
2. **Owner-Scoped Update o Foundation Spec:** Sa halip na mag-unahan ang dalawang branch sa pag-edit ng `Avatar.tsx`:
   - **Maliit na shared addition:** Hihilingin ni Bob ang pagbabago kay `carol` (na may `role: shared-owner` at may-ari ng `shared-ui-kit`). Gagawin ito ni Carol nang isang beses, backward-compatible, at i-me-merge sa integration branch.
   - **Malaking shared update na nakakaapekto sa maraming specs:** Magdadagdag ang lead ng nakalaang foundation spec (hal., `FEAT-004: Shared AvatarBadge Component`), ilalagay ang `foundation_spec: FEAT-004` sa `architecture-map.yaml` sa ilalim ng `shared_resources`, ia-assign kay `carol`, at tatapusin muna ito bago gamitin ng ibang features.
3. **Re-Sync at Tuloy ang Trabaho:** Ipu-pull nina Bob at Carol ang shared update at mananatiling 100% malinis at hiwalay ang kani-kanilang feature diff sa `src/users/**` at `src/dashboard/**`—iwas merge conflicts!

### Step 5–6: Verification, Integration at Kumpletong Validation {#walkthrough-integration}

1. **Individual Verification → `PENDING INTEGRATION`:**
   - Tinapos ni Alice ang `FEAT-001`, pumasa sa `/agentic-verify FEAT-001`, at nagpatakbo ng `atool roadmap complete FEAT-001` → lumipat sa **`PENDING INTEGRATION`** (dahil nakadepende rito sina `FEAT-002` at `FEAT-003`).
   - Dahil walang upstream dependency ang `FEAT-001`, nagtala si Alice ng contract-compliance evidence sa `specs/FEAT-001-authentication/integration.md` at nagpatakbo ng:
     ```bash
     atool team integrate FEAT-001
     ```
     Ngayon ay **`INTEGRATION COMPLETED`** na ang `FEAT-001`!
2. **Downstream Integration:**
   - Tinapos ni Bob ang `FEAT-002`, nag-verify ng standalone tests (`PENDING INTEGRATION`), pinalitan ang auth stub ng totoong `auth-session-v1` middleware ni Alice, nagpatakbo ng end-to-end Auth + User Management tests, kinumpleto ang `specs/FEAT-002-user-management/integration.md`, at nagpatakbo ng:
     ```bash
     atool team integrate FEAT-002
     ```
   - Tinapos ni Carol ang `FEAT-003`, in-integrate kasama ang `FEAT-001` at `FEAT-002`, nagtala ng full-app integration test evidence sa `specs/FEAT-003-dashboard/integration.md`, at nagpatakbo ng:
     ```bash
     atool team integrate FEAT-003
     ```
3. **Huling Check sa Board:**
   ```terminal
   # shell: PowerShell / Bash
   # caption: Kumpirmahin na lahat ng 3 features ay INTEGRATION COMPLETED na
   atool team board
   ---output---
   ╭─────────────────────── Team Coordination Board ────────────────────────╮
   │ Not Started: 0 | In Progress: 0 | Implemented: 0 |                     │
   │ Pending Integration: 0 | Integration Completed: 3 | Blocked: 0         │
   ╰────────────────────────────────────────────────────────────────────────╯
   Rendered docs/team/BOARD.md
   ```

## Role Governance, Interactive Team Assignment at Collaborative Roadmaps (v0.6.0) {#team-governance-and-roadmap}

Higit pa sa file boundaries at contracts, ginagawa ng **v0.6.0** na aktibong ipinatutupad ang role governance sa Team Mode upang igalang ng AI agents ang awtoridad ng Lead Developer at manatiling nakatuon ang bawat developer sa kanilang naka-assign na features.

### Interactive na Pag-assign ng Team (`/agentic-assign-team` at `validate-roster`) {#assign-team-onboarding}

Sa halip na mano-manong mag-edit ng YAML, patakbuhin ang `/agentic-assign-team` sa AI coding agent gamit ang natural na utos:

```text
/agentic-assign-team

Assign Keith Poncardas as the Lead Developer.
Email: keith@acme.dev
Responsibilities: Architecture, shared foundations, and roadmap governance.

Assign John Doe as a Developer only.
Email: john@acme.dev
Responsibilities: Authentication and user profile features.
```

- **Interactive Clarification at Preview:** Kung may kulang o malabong email, role, o responsibility, magtatanong muna ang `/agentic-assign-team`, awtomatikong gagawa ng malinis na lowercase handles (`keith`, `john`), at magpapakita ng preview table bago mag-save.
- **Deterministic Validation (`atool team validate-roster`):** Tinitiyak ang unique valid emails (`require_email: true`), malinaw na roles (`lead | developer | shared-owner`), at kahit isang Lead Developer (`require_lead: true`).
- **Bootstrap Gating:** Habang `0` pa ang Lead, bukas ang initial setup para mairehistro ang unang Lead; kapag may `>= 1` Lead na, Lead Developer lang ang puwedeng magdagdag, mag-update, o magtanggal ng miyembro sa roster.

### Ipinapatupad na Awtoridad ng Lead vs. Pahintulot ng Developer {#role-authorization}

:::important Ang Feature Access ay HINDI Feature Authorization
Kahit kayang i-clone at basahin ng lahat ng developer ang buong codebase at lahat ng specs, **hindi ito nangangahulugang may pahintulot silang gumawa ng bagong feature, kumuha ng unassigned na gawain, o baguhin ang spec ng ibang developer.**
:::

| Aksyon | Lead Developer (`lead`) | Developer (`developer` / `shared-owner`) |
|---|---|---|
| Mag-configure ng presets, `team mode`, roster (`post-bootstrap`), contracts | Pinapayagan | Harang (`exit 1`) |
| Gumawa ng bagong features (`atool roadmap add --kind feature`, `/agentic-feature`) | Pinapayagan | Harang (`exit 1`) |
| Magpasa ng draft bug reports (`atool roadmap add --kind fix` walang `--start`) | Pinapayagan | Harang by default; puwede kung `allow_dev_bug_draft: true` |
| Mag-assign / mag-reassign / mag-unassign ng owners (`atool team assign\|unassign`) | Pinapayagan | Harang (`exit 1`) |
| Mag-approve ng canonical docs, roadmaps, contracts, specs, fixes, batches | Pinapayagan | Harang (`exit 1`) |
| Mag-start, draft, plan, implement, verify, o block ng **naka-assign** na spec | Pinapayagan (lahat) | Pinapayagan **lang** kung `owner == actor.id` |
| Mag-complete / mag-integrate ng verified **naka-assign** na spec | Pinapayagan | Pinapayagan maliban kung `lead_only_completion: true` (`strict` preset) |
| Mag-bypass ng gates gamit ang `--force` | Pinapayagan | **Laging harang (`force_requires_lead`)** |

- **Fail-Closed Identity sa Mutations:** Kinukuha ng lahat ng mutating commands ang identity mula lang sa `ATOOL_DEVELOPER` o `git config user.email` (para lang sa read-only inspection views tulad ng `status`, `whoami`, `my-work`, `board`, `authorize`, at `roadmap next` ang `--dev <id>`).
- **Preflight Check:** Patakbuhin ang `atool team authorize spec.implement --spec FEAT-002 --json` anumang oras (o umasa sa awtomatikong startup gates sa `atool check` at lahat ng 7 operational SDD skills).

### Team-Oriented Roadmaps at Role-Filtered Actionable Views {#collaborative-roadmap}

Kapag aktibo ang `workflow.mode: team`, sumusuporta ang `docs/roadmap/roadmap.yaml` ng opsyonal na collaborative planning fields na isinusulat ng Lead sa `/agentic-roadmap` (o gamit ang `atool roadmap add`):

- `owner` (awtomatikong naka-sync sa `docs/team/features/<spec-id>.yaml` tuwing `atool team assign` / `unassign` at `atool roadmap add --owner`)
- `priority` (`critical | high | medium | low`)
- `coordination` (`independent | coordinated`) at `parallelizable` (`true | false`)
- `coordination_notes` at `conflict_risks` (awtomatikong pinagsasama sa deterministic path/shared-resource/DB overlap detection)

Sa Team Mode, nire-render ng `atool roadmap render` ang collaborative `docs/roadmap/ROADMAP.md` na may **Lead Developer Responsibilities**, kanya-kanyang **Developer Assignments** tables, **Unassigned Backlog (Lead Triage Required)**, at **Coordination & Conflict Risk Map**—habang nananatiling 100% malinis ang Individual Mode. Kasabay nito, tanging authorized specs lang ng developer ang lumalabas sa `atool roadmap next [--dev <id>]`, `atool team my-work`, at `atool brief --json`.

## Implemented vs Recommended Workflows vs Planned Capabilities {#implemented-vs-planned}

Mahalagang maging malinaw—huwag ipagkamali ang mga planadong ideya sa mga feature na aktwal nang gumagana sa installed CLI mo. Narito ang eksaktong listahan base sa source code ng **v0.6.0**:

| Kakayahan (Capability) | Status | Eksaktong Implementation / Tala |
|---|---|---|
| Pagpalit ng Individual vs Team mode (`workflow.mode`, `atool team init/mode/status`) | **Implemented (v0.4.0)** | Verified sa `src/agentic_tooling/commands/team_cmd.py` at `team.py`. |
| Progressive Team Presets (`lite` \| `standard` \| `strict`), governance config flags (`require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`, `require_architecture_map`), `docs/team/guidelines.md`, `atool team preset`, at pinahusay na dynamic `team-workflow` governance rules | **Implemented (v0.6.0 / `FEAT-017`)** | Verified sa `config.py`, `team.py`, `commands/team_cmd.py`, `frontmatter.py`, at `adapters/__init__.py`. |
| Interactive `/agentic-assign-team` skill (ika-15 built-in skill), required unique emails, `responsibilities` ng bawat miyembro, `>= 1` Lead enforcement, auto-derived member IDs, `atool team member update` at `validate-roster` | **Implemented (v0.6.0 / `FEAT-018`)** | Verified sa `team.py`, `commands/team_cmd.py`, at `assets/core/skills/agentic-assign-team/SKILL.md`. |
| Deterministic role-based feature authorization (`team_auth.py`, `atool team authorize`), fail-closed mutations, read-only `--dev`, zero `--force` bypass para sa Developers, at mandatory authz gates sa CLI + lahat ng SDD skills | **Implemented (v0.6.0 / `FEAT-019`)** | Verified sa `team_auth.py`, `roadmap.py`, `frontmatter.py`, `brief.py`, at `tests/test_team_authorization.py`. |
| Team-Oriented Roadmap engine (`owner`, `priority`, `coordination`/`parallelizable`, `conflict_risks`), bidirectional `roadmap.yaml` ↔ `features/<spec-id>.yaml` owner sync, collaborative `ROADMAP.md`, role-filtered `roadmap next`/`my-work`/`brief`, at pinahusay na `/agentic-roadmap` | **Implemented (v0.6.0 / `FEAT-020` at `FEAT-021`)** | Verified sa `roadmap.py`, `team_board.py`, `brief.py`, `tests/test_team_roadmap.py`, at `tests/test_team_governance_e2e.py`. |
| Architecture map (`modules`, `shared_resources`, `db_schemas`, `migration_paths`), isolated `docs/team/features/<spec-id>.yaml`, versioned `docs/team/contracts/<id>.md`, contract-first `deps`, boundary `check`, 6-state `BOARD.md` at `integrate` gate | **Implemented (v0.4.0)** | Verified sa `team_boundaries.py`, `team_guards.py`, at `team_board.py`. |
| Pagsasama ng Team Mode at `atool git` (`auto_branch_per_feature`, GitHub PR reviews, CI checks para sa `atool team validate` at `atool team check`) | **Recommended Workflow** | Gumagana na ngayon gamit ang kasalukuyang `atool team` + `atool git` commands at standard Git hosting (GitHub/GitLab). |
| Opt-in legacy AI rules importer (`atool migrate --import-rules`) at GitHub Actions PyPI CI pipeline (`PHASE-5`: `P5-S1`, `P5-S2`) | **Planned (`PLANNED` sa roadmap)** | Nakalista sa `docs/roadmap/roadmap.yaml` sa ilalim ng `PHASE-5`; **hindi pa implemented**. |
| Hosted cloud SaaS dashboard, real-time WebSocket presence, o server-side Git hook enforcement | **Not Implemented / Out of Scope** | Sadyang zero-LLM, local-first, at Git-tracked CLI tool ang `atool` na walang external servers. |

:::tip Susunod na Hakbang
Tuklasin ang [Dokumentasyon ng Bawat Feature](doc:features/day1-sdd) para sa detalyadong 9-part guide ng bawat kakayahan, o tingnan ang [Mga Command at CLI Reference](doc:commands-and-usage) para sa kumpletong flags ng `atool team`.
:::
