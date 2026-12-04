# Raw Project Requirements

> Immutable archive of raw, unstructured project requirements captured during Phase 2 (`/agentic-context`).
> Append new timestamped sections below; never delete or overwrite prior entries.

<!-- Example:
## Raw Input — YYYY-MM-DD HH:MM UTC

Paste or write your raw project vision, problems, features, preferred stack, and constraints here...
-->

---

## Migrated Legacy Context — `context/project.md` (2026-12-04 10:15 UTC)

<!-- ATOOL-MIGRATE-SOURCE: context/project.md sha256:ce0a99e9107d -->
- **Source:** `context/project.md`
- **Content SHA-256 (prefix):** `ce0a99e9107d`

# Project Specification: `agentic-tooling` (`atool`)

## Vision

`agentic-tooling` (CLI command: **`atool`**) is a lightweight, extensible, Python-based agentic development tool that eliminates the repetitive process of scaffolding agent contexts, instructions, configuration files, and Spec-Driven Development (SDD) workflows across projects.

Instead of repeatedly wiring up the same agent rules, skills, directory layouts, and planning workflows for every repository, developers initialize a project once with `atool init`, configure project-specific settings in `.agentic/config.yaml`, and drive the entire SDD lifecycle—from raw idea to verified code—through standardized, interconnected skills and deterministic CLI helpers.

### Core Objectives

1. **Eliminate repetitive scaffolding.** Automatically generate the canonical `.agentic/` environment, project documentation structure, templates, skills, rules, and agent-specific adapter files in one command.
2. **Minimize manual prompting.** Provide named, repeatable slash-command skills (`/agentic-*`) that automatically locate shared project artifacts and invoke deterministic `atool` CLI helpers.
3. **Make the tooling universal.** Remain language-, framework-, database-, and IDE-agnostic so the same foundation works across greenfield and brownfield projects and across major AI coding agents.
4. **Preserve developer flexibility.** Separate tool-managed core assets from user-owned customizations so developers can override built-in skills, add custom prompts/rules, and upgrade the tooling safely without losing local edits.
5. **Automate configuration, not developer decisions.** Automate scaffolding, state validation, hash-based drift detection, and status rollups while keeping explicit human approval gates on architectural, database, roadmap, and verification decisions.

### Reference Implementation

Use GitHub's Spec Kit (`https://github.com/github/spec-kit`) as the primary technical reference for Python CLI ergonomics, SDD artifact discipline, and multi-agent integration concepts. However, `atool` is **not** a clone of Spec Kit:

- It introduces a structured **6-phase end-to-end SDD lifecycle** (Init → Raw Context Transformation → Interactive Context Grilling → Paradigm-Adaptive Database Architecture → Structured Development Roadmap → Spec-to-Code Execution & Verification).
- It replaces duplicated Bash/PowerShell helper scripts (`.sh`/`.ps1`) with **100% cross-platform `atool` Python CLI subcommands**.
- It uses a **layered canonical-core + custom-override + adapter-sync compiler** (`.agentic/core/` + `.agentic/custom/` → `atool sync`) rather than one-shot file dumps.

---

## Architecture Overview

### 1. Execution Model

`atool` uses an **agent-native scaffolding + deterministic Python helper CLI** architecture:

- **Zero LLM API keys required.** `atool` never calls external LLM APIs directly. All AI reasoning, interactive questioning, architectural design, coding, and review execute inside the developer's chosen AI coding agent(s).
- **Deterministic Python helpers.** State validation, SHA-256 drift/staleness checks, explicit approval stamping, roadmap YAML/Markdown synchronization, memory CRUD, manifest-tracked upgrades, and multi-agent adapter compilation run deterministically via `atool <subcommand>`.

### 2. Supported AI Coding Agents (v1)

`atool` maintains all universal skills, rules, agent definitions, and prompts in one canonical directory (`.agentic/`) and generates thin agent-specific adapter entrypoints via `atool sync` (supporting **multiple agents simultaneously** in the same repository).

| Adapter Key | Target AI Coding Agent | Generated Adapter Locations |
|---|---|---|
| `antigravity` | Google Antigravity | `.agents/skills/`, `.agents/rules/` |
| `claude` | Claude Code | `CLAUDE.md`, `.claude/skills/`, `.claude/commands/` |
| `cursor` | Cursor | `.cursor/rules/` |
| `copilot` | GitHub Copilot | `.github/copilot-instructions.md`, `.github/prompts/` |
| `gemini` | Gemini CLI | `GEMINI.md`, `.gemini/commands/` |
| `generic` *(always generated)* | Agent-Neutral Fallback | `AGENTS.md` (root entrypoint pointing to `.agentic/` and `docs/`) |

Adapters are implemented behind an extensible registry interface so additional agents can be added without modifying core workflows.

### 3. Canonical Naming & Skill Catalog

