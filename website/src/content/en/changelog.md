---
title: Changelog & Version History
description: Complete version history of agentic-tooling (atool) from v0.1.0 to v0.6.0—what changed, what was added, and how existing users upgrade safely without breaking projects.
keywords: [changelog, version history, v0.6.0, v0.5.0, v0.4.0, v0.3.0, v0.2.0, v0.1.0, upgrade, migration, release notes]
---

## Upgrading Existing Projects Safely {#upgrading}

Every release of `agentic-tooling` follows [Semantic Versioning](https://semver.org/) and is **100% backward-compatible** for existing projects.

To upgrade your installed CLI and pull the latest core skills, adapters, and config defaults into an existing repository:

```terminal
# shell: PowerShell / Bash
# caption: Re-install the latest CLI and upgrade your repository non-destructively
uv tool install --upgrade --force git+https://github.com/Keith-Poncardas/agentic-tooling.git
atool upgrade
---output---
Upgrade complete: 6 updated, 1 added, 0 removed, 22 unchanged, 0 conflict(s).
Config defaults added to .agentic/config.yaml: workflow.mode, workflow.team.*
Synced 15 skills across generic, antigravity, claude.
```

:::note Zero Breaking Changes for Existing Projects in v0.6.0
Upgrading via `atool upgrade` non-destructively adds `workflow.team.preset` and governance defaults to `.agentic/config.yaml`. Existing solo projects keep **zero `docs/team/` files** and **zero extra adapter rules**, while upgraded v0.4.0/v0.5.0 Team Mode repositories automatically preserve `standard` preset settings without overwriting any saved flags.
:::

---

## v0.6.0 — Team-Based Agentic Workflow, Role Governance & Collaborative Roadmaps (2026-12-17) {#v0-6-0}

**Highlight:** Delivers the complete **Team-Based Agentic Development Workflow** (`FEAT-017`–`FEAT-021`): progressive presets (`lite` | `standard` | `strict`), interactive `/agentic-assign-team` onboarding, deterministic Lead vs. Developer feature authorization across CLI and all SDD skills, and collaborative Team-Oriented Roadmaps with role-filtered actionable views.

### Added {#v0-6-0-added}
- **Team Workflow Presets, Governance Policy Config & Dynamic Enforcement Rules (`FEAT-017`):**
  - Added `workflow.team.preset` (`lite` default for new teams | `standard` | `strict`) and governance flags (`require_architecture_map`, `require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`) with per-key override precedence and non-destructive `atool upgrade` migration (inferring `standard` for upgraded v0.4.0 Team Mode repos).
  - Added `atool team preset <lite|standard|strict>`, `--preset` on `atool team init`, and `--team-preset` on `atool init` and `atool migrate`.
  - Added optional human-editable `docs/team/guidelines.md` (auto-scaffolded non-destructively in Team Mode and included in `atool brief` `recommended_read_order`) while skipping empty `architecture-map.yaml` boilerplate under `lite` preset.
  - Upgraded the dynamic `team-workflow` rule compiled across all 6 AI adapters to encode the active preset, **Feature Access != Feature Authorization**, Lead Developer vs. Developer authority rules, conditional architecture/integration clauses, and inline `docs/team/guidelines.md` content.
- **Interactive `/agentic-assign-team` Skill & Strict Roster Validation (`FEAT-018`):**
  - Shipped the 15th built-in core skill `/agentic-assign-team` (compiled across all 6 adapters including Antigravity `.agents/workflows/agentic-assign-team.md`) with interactive ambiguity clarification, preview confirmation, and Lead-gated edits after bootstrap.
  - Upgraded `docs/team/roster.yaml` validation with required format-validated unique emails, `responsibilities` per member, `>= 1` Lead Developer enforcement, deterministic member ID auto-derivation, `atool team member update`, and `atool team validate-roster`.
- **Deterministic Role-Based Feature Authorization & Lead Authority Guards (`FEAT-019`):**
  - Added zero-LLM `team_auth.py` engine and read-only `atool team authorize <action> [--spec <id>] [--dev <id>] [--json]` command separating codebase access from feature authorization.
  - Enforced fail-closed identity (`exit 1`) on all Team Mode mutations (`ATOOL_DEVELOPER` / `git config user.email` strictly; `--dev` restricted to read-only inspection views) and zero `--force` bypass for non-Lead developers.
  - Wired deterministic authorization gates into `atool team`, `atool roadmap`, `atool check`, `atool approve`, `atool brief --json`, and all 7 operational SDD skills (`/agentic-feature`, `/agentic-fix`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`, `/agentic-team`).
- **Team-Oriented Roadmap Engine, Collaborative Metadata & Role-Filtered Views (`FEAT-020`):**
  - Added optional `owner`, `priority` (`critical|high|medium|low`), `coordination` (`independent|coordinated`), `parallelizable`, `coordination_notes`, and `conflict_risks` fields to `docs/roadmap/roadmap.yaml` and `atool roadmap add`, synchronized deterministically with isolated `docs/team/features/<spec-id>.yaml`.
  - Upgraded `atool roadmap render` in Team Mode to produce Lead Developer responsibilities, per-Developer assignment tables, unassigned backlog, and explicit + auto-detected concurrent conflict risks while keeping Individual Mode `ROADMAP.md` free of team noise.
  - Made `atool roadmap next [--dev <id>]`, `atool team my-work`, `atool brief --json`, and `/agentic-roadmap` role- and authorization-aware so Developers see strictly their assigned actionable tasks while Leads see full team distribution.
- **Multi-Developer E2E Verification & Full Bilingual Docs Sync (`FEAT-021`):**
  - Added `tests/test_team_governance_e2e.py` covering `1 Lead + 2 Developers` end-to-end workflows, `git config user.email` resolution, opt-in `allow_dev_bug_draft`, and Individual Mode zero-regression, plus complete `README.md`, `docs/`, and EN/FIL website synchronization.

---

## v0.5.0 — Official Bilingual Docs Website & Executive README (2026-12-15) {#v0-5-0}

**Highlight:** Launches the official English + Filipino (Tagalog) documentation website (`website/`) and redesigns root `README.md` into a polished executive docs hub.

### Added {#v0-5-0-added}
- **Official Bilingual Documentation Website & Executive README (`FEAT-011`–`FEAT-016`, `FIX-002`):**
  - Added standalone React + Vite + TypeScript + Tailwind CSS v4 documentation SPA under `website/` (excluded from Python wheels) with `/en/*` and `/fil/*` routing, instant `Ctrl+K` bilingual search, Light/Dark themes, Mermaid diagrams, and Vercel SPA config.
  - Redesigned root `README.md` into a scannable executive docs summary & hub with automated link validation.

---

## v0.4.0 — Optional Multi-Developer & Team Development Mode (2026-12-15) {#v0-4-0}

**Highlight:** Introduces opt-in **Individual Mode vs Team Mode** (`FEAT-006`–`FEAT-010`) so multi-developer teams can distribute work at the architectural and specification level while keeping solo projects lightweight.

### Added {#v0-4-0-added}
- **Development Modes & Team Roster (`FEAT-006`):**
  - Added `workflow.mode: individual | team` (default `individual`) and `workflow.team.*` config keys with non-destructive `atool upgrade` migration.
  - Added `--mode` and `--team` flags (plus interactive prompt) to `atool init` and `atool migrate`.
  - Added `atool team status|init|mode|whoami|member add|list|remove` managing Git-tracked `docs/team/roster.yaml` (`lead`, `developer`, `shared-owner`, optional `team` squad) and identity resolution (`--dev` → `ATOOL_DEVELOPER` → `git config user.email`).
- **Architectural Boundaries & Versioned Contracts (`FEAT-007`):**
  - Added canonical hybrid low-conflict schemas: `docs/team/architecture-map.yaml`, versioned `docs/team/contracts/<id>.md`, and isolated per-spec `docs/team/features/<spec-id>.yaml`.
  - Added `atool team contract new|list`, `atool team assign|unassign`, and `atool team validate` enforcing disjoint file/directory globs, shared primitive ownership, DB schema/migration ownership, and contract integrity.
- **Dependency Analysis, Contract Drift Locks & Boundary Guards (`FEAT-008`):**
  - Added `atool approve architecture-map` and `atool approve contract <id>` with Hard Ambiguity Gate & SHA-256 contract drift detection in `atool check`.
  - Added `atool team deps <spec>` (contract-first parallel unlocking + `foundation_spec` locking) and `atool team check <spec>` (`strict | warn | off` enforcement across owned paths, read-only shared resources, DB migrations, and contract drift).
  - Enabled owner-isolated parallel `IN PROGRESS` specs in `atool roadmap start` (`allow_parallel_across_owners`, `max_active_per_developer`).
- **Centralized Board, 6-State Integration Gate & Developer Views (`FEAT-009`):**
  - Added `PENDING INTEGRATION` and `INTEGRATION COMPLETED` roadmap statuses (auto-routing verified connected specs in Team Mode).
  - Added `atool team board` (rendering `docs/team/BOARD.md`), `atool team my-work`, `atool team integrate <spec>` (enforcing `specs/<id>/integration.md`, `atool verify`, zero drift, and upstream completion), and a Team Mode digest in `atool brief --json`.
- **Dynamic Adapter Rules, `/agentic-team` Skill & Guides (`FEAT-010`):**
  - Dynamic `team-workflow` rule compiled across all 6 AI adapters in Team Mode and auto-pruned in Individual Mode.
  - Bundled `/agentic-team` (`phase: 8`) skill + conditional Team Mode hooks in existing SDD skills + README Team Mode operating guide.

### Other Changes {#v0-4-0-other}
- Added Optional Git Workflow operating guide to `README.md` (`FIX-001`).

### Do Existing Users Need to Change Anything? {#v0-4-0-upgrade}
- **No action required** if you want to stay in Individual Mode—just run `atool upgrade` to get the latest skills and config defaults.
- **To adopt Team Mode**, run `atool team init` and follow the [Team Development Mode (v0.4.0)](doc:team-development) guide.

---

## v0.3.0 — Brownfield Migration & Optional Git Workflow (2026-12-04) {#v0-3-0}

### Added {#v0-3-0-added}
- **Brownfield Project Migration (`atool migrate` + `/agentic-migrate`):**
  - Deterministic zero-LLM repository scanner detecting languages, manifests, test/lint/build commands, DB/ORM signals, UI frameworks, legacy docs, and existing AI configs.
  - `--scan-only` read-only mode and idempotent verbatim `--from <path>` snapshots into `docs/context/raw-requirements.md`.
  - `origin: baseline` + `evidence:` roadmap support (`[BASELINE]` badge in `ROADMAP.md`) and `/agentic-migrate` skill for code-first reconciliation.
- **Optional Git Workflow & Release Management (`atool git` + `/agentic-git`, `FEAT-001`–`FEAT-005`):**
  - Opt-in `workflow.git.enabled: true` (`--git-workflow` on `init`/`migrate`), `atool git status|preflight` with `local-only` vs `remote-connected` safety.
  - Protected branching (`atool git init-branches|start`, `gitflow` & `github-flow`), Conventional Commits + lightweight pre-commit checks (`atool git commit`), SemVer version calculation & manifest/`CHANGELOG.md` syncing (`atool git version|release`), verify-gated conflict-safe merges & hotfix back-merges (`atool git merge`), guarded pushes (`atool git push`), and opt-in `atool git deploy-prep` (zero auto-deploy).
  - Dynamic `git-workflow` rule compiled across all 6 adapters when enabled + bundled `/agentic-git` skill.
- **Self-Dogfooded SDD Workspace:** Migrated `agentic-tooling` itself using `atool migrate` to track all future work under `docs/` and `specs/`.

---

## v0.2.0 — Day-2 Sanitize-Grill-Gate & Upgrade Sync (2026-12-04) {#v0-2-0}

### Added {#v0-2-0-added}
- Day-2 **Sanitize → Grill → Hard Gate → Execute** workflow: `atool brief`, `/agentic-feature`, `/agentic-fix`, universal `/agentic-grill <ID>`, and `BATCH-NNN` triage briefs.
- Deterministic Hard Ambiguity Gate in `atool approve spec|fix|batch` blocking approval while unchecked `- [ ]` open questions remain.
- `atool roadmap add|sync-hashes`, urgent hotfix lock bypass (`FIX-*`), smart drift skipping for historical `IMPLEMENTED`/`SUPERSEDED` specs, and `atool sync --upgrade` with non-destructive config migration.

---

## v0.1.0 — Initial Release (2026-12-01) {#v0-1-0}

### Added {#v0-1-0-added}
- Initial release of `agentic-tooling` (`atool`) with 6-phase SDD scaffolding (`atool init`, `sync`, `upgrade`, `status`, `check`, `approve`, `config`, `roadmap`, `verify`, `memory`, `skill`).
- Multi-agent adapter compiler for **Antigravity** (`.agents/skills/` + `.agents/workflows/` + `.agents/rules/` with Unix LF), **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, and universal **`AGENTS.md`**.
- Pluggable Phase 4b UI/UX Design workflow (`/agentic-design`, `atool skill import --set-design`, `--design-skill`, `docs/design/references/`), Agent Skills kebab-case compliance, and one-line `install.ps1` / `install.sh` installers.
