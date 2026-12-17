---
title: Changelog at Kasaysayan ng Bersyon
description: Kumpletong version history ng agentic-tooling (atool) mula v0.1.0 hanggang v0.6.0—ano ang nadagdag, nagbago, at paano ligtas na mag-upgrade ang existing users nang walang nasisirang project.
keywords: [changelog, version history, v0.6.0, v0.5.0, v0.4.0, v0.3.0, v0.2.0, v0.1.0, upgrade, migration, release notes]
---

## Ligtas na Pag-upgrade ng Existing Projects {#upgrading}

Sumusunod ang bawat release ng `agentic-tooling` sa [Semantic Versioning](https://semver.org/) at **100% backward-compatible** para sa mga lumang project.

Para i-upgrade ang installed CLI at kunin ang pinakabagong core skills, adapters, at config defaults sa isang existing repository:

```terminal
# shell: PowerShell / Bash
# caption: I-update ang CLI at i-upgrade nang non-destructive ang repository mo
uv tool install --upgrade --force git+https://github.com/Keith-Poncardas/agentic-tooling.git
atool upgrade
---output---
Upgrade complete: 6 updated, 1 added, 0 removed, 22 unchanged, 0 conflict(s).
Config defaults added to .agentic/config.yaml: workflow.mode, workflow.team.*
Synced 15 skills across generic, antigravity, claude.
```

:::note Walang Breaking Changes para sa Existing Projects sa v0.6.0
Non-destructive na idinadagdag ng `atool upgrade` ang `workflow.team.preset` at governance defaults sa `.agentic/config.yaml`. Mananatiling **zero `docs/team/` files** at **zero dagdag na adapter rules** ang solo projects, habang awtomatikong pinapanatili ng mga lumang v0.4.0/v0.5.0 Team Mode repo ang `standard` preset nang walang binabagong lumang setting.
:::

---

## v0.6.0 — Team-Based Agentic Workflow, Role Governance at Collaborative Roadmaps (2026-12-17) {#v0-6-0}

**Highlight:** Inilulunsad ang kumpletong **Team-Based Agentic Development Workflow** (`FEAT-017`–`FEAT-021`): progressive presets (`lite` | `standard` | `strict`), interactive `/agentic-assign-team` onboarding, deterministic na Lead vs. Developer feature authorization sa CLI at lahat ng SDD skills, at collaborative Team-Oriented Roadmaps na may role-filtered actionable views.

### Mga Nadagdag (Added) {#v0-6-0-added}
- **Team Workflow Presets, Governance Policy Config at Dynamic Enforcement Rules (`FEAT-017`):**
  - Dinagdag ang `workflow.team.preset` (`lite` default para sa bagong team | `standard` | `strict`) at governance flags (`require_architecture_map`, `require_lead`, `require_email`, `lead_only_completion`, `allow_dev_bug_draft`) na may per-key overrides at non-destructive `atool upgrade` migration (awtomatikong `standard` para sa upgraded v0.4.0 Team Mode repos).
  - Dinagdag ang `atool team preset <lite|standard|strict>`, `--preset` sa `atool team init`, at `--team-preset` sa `atool init` at `atool migrate`.
  - Dinagdag ang opsyonal na `docs/team/guidelines.md` (awtomatikong ini-scaffold nang non-destructive sa Team Mode at kasama sa `atool brief` `recommended_read_order`) habang hindi na gumagawa ng blangkong `architecture-map.yaml` sa `lite` preset.
  - Pinahusay ang dynamic `team-workflow` rule sa lahat ng 6 AI adapters upang isama ang aktibong preset, **Feature Access != Feature Authorization**, Lead Developer vs. Developer authority rules, conditional architecture/integration clauses, at nilalaman ng `docs/team/guidelines.md`.
- **Interactive `/agentic-assign-team` Skill at Mahigpit na Roster Validation (`FEAT-018`):**
  - Inilabas ang ika-15 built-in core skill na `/agentic-assign-team` (compiled sa lahat ng 6 adapters kasama ang Antigravity `.agents/workflows/agentic-assign-team.md`) na may interactive clarification, preview confirmation, at Lead-gated edits pagkatapos ng bootstrap.
  - Pinalakas ang `docs/team/roster.yaml` validation: required unique valid emails, `responsibilities` bawat member, `>= 1` Lead Developer enforcement, awtomatikong member ID derivation, `atool team member update`, at `atool team validate-roster`.
- **Deterministic Role-Based Feature Authorization at Lead Authority Guards (`FEAT-019`):**
  - Dinagdag ang zero-LLM `team_auth.py` engine at read-only `atool team authorize <action> [--spec <id>] [--dev <id>] [--json]` na naghihiwalay sa codebase access at feature authorization.
  - Ipinatupad ang fail-closed identity (`exit 1`) sa lahat ng Team Mode mutations (`ATOOL_DEVELOPER` / `git config user.email` lang; read-only lang ang `--dev`) at zero `--force` bypass para sa mga non-Lead developers.
  - Ikinabit ang deterministic authorization gates sa `atool team`, `atool roadmap`, `atool check`, `atool approve`, `atool brief --json`, at lahat ng 7 operational SDD skills (`/agentic-feature`, `/agentic-fix`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`, `/agentic-team`).
- **Team-Oriented Roadmap Engine, Collaborative Metadata at Role-Filtered Views (`FEAT-020`):**
  - Dinagdag ang opsyonal na `owner`, `priority` (`critical|high|medium|low`), `coordination` (`independent|coordinated`), `parallelizable`, `coordination_notes`, at `conflict_risks` sa `docs/roadmap/roadmap.yaml` at `atool roadmap add`, na awtomatikong naka-sync sa isolated `docs/team/features/<spec-id>.yaml`.
  - Pinahusay ang `atool roadmap render` sa Team Mode para magpakita ng Lead Developer responsibilities, per-Developer assignment tables, unassigned backlog, at explicit + auto-detected concurrent conflict risks habang nananatiling malinis ang Individual Mode `ROADMAP.md`.
  - Ginawang role- at authorization-aware ang `atool roadmap next [--dev <id>]`, `atool team my-work`, `atool brief --json`, at `/agentic-roadmap` kaya ang nakikita lang ng Developers ay ang kanilang authorized tasks habang kita ng Leads ang buong team distribution.
- **Multi-Developer E2E Verification at Kumpletong Bilingual Docs Sync (`FEAT-021`):**
  - Dinagdag ang `tests/test_team_governance_e2e.py` na nagte-test ng `1 Lead + 2 Developers` end-to-end workflows, `git config user.email` resolution, opt-in `allow_dev_bug_draft`, at Individual Mode zero-regression, kasama ang kumpletong `README.md`, `docs/`, at EN/FIL website sync.

---

## v0.5.0 — Opisyal na Bilingual Docs Website at Executive README (2026-12-15) {#v0-5-0}

**Highlight:** Inilulunsad ang opisyal na English + Filipino (Tagalog) documentation website (`website/`) at pinagandang executive `README.md` hub.

### Mga Nadagdag (Added) {#v0-5-0-added}
- **Opisyal na Bilingual Documentation Website at Executive README (`FEAT-011`–`FEAT-016`, `FIX-002`):**
  - Dinagdag ang standalone React + Vite + TypeScript + Tailwind CSS v4 documentation SPA sa `website/` (hiwalay sa Python wheel) na may `/en/*` at `/fil/*` routing, instant `Ctrl+K` bilingual search, Light/Dark themes, Mermaid diagrams, at Vercel SPA config.
  - Ginawang malinis na executive docs hub ang root `README.md` na may automated link validation.

---

## v0.4.0 — Opsyonal na Multi-Developer at Team Mode (2026-12-15) {#v0-4-0}

**Highlight:** Ipinapakilala ang opt-in **Individual Mode vs Team Mode** (`FEAT-006`–`FEAT-010`) para makapaghati ng trabaho ang multi-developer teams sa architectural at specification level habang nananatiling magaan ang solo projects.

### Mga Nadagdag (Added) {#v0-4-0-added}
- **Development Modes at Team Roster (`FEAT-006`):**
  - Dinagdag ang `workflow.mode: individual | team` (default `individual`) at `workflow.team.*` config keys na may non-destructive `atool upgrade` migration.
  - Dinagdag ang `--mode` at `--team` flags (at interactive prompt) sa `atool init` at `atool migrate`.
  - Dinagdag ang `atool team status|init|mode|whoami|member add|list|remove` para sa Git-tracked `docs/team/roster.yaml` (`lead`, `developer`, `shared-owner`, opsyonal na `team` squad) at identity resolution (`--dev` → `ATOOL_DEVELOPER` → `git config user.email`).
- **Architectural Boundaries at Versioned Contracts (`FEAT-007`):**
  - Dinagdag ang hybrid low-conflict schemas: `docs/team/architecture-map.yaml`, versioned `docs/team/contracts/<id>.md`, at isolated per-spec `docs/team/features/<spec-id>.yaml`.
  - Dinagdag ang `atool team contract new|list`, `atool team assign|unassign`, at `atool team validate` na nagbabantay ng disjoint file globs, shared primitive ownership, DB schema/migration ownership, at contract integrity.
- **Dependency Analysis, Contract Drift Locks at Boundary Guards (`FEAT-008`):**
  - Dinagdag ang `atool approve architecture-map` at `atool approve contract <id>` na may Hard Ambiguity Gate at SHA-256 contract drift detection sa `atool check`.
  - Dinagdag ang `atool team deps <spec>` (contract-first parallel unlocking + `foundation_spec` locking) at `atool team check <spec>` (`strict | warn | off` enforcement sa owned paths, read-only shared resources, DB migrations, at contract drift).
  - Pinapayagan na ang owner-isolated parallel `IN PROGRESS` specs sa `atool roadmap start` (`allow_parallel_across_owners`, `max_active_per_developer`).
- **Centralized Board, 6-State Integration Gate at Developer Views (`FEAT-009`):**
  - Dinagdag ang `PENDING INTEGRATION` at `INTEGRATION COMPLETED` roadmap statuses (awtomatikong ruta para sa verified connected specs sa Team Mode).
  - Dinagdag ang `atool team board` (nire-render ang `docs/team/BOARD.md`), `atool team my-work`, `atool team integrate <spec>` (nagva-validate ng `specs/<id>/integration.md`, `atool verify`, zero drift, at upstream completion), at Team Mode digest sa `atool brief --json`.
- **Dynamic Adapter Rules, `/agentic-team` Skill at Operating Guide (`FEAT-010`):**
  - Dynamic `team-workflow` rule sa lahat ng 6 AI adapters sa Team Mode at awtomatikong tinatanggal sa Individual Mode.
  - Bundled `/agentic-team` (`phase: 8`) skill + conditional Team Mode hooks sa existing SDD skills + README Team Mode operating guide.

### Ibang Pagbabago {#v0-4-0-other}
- Dinagdag ang Optional Git Workflow operating guide sa `README.md` (`FIX-001`).

### Kailangan Bang Magbago ng Existing Users? {#v0-4-0-upgrade}
- **Walang kailangang baguhin** kung mananatili ka sa Individual Mode—mag-`atool upgrade` lang para makuha ang pinakabagong skills at config defaults.
- **Para gumamit ng Team Mode**, patakbuhin ang `atool team init` at sundan ang [Team Mode (v0.4.0)](doc:team-development) guide.

---

## v0.3.0 — Brownfield Migration at Opsyonal na Git Workflow (2026-12-04) {#v0-3-0}

### Mga Nadagdag (Added) {#v0-3-0-added}
- **Brownfield Project Migration (`atool migrate` + `/agentic-migrate`):**
  - Deterministic zero-LLM repository scanner na nagde-detect ng languages, manifests, test/lint/build commands, DB/ORM signals, UI frameworks, legacy docs, at existing AI configs.
  - `--scan-only` read-only mode at idempotent verbatim `--from <path>` snapshots sa `docs/context/raw-requirements.md`.
  - `origin: baseline` + `evidence:` roadmap support (`[BASELINE]` badge sa `ROADMAP.md`) at `/agentic-migrate` skill para sa code-first reconciliation.
- **Opsyonal na Git Workflow at Release Management (`atool git` + `/agentic-git`, `FEAT-001`–`FEAT-005`):**
  - Opt-in `workflow.git.enabled: true` (`--git-workflow` sa `init`/`migrate`), `atool git status|preflight` na may `local-only` vs `remote-connected` safety.
  - Protected branching (`atool git init-branches|start`, `gitflow` at `github-flow`), Conventional Commits + lightweight pre-commit checks (`atool git commit`), SemVer version calculation at manifest/`CHANGELOG.md` syncing (`atool git version|release`), verify-gated conflict-safe merges at hotfix back-merges (`atool git merge`), guarded pushes (`atool git push`), at opt-in `atool git deploy-prep` (zero auto-deploy).
  - Dynamic `git-workflow` rule sa lahat ng 6 adapters kapag enabled + bundled `/agentic-git` skill.
- **Self-Dogfooded SDD Workspace:** In-onboard ang mismong `agentic-tooling` gamit ang `atool migrate` para itala ang lahat ng kasunod na trabaho sa `docs/` at `specs/`.

---

## v0.2.0 — Day-2 Sanitize-Grill-Gate at Upgrade Sync (2026-12-04) {#v0-2-0}

### Mga Nadagdag (Added) {#v0-2-0-added}
- Day-2 **Sanitize → Grill → Hard Gate → Execute** workflow: `atool brief`, `/agentic-feature`, `/agentic-fix`, universal `/agentic-grill <ID>`, at `BATCH-NNN` triage briefs.
- Deterministic Hard Ambiguity Gate sa `atool approve spec|fix|batch` na pumipigil sa approval habang may unchecked `- [ ]` open questions pa.
- `atool roadmap add|sync-hashes`, urgent hotfix lock bypass (`FIX-*`), smart drift skipping para sa historical `IMPLEMENTED`/`SUPERSEDED` specs, at `atool sync --upgrade` na may non-destructive config migration.

---

## v0.1.0 — Unang Release (2026-12-01) {#v0-1-0}

### Mga Nadagdag (Added) {#v0-1-0-added}
- Unang release ng `agentic-tooling` (`atool`) na may 6-phase SDD scaffolding (`atool init`, `sync`, `upgrade`, `status`, `check`, `approve`, `config`, `roadmap`, `verify`, `memory`, `skill`).
- Multi-agent adapter compiler para sa **Antigravity** (`.agents/skills/` + `.agents/workflows/` + `.agents/rules/` na may Unix LF), **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, at universal **`AGENTS.md`**.
- Pluggable Phase 4b UI/UX Design workflow (`/agentic-design`, `atool skill import --set-design`, `--design-skill`, `docs/design/references/`), Agent Skills kebab-case compliance, at one-line `install.ps1` / `install.sh` installers.
