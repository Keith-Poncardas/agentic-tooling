---
title: Team Development Mode (v0.6.0)
description: Complete guide to optional multi-developer Team Mode—progressive governance presets (lite/standard/strict), team guidelines, dynamic authorization rules, architectural boundaries, shared resource governance, versioned cross-feature contracts, 6-state integration tracking, a 3-developer walkthrough, and an implemented-vs-planned matrix.
badge: v0.6.0
keywords: [team mode, v0.6.0, v0.4.0, preset, lite, standard, strict, guidelines, governance, multi-developer, atool team, boundaries, contracts, shared resources, integration, architecture-map, roster, board, my-work]
---

## Why Team Mode Exists {#overview}

Most multi-developer problems happen **before anyone writes code**—when a team simply splits a flat coding checklist without first defining how features interact. That leads to six predictable failures:

1. A developer implements a feature based on **outdated assumptions** about another module.
2. Two developers independently write **conflicting versions** of the same helper, component, or logic.
3. A feature starts before a required **shared component** exists.
4. A consumer builds against an **undefined API, service, or data structure**.
5. Two branches create **conflicting database migrations** or modify the same shared file.
6. Independently finished features **fail when integrated together**.

**Team Mode**—introduced in **v0.4.0** and expanded into a full role-governed workflow in **v0.6.0**—solves this with progressive presets (`lite` | `standard` | `strict`), interactive `/agentic-assign-team` onboarding, enforced Lead Developer vs. Developer feature authorization, collaborative Team-Oriented Roadmaps, explicit file/database/shared-resource boundaries, versioned cross-feature contracts, and an optional integration verification gate.

:::note 100% Optional & Modular
Team Mode is strictly opt-in (`workflow.mode: individual` remains the default). Solo projects incur zero `docs/team/` files and zero extra rules. You can enable Team Mode on day one or add it later without rewriting existing specs.
:::

## Choosing Individual Mode vs Team Mode {#individual-vs-team}

| Dimension | Individual Mode (`individual`) | Team Mode (`team`, v0.6.0) |
|---|---|---|
| **Best for** | Solo developer building all features alone | 2+ developers or squads working concurrently |
| **Default config** | Default on `atool init` / `atool migrate` | Opt-in via `--team`, `--mode team`, or `atool team init` (defaults to lightweight `lite` preset) |
| **Workspace files** | None (`docs/team/` is not created) | `docs/team/{roster.yaml, guidelines.md, features/, BOARD.md}` (+ `architecture-map.yaml`, `contracts/` in `standard`/`strict`) |
| **Role authorization** | Single developer has full control | Enforced Lead Developer authority vs. Developer assigned-spec scope (`team_auth.py`, fail-closed mutations) |
| **Parallel specs** | 1 active feature spec at a time (`FIX-*` bypasses) | Owner-isolated parallel specs across distinct developers (`allow_parallel_across_owners: true`) |
| **Dependency readiness** | Upstream spec must be `IMPLEMENTED` | Satisfied **or** `contract_ready` once shared contract is `approved` |
| **Feature lifecycle** | 5 states (`PLANNED`, `IN PROGRESS`, `IMPLEMENTED`, `BLOCKED`, `SUPERSEDED`) | 6 active states (adds `PENDING INTEGRATION` → `INTEGRATION COMPLETED`) |
| **Dynamic agent rules** | `team-workflow` rule pruned automatically | `team-workflow` rule compiled into all enabled AI adapters |

## Enabling Team Mode & Scaffolding `docs/team/` {#enable-team-mode}

You can enable Team Mode in three ways—every path is non-destructive:

1. **When creating a new project:**
   ```bash
   atool init --team                        # Defaults to the lightweight 'lite' preset
   atool init --team --team-preset standard # Full architecture-map + integration gate
   ```
2. **When onboarding an existing project:**
   ```bash
   atool migrate --team --from README.md
   atool migrate --team --team-preset standard --from README.md
   ```
