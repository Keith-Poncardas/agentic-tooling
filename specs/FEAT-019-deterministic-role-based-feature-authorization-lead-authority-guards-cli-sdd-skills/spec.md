---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-17T09:00:17Z'
upstream_hashes:
  project_context: a5d952ff3d953ce8627f0f7d9fb7ce658b86c4e8e0056babf73b70d3ba824d0e
---

# Feature Specification (Fast-Track): FEAT-019 — Deterministic Role-Based Feature Authorization & Lead Authority Guards (CLI + SDD Skills)

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-019` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-004` approved v2)
- **Roadmap Phase:** `TEAM-GOVERNANCE` (*Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap*)
- **Depends On:** `FEAT-017` (`IMPLEMENTED`), `FEAT-018` (`IMPLEMENTED`)
- **Project Context Delta:** Already applied and approved in `docs/context/project-context.md` (v5, hash `a5d952ff`) and ADR-009 in `.agentic/memory/decisions.md`.
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/team_auth.py` (**new** deterministic zero-LLM role-based authorization engine separating codebase access from feature authorization)
  - `src/agentic_tooling/team.py` (delegate `check_roster_mutation_allowed()` or align seamlessly with `team_auth.py` while keeping `TeamError` compatibility)
  - `src/agentic_tooling/commands/team_cmd.py` (add `atool team authorize <action> [--spec <id>] [--dev <id>] [--json]`; enforce authorization on `preset`, `mode`, `member add|update|remove`, `contract new`, `assign`, `unassign`, `integrate`)
  - `src/agentic_tooling/roadmap.py` & `src/agentic_tooling/commands/roadmap_cmd.py` (enforce authorization on `add_change_spec`, `start_spec`, `block_spec`, `supersede_spec`, `complete_spec`, `sync_roadmap_upstream_hashes`; ensure zero `--force` bypass for non-Lead developers)
  - `src/agentic_tooling/frontmatter.py` & `src/agentic_tooling/commands/check_cmd.py` (enforce authorization in `approve_artifact`; emit hard `error` `team-auth` findings in `check_project_state` for Team Mode phase gates)
  - `src/agentic_tooling/brief.py` (include `active_developer`, `leads`, and `permissions` + `authorized_specs` summary inside `atool brief --json` in Team Mode)
  - `src/agentic_tooling/assets/core/skills/{agentic-feature,agentic-fix,agentic-spec,agentic-plan,agentic-implement,agentic-verify,agentic-team}/SKILL.md` (add mandatory Team Mode identity & authorization startup gates + clear unauthorized-action refusal rules; sync via `atool upgrade`)
  - `tests/test_team_authorization.py` (**new** comprehensive authorization matrix & fail-closed test suite) + updates to existing v0.4.0 Team Mode test fixtures (`test_team_boundaries_and_contracts.py`, `test_team_guards_and_drift.py`, `test_team_board_and_integration.py`, `test_team_rules_skill_and_e2e.py`) so they authenticate as a Lead / assigned Developer under fail-closed Team Mode.

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-004`, approved v2):
> "## 3. Lead Developer Authority and Feature Assignment
>
> The Lead Developer should have full authority over the team's development assignments.
>
> For example, if Keith is the Lead Developer and John is a Developer:
>
> - Keith is responsible for deciding which specifications, tasks, and features are assigned to John.
> - Keith can assign, reassign, and manage the development responsibilities of team members.
> - John can only implement features explicitly assigned to him.
> - John must not independently create, claim, or implement features that have not been authorized by the Lead Developer.
>
> **Important: Feature access and feature authorization must be treated differently.**
>
> Technically, every developer may have access to the entire codebase and all project specifications. However, having access does not mean they have permission to work on every feature.
>
> For example, if John attempts to implement a feature that has not been assigned to him, the AI agent must recognize the violation and prevent him from proceeding.
>
> The agent should enforce the team's assignment rules and clearly explain why the requested action is unauthorized.
>
> This restriction should apply throughout the development workflow, including:
> - Creating new features.
> - Implementing existing features.
> - Modifying features assigned to other developers.
> - Creating or modifying specifications outside their assigned responsibilities.
> - Claiming tasks that have not been assigned to them.
>
> The Lead Developer, however, should retain the authority to manage and modify these assignments."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Zero-LLM Authorization Engine (`src/agentic_tooling/team_auth.py`):**
   - Define `TeamAuthorizationError(TeamError)` and frozen dataclass `AuthorizationDecision`:
     - Fields: `allowed: bool`, `exit_code: int` (`0` if allowed else `1`), `mode: str` (`"individual"` | `"team"`), `action: str`, `spec_id: str`, `spec_owner: str`, `actor: TeamMember | None`, `identity_source: str`, `code: str`, `reason: str`, `hint: str`, `leads: list[str]`.
     - Provides `to_dict()` for deterministic `--json` output.
   - **Individual Mode Zero-Overhead:** When `workflow.mode != "team"`, `authorize_action()` immediately returns `allowed=True, exit_code=0, mode="individual", code="individual_mode"`.
   - **Fail-Closed Identity Resolution for Team Mode Mutations:**
     - Add `resolve_mutation_identity(paths, env=None) -> DeveloperResolution` which resolves strictly from `ATOOL_DEVELOPER` → `git config user.email` (never `--dev`).
     - `--dev <id>` is permitted **only** on read-only inspection commands (`status`, `whoami`, `my-work`, `board`, `authorize`, `roadmap next`) and is never accepted on any mutating command.
     - If identity is unresolved (or invalid/not in `roster.yaml`), mutations fail closed (`allowed=False`, `exit_code=1`, `code="identity_unresolved"`) with an actionable hint naming how to configure `git config user.email` or `ATOOL_DEVELOPER`.
     - If `workflow.team.require_lead: true` and `roster.yaml` has `0` `lead` members, non-bootstrap governed actions fail closed (`code="missing_lead"`) instructing the team to register a Lead Developer via `/agentic-assign-team` or `atool team member add --role lead`.
     - **Bootstrap Exceptions (0 Leads in `roster.yaml`):**
       - `team.roster` (adding/updating/removing members) remains open when `0` Leads exist so the initial Lead can be registered.
       - `team.config` (`atool team init` / `atool team mode team` when transitioning from `individual` → `team`, or when `0` Leads exist yet) remains open for initial team setup; once in Team Mode with `>= 1` Lead, changing presets (`atool team preset`) or toggling mode (`atool team mode`) requires a Lead Developer.
   - **Owner Lookup Helper (`get_spec_owner(paths, spec_id, roadmap_data=None) -> str`):**
     - Checks `docs/team/features/<spec-id>.yaml` (`owner` field) first, falling back to `spec.get("owner")` in `docs/roadmap/roadmap.yaml` (normalized lowercase handle, or `""` if unassigned).
   - **Balanced Role Permissions Matrix (`SUPPORTED_AUTH_ACTIONS`):**
     - **Lead-Only Governance & Project Actions:**
       - `team.config` (`atool team preset`, `atool team mode` while in Team Mode) — Lead only (post-bootstrap).
       - `team.roster` (`atool team member add|update|remove`) — Lead only (post-bootstrap).
       - `team.assign` (`atool team assign`, `atool team unassign`) — Lead only.
       - `team.contract.create` (`atool team contract new`) — Lead only (or `shared-owner`? No, Lead only per balanced authority matrix so contracts/architecture stay Lead-governed; Leads can designate contract `--owner` to any member).
       - `roadmap.create_feature` (`atool roadmap add --kind feature`, `/agentic-feature` new feature creation) — Lead only.
       - `roadmap.create_fix` (`atool roadmap add --kind fix`, `/agentic-fix` new bug intake) — Lead only by default; when `workflow.team.allow_dev_bug_draft: true`, non-Lead Developers may create a `status: draft` bug entry **without** `--start` (triage queue for Lead assignment), while `--start` still requires Lead or assigned ownership.
       - `roadmap.supersede` (`atool roadmap supersede`) — Lead only.
       - `roadmap.sync_hashes` (`atool roadmap sync-hashes`) — Lead only.
       - `approve.project` (`atool approve project-context|database|design|roadmap|architecture-map|contract|batch`) — Lead only.
       - `spec.approve` (`atool approve spec|fix <spec-id>`) — Lead only.
     - **Spec-Scoped Execution Actions (require `spec_id`):**
       - `spec.start` (`atool roadmap start <spec-id>`), `spec.draft` (`/agentic-spec`, queued `/agentic-feature <id>` / `/agentic-fix <id>`), `spec.plan` (`/agentic-plan <id>`), `spec.implement` (`/agentic-implement <id>`), `spec.verify` (`/agentic-verify <id>`), `spec.block` (`atool roadmap block <id>`):
         - **Lead (`lead`):** Always authorized.
         - **Developer (`developer` / `shared-owner`):** Authorized **only** if `spec_owner == actor.id`. Denied with clear violation code (`spec_unassigned` or `spec_owned_by_other`) and message explaining that codebase access does not grant feature authorization.
       - `spec.complete` (`atool roadmap complete <spec-id>`) & `team.integrate` (`atool team integrate <spec-id>`):
         - **Lead (`lead`):** Always authorized.
         - **Developer (`developer` / `shared-owner`):** Authorized on their own assigned spec (`spec_owner == actor.id`) **only** when `workflow.team.lead_only_completion` is `false`; denied (`code="lead_only_completion"`) when `lead_only_completion: true`, and always denied on unassigned or other developers' specs.
   - **Zero `--force` Bypass for Non-Lead Developers:**
     - `require_authorized(paths, config, action=..., spec_id=..., force=False, env=None)` ALWAYS evaluates authorization first regardless of `force=True`.
     - Additionally, when `force=True` is passed on a Team Mode mutation (`roadmap start --force`, `roadmap complete --force`, `approve --force`, `team assign --force`, `team integrate --force`), non-Lead developers are deterministically denied (`code="force_requires_lead"`) so Developers can never bypass dependency, verification, ambiguity, or boundary gates via `--force`.
   - **Permissions Summary Helper (`summarize_actor_permissions(paths, config, explicit_dev=None, env=None) -> dict[str, Any]`):**
     - Returns `active_developer`, `leads`, `permissions` booleans (`is_lead`, `can_manage_team`, `can_create_features`, `can_create_bug_draft`, `can_assign_features`, `can_approve_artifacts`, `can_complete_own_specs`, `can_use_force`), and `authorized_specs` (all active spec IDs for a Lead, or only specs assigned to `actor.id` for a Developer, or `[]` if unresolved).

