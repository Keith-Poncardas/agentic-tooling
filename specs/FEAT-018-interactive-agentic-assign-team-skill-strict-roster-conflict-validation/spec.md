---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-17T08:36:22Z'
upstream_hashes:
  project_context: a5d952ff3d953ce8627f0f7d9fb7ce658b86c4e8e0056babf73b70d3ba824d0e
---

# Feature Specification (Fast-Track): FEAT-018 — Interactive `/agentic-assign-team` Skill & Strict Roster Conflict Validation

## 1. Traceability & Context Impact Summary
- **Feature ID:** `FEAT-018` (`kind: feature`, Track: `Fast-Track`, Parent Batch: `BATCH-004` approved v2)
- **Roadmap Phase:** `TEAM-GOVERNANCE` (*Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap*)
- **Depends On:** `FEAT-017` (`IMPLEMENTED`)
- **Project Context Delta:** Already applied and approved in `docs/context/project-context.md` (v5, hash `a5d952ff`) and ADR-009 in `.agentic/memory/decisions.md`.
- **Database Delta:** None (`workflow.database.enabled: false`).
- **Design System Delta:** None (`workflow.design.enabled: false`).
- **Affected Existing Code:**
  - `src/agentic_tooling/team.py` (`TeamMember.responsibilities`, `normalize_member_email()`, `derive_member_id()`, `validate_roster_data()`, `RosterValidationReport`, `validate_roster_conflicts()`, `add_member()`, `update_member()`, `remove_member()`, `check_roster_mutation_allowed()`)
  - `src/agentic_tooling/commands/team_cmd.py` (upgrade `atool team member add|list|remove` with `--responsibilities`, optional auto-derived ID, email/Lead validation, and bootstrap-aware Lead guard; add `atool team member update` and `atool team validate-roster`)
  - `src/agentic_tooling/assets/core/skills/agentic-assign-team/SKILL.md` (new core skill compiled across all 6 adapters including Antigravity `.agents/workflows/agentic-assign-team.md` with integer `phase: 8`, single-line `description:`, and Unix LF `\n`)
  - `tests/test_team_assign_and_roster_validation.py` (new comprehensive test suite) + updates to `tests/test_adapters_sync.py` (15 built-in skills including `/agentic-assign-team`) and existing tests adding team members without `--email` where `require_email: true` is active.

## 2. Verbatim Raw Request
> Parent Batch (`BATCH-004`, approved v2):
> "## 2. Introduce an `/agentic-assign-team` Skill
>
> After configuring the workflow, I should be able to invoke a dedicated skill to assign team members and their respective roles.
>
> For example:
>
> ```text
> /agentic-assign-team
>
> Assign Keith Ralph Poncardas as the Lead Developer.
> Email: poncardask03@gmail.com
>
> Assign John Doe as a Developer only.
> Email: johndoe@gmail.com
> ```
>
> The skill should process these instructions, identify the team members, and assign their respective roles.
>
> **Interactive clarification is required when information is incomplete or ambiguous.**
>
> If the provided assignments are unclear, the agent should ask follow-up questions and clarify the requirements before finalizing the team configuration.
>
> The skill should also validate that each team member has a clearly defined role and that there are no conflicting assignments."

## 3. Sanitized Scope & Functional Requirements

