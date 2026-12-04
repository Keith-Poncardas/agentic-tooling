"""Tests for FEAT-005: deployment prep safety, dynamic git-workflow rules, and /agentic-git skill."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.cli import app

runner = CliRunner()


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )


def test_dynamic_git_workflow_rule_injection_across_adapters_and_pruning_on_disable(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "git-rules-app",
            "--agent",
            "antigravity,claude,cursor,copilot,gemini",
            "--git-workflow",
            "--no-git",
            "--non-interactive",
            "--json",
        ],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / "git-rules-app"
    monkeypatch.chdir(root)

    # Dynamic `git-workflow` rule compiled into Antigravity, Cursor, and root managed blocks
    agy_rule = root / ".agents" / "rules" / "git-workflow.md"
    cursor_rule = root / ".cursor" / "rules" / "git-workflow.mdc"
    assert agy_rule.is_file()
    assert cursor_rule.is_file()
    assert b"\r\n" not in agy_rule.read_bytes()
    assert "git-workflow" in (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "git-workflow" in (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert "git-workflow" in (root / "GEMINI.md").read_text(encoding="utf-8")
    assert "git-workflow" in (root / ".github" / "copilot-instructions.md").read_text(encoding="utf-8")

    # `/agentic-git` skill compiled cleanly across adapters with LF endings
    agy_skill = root / ".agents" / "skills" / "agentic-git" / "SKILL.md"
    agy_wf = root / ".agents" / "workflows" / "agentic-git.md"
    assert agy_skill.is_file()
    assert agy_wf.is_file()
    assert b"\r\n" not in agy_skill.read_bytes()
    assert b"\r\n" not in agy_wf.read_bytes()

    # Disabling `workflow.git.enabled` automatically prunes generated `git-workflow` rule files
    disable_res = runner.invoke(
        app, ["config", "set", "workflow.git.enabled", "false", "--json"]
    )
    assert disable_res.exit_code == EXIT_OK, disable_res.output
    assert not agy_rule.exists()
    assert not cursor_rule.exists()
    assert "Optional Git Workflow & Release Management Rules" not in (root / "AGENTS.md").read_text(
        encoding="utf-8"
    )


def test_deploy_prep_never_auto_deploys_enforces_prod_tag_and_runs_only_when_explicitly_opted_in(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "deploy-app"
    repo.mkdir()
    monkeypatch.chdir(repo)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Test Dev")
    (repo / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: initial commit")

    assert (
        runner.invoke(
            app,
            [
                "migrate",
                "--agent",
                "antigravity",
                "--no-db",
                "--no-design",
                "--git-workflow",
                "--no-git",
                "--non-interactive",
            ],
        ).exit_code
        == EXIT_OK
    )
    py = f'"{sys.executable}"'
    assert (
        runner.invoke(
            app, ["config", "set", "commands.test", f'{py} -c "import sys; sys.exit(0)"']
        ).exit_code
        == EXIT_OK
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: enable git workflow")

    # 1. Prod deploy-prep fails cleanly when HEAD on main has no SemVer release tag
    untagged = runner.invoke(app, ["git", "deploy-prep", "--env", "prod", "--json"])
    assert untagged.exit_code == EXIT_ERROR
    assert any(f["code"] == "missing_release_tag" for f in json.loads(untagged.output)["findings"])

    # 2. Cut a production release v0.2.0 WITHOUT --deploy -> NEVER auto-deploys
    marker_file = repo / "deployed_prod.flag"
    deploy_cmd = f'{py} -c "from pathlib import Path; Path(\'deployed_prod.flag\').write_text(\'ok\')"'
    assert runner.invoke(app, ["git", "init-branches"]).exit_code == EXIT_OK
    _git(repo, "checkout", "develop")
    (repo / "app.py").write_text("print('v2')\n", encoding="utf-8")
    assert runner.invoke(app, ["git", "commit", "--all", "-m", "feat: add app"]).exit_code == EXIT_OK

    rel = runner.invoke(app, ["git", "release", "--confirm-prod", "--json"])
    assert rel.exit_code == EXIT_OK, rel.output
    rel_data = json.loads(rel.output)
    assert rel_data["tag"] == "v0.2.0"
    assert rel_data["deployed"] is False
    assert not marker_file.exists()

    # 3. `deploy-prep --env prod` without --deploy passes readiness without running deploy command
    prep = runner.invoke(app, ["git", "deploy-prep", "--env", "prod", "--json"])
    assert prep.exit_code == EXIT_OK, prep.output
    prep_data = json.loads(prep.output)
    assert prep_data["ready"] is True
    assert prep_data["deployed"] is False
    assert prep_data["tag"] == "v0.2.0"

    # 4. Passing `--deploy` without `--confirm-prod` blocks prod deployment
    no_confirm = runner.invoke(app, ["git", "deploy-prep", "--env", "prod", "--deploy", "--json"])
    assert no_confirm.exit_code == EXIT_ERROR
    assert any(
        f["code"] == "prod_deploy_confirmation_required"
        for f in json.loads(no_confirm.output)["findings"]
    )

    # 5. Passing `--deploy --confirm-prod` when commands.deploy_prod is empty fails with clear hint
    no_cmd = runner.invoke(
        app, ["git", "deploy-prep", "--env", "prod", "--deploy", "--confirm-prod", "--json"]
    )
    assert no_cmd.exit_code == EXIT_ERROR
    assert any(
        f["code"] == "deploy_command_not_configured"
        for f in json.loads(no_cmd.output)["findings"]
    )

    # 6. Configure commands.deploy_prod, cut v0.2.1 with `--deploy --confirm-prod` -> executes cleanly!
    _git(repo, "checkout", "develop")
    assert runner.invoke(app, ["config", "set", "commands.deploy_prod", deploy_cmd]).exit_code == EXIT_OK
    assert (
        runner.invoke(
            app, ["git", "commit", "--all", "-m", "fix: configure prod deploy hook"]
        ).exit_code
        == EXIT_OK
    )
    rel_deploy = runner.invoke(
        app, ["git", "release", "--confirm-prod", "--deploy", "--json"]
    )
    assert rel_deploy.exit_code == EXIT_OK, rel_deploy.output
    rd_data = json.loads(rel_deploy.output)
    assert rd_data["tag"] == "v0.2.1"
    assert rd_data["deployed"] is True
    assert marker_file.is_file()
