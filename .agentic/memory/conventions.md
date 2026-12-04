# Project Conventions

> Coding, CLI, and artifact conventions enforced across `agentic-tooling`.

## Python & Code Style (2026-12-04)
- **Tags:** `python`, `lint`
- Target Python **3.11+** with `from __future__ import annotations` at the top of every module.
- Enforce `ruff` lint rules (`E`, `F`, `I`, `UP`, `B`, `SIM`; line length 100, `B008` and `E501` ignored). Use `datetime.UTC` instead of `timezone.utc`.
- Keep runtime dependencies minimal (`typer`, `rich`, `pyyaml` only); prefer Python stdlib (`tomllib`, `hashlib`, `json`, `pathlib`, `re`).

## CLI & Output Contract (2026-12-04)
- **Tags:** `cli`, `json`
- Every inspection/check/workflow command must support `--json` for deterministic AI-agent consumption alongside Rich terminal output.
- Exit codes: `0` = OK, `1` = hard error, `2` = soft gate or drift warning.
- Avoid key collisions when merging dataclass `.to_dict()` into JSON response envelopes (e.g., use `artifact_status` / `spec_status` rather than overwriting outer `"status": "ok"`).

## File Writing & Packaging (2026-12-04)
- **Tags:** `adapters`, `packaging`
- Always write generated Markdown, YAML, TOML, and adapter files with `encoding="utf-8", newline="\n"` (Unix LF) for cross-platform IDE compatibility.
- Keep `pyproject.toml` wheel target scoped strictly to `packages = ["src/agentic_tooling"]` so repo-level `.agentic/` dogfooding files never enter built wheels.
- Tests must always run inside isolated `tmp_path` directories (`monkeypatch.chdir(...)`) so they never touch or read the repository's own `.agentic/config.yaml`.
