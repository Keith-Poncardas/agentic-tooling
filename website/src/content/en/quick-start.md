---
title: Quick Start Guide
description: A practical, step-by-step beginner tutorial walking through a real sample project (campus-notes-app) from atool init through project context, grilling, optional database/UI design, roadmap, feature implementation, verification, and Day-2 maintenance.
keywords: [quick start, tutorial, atool init, agentic-context, agentic-grill, agentic-db, agentic-design, agentic-roadmap, agentic-spec, agentic-plan, agentic-implement, agentic-verify]
---

## What You Will Build in This Tutorial {#what-you-will-build}

In this walkthrough, you will take a brand-new sample web app—**`campus-notes-app`** (a simple note-sharing app for students)—from an empty folder to a fully planned, implemented, and verified first feature.

Every step tells you:
- **Where to run it** (Terminal vs AI Coding Agent chat),
- **What exact command to type**, and
- **What files `atool` and your AI agent produce**.

```mermaid caption="Your complete Day-1 journey in campus-notes-app"
flowchart LR
  S1["1. atool init"] --> S2["2. /agentic-context"]
  S2 --> S3["3. /agentic-grill + approve"]
  S3 --> S4["4a. /agentic-db & 4b. /agentic-design"]
  S4 --> S5["5. /agentic-roadmap"]
  S5 --> S6["6. /agentic-spec -> plan -> implement -> verify"]
```

## Step 1: Initialize the Project (`atool init`) {#step-1-init}

**Where to run:** In your **Terminal** (Windows PowerShell, macOS, or Linux), inside your projects folder (for example `C:\Users\<YourName>\Projects`).

```terminal
# shell: PowerShell
# caption: Scaffold campus-notes-app with Antigravity and Claude Code adapters
atool init campus-notes-app --agent antigravity,claude
---output---
Project name [campus-notes-app]: campus-notes-app
Enable Database Architecture phase (Phase 4a)? [Y/n]: y
Enable UI/UX Design phase (Phase 4b)? [Y/n]: y
Development mode (individual / team) [individual]: individual
Enable Optional Git Workflow? [y/N]: n

Initialized agentic-tooling workspace at campus-notes-app
Synced 14 skills across: antigravity, claude, generic (AGENTS.md)
```

Now open the new `campus-notes-app` folder in your AI coding editor (Antigravity, Claude Code, Cursor, VS Code + Copilot, etc.) and navigate into it in your terminal:

```terminal
# shell: PowerShell
# caption: Enter your new project folder and inspect generated structure
cd campus-notes-app
atool status
---output---
Project: campus-notes-app (mode: individual)
Agents: antigravity, claude
Project Context: missing
Database Design: missing (enabled)
UI Design System: missing (enabled)
Roadmap: missing
```

:::tip No Database or No UI?
If you are building a pure CLI tool or backend library, pass `--no-db` and/or `--no-design` during `atool init` (or update `.agentic/config.yaml` later). `atool` cleanly skips those phases as `not-applicable`.
:::

## Step 2: Provide Raw Requirements & Generate Project Context (`/agentic-context`) {#step-2-context}

**Where to run:** In your **AI Coding Agent chat** inside `campus-notes-app`.

Type `/agentic-context` followed by your plain-English (or Taglish!) idea—even if it is rough or incomplete:

```markdown title="Prompt in AI Agent Chat"
/agentic-context

I want to build Campus Notes, a web app where university students can create accounts,
upload study notes grouped by course code, search notes by keyword, and bookmark
favorite notes. Keep the backend in Python FastAPI with PostgreSQL and the frontend in
React + Tailwind CSS.
```

**What happens automatically:**
1. Your raw prompt is saved **verbatim** (never overwritten) into `docs/context/raw-requirements.md`.
2. Your AI agent drafts a structured, agent-ready **`docs/context/project-context.md`** (`status: draft`) containing Vision, User Roles, Core Features, Technology Stack, Non-Functional Requirements, and an explicit **`## Open Questions & Ambiguities`** checklist listing anything still unclear (such as file upload limits, moderation rules, or authentication method).

## Step 3: Clarify Requirements & Approve Project Context (`/agentic-grill`) {#step-3-grill}

**Where to run:** In your **AI Coding Agent chat**.

```markdown title="Prompt in AI Agent Chat"
/agentic-grill
```

**What happens:**
- Your AI agent asks focused, multiple-choice clarifying questions in rounds (3–5 questions at a time)—for example: *"Should note uploads support Markdown text only, or PDF attachments too?"* or *"Should accounts require a `.edu` email?"*
- As you answer each round, the agent updates `docs/context/project-context.md`, removes resolved questions, and logs major architectural decisions into `.agentic/memory/decisions.md`.
- Once zero ambiguities remain, the agent asks for your explicit confirmation and runs:

```terminal
# shell: PowerShell
# caption: Lock project-context.md as approved (run after explicit confirmation)
atool approve project-context
---output---
Approved project-context (status: approved, version: 2, hash: a81f3c20)
```

:::important Why Approval Matters
`atool` computes a SHA-256 fingerprint of `project-context.md`. Every downstream document (database design, roadmap, specs) records that hash. If requirements ever change later, `atool check` immediately alerts you to upstream drift!
:::

## Step 4: Database Architecture & UI Design System (`/agentic-db` & `/agentic-design`) {#step-4-db-design}

