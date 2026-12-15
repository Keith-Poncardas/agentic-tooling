# Architecture Overview — `agentic-tooling` (`atool`)

## High-Level Architecture

`agentic-tooling` follows an **agent-native scaffolding + deterministic Python helper CLI** architecture:

- **Zero LLM calls inside Python:** All reasoning, questioning, design, coding, and review happen inside the developer's AI coding agent(s).
- **Canonical Core + User Customizations:** Tool-managed assets live in `src/agentic_tooling/assets/core/` (installed into a target repo's `.agentic/core/` and SHA-256 tracked in `.agentic/manifest.json`), while user overrides live in `.agentic/custom/`.
- **Multi-Agent Compiler:** `adapters/` merges `core` + `custom` (custom wins on collision) and emits native agent files with Unix LF (`\n`) line endings and orphan pruning.

## Repository Module Map

```text
agentic-tooling/
├── pyproject.toml                       # Hatchling build (wheel packages src/agentic_tooling only)
├── install.ps1 / install.sh             # Plug-and-play one-line installers (PATH + profile aware)
├── context/project.md                   # Historical v0.1 specification (archived reference)
├── docs/
│   ├── *.md                             # End-user guides (installation, workflow, CLI, config, custom skills, troubleshooting)
│   ├── context/                         # Canonical SDD raw-requirements.md + project-context.md
│   ├── architecture/overview.md         # This document
│   ├── roadmap/                         # Canonical roadmap.yaml + auto-rendered ROADMAP.md
│   └── changes/                         # Day-2 BATCH-NNN intake briefs
├── src/agentic_tooling/
│   ├── __init__.py                      # Package version & exit code / marker constants
│   ├── cli.py                           # Root Typer app (`atool`) wiring all subcommands
│   ├── paths.py                         # `ProjectPaths` & upward `.agentic/config.yaml` discovery
│   ├── config.py                        # `.agentic/config.yaml` validation, dotted get/set, migrations, stack command detection
│   ├── manifest.py                      # SHA-256 tracking for `.agentic/core/` & safe `atool upgrade` diffing/pruning
│   ├── frontmatter.py                   # YAML frontmatter parsing, SHA-256 hashing, ambiguity gate, approval stamping, drift checks
│   ├── roadmap.py                       # `roadmap.yaml` schema/DAG validation (`origin: baseline` support), transitions, rollups, `ROADMAP.md` renderer
│   ├── brief.py                         # Zero-LLM `atool brief` context digest for Day-2 changes
│   ├── migrate.py                       # Zero-LLM brownfield scanner (stack/DB/UI/docs/AI configs) & idempotent legacy snapshotter
│   ├── memory.py                        # Structured Markdown CRUD for `.agentic/memory/`
│   ├── git_utils.py                     # Optional Git guard rails, preflight, branching & Conventional Commits
│   ├── git_release.py                   # SemVer analysis, manifest/changelog sync, conflict-safe merge, hotfix, release & deploy-prep
│   ├── team.py                          # Optional Individual vs Team Mode, roster CRUD & developer identity resolution
│   ├── team_boundaries.py               # Hybrid `docs/team/` boundary/contract/assignment schemas & deterministic overlap validator
│   ├── team_guards.py                   # Cross-feature dependency analysis, contract-first readiness & boundary conflict guards
│   ├── team_board.py                    # Centralized team coordination board (`BOARD.md`), developer views & integration gate
│   ├── adapters/                        # Multi-agent compilers (`generic`, `antigravity`, `claude`, `cursor`, `copilot`, `gemini`) + dynamic rules
│   ├── commands/                        # Typer command handlers (`init`, `migrate`, `sync`, `check`, `brief`, `config`, `git`, `team`, `roadmap`, `verify`, `memory`, `skill`)
│   └── assets/                          # Bundled `core/` (rules, agents, 14 skills, prompts, templates) & `starters/`
└── tests/                               # Isolated `tmp_path` pytest suite covering init, migrate, adapters, drift, roadmap, design, Day-2, and E2E
```

## Key Data & Control Flows

1. **Initialization / Migration (`atool init` / `atool migrate`):**
   - `migrate.scan_repository()` inspects manifests, dependencies, schema/UI signals, legacy docs, and legacy AI configs.
   - `init_cmd.scaffold_project_directories()` creates missing directories/starters non-destructively.
   - `manifest.install_core_assets()` writes bundled `.agentic/core/` assets and records SHA-256 hashes.
   - `adapters.sync_all_adapters()` compiles all enabled agent outputs and tracks owned files for orphan pruning.
2. **Gate & Drift Enforcement (`atool check` / `atool approve`):**
   - `frontmatter.check_project_state()` computes body/payload hashes and verifies prerequisite `status: approved` + `upstream_hashes`, returning exit code `0` (clean), `2` (warn/drift), or `1` (hard error).
   - `frontmatter.approve_artifact()` enforces zero unchecked `- [ ]` items under `## Open Questions & Ambiguities` for `spec`, `fix`, and `batch` approvals unless `--force` is passed.
3. **Verification Commands (This Repo):**
   - Lint: `uv run ruff check src tests` (or `uv run --no-sync ruff check src tests` on restricted Windows environments)
   - Tests: `uv run pytest` (or `.\.venv\Scripts\python.exe -m pytest -v`)