2. **CLI Authorization Command & Mutation Wiring:**
   - **New `atool team authorize <action> [--spec <SPEC-ID>] [--dev <ID>] [--json]` (`src/agentic_tooling/commands/team_cmd.py`):**
     - Read-only diagnostic & agent preflight command evaluating `authorize_action(...)` (`--dev` allowed for inspection).
     - Exits `0` when authorized, `1` when denied, emitting full JSON decision payload (`status`, `allowed`, `exit_code`, `action`, `spec_id`, `spec_owner`, `actor`, `identity_source`, `code`, `reason`, `hint`, `leads`) or a clear Rich Panel distinguishing codebase access from feature authorization.
   - **Wire `require_authorized()` into Team Mode CLI mutations:**
     - `team_cmd.py`: `team_preset_command` (`team.config`), `team_mode` (`team.config` when currently in Team Mode), `team_member_add|update|remove` (`team.roster`), `team_contract_new` (`team.contract.create`), `team_assign` & `team_unassign` (`team.assign`, passing `force`), `team_integrate` (`team.integrate`, passing `spec_id` & `force`).
     - `roadmap.py` & `roadmap_cmd.py`: `add_change_spec` (`roadmap.create_feature` or `roadmap.create_fix`, plus `spec.start` when `start=True`), `start_spec` (`spec.start`, passing `force`), `block_spec` (`spec.block`), `supersede_spec` (`roadmap.supersede`), `complete_spec` (`spec.complete`, passing `force`), `sync_roadmap_upstream_hashes` (`roadmap.sync_hashes`). Ensure `TeamError` / `TeamAuthorizationError` is caught cleanly in `roadmap_cmd.py` and fails with `exit 1`.
     - `frontmatter.py` & `check_cmd.py`: `approve_artifact` (`spec.approve` for `spec`/`fix`, `approve.project` for `project-context|database|design|roadmap|architecture-map|contract|batch`, passing `force`). Catch `TeamError` cleanly in `check_cmd.py` with `exit 1`.
   - **Wire into `atool check --phase <phase> [--spec <id>] --json` (`src/agentic_tooling/frontmatter.py`):**
     - When `workflow.mode == "team"` and `phase` is provided (`feature`, `fix`, `spec`, `plan`, `implement`, `verify`, `roadmap`), evaluate the matching `authorize_action()` check:
       - `feature`: `spec.draft` if `spec_id` given else `roadmap.create_feature`
       - `fix`: `spec.draft` if `spec_id` given else `roadmap.create_fix`
       - `spec`: `spec.draft` (when `spec_id` given; otherwise verify identity is resolved in Team Mode)
       - `plan`: `spec.plan` (when `spec_id` given)
       - `implement`: `spec.implement` (when `spec_id` given)
       - `verify`: `spec.verify` (when `spec_id` given)
       - `roadmap`: `approve.project` (Lead-only roadmap generation/governance)
     - When `decision.allowed` is `False`, append `CheckFinding("error", "team-auth", decision.code, decision.reason)` so `check_project_state` returns `exit_code = 1` (hard block).
   - **Wire into `atool brief --json` (`src/agentic_tooling/brief.py`):**
     - Enrich the `team` digest with `active_developer`, `leads`, `permissions`, and `authorized_specs` via `summarize_actor_permissions()`.

