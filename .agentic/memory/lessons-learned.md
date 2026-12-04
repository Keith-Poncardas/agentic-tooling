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
