"""Tests for FEAT-004: SemVer calculation, manifest/changelog sync, safe merge, hotfix, release & guarded push."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.cli import app
from agentic_tooling.git_release import SemVer, parse_semver

runner = CliRunner()


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )


def _init_project_repo(
    tmp_path: Path,
    monkeypatch,
    name: str,
    *,
    test_cmd: str = "",
) -> Path:
    repo = tmp_path / name
    repo.mkdir()
    monkeypatch.chdir(repo)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Test Dev")
    (repo / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nversion = "1.0.0"\n', encoding="utf-8"
    )
    (repo / "package.json").write_text(
        json.dumps({"name": "demo", "version": "1.0.0"}, indent=2) + "\n", encoding="utf-8"
    )
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: initial commit")
    _git(repo, "tag", "-a", "v1.0.0", "-m", "Release v1.0.0")

    assert (
        runner.invoke(
            app, ["init", "--here", "--agent", "antigravity", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["config", "set", "workflow.git.enabled", "true"]).exit_code == EXIT_OK
    if test_cmd:
        assert runner.invoke(app, ["config", "set", "commands.test", test_cmd]).exit_code == EXIT_OK
    else:
        assert runner.invoke(app, ["config", "set", "commands.test", ""]).exit_code == EXIT_OK
    assert runner.invoke(app, ["config", "set", "commands.lint", ""]).exit_code == EXIT_OK
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: initialize atool")
    return repo


def test_semver_unit_bumps_and_prerelease_transitions() -> None:
    v = parse_semver("v1.2.3", tag_prefix="v")
    assert v == SemVer(1, 2, 3, None)
    assert v.bump("patch").format("v") == "v1.2.4"
    assert v.bump("minor").format("v") == "v1.3.0"
    assert v.bump("major").format("v") == "v2.0.0"

    rc1 = v.bump("minor", pre_id="rc")
    assert rc1.format("v") == "v1.3.0-rc.1"
    rc2 = rc1.bump("auto", pre_id="rc")
    assert rc2.format("v") == "v1.3.0-rc.2"
    final = rc2.bump("auto", pre_id=None)
    assert final.format("v") == "v1.3.0"


def test_end_to_end_gitflow_merge_prerelease_prod_release_and_changelog_sync(
    tmp_path: Path, monkeypatch
) -> None:
    py = f'"{sys.executable}"'
    pass_cmd = f'{py} -c "import sys; sys.exit(0)"'
    repo = _init_project_repo(tmp_path, monkeypatch, "release-flow", test_cmd=pass_cmd)

    # Start feature branch off develop (auto-bootstrapped from main) and make a feat commit
    assert runner.invoke(app, ["git", "start", "feature", "export-csv"]).exit_code == EXIT_OK
    (repo / "export.py").write_text("def export(): return 'csv'\n", encoding="utf-8")
    assert (
        runner.invoke(
            app, ["git", "commit", "--all", "-m", "feat(export): add CSV export"]
        ).exit_code
        == EXIT_OK
    )

    # Merge feature -> develop (auto-routed, runs configured passing test)
    m_feat = runner.invoke(app, ["git", "merge", "--delete-branch", "--json"])
    assert m_feat.exit_code == EXIT_OK, m_feat.output
    m_data = json.loads(m_feat.output)
    assert m_data["target_branch"] == "develop"
    assert m_data["merged"] is True
    assert m_data["deleted_source_branch"] is True

    # Version check sees `feat` commit since v1.0.0 -> recommends minor (1.1.0)
    ver_res = runner.invoke(app, ["git", "version", "--json"])
    assert ver_res.exit_code == EXIT_OK, ver_res.output
    ver_data = json.loads(ver_res.output)
    assert ver_data["current_version"] == "1.0.0"
    assert ver_data["recommended_bump"] == "minor"
    assert ver_data["next_version"] == "1.1.0"
    assert ver_data["next_tag"] == "v1.1.0"

    # Cut pre-release v1.1.0-rc.1 on `develop`
    pre_res = runner.invoke(app, ["git", "release", "--pre", "rc", "--json"])
    assert pre_res.exit_code == EXIT_OK, pre_res.output
    pre_data = json.loads(pre_res.output)
    assert pre_data["tag"] == "v1.1.0-rc.1"
    assert pre_data["target_branch"] == "develop"
    assert pre_data["is_prerelease"] is True
    assert "pyproject.toml" in pre_data["synced_files"]
    assert "package.json" in pre_data["synced_files"]
    assert pre_data["changelog_updated"] is True

    # Unconfirmed production release is blocked cleanly
    unconfirmed = runner.invoke(app, ["git", "release", "--json"])
    assert unconfirmed.exit_code == EXIT_ERROR
    assert any(
        f["code"] == "prod_release_confirmation_required"
        for f in json.loads(unconfirmed.output)["findings"]
    )

    # Dry-run prod release previews v1.1.0 without tagging
    dry = runner.invoke(app, ["git", "release", "--dry-run", "--json"])
    assert dry.exit_code == EXIT_OK, dry.output
    dry_data = json.loads(dry.output)
    assert dry_data["dry_run"] is True
    assert dry_data["tag"] == "v1.1.0"
    assert dry_data["merged_from"] == "develop"

    # Confirmed production release merges develop -> main, syncs manifests + CHANGELOG, tags v1.1.0
    prod_rel = runner.invoke(app, ["git", "release", "--confirm-prod", "--json"])
    assert prod_rel.exit_code == EXIT_OK, prod_rel.output
    prod_data = json.loads(prod_rel.output)
    assert prod_data["tag"] == "v1.1.0"
    assert prod_data["target_branch"] == "main"
    assert prod_data["merged_from"] == "develop"
    assert 'version = "1.1.0"' in (repo / "pyproject.toml").read_text(encoding="utf-8")
    assert '"version": "1.1.0"' in (repo / "package.json").read_text(encoding="utf-8")
    changelog_text = (repo / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [v1.1.0]" in changelog_text
    assert "add CSV export" in changelog_text
    assert "v1.1.0" in _git(repo, "tag", "--list").stdout.splitlines()


def test_merge_guards_prod_confirmation_failing_checks_and_safe_conflict_abort(
    tmp_path: Path, monkeypatch
) -> None:
    py = f'"{sys.executable}"'
    fail_cmd = f'{py} -c "import sys; sys.exit(1)"'
    pass_cmd = f'{py} -c "import sys; sys.exit(0)"'
    repo = _init_project_repo(tmp_path, monkeypatch, "merge-guards", test_cmd=fail_cmd)

    # Create conflicting changes on `develop` vs `feature/conflict`
    assert runner.invoke(app, ["git", "init-branches"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["git", "start", "feature", "conflict"]).exit_code == EXIT_OK
    (repo / "README.md").write_text("# Feature Version\n", encoding="utf-8")
    assert (
        runner.invoke(
            app, ["git", "commit", "--all", "-m", "feat: feature readme change"]
        ).exit_code
        == EXIT_OK
    )

    # Failing `commands.test` blocks merge before any Git merge runs
    blocked_checks = runner.invoke(app, ["git", "merge", "--json"])
    assert blocked_checks.exit_code == EXIT_ERROR
    assert any(
        f["code"] == "pre_merge_checks_failed"
        for f in json.loads(blocked_checks.output)["findings"]
    )

    # Update `develop` with conflicting README edit and enable passing test
    _git(repo, "checkout", "develop")
    assert runner.invoke(app, ["config", "set", "commands.test", pass_cmd]).exit_code == EXIT_OK
    (repo / "README.md").write_text("# Develop Version\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "fix: develop readme change")

    _git(repo, "checkout", "feature/conflict")
    assert runner.invoke(app, ["config", "set", "commands.test", pass_cmd]).exit_code == EXIT_OK
    _git(repo, "add", ".agentic/config.yaml")
    _git(repo, "commit", "-m", "chore: set passing test")

    # Merge hits conflict -> MUST abort cleanly, leave working tree clean, preserve original files
    conflict_res = runner.invoke(app, ["git", "merge", "--json"])
    assert conflict_res.exit_code == EXIT_ERROR
    c_data = json.loads(conflict_res.output)
    assert any(f["code"] == "merge_conflict" for f in c_data["findings"])
    assert "README.md" in c_data["conflicting_files"]
    assert _git(repo, "status", "--porcelain").stdout.strip() == ""
    assert _git(repo, "symbolic-ref", "--short", "HEAD").stdout.strip() == "feature/conflict"
    assert (repo / "README.md").read_text(encoding="utf-8") == "# Feature Version\n"

    # Unconfirmed merge from develop -> main is blocked
    _git(repo, "checkout", "develop")
    prod_blocked = runner.invoke(app, ["git", "merge", "--json"])
    assert prod_blocked.exit_code == EXIT_ERROR
    assert any(
        f["code"] == "prod_merge_confirmation_required"
        for f in json.loads(prod_blocked.output)["findings"]
    )


def test_hotfix_backmerge_local_only_push_guard_and_bare_remote_push(
    tmp_path: Path, monkeypatch
) -> None:
    repo = _init_project_repo(tmp_path, monkeypatch, "hotfix-remote")
    assert runner.invoke(app, ["git", "init-branches"]).exit_code == EXIT_OK

    # Start hotfix off `main` and commit fix
    assert runner.invoke(app, ["git", "start", "hotfix", "urgent-patch"]).exit_code == EXIT_OK
    (repo / "hotfix.txt").write_text("patched\n", encoding="utf-8")
    assert (
        runner.invoke(app, ["git", "commit", "--all", "-m", "fix: urgent prod patch"]).exit_code
        == EXIT_OK
    )

    # Local-only repo blocks `atool git push` with `missing_remote`
    push_fail = runner.invoke(app, ["git", "push", "--json"])
    assert push_fail.exit_code == EXIT_ERROR
    assert any(f["code"] == "missing_remote" for f in json.loads(push_fail.output)["findings"])

    # Merge hotfix -> main with --confirm-prod automatically back-merges into develop
    hf_merge = runner.invoke(app, ["git", "merge", "--confirm-prod", "--delete-branch", "--json"])
    assert hf_merge.exit_code == EXIT_OK, hf_merge.output
    hf_data = json.loads(hf_merge.output)
    assert hf_data["target_branch"] == "main"
    assert hf_data["back_merged_branch"] == "develop"
    assert (repo / "hotfix.txt").is_file()
    _git(repo, "checkout", "develop")
    assert (repo / "hotfix.txt").is_file()

    # Connect a real bare local remote as `origin` -> guarded push & release --push succeed
    bare_remote = tmp_path / "origin.git"
    bare_remote.mkdir()
    _git(bare_remote, "init", "--bare")
    _git(repo, "remote", "add", "origin", str(bare_remote))

    _git(repo, "checkout", "main")
    rel_push = runner.invoke(
        app, ["git", "release", "--confirm-prod", "--push", "--json"]
    )
    assert rel_push.exit_code == EXIT_OK, rel_push.output
    rp_data = json.loads(rel_push.output)
    assert rp_data["tag"] == "v1.0.1"
    assert rp_data["pushed"] is True
    assert "v1.0.1" in _git(bare_remote, "tag", "--list").stdout.splitlines()
