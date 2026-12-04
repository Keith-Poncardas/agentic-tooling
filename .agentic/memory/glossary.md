# Domain Glossary

> Canonical terms used across `agentic-tooling` (`atool`) specs, CLI, and skills.

## SDD (Spec-Driven Development) (2026-12-04)
- **Tags:** `workflow`
- Structured development methodology progressing from captured context → grilled & approved project context → optional DB/UI architecture → dependency-ordered roadmap → per-spec execution & verification.

## Canonical Core vs. Custom Override (2026-12-04)
- **Tags:** `architecture`
- `.agentic/core/` holds tool-managed skills, rules, agents, prompts, and templates tracked by `.agentic/manifest.json`; `.agentic/custom/` holds user-owned additions/overrides that take precedence during `atool sync`.

## Managed Marker Block (2026-12-04)
- **Tags:** `brownfield`, `adapters`
- The `<!-- ATOOL:BEGIN --> ... <!-- ATOOL:END -->` region injected into shared root files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) so `atool sync` updates tool guidance in place without modifying surrounding team documentation.

## Hard Ambiguity Gate (2026-12-04)
- **Tags:** `day-2`, `gates`
- Deterministic CLI check in `atool approve spec|fix|batch` that refuses approval whenever any unchecked `- [ ]` item remains under `## Open Questions & Ambiguities` (unless explicitly overridden with `--force`).

## Baseline Spec (`origin: baseline`) (2026-12-04)
- **Tags:** `migration`, `roadmap`
- A `docs/roadmap/roadmap.yaml` specification entry representing an already-shipped capability discovered during brownfield migration (`status: IMPLEMENTED`, `origin: baseline`, backed by `evidence:` file/test paths rather than a retroactive `specs/*/verification.md`).
