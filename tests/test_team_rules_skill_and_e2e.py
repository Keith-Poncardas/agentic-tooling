"""Tests for FEAT-010: dynamic team-workflow adapter rules, /agentic-team skill, and 3-dev E2E lifecycle."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.cli import app
from agentic_tooling.frontmatter import parse_frontmatter, render_frontmatter
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.team_boundaries import save_architecture_map, starter_architecture_map_data

runner = CliRunner()


def test_dynamic_team_workflow_rule_compiles_across_all_adapters_and_prunes_in_individual_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "team-rules-app",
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
    root = tmp_path / "team-rules-app"
    monkeypatch.chdir(root)

    # Individual Mode default: zero dynamic team-workflow rules, while /agentic-team skill compiles cleanly
    assert not (root / ".agents" / "rules" / "team-workflow.md").exists()
    assert not (root / ".cursor" / "rules" / "team-workflow.mdc").exists()
    assert "team-workflow" not in (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "team-workflow" not in (root / "CLAUDE.md").read_text(encoding="utf-8")

    # /agentic-team compiles cleanly across adapters with Unix LF
    agy_skill = root / ".agents" / "skills" / "agentic-team" / "SKILL.md"
    agy_wf = root / ".agents" / "workflows" / "agentic-team.md"
    claude_skill = root / ".claude" / "skills" / "agentic-team" / "SKILL.md"
    cursor_cmd = root / ".cursor" / "commands" / "agentic-team.md"
    copilot_prompt = root / ".github" / "prompts" / "agentic-team.prompt.md"
    gemini_toml = root / ".gemini" / "commands" / "agentic-team.toml"
    for p in (agy_skill, agy_wf, claude_skill, cursor_cmd, copilot_prompt, gemini_toml):
        assert p.is_file(), f"Missing compiled /agentic-team output: {p}"
        assert b"\r\n" not in p.read_bytes(), f"CRLF detected in {p}"

    # Enable Team Mode -> dynamic team-workflow rule compiles across all 6 adapters
    init_res = runner.invoke(app, ["team", "init", "--no-seed-git", "--json"])
    assert init_res.exit_code == EXIT_OK, init_res.output

    agy_rule = root / ".agents" / "rules" / "team-workflow.md"
    cursor_rule = root / ".cursor" / "rules" / "team-workflow.mdc"
    assert agy_rule.is_file()
    assert cursor_rule.is_file()
    assert b"\r\n" not in agy_rule.read_bytes()
    assert b"\r\n" not in cursor_rule.read_bytes()
    for shared_doc in (
        root / "AGENTS.md",
        root / "CLAUDE.md",
        root / "GEMINI.md",
        root / ".github" / "copilot-instructions.md",
    ):
        text = shared_doc.read_text(encoding="utf-8")
        assert "team-workflow" in text
        assert "Mandatory Team Governance & Safeguards" in text
        assert "Feature Access != Feature Authorization" in text

    # Switch back to Individual Mode -> dynamic team-workflow rule files are pruned cleanly
    back = runner.invoke(app, ["team", "mode", "individual", "--json"])
    assert back.exit_code == EXIT_OK, back.output
    assert not agy_rule.exists()
    assert not cursor_rule.exists()
    assert "Mandatory Team Governance & Safeguards" not in (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "Mandatory Team Governance & Safeguards" not in (root / "CLAUDE.md").read_text(encoding="utf-8")


def test_full_three_developer_team_mode_lifecycle_e2e(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "collab-e2e",
            "--team",
            "--team-preset",
            "standard",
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
    root = tmp_path / "collab-e2e"
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)

    # Dynamic team-workflow rule was compiled directly on `atool init --team`
    assert (root / ".agents" / "rules" / "team-workflow.md").is_file()

    # Configure fast passing test check
    py = sys.executable
    assert (
        runner.invoke(
            app, ["config", "set", "commands.test", f'"{py}" -c "print(1)"', "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )

    # 1. Roster setup (3 developers; plat acts as Lead / shared-resource owner under fail-closed authz)
    assert (
        runner.invoke(
            app,
            ["team", "member", "add", "plat", "--name", "Priya", "--role", "lead", "--email", "priya@example.com", "--json"],
        ).exit_code
        == EXIT_OK
    )
    monkeypatch.setenv("ATOOL_DEVELOPER", "plat")
    for args in (
        ["team", "member", "add", "dev-a", "--name", "Alice", "--role", "developer", "--email", "alice@example.com", "--json"],
        ["team", "member", "add", "dev-b", "--name", "Bob", "--role", "developer", "--email", "bob@example.com", "--json"],
    ):
        assert runner.invoke(app, args).exit_code == EXIT_OK

    # Approve project-context & seed roadmap with 3 features
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Context\n\nCollab App.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["approve", "project-context", "--json"]).exit_code == EXIT_OK

    assert (
        runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Shared Core", "--json"]).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Authentication", "--json"]).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", "User Management", "--depends-on", "FEAT-002", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["approve", "roadmap", "--json"]).exit_code == EXIT_OK

    # 2. Architectural boundary map + cross-feature contract
    assert (
        runner.invoke(
            app,
            ["team", "contract", "new", "auth-api", "--owner", "dev-a", "--provider", "auth", "--consumer", "users", "--json"],
        ).exit_code
        == EXIT_OK
    )
    c_path = paths.team_contracts_dir / "auth-api.md"
    c_meta, c_body = parse_frontmatter(c_path.read_text(encoding="utf-8"))
    c_path.write_text(
        render_frontmatter(
            c_meta,
            c_body.replace(
                "- [ ] Finalize exact interface payloads, error cases, and compatibility guarantees before approving this contract.",
                "None — all ambiguities resolved.",
            ),
        ),
        encoding="utf-8",
        newline="\n",
    )

    arch = starter_architecture_map_data()
    arch["modules"] = [
        {
            "id": "auth",
            "name": "Authentication",
            "owner": "dev-a",
            "paths": ["src/auth/**"],
            "db_schemas": ["sessions"],
            "provides_contracts": ["auth-api"],
        },
        {
            "id": "users",
            "name": "User Management",
            "owner": "dev-b",
            "paths": ["src/users/**"],
            "db_schemas": ["users"],
            "consumes_contracts": ["auth-api"],
        },
    ]
    arch["shared_resources"] = [
        {
            "id": "core-utils",
            "kind": "utility",
            "name": "Shared Core Utilities",
            "owner": "plat",
            "foundation_spec": "FEAT-001",
            "paths": ["src/shared/core/**"],
        }
    ]
    save_architecture_map(paths, arch)
    assert runner.invoke(app, ["approve", "architecture-map", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["approve", "contract", "auth-api", "--json"]).exit_code == EXIT_OK

    # 3. Assign specs conflict-free
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-001", "--owner", "plat", "--path", "src/shared/core/**", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-002", "--owner", "dev-a", "--module", "auth", "--shared", "core-utils", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-003", "--owner", "dev-b", "--module", "users", "--shared", "core-utils", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["team", "validate", "--json"]).exit_code == EXIT_OK

    # 4. Complete foundation spec FEAT-001 first so shared resource unlocks
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK
    s1 = paths.find_spec_dir("FEAT-001")
    assert s1 is not None
    (s1 / "spec.md").write_text("---\nartifact: spec\nstatus: draft\nversion: 1\n---\n# FEAT-001\n", encoding="utf-8", newline="\n")
    assert runner.invoke(app, ["approve", "spec", "FEAT-001", "--json"]).exit_code == EXIT_OK
    (s1 / "verification.md").write_text("# Verify\n- [x] Shared core implemented\n", encoding="utf-8", newline="\n")
    c1 = runner.invoke(app, ["roadmap", "complete", "FEAT-001", "--json"])
    assert c1.exit_code == EXIT_OK
    assert json.loads(c1.output)["spec_status"] == "IMPLEMENTED"

    # 5. Contract-first parallel execution: dev-a (FEAT-002) and dev-b (FEAT-003) start concurrently!
    assert runner.invoke(app, ["team", "deps", "FEAT-003", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "start", "FEAT-002", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "start", "FEAT-003", "--json"]).exit_code == EXIT_OK

    # Boundary guard catches dev-b touching dev-a's auth file (exit 2 in dev, exit 1 in verify)
    assert (
        runner.invoke(app, ["team", "check", "FEAT-003", "--file", "src/auth/token.py", "--context", "dev", "--json"]).exit_code
        == EXIT_WARN
    )
    assert (
        runner.invoke(app, ["team", "check", "FEAT-003", "--file", "src/auth/token.py", "--context", "verify", "--json"]).exit_code
        == EXIT_ERROR
    )
    assert (
        runner.invoke(app, ["team", "check", "FEAT-003", "--file", "src/users/service.py", "--context", "verify", "--json"]).exit_code
        == EXIT_OK
    )

    # 6. Verify both -> PENDING INTEGRATION -> integration.md -> INTEGRATION COMPLETED
    for sid in ("FEAT-002", "FEAT-003"):
        sdir = paths.find_spec_dir(sid)
        assert sdir is not None
        (sdir / "spec.md").write_text(f"---\nartifact: spec\nstatus: draft\nversion: 1\n---\n# {sid}\n", encoding="utf-8", newline="\n")
        assert runner.invoke(app, ["approve", "spec", sid, "--json"]).exit_code == EXIT_OK
        (sdir / "verification.md").write_text(f"# Verify {sid}\n- [x] Passed\n", encoding="utf-8", newline="\n")
        comp = runner.invoke(app, ["roadmap", "complete", sid, "--json"])
        assert comp.exit_code == EXIT_OK
        assert json.loads(comp.output)["spec_status"] == "PENDING INTEGRATION"
        (sdir / "integration.md").write_text(f"# Integration {sid}\n- [x] Contract verified\n", encoding="utf-8", newline="\n")

    assert runner.invoke(app, ["team", "integrate", "FEAT-002", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["team", "integrate", "FEAT-003", "--json"]).exit_code == EXIT_OK

    # 7. Final board, developer view & brief checks
    board = json.loads(runner.invoke(app, ["team", "board", "--json"]).output)
    assert board["status_counts"]["IMPLEMENTED"] == 1
    assert board["status_counts"]["INTEGRATION COMPLETED"] == 2
    assert paths.team_board_file.is_file()
    mw = json.loads(runner.invoke(app, ["team", "my-work", "--dev", "dev-b", "--json"]).output)
    assert mw["assigned_features"][0]["status"] == "INTEGRATION COMPLETED"
    brief = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert brief["team"]["status_counts"]["INTEGRATION COMPLETED"] == 2
