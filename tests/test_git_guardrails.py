"""Tests for FEAT-001: opt-in workflow.git config, Git repo inspection, and preflight guard rails."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import yaml
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.cli import app
from agentic_tooling.config import ConfigError, load_config, migrate_config_file, validate_config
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


def _init_git_with_commit(repo: Path, branch: str = "main") -> None:
    _git(repo, "init", "-b", branch)
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Test Dev")
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "chore: initial commit")


def test_git_workflow_config_defaults_validation_and_backward_compat_migration(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        ["init", "cfg-app", "--agent", "antigravity", "--no-git", "--non-interactive", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / "cfg-app"
    paths = ProjectPaths(root)
    cfg = load_config(paths.config_file)

    # Opt-in defaults
    git_cfg = cfg["workflow"]["git"]
    assert git_cfg["enabled"] is False
    assert git_cfg["strategy"] == "gitflow"
    assert git_cfg["production_branch"] == "main"
    assert git_cfg["development_branch"] == "develop"
    assert git_cfg["feature_branch_prefix"] == "feature/"
    assert git_cfg["fix_branch_prefix"] == "fix/"
    assert git_cfg["refactor_branch_prefix"] == "refactor/"
    assert git_cfg["hotfix_branch_prefix"] == "hotfix/"
    assert git_cfg["remote"] == "origin"
    assert git_cfg["merge_mode"] == "local"
    assert git_cfg["tag_prefix"] == "v"
    assert git_cfg["changelog"] is True
    assert git_cfg["version_files"] == []
    assert git_cfg["deploy"]["auto_deploy"] is False
    assert cfg["commands"]["deploy_dev"] == ""
    assert cfg["commands"]["deploy_prod"] == ""

    # Legacy v0.2 config with custom `feat/` prefix migrates non-destructively while keeping `feat/`
    legacy_raw = {
        "project": {"name": "cfg-app", "description": ""},
        "agents": {"enabled": ["antigravity"]},
        "workflow": {
            "git": {
                "branch_per_spec": True,
                "branch_prefix": "spec/",
                "feature_branch_prefix": "feat/",
                "fix_branch_prefix": "fix/",
            }
        },
        "commands": {"test": "pytest"},
    }
    paths.config_file.write_text(yaml.safe_dump(legacy_raw, sort_keys=False), encoding="utf-8")
    migrated, added_keys = migrate_config_file(paths.config_file)
    assert "workflow.git.enabled" in added_keys
    assert "workflow.git.strategy" in added_keys
    assert "workflow.git.hotfix_branch_prefix" in added_keys
    assert "commands.deploy_prod" in added_keys
    assert migrated["workflow"]["git"]["feature_branch_prefix"] == "feat/"
    assert migrated["workflow"]["git"]["enabled"] is False
    assert migrated["commands"]["test"] == "pytest"

    # Invalid strategy / merge_mode rejected cleanly
    for bad_key, bad_val in (("strategy", "invalid-flow"), ("merge_mode", "magic")):
        try:
            validate_config({"workflow": {"git": {bad_key: bad_val}}})
        except ConfigError:
            pass
        else:
            raise AssertionError(f"Expected ConfigError for invalid workflow.git.{bad_key}")


def test_git_status_and_preflight_on_non_git_and_unborn_repo(
    tmp_path: Path, monkeypatch
) -> None:
    non_git = tmp_path / "plain-dir"
    non_git.mkdir()
    monkeypatch.chdir(non_git)

    st = runner.invoke(app, ["git", "status", "--json"])
    assert st.exit_code == EXIT_OK, st.output
    st_data = json.loads(st.output)
    assert st_data["project_initialized"] is False
    assert st_data["snapshot"]["is_repo"] is False
    assert st_data["snapshot"]["workflow_mode"] == "no-git"

    pf = runner.invoke(app, ["git", "preflight", "--json"])
    assert pf.exit_code == EXIT_ERROR
    pf_data = json.loads(pf.output)
    assert pf_data["ok"] is False
    assert pf_data["findings"][0]["code"] == "not_a_git_repo"
    assert "git init" in pf_data["findings"][0]["hint"]

    # Initialize empty Git repo (unborn HEAD — 0 commits)
    _git(non_git, "init", "-b", "main")
    pf_unborn_ok = runner.invoke(app, ["git", "preflight", "--json"])
    assert pf_unborn_ok.exit_code == EXIT_OK, pf_unborn_ok.output
    unborn_data = json.loads(pf_unborn_ok.output)
    assert unborn_data["snapshot"]["has_commits"] is False
    assert unborn_data["snapshot"]["is_detached_head"] is False
    assert unborn_data["snapshot"]["current_branch"] == "main"

    pf_unborn_fail = runner.invoke(app, ["git", "preflight", "--require-commits", "--json"])
    assert pf_unborn_fail.exit_code == EXIT_ERROR
    assert any(f["code"] == "no_commits" for f in json.loads(pf_unborn_fail.output)["findings"])


def test_git_preflight_distinguishes_local_only_and_remote_connected_repos(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "local-repo"
    repo.mkdir()
    _init_git_with_commit(repo, branch="main")
    monkeypatch.chdir(repo)

    # Local-only repo succeeds without --require-remote and reports local_only_mode
    pf_local = runner.invoke(app, ["git", "preflight", "--require-commits", "--require-clean", "--json"])
    assert pf_local.exit_code == EXIT_OK, pf_local.output
    local_data = json.loads(pf_local.output)
    assert local_data["workflow_mode"] == "local-only"
    assert local_data["snapshot"]["expected_remote_configured"] is False
    assert any(f["code"] == "local_only_mode" for f in local_data["findings"])

    # Requiring remote fails deterministically with actionable hint when origin is absent
    pf_remote_missing = runner.invoke(app, ["git", "preflight", "--require-remote", "--json"])
    assert pf_remote_missing.exit_code == EXIT_ERROR
    missing_data = json.loads(pf_remote_missing.output)
    assert missing_data["ok"] is False
    remote_err = next(f for f in missing_data["findings"] if f["code"] == "missing_remote")
    assert "origin" in remote_err["message"]
    assert "git remote add origin" in remote_err["hint"]

    # Add origin remote -> switches to remote-connected and passes --require-remote
    _git(repo, "remote", "add", "origin", "https://example.com/team/local-repo.git")
    pf_remote_ok = runner.invoke(app, ["git", "preflight", "--require-remote", "--json"])
    assert pf_remote_ok.exit_code == EXIT_OK, pf_remote_ok.output
    remote_data = json.loads(pf_remote_ok.output)
    assert remote_data["workflow_mode"] == "remote-connected"
    assert remote_data["snapshot"]["expected_remote_configured"] is True

    # Requesting a non-existent custom remote still fails cleanly
    pf_upstream = runner.invoke(
        app, ["git", "preflight", "--require-remote", "--remote", "upstream", "--json"]
    )
    assert pf_upstream.exit_code == EXIT_ERROR
    assert any(f["code"] == "missing_remote" for f in json.loads(pf_upstream.output)["findings"])


def test_git_preflight_guards_dirty_tree_prod_branch_and_detached_head(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "guarded-repo"
    repo.mkdir()
    _init_git_with_commit(repo, branch="main")
    monkeypatch.chdir(repo)

    # Initialize atool inside repo so workflow.git config is read
    assert (
        runner.invoke(
            app, ["init", "--here", "--agent", "antigravity", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )
    # Commit .agentic files to start from a clean tree
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: initialize agentic-tooling")

    # Guard against working directly on production branch (main)
    pf_prod = runner.invoke(app, ["git", "preflight", "--forbid-prod", "--json"])
    assert pf_prod.exit_code == EXIT_ERROR
    prod_data = json.loads(pf_prod.output)
    assert prod_data["snapshot"]["is_on_production_branch"] is True
    assert any(f["code"] == "on_production_branch" for f in prod_data["findings"])

    # Switch to feature branch -> --forbid-prod passes
    _git(repo, "checkout", "-b", "feature/demo")
    assert runner.invoke(app, ["git", "preflight", "--forbid-prod", "--require-clean"]).exit_code == EXIT_OK

    # Introduce untracked, unstaged, and staged changes -> --require-clean fails
    (repo / "untracked.txt").write_text("new\n", encoding="utf-8")
    (repo / "staged.txt").write_text("staged\n", encoding="utf-8")
    _git(repo, "add", "staged.txt")
    (repo / "README.md").write_text("# Modified\n", encoding="utf-8")

    pf_dirty = runner.invoke(app, ["git", "preflight", "--require-clean", "--json"])
    assert pf_dirty.exit_code == EXIT_ERROR
    dirty_data = json.loads(pf_dirty.output)
    assert dirty_data["snapshot"]["is_dirty"] is True
    assert "staged.txt" in dirty_data["snapshot"]["staged_files"]
    assert "README.md" in dirty_data["snapshot"]["unstaged_files"]
    assert "untracked.txt" in dirty_data["snapshot"]["untracked_files"]
    assert any(f["code"] == "dirty_working_tree" for f in dirty_data["findings"])

    # Clean up and test detached HEAD guard
    _git(repo, "reset", "--hard", "HEAD")
    (repo / "untracked.txt").unlink()
    head_sha = _git(repo, "rev-parse", "HEAD").stdout.strip()
    _git(repo, "checkout", "--detach", head_sha)

    pf_detached = runner.invoke(app, ["git", "preflight", "--forbid-detached", "--json"])
    assert pf_detached.exit_code == EXIT_ERROR
    det_data = json.loads(pf_detached.output)
    assert det_data["snapshot"]["is_detached_head"] is True
    assert any(f["code"] == "detached_head" for f in det_data["findings"])

    # Rich human-readable status command smoke check
    rich_status = runner.invoke(app, ["git", "status"])
    assert rich_status.exit_code == EXIT_OK, rich_status.output
    assert "atool git status" in rich_status.output