### In Scope
1. **Strict Roster Schema, Email Validation & Deterministic ID Derivation (`src/agentic_tooling/team.py`):**
   - Extend `TeamMember` dataclass with `responsibilities: str = ""` (included in `to_dict()` when non-empty; backward-compatible with existing `roster.yaml` files that omit `responsibilities`).
   - Add `normalize_member_email(raw_email: str | None, *, required: bool = False) -> str`:
     - Trims whitespace and validates RFC-practical email format (`^[^@\s]+@[^@\s]+\.[^@\s]+$`) whenever non-empty, raising `TeamError` on malformed emails.
     - When `required=True` and email is empty, raises `TeamError` instructing the user to pass `--email <valid-email>`.
   - Add `derive_member_id(*, name: str = "", email: str = "", existing_ids: Collection[str] = ()) -> str`:
     - Prefers the normalized email local-part (`poncardask03@gmail.com` → `poncardask03`), falling back to slugified `name` (`Keith Ralph Poncardas` → `keith-ralph-poncardas`), then `"member"`.
     - If the derived base handle already exists in `existing_ids`, appends `-2`, `-3`, ... deterministically until unique.
   - Enhance `validate_roster_data(data, *, require_email: bool = False, require_lead: bool = False) -> list[TeamMember]`:
     - Enforces unique lowercase member IDs, non-empty names, valid roles (`lead | developer | shared-owner`), valid email format whenever non-empty, and **case-insensitive email uniqueness** across all members (rejects duplicate emails with a clear `TeamError` naming both conflicting handles).
     - When `require_email=True`, rejects any member missing an email.
     - When `require_lead=True` and roster has `>= 1` member with `0` `lead` roles, raises `TeamError` requiring at least one Lead Developer.
   - Add `RosterValidationIssue`, `RosterValidationReport`, and `validate_roster_conflicts(paths: ProjectPaths, config: dict[str, Any]) -> RosterValidationReport`:
     - Deterministically inspects `docs/team/roster.yaml` against `config["workflow"]["team"]` (`require_lead`, `require_email`) and returns structured `ok`, `exit_code` (`0` OK, `1` errors, `2` warnings), `members_count`, `leads`, `errors`, and `warnings` (e.g., empty roster, missing `lead` when `require_lead: true`, missing/invalid/duplicate emails, duplicate member IDs, duplicate display names warning, empty responsibilities advisory).
   - Enhance `add_member(paths, member_id=None, name="", *, role="developer", email="", team="", responsibilities="", require_email=False)`:
     - Auto-derives `member_id` via `derive_member_id()` when `member_id` is omitted or blank.
     - Enforces `normalize_member_email(email, required=require_email)` and unique case-insensitive email check.
   - Add `update_member(paths, member_id, *, name=None, role=None, email=None, team=None, responsibilities=None, require_email=False, require_lead=False) -> TeamMember`:
     - Updates any provided fields on an existing member, validating email format/uniqueness and refusing to demote the **last** Lead Developer when `require_lead=True` and other members exist (raising `TeamError`).
   - Enhance `remove_member(paths, member_id, *, require_lead=False) -> TeamMember`:
     - Refuses to remove the **last** Lead Developer when `require_lead=True` and other non-Lead members remain in `roster.yaml`.
   - Add bootstrap-aware Lead guard `check_roster_mutation_allowed(paths: ProjectPaths, config: dict[str, Any], *, env: Mapping[str, str] | None = None) -> DeveloperResolution | None`:
     - Only active when `is_team_mode(config)` and `require_lead` is `True`.
     - **Bootstrap Exception:** When `docs/team/roster.yaml` has `0` `lead` members, mutations are allowed so the initial Lead Developer can be registered.
     - **Post-Bootstrap Lead Gate:** Once `>= 1` Lead Developer exists in `roster.yaml`, resolves active identity strictly via `ATOOL_DEVELOPER` or `git config user.email` (never `--dev`). If unresolved, raises `TeamError` (fail closed); if the resolved member's role is not `"lead"`, raises `TeamError` explaining that only a Lead Developer may add, update, or remove team members.

2. **CLI Roster Management & Validation Commands (`src/agentic_tooling/commands/team_cmd.py`):**
   - Upgrade `atool team member add [MEMBER_ID] --name|-n TEXT [--role|-r lead|developer|shared-owner] [--email|-e TEXT] [--team|-t SQUAD] [--responsibilities TEXT] [--json]`:
     - `MEMBER_ID` becomes optional (defaults to `None` → auto-derived deterministically from email local-part or name).
     - Enforces `require_email` from `config["workflow"]["team"]["require_email"]` (when in Team Mode) and calls `check_roster_mutation_allowed()`.
     - Calls `ensure_team_workspace(paths, seed_from_git=False, config=config)`.
   - Add `atool team member update <MEMBER_ID> [--name|-n TEXT] [--role|-r ROLE] [--email|-e TEXT] [--team|-t SQUAD] [--responsibilities TEXT] [--json]`:
     - Requires at least one field to update; enforces `check_roster_mutation_allowed()`, email validation/uniqueness, and last-Lead protection.
   - Upgrade `atool team member remove <MEMBER_ID> [--json]`:
     - Enforces `check_roster_mutation_allowed()` and last-Lead protection.
   - Upgrade `atool team member list [--role|-r ROLE] [--team|-t SQUAD] [--json]`:
     - Displays `Responsibilities` column in Rich table and `responsibilities` in JSON output.
   - Add `atool team validate-roster [--json]`:
     - Runs `validate_roster_conflicts(paths, config)` and emits deterministic JSON + Rich summary with exit code `0` (clean), `1` (errors), or `2` (warnings).

