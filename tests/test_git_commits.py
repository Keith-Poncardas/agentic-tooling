"""Tests for FEAT-003: Conventional Commits validation, deterministic suggestion, and pre-commit checks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.cli import app
from agentic_tooling.git_utils import format_conventional_commit, parse_conventional_commit

runner = CliRunner()


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )


def test_conventional_commit_parser_and_formatter_cover_all_core_types() -> None:
    for ctype in ("feat", "fix", "refactor", "docs", "test", "chore", "perf"):
        msg = format_conventional_commit(ctype, f"apply {ctype} change", scope="core")
        parsed = parse_conventional_commit(msg)
        assert parsed.commit_type == ctype
        assert parsed.scope == "core"
        assert parsed.breaking is False

    breaking_msg = format_conventional_commit(
        "feat",
        "replace legacy config schema",
        scope="config",
        breaking=True,
        breaking_note="drop deprecated v0 keys",
    )
    parsed_breaking = parse_conventional_commit(breaking_msg)
    assert parsed_breaking.breaking is True
    assert "BREAKING CHANGE: drop deprecated v0 keys" in parsed_breaking.body

    for bad in ("added new stuff", "FEAT: uppercase", "unknown: invalid type", "feat:", ""):
        try:
            parse_conventional_commit(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected ValueError for invalid commit message: {bad!r}")


def test_git_commit_guards_production_branch_nothing_staged_and_malformed_messages(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    repo = tmp_path / "commit-guards"
    repo.mkdir()
    monkeypatch.chdir(repo)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Test Dev")
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "chore: initial commit")
    assert (
        runner.invoke(
            app, ["init", "--here", "--agent", "antigravity", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: init atool")

    # Direct commit on production branch `main` is blocked by default
    (repo / "prod.txt").write_text("oops\n", encoding="utf-8")
    _git(repo, "add", "prod.txt")
    res_prod = runner.invoke(app, ["git", "commit", "-m", "feat: direct on main", "--json"])
    assert res_prod.exit_code == EXIT_ERROR
    assert any(f["code"] == "on_production_branch" for f in json.loads(res_prod.output)["findings"])

    # Even with --allow-prod, --no-verify is strictly forbidden on production branch
    res_noverify_prod = runner.invoke(
        app,
        ["git", "commit", "-m", "chore: emergency", "--allow-prod", "--no-verify", "--json"],
    )
    assert res_noverify_prod.exit_code == EXIT_ERROR
    assert any(
        f["code"] == "no_verify_blocked_on_prod"
        for f in json.loads(res_noverify_prod.output)["findings"]
    )

    # Clean up and switch to a feature branch
    _git(repo, "reset", "--hard", "HEAD")
    (repo / "prod.txt").unlink(missing_ok=True)
    assert runner.invoke(app, ["git", "start", "feature", "safe-commits"]).exit_code == EXIT_OK

    # Nothing staged fails cleanly
    res_empty = runner.invoke(app, ["git", "commit", "-m", "feat: nothing here", "--json"])
    assert res_empty.exit_code == EXIT_ERROR
    assert any(f["code"] == "nothing_staged" for f in json.loads(res_empty.output)["findings"])

    # Invalid Conventional Commit format rejected cleanly before git commit
    (repo / "demo.py").write_text("print('hi')\n", encoding="utf-8")
    _git(repo, "add", "demo.py")
    res_bad = runner.invoke(app, ["git", "commit", "-m", "wip stuff", "--json"])
    assert res_bad.exit_code == EXIT_ERROR
    assert any(
        f["code"] == "invalid_commit_message" for f in json.loads(res_bad.output)["findings"]
    )


def test_git_commit_pre_commit_checks_auto_suggestion_dry_run_and_local_only_success(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    repo = tmp_path / "commit-flow"
    repo.mkdir()
    monkeypatch.chdir(repo)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "Test Dev")
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "chore: initial commit")
    assert (
        runner.invoke(
            app, ["init", "--here", "--agent", "antigravity", "--no-git", "--non-interactive"]
        ).exit_code
        == EXIT_OK
    )

    py = f'"{sys.executable}"'
    assert (
        runner.invoke(
            app, ["config", "set", "commands.lint", f'{py} -c "import sys; sys.exit(1)"']
        ).exit_code
        == EXIT_OK
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: init atool with failing lint")
    assert runner.invoke(app, ["git", "start", "feature", "billing"]).exit_code == EXIT_OK

    # Failing lint check blocks commit
    (repo / "src").mkdir()
    (repo / "src" / "billing.py").write_text("TOTAL = 1\n", encoding="utf-8")
    res_fail_lint = runner.invoke(
        app,
        ["git", "commit", "--all", "-m", "feat(billing): add invoice total", "--json"],
    )
    assert res_fail_lint.exit_code == EXIT_ERROR
    fail_data = json.loads(res_fail_lint.output)
    assert any(f["code"] == "pre_commit_checks_failed" for f in fail_data["findings"])

    # --no-verify bypasses lint on non-production feature branch in local-only repo
    res_bypass = runner.invoke(
        app,
        [
            "git",
            "commit",
            "--type",
            "feat",
            "--scope",
            "billing",
            "--description",
            "add invoice total",
            "--no-verify",
            "--json",
        ],
    )
    assert res_bypass.exit_code == EXIT_OK, res_bypass.output
    bypass_data = json.loads(res_bypass.output)
    assert bypass_data["commit_sha"]
    assert bypass_data["workflow_mode"] == "local-only"
    assert bypass_data["commit_message"] == "feat(billing): add invoice total"

    # Switch lint to passing command and test --dry-run + --auto deterministic suggestion
    assert (
        runner.invoke(
            app, ["config", "set", "commands.lint", f'{py} -c "import sys; sys.exit(0)"']
        ).exit_code
        == EXIT_OK
    )
    _git(repo, "add", ".agentic/config.yaml")
    assert (
        runner.invoke(app, ["git", "commit", "-m", "chore: enable passing lint", "--json"]).exit_code
        == EXIT_OK
    )

    (repo / "tests").mkdir()
    (repo / "tests" / "test_billing.py").write_text("def test_ok(): assert True\n", encoding="utf-8")
    head_before = _git(repo, "rev-parse", "HEAD").stdout.strip()

    res_dry = runner.invoke(app, ["git", "commit", "--all", "--auto", "--dry-run", "--json"])
    assert res_dry.exit_code == EXIT_OK, res_dry.output
    dry_data = json.loads(res_dry.output)
    assert dry_data["dry_run"] is True
    assert dry_data["commit_type"] == "test"
    assert _git(repo, "rev-parse", "HEAD").stdout.strip() == head_before

    # Real --auto commit creates a valid test(...) commit locally
    res_auto = runner.invoke(app, ["git", "commit", "--all", "--auto", "--json"])
    assert res_auto.exit_code == EXIT_OK, res_auto.output
    auto_data = json.loads(res_auto.output)
    assert auto_data["commit_type"] == "test"
    assert auto_data["commit_sha"]
    assert _git(repo, "rev-parse", "HEAD").stdout.strip() != head_before
