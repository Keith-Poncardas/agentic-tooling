"""Tests for FEAT-002: automated branch management (`atool git start`, `init-branches`) & prod protection."""

from __future__ import annotations

import json
import subprocess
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


def test_gitflow_branch_creation_bootstraps_develop_and_separates_hotfix_from_main(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    repo = tmp_path / "gitflow-app"
    repo.mkdir()
    monkeypatch.chdir(repo)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Test Dev")
    (repo / "README.md").write_text("# App\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "chore: initial commit")
    assert (
        runner.invoke(
            app, ["init", "--here", "--agent", "antigravity", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["config", "set", "workflow.git.enabled", "true"]).exit_code == EXIT_OK
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: init atool")

    # Starting a feature auto-bootstraps `develop` from `main` in local-only repo (no remote!)
    res_feat = runner.invoke(app, ["git", "start", "feature", "User Auth Flow", "--json"])
    assert res_feat.exit_code == EXIT_OK, res_feat.output
    feat_data = json.loads(res_feat.output)
    assert feat_data["branch"] == "feature/user-auth-flow"
    assert feat_data["base_branch"] == "develop"
    assert feat_data["created"] is True
    assert feat_data["bootstrapped_base_branch"] is True
    assert feat_data["workflow_mode"] == "local-only"
    assert _git(repo, "symbolic-ref", "--short", "HEAD").stdout.strip() == "feature/user-auth-flow"

    # Make a commit on develop so we can verify hotfix branches from `main` (NOT `develop`)
    _git(repo, "checkout", "develop")
    (repo / "dev-only.txt").write_text("in develop\n", encoding="utf-8")
    _git(repo, "add", "dev-only.txt")
    _git(repo, "commit", "-m", "feat: develop work")

    res_fix = runner.invoke(app, ["git", "start", "fix", "login timeout", "--json"])
    assert res_fix.exit_code == EXIT_OK, res_fix.output
    fix_data = json.loads(res_fix.output)
    assert fix_data["branch"] == "fix/login-timeout"
    assert fix_data["base_branch"] == "develop"
    assert (repo / "dev-only.txt").is_file()

    res_refactor = runner.invoke(app, ["git", "start", "refactor", "cleanup parser", "--json"])
    assert res_refactor.exit_code == EXIT_OK, res_refactor.output
    assert json.loads(res_refactor.output)["branch"] == "refactor/cleanup-parser"

    # Hotfix MUST root from `main`, so `dev-only.txt` from `develop` is NOT present
    res_hotfix = runner.invoke(app, ["git", "start", "hotfix", "payment crash", "--json"])
    assert res_hotfix.exit_code == EXIT_OK, res_hotfix.output
    hf_data = json.loads(res_hotfix.output)
    assert hf_data["branch"] == "hotfix/payment-crash"
    assert hf_data["base_branch"] == "main"
    assert not (repo / "dev-only.txt").exists()

    # Re-running start on an existing branch switches cleanly without recreating
    res_switch = runner.invoke(app, ["git", "start", "feature", "user-auth-flow", "--json"])
    assert res_switch.exit_code == EXIT_OK, res_switch.output
    sw_data = json.loads(res_switch.output)
    assert sw_data["created"] is False
    assert sw_data["switched"] is True
    assert _git(repo, "symbolic-ref", "--short", "HEAD").stdout.strip() == "feature/user-auth-flow"


def test_git_start_blocks_dirty_tree_unborn_repo_and_invalid_work_type(
    tmp_path: Path, monkeypatch
) -> None:
    unborn = tmp_path / "unborn-app"
    unborn.mkdir()
    monkeypatch.chdir(unborn)
    _git(unborn, "init", "-b", "main")

    res_unborn = runner.invoke(app, ["git", "start", "feature", "first", "--json"])
    assert res_unborn.exit_code == EXIT_ERROR
    assert any(f["code"] == "no_commits" for f in json.loads(res_unborn.output)["findings"])

    # Create initial commit, then dirty working tree
    _git(unborn, "config", "user.email", "dev@example.com")
    _git(unborn, "config", "user.name", "Test Dev")
    (unborn / "app.py").write_text("x = 1\n", encoding="utf-8")
    _git(unborn, "add", "app.py")
    _git(unborn, "commit", "-m", "chore: init")

    (unborn / "app.py").write_text("x = 2\n", encoding="utf-8")
    res_dirty = runner.invoke(app, ["git", "start", "feature", "blocked", "--json"])
    assert res_dirty.exit_code == EXIT_ERROR
    dirty_data = json.loads(res_dirty.output)
    assert any(f["code"] == "dirty_working_tree" for f in dirty_data["findings"])
    # Must NOT have switched branches or discarded edits
    assert _git(unborn, "symbolic-ref", "--short", "HEAD").stdout.strip() == "main"
    assert (unborn / "app.py").read_text(encoding="utf-8") == "x = 2\n"

    # Invalid work type rejected
    res_bad = runner.invoke(app, ["git", "start", "unknown", "demo", "--json"])
    assert res_bad.exit_code == EXIT_ERROR


def test_github_flow_init_branches_custom_prefix_and_roadmap_start_integration(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "ghflow-app"
    repo.mkdir()
    monkeypatch.chdir(repo)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Test Dev")
    (repo / "README.md").write_text("# App\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "chore: initial commit")
    assert (
        runner.invoke(
            app, ["init", "--here", "--agent", "antigravity", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["config", "set", "workflow.git.enabled", "true"]).exit_code == EXIT_OK
    assert (
        runner.invoke(app, ["config", "set", "workflow.git.feature_branch_prefix", "feat/"]).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["config", "set", "workflow.git.branch_per_spec", "true"]).exit_code
        == EXIT_OK
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: init atool")

    # Explicit `init-branches` creates `develop` off `main` in gitflow mode
    init_br = runner.invoke(app, ["git", "init-branches", "--json"])
    assert init_br.exit_code == EXIT_OK, init_br.output
    init_data = json.loads(init_br.output)
    assert init_data["created"] is True
    assert init_data["branch"] == "develop"

    # Custom `feat/` prefix is honored by `atool git start feature`
    custom_feat = runner.invoke(app, ["git", "start", "feature", "custom-ui", "--json"])
    assert custom_feat.exit_code == EXIT_OK, custom_feat.output
    assert json.loads(custom_feat.output)["branch"] == "feat/custom-ui"

    # Switch to github-flow -> feature branches root directly from `main`
    assert (
        runner.invoke(app, ["config", "set", "workflow.git.strategy", "github-flow"]).exit_code
        == EXIT_OK
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: switch to github-flow")

    gh_feat = runner.invoke(app, ["git", "start", "feature", "fast-path", "--json"])
    assert gh_feat.exit_code == EXIT_OK, gh_feat.output
    gh_data = json.loads(gh_feat.output)
    assert gh_data["branch"] == "feat/fast-path"
    assert gh_data["base_branch"] == "main"

    # `atool roadmap add --start` honors custom `feat/` prefix when branch_per_spec + enabled are true
    rm_res = runner.invoke(
        app,
        ["roadmap", "add", "--kind", "feature", "--title", "OAuth Login", "--json"],
    )
    assert rm_res.exit_code == EXIT_OK, rm_res.output
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: queue FEAT-001")
    st_res = runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"])
    assert st_res.exit_code == EXIT_OK, st_res.output
    assert _git(repo, "symbolic-ref", "--short", "HEAD").stdout.strip() == "feat/feat-001-oauth-login"