### Phase 4a — Database Architecture & Mermaid ERD (`/agentic-db`) {#step-4a-db}

**Where to run:** In your **AI Coding Agent chat** (because `workflow.database.enabled: true`):

```markdown title="Prompt in AI Agent Chat"
/agentic-db
```

The agent reads your approved `project-context.md`, drafts **`docs/database/architecture.md`** (tables, indexes, relationships, migration conventions) and **`docs/database/erd.md`** (a Mermaid Entity-Relationship Diagram), and asks for your approval:

```terminal
# shell: PowerShell
# caption: Approve the database architecture and ERD
atool approve database
```

### Phase 4b — UI/UX Design System (`/agentic-design`) {#step-4b-design}

**Where to run:** In your **AI Coding Agent chat** (because `workflow.design.enabled: true`):

```markdown title="Prompt in AI Agent Chat"
/agentic-design
```

*(Optional: Drop screenshots, wireframes, or brand specs into `docs/design/references/` first—the agent automatically ingests them!)* The agent drafts **`docs/design/design-system.md`** (and optional `docs/design/tokens.json`) and asks for your approval:

```terminal
# shell: PowerShell
# caption: Approve the UI/UX design system
atool approve design
```

## Step 5: Generate the Development Roadmap (`/agentic-roadmap`) {#step-5-roadmap}

**Where to run:** In your **AI Coding Agent chat**.

```markdown title="Prompt in AI Agent Chat"
/agentic-roadmap
```

**What happens:**
1. The agent analyzes your approved `project-context.md`, database ERD, and design system.
2. It creates **`docs/roadmap/roadmap.yaml`**—the single source of truth listing phases and dependency-ordered specs (for example `P1-S1` *Project Foundation & Auth*, `P1-S2` *Notes CRUD & Course Filtering*, `P1-S3` *Search & Bookmarks*).
3. It runs `atool roadmap validate` (checking for dependency cycles) and `atool roadmap render` (generating a clean Markdown dashboard in **`docs/roadmap/ROADMAP.md`**).
4. Once you confirm the ordering, the agent stamps approval:

```terminal
# shell: PowerShell
# caption: Approve the roadmap before building specs
atool approve roadmap
```

## Step 6: Build & Verify Your First Feature (Phase 6 Loop) {#step-6-implement}

Now you execute **one specification at a time** in dependency order:

1. **Draft the Specification (`/agentic-spec`):**
   - Runs `atool roadmap next` and `atool roadmap start P1-S1`.
   - Creates `specs/P1-S1-project-foundation-and-auth/spec.md` (`status: draft`) with exact functional requirements, edge cases, and testable Acceptance Criteria.
   - Review any open questions (run `/agentic-grill P1-S1` if needed), then confirm approval (`atool approve spec P1-S1`).
2. **Create Technical Plan & Task Checklist (`/agentic-plan`):**
   - Writes `specs/P1-S1-.../plan.md` (architecture, files to create/edit, test strategy) and `specs/P1-S1-.../tasks.md` (ordered `- [ ]` implementation checklist).
3. **Write Code & Tests (`/agentic-implement`):**
   - Runs `atool check --phase implement --spec P1-S1 --json` (refuses to code unless `spec.md` is `approved` with zero open questions).
   - Implements each task in `tasks.md`, writes automated tests, checks off `- [x]` items, and runs your configured test/lint/typecheck/build commands via `atool verify P1-S1`.
4. **Verify & Update Status (`/agentic-verify`):**
   - Audits every Acceptance Criterion with real file/test evidence in `specs/P1-S1-.../verification.md`.
   - Runs `atool verify P1-S1 --json` to prove every automated check passes.
   - Asks for your explicit sign-off, then runs:

```terminal
# shell: PowerShell
# caption: Mark P1-S1 as IMPLEMENTED and re-render ROADMAP.md
atool roadmap complete P1-S1
---output---
Completed spec P1-S1 -> status: IMPLEMENTED
Updated docs/roadmap/ROADMAP.md
```

Repeat Step 6 for `P1-S2`, `P1-S3`, and every remaining spec!

## Step 7: Maintain Context, Features & Bug Fixes on Day-2 {#step-7-day2}

Once your app is running, you never need to restart from Phase 2:

- **Adding a new feature idea (even vague):** Run `/agentic-feature <your idea>` → clarify & approve with `/agentic-grill FEAT-001` → `/agentic-implement FEAT-001` → `/agentic-verify FEAT-001`.
- **Fixing a bug:** Run `/agentic-fix <bug description>` (bypasses the sequential spec lock so urgent hotfixes don't wait!) → `/agentic-grill FIX-001` → `/agentic-implement FIX-001` → `/agentic-verify FIX-001`.
- **Recording lasting team knowledge:** Save decisions, conventions, terms, and bug lessons in `.agentic/memory/` via `atool memory add`.
- **Syncing after context updates:** If a Day-2 feature updates `project-context.md`, re-approve it (`atool approve project-context`) and run `atool roadmap sync-hashes` so active docs stay drift-free while completed specs remain untouched.

## What to Read Next {#next-steps}

- Understand every folder, module, and guard rail inside [Core Concepts & Architecture](doc:core-concepts).
- Customize `.agentic/config.yaml` in [Configuration](doc:configuration).
- Working with 2+ developers? Read the [v0.4.0 Team Development Guide](doc:team-development).
