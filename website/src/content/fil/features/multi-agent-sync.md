---
title: Multi-Agent Adapter Sync
description: Kumpletong 9-part guide sa atool sync at atool upgrade—pag-compile ng .agentic/core/ at .agentic/custom/ sa Antigravity, Claude Code, Cursor, GitHub Copilot, Gemini CLI, at AGENTS.md na may managed marker blocks at ligtas na orphan pruning.
keywords: [multi-agent, adapters, atool sync, atool upgrade, antigravity, claude, cursor, copilot, gemini, AGENTS.md, marker blocks]
---

## 1. Ano ang Ginagawa Nito {#what-it-does}

Pinapayagan ka ng **Multi-Agent Adapter Sync** (`atool sync` at `atool upgrade`) na isulat nang **isang beses lang** ang skills, rules, at workflows sa `.agentic/` at deterministikong i-compile ito sa native folders at files ng **6 na AI coding agents**:

| Adapter Key | Native Files na Ginagawa ng `atool sync` |
|---|---|
| `generic` *(laging naka-on)* | `AGENTS.md` (managed `ATOOL:BEGIN/END` block) |
| `antigravity` | `.agents/skills/<name>/SKILL.md`, `.agents/workflows/<name>.md` (Unix LF), `.agents/rules/*.md` |
| `claude` | `CLAUDE.md` (managed block), `.claude/skills/<name>/SKILL.md`, `.claude/commands/<name>.md` |
| `cursor` | `.cursor/rules/*.mdc`, `.cursor/commands/<name>.md` |
| `copilot` | `.github/copilot-instructions.md` (managed block), `.github/prompts/<name>.prompt.md` |
| `gemini` | `GEMINI.md` (managed block), `.gemini/commands/<name>.toml` |

Awtomatiko rin nitong **isinisingit (dynamic rules)** ang opt-in rules (`design-preferences`, `git-workflow`, `team-workflow`) sa lahat ng enabled adapters kapag naka-on ang mga ito—at **awtomatikong nililinis (pruning)** ang mga lumang generated files kapag nag-disable ka ng adapter o toggle.

## 2. Bakit Ito Nilikha {#why-it-exists}

Iba-iba ang config format ng bawat AI coding IDE (`.mdc` sa Cursor, `.toml` sa Gemini CLI, `.prompt.md` sa Copilot, `.agents/workflows/*.md` sa Antigravity, `CLAUDE.md` sa Claude Code). Kapag Antigravity ang gamit ni Alice, Claude Code kay Bob, at Cursor kay Carol, mabilis maging magkakaiba at luma ang rules ng bawat isa.

Nagbibigay ang `atool sync` ng **iisa lang na source of truth** (`.agentic/core/` + `.agentic/custom/`), iniingatan ang sarili mong notes sa labas ng `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->` markers, at tinitiyak na parehong specifications at rules ang sinusunod ng lahat ng AI agent sa team.

## 3. Kailan Ito Gagamitin {#when-to-use}

- Pagkatapos baguhin ang `agents.enabled` o anumang workflow toggle (`workflow.mode`, `workflow.git.enabled`, `workflow.design.preferred_skill`) sa `.agentic/config.yaml`.
- Pagkatapos magdagdag o mag-edit ng custom skill o rule sa `.agentic/custom/`.
- Pagkatapos mag-update sa mas bagong bersyon ng `agentic-tooling` (`atool upgrade` o `atool sync --upgrade`) para ma-pull ang updated core skills at bagong config defaults.

## 4. Paano Gamitin Step by Step {#step-by-step}

1. **Piliin ang enabled agents** sa `.agentic/config.yaml` (o gamit ang CLI):
   ```bash
   atool config set agents.enabled '["antigravity", "claude", "cursor"]'
   ```
   *(Paalala: Awtomatikong nagpapatakbo ng `atool sync` ang `atool config set`!)*
2. **Mag-recompile nang mano-mano anumang oras:**
   ```bash
   atool sync
   ```