3. **On an already-initialized `atool` project:**
   ```terminal
   # shell: PowerShell / Bash
   # caption: Enable Team Mode with the default 'lite' preset and scaffold docs/team/ safely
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

What `atool team init` creates (all Git-tracked, human-readable, and UTF-8 LF):

```text
docs/team/
├── roster.yaml              # Registered developers, roles, emails, and squads
├── guidelines.md            # Human-editable collaboration guidelines compiled into AI agent rules
├── architecture-map.yaml    # Disjoint modules, file globs, shared resources & DB ownership (scaffolded in standard/strict)
├── contracts/               # Versioned cross-feature API/service/data/event/UI/schema contracts
├── features/                # One isolated <spec-id>.yaml per assigned spec (zero merge conflicts!)
└── BOARD.md                 # Generated centralized coordination board (do not hand-edit)
```

### Progressive Team Presets & Governance Rules (`lite` | `standard` | `strict`) {#team-presets}

Instead of forcing every team to configure all Team Mode knobs upfront, `atool` ships three progressive presets (`workflow.team.preset`) that you can switch anytime via `atool team preset <lite|standard|strict>`:

| Preset | Best For | Architecture Map | Integration Gate | Boundary Check | Lead-Only Completion |
|---|---|---|---|---|---|
| **`lite`** *(default for new teams)* | Small teams (2–5 devs) wanting clean role governance & ownership without YAML boilerplate | Optional (`false`) | Off (`false`) | `warn` | `false` |
| **`standard`** *(auto-inferred for upgraded v0.4.0 repos)* | Teams using disjoint modules, shared contracts, and 6-state integration tracking | Required (`true`) | On (`true`) | `warn` | `false` |
| **`strict`** | High-rigor / regulated teams needing strict boundaries and Lead completion sign-off | Required (`true`) | On (`true`) | `strict` | `true` |

```bash
atool team preset standard    # Upgrade from lite -> standard (scaffolds architecture-map.yaml & re-syncs adapters)
atool team preset strict      # Enable strict boundary enforcement + Lead-only completion sign-off
```

Every preset also compiles the upgraded dynamic `team-workflow` rule across all 6 AI adapters—encoding **Feature Access != Feature Authorization** (codebase access does not grant permission to modify unassigned features), the Lead Developer vs. Developer authority matrix, and any custom rules you write inside `docs/team/guidelines.md`. Individual flags (`workflow.team.allow_dev_bug_draft`, `workflow.team.lead_only_completion`, `workflow.team.boundary_enforcement`, etc.) can still be overridden independently via `atool config set`.

:::tip Switching Modes Non-Destructively
Run `atool team mode individual` to pause Team Mode and prune the dynamic `team-workflow` adapter rule—your `docs/team/` files are preserved untouched so you can re-enable Team Mode anytime with `atool team mode team`.
:::

## Defining Team Members, Roles & Active Identity {#roster-and-identity}

Every developer or squad participating in the repository is registered in `docs/team/roster.yaml` using a lowercase slug ID (`alice`, `bob`, `dev-a`, `auth-squad`).

### Supported Roles (`src/agentic_tooling/team.py`) {#roster-roles}

| Role | Meaning & Privileges |
|---|---|
| `developer` | Default role. Owns assigned modules/features; has **read-only** consumer access to `shared_resources` unless implementing a designated `foundation_spec`. |
| `shared-owner` | Designated maintainer of shared components, services, utilities, or core schemas. Authorized by boundary guards to edit `shared_resources` paths. |
| `lead` | Technical lead / architect. Authorized to coordinate architecture maps, contracts, integration sign-offs, and privileged `shared_resources` changes. |

### Registering Members & Verifying Identity {#roster-commands}

```terminal
# shell: PowerShell / Bash
# caption: Add developers and inspect the team roster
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

### How `atool` Resolves Who You Are (`atool team whoami`) {#identity-resolution}

Commands like `atool team my-work` and `atool team status` automatically detect your active developer handle in this exact priority order:

1. **Explicit flag:** `--dev <id>` (e.g., `atool team my-work --dev bob`)
2. **Environment variable:** `ATOOL_DEVELOPER=<id>` (PowerShell: `$env:ATOOL_DEVELOPER="bob"`, Bash: `export ATOOL_DEVELOPER=bob`)
3. **Git email match:** Matches `git config user.email` case-insensitively against `email` in `docs/team/roster.yaml`

Verify your resolved identity anytime:

```terminal
# shell: PowerShell / Bash
# caption: Check which developer handle atool resolves on your machine
atool team whoami
---output---
bob — Bob Santos <bob@acme.dev> (role: developer | team: users, source: `git-email`)
```

## Architectural Boundaries, Shared Resources & DB Ownership {#architecture-and-boundaries}

Before any feature is assigned, the lead (or `/agentic-team`) partitions the system inside **`docs/team/architecture-map.yaml`**. This file carries YAML `metadata` (`status: draft | approved`, `version`, `updated_at`, `upstream_hashes`) so `atool check` tracks SHA-256 drift automatically.

### Module & File/Directory Ownership {#module-boundaries}

Each entry in `modules:` defines a single architectural boundary:
- `id` & `name`: Unique lowercase slug and readable name (e.g., `auth`, `users`, `dashboard`).
- `owner`: Registered member ID from `roster.yaml`.
- `responsibilities`: Clear list of what this module owns (separation of concerns).
- `paths`: POSIX glob patterns (`src/auth/**`, `tests/auth/**`) exclusively owned by this module.
- `provides_contracts` / `consumes_contracts`: Contract IDs this module exposes or depends on.