3. **Dedicated `/agentic-assign-team` Core Skill (`src/agentic_tooling/assets/core/skills/agentic-assign-team/SKILL.md`):**
   - Strict Agent Skills frontmatter:
     - `name: agentic-assign-team`
     - Single-line `description:` (unwrapped)
     - `argument_hint: "[team member names, emails, roles, and responsibilities]"`
     - `phase: 8` (integer-parseable for `adapters/base.py` sorting)
     - Unix LF (`\n`) line endings.
   - Structured workflow instructions:
     1. **Context & Authority Check:** Run `atool team status --json`, `atool team member list --json`, and `atool team whoami --json`. If currently in Individual Mode, ask before enabling Team Mode (`atool team init`). If `>= 1` Lead already exists and the active developer is not a `lead`, **stop immediately** and explain the authorization block.
     2. **Parse Natural-Language Assignments:** Extract each member's display name, email, role (`lead | developer | shared-owner`), optional squad/team, and responsibilities from the user's message (supporting multi-member instructions like the Lead + Developer example).
     3. **Mandatory Interactive Clarification:** Before proposing final changes, ask crisp follow-up questions whenever:
        - Any member is missing a valid email address
        - Any member's role is missing, unclear, or conflicting (e.g., ambiguous Lead vs. Developer authority)
        - No Lead Developer would exist in the resulting roster
        - Duplicate emails or conflicting updates to existing members are detected
        - Responsibilities are needed to disambiguate overlapping roles.
     4. **Preview & Explicit Confirmation Gate:** Present a clear summary table of derived handles (`id`), names, emails, roles, responsibilities, and planned operations (`add` / `update` / `remove`), and **wait for explicit user confirmation** before writing `docs/team/roster.yaml`.
     5. **Persist & Validate:** Execute `atool team member add|update|remove --json` for each confirmed change, run `atool team validate-roster --json` to confirm zero errors/conflicts, and report the finalized roster.
   - Compiles cleanly via `atool sync` across all 6 adapters (`AGENTS.md`, `.agents/skills/agentic-assign-team/SKILL.md`, `.agents/workflows/agentic-assign-team.md`, `.claude/skills/agentic-assign-team/SKILL.md`, `.cursor/commands/agentic-assign-team.md`, `.github/prompts/agentic-assign-team.prompt.md`, `.gemini/commands/agentic-assign-team.toml`).

### Out of Scope
- Full runtime RBAC authorization engine (`team_auth.py`) across `atool roadmap`, `atool approve`, `atool check`, `atool team assign`, and other SDD skills (delivered in `FEAT-019`).
- Team-Oriented Roadmap schema and role-filtered `ROADMAP.md` / `next` views (delivered in `FEAT-020`).
- Full README/bilingual docs website sync for `/agentic-assign-team` (delivered in `FEAT-021`).

## 4. Concise Implementation Plan & Tasks
- [x] Task 1 — Extend `src/agentic_tooling/team.py` with `TeamMember.responsibilities`, `normalize_member_email()`, `derive_member_id()`, enhanced `validate_roster_data()`, `RosterValidationReport` / `validate_roster_conflicts()`, enhanced `add_member()` / `remove_member()`, new `update_member()`, and `check_roster_mutation_allowed()`.
- [x] Task 2 — Update `src/agentic_tooling/commands/team_cmd.py` with optional auto-derived ID & `--responsibilities` on `member add`, new `member update`, Lead-guarded `member remove`, updated `member list`, and new `atool team validate-roster`.
- [x] Task 3 — Create bundled core skill `src/agentic_tooling/assets/core/skills/agentic-assign-team/SKILL.md` (kebab-case, single-line description, `phase: 8`, Unix LF) and sync self-dogfooded `.agentic/core/` via `atool upgrade` / adapter verification.
- [x] Task 4 — Add comprehensive tests in `tests/test_team_assign_and_roster_validation.py` covering email validation/uniqueness, ID auto-derivation & collision handling, `>= 1` Lead enforcement, last-Lead protection, bootstrap-open vs. post-bootstrap Lead-only roster mutations, `member update`, `validate-roster`, and `/agentic-assign-team` compilation across all 6 adapters; update existing skill-count / missing-email test fixtures where needed.
- [x] Task 5 — Run full `pytest` and `ruff check src tests` to confirm zero regressions.

## 5. Acceptance Criteria
- [ ] Team Mode roster validation enforces format-validated unique emails (when `require_email: true`), explicit roles (`lead | developer | shared-owner`), optional `responsibilities`, and `>= 1` Lead Developer (when `require_lead: true`), preventing duplicate emails and last-Lead removal/demotion.
- [ ] Deterministic member ID auto-derivation (email local-part with slugified-name fallback and collision disambiguation), `atool team member update`, and `atool team validate-roster --json` work reliably, with bootstrap-open roster setup when 0 Leads exist and fail-closed Lead-only mutation enforcement once `>= 1` Lead exists.
- [ ] `/agentic-assign-team` compiles cleanly across all 6 adapters (including Antigravity `.agents/skills/` and `.agents/workflows/` with Unix LF endings), enforces interactive clarification for incomplete/ambiguous instructions, requires explicit confirmation before saving, and validates zero conflicts via `atool team validate-roster`.
- [ ] Full `pytest` suite and `ruff check src tests` pass with zero regressions.

## 6. Open Questions & Ambiguities
None — all ambiguities resolved.
