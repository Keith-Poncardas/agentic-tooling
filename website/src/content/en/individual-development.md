---
title: Individual Development Mode
description: Lightweight, zero-overhead Spec-Driven Development for solo developers—how Individual Mode works by default, sequential focus with hotfix bypass, and how to upgrade to Team Mode later.
keywords: [individual mode, solo developer, workflow.mode, sequential lock, hotfix bypass, allow-parallel, team upgrade]
---

## What Is Individual Mode? {#overview}

**Individual Mode** (`workflow.mode: individual`) is the **default development mode** in `agentic-tooling` (`atool` v0.4.0). It is designed specifically for **solo developers** who manage and implement every feature themselves.

When Individual Mode is active:
- **Zero team files are created.** There is no `docs/team/` folder, no developer roster, no contract registry, and no integration board cluttering your repository.
- **No team adapter rules are compiled.** Running `atool sync` keeps your AI agent instructions lean and focused strictly on Spec-Driven Development (plus Database, Design, or Git rules only if you enabled them).
- **Simple 5-state roadmap lifecycle.** Your specs move cleanly through `PLANNED` → `IN PROGRESS` → `IMPLEMENTED` (with `BLOCKED` and `SUPERSEDED` when needed)—no extra `PENDING INTEGRATION` step.

:::note Individual Mode Remains 100% Lightweight in v0.4.0
Even though v0.4.0 introduced full multi-developer Team Mode, solo developers do not need to configure a single team setting. Running `atool init -y` automatically chooses `workflow.mode: individual`.
:::

## How to Start in Individual Mode {#setup}

### New Project (Greenfield) {#setup-greenfield}

Initialize your repository normally—Individual Mode is selected automatically:

```terminal
# shell: PowerShell / Bash
# caption: Initialize a solo project in Individual Mode
atool init --mode individual -y
---output---
Initialized agentic-tooling in C:/projects/my-solo-app
• Mode: individual | Agents: antigravity, claude
• Config saved to .agentic/config.yaml
• Synced 14 skills across generic, antigravity, claude
```

### Existing Project (Brownfield) {#setup-brownfield}

```terminal
# shell: PowerShell / Bash
# caption: Onboard an existing solo project with brownfield migration
atool migrate --mode individual --from README.md -y
---output---
Initialized `.agentic/` for brownfield migration in C:/projects/legacy-app
• Development mode: individual
• Snapshotted into raw-requirements.md: README.md
```

### Check Your Current Mode Anytime {#check-mode}

```terminal
# shell: PowerShell / Bash
# caption: Verify Individual Mode is active
atool team status
---output---
╭────────────────────────── atool team status ───────────────────────────╮
│ • Development mode: individual                                         │
│ • Roster (`docs/team/roster.yaml`): not initialized (0 member(s))      │
│ • Active developer: unresolved (No docs/team/roster.yaml found.)       │
│ Individual Mode is active (zero team overhead). Run `atool team init`  │
│ or `atool team mode team` to enable Team Mode.                         │
╰────────────────────────────────────────────────────────────────────────╯
```

## Day-to-Day Solo Workflow {#daily-workflow}

In Individual Mode, `atool` keeps your focus sharp by enforcing a **sequential single-active-spec policy** by default:

```mermaid caption="Solo developer feature loop with urgent hotfix bypass"
flowchart LR
    Next["1. atool roadmap next<br/>Pick next eligible spec"] --> Spec["2. /agentic-spec<br/>Draft spec.md"]
    Spec --> Plan["3. /agentic-plan<br/>Create plan.md + tasks.md"]
    Plan --> Impl["4. /agentic-implement<br/>Code & write tests"]
    Impl --> Verify["5. /agentic-verify<br/>Run atool verify + sign off"]
    Verify --> Complete["6. atool roadmap complete<br/>Stamp IMPLEMENTED"]
    Complete --> Next
    Impl -. "Urgent bug found!" .-> Fix["/agentic-fix -> FIX-NNN<br/>Bypasses sequential lock safely"]
    Fix -. "Verified & complete" .-> Impl
```

### Why Sequential Focus Helps Solo Developers {#sequential-lock}

When `workflow.roadmap.allow_parallel_specs` is `false` (the default), `atool roadmap start P1-S2` will stop you if `P1-S1` is still `IN PROGRESS`. This prevents AI coding agents from mixing half-finished changes from two features in the same working tree.

### Urgent Bug Fix Bypass (`FIX-*`) {#hotfix-bypass}

Real projects have production bugs even while you are mid-feature. Any specification with `kind: fix` (created via `/agentic-fix` or `atool roadmap add --kind fix --start`, yielding `FIX-001`, `FIX-002`, etc.) **automatically bypasses the sequential lock**! You can diagnose, fix, verify, and complete an urgent bug without abandoning or force-closing your active feature spec.

### Opting In to Parallel Solo Specs (Optional) {#parallel-solo}

If you intentionally want two solo specs open at the same time (for example, using separate Git worktrees), you have two choices:
- **One-time override:** Pass `--allow-parallel` on a single command:
  ```bash
  atool roadmap start P1-S2 --allow-parallel
  ```
- **Project-wide setting:** Update `.agentic/config.yaml`:
  ```bash
  atool config set workflow.roadmap.allow_parallel_specs true
  ```

## Upgrading From Individual Mode to Team Mode Later {#upgrade-to-team}

Projects grow! If a second developer joins your solo repository six months later, you never need to re-initialize or rewrite your existing specs.

Run **one non-destructive command**:

```terminal
# shell: PowerShell / Bash
# caption: Upgrade an existing solo project to Team Mode without touching existing specs
atool team init
---output---
╭─────────────────────────── atool team init ────────────────────────────╮
│ Enabled Team Mode (`workflow.mode = team`)                             │
│ • Workspace: `docs/team/` (3 dir(s), 2 file(s) created)                │
│ • Seeded initial lead: keith (Keith <keith@example.com>)               │
│ • Adapters synced: True                                                │
│                                                                        │
│ Next step: Add team members with                                       │
│ `atool team member add <id> --name "..." --email "..."`.               │
╰────────────────────────────────────────────────────────────────────────╯
```

And if you ever want to switch back to Individual Mode temporarily, `atool team mode individual` disables Team Mode rules **without deleting** your `docs/team/` files so you can re-enable them later.

:::tip Ready for Multi-Developer Collaboration?
Read the complete [Team Development Mode (v0.4.0)](doc:team-development) guide to see how architectural boundaries, shared contracts, boundary conflict guards, and the 6-state integration gate work in practice.
:::
