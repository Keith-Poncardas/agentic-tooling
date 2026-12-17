# Architectural Decision Records (ADRs)

> Durable engineering decisions for `agentic-tooling` (`atool`), seeded during v0.3.0 brownfield migration.

## ADR-001: Zero-LLM Deterministic Python Helper CLI (2026-12-01)
- **Tags:** `architecture`, `cli`
- **Decision:** `atool` never invokes LLM APIs directly; all reasoning runs inside the developer's AI coding agent while Python handles scaffolding, SHA-256 hashing, drift checks, roadmap DAG validation, repo scanning, and adapter compilation deterministically.
- **Rationale:** Zero API key management, 100% cross-platform reliability without `.sh`/`.ps1` duplication, and fast offline testability.

## ADR-002: Layered `.agentic/core/` vs `.agentic/custom/` with SHA-256 Manifest (2026-12-01)
- **Tags:** `upgrades`, `adapters`
- **Decision:** Separate tool-managed core assets (`.agentic/core/`, tracked by SHA-256 hashes in `.agentic/manifest.json`) from user-owned overrides (`.agentic/custom/`) and wrap shared root files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) in `<!-- ATOOL:BEGIN/END -->` marker blocks.
- **Rationale:** Enables safe `atool upgrade` and brownfield adoption without silently clobbering developer edits or team instructions.

## ADR-003: Strict Kebab-Case Skills + Antigravity Dual Skill/Workflow Emission (2026-12-01)
- **Tags:** `adapters`, `antigravity`, `skills`
- **Decision:** Standardize all built-in skill names on lowercase kebab-case (`/agentic-*`), keep YAML `description:` unwrapped on a single line, enforce Unix LF (`\n`) across all compiled adapter files, and have `AntigravityAdapter` emit both `.agents/skills/<name>/SKILL.md` and `.agents/workflows/<name>.md`.
- **Rationale:** Standalone Antigravity IDE reads `.agents/workflows/*.md` for `/` slash-command autocomplete while Antigravity App/CLI read `.agents/skills/*/SKILL.md`; emitting both guarantees reliable discovery everywhere.

## ADR-004: Day-2 Sanitize-Grill-Gate & Hard Ambiguity Lock (2026-12-04)
- **Tags:** `workflow`, `day-2`
- **Decision:** Enforce a strict boundary where `/agentic-feature` and `/agentic-fix` only sanitize and draft (`status: draft`, zero coding), while `atool approve spec|fix|batch` deterministically rejects approval if any unchecked `- [ ]` item remains under `## Open Questions & Ambiguities`.
- **Rationale:** Prevents vague Day-2 prompts from bypassing architectural alignment and review discipline.

## ADR-005: Brownfield Code-First Reconciliation & Baseline Roadmap Specs (2026-12-04)
- **Tags:** `migration`, `brownfield`, `roadmap`
- **Decision:** Support optional `origin: baseline` and `evidence:` fields on `IMPLEMENTED` specs in `docs/roadmap/roadmap.yaml`, paired with non-destructive `atool migrate` scanning/snapshotting and `/agentic-migrate` code-first reconciliation.
- **Rationale:** Accurately captures already-shipped capabilities in brownfield repos without inventing fake retroactive `specs/*/verification.md` artifacts, while keeping full verification gates strict for all future specs.

## ADR-006: Opt-In Git Workflow & Release Management Architecture (BATCH-001)

- **Date:** 2026-12-04
- **Tags:** git, release, architecture

Opt-in via workflow.git.enabled (default false). Two-branch gitflow default (main + develop) with configurable github-flow; feature/fix/refactor/hotfix prefixes preserving custom feat/ configs; zero-LLM CLI with /agentic-git AI commit authoring; two-tier validation (fast lint/typecheck on commit, strict full verify on merge/release with no prod bypass); auto-synced SemVer manifests + annotated v-prefixed tags + default CHANGELOG.md; local --no-ff merge + guarded push + optional gh PR mode; explicit --deploy opt-in guard for deploy_dev/deploy_prod.

## ADR-007: Optional Multi-Developer & Team Development Mode Architecture (BATCH-002)

- **Date:** 2026-12-15
- **Tags:** team, architecture, boundaries, contracts

Opt-in via workflow.mode: individual | team (default individual) + workflow.team.* settings. Hybrid low-conflict docs/team/ storage (architecture-map.yaml, roster.yaml, contracts/<id>.md, isolated features/<spec-id>.yaml) aggregated into BOARD.md and ROADMAP.md. Extended Team Mode statuses (PENDING INTEGRATION, INTEGRATION COMPLETED) with contract-first parallel starts across distinct owners, configurable boundary_enforcement (default warn exit 2 on dev/check, strict exit 1 on integration/verify), explicit specs/<id>/integration.md gate, unified /agentic-team skill + conditional SDD skill hooks, and dynamic team-workflow adapter rule compiled only in team mode.

## ADR-008: Official Bilingual Documentation Website Architecture (BATCH-003)

- **Date:** 2026-12-15
- **Tags:** docs-site, frontend, i18n, vercel

Standalone React + Vite + TypeScript + Tailwind CSS v4 (npm) documentation SPA isolated under website/ (excluded from Python wheel/sdist). Per-locale Markdown content under website/src/content/en/ and website/src/content/fil/ with typed nav/search registry, locale-prefixed routes (/en/*, /fil/*) + localStorage persistence, Light/Dark theme (default Light) with custom SVG logo mark, themed Mermaid/SVG diagrams + styled terminal blocks, v0.4.0 Changelog badge + GitHub link, production-ready vercel.json with zero auto-deploy, and dedicated npm typecheck/build/test/parity verification alongside Python pytest/ruff.

## ADR-009: Team-Based Agentic Workflow, Role Governance & Collaborative Roadmap (BATCH-004)

- **Date:** 2026-12-17
- **Tags:** team, governance, rbac, roadmap, architecture

Backward-compatible evolution of v0.4.0 Team Mode with progressive workflow.team.preset profiles (lite default / standard / strict) and optional docs/team/guidelines.md compiled into dynamic team-workflow adapter rules. Roster enforces required format-validated unique emails, responsibilities, and >= 1 Lead Developer via interactive /agentic-assign-team (Lead-gated after bootstrap). Deterministic zero-LLM role-based authorization (team_auth.py) separates codebase access from feature authorization: fail-closed on unresolved identity for Team Mode mutations, --dev restricted to read-only views, mutations resolved strictly from git config user.email or ATOOL_DEVELOPER, zero --force bypass for non-Lead developers, balanced permissions (Lead owns config/roster/roadmap/feature creation/assignments/approvals; Developers restricted strictly to assigned specs with optional allow_dev_bug_draft and lead_only_completion). Collaborative roadmap planning fields (owner, priority, coordination/parallelizable, conflict_risks) live on roadmap.yaml specs synced with isolated docs/team/features/<spec-id>.yaml and render Lead vs per-Developer views in ROADMAP.md plus role-filtered actionable queues in atool roadmap next, my-work, and brief.