`atool team validate` uses glob-overlap analysis (`paths_overlap()`) to **deterministically reject overlapping file/directory ownership** across different owners before work begins.

### Shared Components, Services, Utilities & `foundation_spec` {#shared-resources}

Shared code (UI design kit, HTTP client, logging helper, base auth types) belongs in `shared_resources:` instead of inside a single feature module:

- Supported `kind` values: `component`, `service`, `utility`, `resource`, `schema`.
- `owner`: Must be a registered roster member (usually a `shared-owner` or `lead`).
- `paths`: Exact file/directory globs for the shared primitive.
- `foundation_spec` *(optional)*: Roadmap spec ID that builds this shared primitive. If set and not yet `IMPLEMENTED` / `INTEGRATION COMPLETED`, any dependent feature using this shared resource is flagged as **blocked** by `atool team deps` so nobody builds on missing foundations.
- `read_only_for_consumers: true`: Enforces that feature developers can **import and use** the shared code, but cannot silently edit it during feature work.

### Database Schema & Migration Ownership {#db-ownership}

To prevent two developers from altering the same table or colliding migration numbering:
- Declare `db_schemas:` (e.g., `["auth_sessions", "refresh_tokens"]`) and `migration_paths:` (e.g., `["migrations/auth/**"]`) on each module or feature assignment.
- `atool team validate` rejects conflicting DB schema ownership and overlapping `migration_paths` across different owners.
- During development, `atool team check` raises `db_migration_boundary_violation` if a developer edits another owner's migration directory.

### Validating & Approving the Architecture Map {#validate-architecture}

```terminal
# shell: PowerShell / Bash
# caption: Validate all boundaries and lock the architecture map once clean
atool team validate
atool approve architecture-map
---output---
Team boundaries valid (3 module(s), 2 shared resource(s), 2/2 approved contract(s), 3 assigned feature(s)).
Approved architecture-map (v2, hash 7c3a91e4)
  • Updated docs/team/architecture-map.yaml
```

## Versioned Cross-Feature Contracts & SHA-256 Drift Locks {#contracts-and-drift}

Whenever Feature B needs an API endpoint, service method, data payload, event, UI prop shape, or shared schema from Feature A, define a **versioned contract** in `docs/team/contracts/<contract-id>.md`.

Supported contract kinds (`--kind`): `api`, `service`, `data`, `event`, `ui`, `schema`.

```terminal
# shell: PowerShell / Bash
# caption: Create a cross-feature API contract and inspect contracts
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

Every contract starts with `status: draft` and an explicit `## 5. Open Questions & Ambiguities` checklist item.
1. Both provider (`alice`) and consumers (`bob`, `carol`) finalize exact request/response shapes, error codes, and backward-compatibility rules in `docs/team/contracts/auth-session-v1.md`.
2. Clear all `- [ ]` open questions (using `/agentic-grill` or direct review).
3. Lock the contract with:
   ```bash
   atool approve contract auth-session-v1
   ```
   *(Deterministic gate: `atool approve contract` refuses approval if any `- [ ]` open question remains.)*
4. **Automatic SHA-256 Drift Detection:** Whenever a spec consumes an approved contract, `atool check` and `atool team check` hash `docs/team/contracts/<id>.md` and `docs/team/architecture-map.yaml`. If the provider later edits `auth-session-v1.md`, every consumer's `atool check` immediately flags `upstream_drift` so nobody implements against stale assumptions!

## Dividing Requirements, Assigning Features & Dependency Analysis {#assignments-and-dependencies}

### Isolated Per-Spec Assignment Files (`docs/team/features/`) {#isolated-assignments}

Instead of putting every assignment in one giant shared file (which causes Git merge conflicts every day), `atool team assign` writes one small isolated file per spec at **`docs/team/features/<spec-id>.yaml`**.

When you pass `--module <id>`, `atool team assign` automatically **inherits** that module's `paths`, `db_schemas`, `migration_paths`, `provides_contracts`, and `consumes_contracts`—and runs a dry-run `validate_team_boundaries()` check *before* writing to disk so conflicting assignments are blocked immediately:

```terminal
# shell: PowerShell / Bash
# caption: Assign a feature spec to a developer with inherited module boundaries
atool team assign FEAT-002 --owner bob --module users --shared shared-ui-kit --integration-point "Validate JWT via auth-session-v1 middleware"
---output---
Assigned FEAT-002 -> bob (docs/team/features/FEAT-002.yaml)
```

### Contract-First Parallel Execution (`atool team deps`) {#contract-first-parallel}

In Individual Mode, if `FEAT-002` depends on `FEAT-001`, you must wait until `FEAT-001` is completely `IMPLEMENTED`.

