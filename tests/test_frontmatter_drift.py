"""Tests for YAML frontmatter, `atool approve`, `atool check` exit codes, and SHA-256 drift."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling import EXIT_OK, EXIT_WARN
from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def test_approval_gates_and_upstream_drift_detection(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app, ["init", "drift-app", "--no-design", "--no-git", "--non-interactive"]
        ).exit_code
        == 0
    )
    root = tmp_path / "drift-app"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # Before project-context exists, db phase check warns (exit 2)
    res = runner.invoke(app, ["check", "--phase", "db", "--json"])
    assert res.exit_code == EXIT_WARN
    assert json.loads(res.output)["findings"][0]["code"] == "missing_prerequisite"

    # Write draft project-context.md -> still unapproved (exit 2)
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Context v1\n",
        encoding="utf-8",
    )
    res2 = runner.invoke(app, ["check", "--phase", "db", "--json"])
    assert res2.exit_code == EXIT_WARN
    assert json.loads(res2.output)["findings"][0]["code"] == "unapproved_prerequisite"

    # Approve project-context -> db phase check now passes (exit 0)
    app_res = runner.invoke(app, ["approve", "project-context", "--json"])
    assert app_res.exit_code == EXIT_OK
    assert json.loads(app_res.output)["status"] == "ok"

    res3 = runner.invoke(app, ["check", "--phase", "db", "--json"])
    assert res3.exit_code == EXIT_OK

    # Create & approve database docs (records upstream project_context SHA-256)
    paths.database_architecture_file.write_text(
        "---\nartifact: database-architecture\nstatus: draft\nversion: 1\n---\n\n# DB Design\n",
        encoding="utf-8",
    )
    paths.database_erd_file.write_text(
        "---\nartifact: database-erd\nstatus: draft\nversion: 1\n---\n\n```mermaid\nerDiagram\n```\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "database"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["check", "--phase", "roadmap"]).exit_code == EXIT_OK

    # Mutate project-context.md body -> triggers upstream_drift warning on database (exit 2)
    text = paths.project_context_file.read_text(encoding="utf-8")
    paths.project_context_file.write_text(text + "\nAdded new billing entity.\n", encoding="utf-8")

    drift_res = runner.invoke(app, ["check", "--phase", "roadmap", "--json"])
    assert drift_res.exit_code == EXIT_WARN
    codes = [f["code"] for f in json.loads(drift_res.output)["findings"]]
    assert "upstream_drift" in codes


def test_database_disabled_skips_phase_4_cleanly(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app, ["init", "cli-tool", "--no-db", "--no-design", "--no-git", "--non-interactive"]
        ).exit_code
        == 0
    )
    root = tmp_path / "cli-tool"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Stateless CLI\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "project-context"]).exit_code == EXIT_OK

    # Roadmap phase check passes immediately even without docs/database/*
    res = runner.invoke(app, ["check", "--phase", "roadmap", "--json"])
    assert res.exit_code == EXIT_OK, res.output
    payload = json.loads(res.output)
    assert payload["artifacts"]["database"]["status"] == "not-applicable"
