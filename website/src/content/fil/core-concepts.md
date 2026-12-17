---
title: Mga Konsepto at Architecture
description: Unawain ang panloob na disenyo ng agentic-tooling (atool)—bawat source module, directory ownership boundary, SHA-256 drift detection, Hard Ambiguity Gate, multi-agent compiler, at mga generated artifact.
keywords: [core concepts, architecture, konsepto, .agentic, core, custom, manifest, frontmatter, drift, sha-256, adapters, exit codes, roadmap, memory]
---

## Pilosopiya ng Architecture {#architecture-philosophy}

Nakabatay ang `agentic-tooling` (`atool`) sa apat na malinaw na haligi:

1. **Deterministic Python CLI + AI Agent Skills:** Ang Python ang gumagawa ng lahat ng paulit-ulit at tiyak na checks (file scaffolding, YAML parsing, SHA-256 drift checks, dependency graphs, boundary enforcement, pagtakbo ng tests) nang **walang anumang LLM API calls**. Ang iyong AI coding agent naman ang gumagawa ng pag-iisip, pagtatanong, pagsusulat ng spec, at pag-code gamit ang compiled `/agentic-*` skills.
2. **Single Source of Truth (`.agentic/`):** Sa halip na manu-manong mag-edit ng 5 iba't ibang IDE config format, nakalagay ang lahat sa `.agentic/` at kino-compile palabas sa pamamagitan ng `atool sync`.
3. **Walang Tahimik na Overwrite:** Sinusubaybayan ang tool-owned files (`.agentic/core/`) gamit ang SHA-256 hashes sa `.agentic/manifest.json`, samantalang ang user-owned files (`.agentic/custom/`, `.agentic/config.yaml`, `.agentic/memory/`, `docs/`, `specs/`, at mga teksto sa labas ng `<!-- ATOOL:BEGIN/END -->` markers) ay hindi kailanman sinisira kapag nag-upgrade o nag-migrate.
4. **Malinaw na Human Approval Gates:** Walang umuusad nang tahimik—kailangan ng explicit na `atool approve` (nang 0 ang natitirang open questions) para sa mga pangunahing dokumento, at walang spec na nagiging `IMPLEMENTED` nang walang ebidensya ng verification at human sign-off.

```mermaid caption="Paano kino-compile ng .agentic/ ang multi-agent outputs at ipinapatupad ang SDD gates"
flowchart TD
  Core[".agentic/core/ (Tool-managed + SHA-256 manifest)"] --> Sync["atool sync (Panalo ang custom kapag magkapareho)"]
  Custom[".agentic/custom/ (User-owned overrides)"] --> Sync
  Cfg[".agentic/config.yaml (Modes, Agents, Commands)"] --> Sync
  Sync --> A1["Antigravity (.agents/skills + workflows + rules)"]
  Sync --> A2["Claude Code (CLAUDE.md + .claude/skills)"]
  Sync --> A3["Cursor (.cursor/rules + commands)"]
  Sync --> A4["GitHub Copilot (.github/copilot-instructions + prompts)"]
  Sync --> A5["Gemini CLI (GEMINI.md + .gemini/commands)"]
  Sync --> A6["Generic (AGENTS.md)"]
```

## Mapa ng mga Folder at Ownership {#directory-ownership}

Kapag pinatakbo mo ang `atool init` (o `atool migrate`) sa loob ng proyekto, hinahati ng `atool` ang mga file sa malinaw na ownership zones upang laging ligtas ang bawat upgrade:

| Folder / File | Sino ang May-ari? | Ginagalaw Ba ng `atool upgrade`? | Gamit Nito |
|---|---|---|---|
| `.agentic/core/` | Tool-managed | Oo (mga hindi binagong file lang) | Bundled rules (`01-sdd-workflow.md`, `02-artifact-hygiene.md`), 6 agent roles, 15 core skills, 2 prompts, at 16 Markdown/YAML templates. |
| `.agentic/manifest.json` | Tool-managed | Oo | Nagtatago ng SHA-256 hashes ng `.agentic/core/` files at ng listahan ng compiled adapter files upang malinis na mabura ang disabled agents. |
| `.agentic/custom/` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | Mga sarili mong custom skills, rules, agents, o prompts. Mas matimbang kaysa `.agentic/core/` kapag magkapareho ng pangalan. |
| `.agentic/config.yaml` | **Ikaw (User)** | Ligtas na pagdaragdag lang ng bagong default keys | Pangalan ng proyekto, enabled agents, `workflow.mode`, opsyonal na DB/Design/Git/Team settings, at `commands.*`. |
| `.agentic/memory/` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | Apat na Git-tracked Markdown files: `decisions.md`, `conventions.md`, `glossary.md`, at `lessons-learned.md`. |
| `.agentic/tools/mcp-template.json` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | Starter reference template para sa MCP server definitions. |
| `docs/context/` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | `raw-requirements.md` (hindi binuburang orihinal na snapshots) at `project-context.md` (pangunahing blueprint ng proyekto). |
| `docs/database/` at `docs/design/` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | Opsyonal na Phase 4a (`erd.md`, `architecture.md`) at Phase 4b (`design-system.md`, `tokens.json`, `references/`). |
| `docs/roadmap/` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | `roadmap.yaml` (single source of truth) at auto-rendered `ROADMAP.md`. |
| `docs/changes/` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | Day-2 multi-feature/epic intake briefs (`BATCH-NNN-*.md`). |
| `docs/team/` *(Team Mode lang)* | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | Ginagawa **lamang** kapag `workflow.mode: team`: `roster.yaml`, `guidelines.md`, opsyonal na `architecture-map.yaml`, `contracts/<id>.md`, hiwa-hiwalay na `features/<spec-id>.yaml`, at generated `BOARD.md`. |
| `specs/` | **Ikaw (User)** | **Hindi kailanman ino-overwrite** | Per-spec folders (`specs/<ID>-<slug>/{spec,plan,tasks,verification,integration}.md` at `specs/FIX-NNN-<slug>/{fix,verification}.md`). |
| `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | Shared | Managed block lamang | Pinapalitan lamang ng `atool sync` ang nasa loob ng `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->`; nananatiling buo ang iyong sariling sulat sa labas nito. |
| `.agents/`, `.claude/skills/`, `.cursor/`, `.github/prompts/`, `.gemini/commands/` | Compiled | Recompiled ng `atool sync` | Native agent files na galing sa `.agentic/core/` + `.agentic/custom/` na may Unix LF (`\n`) line endings. |

## YAML Frontmatter, Hashing at Drift Detection {#frontmatter-and-drift}

Bawat canonical Markdown artifact (`project-context.md`, `erd.md`, `architecture.md`, `design-system.md`, `BATCH-*.md`, `spec.md`, `fix.md`, at Team Mode `contracts/*.md`) ay nagsisimula sa maliit na YAML header na tinatawag na **frontmatter**:

```yaml title="Halimbawang YAML frontmatter sa specs/FEAT-001-.../spec.md"
---
artifact: spec
status: approved
version: 2
updated_at: '2026-12-15T12:00:00Z'
upstream_hashes:
  project_context: 125622bba3bd6160768eccf79fa7d3cf9455b714871cc1f88ccb4dc204aca478
---
```

Paano ito awtomatikong ginagamit ng `atool` (`src/agentic_tooling/frontmatter.py`):
- **SHA-256 Body Hashing:** Kapag nag-`atool approve <artifact>` ka, kino-compute ng `atool` ang hash ng nilalaman at itinatala ang kasalukuyang upstream hashes sa dokumento.
- **Smart Drift Detection:** Kapag nag-`atool check` ka, inihahambing nito ang nakatalang `upstream_hashes` ng aktibong dokumento sa kasalukuyang hash ng `project-context.md` (at `database`, `design`, `architecture-map`, at `contracts` kung aktibo). Sadyang nilalaktawan ang mga natapos nang `IMPLEMENTED` at `SUPERSEDED` specs upang hindi magbigay ng false alarm.
- **Hard Ambiguity Gate:** Sinusuri ng `atool approve spec|fix|batch|contract|architecture-map` ang seksyong `## Open Questions & Ambiguities`. Kung may **kahit isang** unchecked `- [ ]` item pa, **awtomatikong tinatanggihan** ang approval (exit code `2`) hangga't hindi nalilinaw sa `/agentic-grill` (maliban kung sadyang gumamit ng `--force`).

:::warning Huwag Tanggalin ang YAML Frontmatter
Kapag manu-mano kang nag-edit ng canonical Markdown file, laging panatilihing buo ang `--- ... ---` block sa pinakaitaas upang patuloy na masubaybayan ng `atool check` at `atool approve` ang status at upstream hashes.
:::

## Deterministic Exit Code Contract {#exit-codes}

Sumusunod ang bawat `atool` command sa tatlong malinaw na exit code upang agad maunawaan ng tao at ng AI agent ang resulta:

| Exit Code | Kahulugan | Karaniwang Hakbang |
|---:|---|---|
| **`0`** | **OK / Pumasa** | Lahat ay aprubado, valid, at walang drift—ligtas magpatuloy. |
| **`1`** | **Hard Error** | Walang `.agentic/config.yaml`, sirang YAML, circular roadmap dependency, bumagsak na test/lint check, o strict boundary violation. Ayusin muna bago magpatuloy. |
| **`2`** | **Soft Gate / Drift Warning** | Hindi pa aprubado ang prerequisite, may unchecked `- [ ]` open questions pa, may upstream SHA-256 drift, o may `warn`-mode Team boundary finding. Huminto at suriin muna kasama ng developer. |

## Mga Core Source Module sa Loob ng `src/agentic_tooling/` {#source-modules}

Para sa mga developer na gustong makita ang aktwal na Python codebase sa likod ng `atool` (tuwirang sinuri sa `src/agentic_tooling/`):

| Module | Responsibilidad |
|---|---|
| `cli.py` at `__init__.py` | Root Typer CLI app (`atool`), version (`0.4.0`), exit code constants, at pag-wire ng lahat ng subcommand. |
| `paths.py` | `ProjectPaths` resolver na kayang maghanap pataas ng `.agentic/config.yaml` mula sa kahit anong subfolder. |
| `config.py` | `.agentic/config.yaml` defaults, validation, dotted `get`/`set` type coercion, ligtas na upgrade migration, at auto-detection ng Python/Node/Go/Rust commands. |
| `manifest.py` | SHA-256 tracking ng `.agentic/core/` assets at ligtas na `atool upgrade` (nagsusulat ng `.new` file sa halip na sirain ang local edits). |
| `frontmatter.py` | YAML frontmatter read/write, SHA-256 payload hashing, Hard Ambiguity Gate, phase gate checks (`atool check`), at approval stamping (`atool approve`). |
| `roadmap.py` | `roadmap.yaml` schema at DAG cycle validation, collaborative Team Mode fields (`owner`, `priority`, `coordination`, `parallelizable`, `conflict_risks`), phase status rollups, sequential lock (may `FIX-*` hotfix bypass at Team Mode owner-isolated parallelism), role-filtered `get_team_next_work()`, `origin: baseline` support, at Team vs. Individual `ROADMAP.md` rendering. |
| `brief.py` | Zero-LLM `atool brief --json` context digest na nagbubuod ng canonical docs, roadmap counts, next IDs, active batches, memory entries, at Team Mode summary. |
| `migrate.py` | Zero-LLM brownfield scanner (nagde-detect ng languages, manifests, DB/ORM signals, UI frameworks, legacy docs, at legacy AI configs) at idempotent SHA-256 snapshotting sa `raw-requirements.md`. |
| `memory.py` | Structured Markdown CRUD para sa `.agentic/memory/{decisions,conventions,glossary,lessons-learned}.md`. |
| `git_utils.py` at `git_release.py` | Opsyonal na Git Workflow (`atool git`): preflight guard rails, local-only vs remote detection, `gitflow`/`github-flow` branching, Conventional Commit validation, SemVer bumps, manifest at `CHANGELOG.md` sync, ligtas na merges, hotfix back-merges, at opt-in deployment prep. |
| `team.py`, `team_auth.py`, `team_boundaries.py`, `team_guards.py`, `team_board.py` | Opsyonal na v0.6.0 Team Mode (`atool team`): progressive presets (`lite`/`standard`/`strict`), `guidelines.md`, roster CRUD at conflict validation, deterministic role-based feature authorization (`team_auth.py` na may fail-closed mutations at Lead authority), `docs/team/` boundary schemas, contract-first dependency unlocking, SHA-256 contract drift locks, boundary checks (`strict`/`warn`/`off`), `BOARD.md` generation, role-aware `my-work`, at `integration.md` gate. |
| `adapters/` | Multi-agent compilers (`generic`, `antigravity`, `claude`, `cursor`, `copilot`, `gemini`) + dynamic rule injection (`design-preferences`, `git-workflow`, `team-workflow`) at orphan file pruning. |
| `commands/` | 12 Typer command modules (`init`, `migrate`, `sync`, `check`, `brief`, `config`, `roadmap`, `verify`, `memory`, `skill`, `git`, `team`) + shared Rich/JSON helper `_output.py`. |
| `assets/` | Bundled `core/` assets (2 rules, 6 agent roles, 15 skills, 2 prompts, 16 templates) at `starters/` (initial memory, architecture, design references README, MCP template). |

## Mga Susunod na Babasahin {#next-steps}

Tingnan ang bawat setting sa `.agentic/config.yaml` sa [Reference ng Configuration](doc:configuration), o tumuloy sa [Buod ng mga Development Workflow](doc:development-workflows).