- **Python package name:** `agentic-tooling`
- **CLI executable:** `atool`
- **Canonical hidden directory:** `.agentic/`
- **Skill namespace prefix:** `/agentic.<action>` (avoids collisions with built-in IDE/agent commands such as `/plan`)

| Phase | Skill Command | Primary Responsibility | Primary Artifact(s) |
|---|---|---|---|
| Phase 1 | *(CLI)* `atool init` | Scaffold canonical environment, config, memory, docs, and agent adapters | `.agentic/`, `AGENTS.md`, `docs/`, `specs/` |
| Phase 2 | `/agentic-context` | Transform raw project notes into structured `project-context.md` | `docs/context/raw-requirements.md`, `docs/context/project-context.md` |
| Phase 3 | `/agentic-grill` | Interactively challenge, clarify, and refine `project-context.md` until approved | `docs/context/project-context.md` (`status: approved`) |
| Phase 4a | `/agentic-db` | Design paradigm-adaptive data architecture & Mermaid ERD (or mark `not-applicable`) | `docs/database/erd.md`, `docs/database/architecture.md` |
| Phase 4b | `/agentic-design` | Establish UI/UX design system, ingest `docs/design/references/` & any `preferred_skill` (or mark `not-applicable`) | `docs/design/design-system.md`, `docs/design/references/`, optional `tokens.json` |
| Phase 5 | `/agentic-roadmap` | Analyze dependencies and generate phased roadmap & manageable specifications | `docs/roadmap/roadmap.yaml`, `docs/roadmap/ROADMAP.md` |
| Phase 6a | `/agentic-spec` | Draft and finalize a single specification from the next roadmap item | `specs/<id>-<slug>/spec.md` |
| Phase 6b | `/agentic-plan` | Produce technical implementation plan and granular task list for the active spec | `specs/<id>-<slug>/plan.md`, `specs/<id>-<slug>/tasks.md` |
| Phase 6c | `/agentic-implement` | Implement tasks for the active specification cleanly against context, DB, and plan | Application source code & tests |
| Phase 6d | `/agentic-verify` | Validate acceptance criteria, run configured checks, record evidence, and stamp `IMPLEMENTED` | `specs/<id>-<slug>/verification.md`, updated `roadmap.yaml` / `ROADMAP.md` |

### 4. Artifact Ownership, Approval Gates & Drift Detection

#### Ownership Separation (Safe Upgrades)
- **Tool-managed (`.agentic/core/`, `.agentic/manifest.json`):** Owned by `atool` and tracked by SHA-256 hashes in `.agentic/manifest.json`. Running `atool upgrade` updates unmodified core files automatically; if a developer directly edited a core file, `atool upgrade` never silently overwrites it—it prompts interactively or writes a `.new` diff file in non-interactive mode.
- **User-owned (`.agentic/custom/`, `.agentic/config.yaml`, `.agentic/memory/`, `docs/`, `specs/`):** Never overwritten by `atool upgrade`.

#### Standardized YAML Frontmatter & Staleness Detection
Every primary workflow artifact (`docs/context/project-context.md`, `docs/database/erd.md`, `docs/database/architecture.md`, `docs/roadmap/roadmap.yaml`, and `specs/<id>-<slug>/spec.md`) includes standardized metadata (YAML frontmatter in Markdown files, top-level metadata block in `roadmap.yaml`):

```yaml
---
artifact: project-context
status: draft          # draft | approved | not-applicable
version: 1
updated_at: "2026-01-01T00:00:00Z"
upstream_hashes:
  project_context: "<sha256-of-body>"
  database_architecture: "<sha256-of-body>"
---
```