In **Team Mode**, `atool team deps <spec-id>` checks whether an **approved shared contract** connects the upstream provider and downstream consumer:
- **`satisfied`**: Upstream spec is already `IMPLEMENTED` or `INTEGRATION COMPLETED`.
- **`contract_ready`**: Upstream spec is still `PLANNED` or `IN PROGRESS`, **but** every shared contract between them is `approved` with 0 open questions and every `foundation_spec` is complete. Developer B can start immediately in parallel against the locked contract!
- **`blocked`**: Upstream spec is unfinished **and** the shared contract is missing, still `draft`, or has unresolved open questions (or a required `foundation_spec` is unfinished).

When `atool roadmap start <spec-id>` runs in Team Mode:
- Multiple distinct owners can work `IN PROGRESS` simultaneously (`allow_parallel_across_owners: true`).
- Each individual developer is still protected from juggling too many specs at once (`max_active_per_developer: 1` by default).
- Active boundary overlaps across currently `IN PROGRESS` specs are blocked automatically.
- If `workflow.git.enabled: true` and `workflow.team.auto_branch_per_feature: true` (and the Git working tree is clean), `atool roadmap start` automatically creates/switches to the feature branch for that spec!

## Preventing Overlapping Edits With Boundary Guards (`atool team check`) {#boundary-guards}

While implementing, run `atool team check <spec-id>` (or pass `--file <path>` to dry-run specific paths). It inspects your Git working tree (staged, unstaged, and untracked files) plus contract drift and checks four guard rules:

| Violation Code | Trigger | Actionable Fix |
|---|---|---|
| `shared_resource_unauthorized_edit` | A `developer` modifies a `shared_resources` path owned by someone else (outside its `foundation_spec`). | Propose the change via the `shared-owner`/`lead` or a `foundation_spec`. |
| `db_migration_boundary_violation` | A file touches another developer's or module's `migration_paths`. | Keep migrations inside your own `migration_paths` or coordinate a shared foundation migration. |
| `other_developer_boundary_violation` | A file belongs to another developer's active feature or module `paths`. | Communicate via an approved contract instead of editing their files. |
| `outside_declared_boundary` | A file falls outside your spec's `owned_paths` (and is not ignored SDD metadata like `specs/<id>-*/`, `docs/roadmap/`, or `.agentic/memory/`). | Keep edits inside `owned_paths` or update `docs/team/features/<spec-id>.yaml`. |

### Configurable Policy (`workflow.team.boundary_enforcement`) {#enforcement-policy}

| Setting | Behavior in `--context dev` / `check` | Behavior in `--context verify` / `integrate` |
|---|---|---|
| `warn` *(default)* | Prints table of warnings, exits `2` (`EXIT_WARN`) | Always escalates to **blocking error** (exits `1`) |
| `strict` | Blocks immediately with `ERROR` (exits `1`) | Blocks with `ERROR` (exits `1`) |
| `off` | Reports violations as `INFO`, exits `0` | Reports as `INFO`, exits `0` |

*(Need an intentional one-off escape hatch during a coordinated refactor? Pass `--override` to `atool team check`.)*

## Centralized Tracking Board, Developer Views & 6-State Integration Gate {#coordination-and-integration}

### The 6 Team Mode Feature States {#six-states}

`atool` maps roadmap statuses cleanly to the 6 team coordination states:

| Board State | `roadmap.yaml` Status | Meaning |
|---|---|---|
| **Not Started** | `PLANNED` | Scoped on the roadmap; check `can_start` for dependency/contract readiness |
| **In Progress** | `IN PROGRESS` | Actively being implemented by its assigned owner |
| **Implemented** | `IMPLEMENTED` | Verified standalone feature with no cross-feature dependencies/contracts/integration points (or `require_integration_gate: false`) |
| **Pending Integration** | `PENDING INTEGRATION` | Feature passed `/agentic-verify` and `atool roadmap complete`, and now awaits cross-feature integration testing (`specs/<id>/integration.md`) |
| **Integration Completed** | `INTEGRATION COMPLETED` | Passed `atool team integrate <spec-id>`: upstream deps complete, `integration.md` checked, zero contract drift, and `atool verify` passed |
| **Blocked** | `BLOCKED` | Paused with an explicit `blocked_reason` via `atool roadmap block` |

*(Historical replaced specs remain tracked separately as `SUPERSEDED`.)*

### `atool team board` & `atool team my-work` {#board-and-my-work}

- **`atool team board`**: Displays the centralized status summary, every feature's owner/module/status/dependencies/readiness, the Pending Integration Queue, and available shared components—and automatically regenerates **`docs/team/BOARD.md`** (filterable with `--owner <id>` or `--status <STATUS>`).
- **`atool team my-work`**: Shows a personal dashboard for the resolved developer: your assigned features, which ones can start now, which shared components are ready to import, your relevant contracts, and any blocking dependencies.
- **`atool brief --json`**: Automatically embeds a `team` digest in Team Mode so AI coding agents immediately see active assignments, boundaries, and contracts.

