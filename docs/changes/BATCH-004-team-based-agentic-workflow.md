---
artifact: batch
status: approved
version: 2
updated_at: '2026-12-17T07:12:11Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---

# Batch Change Intake: BATCH-004 — Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap

## 1. Verbatim Raw Request

> # Upgrade the Tool: Team-Based Agentic Workflow
>
> I want to upgrade our tool to support a **Team-Based Agentic Development Workflow**. The goal is to allow users to configure their development team, assign roles and responsibilities, control feature ownership, and generate a roadmap specifically designed for collaborative development.
>
> The workflow should work as follows:
>
> ## 1. Configure the Team Workflow
>
> First, I should be able to configure the entire development workflow as a team.
>
> This includes defining:
> - Team members
> - Team roles and responsibilities
> - Development rules and restrictions
> - Feature assignment and ownership rules
> - Collaboration guidelines
> - Lead developer authority and permissions
>
> The team configuration should establish the rules that all AI agents must follow throughout the development process.
>
> ## 2. Introduce an `/agentic-assign-team` Skill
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
> The skill should also validate that each team member has a clearly defined role and that there are no conflicting assignments.
>
> ## 3. Lead Developer Authority and Feature Assignment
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
> The Lead Developer, however, should retain the authority to manage and modify these assignments.
>
> ## 4. Team-Oriented Development Roadmap
>
> The roadmap generation process must also be upgraded to support team-based development.
>
> When the project is operating in Team Mode, the generated roadmap should be designed specifically for collaborative development rather than treating the project as a single-developer workflow.
>
> The roadmap must clearly identify:
>
> - All project features and their specifications.
> - Features assigned to the Lead Developer.
> - Features assigned to individual Developers.
> - Feature ownership and responsibilities.
> - Dependencies between features.
> - Development priorities.
> - Tasks that can be developed independently.
> - Tasks that require coordination with other team members.
> - Potential conflicts between concurrent development tasks.
>
> For example, if the team consists of one Lead Developer and two Developers, the roadmap should clearly distinguish which features belong to each team member.
>
> The Lead Developer should have their own assigned responsibilities, while Developers should only see their authorized implementation assignments as actionable tasks.
>
> The roadmap should also be structured to minimize code conflicts, overlapping responsibilities, duplicated implementations, and integration problems.
>
> ## 5. Overall Objective
>
> The main objective is to transform our existing tool from a single-developer agentic workflow into a structured, team-based agentic development system.
>
> I want the tool to enforce actual development responsibilities and permissions, not just document who is responsible for what.
>
> The AI agents must understand:
> - Who has authority over the project.
> - Who is allowed to make development decisions.
> - Which features belong to each developer.
> - What each team member is authorized to implement.
> - Which actions are restricted based on their assigned roles.
>
> **The Lead Developer should act as the primary authority for feature distribution and development coordination, while Developers should operate within their assigned responsibilities.**
>
> The system should make collaborative AI-assisted development more organized, predictable, and resistant to conflicts, especially when multiple developers and AI agents are working on the same codebase.

## 2. Context Impact Scan

- **Classification:** **Batch / Epic — Tier 3** (spans 4+ interconnected subsystems: Team Policy & Adapter Rules, `/agentic-assign-team` Skill & Roster Validation, Deterministic Role-Based Authorization Engine across CLI & all SDD skills, and Team-Oriented Roadmap Generation/Rendering + Documentation Sync).
- **Project Context Alignment:**
  - Directly extends `docs/context/project-context.md` Section 3 (Target Users & Roles), Section 4 item #8 (Optional Multi-Developer & Team Development Mode), and ADR-007 (`BATCH-002` / `FEAT-006`–`FEAT-010`).
  - Must uphold **ADR-001 (Zero-LLM Deterministic CLI + AI Skills):** role/permission validation, identity resolution, authorization enforcement, roster conflict detection, and role-filtered roadmap queries/rendering run deterministically in Python (`atool`), while interactive natural-language team assignment (`/agentic-assign-team`), collaborative roadmap authoring (`/agentic-roadmap`), and natural-language violation explanation run inside AI coding agent skills.
  - Must uphold **ADR-002 / ADR-003 / ADR-004 / Conventions:** Individual Mode (`workflow.mode: individual`) remains zero-overhead; non-destructive `.agentic/config.yaml` migration via `atool upgrade`; strict kebab-case `/agentic-assign-team` with integer `phase:` frontmatter, single-line `description:`, Unix LF (`\n`), and dual Antigravity `.agents/skills/` + `.agents/workflows/` emission; `--json` machine-readable contract (`0`=OK, `1`=hard error, `2`=soft gate/warning); zero silent overwrites of user-owned artifacts.