- **Deterministic verification (`atool check`):** Computes content SHA-256 hashes (excluding frontmatter) and checks prerequisite `status` fields and `upstream_hashes`.
- **Approval stamping (`atool approve <artifact>`):** Sets `status: approved`, bumps `version`, records `updated_at`, and updates recorded hashes.
- **Soft-enforced gates with explicit developer confirmation:** Every downstream skill (`/agentic-db`, `/agentic-roadmap`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`) runs `atool check` at startup. If an upstream artifact is not yet `approved` or its hash has drifted since a downstream artifact was generated, the skill **must pause**, present the exact unapproved/stale items to the developer, and require explicit confirmation (or upstream reassessment) before proceeding.

---

## Generated Project Directory Structure

```text
<project-root>/
├── AGENTS.md                           # Universal agent-neutral entrypoint
├── .agentic/
│   ├── config.yaml                     # Project-specific configuration (user-owned)
│   ├── manifest.json                   # SHA-256 tracking for .agentic/core/ & adapters
│   ├── core/                           # Tool-managed universal assets (safe to upgrade)
│   │   ├── rules/                      # Core SDD principles, coding guardrails, workflow rules
│   │   ├── agents/                     # Built-in role definitions (Analyst, Architect, DB, Impl, Verifier)
│   │   ├── skills/                     # Canonical skill definitions (context, grill, db, roadmap, spec, plan, implement, verify)
│   │   ├── prompts/                    # Reusable prompt snippets
│   │   └── templates/                  # Markdown & YAML templates for all artifacts
│   ├── custom/                         # User-owned overrides & extensions (wins over core on `atool sync`)
│   │   ├── rules/
│   │   ├── agents/
│   │   ├── skills/
│   │   └── prompts/
│   ├── memory/                         # Git-tracked structured Markdown memory (user-owned)
│   │   ├── decisions.md                # Architectural Decision Records (ADRs)
│   │   ├── conventions.md              # Project coding & naming conventions
│   │   ├── glossary.md                 # Domain terminology
│   │   └── lessons-learned.md          # Accumulated gotchas & session insights
│   └── tools/
│       └── mcp-template.json           # Declarative MCP server reference template
├── docs/
│   ├── context/
│   │   ├── raw-requirements.md         # Preserved immutable raw input snapshots (Phase 2)
│   │   └── project-context.md          # Structured, refined, approved project context (Phases 2–3)
│   ├── database/
│   │   ├── erd.md                      # Mermaid ERD / data model diagram (Phase 4)
│   │   └── architecture.md             # Database design overview, entities, constraints, indexes, ADRs (Phase 4)
│   ├── roadmap/
│   │   ├── roadmap.yaml                # Machine-readable roadmap source of truth (Phase 5)
│   │   └── ROADMAP.md                  # Auto-rendered human-readable roadmap & status board (Phase 5)
│   └── architecture/                   # Optional high-level project architecture notes
├── specs/
│   └── <spec-id>-<slug>/               # Individual specification workspace (Phase 6)
│       ├── spec.md                     # Scope, requirements, acceptance criteria
│       ├── plan.md                     # Technical design & files to create/modify
│       ├── tasks.md                    # Granular implementation checklist
│       └── verification.md             # Evidence mapping acceptance criteria + check outputs
└── [Agent Adapter Folders]             # Generated by `atool sync` for enabled agents only
    ├── .agents/                        # (if `antigravity` enabled)
    ├── .claude/ & CLAUDE.md            # (if `claude` enabled)
    ├── .cursor/rules/                  # (if `cursor` enabled)
    ├── .github/                        # (if `copilot` enabled)
    └── .gemini/ & GEMINI.md            # (if `gemini` enabled)
```

---

## PHASE 1 — Project Initialization and Agentic Environment Scaffolding

Phase 1 builds the CLI foundation that initializes and maintains a complete, reusable agentic development environment for both **greenfield** and **brownfield** projects.

### 1. Project Initialization (`atool init`)

- **Greenfield:** `atool init <project-name> [--agent antigravity,claude,...] [--no-git] [--non-interactive]` creates a new directory and scaffolds the full environment.
- **Brownfield:** `atool init --here [--agent ...]` initializes inside an existing repository without touching existing application source code.
- **Git Integration (Optional & Configurable):** If the target directory is not already a Git repository, `atool init` initializes Git unless `--no-git` is passed. All `atool` features remain fully functional without Git.

### 2. Automatic Configuration & Brownfield Stack Auto-Detection

During `atool init`, the CLI creates `.agentic/config.yaml` via interactive prompts (or non-interactive flags/defaults). On brownfield repositories, `atool` inspects common project manifests (`pyproject.toml`, `package.json`, `go.mod`, `Cargo.toml`, `Makefile`, etc.) to suggest default `commands.test`, `commands.lint`, `commands.typecheck`, and `commands.build` values.

Example `.agentic/config.yaml`:

```yaml
project:
  name: my-project
  description: ""

agents:
  enabled:
    - antigravity
    - claude

workflow:
  database:
    enabled: true           # Set false for database-free projects (marks Phase 4 not-applicable)
    paradigm: auto          # auto | relational | document | hybrid
  roadmap:
    allow_parallel_specs: false
  git:
    branch_per_spec: false  # Opt-in: true auto-creates spec/<spec-id>-<slug> on `atool roadmap start`
    branch_prefix: "spec/"

commands:                   # Used by Phase 6 `/agentic-verify` when non-empty
  test: ""
  lint: ""
  typecheck: ""
  build: ""
```

### 3. Scaffolded Core Components

1. **Agent Contexts & Rules (`.agentic/core/rules/` + `AGENTS.md`):** Universal SDD workflow rules, artifact locations, approval gate rules, and coding guardrails.
2. **Built-in Agent Role Definitions (`.agentic/core/agents/`):** Five concrete reusable roles mapped directly to the workflow phases:
   - `requirements-analyst.md` (Phases 2–3)
   - `database-architect.md` (Phase 4)
   - `system-planner.md` (Phase 5 & Phase 6b)
   - `implementation-engineer.md` (Phase 6c)
   - `verification-reviewer.md` (Phase 6d)
3. **Core Skills (`.agentic/core/skills/`):** The eight built-in `/agentic-*` skills covering Phases 2–6.
4. **Reusable Prompts & Templates (`.agentic/core/prompts/`, `.agentic/core/templates/`):** Structured Markdown/YAML templates with YAML frontmatter pre-wired for `atool check`.
5. **Memory System (`.agentic/memory/`):** Git-tracked structured Markdown files (`decisions.md`, `conventions.md`, `glossary.md`, `lessons-learned.md`) managed by agents and `atool memory add|list`.
6. **Tools & Integrations (`.agentic/tools/` + `.agentic/config.yaml`):** Declarative `mcp-template.json` reference, configurable shell command bindings (`test`, `lint`, `typecheck`, `build`), and built-in `atool` CLI helpers.
7. **Documentation & Spec Directories (`docs/`, `specs/`):** Pre-structured folders for context, database, roadmap, architecture, and per-spec workspaces.

### 4. Custom Skills, Overrides & Adapter Sync (`atool sync`, `atool upgrade`)

- **Creating custom skills:** Developers run `atool skill new <name>` (scaffolding `.agentic/custom/skills/<name>/SKILL.md`) or place custom files in `.agentic/custom/{skills,rules,prompts,agents}/`.
- **Overriding built-in assets:** Any asset in `.agentic/custom/` sharing a name with `.agentic/core/` overrides the core version during sync.
- **Adapter compilation (`atool sync`):** Merges `core` + `custom` (custom wins on collision) and regenerates the thin adapter files for every agent listed in `agents.enabled` plus `AGENTS.md`. Automatically executed by `atool init` and `atool upgrade`.
- **Safe upgrades (`atool upgrade`):** Compares `.agentic/core/` against `.agentic/manifest.json`, updates unmodified core files cleanly, preserves `.agentic/custom/`, `.agentic/config.yaml`, `.agentic/memory/`, `docs/`, and `specs/`, and prompts (or writes `.new` files) if a core file was locally edited.

### 5. Expected Outcome

At the end of Phase 1, the developer has a ready-to-use, Git-friendly agentic workspace configured for their chosen AI coding agent(s), with zero manual scaffolding required.

---

## PHASE 2 — Raw Project Requirements and Context Engineering

Phase 2 captures the developer's unstructured project vision and transforms it into a structured, agent-ready Project Context while preserving the original raw input immutably.

### 1. Invoke `/agentic-context`

The developer invokes `/agentic-context` using either **inline text** or **file input**:

- **Inline input:**
  ```text
  /agentic-context

  Your raw project ideas, problems, features, tech stack, and constraints...
  ```
- **File input:** Write raw notes directly into `docs/context/raw-requirements.md` (or pass a path such as `/agentic-context ./notes/idea.md`) and invoke `/agentic-context`.

Calling `/agentic-context` is mandatory to establish `docs/context/project-context.md`; raw notes must not be used directly as the finalized Project Context.

### 2. Preserve Immutable Raw Snapshots & Non-Destructive Re-Runs

- Every invocation appends a **timestamped snapshot** (e.g., `## Raw Input — YYYY-MM-DD HH:MM`) to `docs/context/raw-requirements.md` without overwriting prior snapshots.
- **First run:** Generates `docs/context/project-context.md` with YAML frontmatter `status: draft`, `version: 1`.
- **Subsequent runs (when `project-context.md` already exists):** Performs a **non-destructive merge**—incorporating newly added requirements and flagging any conflicts with existing sections instead of wiping Phase 3 refinements. Sets `status: draft` and increments `version` so the additions go through `/agentic-grill` and re-approval.

### 3. Raw-to-Project Context Transformation Rules

`/agentic-context` must:

1. **Analyze the entire raw input** to capture purpose, business goals, user personas, problems, workflows, features, non-functional requirements, and constraints.
2. **Organize into standardized sections** (Overview, Problem Statement, Target Users, Core Features & Business Rules, Technical Stack & Constraints, Integrations, Non-Functional Requirements, Open Questions / Ambiguities).
3. **Preserve explicit technical preferences** and original intent without inventing unrequested features or silently dropping requirements.
4. **Surface—never guess—major gaps** by recording unclear items explicitly in an `Open Questions & Ambiguities` section for Phase 3.

### 4. Expected Outcome

| Artifact | Location | Purpose |
|---|---|---|
| Raw Project Requirements | `docs/context/raw-requirements.md` | Immutable, timestamped archive of the developer's raw inputs. |
| Project Context | `docs/context/project-context.md` | Structured, agent-readable foundational context (`status: draft` until approved in Phase 3). |

---

## PHASE 3 — Project Context Validation and AI-Guided Refinement

Phase 3 eliminates hidden ambiguities before architecture and planning begin by critically challenging `docs/context/project-context.md` through interactive refinement.

### 1. Invoke `/agentic-grill`

```text
/agentic-grill
```

The skill automatically runs `atool check` and reads `docs/context/project-context.md` (and `docs/context/raw-requirements.md` for intent verification). The developer does not need to specify file paths or re-paste requirements.

### 2. Critical Requirements Analysis

Acting as a rigorous requirements analyst, `/agentic-grill` audits the entire Project Context for:

- **Missing requirements** (unaddressed business rules, user roles, lifecycle states, error paths).
- **Ambiguous statements** (terms open to multiple interpretations).
- **Conflicting requirements** (contradictions across sections).
- **Technical uncertainties** (unresolved stack choices, auth/authorization models, API/integration boundaries, whether a database is needed).
- **Incomplete workflows & edge cases**.
- **Unverified assumptions** and **security, data integrity, performance, and operational gaps**.

### 3. Progressive Interactive Questioning

1. Ground every question in actual gaps discovered in `project-context.md` (never re-ask clearly answered items).
2. Explain *why* each clarification matters and provide a concrete recommended option where helpful.
3. Group questions into manageable thematic rounds (prioritizing high-impact architectural and business decisions first).
4. Challenge weak or contradictory decisions constructively, but never silently commit major decisions without developer confirmation.

### 4. Updating the Document & Explicit Approval Gate

- After each round of answers, `/agentic-grill` updates `docs/context/project-context.md` directly—resolving conflicts, updating affected sections consistently, removing resolved open questions, and recording key architectural rationale in `.agentic/memory/decisions.md` when appropriate.
- `docs/context/raw-requirements.md` remains untouched.
- **Iterative loop:** After updating, the skill reassesses the entire document for remaining gaps.
- **Explicit finalization:** The skill must **never** auto-approve `project-context.md`. Only when the developer explicitly confirms they are satisfied does the skill run `atool approve project-context`, setting YAML frontmatter `status: approved` and recording its canonical SHA-256 hash.

### 5. Expected Outcome

A thoroughly challenged, consistent, developer-approved `docs/context/project-context.md` (`status: approved`) serving as the authoritative reference for Phases 4–6.

---

## PHASE 4 — Database Architecture and ERD Generation

Phase 4 translates the approved Project Context into a paradigm-adaptive data architecture and visual ERD—or formally skips database design for database-free projects.

### 1. Invoke `/agentic-db`

```text
/agentic-db
```

On startup, `/agentic-db` runs `atool check`:
- Automatically locates `docs/context/project-context.md` and `.agentic/config.yaml`.
- If `project-context.md` is not yet `approved`, warns the developer and requires explicit confirmation before proceeding.
- If `project-context.md` was updated after an existing database design was approved (hash drift), highlights the drift and prompts for reassessment.

### 2. Paradigm-Adaptive Modeling & Database-Free Projects

`/agentic-db` adapts strictly to the technology stack and requirements in `project-context.md` (and `workflow.database.paradigm` in `.agentic/config.yaml`):

- **Database-free projects** (e.g., CLI tools, libraries, static sites, pure frontend apps): If `workflow.database.enabled: false` in `.agentic/config.yaml` or the developer confirms no database is needed, `/agentic-db` records `status: not-applicable` in `docs/database/architecture.md` (with `atool config set workflow.database.enabled false`) so Phase 5 proceeds cleanly without blocking.
- **Relational (SQL):** Entities, attributes, data types, PKs, FKs, cardinalities, junction tables, normalization, referential integrity, constraints, and indexing strategy.
- **Document / NoSQL / Key-Value / Graph:** Collections/aggregates, embedded vs. referenced schemas, partition/sort keys, primary access patterns, TTL/consistency rules, and secondary indexes.
- **Hybrid:** Models each data store according to its paradigm and documents cross-store synchronization boundaries.

### 3. Design-Only Artifacts (Mermaid + Markdown)

Phase 4 is **design-only**—runnable SQL migrations, DDL, and ORM models are deferred to Phase 6 implementation specs. `/agentic-db` generates two artifacts under `docs/database/`:

1. **`docs/database/erd.md`** — YAML frontmatter (recording `upstream_hashes.project_context`) + a comprehensive **Mermaid `erDiagram`** (or Mermaid data-model/access-pattern diagram for non-relational stores) clearly showing entities/collections, fields, PK/FK/keys, cardinalities, and junction tables.
2. **`docs/database/architecture.md`** — YAML frontmatter + structured sections:
   - Database Paradigm & Overview
   - Entity / Collection Reference (purpose, fields, types, nullability, constraints)
   - Relationships & Access Patterns
   - Business Rules & Data Integrity Constraints
   - Indexing & Scalability Strategy
   - Design Decisions & Rationale (mirroring major choices into `.agentic/memory/decisions.md`)

### 4. Validation & Explicit Approval

Before finishing, `/agentic-db` self-audits the generated design against `project-context.md` for missing entities/attributes, broken relationships, normalization/access-pattern issues, or unmodeled business rules. If requirements are missing, it asks the developer (and recommends updating `project-context.md`) rather than inventing schema requirements.

Once the developer approves the design, the skill runs `atool approve database`, setting `status: approved` on `docs/database/erd.md` and `docs/database/architecture.md`.

---

## PHASE 5 — Development Roadmap Generation and Progress Tracking

Phase 5 converts the approved Project Context and Database Architecture into an ordered, dependency-aware Development Roadmap broken into manageable, independently verifiable specifications.

### 1. Invoke `/agentic-roadmap`

```text
/agentic-roadmap
```

On startup, `/agentic-roadmap` runs `atool check` and automatically loads:
- `docs/context/project-context.md`
- `docs/database/erd.md` and `docs/database/architecture.md` (unless marked `not-applicable`)
- `.agentic/memory/decisions.md` and `.agentic/config.yaml`

### 2. Dependency-Driven Sequencing

`/agentic-roadmap` determines implementation order dynamically from system architecture rather than copying feature order from `project-context.md`, balancing:
- Foundational infrastructure and shared modules first.
- Database/schema dependencies and core domain entities.
- Business priority and end-to-end vertical value slices.
- Technical dependencies, complexity, and early risk mitigation.

### 3. Dual Artifact Storage: `roadmap.yaml` + Auto-Rendered `ROADMAP.md`

To guarantee deterministic status updates, dependency checks, and clean human readability, Phase 5 maintains two synchronized files under `docs/roadmap/`:

1. **`docs/roadmap/roadmap.yaml` (Single Source of Truth):** Machine-readable YAML containing frontmatter metadata (`status`, `version`, `upstream_hashes`), ordered `phases`, and each phase's `specs` with:
   - `id` (e.g., `P1-S1`, `P1-S2`)
   - `slug` (e.g., `project-foundation`)
   - `title`, `objective`, `scope`, `deliverables`
   - `requirements` (traceability references back to `project-context.md`)
   - `depends_on` (list of prerequisite spec IDs)
   - `acceptance_criteria` (concrete, verifiable checklist items)
   - `status`, `started_at`, `completed_at`, `blocked_reason` / `superseded_by` (when applicable)
2. **`docs/roadmap/ROADMAP.md` (Auto-Rendered View):** Generated deterministically from `roadmap.yaml` by `atool roadmap render` (and automatically refreshed on every `atool roadmap` mutation). Developers should not hand-edit statuses in `ROADMAP.md`.

### 4. Status Lifecycle & Rollup Rules

| Status | Meaning |
|---|---|
| `PLANNED` | Defined in the roadmap; not yet started. |
| `IN PROGRESS` | Currently undergoing specification, planning, implementation, or verification in Phase 6. |
| `IMPLEMENTED` | Verified against all acceptance criteria and configured checks, and explicitly confirmed by the developer. |
| `BLOCKED` | Paused due to an unresolved dependency or external issue (requires `blocked_reason`). |
| `SUPERSEDED` | Replaced by a revised specification due to requirement changes; preserved in the roadmap for full audit history (never silently deleted). |

**Deterministic enforcement rules (implemented in `atool roadmap`):**
- A spec cannot transition to `IN PROGRESS` unless all `depends_on` specs are `IMPLEMENTED` (unless explicitly overridden with `--force`).
- By default, only **one** spec may be `IN PROGRESS` at a time (sequential SDD), overridable via `workflow.roadmap.allow_parallel_specs: true` or `--allow-parallel`.
- A spec must **never** be marked `IMPLEMENTED` merely because code was written; it must pass Phase 6 verification.
- Phase status rolls up automatically: `IMPLEMENTED` only when all non-`SUPERSEDED` specs in that phase are `IMPLEMENTED`; `BLOCKED` if any active spec is `BLOCKED` and none are `IN PROGRESS`; `IN PROGRESS` when at least one spec is `IN PROGRESS` or partially `IMPLEMENTED`; otherwise `PLANNED`.

### 5. Expected Outcome

A developer-approved (`atool approve roadmap`) `docs/roadmap/roadmap.yaml` and rendered `docs/roadmap/ROADMAP.md` ready to drive Phase 6 execution one specification at a time.

---

## PHASE 6 — Spec-to-Code Execution and Verification Loop

Phase 6 operationalizes the Sequential Development Workflow described in Phase 5, taking one roadmap specification at a time from detailed spec to verified implementation and roadmap completion.

### 1. Per-Specification Workspace (`specs/<spec-id>-<slug>/`)

Each specification gets an isolated directory containing four structured artifacts:

```text
specs/P1-S1-core-auth/
├── spec.md          # Detailed functional/technical spec & measurable acceptance criteria
├── plan.md          # Implementation architecture, file change plan, DB/API mapping
├── tasks.md         # Ordered, granular implementation checklist
└── verification.md  # Acceptance criteria evidence table, command outputs, sign-off record
```

### 2. The Four Phase 6 Skills

#### Step 6a — `/agentic-spec [spec-id]` (Draft & Finalize Specification)
1. Runs `atool check` and selects the next eligible `PLANNED` spec from `docs/roadmap/roadmap.yaml` (or the specified `spec-id`).
2. Calls `atool roadmap start <spec-id>`:
   - Verifies dependencies and sequential single-active-spec policy (unless `--allow-parallel`).
   - Marks the spec `IN PROGRESS` in `roadmap.yaml` and re-renders `ROADMAP.md`.
   - If `workflow.git.branch_per_spec: true`, creates/checks out `spec/<spec-id>-<slug>`.
3. Generates `specs/<spec-id>-<slug>/spec.md` derived from `project-context.md`, `docs/database/`, and the roadmap entry's scope/requirements.
4. Highlights any spec-level ambiguities for quick developer confirmation and stamps `spec.md` as `approved` (`atool approve spec <spec-id>`) before planning.

#### Step 6b — `/agentic-plan [spec-id]` (Technical Implementation Plan & Tasks)
1. Reads the approved `spec.md`, `project-context.md`, `docs/database/`, `.agentic/memory/`, and existing codebase structure.
2. Produces:
   - `specs/<spec-id>-<slug>/plan.md` (concrete architecture, files to create/modify, schema/migration steps if applicable, test strategy, edge-case handling).
   - `specs/<spec-id>-<slug>/tasks.md` (small, ordered, checkable implementation tasks).
3. Presents the plan for developer review/adjustment before coding begins.

#### Step 6c — `/agentic-implement [spec-id]` (Guided Implementation)
1. Follows `plan.md` and `tasks.md` sequentially, adhering to `.agentic/memory/conventions.md` and `.agentic/core/rules/`.
2. Checks off tasks in `tasks.md` as they are implemented and adds corresponding unit/integration tests.
3. If an unexpected blocker arises, calls `atool roadmap block <spec-id> --reason "..."` and alerts the developer rather than silently improvising around architectural constraints.
4. Records noteworthy technical decisions or gotchas into `.agentic/memory/decisions.md` or `.agentic/memory/lessons-learned.md`.
5. Does **not** mark the spec `IMPLEMENTED`; instructs the developer to run `/agentic-verify`.

#### Step 6d — `/agentic-verify [spec-id]` (Dual Verification Gate & Roadmap Completion)
Marking a specification `IMPLEMENTED` requires passing a **three-part verification gate**:

1. **Acceptance Criteria Audit:** The skill evaluates every acceptance criterion in `spec.md` against the actual codebase and records concrete evidence (file paths, test names, behavior checks) in `specs/<spec-id>-<slug>/verification.md`.
2. **Configured Automated Checks:** Runs all non-empty commands configured in `.agentic/config.yaml` (`commands.test`, `commands.lint`, `commands.typecheck`, `commands.build`) via `atool verify <spec-id>` and logs pass/fail outputs in `verification.md`.
3. **Explicit Developer Confirmation:** Presents the verification summary to the developer. Only after explicit confirmation does the skill run `atool roadmap complete <spec-id>`, which:
   - Confirms `verification.md` exists with all criteria satisfied and automated checks passing.
   - Stamps the spec `IMPLEMENTED` with `completed_at` in `roadmap.yaml`, rolls up the parent phase status if all specs in the phase are done, and re-renders `ROADMAP.md`.

The next specification never starts automatically; the developer initiates the next cycle with `/agentic-spec`.

---

## Technical Architecture & Implementation Specifications

### 1. Technology Stack & Packaging

- **Language:** Python **3.11+**
- **Core runtime dependencies (minimal by design):**
  - `typer` — CLI command tree, argument parsing, help generation
  - `rich` — readable terminal tables, status boards, drift warnings, interactive prompts
  - `pyyaml` — `.agentic/config.yaml`, `roadmap.yaml`, and YAML frontmatter parsing/serialization
- **Build & Packaging:** Standard `pyproject.toml` (`hatchling` build backend) with `atool` console script entry point (`agentic_tooling.cli:app`), installable via:
  - `uv tool install agentic-tooling` (or `uvx --from ... atool`)
  - `pipx install agentic-tooling`
  - `pip install agentic-tooling`
- **Cross-Platform Execution:** 100% pure Python across Windows, macOS, and Linux. All workflow helpers run through `atool` CLI subcommands—**no duplicated `.sh` / `.ps1` shell scripts**.
- **Testing & Quality (dev dependencies):** `pytest`, `ruff`.

### 2. Complete `atool` CLI Command Surface

| Command | Description |
|---|---|
| `atool init [dir]` | Initialize a new project directory or existing repo (`--here`), detect stack, configure `.agentic/config.yaml`, scaffold `.agentic/` + `docs/` + `specs/`, init Git (unless `--no-git`), and run `atool sync`. |
| `atool sync` | Compile `.agentic/core/` + `.agentic/custom/` (custom overrides core) into thin adapter files for all enabled agents in `.agentic/config.yaml` plus `AGENTS.md`. |
| `atool upgrade` | Safely upgrade `.agentic/core/` using `.agentic/manifest.json` SHA-256 tracking without clobbering user edits, then re-run `atool sync`. |
| `atool status` | Display a Rich dashboard of phase approval states, upstream drift warnings, active spec, and overall roadmap progress. |
| `atool check [--phase <name>]` | Deterministic validator invoked by skills: checks prerequisite approvals, YAML frontmatter validity, and SHA-256 `upstream_hashes` drift (exits non-zero with structured report on drift/unapproved gates). |
| `atool approve <artifact> [spec-id]` | Explicitly mark `project-context`, `database`, `roadmap`, or `spec <id>` as `approved`, bumping version and recording upstream hashes. |
| `atool config get/set <key> [value]` | Read or update settings in `.agentic/config.yaml` (e.g., `atool config set workflow.database.enabled false`). |
| `atool roadmap render` | Regenerate `docs/roadmap/ROADMAP.md` from `docs/roadmap/roadmap.yaml`. |
| `atool roadmap next` | Show the next eligible `PLANNED` specification whose dependencies are satisfied. |
| `atool roadmap start <spec-id>` | Validate dependencies & sequential lock (`--allow-parallel` to override), mark `IN PROGRESS`, create Git branch if configured, and re-render `ROADMAP.md`. |
| `atool roadmap block <spec-id> --reason "..."` | Mark a spec `BLOCKED` with reason and re-render `ROADMAP.md`. |
| `atool roadmap supersede <spec-id> --by <new-id>` | Mark a spec `SUPERSEDED` while preserving audit history and re-render `ROADMAP.md`. |
| `atool roadmap complete <spec-id>` | Verify `verification.md` & passing check state, mark `IMPLEMENTED`, roll up parent phase status, and re-render `ROADMAP.md`. |
| `atool verify <spec-id>` | Execute configured `commands.{test,lint,typecheck,build}` from `.agentic/config.yaml` and output structured pass/fail results for `verification.md`. |
| `atool memory add <type>` / `atool memory list` | Append structured entries to `.agentic/memory/{decisions,conventions,glossary,lessons-learned}.md` or list recorded knowledge. |
| `atool skill new <name>` | Scaffold a custom skill template in `.agentic/custom/skills/<name>/SKILL.md` and run `atool sync`. |

### 3. Proposed Repository Layout (for `agentic-tooling` itself)

```text
agentic-tooling/
├── pyproject.toml
├── README.md
├── docs/
│   ├── installation.md
│   ├── workflow-guide.md
│   ├── cli-and-skills-reference.md
│   ├── configuration.md
│   ├── custom-skills.md
│   └── troubleshooting.md
├── src/
│   └── agentic_tooling/
│       ├── __init__.py
│       ├── cli.py                  # Typer app entrypoint (`atool`)
│       ├── config.py               # `.agentic/config.yaml` loader, schema & stack auto-detector
│       ├── manifest.py             # SHA-256 manifest tracking & safe upgrade diffing
│       ├── frontmatter.py          # YAML frontmatter parsing, hashing & drift checks
│       ├── roadmap.py              # `roadmap.yaml` validation, state transitions, rollups & MD renderer
│       ├── memory.py               # Structured Markdown memory helpers
│       ├── git_utils.py            # Optional Git init & branch-per-spec helpers
│       ├── adapters/               # Agent adapter registry & compilers
│       │   ├── base.py
│       │   ├── antigravity.py
│       │   ├── claude.py
│       │   ├── cursor.py
│       │   ├── copilot.py
│       │   ├── gemini.py
│       │   └── generic.py
│       ├── commands/               # Typer subcommand modules (init, sync, upgrade, check, approve, roadmap, verify, memory, skill, config, status)
│       └── assets/                 # Bundled core templates, rules, agents, skills, prompts
└── tests/
    ├── test_init_and_upgrade.py
    ├── test_adapters_sync.py
    ├── test_frontmatter_drift.py
    ├── test_roadmap_lifecycle.py
    ├── test_verify_and_memory.py
    └── test_cli_e2e.py
```

### 4. Documentation Requirements

Documentation must enable any developer with no prior familiarity to install, initialize, customize, and execute the full 6-phase workflow independently:

- **`README.md`:** Overview, core capabilities, 6-phase lifecycle diagram, prerequisites (Python 3.11+), installation (`uv` / `pipx` / `pip`), quick-start walkthrough, CLI & `/agentic-*` skill summary, supported agent adapters, and contribution guide.
- **Dedicated Guides (`docs/`):**
  - Installation & setup guide (greenfield + brownfield)
  - End-to-end 6-phase workflow guide with concrete examples
  - CLI command & `/agentic-*` skill reference
  - Generated project directory & `.agentic/config.yaml` reference
  - Authoring custom skills, overrides, and new agent adapters
  - Troubleshooting guide (drift resolution, upgrade conflicts, Git/non-Git usage)

### 5. Implementation Status Note

This specification defines the complete, resolved architecture and functional scope for `agentic-tooling` (`atool`). Do not begin writing implementation code until explicitly instructed to proceed to planning/implementation.
