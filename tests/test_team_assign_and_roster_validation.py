"""Tests for FEAT-018: /agentic-assign-team skill, strict email/Lead roster validation, ID auto-derivation, and Lead gating."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.team import derive_member_id, normalize_member_email

runner = CliRunner()


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )


def test_derive_member_id_and_email_validation_helpers() -> None:
    assert derive_member_id(name="Keith Ralph Poncardas", email="poncardask03@gmail.com") == "poncardask03"
    assert derive_member_id(name="John Doe", email="johndoe@gmail.com") == "johndoe"
    assert derive_member_id(name="Jane Smith", email="") == "jane-smith"
    assert (
        derive_member_id(
            name="John Doe",
            email="johndoe@corp.dev",
            existing_ids=["johndoe", "johndoe-2"],
        )
        == "johndoe-3"
    )

    assert normalize_member_email("  dev@example.com ", required=True) == "dev@example.com"
    assert normalize_member_email("", required=False) == ""
    with pytest.raises(Exception, match="required"):
        normalize_member_email("", required=True)
    with pytest.raises(Exception, match="Invalid email"):
        normalize_member_email("not-an-email", required=True)


def test_strict_roster_validation_auto_id_update_and_lead_bootstrap_gating(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    res = runner.invoke(
        app,
        [
            "init",
            "assign-proj",
            "--team",
            "--agent",
            "antigravity,claude,cursor,copilot,gemini",
            "--no-git",
            "--no-db",
            "--no-design",
            "-y",
            "--json",
        ],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / "assign-proj"
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)

    # Empty roster fails validate-roster with missing Lead / empty_roster
    val_empty = runner.invoke(app, ["team", "validate-roster", "--json"])
    assert val_empty.exit_code == EXIT_ERROR
    val_empty_data = json.loads(val_empty.output)
    assert val_empty_data["ok"] is False
    assert any(e["code"] == "empty_roster" for e in val_empty_data["errors"])

    # Missing email and malformed email are rejected in Team Mode (`require_email: true`)
    no_email = runner.invoke(
        app,
        ["team", "member", "add", "--name", "Keith Ralph Poncardas", "--role", "lead", "--json"],
    )
    assert no_email.exit_code == EXIT_ERROR
    bad_email = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "Keith Ralph Poncardas",
            "--role",
            "lead",
            "--email",
            "bad-email",
            "--json",
        ],
    )
    assert bad_email.exit_code == EXIT_ERROR

    # Bootstrap exception (0 Leads exist): register initial Lead Developer with auto-derived ID & responsibilities
    add_lead = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "Keith Ralph Poncardas",
            "--role",
            "lead",
            "--email",
            "poncardask03@gmail.com",
            "--responsibilities",
            "Feature assignment, approvals, and architecture",
            "--json",
        ],
    )
    assert add_lead.exit_code == EXIT_OK, add_lead.output
    lead_data = json.loads(add_lead.output)["member"]
    assert lead_data["id"] == "poncardask03"
    assert lead_data["role"] == "lead"
    assert lead_data["email"] == "poncardask03@gmail.com"
    assert lead_data["responsibilities"] == "Feature assignment, approvals, and architecture"

    # Post-bootstrap gate: unresolved identity is blocked from mutating roster
    blocked_unres = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "John Doe",
            "--role",
            "developer",
            "--email",
            "johndoe@gmail.com",
            "--json",
        ],
    )
    assert blocked_unres.exit_code == EXIT_ERROR
    assert "Unauthorized roster mutation" in blocked_unres.output

    # Authenticate as Lead Developer via ATOOL_DEVELOPER -> adding Developer succeeds
    monkeypatch.setenv("ATOOL_DEVELOPER", "poncardask03")
    add_dev = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "John Doe",
            "--role",
            "developer",
            "--email",
            "johndoe@gmail.com",
            "--responsibilities",
            "Assigned backend feature implementation",
            "--json",
        ],
    )
    assert add_dev.exit_code == EXIT_OK, add_dev.output
    assert json.loads(add_dev.output)["member"]["id"] == "johndoe"

    # Duplicate email (case-insensitive) is rejected cleanly
    dup_email = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "Jane Doe",
            "--role",
            "developer",
            "--email",
            "JOHNDOE@gmail.com",
            "--json",
        ],
    )
    assert dup_email.exit_code == EXIT_ERROR
    assert "already assigned" in dup_email.output

    # Non-Lead Developer (`johndoe`) cannot add, update, or remove members
    monkeypatch.setenv("ATOOL_DEVELOPER", "johndoe")
    dev_add = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "Sneaky Dev",
            "--role",
            "lead",
            "--email",
            "sneaky@gmail.com",
            "--json",
        ],
    )
    assert dev_add.exit_code == EXIT_ERROR
    assert "Only a Lead Developer" in dev_add.output

    dev_update = runner.invoke(
        app, ["team", "member", "update", "johndoe", "--role", "lead", "--json"]
    )
    assert dev_update.exit_code == EXIT_ERROR
    assert "Only a Lead Developer" in dev_update.output

    dev_remove = runner.invoke(app, ["team", "member", "remove", "poncardask03", "--json"])
    assert dev_remove.exit_code == EXIT_ERROR
    assert "Only a Lead Developer" in dev_remove.output

    # Lead Developer can update member details, but cannot demote or remove the LAST Lead Developer
    monkeypatch.setenv("ATOOL_DEVELOPER", "poncardask03")
    upd_dev = runner.invoke(
        app,
        [
            "team",
            "member",
            "update",
            "johndoe",
            "--team",
            "payments",
            "--responsibilities",
            "Payments API & checkout UI",
            "--json",
        ],
    )
    assert upd_dev.exit_code == EXIT_OK, upd_dev.output
    assert json.loads(upd_dev.output)["member"]["team"] == "payments"
    assert json.loads(upd_dev.output)["member"]["responsibilities"] == "Payments API & checkout UI"

    demote_last_lead = runner.invoke(
        app, ["team", "member", "update", "poncardask03", "--role", "developer", "--json"]
    )
    assert demote_last_lead.exit_code == EXIT_ERROR
    assert "at least one Lead Developer" in demote_last_lead.output

    remove_last_lead = runner.invoke(app, ["team", "member", "remove", "poncardask03", "--json"])
    assert remove_last_lead.exit_code == EXIT_ERROR
    assert "last Lead Developer" in remove_last_lead.output

    # Clean roster passes `atool team validate-roster --json` with exit 0
    val_ok = runner.invoke(app, ["team", "validate-roster", "--json"])
    assert val_ok.exit_code == EXIT_OK, val_ok.output
    val_ok_data = json.loads(val_ok.output)
    assert val_ok_data["ok"] is True
    assert val_ok_data["leads"] == ["poncardask03"]
    assert val_ok_data["members_count"] == 2

    # Hand-edited duplicate display name emits warning (exit 2), while hand-edited missing lead emits error (exit 1)
    add_same_name = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "John Doe",
            "--role",
            "developer",
            "--email",
            "johndoe@other.dev",
            "--json",
        ],
    )
    assert add_same_name.exit_code == EXIT_OK, add_same_name.output
    # Collision disambiguation derived `johndoe-2`
    assert json.loads(add_same_name.output)["member"]["id"] == "johndoe-2"
    val_warn = runner.invoke(app, ["team", "validate-roster", "--json"])
    assert val_warn.exit_code == EXIT_WARN
    assert any(w["code"] == "duplicate_name" for w in json.loads(val_warn.output)["warnings"])

    # Corrupt roster (0 leads) caught by validate-roster
    raw_roster = yaml.safe_load(paths.team_roster_file.read_text(encoding="utf-8"))
    for entry in raw_roster["members"]:
        entry["role"] = "developer"
    paths.team_roster_file.write_text(yaml.safe_dump(raw_roster, sort_keys=False), encoding="utf-8", newline="\n")
    val_no_lead = runner.invoke(app, ["team", "validate-roster", "--json"])
    assert val_no_lead.exit_code == EXIT_ERROR
    assert any(e["code"] == "missing_lead" for e in json.loads(val_no_lead.output)["errors"])

    # Verify /agentic-assign-team compiled cleanly across all 6 adapters with Unix LF endings
    for compiled in (
        root / ".agents" / "skills" / "agentic-assign-team" / "SKILL.md",
        root / ".agents" / "workflows" / "agentic-assign-team.md",
        root / ".claude" / "skills" / "agentic-assign-team" / "SKILL.md",
        root / ".cursor" / "commands" / "agentic-assign-team.md",
        root / ".github" / "prompts" / "agentic-assign-team.prompt.md",
        root / ".gemini" / "commands" / "agentic-assign-team.toml",
    ):
        assert compiled.is_file(), f"Missing /agentic-assign-team adapter file: {compiled}"
        raw_bytes = compiled.read_bytes()
        assert b"\r\n" not in raw_bytes, f"CRLF detected in {compiled}"
        text = raw_bytes.decode("utf-8")
        assert "atool team validate-roster" in text
        assert "confirmation" in text.lower()


def test_post_bootstrap_lead_gate_accepts_git_config_user_email(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    res = runner.invoke(
        app,
        ["init", "git-lead", "--team", "--agent", "antigravity", "--no-db", "--no-design", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / "git-lead"
    monkeypatch.chdir(root)
    _git(root, "config", "user.name", "Keith Lead")
    _git(root, "config", "user.email", "keith@acme.dev")

    # Bootstrap Lead via CLI
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "--name",
                "Keith Lead",
                "--role",
                "lead",
                "--email",
                "keith@acme.dev",
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )

    # Without ATOOL_DEVELOPER, git config user.email matches Lead -> adding dev succeeds
    add_dev = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "John Dev",
            "--role",
            "developer",
            "--email",
            "john@acme.dev",
            "--json",
        ],
    )
    assert add_dev.exit_code == EXIT_OK, add_dev.output

    # Switch git user.email to John Dev -> roster mutation is blocked
    _git(root, "config", "user.email", "john@acme.dev")
    blocked = runner.invoke(
        app,
        ["team", "member", "update", "john", "--role", "lead", "--json"],
    )
    assert blocked.exit_code == EXIT_ERROR
    assert "Only a Lead Developer" in blocked.output
