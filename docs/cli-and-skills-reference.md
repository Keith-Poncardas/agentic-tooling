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

### Initialization, Migration, Sync & Upgrade
- `atool init [dir] [--here] [--agent ...] [--no-db] [--no-design] [--design-skill <name>] [--branch-per-spec] [--git-workflow] [--no-git] [--non-interactive] [--force] [--json]`
- `atool migrate [--from <path> ...] [--scan-only] [--agent ...] [--no-db|--db] [--no-design|--design] [--design-skill <name>] [--git-workflow] [--no-git] [--non-interactive] [--json]`
- `atool sync [--upgrade] [--force] [--json]`
- `atool upgrade [--force] [--json]`

### Status, Context Brief, Gates & Approvals
- `atool status [--json]`
- `atool brief [--memory-limit N] [--json]`
- `atool check [--phase context|grill|db|design|roadmap|spec|plan|implement|verify|feature|fix] [--spec <id>] [--json]`
- `atool approve <project-context|database|design|roadmap|spec|fix|batch> [id] [--force] [--json]`

### Configuration
- `atool config show [--json]`
- `atool config get <dotted.key> [--json]`
- `atool config set <dotted.key> <value> [--sync/--no-sync] [--json]`

### Optional Git Workflow & Release Management
- `atool git status [--json]`
- `atool git preflight [--remote <name>] [--require-commits] [--require-clean] [--require-remote] [--forbid-prod] [--forbid-detached] [--json]`
- `atool git init-branches [--json]`
- `atool git start <feature|fix|refactor|hotfix> <name> [--base <branch>] [--json]`
- `atool git commit [-m "<msg>"] [--type ... --scope ... --description ...] [--breaking] [--auto] [--all/-a] [--no-verify] [--allow-prod] [--dry-run] [--json]`
- `atool git version [--bump auto|major|minor|patch] [--pre alpha|beta|rc] [--json]`
- `atool git merge [--source <branch>] [--target <branch>] [--confirm-prod] [--delete-branch] [--push] [--pr] [--json]`
- `atool git release [--bump auto|major|minor|patch] [--pre alpha|beta|rc] [--confirm-prod] [--no-changelog] [--push] [--deploy] [--dry-run] [--json]`
- `atool git push [--remote <name>] [--tags] [--json]`
- `atool git deploy-prep [--env dev|prod] [--deploy] [--confirm-prod] [--json]`

### Roadmap Lifecycle & Day-2 Changes
- `atool roadmap validate [--json]`
- `atool roadmap render [--json]`
- `atool roadmap next [--json]`
- `atool roadmap add --kind <feature|fix> --title "<text>" [--objective "..."] [--phase <id>] [--phase-title "<text>"] [--phase-milestone "<text>"] [--depends-on <id>] [--criteria "..."] [--start] [--allow-parallel] [--json]`
- `atool roadmap start <spec-id> [--allow-parallel] [--force] [--json]`
- `atool roadmap block <spec-id> --reason "<text>" [--json]`
- `atool roadmap supersede <spec-id> --by <new-spec-id> [--json]`
- `atool roadmap complete <spec-id> [--force] [--json]`
- `atool roadmap sync-hashes [--include-active-specs] [--json]`

### Verification, Memory & Custom Skills
- `atool verify [spec-id] [--json]`
- `atool memory add <decisions|conventions|glossary|lessons-learned> --title "..." --body "..." [--tags "a,b"] [--json]`
- `atool memory list [category] [--json]`
- `atool skill new <name> [--description "..."] [--force] [--json]`
- `atool skill import <path> [--name <name>] [--set-design] [--force] [--json]`
- `atool skill list [--json]`

---

## Built-In `/agentic-*` Skills

| Skill | Phase | Role | Primary Output |
|---|---|---|---|
| `/agentic-context` | 2 | Requirements Analyst | `docs/context/raw-requirements.md`, `docs/context/project-context.md` |
| `/agentic-grill` | 3 / Day-2 | Requirements Analyst | Refined & approved `project-context.md`, `FEAT-NNN`, `FIX-NNN`, or `BATCH-NNN` (+ queued roadmap items) |
| `/agentic-db` | 4a | Database Architect | `docs/database/erd.md`, `docs/database/architecture.md` (or `not-applicable`) |
| `/agentic-design` | 4b | Design Architect | `docs/design/design-system.md`, optional `tokens.json` (or `not-applicable`) |
| `/agentic-roadmap` | 5 | System Planner | `docs/roadmap/roadmap.yaml`, `docs/roadmap/ROADMAP.md` |
| `/agentic-spec` | 6a | System Planner | `specs/<id>-<slug>/spec.md` |
| `/agentic-plan` | 6b | System Planner | `specs/<id>-<slug>/plan.md`, `tasks.md` |
| `/agentic-implement` | 6c / Day-2 | Implementation Engineer | Application source code & tests (Full-SDD `tasks.md`, Fast-Track `spec.md`, or surgical `fix.md`) |
| `/agentic-verify` | 6d / Day-2 | Verification Reviewer | `specs/<id>-<slug>/verification.md` + `IMPLEMENTED` stamp (+ memory lesson for `FIX-*`) |
| `/agentic-migrate` | Brownfield | Analyst / Planner | Scans existing codebase (`atool migrate --json`), drafts aligned `project-context.md`, `architecture/overview.md`, memory, and baseline `roadmap.yaml` (`origin: baseline`) |
| `/agentic-feature` | 7 (Day-2 Intake) | Analyst / Planner | Sanitized `specs/FEAT-NNN-<slug>/spec.md` or `docs/changes/BATCH-NNN-<slug>.md` draft (zero coding) |
| `/agentic-fix` | 7 (Day-2 Intake) | Diagnostics / Analyst | Sanitized `specs/FIX-NNN-<slug>/fix.md` or `docs/changes/BATCH-NNN-<slug>.md` draft (zero coding) |
| `/agentic-git` | 7 (Optional Git) | Git & Release Manager | Guarded branching, AI-authored Conventional Commits, SemVer releases, conflict-safe merges & deploy prep via `atool git` |
