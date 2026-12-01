"""Tests for `atool init` (greenfield & brownfield), stack detection, manifest, and safe `atool upgrade`."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling.cli import app
from agentic_tooling.config import load_config
from agentic_tooling.manifest import load_manifest
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def test_greenfield_init_creates_complete_structure(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "demo-app",
            "--agent",
            "antigravity,claude",
            "--no-git",
            "--non-interactive",
            "--json",
        ],
    )
    assert res.exit_code == 0, res.output
    data = json.loads(res.output)
    assert data["status"] == "ok"
    assert data["project_name"] == "demo-app"
    assert set(data["enabled_agents"]) == {"antigravity", "claude"}

    root = tmp_path / "demo-app"
    paths = ProjectPaths(root)
    assert paths.config_file.is_file()
    assert paths.manifest_file.is_file()
    assert paths.raw_requirements_file.is_file()
    assert paths.agents_md_file.is_file()
    assert (paths.memory_dir / "decisions.md").is_file()
    assert (paths.tools_dir / "mcp-template.json").is_file()
    assert (root / ".agents" / "skills" / "agentic-context" / "SKILL.md").is_file()
    assert (root / ".claude" / "skills" / "agentic-verify" / "SKILL.md").is_file()
    assert (root / "CLAUDE.md").is_file()

    manifest = load_manifest(paths)
    assert len(manifest["core_files"]) >= 20
    assert len(manifest["adapter_files"]) >= 16


def test_brownfield_init_detects_python_and_node_stacks(tmp_path: Path, monkeypatch) -> None:
    py_repo = tmp_path / "py-repo"
    py_repo.mkdir()
    (py_repo / "pyproject.toml").write_text(
        '[project]\nname = "sample"\n[dependency-groups]\ndev = ["pytest", "ruff", "mypy"]\n',
        encoding="utf-8",
    )
    (py_repo / "src").mkdir()
    existing_app = py_repo / "src" / "main.py"
    existing_app.write_text("print('keep me')\n", encoding="utf-8")

    monkeypatch.chdir(py_repo)
    res = runner.invoke(app, ["init", "--here", "--no-git", "--non-interactive", "--json"])
    assert res.exit_code == 0, res.output
    cfg = load_config(ProjectPaths(py_repo).config_file)
    assert cfg["commands"]["test"] == "uv run pytest"
    assert cfg["commands"]["lint"] == "uv run ruff check ."
    assert cfg["commands"]["typecheck"] == "uv run mypy ."
    assert existing_app.read_text(encoding="utf-8") == "print('keep me')\n"

    node_repo = tmp_path / "node-repo"
    node_repo.mkdir()
    (node_repo / "pnpm-lock.yaml").write_text("", encoding="utf-8")
    (node_repo / "package.json").write_text(
        json.dumps({"scripts": {"test": "vitest", "lint": "eslint .", "build": "vite build"}}),
        encoding="utf-8",
    )
    monkeypatch.chdir(node_repo)
    res2 = runner.invoke(app, ["init", "--here", "--no-git", "--non-interactive", "--json"])
    assert res2.exit_code == 0, res2.output
    cfg2 = load_config(ProjectPaths(node_repo).config_file)
    assert cfg2["commands"]["test"] == "pnpm test"
    assert cfg2["commands"]["lint"] == "pnpm lint"
    assert cfg2["commands"]["build"] == "pnpm build"


def test_safe_upgrade_preserves_local_core_edits_and_user_files(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(app, ["init", "proj", "--no-git", "--non-interactive"])
    assert res.exit_code == 0, res.output

    root = tmp_path / "proj"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # Simulate user modifying a core rule directly AND adding a custom file
    core_rule = paths.core_dir / "rules" / "01-sdd-workflow.md"
    core_rule.write_text("# My local core edit\n", encoding="utf-8")
    custom_note = paths.custom_dir / "rules" / "team.md"
    custom_note.write_text(
        "---\nname: team\ndescription: Team rule\n---\n\nAlways ship tests.\n", encoding="utf-8"
    )

    # Also simulate an unmodified core file whose recorded hash matches old disk content
    other_rule = paths.core_dir / "rules" / "02-artifact-hygiene.md"
    other_rule.unlink()

    up_res = runner.invoke(app, ["upgrade", "--json"])
    assert up_res.exit_code == 0, up_res.output
    payload = json.loads(up_res.output)

    assert payload["status"] == "conflicts"
    assert "rules/01-sdd-workflow.md" in payload["upgrade"]["conflicts"]
    assert "rules/02-artifact-hygiene.md" in payload["upgrade"]["added"]
    assert core_rule.read_text(encoding="utf-8") == "# My local core edit\n"
    assert (paths.core_dir / "rules" / "01-sdd-workflow.md.new").is_file()
    assert other_rule.is_file()
    assert custom_note.is_file()

    # Forced upgrade overwrites the modified core file cleanly
    force_res = runner.invoke(app, ["upgrade", "--force", "--json"])
    assert force_res.exit_code == 0, force_res.output
    assert "Spec-Driven Development" in core_rule.read_text(encoding="utf-8")


def test_upgrade_removes_obsolete_unmodified_core_files_and_prunes_old_adapters(
    tmp_path: Path, monkeypatch
) -> None:
    from agentic_tooling.manifest import save_manifest, sha256_file

    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app, ["init", "legacy-proj", "--agent", "antigravity", "--no-git", "--non-interactive"]
        ).exit_code
        == 0
    )
    root = tmp_path / "legacy-proj"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # Simulate an older install that had a dotted core skill `agentic.context` tracked in manifest
    old_core_rel = "skills/agentic.context/SKILL.md"
    old_core_file = paths.core_dir / old_core_rel
    old_core_file.parent.mkdir(parents=True, exist_ok=True)
    old_core_file.write_text(
        "---\nname: agentic.context\ndescription: Legacy\n---\n\nOld\n", encoding="utf-8"
    )

    old_adapter_rel = ".agents/skills/agentic.context/SKILL.md"
    old_adapter_file = root / old_adapter_rel
    old_adapter_file.parent.mkdir(parents=True, exist_ok=True)
    old_adapter_file.write_text("legacy adapter\n", encoding="utf-8")

    manifest = load_manifest(paths)
    manifest["core_files"][old_core_rel] = sha256_file(old_core_file)
    manifest["adapter_files"].append(old_adapter_rel)
    save_manifest(paths, manifest)

    up_res = runner.invoke(app, ["upgrade", "--json"])
    assert up_res.exit_code == 0, up_res.output
    payload = json.loads(up_res.output)

    assert old_core_rel in payload["upgrade"]["removed"]
    assert not old_core_file.exists()
    assert not old_core_file.parent.exists()
    assert not old_adapter_file.exists()
    assert (root / ".agents" / "skills" / "agentic-context" / "SKILL.md").is_file()
