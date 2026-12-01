"""Tests for `atool verify`, `atool memory`, `atool skill`, and `atool config`."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling.cli import app

runner = CliRunner()


def test_verify_executes_configured_checks_pass_and_fail(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["init", "ver-app", "--no-git", "--non-interactive"]).exit_code == 0
    root = tmp_path / "ver-app"
    monkeypatch.chdir(root)

    py = f'"{sys.executable}"'
    assert (
        runner.invoke(app, ["config", "set", "commands.test", f"{py} -c \"print('ok')\""]).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app, ["config", "set", "commands.lint", f"{py} -c \"print('clean')\""]
        ).exit_code
        == 0
    )

    pass_res = runner.invoke(app, ["verify", "P1-S1", "--json"])
    assert pass_res.exit_code == 0, pass_res.output
    payload = json.loads(pass_res.output)
    assert payload["status"] == "passed"
    statuses = {c["name"]: c["status"] for c in payload["checks"]}
    assert statuses == {
        "test": "passed",
        "lint": "passed",
        "typecheck": "skipped",
        "build": "skipped",
    }

    # Failing command returns exit code 1
    assert (
        runner.invoke(
            app, ["config", "set", "commands.lint", f'{py} -c "import sys; sys.exit(1)"']
        ).exit_code
        == 0
    )
    fail_res = runner.invoke(app, ["verify", "P1-S1", "--json"])
    assert fail_res.exit_code == 1
    assert json.loads(fail_res.output)["status"] == "failed"


def test_memory_adr_numbering_and_listing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["init", "mem-app", "--no-git", "--non-interactive"]).exit_code == 0
    monkeypatch.chdir(tmp_path / "mem-app")

    r1 = runner.invoke(
        app,
        [
            "memory",
            "add",
            "decisions",
            "--title",
            "Use PostgreSQL",
            "--body",
            "Need ACID transactions.",
            "--tags",
            "db,core",
            "--json",
        ],
    )
    assert r1.exit_code == 0, r1.output
    assert json.loads(r1.output)["entry"]["heading"] == "ADR-001: Use PostgreSQL"

    r2 = runner.invoke(
        app,
        [
            "memory",
            "add",
            "decisions",
            "--title",
            "Use Typer",
            "--body",
            "Clean Python CLI.",
            "--json",
        ],
    )
    assert r2.exit_code == 0
    assert json.loads(r2.output)["entry"]["heading"] == "ADR-002: Use Typer"

    r3 = runner.invoke(
        app,
        [
            "memory",
            "add",
            "lessons",
            "--title",
            "CRLF Hashing",
            "--body",
            "Normalize line endings.",
            "--json",
        ],
    )
    assert r3.exit_code == 0

    listed = json.loads(runner.invoke(app, ["memory", "list", "--json"]).output)
    assert len(listed["entries"]) == 3


def test_custom_skill_new_and_list(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app,
            ["init", "skill-app", "--agent", "antigravity,claude", "--no-git", "--non-interactive"],
        ).exit_code
        == 0
    )
    root = tmp_path / "skill-app"
    monkeypatch.chdir(root)

    res = runner.invoke(
        app,
        ["skill", "new", "team.release", "--description", "Prepare a versioned release", "--json"],
    )
    assert res.exit_code == 0, res.output
    assert (root / ".agentic" / "custom" / "skills" / "team.release" / "SKILL.md").is_file()
    # Antigravity & Claude adapters sanitize dots -> hyphens for Agent Skills compatibility
    assert (root / ".agents" / "skills" / "team-release" / "SKILL.md").is_file()
    assert (root / ".claude" / "skills" / "team-release" / "SKILL.md").is_file()

    listed = json.loads(runner.invoke(app, ["skill", "list", "--json"]).output)
    names = {s["name"]: s["layer"] for s in listed["skills"]}
    assert names["team.release"] == "custom"
    assert names["agentic-context"] == "core"