3. **I-upgrade ang `.agentic/core/` assets matapos i-update ang `atool`:**
   ```bash
   atool upgrade
   # Katumbas na shortcut:
   atool sync --upgrade
   ```
4. **Suriin ang resulta** gamit ang `--json` o ang Rich summary table.

## 5. Mga Kailangang Input {#required-inputs}

- Naka-initialize na `.agentic/config.yaml` na may listahan sa `agents.enabled`.
- Bundled core assets sa `.agentic/core/` at opsyonal na project overrides sa `.agentic/custom/`.

## 6. Inaasahang Output {#expected-outputs}

- Updated na native skills, rules, commands, at managed root entrypoint blocks (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) na may Unix LF line endings at strict Agent Skills kebab-case names (`^[a-z0-9]+(-[a-z0-9]+)*$`).
- Updated SHA-256 ownership manifest sa `.agentic/manifest.json`.
- Awtomatikong pagbura ng obsolete generated adapter files (`pruned_files`) nang hindi ginagalaw ang personal mong files.
- Ligtas na `.new` sidecar files kapag aksidenteng na-edit mo ang file sa `.agentic/core/` bago mag-`atool upgrade` (gamitin lang ang `--force` kung gusto mong i-overwrite ito).

## 7. Halimbawa ng Paggamit {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: I-compile ang core + custom assets sa lahat ng enabled AI adapters
atool sync
---output---
                               atool sync
┏━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Metric                ┃ Details                                         ┃
┡━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Adapters synced       │ generic, antigravity, claude                    │
│ Skills compiled       │ /agentic-context, /agentic-db, /agentic-design, │
│                       │ /agentic-feature, /agentic-fix, /agentic-git,   │
│                       │ /agentic-grill, /agentic-implement,             │
│                       │ /agentic-migrate, /agentic-plan,                │
│                       │ /agentic-roadmap, /agentic-spec, /agentic-team, │
│                       │ /agentic-verify                                 │
│ Custom overrides      │ None                                            │
│ Managed files written │ 35                                              │
└───────────────────────┴─────────────────────────────────────────────────┘
```

## 8. Mga Karaniwang Pagkakamali {#common-mistakes}

- **Direktang pag-edit sa generated files (hal., `.agents/rules/sdd-workflow.md`):** Mao-overwrite ito sa susunod na `atool sync`. Laging sa `.agentic/custom/` ilagay ang customizations.
- **Pagbura ng `<!-- ATOOL:BEGIN -->` o `<!-- ATOOL:END -->` sa `AGENTS.md` / `CLAUDE.md`:** Ang markers na ito ang nagpoprotekta sa sarili mong notes sa labas ng managed block.
- **Pag-edit nang direkta sa `.agentic/core/`:** Nagdudulot ito ng upgrade conflicts sa `atool upgrade`. Ilagay ang override na may parehong filename sa `.agentic/custom/` para laging panalo nang malinis ang custom mo.

## 9. Pag-aayos ng Problema (Troubleshooting) {#troubleshooting}

| Sintomas | Posibleng Sanhi | Solusyon |
|---|---|---|
| Nagpakita ang `atool sync` ng `Tip: Newer bundled core assets are available` | Na-upgrade ang `atool` CLI package kaya may mas bagong core skills kaysa sa nasa `.agentic/core/`. | Patakbuhin ang `atool upgrade` (o `atool sync --upgrade`) para ma-update ang `.agentic/core/` at config defaults. |
| Nag-report ang `atool upgrade` ng `conflicts` at gumawa ng `*.new` files | Mano-manong na-edit ang isang file sa `.agentic/core/`. | Ilipat ang custom edits mo sa `.agentic/custom/`, tapos patakbuhin ang `atool upgrade --force`. |
| Hindi lumalabas ang slash commands sa AI IDE pagkatapos ng `atool sync` | Wala sa `agents.enabled` ang IDE mo o kailangang i-reload ang IDE window. | I-check ang `.agentic/config.yaml` (`agents.enabled`), mag-`atool sync`, at i-reload ang IDE. |
