# CLI & Skills Reference

## Exit Code Contract

| Exit Code | Meaning |
|---|---|
| `0` | Success (all checks passed, no drift or unapproved gates) |
| `1` | Hard error (missing project, invalid config/YAML, dependency cycle, failed verification check) |
| `2` | Soft gate / drift warning (`atool check` found an unapproved prerequisite or upstream SHA-256 hash drift) |

All inspection/check commands support `--json` for deterministic consumption by AI coding agents and CI pipelines.

---

## `atool` CLI Reference

### Initialization, Sync & Upgrade
- `atool init [dir] [--here] [--agent ...] [--no-db] [--no-design] [--design-skill <name>] [--branch-per-spec] [--no-git] [--non-interactive] [--force] [--json]`
- `atool sync [--json]`
- `atool upgrade [--force] [--json]`

### Status, Gates & Approvals
- `atool status [--json]`
- `atool check [--phase context|grill|db|design|roadmap|spec|plan|implement|verify] [--json]`
- `atool approve <project-context|database|design|roadmap|spec> [spec-id] [--json]`

### Configuration
- `atool config show [--json]`
- `atool config get <dotted.key> [--json]`
- `atool config set <dotted.key> <value> [--sync/--no-sync] [--json]`

### Roadmap Lifecycle
- `atool roadmap validate [--json]`
- `atool roadmap render [--json]`
- `atool roadmap next [--json]`
- `atool roadmap start <spec-id> [--allow-parallel] [--force] [--json]`
- `atool roadmap block <spec-id> --reason "<text>" [--json]`
- `atool roadmap supersede <spec-id> --by <new-spec-id> [--json]`
- `atool roadmap complete <spec-id> [--force] [--json]`

### Verification, Memory & Custom Skills
- `atool verify [spec-id] [--json]`
- `atool memory add <decisions|conventions|glossary|lessons-learned> --title "..." --body "..." [--tags "a,b"] [--json]`
- `atool memory list [category] [--json]`
- `atool skill new <name> [--description "..."] [--force] [--json]`
- `atool skill import <path> [--name <name>] [--set-design] [--force] [--json]`
- `atool skill list [--json]`

---

## Built-In `/agentic.*` Skills

| Skill | Phase | Role | Primary Output |
|---|---|---|---|
| `/agentic.context` | 2 | Requirements Analyst | `docs/context/raw-requirements.md`, `docs/context/project-context.md` |
| `/agentic.grill` | 3 | Requirements Analyst | Refined & approved `docs/context/project-context.md` |
| `/agentic.db` | 4a | Database Architect | `docs/database/erd.md`, `docs/database/architecture.md` (or `not-applicable`) |
| `/agentic.design` | 4b | Design Architect | `docs/design/design-system.md`, optional `tokens.json` (or `not-applicable`) |
| `/agentic.roadmap` | 5 | System Planner | `docs/roadmap/roadmap.yaml`, `docs/roadmap/ROADMAP.md` |
| `/agentic.spec` | 6a | System Planner | `specs/<id>-<slug>/spec.md` |
| `/agentic.plan` | 6b | System Planner | `specs/<id>-<slug>/plan.md`, `tasks.md` |
| `/agentic.implement` | 6c | Implementation Engineer | Application source code & tests |
| `/agentic.verify` | 6d | Verification Reviewer | `specs/<id>-<slug>/verification.md` + `IMPLEMENTED` stamp |
