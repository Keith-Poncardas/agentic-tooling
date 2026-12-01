"""Tests for Phase 4b design architecture, pluggable design skills, `atool skill import`, and design drift gates."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from agentic_tooling import EXIT_OK, EXIT_WARN
from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def test_init_with_design_skill_propagates_dynamic_rules_and_prunes_when_cleared(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "ui-studio",
            "--agent",
            "antigravity,claude,cursor,copilot,gemini",
            "--design-skill",
            "frontend-design",
            "--no-git",
            "--non-interactive",
            "--json",
        ],
    )
    assert res.exit_code == EXIT_OK, res.output
    data = json.loads(res.output)
    assert data["design_enabled"] is True
    assert data["preferred_design_skill"] == "frontend-design"

    root = tmp_path / "ui-studio"
    assert (root / "docs" / "design" / "references" / "README.md").is_file()
    assert (root / ".agents" / "skills" / "agentic-design" / "SKILL.md").is_file()

    # Dynamic design-preferences rule is compiled to rule-based adapters & root entrypoints
    agy_rule = root / ".agents" / "rules" / "design-preferences.md"
    cursor_rule = root / ".cursor" / "rules" / "design-preferences.mdc"
    assert agy_rule.is_file()
    assert cursor_rule.is_file()
    assert "frontend-design" in agy_rule.read_text(encoding="utf-8")
    assert "frontend-design" in cursor_rule.read_text(encoding="utf-8")
    assert "frontend-design" in (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "frontend-design" in (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert "frontend-design" in (root / "GEMINI.md").read_text(encoding="utf-8")
    assert "frontend-design" in (root / ".github" / "copilot-instructions.md").read_text(
        encoding="utf-8"
    )

    # Clearing preferred_skill prunes the dynamic rule files automatically
    monkeypatch.chdir(root)
    clear_res = runner.invoke(app, ["config", "set", "workflow.design.preferred_skill", ""])
    assert clear_res.exit_code == EXIT_OK, clear_res.output
    assert not agy_rule.exists()
    assert not cursor_rule.exists()


def test_skill_import_file_and_directory_with_set_design(tmp_path: Path, monkeypatch) -> None:
    # Create an external multi-file design skill folder outside the project
    ext_skill_dir = tmp_path / "external-skills" / "ui-ux-pro-max"
    (ext_skill_dir / "references").mkdir(parents=True)
    (ext_skill_dir / "SKILL.md").write_text(
        "---\nname: ui-ux-pro-max\ndescription: High-craft UI/UX design methodology\n---\n\n"
        "# UI/UX Pro Max\nAlways use intentional typography and clear visual hierarchy.\n",
        encoding="utf-8",
    )
    (ext_skill_dir / "references" / "palette.md").write_text(
        "# Palette Reference\nPrimary: #0F172A\n",
        encoding="utf-8",
    )

    # Also create a standalone single-file skill
    single_file = tmp_path / "brand-review.md"
    single_file.write_text(
        "---\ndescription: Check brand tone\n---\n\n# Brand Review\nAudit copy tone.\n",
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app,
            [
                "init",
                "web-app",
                "--agent",
                "antigravity,claude,cursor",
                "--no-git",
                "--non-interactive",
            ],
        ).exit_code
        == EXIT_OK
    )
    root = tmp_path / "web-app"
    monkeypatch.chdir(root)

    # Import folder with --set-design
    imp_dir = runner.invoke(app, ["skill", "import", str(ext_skill_dir), "--set-design", "--json"])
    assert imp_dir.exit_code == EXIT_OK, imp_dir.output
    payload = json.loads(imp_dir.output)
    assert payload["skill"] == "ui-ux-pro-max"
    assert payload["set_design"] is True

    # Companion reference file copied to .agentic/custom/skills/ AND folder-based adapters
    assert (
        root / ".agentic" / "custom" / "skills" / "ui-ux-pro-max" / "references" / "palette.md"
    ).is_file()
    assert (root / ".agents" / "skills" / "ui-ux-pro-max" / "SKILL.md").is_file()
    assert (root / ".agents" / "skills" / "ui-ux-pro-max" / "references" / "palette.md").is_file()
    assert (root / ".claude" / "skills" / "ui-ux-pro-max" / "references" / "palette.md").is_file()
    assert (root / ".cursor" / "commands" / "ui-ux-pro-max.md").is_file()
    assert "ui-ux-pro-max" in (root / ".agents" / "rules" / "design-preferences.md").read_text(
        encoding="utf-8"
    )

    # Import single markdown file
    imp_file = runner.invoke(app, ["skill", "import", str(single_file), "--json"])
    assert imp_file.exit_code == EXIT_OK, imp_file.output
    assert json.loads(imp_file.output)["skill"] == "brand-review"
    assert (root / ".agents" / "skills" / "brand-review" / "SKILL.md").is_file()


def test_design_approval_gates_drift_and_no_design_skip(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app, ["init", "saas-ui", "--no-db", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )
    root = tmp_path / "saas-ui"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # Approve project-context first
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# SaaS UI Context\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "project-context"]).exit_code == EXIT_OK

    # Design phase check passes once project-context is approved
    assert runner.invoke(app, ["check", "--phase", "design"]).exit_code == EXIT_OK

    # Roadmap check warns because design-system.md does not exist yet
    rm_warn = runner.invoke(app, ["check", "--phase", "roadmap", "--json"])
    assert rm_warn.exit_code == EXIT_WARN
    assert any(f["artifact"] == "design" for f in json.loads(rm_warn.output)["findings"])

    # Create & approve design-system.md -> roadmap check now passes
    paths.design_system_file.write_text(
        "---\nartifact: design-system\nstatus: draft\nversion: 1\n---\n\n# Design System v1\n",
        encoding="utf-8",
    )
    app_design = runner.invoke(app, ["approve", "design", "--json"])
    assert app_design.exit_code == EXIT_OK, app_design.output
    assert json.loads(app_design.output)["artifact_status"] == "approved"
    assert runner.invoke(app, ["check", "--phase", "roadmap"]).exit_code == EXIT_OK

    # Approve roadmap (records upstream design hash), then mutate design-system.md -> detects drift!
    roadmap = {
        "metadata": {"artifact": "roadmap", "status": "draft", "version": 1},
        "phases": [
            {
                "id": "PHASE-1",
                "title": "UI Shell",
                "specs": [{"id": "P1-S1", "title": "Nav", "depends_on": [], "status": "PLANNED"}],
            }
        ],
    }
    paths.roadmap_yaml_file.write_text(yaml.safe_dump(roadmap, sort_keys=False), encoding="utf-8")
    assert runner.invoke(app, ["approve", "roadmap"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["check", "--phase", "spec"]).exit_code == EXIT_OK

    # Modify design-system.md -> triggers upstream_drift on roadmap
    ds_text = paths.design_system_file.read_text(encoding="utf-8")
    paths.design_system_file.write_text(
        ds_text + "\nSwitched accent color to emerald.\n", encoding="utf-8"
    )
    drift_res = runner.invoke(app, ["check", "--phase", "spec", "--json"])
    assert drift_res.exit_code == EXIT_WARN
    assert any(
        f["code"] == "upstream_drift" and "design" in f["message"]
        for f in json.loads(drift_res.output)["findings"]
    )

    # Separate UI-free + DB-free project skips both Phase 4a & 4b cleanly
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app, ["init", "pure-cli", "--no-db", "--no-design", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )
    cli_root = tmp_path / "pure-cli"
    cli_paths = ProjectPaths(cli_root)
    monkeypatch.chdir(cli_root)
    cli_paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# CLI\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "project-context"]).exit_code == EXIT_OK
    clean_rm = runner.invoke(app, ["check", "--phase", "roadmap", "--json"])
    assert clean_rm.exit_code == EXIT_OK, clean_rm.output
    arts = json.loads(clean_rm.output)["artifacts"]
    assert arts["database"]["status"] == "not-applicable"
    assert arts["design"]["status"] == "not-applicable"