3. **Core SDD Skills Enforcement Updates (`src/agentic_tooling/assets/core/skills/`):**
   - Update all 7 operational SDD skills with a mandatory **Team Mode Authorization Gate** right in their Startup Gate section:
     - `agentic-feature/SKILL.md`: Run `atool team authorize roadmap.create_feature --json` (new feature) or `atool team authorize spec.draft --spec <FEAT-ID> --json` (queued feature pickup). If exit code `1`, **stop immediately**, do not draft or edit any file, and explain clearly why the action is unauthorized (feature access ≠ feature authorization; only the Lead Developer may create/assign features).
     - `agentic-fix/SKILL.md`: Run `atool team authorize roadmap.create_fix --json` (new bug intake, noting `allow_dev_bug_draft`) or `atool team authorize spec.draft --spec <FIX-ID> --json` (queued fix pickup). Stop and explain on exit code `1`.
     - `agentic-spec/SKILL.md`: Run `atool team authorize spec.draft --spec <spec-id> --json` before starting or drafting `spec.md`. Stop and explain on exit code `1`.
     - `agentic-plan/SKILL.md`: Run `atool team authorize spec.plan --spec <spec-id> --json` before drafting `plan.md`/`tasks.md`. Stop and explain on exit code `1`.
     - `agentic-implement/SKILL.md`: Run `atool team authorize spec.implement --spec <id> --json` before writing any code. Never modify code for unassigned features or features owned by another developer; stop and explain on exit code `1`.
     - `agentic-verify/SKILL.md`: Run `atool team authorize spec.verify --spec <id> --json` (and note `spec.complete` / `lead_only_completion` before `atool roadmap complete`). Stop and explain on exit code `1`.
     - `agentic-team/SKILL.md`: Document `atool team authorize <action> [--spec <id>] --json`, Lead-only governance mutations (`preset`, `mode`, `member`, `assign`, `unassign`, `contract new`, `approve`), fail-closed identity (`git config user.email` / `ATOOL_DEVELOPER`), and read-only `--dev`.
   - Keep all skill files compliant with Agent Skills standards (kebab-case `name:`, single-line `description:`, integer `phase:`, Unix LF `\n`) and run `atool upgrade` to sync `.agentic/core/` and compiled adapters.

