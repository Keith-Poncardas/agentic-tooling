"""Tests for all 6 AI agent adapters, managed marker blocks, custom overrides, and orphan pruning."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def test_all_six_adapters_compile_valid_native_files(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "multi-agent",
            "--agent",
            "antigravity,claude,cursor,copilot,gemini",
            "--no-git",
            "--non-interactive",
            "--json",
        ],
    )
    assert res.exit_code == 0, res.output
    root = tmp_path / "multi-agent"

    # Generic
    assert (root / "AGENTS.md").is_file()
    # Antigravity (skills + IDE workflows + rules, all LF line endings)
    agy_skill = root / ".agents" / "skills" / "agentic-context" / "SKILL.md"
    agy_workflow = root / ".agents" / "workflows" / "agentic-context.md"
    assert agy_skill.is_file()
    assert agy_workflow.is_file()
    assert (root / ".agents" / "skills" / "agentic-feature" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-feature.md").is_file()
    assert (root / ".agents" / "skills" / "agentic-fix" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-fix.md").is_file()
    assert (root / ".agents" / "skills" / "agentic-migrate" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-migrate.md").is_file()
    assert (root / ".agents" / "skills" / "agentic-git" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-git.md").is_file()
    assert (root / ".agents" / "skills" / "agentic-team" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-team.md").is_file()
    assert (root / ".agents" / "skills" / "agentic-assign-team" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-assign-team.md").is_file()
    assert b"\r\n" not in (root / ".agents" / "skills" / "agentic-team" / "SKILL.md").read_bytes()
    assert b"\r\n" not in (root / ".agents" / "workflows" / "agentic-team.md").read_bytes()
    assert b"\r\n" not in (root / ".agents" / "skills" / "agentic-assign-team" / "SKILL.md").read_bytes()
    assert b"\r\n" not in (root / ".agents" / "workflows" / "agentic-assign-team.md").read_bytes()
    assert b"\r\n" not in agy_skill.read_bytes()
    assert b"\r\n" not in agy_workflow.read_bytes()
    assert (root / ".agents" / "rules" / "sdd-workflow.md").is_file()
    # Claude Code
    assert (root / "CLAUDE.md").is_file()
    assert (root / ".claude" / "skills" / "agentic-grill" / "SKILL.md").is_file()
    assert (root / ".claude" / "skills" / "agentic-assign-team" / "SKILL.md").is_file()
    # Cursor
    assert (root / ".cursor" / "rules" / "sdd-workflow.mdc").is_file()
    assert (root / ".cursor" / "commands" / "agentic-roadmap.md").is_file()
    assert (root / ".cursor" / "commands" / "agentic-assign-team.md").is_file()
    # GitHub Copilot
    assert (root / ".github" / "copilot-instructions.md").is_file()
    assert (root / ".github" / "prompts" / "agentic-verify.prompt.md").is_file()
    assert (root / ".github" / "prompts" / "agentic-assign-team.prompt.md").is_file()
    # Gemini CLI — verify every generated TOML file parses cleanly with stdlib tomllib
    assert (root / "GEMINI.md").is_file()
    toml_files = list((root / ".gemini" / "commands").glob("*.toml"))
    assert len(toml_files) == 15
    for tf in toml_files:
        parsed = tomllib.loads(tf.read_text(encoding="utf-8"))
        assert parsed["description"]
        assert "{{args}}" in parsed["prompt"]


def test_managed_marker_blocks_preserve_existing_root_instructions(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "existing"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# Team Notes\n\nKeep this custom section.\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text(
        "# Existing Agents Guide\n\nDo not delete me.\n", encoding="utf-8"
    )

    monkeypatch.chdir(repo)
    res = runner.invoke(
        app,
        ["init", "--here", "--agent", "claude", "--no-git", "--non-interactive"],
    )
    assert res.exit_code == 0, res.output

    claude_text = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    assert "Keep this custom section." in claude_text
    assert "<!-- ATOOL:BEGIN -->" in claude_text
    assert "<!-- ATOOL:END -->" in claude_text

    # Re-syncing updates in place without duplicating markers
    res2 = runner.invoke(app, ["sync"])
    assert res2.exit_code == 0, res2.output
    claude_text2 = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude_text2.count("<!-- ATOOL:BEGIN -->") == 1
    assert "Keep this custom section." in claude_text2


def test_custom_skill_override_and_orphan_pruning(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    runner.invoke(
        app,
        ["init", "sync-proj", "--agent", "antigravity,gemini", "--no-git", "--non-interactive"],
    )
    root = tmp_path / "sync-proj"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # Override built-in agentic-grill under .agentic/custom/
    override_file = paths.custom_dir / "skills" / "agentic-grill" / "SKILL.md"
    override_file.parent.mkdir(parents=True, exist_ok=True)
    override_file.write_text(
        "---\nname: agentic-grill\ndescription: Custom strict grill\n---\n\nCUSTOM_GRILL_BODY\n",
        encoding="utf-8",
    )

    sync_res = runner.invoke(app, ["sync", "--json"])
    assert sync_res.exit_code == 0, sync_res.output
    payload = json.loads(sync_res.output)
    assert "agentic-grill" in payload["custom_overrides"]

    agy_grill = (root / ".agents" / "skills" / "agentic-grill" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "CUSTOM_GRILL_BODY" in agy_grill

    # Disable gemini adapter -> .gemini/commands/*.toml should be pruned automatically
    cfg_res = runner.invoke(app, ["config", "set", "agents.enabled", "antigravity", "--json"])
    assert cfg_res.exit_code == 0, cfg_res.output
    assert not (root / ".gemini" / "commands" / "agentic-context.toml").exists()
    # Shared block file GEMINI.md is never deleted by pruning
    assert (root / "GEMINI.md").is_file()


def test_antigravity_and_claude_sanitize_dotted_custom_skill_names(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app,
            [
                "init",
                "kebab-proj",
                "--agent",
                "antigravity,claude",
                "--no-git",
                "--non-interactive",
            ],
        ).exit_code
        == 0
    )
    root = tmp_path / "kebab-proj"
    monkeypatch.chdir(root)

    long_desc = (
        "A very long single-line description that exceeds eighty characters to verify "
        "frontmatter does not wrap onto multiple lines for strict IDE skill loaders."
    )
    res = runner.invoke(app, ["skill", "new", "team.deploy_prod", "--description", long_desc])
    assert res.exit_code == 0, res.output

    agy_skill = root / ".agents" / "skills" / "team-deploy-prod" / "SKILL.md"
    claude_skill = root / ".claude" / "skills" / "team-deploy-prod" / "SKILL.md"
    assert agy_skill.is_file()
    assert claude_skill.is_file()

    agy_text = agy_skill.read_text(encoding="utf-8")
    assert "name: team-deploy-prod\n" in agy_text
    assert f"description: {long_desc}\n" in agy_text
