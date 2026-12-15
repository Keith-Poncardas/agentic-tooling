---
title: Changelog & Version History
description: Complete version history of agentic-tooling (atool) from v0.1.0 to v0.4.0—what changed, what was added, and how existing users upgrade safely without breaking projects.
keywords: [changelog, version history, v0.4.0, v0.3.0, v0.2.0, v0.1.0, upgrade, migration, release notes]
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
Synced 14 skills across generic, antigravity, claude.
```

:::note Zero Breaking Changes for Solo Users in v0.4.0
Upgrading to `v0.4.0` adds `workflow.mode: individual` and `workflow.team.*` defaults non-destructively to `.agentic/config.yaml`. Existing solo projects keep **zero `docs/team/` files** and **zero extra adapter rules** unless you explicitly opt in via `atool team init` or `atool team mode team`.
:::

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