- **Gap Analysis vs. Existing v0.4.0 Team Mode (`FEAT-006`–`FEAT-010`):**
  1. **Team Policy & Governance Config (Missing):** `.agentic/config.yaml` currently exposes 5 technical flags (`boundary_enforcement`, `allow_parallel_across_owners`, `max_active_per_developer`, `require_integration_gate`, `auto_branch_per_feature`) with no structured policy capturing role responsibilities, development restrictions, collaboration guidelines, or Lead Developer authority rules.
  2. **Dedicated `/agentic-assign-team` Skill & Strict Roster Validation (Missing):** Roster management currently requires manual `atool team member add` CLI calls. `validate_roster_data()` in `src/agentic_tooling/team.py` does not require email addresses, does not validate email format or uniqueness, does not store custom role responsibilities, and does not enforce Lead Developer presence or role conflict checks.
  3. **Actual Role-Based Authorization Enforcement (Missing):** Currently `role` (`lead | developer | shared-owner`) is only checked for `shared_resources` ownership; `atool team assign|unassign|member|mode`, `atool roadmap add|start|block|supersede|complete`, `atool approve`, `atool check`, and SDD skills (`/agentic-feature`, `/agentic-fix`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`) perform **zero** role or feature-assignment authorization checks. Any Developer can currently create features, claim unassigned specs, or modify another developer's specs.
  4. **Team-Oriented Roadmap Generation & Role-Filtered Actionable Views (Missing):** `render_roadmap_markdown()` and `get_next_eligible_spec()` in `src/agentic_tooling/roadmap.py` are single-developer oriented—`roadmap.yaml` and `ROADMAP.md` do not display Lead vs. Developer feature ownership, priorities, independent/parallelizable vs. coordination-required tasks, or potential concurrent conflict zones, and `atool roadmap next` does not filter to the active developer's authorized assignments. `/agentic-roadmap` currently has only a single-line footnote pointing to `/agentic-team`.
- **Database Impact:** None for `agentic-tooling` (`workflow.database.enabled: false`). Target projects with `workflow.database.enabled: true` continue integrating DB schema/migration ownership checks with Team Mode.
- **Design / UI Impact:** None for the Python CLI (`workflow.design.enabled: false`). Companion bilingual docs website (`website/`, isolated from Python wheel) may require EN + FIL Team Mode & CLI/Skills reference updates once confirmed in grill.
- **Related Specs & Code:**
  - `src/agentic_tooling/config.py` — Extend `workflow.team` config schema & `migrate_config_file()` non-destructively.
  - `src/agentic_tooling/paths.py` — Add any new canonical `docs/team/` policy/guidelines paths.
  - `src/agentic_tooling/team.py` — Strengthen roster schema/validation (email, responsibilities, Lead/conflict rules), identity resolution, and add deterministic role/feature authorization logic (or a new `team_auth.py` module).
  - `src/agentic_tooling/team_boundaries.py`, `src/agentic_tooling/team_guards.py`, `src/agentic_tooling/team_board.py` — Integrate authorization checks and conflict-risk / coordination summaries.
  - `src/agentic_tooling/commands/team_cmd.py` — Add authorization checks to mutating commands (`init`, `mode`, `member add|remove`, `assign`, `unassign`, `integrate`) and add `atool team authorize` / roster validation helpers.
  - `src/agentic_tooling/roadmap.py` & `src/agentic_tooling/commands/roadmap_cmd.py` — Add Team Mode roadmap metadata/merging (ownership, priority, parallelizable/coordination flags, conflict warnings), role-aware `atool roadmap next`, Lead/owner authorization gates on `add|start|block|supersede|complete`, and upgraded `render_roadmap_markdown()`.
  - `src/agentic_tooling/frontmatter.py` & `src/agentic_tooling/commands/check_cmd.py` — Enforce role/ownership authorization inside `atool check` and `atool approve` in Team Mode.
  - `src/agentic_tooling/brief.py` — Include active developer role, permissions summary, and authorized actionable queue in `atool brief --json`.
  - `src/agentic_tooling/adapters/__init__.py` — Upgrade dynamic `team-workflow` rule generation across all 6 adapters (`AGENTS.md`, Antigravity, Claude, Cursor, Copilot, Gemini) to encode explicit Lead authority, role restrictions, and feature access vs. authorization rules.
  - `src/agentic_tooling/assets/core/skills/` — Add new `/agentic-assign-team` core skill; upgrade `/agentic-roadmap`, `/agentic-team`, `/agentic-feature`, `/agentic-fix`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, and `/agentic-verify` with mandatory authorization gates and collaborative roadmap instructions.
  - `README.md`, `docs/`, `website/src/content/{en,fil}/` — Operating guide & CLI/Skills reference sync (per `FIX-001` & `FIX-002` lessons learned).

## 3. Proposed Breakdown & Ordering

- **Target Phase:** `--phase TEAM-GOVERNANCE --phase-title "Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap" --phase-milestone "Enforced Lead Developer authority, progressive presets, interactive /agentic-assign-team onboarding, role-based feature authorization across CLI and skills, and collaborative team-oriented roadmaps"`

| Order | Kind | Proposed Title | Depends On | Objective & Key Criteria |
|---:|---|---|---|---|
| 1 | `feature` | Team Workflow Presets, Governance Policy Config & Dynamic Enforcement Rules | None | Introduce progressive `workflow.team.preset` (`lite` default for new teams / `standard` / `strict`), structured permission & governance flags (`require_lead`, `lead_only_completion`, `allow_dev_bug_draft`, `require_email`, `require_architecture_map`, `require_integration_gate`) in `.agentic/config.yaml` with non-destructive `atool upgrade` migration, plus optional human-editable `docs/team/guidelines.md`; upgrade dynamic `team-workflow` rule compilation across all 6 adapters (`AGENTS.md`, Antigravity, Claude, Cursor, Copilot, Gemini) to encode explicit Lead authority, role restrictions, and feature access vs. authorization rules while keeping Individual Mode zero-overhead. |
| 2 | `feature` | Interactive `/agentic-assign-team` Skill & Strict Roster Conflict Validation | `#1` | Upgrade `docs/team/roster.yaml` schema and validation (required format-validated unique `email` in Team Mode, `responsibilities` field per member, `>= 1` Lead Developer validation, duplicate/conflict detection, deterministic member ID auto-derivation from email local-part or slugified name, and `atool team member update` / `validate-roster` helpers); ship the dedicated `/agentic-assign-team` core skill (compiled across all 6 adapters including Antigravity `.agents/workflows/agentic-assign-team.md`) that parses natural-language assignments, interactively clarifies incomplete or ambiguous details, previews derived IDs/roles, restricts roster edits to Leads once a Lead exists (bootstrap open when 0 Leads), and persists only after explicit confirmation. |
| 3 | `feature` | Deterministic Role-Based Feature Authorization & Lead Authority Guards (CLI + SDD Skills) | `#1`, `#2` | Build a zero-LLM authorization engine (`src/agentic_tooling/team_auth.py` + `atool team authorize --json`) separating codebase access from feature authorization: fail closed (`exit 1`) on unresolved identity for Team Mode mutations; restrict `--dev <id>` to read-only views (`status`, `whoami`, `my-work`, `board`, `roadmap next`) while mutations resolve strictly from `git config user.email` or `ATOOL_DEVELOPER`; enforce zero `--force` bypass for non-Lead developers; enforce balanced permissions (Lead-only feature creation, roadmap management, project-wide approvals, and assignments; Developers limited strictly to drafting/planning/implementing/verifying/self-blocking their own assigned specs, optional `allow_dev_bug_draft` and `lead_only_completion`); wire hard enforcement into `atool team`, `atool roadmap`, `atool check`, `atool approve`, `atool brief --json`, and all SDD skills (`/agentic-feature`, `/agentic-fix`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`, `/agentic-team`). |
| 4 | `feature` | Team-Oriented Roadmap Engine, Collaborative Metadata & Role-Filtered Actionable Views | `#1`, `#2`, `#3` | Extend `docs/roadmap/roadmap.yaml` spec schema with optional Team Mode planning fields (`owner`, `priority`, `coordination` / `parallelizable`, `conflict_risks`) authored by the Lead during `/agentic-roadmap` and synchronized cleanly with isolated `docs/team/features/<spec-id>.yaml` (authoritative for file globs/contracts); upgrade `render_roadmap_markdown()` to render Lead vs. per-Developer ownership views, priorities, dependencies, independent vs. coordination-required tasks, and concurrent conflict warnings; make `atool roadmap next`, `atool team my-work`, and `atool brief --json` role- and authorization-aware so Developers see only their authorized assignments as actionable tasks; upgrade `/agentic-roadmap` skill for collaborative conflict-minimized team planning. |
| 5 | `feature` | Multi-Developer E2E Verification, README Operating Guide & Bilingual Docs Sync | `#1`, `#2`, `#3`, `#4` | Deliver comprehensive E2E `pytest` scenarios simulating 1 Lead + 2 Developers (presets, `/agentic-assign-team` roster validation & bootstrap gating, fail-closed identity, non-bypassable unauthorized-action blocking across features/specs/fixes, collaborative team roadmap generation & role-filtered `next`/`my-work`, and Individual Mode zero-regression), plus full documentation sync across `README.md`, `docs/`, and bilingual `website/src/content/{en,fil}/` with EN/FIL parity, broken-link, `ruff`, `pytest`, and wheel-hygiene verification. |

## 4. Resolved Design Decisions

1. **Backward-Compatible Evolution with Progressive Presets (`lite | standard | strict`):** `BATCH-004` evolves and streamlines v0.4.0 Team Mode (`BATCH-002`) with full backward compatibility for existing `docs/team/` artifacts (`roster.yaml`, `architecture-map.yaml`, `contracts/`, `features/<spec-id>.yaml`, `BOARD.md`), while introducing progressive `workflow.team.preset` profiles (`lite` default for new teams / `standard` / `strict`) so small teams do not need manual `architecture-map.yaml` editing or heavy integration gates unless enabled.
2. **Roles Taxonomy & Lead Cardinality:** Retain `lead`, `developer`, and optional `shared-owner` roles in `docs/team/roster.yaml`, add a free-text `responsibilities` field per member, and enforce **at least one Lead Developer (`>= 1` Lead)** before governed Team Mode workflows can proceed (allowing multiple Leads so teams are never single-point-of-failure blocked).
3. **Fail-Closed Local CLI Identity & Non-Bypassable Authorization:** In Team Mode, unresolved developer identity fails closed on all mutating commands (`exit 1`). `--dev <id>` is permitted only on read-only inspection views (`status`, `whoami`, `my-work`, `board`, `roadmap next`), whereas all mutating commands resolve identity strictly from `git config user.email` or `ATOOL_DEVELOPER`. Authorization failures for non-Lead developers are strictly non-bypassable (zero `--force` escape hatch).
4. **Hybrid Policy & Guidelines Storage:** Store structured presets, role permissions, ownership rules, and enforcement toggles under `workflow.team.*` in `.agentic/config.yaml` (non-destructively migrated by `atool upgrade`), paired with an optional human-editable `docs/team/guidelines.md` for team-specific collaboration guidelines; `atool sync` compiles both into the dynamic `team-workflow` rule across all 6 enabled agent adapters (`AGENTS.md`, Antigravity, Claude, Cursor, Copilot, Gemini).
5. **Balanced Role Permissions Matrix:**
   - **Lead Developer (`lead`):** Full authority to configure Team Mode, manage `roster.yaml` (`/agentic-assign-team`), create/re-order roadmap specs (`atool roadmap add`, `/agentic-feature`, `/agentic-roadmap`), assign/reassign/unassign feature ownership (`atool team assign|unassign`), approve project-wide canonical docs (`project-context`, `database`, `design`, `roadmap`, `architecture-map`, `contract`, `batch`), approve any spec/fix, and mark specs complete or integrated.
   - **Developer (`developer`, and `shared-owner` for non-Lead tasks):** Authorized **only** on specs explicitly assigned to them—may start, draft `spec.md` (`/agentic-spec`), plan (`/agentic-plan`), implement (`/agentic-implement`), verify (`/agentic-verify`), self-block (`atool roadmap block`), and complete their own verified spec (unless `workflow.team.lead_only_completion: true` is configured). Strictly blocked from creating new features, claiming unassigned tasks, modifying or starting specs owned by other developers, or altering roadmap/team governance. Bug fixes (`/agentic-fix` / `FIX-NNN`) are Lead-assigned by default, with an opt-in `workflow.team.allow_dev_bug_draft: false` config toggle if a team wants Developers to submit `status: draft` bug reports for Lead triage.
6. **`/agentic-assign-team` Validation, ID Derivation & Bootstrap Gating:** Every Team Mode roster member requires a format-validated, unique `email` and explicit `role` (`lead | developer | shared-owner`) plus optional `responsibilities`. When member IDs are omitted from natural-language input, auto-derive clean lowercase handles from the email local-part (falling back to slugified name with collision disambiguation), present the parsed table for interactive clarification and explicit confirmation before persisting to `docs/team/roster.yaml`. Once at least one Lead exists in `roster.yaml`, roster mutations via `/agentic-assign-team` and `atool team member add|update|remove` are restricted to Lead Developers (with an open bootstrap exception only when 0 Leads exist).
7. **Lead-Authored Collaborative Roadmap Metadata + Isolated Feature Sync:** Support lightweight optional planning fields (`owner`, `priority`, `coordination` / `parallelizable`, `conflict_risks`) directly on spec entries in `docs/roadmap/roadmap.yaml` (authored by the Lead during `/agentic-roadmap`), synchronized deterministically with isolated `docs/team/features/<spec-id>.yaml` (which stays authoritative for file globs, shared resources, and contracts to minimize branch merge conflicts). `atool roadmap render`, `atool roadmap next`, `atool team my-work`, and `atool brief --json` merge both cleanly so `ROADMAP.md` shows the full Lead + per-Developer collaborative picture while CLI actionable queues filter strictly to the active developer's authorized tasks.
8. **Full Documentation & Bilingual Website Sync Included:** `BATCH-004` includes updating `README.md`, `docs/`, and the official bilingual documentation website (`website/src/content/en/` and `website/src/content/fil/`, verified with `npm run typecheck`, `npm run build`, and `npm test` EN/FIL parity + broken-link checks) in Spec #5 so all user-facing docs match the upgraded Team-Based Agentic Workflow.

## 5. Surgical Upstream Doc Deltas

- `docs/context/project-context.md`: Update Section 3 (Target Users & Roles) and Section 4 item #8 (Team Mode) to include Team Workflow Presets & Governance, `/agentic-assign-team`, enforced Lead Developer vs. Developer feature authorization, and Team-Oriented Roadmaps; approve and run `atool roadmap sync-hashes` once `BATCH-004` is approved.
- `.agentic/memory/decisions.md`: Record ADR-009 capturing the finalized Team Governance, Identity/Authorization Trust Model, and Team-Oriented Roadmap architecture once `BATCH-004` is approved.
- `README.md`, `docs/`, and `website/src/content/{en,fil}/`: Synchronize CLI commands, `/agentic-assign-team` skill reference, and Team-Based Agentic Workflow operating guides in Spec #5.

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
