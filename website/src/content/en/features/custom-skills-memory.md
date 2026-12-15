---
title: Custom Skills & Project Memory
description: Complete 9-part guide to extending agentic-tooling with upgrade-safe custom skills/overrides (.agentic/custom/, atool skill new|import|list) and Git-tracked durable project memory (.agentic/memory/, atool memory add|list).
keywords: [custom skills, atool skill, project memory, atool memory, decisions, conventions, glossary, lessons-learned, .agentic/custom]
---

## 1. What It Does {#what-it-does}

**Custom Skills & Project Memory** let you tailor `agentic-tooling` to your exact team standards while staying 100% safe across future `atool upgrade` releases:

- **Custom Skills & Overrides (`atool skill new|import|list`):** Store brand-new project slash skills (e.g., `/myteam-release`, `/security-audit`) or safe overrides of built-in skills/rules inside **`.agentic/custom/`**. Whenever `atool sync` runs, `.agentic/custom/` wins over `.agentic/core/` and compiles cleanly to all 6 AI agents.
- **Git-Tracked Project Memory (`atool memory add|list`):** Record structured, dated, tagged durable knowledge in four append-only Markdown ledgers under **`.agentic/memory/`**:
  - `decisions.md` — Architectural Decision Records (ADRs)
  - `conventions.md` — Coding, naming, testing, and styling conventions
  - `glossary.md` — Domain terminology so AI agents never misuse business terms
  - `lessons-learned.md` — Root causes & prevention notes logged after bug fixes (`/agentic-verify` on `FIX-NNN`)

## 2. Why It Exists {#why-it-exists}

- **Why `.agentic/custom/`?** If you edit `.agentic/core/` directly, upgrading `atool` creates merge conflicts. Separating `core/` (tool-owned) from `custom/` (developer-owned) guarantees painless upgrades forever.
- **Why `.agentic/memory/`?** Chat histories vanish, and team members rotate. Putting ADRs, conventions, glossary terms, and bug-fix lessons inside Git means `atool brief --json` automatically feeds recent project wisdom to every AI coding agent session.

## 3. When to Use It {#when-to-use}

- **Create a custom skill (`atool skill new`)** when your team repeats a workflow (e.g., `/db-seed`, `/release-notes`, `/api-review`) or wants to customize a built-in skill's instructions without touching `.agentic/core/`.
- **Import an external skill (`atool skill import`)** when bringing in a community or company `SKILL.md` (including design skills with `--set-design`) along with its companion files (`references/`, `templates/`).
- **Record project memory (`atool memory add`)** whenever you make an architectural decision, adopt a new coding convention, define a domain term, or fix a subtle bug.

## 4. How to Use It Step by Step {#step-by-step}

### Managing Custom Skills {#skills-steps}

1. **Scaffold a new custom skill:**
   ```bash
   atool skill new myteam-review --description "Run team security and accessibility checklist before PRs"
   ```
2. **Edit `.agentic/custom/skills/myteam-review/SKILL.md`** with your exact instructions, then sync:
   ```bash
   atool sync
   ```
3. **Or import an existing skill folder/file:**
   ```bash
   atool skill import ./shared-skills/api-linter
   ```
4. **Inspect active skills and see which layer (`core` vs `custom`) provides each:**
   ```bash
   atool skill list
   ```

### Managing Project Memory {#memory-steps}

1. **Add an entry** to any of the four categories (`decisions`, `conventions`, `glossary`, `lessons-learned`):
   ```bash
   atool memory add decisions --title "ADR-001: Use PostgreSQL JSONB for Audit Payloads" --body "Provides flexible event schemas while keeping transactional integrity." --tags "database,architecture"
   ```
2. **List recorded memory entries** (all categories or filtered):
   ```bash
   atool memory list
   atool memory list lessons-learned
   ```

## 5. Required Inputs {#required-inputs}

- **For `atool skill new`:** Valid lowercase skill name (`^[a-z0-9][a-z0-9._-]*$`) and optional `--description` / `--force`.
- **For `atool skill import`:** Path to a local `.md` file or directory containing `SKILL.md`, plus optional `--name`, `--set-design`, `--force`.
- **For `atool memory add`:** Category (`decisions`, `conventions`, `glossary`, or `lessons-learned`), `--title`, `--body`, and optional comma-separated `--tags`.

## 6. Expected Outputs {#expected-outputs}

- **Custom skill:** `.agentic/custom/skills/<name>/SKILL.md` (plus any imported companion files) compiled immediately across all enabled AI adapters.
- **Memory entry:** Timestamped structured Markdown section appended cleanly to `.agentic/memory/<kind>.md` and surfaced automatically in `atool brief --json`.

## 7. Example Usage {#example-usage}

```terminal
# shell: PowerShell / Bash
# caption: Record a bug-fix lesson and inspect project memory
atool memory add lessons-learned --title "Normalize Windows CRLF in Frontmatter Tests" --body "Always write Markdown specs with newline='\n' so SHA-256 hashes match across Windows and Linux." --tags "windows,testing"
atool memory list lessons-learned
---output---
Recorded in lessons-learned: Normalize Windows CRLF in Frontmatter Tests
                        Project Memory
┏━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┓
┃ Category        ┃ Heading                                     ┃ Date       ┃ Tags            ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━┩
│ lessons-learned │ Normalize Windows CRLF in Frontmatter Tests │ 2026-12-15 │ windows, testing│
└─────────────────┴─────────────────────────────────────────────┴────────────┴─────────────────┘
```

## 8. Common Mistakes {#common-mistakes}

- **Using uppercase or spaces in custom skill names:** Skill names must match `^[a-z0-9][a-z0-9._-]*$` (and compile to strict kebab-case for Agent Skills compatibility).
- **Forgetting `atool sync` after manually editing `.agentic/custom/`:** CLI helpers (`atool skill new` / `import`) sync automatically, but if you edit `.agentic/custom/rules/` or `SKILL.md` directly in your editor, run `atool sync` afterwards.
- **Passing an unsupported memory category:** Only `decisions`, `conventions`, `glossary`, and `lessons-learned` are accepted.

## 9. Troubleshooting {#troubleshooting}

| Symptom | Cause | Fix |
|---|---|---|
| `atool skill new` fails with `Custom skill already exists` | A folder with that name already exists in `.agentic/custom/skills/`. | Edit the existing file directly, choose a new name, or pass `--force` to overwrite. |
| `atool skill import` fails with `must contain a 'SKILL.md' file` | You pointed to a directory that does not have `SKILL.md` at its root. | Point directly to the Markdown file or ensure `SKILL.md` exists inside the folder. |
| Memory entries don't appear in `atool brief` | Too many older entries exceeded the default `--memory-limit 10`. | Pass `atool brief --memory-limit 25` (up to `100`) to inspect more recent entries. |