### Out of Scope
- Team-Oriented Roadmap planning fields (`owner`, `priority`, `coordination`, `conflict_risks`) and role-filtered `atool roadmap next` / `ROADMAP.md` rendering (delivered in `FEAT-020`).
- Full README/bilingual docs website sync and 1-Lead + 2-Dev end-to-end showcase suite (delivered in `FEAT-021`).

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Create `src/agentic_tooling/team_auth.py` implementing `TeamAuthorizationError`, `AuthorizationDecision`, `SUPPORTED_AUTH_ACTIONS`, fail-closed `resolve_mutation_identity()`, `get_spec_owner()`, `authorize_action()`, `require_authorized()` (zero `--force` bypass for non-Leads), and `summarize_actor_permissions()`; align `team.py::check_roster_mutation_allowed()`.
- [x] Task 2 — Add `atool team authorize` and wire `require_authorized()` into `src/agentic_tooling/commands/team_cmd.py`, `src/agentic_tooling/roadmap.py`, `src/agentic_tooling/commands/roadmap_cmd.py`, `src/agentic_tooling/frontmatter.py`, `src/agentic_tooling/commands/check_cmd.py`, and `src/agentic_tooling/brief.py`.
- [x] Task 3 — Update core SDD skills (`agentic-feature`, `agentic-fix`, `agentic-spec`, `agentic-plan`, `agentic-implement`, `agentic-verify`, `agentic-team`) with mandatory Team Mode authorization gates & violation refusal rules, then run `atool upgrade` to refresh `.agentic/core/` and compiled adapters.
- [x] Task 4 — Add comprehensive tests in `tests/test_team_authorization.py` covering fail-closed unresolved identity, read-only `--dev`, non-bypassable `--force` blocks for Developers, full Lead vs Developer permissions matrix (including `lead_only_completion` and `allow_dev_bug_draft`), `atool team authorize --json`, `atool check` hard `error` findings, `atool brief --json` permissions digest, skill gate assertions, and Individual Mode zero-overhead.
- [x] Task 5 — Update existing v0.4.0 Team Mode test fixtures (`test_team_boundaries_and_contracts.py`, `test_team_guards_and_drift.py`, `test_team_board_and_integration.py`, `test_team_rules_skill_and_e2e.py`) to authenticate as Lead / assigned Developer where required by fail-closed authz, and run full `pytest` and `ruff check src tests`.

## 5. Acceptance Criteria
- [ ] Unresolved identity fails closed (`exit 1`) on all Team Mode mutations; `--dev` is restricted to read-only views (`status`, `whoami`, `my-work`, `board`, `authorize`), while mutations resolve strictly from `ATOOL_DEVELOPER` or `git config user.email`.
- [ ] Non-Lead developers are deterministically blocked (with zero `--force` bypass) from creating features, creating bug fixes (unless `allow_dev_bug_draft: true` for draft-only intake), claiming/starting unassigned specs, modifying/starting/blocking/completing other developers' specs, approving artifacts, or altering team/roadmap governance—while authorized to start, draft, plan, implement, verify, block, and complete (unless `lead_only_completion: true`) their own explicitly assigned specs.
- [ ] `atool team authorize --json`, `atool team`, `atool roadmap`, `atool check`, `atool approve`, `atool brief --json`, and all 7 operational SDD skills (`/agentic-feature`, `/agentic-fix`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`, `/agentic-team`) enforce role/assignment authorization with clear explanations distinguishing codebase access from feature authorization, while Individual Mode remains zero-overhead.
- [ ] Full `pytest` suite and `ruff check src tests` pass with zero regressions.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
