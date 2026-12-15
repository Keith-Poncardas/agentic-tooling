---
title: Individual Mode (Solo Development)
description: Magaan at zero-overhead na Spec-Driven Development para sa mga solo developer—paano gumagana ang Individual Mode bilang default, sequential focus na may hotfix bypass, at paano mag-upgrade sa Team Mode kapag lumaki ang project.
keywords: [individual mode, solo developer, workflow.mode, sequential lock, hotfix bypass, allow-parallel, team upgrade]
---

## Ano ang Individual Mode? {#overview}

Ang **Individual Mode** (`workflow.mode: individual`) ang **default development mode** sa `agentic-tooling` (`atool` v0.4.0). Dinisenyo ito partikular para sa mga **solo developer** na mag-isang nagdidisenyo at nag-i-implement ng lahat ng features.

Kapag naka-Individual Mode ang project mo:
- **Zero team files ang ginagawa.** Walang `docs/team/` folder, walang developer roster, walang contract registry, at walang integration board na nakakadagdag ng kalat sa repository mo.
- **Walang team adapter rules na naka-compile.** Pinapanatili ng `atool sync` na malinis at direkta ang mga instruction ng AI coding agent mo para sa Spec-Driven Development (kasama lang ang Database, Design, o Git rules kung in-enable mo ang mga ito).
- **Simpleng 5-state roadmap lifecycle.** Malinis ang daloy ng specs mula `PLANNED` → `IN PROGRESS` → `IMPLEMENTED` (kasama ang `BLOCKED` at `SUPERSEDED` kapag kailangan)—walang dagdag na `PENDING INTEGRATION` step.

:::note Nananatiling 100% Magaan ang Individual Mode sa v0.4.0
Kahit na dinagdagan ng kumpletong multi-developer Team Mode ang v0.4.0, hindi kailangan ng solo developers na mag-configure ng kahit isang team setting. Awtomatikong pinipili ng `atool init -y` ang `workflow.mode: individual`.
:::

## Paano Magsimula sa Individual Mode {#setup}

### Bagong Project (Greenfield) {#setup-greenfield}

I-initialize lang nang normal ang repository—awtomatikong naka-select ang Individual Mode:

```terminal
# shell: PowerShell / Bash
# caption: Mag-initialize ng solo project sa Individual Mode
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
# caption: Mag-onboard ng existing solo project gamit ang brownfield migration
atool migrate --mode individual --from README.md -y
---output---
Initialized `.agentic/` for brownfield migration in C:/projects/legacy-app
• Development mode: individual
• Snapshotted into raw-requirements.md: README.md
```

### I-check ang Current Mode Kahit Kailan {#check-mode}

```terminal
# shell: PowerShell / Bash
# caption: I-verify na naka-Individual Mode ang project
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

## Araw-araw na Solo Workflow {#daily-workflow}

Sa Individual Mode, pinapanatiling nakatutok ang trabaho mo sa pamamagitan ng **sequential single-active-spec policy** bilang default:

```mermaid caption="Solo developer feature loop na may urgent hotfix bypass"
flowchart LR
    Next["1. atool roadmap next<br/>Piliin ang susunod na spec"] --> Spec["2. /agentic-spec<br/>Gumawa ng spec.md"]
    Spec --> Plan["3. /agentic-plan<br/>Gumawa ng plan.md + tasks.md"]
    Plan --> Impl["4. /agentic-implement<br/>Mag-code at mag-test"]
    Impl --> Verify["5. /agentic-verify<br/>Patakbuhin ang atool verify + sign off"]
    Verify --> Complete["6. atool roadmap complete<br/>Markahang IMPLEMENTED"]
    Complete --> Next
    Impl -. "May urgent bug!" .-> Fix["/agentic-fix -> FIX-NNN<br/>Ligtas na lumulusot sa sequential lock"]
    Fix -. "Verified at tapos na" .-> Impl
```

### Bakit Makakatulong ang Sequential Focus sa Solo Developers {#sequential-lock}

Kapag `false` ang `workflow.roadmap.allow_parallel_specs` (ang default), pipigilan ka ng `atool roadmap start P1-S2` kung `IN PROGRESS` pa ang `P1-S1`. Pinipigilan nito ang AI coding agent na paghaluin ang kalahating code ng dalawang magkaibang feature sa iisang working tree.

### Urgent Bug Fix Bypass (`FIX-*`) {#hotfix-bypass}

Sa totoong buhay, may lumalabas na production bug kahit nasa gitna ka ng bagong feature. Ang anumang spec na may `kind: fix` (ginawa gamit ang `/agentic-fix` o `atool roadmap add --kind fix --start`, tulad ng `FIX-001`, `FIX-002`) ay **awtomatikong nakakalusot sa sequential lock**! Puwede kang mag-diagnose, mag-fix, mag-verify, at mag-complete ng urgent bug nang hindi itinatapon ang kasalukuyan mong feature spec.

### Opsyonal na Parallel Solo Specs {#parallel-solo}

Kung sadya mong gustong buksan ang dalawang solo spec nang sabay (halimbawa, gumagamit ka ng hiwalay na Git worktrees), may dalawang opsyon ka:
- **Isang beses na override:** Magdagdag ng `--allow-parallel` sa command:
  ```bash
  atool roadmap start P1-S2 --allow-parallel
  ```
- **Project-wide setting:** I-update ang `.agentic/config.yaml`:
  ```bash
  atool config set workflow.roadmap.allow_parallel_specs true
  ```

## Pag-upgrade Mula Individual Mode Patungong Team Mode {#upgrade-to-team}

Lumalaki ang mga project! Kapag may sumali nang pangalawang developer sa solo repository mo makalipas ang ilang buwan, hindi mo kailangang mag-re-initialize o burahin ang existing specs mo.

Magpatakbo lang ng **isang non-destructive command**:

```terminal
# shell: PowerShell / Bash
# caption: I-upgrade ang existing solo project sa Team Mode nang hindi ginagalaw ang existing specs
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

At kung gusto mong bumalik pansamantala sa Individual Mode, pinapatay ng `atool team mode individual` ang Team Mode rules **nang hindi binubura** ang `docs/team/` files mo para puwede mo itong ibalik anumang oras.

:::tip Handa na para sa Multi-Developer Collaboration?
Basahin ang kumpletong gabay sa [Team Mode (v0.4.0)](doc:team-development) para makita kung paano gumagana ang architectural boundaries, shared contracts, boundary conflict guards, at 6-state integration gate sa aktwal na project.
:::
