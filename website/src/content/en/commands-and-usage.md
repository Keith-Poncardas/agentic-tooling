---
title: Commands & CLI Reference
description: Exhaustive, source-verified CLI reference for every atool v0.6.0 command, subcommand, argument, flag, exit code, example, expected output, and common error—audited directly against src/agentic_tooling/commands/*.py.
keywords: [cli reference, commands, atool init, atool migrate, atool sync, atool upgrade, atool status, atool brief, atool check, atool approve, atool verify, atool config, atool roadmap, atool team, atool skill, atool memory, atool git, exit codes]
---

## Global Options & Exit Codes {#global-options}

Every `atool` command runs locally in pure Python with **zero LLM API calls** and supports `--json` for structured machine-readable output (used by AI coding agents and CI scripts).

- **Check installed version:** `atool --version` (or `atool -V`) → prints `atool 0.4.0`.
- **Inspect built-in help for any command:** `atool --help` or `atool <group> <command> --help`.

| Exit Code | Constant | Meaning |
|---|---|---|
| `0` | `EXIT_OK` | Command succeeded with no blocking findings. |
| `1` | `EXIT_ERROR` | Validation error, missing initialization, failed checks, strict boundary violation, or rejected operation. |
| `2` | `EXIT_WARN` | Non-fatal warning, unapproved prerequisite gate, unresolved ambiguity, upstream SHA-256 drift, or `warn`-mode boundary finding. |

---

## 1. Project Setup, Sync & Configuration {#setup-and-config}

### `atool init` {#cmd-init}

Initialize a new or existing directory with `.agentic/`, `docs/`, `specs/`, and compiled AI agent adapters.

- **Syntax:** `atool init [TARGET_DIR] [OPTIONS]`
- **Required:** Either `TARGET_DIR` (new folder name) **or** `--here` (current folder; brownfield-safe). Never both.
- **Options:**
  - `--here` — Initialize inside the current directory.
  - `--agent, -a TEXT` *(repeatable/comma-separated)* — Enable target AI agents (`antigravity`, `claude`, `cursor`, `copilot`, `gemini`; defaults to `antigravity,claude`).
  - `--no-db` — Disable Phase 4a database workflow.
  - `--no-design` — Disable Phase 4b UI/UX design workflow.
  - `--design-skill TEXT` — Preferred external or custom design skill name.
  - `--branch-per-spec` — Auto-create a Git branch on `atool roadmap start`.
  - `--git-workflow` — Opt into Optional Git Workflow rules (`workflow.git.enabled: true`).
  - `--mode TEXT` — Development mode: `individual` *(default)* or `team`.
  - `--team` — Shorthand for `--mode team` (also scaffolds `docs/team/`).
  - `--team-preset TEXT` — Team Mode governance preset: `lite` *(default)*, `standard`, or `strict`.
  - `--no-git` — Skip `git init`.
  - `--non-interactive, -y` — Accept defaults/flags without prompts.
  - `--force` — Overwrite existing `.agentic/config.yaml`.
  - `--json` — Emit structured JSON.
- **Common errors:** Passing both `TARGET_DIR` and `--here`; running on an already-initialized folder without `--force` (use `atool upgrade` instead); passing both `--mode individual` and `--team`.

```terminal
# shell: PowerShell / Bash
# caption: Initialize a new TypeScript/React project in Individual Mode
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

Scan an existing (brownfield) codebase, initialize `.agentic/` non-destructively, and snapshot legacy docs verbatim into `docs/context/raw-requirements.md`.

- **Syntax:** `atool migrate [OPTIONS]`
- **Options:**
  - `--from, -f TEXT` *(repeatable)* — Legacy PRD/README/doc path(s) to snapshot verbatim (idempotent deduplication).
  - `--scan-only` — Inspect repository and emit scan inventory without writing any files.
  - `--agent, -a TEXT` — Override auto-recommended AI agents.
  - `--db` / `--no-db` — Force Phase 4a enabled or disabled (overrides auto-detection; mutually exclusive).
  - `--design` / `--no-design` — Force Phase 4b enabled or disabled (overrides auto-detection; mutually exclusive).
  - `--design-skill TEXT` — Preferred design skill name.
  - `--git-workflow` — Enable Optional Git Workflow (`workflow.git.enabled: true`).
  - `--mode TEXT` / `--team` — Choose `individual` *(default)* or `team`.
  - `--team-preset TEXT` — Team Mode governance preset: `lite` *(default)*, `standard`, or `strict`.
  - `--no-git`, `--non-interactive, -y`, `--json`.
- **Common errors:** Passing both `--db` and `--no-db`; passing a non-existent `--from` file path.

### `atool sync` & `atool upgrade` {#cmd-sync-upgrade}

- **`atool sync [--upgrade|-u] [--force] [--json]`:** Compiles `.agentic/core/` + `.agentic/custom/` + dynamic rules (`design-preferences`, `git-workflow`, `team-workflow`) into all enabled AI adapters, updates managed `ATOOL:BEGIN/END` blocks, and prunes orphaned files. Passing `--upgrade` delegates directly to `atool upgrade`.
- **`atool upgrade [--force] [--json]`:** Non-destructively migrates missing config defaults into `.agentic/config.yaml`, upgrades unmodified files in `.agentic/core/`, writes `.new` sidecars on local conflicts (unless `--force` is passed), and automatically runs `atool sync`.

### `atool config show | get | set` {#cmd-config}

- **`atool config show [--json]`:** Prints the complete validated `.agentic/config.yaml`.
- **`atool config get <KEY> [--json]`:** Reads a dotted key (e.g., `atool config get workflow.mode`).
- **`atool config set <KEY> <VALUE> [--sync/--no-sync] [--json]`:** Updates a dotted key (booleans: `true`/`false`; lists: comma-separated, e.g., `antigravity,claude,cursor`) and automatically triggers `atool sync` for `agents.*`, `workflow.*`, and `project.*` changes.

---

## 2. Context, Approval Gates & Verification {#gates-and-verify}

### `atool status` {#cmd-status}

- **Syntax:** `atool status [--json]`
- **Behavior:** Displays enabled agents, database/design status, every workflow artifact's `status`/`version`/short SHA-256 hash, roadmap phase progress, active `IN PROGRESS` specs, and any gate/drift findings.

### `atool brief` {#cmd-brief}

- **Syntax:** `atool brief [--memory-limit INT] [--json]`
- **Options:** `--memory-limit` (`1`–`100`, default `10`) controls recent memory entries returned per category.
- **Behavior:** Zero-LLM context manifest for Day-2 skills—returns canonical doc status, roadmap counts, `next_ids`, recent `.agentic/memory/` entries, `recommended_read_order`, `drift_findings`, and (in Team Mode) an embedded `team` digest.

### `atool check` {#cmd-check}

- **Syntax:** `atool check [--phase|-p PHASE] [--spec|-s ID] [--json]`
- **Valid `--phase` values:** `context`, `grill`, `db`, `design`, `roadmap`, `spec`, `plan`, `implement`, `verify`, `feature`, `fix`.
- **Behavior:** Validates prerequisite approval gates, unresolved `## Open Questions & Ambiguities`, and upstream SHA-256 drift (including `architecture-map.yaml` and `docs/team/contracts/*.md` in Team Mode). Exits `0` when clean or `2` when any prerequisite is unapproved or drifted.

### `atool approve` {#cmd-approve}

- **Syntax:** `atool approve <ARTIFACT> [TARGET_ID] [--force] [--json]`
- **Valid `ARTIFACT` values:** `project-context`, `database`, `design`, `roadmap`, `architecture-map`, `contract`, `spec`, `fix`, `batch`.
- **Required `TARGET_ID`:** Required for `spec`, `fix`, `batch`, and `contract` (e.g., `atool approve spec FEAT-015`, `atool approve contract auth-session-v1`).
- **Behavior:** Deterministically rejects approval if any unchecked `- [ ]` item remains under `## Open Questions & Ambiguities` (unless `--force` is passed). Stamps `status: approved`, increments `version`, updates `updated_at`, and records `upstream_hashes`.

### `atool verify` {#cmd-verify}

- **Syntax:** `atool verify [SPEC_ID] [--json]`
- **Behavior:** Executes every non-empty command configured in `.agentic/config.yaml` in strict order: `commands.test` → `commands.lint` → `commands.typecheck` → `commands.build`. Empty commands are recorded as `skipped`. Exits `0` if all configured commands pass, `1` if any fails.

```terminal
# shell: PowerShell / Bash
# caption: Run configured test and lint verification checks for a spec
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

All roadmap mutations write `docs/roadmap/roadmap.yaml` (single source of truth), validate DAG acyclicity, roll up phase statuses, and automatically regenerate `docs/roadmap/ROADMAP.md`.

| Subcommand | Syntax & Key Options | Behavior & Common Errors |
|---|---|---|
| `validate` | `atool roadmap validate [--json]` | Verifies schema, unique IDs, valid statuses, collaborative fields (`owner`, `priority`, `coordination`, `parallelizable`, `conflict_risks`), roster owner membership in Team Mode, and zero circular dependencies (`depends_on`). |
| `render` | `atool roadmap render [--json]` | Re-validates, computes phase rollups, and regenerates `docs/roadmap/ROADMAP.md` (including Lead + per-Developer ownership, unassigned backlog, and conflict-risk map in Team Mode). |
| `next` | `atool roadmap next [--dev ID] [--json]` | Shows the next eligible `PLANNED` spec. In Team Mode, filters strictly to the active developer's authorized assigned specs (Lead sees full team queue + unassigned backlog; exits `2` if unresolved). |
| `start` | `atool roadmap start <SPEC_ID> [--allow-parallel] [--force] [--json]` | Marks `IN PROGRESS`, creates `specs/<id>-<slug>/`, and auto-branches if configured. Team Mode enforces owner/Lead authorization (no `--force` bypass for Developers), unmet deps, and boundary overlap checks. |
| `add` | `atool roadmap add --kind <feature\|fix> --title TEXT [-o OBJECTIVE] [-p PHASE] [--phase-title TEXT] [--phase-milestone TEXT] [-d DEP]... [-c CRITERIA]... [--owner DEV] [--priority critical\|high\|medium\|low] [--coordination independent\|coordinated] [--parallelizable\|--no-parallelizable] [--coordination-notes TEXT] [--conflict-risk TEXT]... [--start] [--allow-parallel] [--json]` | Allocates next `FEAT-NNN` or `FIX-NNN` (Lead-only in Team Mode except draft-only fixes when `allow_dev_bug_draft: true`). Passing `--owner` in Team Mode syncs isolated `docs/team/features/<spec-id>.yaml`. |
| `block` | `atool roadmap block <SPEC_ID> --reason|-r TEXT [--json]` | Marks spec `BLOCKED` with explicit `blocked_reason`. Fails if `--reason` is empty. |
| `supersede` | `atool roadmap supersede <SPEC_ID> --by <NEW_ID> [--json]` | Marks spec `SUPERSEDED` while preserving history. Fails if `<NEW_ID>` does not exist or equals `<SPEC_ID>`. |
| `complete` | `atool roadmap complete <SPEC_ID> [--force] [--json]` | Verifies `specs/<id>/verification.md` has `>=1` `[x]` and `0` `[ ]`, then stamps `IMPLEMENTED` (or `PENDING INTEGRATION` in Team Mode when connected & `require_integration_gate: true`). |
| `sync-hashes` | `atool roadmap sync-hashes [--include-active-specs] [--json]` | Re-baselines upstream SHA-256 hashes in `roadmap.yaml` (and optionally `PLANNED`/`IN PROGRESS` specs) while leaving historical `IMPLEMENTED` specs untouched. |

---

## 4. Team Mode (`atool team`, v0.6.0) {#cmd-team}

Manage Individual vs Team Mode, progressive presets (`lite` | `standard` | `strict`), governance guidelines, roster, boundaries, contracts, dependencies, guards, board, and integration gates.

| Subcommand | Syntax & Key Options | Behavior |
|---|---|---|
| `status` | `atool team status [--dev ID] [--json]` | Shows mode (`individual`\|`team`), active `preset`, governance toggles, `docs/team/guidelines.md` presence, roster count, architecture/contract summary, and active resolved developer. |
| `init` | `atool team init [--preset lite\|standard\|strict] [--seed-git/--no-seed-git] [--sync/--no-sync] [--json]` | Enables `workflow.mode: team`, optionally applies a preset (`lite` default on fresh repos), scaffolds `docs/team/` (`roster.yaml`, `guidelines.md`, plus `architecture-map.yaml` when `require_architecture_map: true`), seeds initial `lead` from `git config`, and syncs adapters. |
| `preset` | `atool team preset <lite\|standard\|strict> [--sync/--no-sync] [--json]` | Applies a progressive Team Mode preset profile (`lite`, `standard`, or `strict`), scaffolds `architecture-map.yaml` if transitioning into `standard`/`strict`, and re-syncs dynamic `team-workflow` rules across all enabled adapters. |
| `mode` | `atool team mode <individual\|team> [--sync/--no-sync] [--json]` | Switches development modes non-destructively (preserves `docs/team/` when switching to `individual`). |
| `whoami` | `atool team whoami [--dev ID] [--json]` | Shows resolved active developer (`--dev` read-only → `ATOOL_DEVELOPER` → `git config user.email`). Exits `2` if unresolved. |
| `authorize` | `atool team authorize <ACTION> [--spec SPEC_ID] [--dev ID] [--json]` | Read-only authorization preflight checking whether the resolved developer is permitted to execute `<ACTION>` (e.g., `roadmap.create_feature`, `spec.implement`, `approve.project`). Exits `0` if allowed, `1` if denied. |
| `validate-roster` | `atool team validate-roster [--json]` | Audits `docs/team/roster.yaml` for `>= 1` Lead Developer, required format-validated unique emails, valid roles, and zero conflicts. Exits `0` (valid), `2` (warnings), or `1` (errors). |
| `member add` | `atool team member add [ID] --name|-n TEXT [--role|-r lead\|developer\|shared-owner] [--email|-e TEXT] [--team|-t SQUAD] [--responsibilities TEXT] [--json]` | Adds a member to `docs/team/roster.yaml` (auto-derives lowercase ID from email local-part or name when omitted; Lead-gated once `>= 1` Lead exists). |
| `member update` | `atool team member update <ID> [--name|-n TEXT] [--role|-r ROLE] [--email|-e TEXT] [--team|-t SQUAD] [--responsibilities TEXT] [--json]` | Updates an existing member's name, role, email, squad, or responsibilities (blocks demoting the last Lead when `require_lead: true`). |
| `member list` | `atool team member list [--role|-r ROLE] [--team|-t SQUAD] [--json]` | Lists registered members including roles, emails, squads, and responsibilities. |
| `member remove` | `atool team member remove <ID> [--json]` | Removes a member from `docs/team/roster.yaml` (Lead-gated; blocks removing the last Lead when `require_lead: true`). |
| `contract new` | `atool team contract new <ID> --owner|-o DEV [--kind|-k api\|service\|data\|event\|ui\|schema] [--provider|-p MOD] [--consumer|-c MOD]... [--title|-t TEXT] [--json]` | Creates `docs/team/contracts/<id>.md` (`status: draft`) with YAML frontmatter and open-question checklist (Lead-gated). |
| `contract list` | `atool team contract list [--status|-s draft\|approved] [--owner|-o DEV] [--json]` | Lists contracts, owners, provider modules, statuses, and unresolved open-question counts. |
| `assign` | `atool team assign <SPEC_ID> --owner|-o DEV [--module|-m MOD] [--path|-p GLOB]... [--shared RES]... [--provides CID]... [--consumes CID]... [--db-schema TABLE]... [--migration-path GLOB]... [--integration-point NOTE]... [--force] [--json]` | Lead-gated: dry-run validates ownership/boundaries/contracts, writes isolated `docs/team/features/<spec-id>.yaml`, and syncs `owner` into `docs/roadmap/roadmap.yaml` + `ROADMAP.md`. |
| `unassign` | `atool team unassign <SPEC_ID> [--json]` | Lead-gated: removes `docs/team/features/<spec-id>.yaml` and clears `owner` in `docs/roadmap/roadmap.yaml` + `ROADMAP.md`. |
| `validate` | `atool team validate [--json]` | Validates `architecture-map.yaml`, contracts, disjoint file/directory globs, DB schemas/migrations, shared resources, and assignments. Exits `0`, `1` (errors), or `2` (warnings). |
| `deps` | `atool team deps <SPEC_ID> [--json]` | Analyzes upstream dependencies (`satisfied`, `contract_ready`, or `blocked`), missing/unapproved contracts, and incomplete `foundation_spec`s. Exits `0` if ready, `2` if blocked. |
| `check` | `atool team check <SPEC_ID> [--file|-f PATH]... [--context|-c dev\|check\|verify\|integrate] [--override] [--json]` | Inspects Git working tree (or explicit `--file` paths) + contract drift against declared boundaries (`strict\|warn\|off`). Escalates to `ERROR` (`1`) in `verify`/`integrate` contexts. |
| `board` | `atool team board [--render/--no-render] [--owner|-o DEV] [--status|-s STATUS] [--json]` | Displays centralized 6-state coordination board and renders `docs/team/BOARD.md` (in Team Mode). |
| `my-work` | `atool team my-work [--dev ID] [--json]` | Personal view: your assigned features, start readiness, available shared components, relevant contracts, and blockers. |
| `integrate` | `atool team integrate <SPEC_ID> [--skip-verify] [--force] [--json]` | Enforces upstream completion, checked `specs/<id>/integration.md`, zero contract/architecture drift, and passing `atool verify`, then stamps `INTEGRATION COMPLETED` and refreshes `docs/team/BOARD.md`. |

---

## 5. Custom Skills & Project Memory (`atool skill`, `atool memory`) {#cmd-skill-memory}

### `atool skill new | import | list` {#cmd-skill}

- **`atool skill new <NAME> [--description|-d TEXT] [--force] [--json]`:** Scaffolds `.agentic/custom/skills/<name>/SKILL.md` (`^[a-z0-9][a-z0-9._-]*$`) and runs `atool sync`.
- **`atool skill import <SOURCE> [--name|-n NAME] [--set-design] [--force] [--json]`:** Imports a local `.md` file or directory containing `SKILL.md` (plus companion files) into `.agentic/custom/skills/<name>/`. Passing `--set-design` also enables Phase 4b and sets `workflow.design.preferred_skill`.
- **`atool skill list [--json]`:** Lists all active skills sorted by phase, showing `core` vs `custom` layer.

### `atool memory add | list` {#cmd-memory}

- **`atool memory add <KIND> --title|-t TEXT --body|-b TEXT [--tags CSV] [--json]`:** Appends a dated, tagged entry to `.agentic/memory/<kind>.md`. Valid `KIND`: `decisions`, `conventions`, `glossary`, `lessons-learned`.
- **`atool memory list [KIND] [--json]`:** Lists all recorded project memory entries (or filters by category).

---

## 6. Optional Git Workflow & Releases (`atool git`) {#cmd-git}

Requires Git installed; supports both `local-only` and `remote-connected` repositories cleanly.

| Subcommand | Syntax & Key Options | Behavior & Safeguards |
|---|---|---|
| `status` | `atool git status [--json]` | Shows enabled state, strategy (`gitflow`\|`github-flow`), repo mode (`local-only`\|`remote-connected`), current branch, working tree cleanliness, and remotes. |
| `preflight` | `atool git preflight [--remote NAME] [--require-commits] [--require-clean] [--require-remote] [--forbid-prod] [--forbid-detached] [--json]` | Deterministic repository guard checks before mutations. |
| `init-branches` | `atool git init-branches [--json]` | Creates/ensures the configured integration branch (e.g., `develop`) off `main` in `gitflow` mode. |
| `start` | `atool git start <feature\|fix\|refactor\|hotfix> <NAME> [--base BRANCH] [--json]` | Creates/switches standardized branch from `develop` (or `main` for `hotfix`/`github-flow`). Blocks dirty working trees. |
| `commit` | `atool git commit [-m MSG] [-t TYPE] [-s SCOPE] [-d DESC] [--body TEXT] [--breaking] [--breaking-note TEXT] [--auto] [--all|-a] [--no-verify] [--allow-prod] [--dry-run] [--json]` | Validates Conventional Commits (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`), runs lint/typecheck pre-commit checks, blocks unguarded `main` commits, and supports interactive TTY builder. |
| `version` | `atool git version [--bump auto\|major\|minor\|patch] [--pre alpha\|beta\|rc] [--json]` | Analyzes Conventional Commits since last tag and computes next SemVer version & tag. |
| `merge` | `atool git merge [--source BR] [--target BR] [--confirm-prod] [--delete-branch] [--push] [--pr] [--json]` | Runs full `atool verify`, merges cleanly (`--no-ff` or `gh` PR), safely aborts on conflict without losing work, and back-merges `hotfix/*` into `develop`. |
| `release` | `atool git release [--bump auto\|major\|minor\|patch] [--pre alpha\|beta\|rc] [--confirm-prod] [--no-changelog] [--push] [--deploy] [--dry-run] [--json]` | Runs full verification, updates version manifests & `CHANGELOG.md`, creates annotated tag, and requires `--confirm-prod` on `main`. Never auto-deploys without `--deploy`. |
| `push` | `atool git push [--remote NAME] [--tags] [--json]` | Pushes branch (and optional tags) only after verifying the expected remote exists. |
| `deploy-prep` | `atool git deploy-prep [--env dev\|prod] [--deploy] [--confirm-prod] [--json]` | Verifies release tags, branch separation, and checks; executes `commands.deploy_dev`/`deploy_prod` only when `--deploy` (plus `--confirm-prod` for `prod`) is explicitly passed. |
