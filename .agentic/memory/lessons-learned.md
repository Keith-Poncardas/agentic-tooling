# Lessons Learned

> Recorded gotchas and operational takeaways from developing and testing `agentic-tooling`.

## Standalone Antigravity IDE Reads `.agents/workflows/*.md` for `/` Autocomplete (2026-12-01)
- **Tags:** `antigravity`, `adapters`
- While Antigravity App and CLI turn `.agents/skills/<name>/SKILL.md` into slash commands automatically, Standalone Antigravity IDE populates its `/` autocomplete dropdown from `.agents/workflows/<name>.md` and prefers Unix LF line endings + single-line YAML `description:`. Always emit both and test for `\r\n` absence.

## Skill Frontmatter `phase:` Must Be Integer-Parseable (2026-12-04)
- **Tags:** `skills`, `adapters`
- `adapters/base.py` parses `phase:` in `SKILL.md` frontmatter as an integer (`int(...)`) for sorting compiled skills. Always assign a numeric phase (e.g., `phase: 1` for `/agentic-migrate`) rather than a string label.

## Windows Application Control (`os error 4551`) & PowerShell 5.1 Quirks (2026-12-01)
- **Tags:** `windows`, `testing`
- On Windows machines with Application Control enabled, `uv` spawning isolated build/trampoline subprocesses can fail with `os error 4551`; running `.\.venv\Scripts\python.exe -m pytest -v` and `uv run --no-sync ruff check src tests` bypasses trampoline issues reliably. Also avoid `&&` in Windows PowerShell 5.1 commands.

## Freshly Installed `atool` Not Found in Already-Open IDE Terminals (2026-12-01)
- **Tags:** `installation`, `windows`
- Running `uv tool update-shell` only updates future shells, not an already-open IDE terminal. `install.ps1` solves this by immediately prepending `%USERPROFILE%\.local\bin` to the current `$env:PATH` as well as persisting User `PATH` and PowerShell `$PROFILE`.

## FIX-001: Include end-to-end operating guides in README.md for major modules

- **Date:** 2026-12-04
- **Tags:** bugfix, docs

Root cause: Feature epics like GIT-WORKFLOW added deep documentation under docs/ while leaving only scattered one-liners in README.md. Fix pattern: Add a concise, self-contained Quick Start operating guide (setup, Mermaid flow, slash-command examples, CLI cheat sheet, and safety guard rails) directly in README.md and keep CLI flag bullets synchronized. Prevention: Whenever an epic introduces a new opt-in workflow or CLI group, require a README.md operating guide in the final spec's acceptance criteria.

## FIX-002: Keep README.md as a scannable executive hub with automated link tests

- **Date:** 2026-12-15
- **Tags:** bugfix, docs, readme

Root cause: appending full feature manuals inline across v0.1.0-v0.4.0 made README.md dense and generic while burying the bilingual docs website. Fix pattern: use centered SVG hero branding, badges, Quick Jump links, concise executive comparison tables, collapsible <details> cheat sheets, and a docs map linking to website/ and docs/. Prevention: tests/test_packaging_hygiene.py::test_readme_links_official_docs_website validates hero branding, docs hub anchors, and every relative file link in README.md.