### Validating Integration (`integration.md` + `atool team integrate`) {#integration-gate}

When `workflow.team.require_integration_gate: true` (the default) and a spec has dependencies, provided/consumed contracts, or declared `integration_points`, running `atool roadmap complete <spec-id>` automatically transitions it to **`PENDING INTEGRATION`** instead of skipping straight to done.

To advance to **`INTEGRATION COMPLETED`**:
1. Merge or pull the upstream dependency's completed code.
2. Run cross-feature contract and integration tests and record verified `[x]` checkboxes in **`specs/<spec-id>-<slug>/integration.md`**.
3. Run:
   ```terminal
   # shell: PowerShell / Bash
   # caption: Run the deterministic integration verification gate
   atool team integrate FEAT-002
   ---output---
   Integrated FEAT-002 -> INTEGRATION COMPLETED (phase CORE-APP: IN PROGRESS)
   Updated docs/team/BOARD.md
   ```
`atool team integrate` deterministically verifies **all four gates** before stamping `INTEGRATION COMPLETED`:
1. All upstream `depends_on` specs are `IMPLEMENTED` or `INTEGRATION COMPLETED`.
2. `specs/<spec-id>-<slug>/integration.md` exists with at least one `[x]` item and zero unchecked `[ ]` items.
3. Zero contract or `architecture-map.yaml` SHA-256 drift.
4. Configured `atool verify` checks pass (unless `--skip-verify` is explicitly passed).

## Realistic 3-Developer Walkthrough (Auth, User Management & Dashboard) {#three-dev-walkthrough}

Let's walk through a real 3-developer team building a SaaS web app called **TeamPulse**:

- **Developer A (`alice`, role: `lead`)** — Responsible for **Authentication (`FEAT-001`)**
- **Developer B (`bob`, role: `developer`)** — Responsible for **User Management (`FEAT-002`)**
- **Developer C (`carol`, role: `shared-owner`)** — Responsible for **Dashboard (`FEAT-003`)** plus the shared UI/HTTP kit (`shared-ui-kit`)

### Architecture & Dependency Map {#walkthrough-architecture}

```mermaid caption="TeamPulse 3-developer architectural boundaries, shared contracts, and dependencies"
flowchart LR
    subgraph Shared["Shared Primitives (Owner: carol / shared-owner)"]
        UI["shared-ui-kit<br/>src/shared/ui/**<br/>(Read-only for consumers)"]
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

### Step 1–4: Roster, Architecture Map, Contracts & Feature Assignments {#walkthrough-setup}

#### Step 1: Enable Team Mode & Register the 3 Developers

```bash
atool team init --no-seed-git
atool team member add alice --name "Alice (Dev A)" --role lead --email "alice@teampulse.dev"
atool team member add bob   --name "Bob (Dev B)"   --role developer --email "bob@teampulse.dev"
atool team member add carol --name "Carol (Dev C)" --role shared-owner --email "carol@teampulse.dev"
```

#### Step 2: Define Disjoint Boundaries in `docs/team/architecture-map.yaml`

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
      - Login, signup, password hashing, JWT session issuance & verification middleware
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
      - User profiles, roles, invitations, and account settings CRUD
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
      - Overview widgets, activity feeds, and KPI summary cards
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

#### Step 3: Create & Lock Cross-Feature Contracts

```bash
# Alice defines the Authentication contract consumed by Bob & Carol
atool team contract new auth-session-v1 --owner alice --kind api --provider auth --consumer users --consumer dashboard --title "Auth Session & Middleware Contract"

# Bob defines the User Profile contract consumed by Carol
atool team contract new user-profile-v1 --owner bob --kind api --provider users --consumer dashboard --title "User Profile Read API Contract"
```

After filling in the exact TypeScript/REST payloads in `docs/team/contracts/auth-session-v1.md` and `docs/team/contracts/user-profile-v1.md` and clearing their `## 5. Open Questions & Ambiguities` items, lock both contracts and the architecture map:

```bash
atool approve contract auth-session-v1
atool approve contract user-profile-v1
atool team validate
atool approve architecture-map
```

#### Step 4: Add Specs to Roadmap & Assign Each Developer

