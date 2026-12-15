---
title: Development Workflows Overview
description: Choose the right agentic-tooling (atool v0.4.0) workflow for your project—Day-1 greenfield SDD, brownfield migration, Day-2 features and bug fixes, Optional Git Workflow, and Individual vs Team Mode.
keywords: [development workflows, greenfield, brownfield, day-2, individual mode, team mode, decision guide, sdd]
---

## Choosing the Right Workflow {#overview}

Every software project starts from a different place. You might be building a brand-new app from an empty folder, onboarding an existing codebase you have worked on for months, adding a small feature to an already-running app, or coordinating a 3-developer team.

`agentic-tooling` (`atool` v0.4.0) gives you a modular set of **deterministic workflows** so you only enable what your project actually needs—without forcing heavy ceremony on simple projects.

```mermaid caption="Workflow decision map: pick your starting path in 30 seconds"
flowchart TD
    Start["Starting with atool v0.4.0"] --> Q1{"Existing codebase<br/>with code already?"}
    Q1 -->|No - brand-new project| Day1["Day-1 6-Phase SDD<br/>atool init -> /agentic-context"]
    Q1 -->|Yes - existing code| Brown["Brownfield Migration<br/>atool migrate -> /agentic-migrate"]
    Day1 --> Q2{"Working solo or<br/>with a team?"}
    Brown --> Q2
    Q2 -->|Solo developer| Solo["Individual Mode (default)<br/>Zero docs/team/ overhead"]
    Q2 -->|2+ developers| Team["Team Mode (v0.4.0)<br/>atool team init + boundaries + contracts"]
    Solo --> Day2["Day-2 Changes & Fixes<br/>/agentic-feature, /agentic-fix, /agentic-grill"]
    Team --> Day2
    Day2 --> GitOpt{"Want guarded branches,<br/>SemVer & CHANGELOG?"}
    GitOpt -->|Optional opt-in| Git["Optional Git Workflow<br/>atool git + /agentic-git"]
    GitOpt -->|Keep your own Git flow| Done["Verify & Ship<br/>/agentic-verify + atool verify"]
    Git --> Done
```

## Workflow Comparison Matrix {#comparison}

Use this table to compare every built-in workflow and jump directly to the guide you need:

| Workflow | Best For | Primary Commands / Skills | Required Config |
|---|---|---|---|
| **Day-1 6-Phase SDD** | Starting a new project from scratch with clear context, architecture, and roadmap | `atool init`, `/agentic-context`, `/agentic-grill`, `/agentic-db`, `/agentic-design`, `/agentic-roadmap`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify` | Default on every `atool init` |
| **Brownfield Migration** | Adopting `atool` on an existing repository that already has source code and legacy docs | `atool migrate --scan-only`, `atool migrate --from <doc>`, `/agentic-migrate` | None (auto-detects stack) |
| **Day-2 Features, Fixes & Batches** | Adding new features, fixing urgent bugs, or triaging multi-item requests after initial launch | `atool brief --json`, `/agentic-feature`, `/agentic-fix`, `/agentic-grill`, `/agentic-implement`, `/agentic-verify` | Default on every project |
| **Individual Mode** | Solo developers who build all features sequentially with minimal ceremony | `workflow.mode: individual` (default) | Zero extra files |
| **Team Mode (v0.4.0)** | Multi-developer teams needing feature isolation, contracts, boundary guards, and integration gates | `atool team init`, `atool team assign`, `atool team deps`, `atool team check`, `atool team board`, `atool team integrate`, `/agentic-team` | `workflow.mode: team` |
| **Optional Git Workflow** | Guarded branches (`gitflow` / `github-flow`), Conventional Commits, SemVer tags, and conflict-safe merges | `atool git status`, `atool git start`, `atool git commit`, `atool git merge`, `atool git release`, `/agentic-git` | `workflow.git.enabled: true` |

## The Golden Rule Across Every Workflow {#golden-rule}

No matter which path you choose, `agentic-tooling` enforces the same core safety loop:

1. **Context Before Code:** Capture requirements and resolve ambiguities (`## Open Questions & Ambiguities`) before writing application code.
2. **Explicit Human Approval:** Deterministic CLI commands (`atool approve`, `atool roadmap complete`, `atool team integrate`) refuse to proceed while open questions or unchecked verification items remain.
3. **Evidence-Backed Completion:** Nothing is marked `IMPLEMENTED` (or `INTEGRATION COMPLETED` in Team Mode) simply because an AI wrote files—automated checks (`atool verify`) and checked evidence (`verification.md` / `integration.md`) must pass first.

:::tip Mix and Match Safely
Every optional layer (`workflow.database.enabled`, `workflow.design.enabled`, `workflow.git.enabled`, and `workflow.mode: team`) can be turned on or off at any time without deleting your specs, docs, or code. See the [Configuration Reference](doc:configuration) for every toggle.
:::

## Recommended Reading Order {#next-steps}

- **Working alone?** Read [Individual Development Mode](doc:individual-development) next, then explore [Day-1 6-Phase SDD](doc:features/day1-sdd).
- **Working with teammates?** Jump into [Team Development Mode (v0.4.0)](doc:team-development) for the full 3-developer walkthrough and boundary governance model.
- **Onboarding an existing codebase?** Start with [Brownfield Project Migration](doc:features/brownfield-migration).
- **Already live and shipping updates?** Read [Day-2 Features, Fixes & Batches](doc:features/day2-features-fixes).
