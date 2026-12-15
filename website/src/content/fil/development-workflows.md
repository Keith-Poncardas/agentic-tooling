---
title: Buod ng mga Development Workflow
description: Piliin ang tamang agentic-tooling (atool v0.4.0) workflow para sa iyong project—Day-1 greenfield SDD, brownfield migration, Day-2 features at bug fixes, Optional Git Workflow, at Individual vs Team Mode.
keywords: [development workflows, workflow, greenfield, brownfield, day-2, individual mode, team mode, gabay, sdd]
---

## Pagpili ng Tamang Workflow {#overview}

Iba-iba ang simula ng bawat software project. Maaaring gumagawa ka ng bagong app mula sa bakanteng folder, nag-o-onboard ng existing codebase na ilang buwan mo nang ginagawa, nagdadagdag ng maliit na feature sa tumatakbong app, o nagko-coordinate ng isang 3-developer team.

Nagbibigay ang `agentic-tooling` (`atool` v0.4.0) ng modular na **deterministic workflows** para i-enable mo lang ang talagang kailangan ng project mo—walang mabigat na ceremony kapag simpleng project lang ang ginagawa mo.

```mermaid caption="Mapa ng pagpili ng workflow: hanapin ang tamang simula sa loob ng 30 segundo"
flowchart TD
    Start["Pagsisimula sa atool v0.4.0"] --> Q1{"May existing codebase<br/>at code na ba?"}
    Q1 -->|Wala - bagong project| Day1["Day-1 6-Phase SDD<br/>atool init -> /agentic-context"]
    Q1 -->|Oo - may code na| Brown["Brownfield Migration<br/>atool migrate -> /agentic-migrate"]
    Day1 --> Q2{"Mag-isa ka lang ba o<br/>may team?"}
    Brown --> Q2
    Q2 -->|Solo developer| Solo["Individual Mode (default)<br/>Walang docs/team/ overhead"]
    Q2 -->|2+ developers| Team["Team Mode (v0.4.0)<br/>atool team init + boundaries + contracts"]
    Solo --> Day2["Day-2 Changes & Fixes<br/>/agentic-feature, /agentic-fix, /agentic-grill"]
    Team --> Day2
    Day2 --> GitOpt{"Gusto ng guarded branches,<br/>SemVer at CHANGELOG?"}
    GitOpt -->|Opsyonal na opt-in| Git["Optional Git Workflow<br/>atool git + /agentic-git"]
    GitOpt -->|Sariling Git flow| Done["I-verify at I-ship<br/>/agentic-verify + atool verify"]
    Git --> Done
```

## Paghahambing ng mga Workflow {#comparison}

Gamitin ang table na ito para ihambing ang bawat built-in workflow at dumiretso sa gabay na kailangan mo:

| Workflow | Pinakamainam Para Sa | Pangunahing Commands / Skills | Kailangang Configuration |
|---|---|---|---|
| **Day-1 6-Phase SDD** | Pagsisimula ng bagong project mula sa wala na may malinaw na context, architecture, at roadmap | `atool init`, `/agentic-context`, `/agentic-grill`, `/agentic-db`, `/agentic-design`, `/agentic-roadmap`, `/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify` | Default sa bawat `atool init` |
| **Brownfield Migration** | Paggamit ng `atool` sa existing repository na may source code at lumang docs na | `atool migrate --scan-only`, `atool migrate --from <doc>`, `/agentic-migrate` | Wala (auto-detect ang stack) |
| **Day-2 Features, Fixes & Batches** | Pagdagdag ng bagong feature, pag-ayos ng urgent bug, o pag-triage ng maraming request pagkatapos ng launch | `atool brief --json`, `/agentic-feature`, `/agentic-fix`, `/agentic-grill`, `/agentic-implement`, `/agentic-verify` | Default sa bawat project |
| **Individual Mode** | Solo developers na gumagawa ng lahat ng features nang sunod-sunod at magaan | `workflow.mode: individual` (default) | Walang dagdag na files |
| **Team Mode (v0.4.0)** | Multi-developer teams na kailangan ng feature isolation, contracts, boundary guards, at integration gates | `atool team init`, `atool team assign`, `atool team deps`, `atool team check`, `atool team board`, `atool team integrate`, `/agentic-team` | `workflow.mode: team` |
| **Optional Git Workflow** | Guarded branches (`gitflow` / `github-flow`), Conventional Commits, SemVer tags, at conflict-safe merges | `atool git status`, `atool git start`, `atool git commit`, `atool git merge`, `atool git release`, `/agentic-git` | `workflow.git.enabled: true` |

## Ang Golden Rule sa Lahat ng Workflow {#golden-rule}

Kahit anong workflow ang piliin mo, parehong core safety loop ang ipinapatupad ng `agentic-tooling`:

1. **Context Bago Code:** I-capture muna ang requirements at linawin ang lahat ng kalabuan (`## Open Questions & Ambiguities`) bago magsulat ng application code.
2. **Malinaw na Human Approval:** Deterministikong hinaharang ng mga CLI command (`atool approve`, `atool roadmap complete`, `atool team integrate`) ang pag-usad hangga't may natitira pang open questions o hindi pa nache-check na verification items.
3. **Evidence-Backed Completion:** Walang minamarkahang `IMPLEMENTED` (o `INTEGRATION COMPLETED` sa Team Mode) dahil lang nagsulat ang AI ng code—kailangan munang pumasa sa automated checks (`atool verify`) at may ebidensya sa `verification.md` / `integration.md`.

:::tip Ligtas Mag-Combine at Mag-Toggle
Lahat ng opsyonal na layer (`workflow.database.enabled`, `workflow.design.enabled`, `workflow.git.enabled`, at `workflow.mode: team`) ay puwedeng i-on o i-off kahit kailan nang hindi nabubura ang specs, docs, o code mo. Tingnan ang [Configuration Reference](doc:configuration) para sa bawat setting.
:::

## Inirerekomendang Sunod na Babasahin {#next-steps}

- **Mag-isa ka bang nagde-develop?** Basahin ang [Individual Mode (Solo)](doc:individual-development) kasunod nito, tapos ang [Day-1 6-Phase SDD](doc:features/day1-sdd).
- **May kasamang ibang developers?** Dumiretso sa [Team Mode (v0.4.0)](doc:team-development) para sa kumpletong 3-developer walkthrough at boundary governance.
- **May existing codebase ka na?** Simulan sa [Brownfield Migration](doc:features/brownfield-migration).
- **Live na ang app at magdaragdag ng updates?** Basahin ang [Day-2 Features, Fixes at Batches](doc:features/day2-features-fixes).
