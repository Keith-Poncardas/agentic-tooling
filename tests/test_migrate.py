"""Tests for brownfield migration (`atool migrate`), repo scanning, legacy snapshots, and baseline roadmaps."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.cli import app
from agentic_tooling.config import load_config
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.roadmap import RoadmapError, render_roadmap_markdown, validate_roadmap_data

runner = CliRunner()


def test_migrate_scan_only_detects_python_cli_without_mutating_disk(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "cli-tool"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        '[project]\nname = "cli-tool"\n[dependency-groups]\ndev = ["pytest", "ruff"]\n',
        encoding="utf-8",
    )
    (repo / "src" / "cli_tool").mkdir(parents=True)
    (repo / "src" / "cli_tool" / "main.py").write_text("print('ok')\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_main.py").write_text("def test_ok(): assert True\n", encoding="utf-8")
    (repo / "context").mkdir()
    (repo / "context" / "project.md").write_text("# Legacy Spec\n\nCLI details.\n", encoding="utf-8")
    (repo / "README.md").write_text("# CLI Tool\n", encoding="utf-8")

    monkeypatch.chdir(repo)
    res = runner.invoke(app, ["migrate", "--scan-only", "--json"])
    assert res.exit_code == EXIT_OK, res.output

    payload = json.loads(res.output)
    assert payload["mode"] == "scan-only"
    scan = payload["scan"]
    assert "Python" in scan["languages"]
    assert scan["recommendations"]["database_enabled"] is False
    assert scan["recommendations"]["design_enabled"] is False
    assert scan["detected_commands"]["test"] == "uv run pytest"
    assert scan["detected_commands"]["lint"] == "uv run ruff check src tests"
    assert scan["codebase"]["source_file_count"] == 1
    assert scan["codebase"]["test_file_count"] == 1

    doc_paths = {d["path"] for d in scan["legacy_docs"]}
    assert "context/project.md" in doc_paths
    assert "README.md" in doc_paths

    # Zero mutations on --scan-only
    assert not (repo / ".agentic").exists()
    assert not (repo / "AGENTS.md").exists()


def test_migrate_detects_fullstack_db_ui_and_preserves_legacy_ai_configs(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "web-app"
    repo.mkdir()
    (repo / "package.json").write_text(
        json.dumps(
            {
                "name": "web-app",
                "dependencies": {"next": "15.0.0", "react": "19.0.0", "prisma": "6.0.0"},
                "devDependencies": {"tailwindcss": "4.0.0"},
                "scripts": {"test": "vitest", "lint": "eslint .", "build": "next build"},
            }
        ),
        encoding="utf-8",
    )
    (repo / "tsconfig.json").write_text("{}\n", encoding="utf-8")
    (repo / "prisma").mkdir()
    (repo / "prisma" / "schema.prisma").write_text("datasource db { provider = \"postgresql\" }\n", encoding="utf-8")
    (repo / "app").mkdir()
    (repo / "app" / "page.tsx").write_text("export default function Page() { return <main/> }\n", encoding="utf-8")
    (repo / ".cursorrules").write_text("Always use strict TypeScript.\n", encoding="utf-8")
    (repo / "CLAUDE.md").write_text("# Team Claude Notes\n\nKeep this intact.\n", encoding="utf-8")
    (repo / "PRD.md").write_text("# Legacy PRD\n\nBuild an invoicing portal.\n", encoding="utf-8")

    monkeypatch.chdir(repo)
    res = runner.invoke(
        app,
        ["migrate", "--from", "PRD.md", "--no-git", "--non-interactive", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    payload = json.loads(res.output)
    assert payload["initialized_now"] is True
    assert payload["config"]["database_enabled"] is True
    assert payload["config"]["database_paradigm"] == "relational"
    assert payload["config"]["design_enabled"] is True
    assert "Next.js" in payload["config"]["design_framework"]
    assert set(payload["config"]["enabled_agents"]) == {"claude", "cursor"}
    assert payload["snapshot"]["snapshotted"] == ["PRD.md"]

    # Existing CLAUDE.md preserved with managed markers
    claude_text = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    assert "Keep this intact." in claude_text
    assert "<!-- ATOOL:BEGIN -->" in claude_text

    # Original PRD.md untouched and verbatim content snapshotted into raw-requirements.md
    assert (repo / "PRD.md").read_text(encoding="utf-8") == "# Legacy PRD\n\nBuild an invoicing portal.\n"
    raw_text = (repo / "docs" / "context" / "raw-requirements.md").read_text(encoding="utf-8")
    assert "Build an invoicing portal." in raw_text
    assert "Migrated Legacy Context" in raw_text

    # Legacy .cursorrules reported in scan inventory
    ai_paths = {c["path"] for c in payload["scan"]["legacy_ai_configs"]}
    assert ".cursorrules" in ai_paths
    assert "CLAUDE.md" in ai_paths

    # Re-running migrate on an already-initialized repo is non-destructive and deduplicates snapshot
    res2 = runner.invoke(
        app,
        ["migrate", "--from", "PRD.md", "--no-git", "--non-interactive", "--json"],
    )
    assert res2.exit_code == EXIT_OK, res2.output
    payload2 = json.loads(res2.output)
    assert payload2["initialized_now"] is False
    assert payload2["snapshot"]["snapshotted"] == []
    assert payload2["snapshot"]["skipped_duplicates"] == ["PRD.md"]

    cfg = load_config(ProjectPaths(repo).config_file)
    assert cfg["workflow"]["database"]["enabled"] is True


def test_migrate_rejects_conflicting_flags_and_missing_source_file(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res_conflict = runner.invoke(app, ["migrate", "--db", "--no-db", "--json"])
    assert res_conflict.exit_code == EXIT_ERROR

    res_missing = runner.invoke(
        app, ["migrate", "--from", "does-not-exist.md", "--no-git", "--non-interactive", "--json"]
    )
    assert res_missing.exit_code == EXIT_ERROR


def test_baseline_roadmap_validation_rendering_and_brief_support(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app,
            [
                "init",
                "brownfield-app",
                "--agent",
                "antigravity",
                "--no-db",
                "--no-design",
                "--no-git",
                "--non-interactive",
            ],
        ).exit_code
        == EXIT_OK
    )
    root = tmp_path / "brownfield-app"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    roadmap_data = {
        "metadata": {"artifact": "roadmap", "status": "draft", "version": 1},
        "phases": [
            {
                "id": "PHASE-1",
                "title": "Migrated Baseline",
                "milestone": "Existing shipped capabilities",
                "specs": [
                    {
                        "id": "B1-S1",
                        "slug": "core-cli",
                        "title": "Core CLI Foundation",
                        "objective": "Already shipped CLI entrypoint.",
                        "origin": "baseline",
                        "evidence": ["src/app/cli.py", "tests/test_cli.py"],
                        "depends_on": [],
                        "acceptance_criteria": ["CLI runs and passes tests"],
                        "status": "IMPLEMENTED",
                    }
                ],
            },
            {
                "id": "PHASE-2",
                "title": "Upcoming Enhancements",
                "milestone": "Next planned release",
                "specs": [
                    {
                        "id": "P2-S1",
                        "slug": "new-exporter",
                        "title": "JSON Exporter",
                        "objective": "Add structured JSON export.",
                        "depends_on": ["B1-S1"],
                        "acceptance_criteria": ["Supports --export json"],
                        "status": "PLANNED",
                    }
                ],
            },
        ],
    }

    assert set(validate_roadmap_data(roadmap_data)) == {"B1-S1", "P2-S1"}
    rendered = render_roadmap_markdown(roadmap_data)
    assert "`[IMPLEMENTED]` `[BASELINE]` B1-S1: Core CLI Foundation" in rendered
    assert "- **Evidence:** `src/app/cli.py`, `tests/test_cli.py`" in rendered

    paths.roadmap_yaml_file.write_text(
        yaml.safe_dump(roadmap_data, sort_keys=False), encoding="utf-8", newline="\n"
    )
    assert runner.invoke(app, ["roadmap", "validate"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "render"]).exit_code == EXIT_OK

    # Brief exposes origin: baseline and next_eligible respects baseline IMPLEMENTED dependency
    brief_res = runner.invoke(app, ["brief", "--json"])
    assert brief_res.exit_code == EXIT_OK, brief_res.output
    brief_data = json.loads(brief_res.output)
    assert brief_data["roadmap"]["implemented"][0]["origin"] == "baseline"
    assert brief_data["roadmap"]["next_eligible"]["id"] == "P2-S1"

    # Invalid origin fails validation
    bad_data = {
        "phases": [
            {
                "id": "PHASE-1",
                "title": "Bad",
                "specs": [
                    {
                        "id": "X-1",
                        "title": "Invalid origin",
                        "origin": "unknown",
                        "status": "PLANNED",
                    }
                ],
            }
        ]
    }
    try:
        validate_roadmap_data(bad_data)
    except RoadmapError as exc:
        assert "invalid origin" in str(exc)
    else:
        raise AssertionError("Expected RoadmapError for invalid spec origin")