```bash
# Add the 3 features with explicit dependencies
atool roadmap add --kind feature --title "Authentication" --phase CORE --phase-title "Core Platform"
atool roadmap add --kind feature --title "User Management" --phase CORE --depends-on FEAT-001
atool roadmap add --kind feature --title "Dashboard" --phase CORE --depends-on FEAT-001 --depends-on FEAT-002

# Assign each spec to its developer (inherits module globs, DB schemas & contracts!)
atool team assign FEAT-001 --owner alice --module auth --shared shared-ui-kit
atool team assign FEAT-002 --owner bob --module users --shared shared-ui-kit --integration-point "Protect /api/users/* with auth-session-v1 requireAuth()"
atool team assign FEAT-003 --owner carol --module dashboard --shared shared-ui-kit --integration-point "Render greeting and role badge from auth-session-v1 + user-profile-v1"
```

### How Developer B Works Independently Without Breaking Developer A {#walkthrough-independence}

Look at what happens when **Developer B (`bob`)** starts User Management (`FEAT-002`) while **Developer A (`alice`)** is still building Authentication (`FEAT-001`):

1. **Pre-Start Contract Readiness:** Bob runs `atool team deps FEAT-002`:
   ```terminal
   # shell: PowerShell / Bash
   # caption: Bob checks if FEAT-002 can start in parallel while Alice builds FEAT-001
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
   Because `auth-session-v1` is `approved` with zero open questions, Bob can run `atool roadmap start FEAT-002` immediately! Bob codes against a mock/stub of `auth-session-v1` inside `src/users/` and `tests/users/`.
2. **Disjoint File & Migration Isolation:** Bob only owns `src/users/**`, `tests/users/**`, and `migrations/users/**`. If Bob (or Bob's AI coding agent!) accidentally edits `src/auth/jwt.ts` or `migrations/auth/001_sessions.sql`, running `atool team check FEAT-002` immediately catches it:
   ```terminal
   # shell: PowerShell / Bash
   # caption: Boundary guard blocks Bob from touching Alice's authentication files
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
   And before verification (`--context verify`), that warning automatically escalates to a **hard blocking `ERROR`**.
3. **Zero Silent Assumption Drift:** If Alice needs to add a `tenantId` field to the JWT payload, Alice updates `docs/team/contracts/auth-session-v1.md` and re-approves it (`v2`). The next time Bob runs `atool check` or `atool team check FEAT-002`, `atool` flags `upstream_drift` on `auth-session-v1` so Bob updates his code before merge—never discovering a broken integration on release day.

### What Happens When Two Features Must Modify the Same Shared Resource {#walkthrough-shared-conflict}

Suppose **both Bob (`FEAT-002`) and Carol (`FEAT-003`)** realize they need a new `AvatarBadge` variant inside `src/shared/ui/Avatar.tsx` (part of `shared-ui-kit`, owned by `carol`).

Here is the exact conflict-free flow enforced by `atool`:

1. **Direct Consumer Edit Is Caught:** If Bob directly edits `src/shared/ui/Avatar.tsx` while working on `FEAT-002`, `atool team check FEAT-002` flags `shared_resource_unauthorized_edit` because Bob is a `developer` (read-only consumer of `shared-ui-kit`).
2. **Owner-Scoped Update or Foundation Spec:** Instead of two developers racing to edit `Avatar.tsx` on separate branches:
   - **Small shared addition:** Bob requests the change from `carol` (who has `role: shared-owner` and owns `shared-ui-kit`). Carol makes the backward-compatible change once and publishes/merges it to the integration branch.
   - **Major shared change affecting multiple specs:** The lead registers a dedicated foundation spec (e.g., `FEAT-004: Shared AvatarBadge Component`), links `foundation_spec: FEAT-004` in `architecture-map.yaml` under `shared_resources`, assigns it to `carol`, and completes it before dependent features consume it.
3. **Re-Sync & Continue:** Both Bob and Carol pull the shared update and keep their own feature diffs 100% isolated inside `src/users/**` and `src/dashboard/**`—eliminating merge conflicts on shared components!

### Step 5–6: Verification, Integration & Complete Validation {#walkthrough-integration}

1. **Individual Verification → `PENDING INTEGRATION`:**
   - Alice finishes `FEAT-001`, passes `/agentic-verify FEAT-001`, and runs `atool roadmap complete FEAT-001` → status becomes **`PENDING INTEGRATION`** (because `FEAT-002` and `FEAT-003` depend on it / consume `auth-session-v1`).
   - Since `FEAT-001` has no upstream dependencies of its own, Alice records contract-compliance evidence in `specs/FEAT-001-authentication/integration.md` and runs:
     ```bash
     atool team integrate FEAT-001
     ```
     `FEAT-001` is now **`INTEGRATION COMPLETED`**!
2. **Downstream Integration:**
   - Bob finishes `FEAT-002`, verifies standalone tests (`PENDING INTEGRATION`), swaps his auth stub for Alice's real `auth-session-v1` middleware, runs end-to-end Auth + User Management integration tests, checks off `specs/FEAT-002-user-management/integration.md`, and runs:
     ```bash
     atool team integrate FEAT-002
     ```
   - Carol finishes `FEAT-003`, integrates against both `FEAT-001` and `FEAT-002`, records full-app integration test evidence in `specs/FEAT-003-dashboard/integration.md`, and runs:
     ```bash
     atool team integrate FEAT-003
     ```
3. **Final Board Check:**
   ```terminal
   # shell: PowerShell / Bash
   # caption: Confirm all 3 features reached INTEGRATION COMPLETED
   atool team board
   ---output---
   ╭─────────────────────── Team Coordination Board ────────────────────────╮
   │ Not Started: 0 | In Progress: 0 | Implemented: 0 |                     │
   │ Pending Integration: 0 | Integration Completed: 3 | Blocked: 0         │
   ╰────────────────────────────────────────────────────────────────────────╯
   Rendered docs/team/BOARD.md
   ```

## Role Governance, Interactive Team Assignment & Collaborative Roadmaps (v0.6.0) {#team-governance-and-roadmap}

Beyond file boundaries and contracts, **v0.6.0** upgrades Team Mode into an actively enforced, role-governed workflow so AI agents respect Lead Developer authority and keep every developer focused strictly on their assigned features.

### Interactive Team Assignment (`/agentic-assign-team` & `validate-roster`) {#assign-team-onboarding}

Instead of hand-editing YAML, run `/agentic-assign-team` inside your AI coding agent with natural-language instructions:

```text
/agentic-assign-team

Assign Keith Poncardas as the Lead Developer.
Email: keith@acme.dev
Responsibilities: Architecture, shared foundations, and roadmap governance.

Assign John Doe as a Developer only.
Email: john@acme.dev
Responsibilities: Authentication and user profile features.
```

- **Interactive Clarification & Preview:** If an email, role, or responsibility is missing or conflicting, `/agentic-assign-team` asks targeted follow-up questions, auto-derives clean lowercase handles (`keith`, `john`), and previews the full roster table before saving.
- **Deterministic Validation (`atool team validate-roster`):** Enforces format-validated unique emails (`require_email: true`), explicit roles (`lead | developer | shared-owner`), and at least one Lead Developer (`require_lead: true`).
- **Bootstrap Gating:** Before any Lead exists (`0` Leads), initial setup is open so you can register your first Lead; once `>= 1` Lead exists, only a Lead Developer can add, update, or remove roster members.

### Enforced Lead Authority vs. Developer Authorization {#role-authorization}

:::important Feature Access Is NOT Feature Authorization
Every developer can clone the repository and read all specifications, **but codebase access does not grant permission to create features, claim unassigned work, or modify another developer's specs.**
:::

| Action | Lead Developer (`lead`) | Developer (`developer` / `shared-owner`) |
|---|---|---|
| Configure presets, `team mode`, roster (`post-bootstrap`), contracts | Allowed | Blocked (`exit 1`) |
| Create new features (`atool roadmap add --kind feature`, `/agentic-feature`) | Allowed | Blocked (`exit 1`) |
| Submit draft bug reports (`atool roadmap add --kind fix` without `--start`) | Allowed | Blocked by default; allowed if `allow_dev_bug_draft: true` |
| Assign / reassign / unassign feature owners (`atool team assign\|unassign`) | Allowed | Blocked (`exit 1`) |
| Approve canonical docs, roadmaps, contracts, specs, fixes, batches | Allowed | Blocked (`exit 1`) |
| Start, draft, plan, implement, verify, or block **assigned** spec | Allowed (any spec) | Allowed **only** on `owner == actor.id` |
| Complete / integrate verified **assigned** spec | Allowed | Allowed unless `lead_only_completion: true` (`strict` preset) |
| Bypass workflow gates with `--force` | Allowed | **Always blocked (`force_requires_lead`)** |

- **Fail-Closed Identity on Mutations:** All mutating commands resolve identity strictly from `ATOOL_DEVELOPER` or `git config user.email` (`--dev <id>` is permitted only on read-only inspection views like `status`, `whoami`, `my-work`, `board`, `authorize`, and `roadmap next`).
- **Preflight Check:** Run `atool team authorize spec.implement --spec FEAT-002 --json` anytime (or rely on automatic startup gates built into `atool check` and all 7 operational SDD skills).

### Team-Oriented Roadmaps & Role-Filtered Actionable Views {#collaborative-roadmap}

When `workflow.mode: team` is active, `docs/roadmap/roadmap.yaml` supports optional collaborative planning fields authored by the Lead during `/agentic-roadmap` (or via `atool roadmap add`):

- `owner` (synced automatically with `docs/team/features/<spec-id>.yaml` on `atool team assign` / `unassign` and `atool roadmap add --owner`)
- `priority` (`critical | high | medium | low`)
- `coordination` (`independent | coordinated`) & `parallelizable` (`true | false`)
- `coordination_notes` & `conflict_risks` (merged automatically with deterministic path/shared-resource/DB overlap detection)

Running `atool roadmap render` in Team Mode generates a collaborative `docs/roadmap/ROADMAP.md` showing **Lead Developer Responsibilities**, per-Developer **Developer Assignments** tables, **Unassigned Backlog (Lead Triage Required)**, and a **Coordination & Conflict Risk Map**—while Individual Mode stays 100% solo with zero team noise. Meanwhile, `atool roadmap next [--dev <id>]`, `atool team my-work`, and `atool brief --json` filter Developers' actionable queues strictly to their own authorized specs.

## Implemented vs Recommended Workflows vs Planned Capabilities {#implemented-vs-planned}

Transparency matters—do not mistake planned roadmap ideas for features that already exist in your installed CLI. Here is the exact source-verified boundary for **v0.6.0**:

| Capability | Status | Exact Implementation / Notes |
|---|---|---|
| Individual vs Team mode switching (`workflow.mode`, `atool team init/mode/status`) | **Implemented (v0.4.0)** | Verified in `src/agentic_tooling/commands/team_cmd.py` & `team.py`. |
| Progressive Team Presets (`lite` \| `standard` \| `strict`), governance config flags (`require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`, `require_architecture_map`), `docs/team/guidelines.md`, `atool team preset`, and upgraded dynamic `team-workflow` governance rules | **Implemented (v0.6.0 / `FEAT-017`)** | Verified in `config.py`, `team.py`, `commands/team_cmd.py`, `frontmatter.py`, and `adapters/__init__.py`. |
| Interactive `/agentic-assign-team` skill (15th built-in skill), required unique emails, member `responsibilities`, `>= 1` Lead enforcement, deterministic ID auto-derivation, `atool team member update` & `validate-roster` | **Implemented (v0.6.0 / `FEAT-018`)** | Verified in `team.py`, `commands/team_cmd.py`, and `assets/core/skills/agentic-assign-team/SKILL.md`. |
| Deterministic role-based feature authorization (`team_auth.py`, `atool team authorize`), fail-closed mutations, read-only `--dev`, zero `--force` bypass for Developers, and mandatory authz gates across CLI + all SDD skills | **Implemented (v0.6.0 / `FEAT-019`)** | Verified in `team_auth.py`, `roadmap.py`, `frontmatter.py`, `brief.py`, and `tests/test_team_authorization.py`. |
| Team-Oriented Roadmap engine (`owner`, `priority`, `coordination`/`parallelizable`, `conflict_risks`), bidirectional `roadmap.yaml` ↔ `features/<spec-id>.yaml` owner sync, collaborative `ROADMAP.md`, role-filtered `roadmap next`/`my-work`/`brief`, and upgraded `/agentic-roadmap` | **Implemented (v0.6.0 / `FEAT-020` & `FEAT-021`)** | Verified in `roadmap.py`, `team_board.py`, `brief.py`, `tests/test_team_roadmap.py`, and `tests/test_team_governance_e2e.py`. |
| Architecture map (`modules`, `shared_resources`, `db_schemas`, `migration_paths`), isolated `docs/team/features/<spec-id>.yaml`, versioned `docs/team/contracts/<id>.md`, contract-first `deps`, boundary `check`, 6-state `BOARD.md` & `integrate` gate | **Implemented (v0.4.0)** | Verified in `team_boundaries.py`, `team_guards.py`, and `team_board.py`. |
| Combining Team Mode with `atool git` (`auto_branch_per_feature`, GitHub PR reviews, CI checks on `atool team validate` & `atool team check`) | **Recommended Workflow** | Works today using existing `atool team` + `atool git` commands and standard Git hosting (GitHub/GitLab). |
| Opt-in legacy AI rules importer (`atool migrate --import-rules`) & GitHub Actions PyPI CI pipeline (`PHASE-5`: `P5-S1`, `P5-S2`) | **Planned (`PLANNED` in roadmap)** | Tracked in `docs/roadmap/roadmap.yaml` under `PHASE-5`; **not yet implemented**. |
| Hosted cloud SaaS dashboard, real-time WebSocket presence, or automated server-side Git hook enforcement | **Not Implemented / Out of Scope** | `atool` is intentionally a zero-LLM, local-first, Git-tracked CLI tool with zero external servers. |

:::tip Next Steps
Explore the [Feature-by-Feature Documentation](doc:features/day1-sdd) to learn every individual capability in depth, or see the [Commands & CLI Reference](doc:commands-and-usage) for every `atool team` flag.
:::
