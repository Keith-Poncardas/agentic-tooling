"""Tests for FEAT-017: Team workflow presets, governance policy config, guidelines.md, and dynamic enforcement rules."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.cli import app
from agentic_tooling.config import (
    TEAM_PRESET_PROFILES,
    ConfigError,
    apply_team_preset,
    default_config,
    load_config,
    migrate_config_file,
    validate_config,
)
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def test_team_preset_profiles_overrides_and_v04_migration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Fresh default_config defaults to `lite` preset
    fresh = default_config("demo")
    assert fresh["workflow"]["team"]["preset"] == "lite"
    assert fresh["workflow"]["team"]["require_integration_gate"] is False
    assert fresh["workflow"]["team"]["require_architecture_map"] is False
    assert fresh["workflow"]["team"]["auto_branch_per_feature"] is False
    assert fresh["workflow"]["team"]["require_lead"] is True
    assert fresh["workflow"]["team"]["require_email"] is True
    assert fresh["workflow"]["team"]["lead_only_completion"] is False
    assert fresh["workflow"]["team"]["allow_dev_bug_draft"] is False

    # `strict` preset sets strict boundaries and lead_only_completion=True
    strict_cfg = apply_team_preset(fresh, "strict")
    assert strict_cfg["workflow"]["team"]["preset"] == "strict"
    assert strict_cfg["workflow"]["team"]["boundary_enforcement"] == "strict"
    assert strict_cfg["workflow"]["team"]["require_integration_gate"] is True
    assert strict_cfg["workflow"]["team"]["require_architecture_map"] is True
    assert strict_cfg["workflow"]["team"]["lead_only_completion"] is True

    # Per-key overrides sit cleanly on top of the selected preset
    custom = validate_config(
        {
            "workflow": {
                "mode": "team",
                "team": {
                    "preset": "lite",
                    "boundary_enforcement": "strict",
                    "allow_dev_bug_draft": True,
                },
            }
        }
    )
    assert custom["workflow"]["team"]["preset"] == "lite"
    assert custom["workflow"]["team"]["boundary_enforcement"] == "strict"
    assert custom["workflow"]["team"]["allow_dev_bug_draft"] is True
    assert custom["workflow"]["team"]["require_integration_gate"] is False
    assert custom["workflow"]["team"]["require_architecture_map"] is False

    # Invalid preset raises ConfigError
    with pytest.raises(ConfigError):
        validate_config({"workflow": {"team": {"preset": "enterprise"}}})
    with pytest.raises(ConfigError):
        apply_team_preset(fresh, "enterprise")

    # Non-destructive migration of a v0.4.0 Team Mode config preserves `standard` behavior
    cfg_path = tmp_path / ".agentic" / "config.yaml"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    v04_raw = {
        "project": {"name": "legacy-team", "description": "v0.4 repo"},
        "agents": {"enabled": ["antigravity"]},
        "workflow": {
            "mode": "team",
            "database": {"enabled": False, "paradigm": "auto"},
            "design": {"enabled": False, "preferred_skill": "", "framework": "auto"},
            "team": {
                "boundary_enforcement": "warn",
                "allow_parallel_across_owners": True,
                "max_active_per_developer": 2,
                "require_integration_gate": True,
                "auto_branch_per_feature": True,
            },
        },
        "commands": {"test": "pytest"},
    }
    cfg_path.write_text(yaml.safe_dump(v04_raw, sort_keys=False), encoding="utf-8", newline="\n")
    migrated, added_keys = migrate_config_file(cfg_path)
    assert migrated["workflow"]["team"]["preset"] == "standard"
    assert migrated["workflow"]["team"]["require_integration_gate"] is True
    assert migrated["workflow"]["team"]["require_architecture_map"] is True
    assert migrated["workflow"]["team"]["max_active_per_developer"] == 2
    assert migrated["workflow"]["team"]["require_lead"] is True
    assert "workflow.team.preset" in added_keys
    assert "workflow.team.require_architecture_map" in added_keys
    assert "workflow.team.lead_only_completion" in added_keys
    assert "workflow.team.allow_dev_bug_draft" in added_keys


def test_init_migrate_and_team_preset_cli_scaffolding_and_lite_check_cleanliness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    # Invalid --team-preset rejected cleanly on init
    bad_init = runner.invoke(
        app,
        ["init", "bad-preset", "--team", "--team-preset", "mega", "--no-git", "-y", "--json"],
    )
    assert bad_init.exit_code == EXIT_ERROR

    # `atool init --team` defaults to `lite`: creates guidelines.md, skips empty architecture-map.yaml
    res = runner.invoke(
        app,
        [
            "init",
            "lite-team",
            "--team",
            "--agent",
            "antigravity,claude",
            "--no-git",
            "--no-db",
            "--no-design",
            "-y",
            "--json",
        ],
    )
    assert res.exit_code == EXIT_OK, res.output
    data = json.loads(res.output)
    assert data["workflow_mode"] == "team"
    assert data["team_preset"] == "lite"

    root = tmp_path / "lite-team"
    paths = ProjectPaths(root)
    assert paths.team_roster_file.is_file()
    assert paths.team_guidelines_file.is_file()
    assert b"\r\n" not in paths.team_guidelines_file.read_bytes()
    assert not paths.team_architecture_map_file.exists()

    # Customize guidelines.md and verify preset switch preserves it non-destructively
    custom_note = "# Team Collaboration Guidelines\n\n- Always request Lead review before modifying API contracts.\n"
    paths.team_guidelines_file.write_text(custom_note, encoding="utf-8", newline="\n")

    monkeypatch.chdir(root)
    status_res = runner.invoke(app, ["team", "status", "--json"])
    assert status_res.exit_code == EXIT_OK, status_res.output
    status_data = json.loads(status_res.output)
    assert status_data["preset"] == "lite"
    assert status_data["workspace"]["guidelines_exists"] is True
    assert status_data["workspace"]["architecture_map_exists"] is False

    # `atool brief --json` includes docs/team/guidelines.md in recommended_read_order
    brief_res = runner.invoke(app, ["brief", "--json"])
    assert brief_res.exit_code == EXIT_OK, brief_res.output
    assert "docs/team/guidelines.md" in json.loads(brief_res.output)["recommended_read_order"]

    # Switching to `strict` via `atool team preset strict` scaffolds architecture-map.yaml and keeps guidelines.md intact
    preset_res = runner.invoke(app, ["team", "preset", "strict", "--json"])
    assert preset_res.exit_code == EXIT_OK, preset_res.output
    preset_data = json.loads(preset_res.output)
    assert preset_data["previous_preset"] == "lite"
    assert preset_data["preset"] == "strict"
    assert preset_data["team_config"] == {"preset": "strict", **TEAM_PRESET_PROFILES["strict"]}
    assert paths.team_architecture_map_file.is_file()
    assert paths.team_guidelines_file.read_text(encoding="utf-8") == custom_note

    # Register a Lead Developer before approving project-context under fail-closed Team Mode
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "lead",
                "--name",
                "Lead Dev",
                "--role",
                "lead",
                "--email",
                "lead@example.com",
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )
    monkeypatch.setenv("ATOOL_DEVELOPER", "lead")

    # Switching back to `lite` via `atool config set workflow.team.preset lite` resets preset cleanly
    # and `atool check` emits zero false-positive `architecture-map` approval warnings in `lite`
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Context\n\nLite app.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["approve", "project-context", "--json"]).exit_code == EXIT_OK
    set_res = runner.invoke(
        app, ["config", "set", "workflow.team.preset", "lite", "--json"]
    )
    assert set_res.exit_code == EXIT_OK, set_res.output
    cfg_after = load_config(paths.config_file)
    assert cfg_after["workflow"]["team"]["preset"] == "lite"
    assert cfg_after["workflow"]["team"]["require_architecture_map"] is False
    assert cfg_after["workflow"]["team"]["lead_only_completion"] is False

    check_res = runner.invoke(app, ["check", "--json"])
    assert check_res.exit_code == EXIT_OK, check_res.output
    check_data = json.loads(check_res.output)
    assert all(f["artifact"] != "architecture-map" for f in check_data["findings"])

    # `atool migrate --team --team-preset standard` sets preset and scaffolds architecture-map.yaml
    brownfield = tmp_path / "brownfield-app"
    brownfield.mkdir()
    monkeypatch.chdir(brownfield)
    mig_res = runner.invoke(
        app,
        ["migrate", "--team", "--team-preset", "standard", "--no-git", "-y", "--json"],
    )
    assert mig_res.exit_code == EXIT_OK, mig_res.output
    mig_data = json.loads(mig_res.output)
    assert mig_data["workflow_mode"] == "team"
    assert mig_data["team_preset"] == "standard"
    bf_paths = ProjectPaths(brownfield)
    assert bf_paths.team_architecture_map_file.is_file()
    assert bf_paths.team_guidelines_file.is_file()


def test_dynamic_team_workflow_rule_compiles_governance_and_guidelines_across_all_6_adapters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "gov-all",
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
    root = tmp_path / "gov-all"
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)

    # Individual Mode: zero team-workflow rules
    assert not (root / ".agents" / "rules" / "team-workflow.md").exists()
    assert not (root / ".cursor" / "rules" / "team-workflow.mdc").exists()

    # Enable Team Mode with `lite` preset and write custom collaboration guidelines
    init_team = runner.invoke(app, ["team", "init", "--preset", "lite", "--no-seed-git", "--json"])
    assert init_team.exit_code == EXIT_OK, init_team.output
    assert json.loads(init_team.output)["preset"] == "lite"

    paths.team_guidelines_file.write_text(
        "# Team Collaboration Guidelines\n\n- Custom Rule: Ping Lead before adding external packages.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["sync", "--json"]).exit_code == EXIT_OK

    adapter_targets = (
        root / ".agents" / "rules" / "team-workflow.md",
        root / ".cursor" / "rules" / "team-workflow.mdc",
        root / "AGENTS.md",
        root / "CLAUDE.md",
        root / "GEMINI.md",
        root / ".github" / "copilot-instructions.md",
    )
    for target in adapter_targets:
        assert target.is_file(), f"Missing adapter file: {target}"
        raw = target.read_bytes()
        assert b"\r\n" not in raw, f"CRLF detected in {target}"
        text = raw.decode("utf-8")
        assert "preset: `lite`" in text
        assert "Feature Access != Feature Authorization" in text
        assert "Lead Developer (`lead`)" in text
        assert "lead_only_completion: False" in text
        assert "allow_dev_bug_draft: False" in text
        assert "Ping Lead before adding external packages." in text
        # `lite` keeps rules uncluttered (no integration-gate or architecture-map clause)
        assert "Explicit Integration Verification Gate" not in text
        assert "Architecture Map & Contract-First Dependencies" not in text

    # Switching to `strict` updates all 6 adapters with strict governance + architecture + integration clauses
    strict_res = runner.invoke(app, ["team", "preset", "strict", "--json"])
    assert strict_res.exit_code == EXIT_OK, strict_res.output
    for target in adapter_targets:
        text = target.read_text(encoding="utf-8")
        assert "preset: `strict`" in text
        assert "lead_only_completion: True" in text
        assert "Only a Lead Developer may run `atool roadmap complete <spec-id>`" in text
        assert "Architecture Map & Contract-First Dependencies" in text
        assert "Explicit Integration Verification Gate" in text
        assert "Ping Lead before adding external packages." in text

    # Switching back to Individual Mode prunes team-workflow across all adapters cleanly
    back = runner.invoke(app, ["team", "mode", "individual", "--json"])
    assert back.exit_code == EXIT_OK, back.output
    assert not (root / ".agents" / "rules" / "team-workflow.md").exists()
    assert not (root / ".cursor" / "rules" / "team-workflow.mdc").exists()
    for shared in (
        root / "AGENTS.md",
        root / "CLAUDE.md",
        root / "GEMINI.md",
        root / ".github" / "copilot-instructions.md",
    ):
        assert "Feature Access != Feature Authorization" not in shared.read_text(encoding="utf-8")
