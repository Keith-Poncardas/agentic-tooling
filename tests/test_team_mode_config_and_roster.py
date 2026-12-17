"""Tests for FEAT-006: Individual vs Team Mode config, init/migrate flags, roster CRUD, and identity resolution."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.cli import app
from agentic_tooling.config import (
    ConfigError,
    load_config,
    migrate_config_file,
    validate_config,
)
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )


def test_workflow_mode_config_defaults_validation_int_coercion_and_migration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        ["init", "solo-app", "--agent", "antigravity", "--no-git", "--non-interactive", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    payload = json.loads(res.output)
    assert payload["workflow_mode"] == "individual"

    root = tmp_path / "solo-app"
    paths = ProjectPaths(root)
    # Zero-overhead Individual Mode guarantee: no docs/team/ directory created
    assert not paths.team_dir.exists()
    assert not paths.team_roster_file.exists()

    cfg = load_config(paths.config_file)
    assert cfg["workflow"]["mode"] == "individual"
    assert cfg["workflow"]["team"] == {
        "preset": "lite",
        "boundary_enforcement": "warn",
        "allow_parallel_across_owners": True,
        "max_active_per_developer": 1,
        "require_integration_gate": False,
        "auto_branch_per_feature": False,
        "require_architecture_map": False,
        "require_lead": True,
        "require_email": True,
        "lead_only_completion": False,
        "allow_dev_bug_draft": False,
    }

    # `atool config set` supports workflow.mode, boundary_enforcement, and integer coercion
    monkeypatch.chdir(root)
    res_set_int = runner.invoke(
        app,
        ["config", "set", "workflow.team.max_active_per_developer", "3", "--no-sync", "--json"],
    )
    assert res_set_int.exit_code == EXIT_OK, res_set_int.output
    assert json.loads(res_set_int.output)["value"] == 3

    res_set_enf = runner.invoke(
        app,
        ["config", "set", "workflow.team.boundary_enforcement", "strict", "--no-sync", "--json"],
    )
    assert res_set_enf.exit_code == EXIT_OK, res_set_enf.output
    assert json.loads(res_set_enf.output)["value"] == "strict"

    # Invalid config values fail cleanly with ConfigError / exit 1
    res_bad_mode = runner.invoke(
        app, ["config", "set", "workflow.mode", "enterprise", "--no-sync", "--json"]
    )
    assert res_bad_mode.exit_code == EXIT_ERROR
    res_bad_int = runner.invoke(
        app, ["config", "set", "workflow.team.max_active_per_developer", "0", "--no-sync", "--json"]
    )
    assert res_bad_int.exit_code == EXIT_ERROR
    res_bad_enf = runner.invoke(
        app, ["config", "set", "workflow.team.boundary_enforcement", "always", "--no-sync", "--json"]
    )
    assert res_bad_enf.exit_code == EXIT_ERROR

    with pytest.raises(ConfigError):
        validate_config({"workflow": {"team": {"max_active_per_developer": True}}})

    # Non-destructive migration adds workflow.mode & workflow.team.* without overwriting saved settings
    legacy_raw = {
        "project": {"name": "solo-app", "description": "kept"},
        "agents": {"enabled": ["antigravity"]},
        "workflow": {
            "database": {"enabled": False, "paradigm": "auto"},
            "design": {"enabled": False, "preferred_skill": "", "framework": "auto"},
        },
        "commands": {"test": "pytest"},
    }
    paths.config_file.write_text(yaml.safe_dump(legacy_raw, sort_keys=False), encoding="utf-8")
    migrated, added_keys = migrate_config_file(paths.config_file)
    assert "workflow.mode" in added_keys
    assert "workflow.team" in added_keys
    assert migrated["workflow"]["mode"] == "individual"
    assert migrated["project"]["description"] == "kept"
    assert migrated["workflow"]["database"]["enabled"] is False
    assert migrated["commands"]["test"] == "pytest"


def test_init_and_migrate_team_mode_flags_and_conflicts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    # Conflicting flags fail fast
    bad = runner.invoke(
        app,
        ["init", "bad-app", "--mode", "individual", "--team", "--no-git", "-y", "--json"],
    )
    assert bad.exit_code == EXIT_ERROR

    bad_mode = runner.invoke(
        app,
        ["init", "bad-mode", "--mode", "squad", "--no-git", "-y", "--json"],
    )
    assert bad_mode.exit_code == EXIT_ERROR

    # `atool init --team` enables Team Mode and scaffolds docs/team/roster.yaml
    res = runner.invoke(
        app,
        ["init", "team-app", "--team", "--agent", "antigravity", "--no-git", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    data = json.loads(res.output)
    assert data["workflow_mode"] == "team"

    team_root = tmp_path / "team-app"
    team_paths = ProjectPaths(team_root)
    assert team_paths.team_dir.is_dir()
    assert team_paths.team_contracts_dir.is_dir()
    assert team_paths.team_features_dir.is_dir()
    assert team_paths.team_roster_file.is_file()
    assert b"\r\n" not in team_paths.team_roster_file.read_bytes()

    # `atool migrate` in Individual Mode (default) creates zero docs/team/
    brownfield_solo = tmp_path / "brownfield-solo"
    brownfield_solo.mkdir()
    (brownfield_solo / "pyproject.toml").write_text("[project]\nname='bf-solo'\n", encoding="utf-8")
    monkeypatch.chdir(brownfield_solo)
    res_ms = runner.invoke(app, ["migrate", "--no-git", "-y", "--json"])
    assert res_ms.exit_code == EXIT_OK, res_ms.output
    ms_data = json.loads(res_ms.output)
    assert ms_data["workflow_mode"] == "individual"
    assert ms_data["config"]["workflow_mode"] == "individual"
    assert not ProjectPaths(brownfield_solo).team_dir.exists()

    # `atool migrate --mode team` scaffolds docs/team/ non-destructively
    brownfield_team = tmp_path / "brownfield-team"
    brownfield_team.mkdir()
    (brownfield_team / "pyproject.toml").write_text("[project]\nname='bf-team'\n", encoding="utf-8")
    monkeypatch.chdir(brownfield_team)
    bad_mig = runner.invoke(
        app, ["migrate", "--mode", "individual", "--team", "--no-git", "-y", "--json"]
    )
    assert bad_mig.exit_code == EXIT_ERROR

    res_mt = runner.invoke(app, ["migrate", "--mode", "team", "--no-git", "-y", "--json"])
    assert res_mt.exit_code == EXIT_OK, res_mt.output
    mt_data = json.loads(res_mt.output)
    assert mt_data["workflow_mode"] == "team"
    assert mt_data["config"]["workflow_mode"] == "team"
    assert ProjectPaths(brownfield_team).team_roster_file.is_file()


def test_team_init_mode_switching_and_roster_crud(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        ["init", "switch-app", "--agent", "antigravity", "--no-git", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / "switch-app"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # In Individual Mode, status reports individual and adding member before enabling fails cleanly
    st_ind = runner.invoke(app, ["team", "status", "--json"])
    assert st_ind.exit_code == EXIT_OK, st_ind.output
    st_data = json.loads(st_ind.output)
    assert st_data["workflow_mode"] == "individual"
    assert st_data["team_mode_enabled"] is False
    assert st_data["workspace"]["roster_exists"] is False

    add_blocked = runner.invoke(
        app, ["team", "member", "add", "dev-a", "--name", "Alice", "--json"]
    )
    assert add_blocked.exit_code == EXIT_ERROR

    # Initialize Git identity and run `atool team init` to seed initial lead
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.name", "Lead Engineer")
    _git(root, "config", "user.email", "lead@example.com")

    init_res = runner.invoke(app, ["team", "init", "--json"])
    assert init_res.exit_code == EXIT_OK, init_res.output
    init_data = json.loads(init_res.output)
    assert init_data["workflow_mode"] == "team"
    assert init_data["workspace"]["seeded_member"]["id"] == "lead"
    assert init_data["workspace"]["seeded_member"]["role"] == "lead"

    # Add members across roles & squads
    for args in (
        ["team", "member", "add", "dev-a", "--name", "Alice", "--role", "developer", "--email", "alice@example.com", "--team", "auth", "--json"],
        ["team", "member", "add", "dev-b", "--name", "Bob", "--role", "shared-owner", "--email", "bob@example.com", "--team", "platform", "--json"],
    ):
        r = runner.invoke(app, args)
        assert r.exit_code == EXIT_OK, r.output

    # Duplicate ID & invalid role rejected
    dup = runner.invoke(app, ["team", "member", "add", "dev-a", "--name", "Dup", "--json"])
    assert dup.exit_code == EXIT_ERROR
    bad_role = runner.invoke(
        app, ["team", "member", "add", "dev-c", "--name", "C", "--role", "admin", "--json"]
    )
    assert bad_role.exit_code == EXIT_ERROR

    # Filter list by role and squad
    lst_all = json.loads(runner.invoke(app, ["team", "member", "list", "--json"]).output)
    assert lst_all["count"] == 3
    lst_shared = json.loads(
        runner.invoke(app, ["team", "member", "list", "--role", "shared-owner", "--json"]).output
    )
    assert [m["id"] for m in lst_shared["members"]] == ["dev-b"]
    lst_auth = json.loads(
        runner.invoke(app, ["team", "member", "list", "--team", "auth", "--json"]).output
    )
    assert [m["id"] for m in lst_auth["members"]] == ["dev-a"]

    # Unix LF check on persisted roster.yaml
    assert b"\r\n" not in paths.team_roster_file.read_bytes()

    # Switch back to individual mode: config updates, docs/team/ preserved non-destructively
    to_ind = runner.invoke(app, ["team", "mode", "individual", "--json"])
    assert to_ind.exit_code == EXIT_OK, to_ind.output
    assert json.loads(to_ind.output)["workflow_mode"] == "individual"
    assert paths.team_roster_file.is_file()

    # Switch back to team mode: existing roster members remain intact
    to_team = runner.invoke(app, ["team", "mode", "team", "--json"])
    assert to_team.exit_code == EXIT_OK, to_team.output
    lst_after = json.loads(runner.invoke(app, ["team", "member", "list", "--json"]).output)
    assert lst_after["count"] == 3

    # Remove a member
    rem = runner.invoke(app, ["team", "member", "remove", "dev-b", "--json"])
    assert rem.exit_code == EXIT_OK, rem.output
    assert json.loads(rem.output)["removed"]["id"] == "dev-b"
    rem_missing = runner.invoke(app, ["team", "member", "remove", "dev-b", "--json"])
    assert rem_missing.exit_code == EXIT_ERROR


def test_developer_identity_resolution_priority_and_fallbacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        ["init", "id-app", "--team", "--agent", "antigravity", "--no-git", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / "id-app"
    monkeypatch.chdir(root)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)

    # Add two members
    assert (
        runner.invoke(
            app,
            ["team", "member", "add", "dev-a", "--name", "Alice", "--email", "alice@example.com", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            ["team", "member", "add", "dev-b", "--name", "Bob", "--email", "bob@example.com", "--json"],
        ).exit_code
        == EXIT_OK
    )

    # Non-Git dir with no --dev and no ATOOL_DEVELOPER -> unresolved (exit code 2)
    # Note: global git config on the host may have an unrelated email, which won't match alice/bob
    who_none = runner.invoke(app, ["team", "whoami", "--json"])
    assert who_none.exit_code == EXIT_WARN
    assert json.loads(who_none.output)["resolved"] is False
    assert json.loads(who_none.output)["source"] == "none"

    # Git email match (case-insensitive)
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.email", "ALICE@EXAMPLE.COM")
    who_git = runner.invoke(app, ["team", "whoami", "--json"])
    assert who_git.exit_code == EXIT_OK, who_git.output
    git_payload = json.loads(who_git.output)
    assert git_payload["resolved"] is True
    assert git_payload["source"] == "git-email"
    assert git_payload["member"]["id"] == "dev-a"

    # ATOOL_DEVELOPER overrides git email
    monkeypatch.setenv("ATOOL_DEVELOPER", "dev-b")
    who_env = runner.invoke(app, ["team", "whoami", "--json"])
    assert who_env.exit_code == EXIT_OK, who_env.output
    env_payload = json.loads(who_env.output)
    assert env_payload["source"] == "env"
    assert env_payload["member"]["id"] == "dev-b"

    # Explicit --dev overrides ATOOL_DEVELOPER
    who_flag = runner.invoke(app, ["team", "whoami", "--dev", "dev-a", "--json"])
    assert who_flag.exit_code == EXIT_OK, who_flag.output
    flag_payload = json.loads(who_flag.output)
    assert flag_payload["source"] == "flag"
    assert flag_payload["member"]["id"] == "dev-a"

    # Unknown explicit --dev or ATOOL_DEVELOPER fails with exit code 1
    who_bad_flag = runner.invoke(app, ["team", "whoami", "--dev", "ghost", "--json"])
    assert who_bad_flag.exit_code == EXIT_ERROR

    monkeypatch.setenv("ATOOL_DEVELOPER", "ghost")
    who_bad_env = runner.invoke(app, ["team", "whoami", "--json"])
    assert who_bad_env.exit_code == EXIT_ERROR

    # Duplicate email is strictly rejected upfront on `atool team member add` (FEAT-018)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    dup_email_res = runner.invoke(
        app,
        ["team", "member", "add", "dev-a2", "--name", "Alice Clone", "--email", "alice@example.com", "--json"],
    )
    assert dup_email_res.exit_code == EXIT_ERROR
    assert "already assigned" in dup_email_res.output
