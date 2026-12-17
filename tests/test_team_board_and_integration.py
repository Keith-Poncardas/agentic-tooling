"""Tests for FEAT-009: extended Team Mode integration lifecycle, board, developer views, and brief digest."""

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


def _write_verified_spec(paths: ProjectPaths, spec_id: str) -> Path:
    spec_dir = paths.find_spec_dir(spec_id)
    assert spec_dir is not None
    (spec_dir / "spec.md").write_text(
        f"---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n# {spec_id}\n\n## Open Questions & Ambiguities\nNone.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["approve", "spec", spec_id, "--json"]).exit_code == EXIT_OK
    (spec_dir / "verification.md").write_text(
        f"# Verification: {spec_id}\n- [x] Verified in isolation\n",
        encoding="utf-8",
        newline="\n",
    )
    return spec_dir


def _write_integration_doc(spec_dir: Path, checked: bool = True) -> Path:
    box = "x" if checked else " "
    p = spec_dir / "integration.md"
    p.write_text(
        f"# Integration Verification\n- [{box}] Contract compatibility verified\n- [{box}] Integration tests pass\n",
        encoding="utf-8",
        newline="\n",
    )
    return p


def _setup_board_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str = "board-proj") -> ProjectPaths:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        ["init", name, "--team", "--team-preset", "standard", "--agent", "antigravity", "--no-git", "--no-db", "--no-design", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / name
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)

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

    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Context\n\nApp.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["approve", "project-context", "--json"]).exit_code == EXIT_OK

    # FEAT-001 (Auth), FEAT-002 (Users depends on FEAT-001), FEAT-003 (Standalone Docs), FEAT-004 (Shared UI)
    assert runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Auth", "--json"]).exit_code == EXIT_OK
    assert (
        runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", "Users", "--depends-on", "FEAT-001", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Standalone Docs", "--json"]).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Shared UI", "--json"]).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["approve", "roadmap", "--json"]).exit_code == EXIT_OK

    # Shared contract auth-api approved
    assert (
        runner.invoke(app, ["team", "contract", "new", "auth-api", "--owner", "dev-a", "--json"]).exit_code
        == EXIT_OK
    )
    c_path = paths.team_contracts_dir / "auth-api.md"
    meta, body = parse_frontmatter(c_path.read_text(encoding="utf-8"))
    clean = body.replace(
        "- [ ] Finalize exact interface payloads, error cases, and compatibility guarantees before approving this contract.",
        "None — all ambiguities resolved.",
    )
    c_path.write_text(render_frontmatter(meta, clean), encoding="utf-8", newline="\n")
    assert runner.invoke(app, ["approve", "contract", "auth-api", "--json"]).exit_code == EXIT_OK

    arch = starter_architecture_map_data()
    arch["shared_resources"] = [
        {
            "id": "ui-kit",
            "kind": "component",
            "name": "UI Kit",
            "owner": "plat",
            "foundation_spec": "FEAT-004",
            "paths": ["src/shared/ui/**"],
        }
    ]
    save_architecture_map(paths, arch)
    assert runner.invoke(app, ["approve", "architecture-map", "--json"]).exit_code == EXIT_OK

    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-001", "--owner", "dev-a", "--path", "src/auth/**", "--provides", "auth-api", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            [
                "team",
                "assign",
                "FEAT-002",
                "--owner",
                "dev-b",
                "--path",
                "src/users/**",
                "--consumes",
                "auth-api",
                "--integration-point",
                "Validate auth middleware with FEAT-001",
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-003", "--owner", "plat", "--path", "docs/guides/**", "--json"],
        ).exit_code
        == EXIT_OK
    )
    return paths


def test_team_integration_lifecycle_auto_routing_and_gates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_board_project(tmp_path, monkeypatch, name="integrate-proj")

    # Configure a fast passing test command
    py = sys.executable
    assert (
        runner.invoke(
            app, ["config", "set", "commands.test", f'"{py}" -c "print(1)"', "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )

    # Start FEAT-001 (dev-a), FEAT-002 (dev-b, contract-first parallel!), FEAT-003 (plat standalone)
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "start", "FEAT-002", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "start", "FEAT-003", "--json"]).exit_code == EXIT_OK

    s1_dir = _write_verified_spec(paths, "FEAT-001")
    s2_dir = _write_verified_spec(paths, "FEAT-002")
    _write_verified_spec(paths, "FEAT-003")

    # Standalone FEAT-003 completes directly to IMPLEMENTED
    c3 = runner.invoke(app, ["roadmap", "complete", "FEAT-003", "--json"])
    assert c3.exit_code == EXIT_OK, c3.output
    assert json.loads(c3.output)["spec_status"] == "IMPLEMENTED"

    # Connected FEAT-001 & FEAT-002 auto-route to PENDING INTEGRATION
    c1 = runner.invoke(app, ["roadmap", "complete", "FEAT-001", "--json"])
    assert c1.exit_code == EXIT_OK, c1.output
    assert json.loads(c1.output)["spec_status"] == "PENDING INTEGRATION"

    c2 = runner.invoke(app, ["roadmap", "complete", "FEAT-002", "--json"])
    assert c2.exit_code == EXIT_OK, c2.output
    assert json.loads(c2.output)["spec_status"] == "PENDING INTEGRATION"
    # Phase stays IN PROGRESS while specs are PENDING INTEGRATION
    assert json.loads(c2.output)["phase_status"] == "IN PROGRESS"

    # ROADMAP.md renders Team Mode integration rows once present
    rm_text = paths.roadmap_md_file.read_text(encoding="utf-8")
    assert "PENDING INTEGRATION" in rm_text
    assert "INTEGRATION COMPLETED" in rm_text

    # Integrating FEAT-002 fails while upstream FEAT-001 is still PENDING INTEGRATION
    _write_integration_doc(s2_dir, checked=True)
    i2_blocked = runner.invoke(app, ["team", "integrate", "FEAT-002", "--json"])
    assert i2_blocked.exit_code == EXIT_ERROR
    assert "FEAT-001" in i2_blocked.output

    # Integrating FEAT-001 fails without integration.md or with unchecked boxes
    assert runner.invoke(app, ["team", "integrate", "FEAT-001", "--json"]).exit_code == EXIT_ERROR
    _write_integration_doc(s1_dir, checked=False)
    assert runner.invoke(app, ["team", "integrate", "FEAT-001", "--json"]).exit_code == EXIT_ERROR

    # Check off integration.md -> FEAT-001 integrates cleanly!
    _write_integration_doc(s1_dir, checked=True)
    i1 = runner.invoke(app, ["team", "integrate", "FEAT-001", "--json"])
    assert i1.exit_code == EXIT_OK, i1.output
    assert json.loads(i1.output)["spec_status"] == "INTEGRATION COMPLETED"
    assert paths.team_board_file.is_file()
    assert b"\r\n" not in paths.team_board_file.read_bytes()

    # Mutate contract -> FEAT-002 integration blocked by upstream contract drift!
    c_path = paths.team_contracts_dir / "auth-api.md"
    c_meta, c_body = parse_frontmatter(c_path.read_text(encoding="utf-8"))
    c_path.write_text(render_frontmatter(c_meta, c_body + "\nBreaking drift.\n"), encoding="utf-8", newline="\n")
    i2_drift = runner.invoke(app, ["team", "integrate", "FEAT-002", "--json"])
    assert i2_drift.exit_code == EXIT_ERROR
    assert "drift" in i2_drift.output.lower()

    # Re-approve spec with updated contract hash + failing verify blocks integration
    assert runner.invoke(app, ["approve", "spec", "FEAT-002", "--json"]).exit_code == EXIT_OK
    assert (
        runner.invoke(
            app, ["config", "set", "commands.test", f'"{py}" -c "import sys; sys.exit(1)"', "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )
    i2_fail_verify = runner.invoke(app, ["team", "integrate", "FEAT-002", "--json"])
    assert i2_fail_verify.exit_code == EXIT_ERROR

    # Restore passing verify -> FEAT-002 marks INTEGRATION COMPLETED!
    assert (
        runner.invoke(
            app, ["config", "set", "commands.test", f'"{py}" -c "print(1)"', "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )
    i2_ok = runner.invoke(app, ["team", "integrate", "FEAT-002", "--json"])
    assert i2_ok.exit_code == EXIT_OK, i2_ok.output
    assert json.loads(i2_ok.output)["spec_status"] == "INTEGRATION COMPLETED"


def test_team_board_developer_views_and_brief_team_vs_individual(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_board_project(tmp_path, monkeypatch, name="views-proj")

    # Block FEAT-004 so all key states appear on the board
    assert (
        runner.invoke(
            app, ["roadmap", "block", "FEAT-004", "--reason", "Awaiting design tokens", "--json"]
        ).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)

    # `atool team board --json` renders BOARD.md and reports all 6 states + shared resources
    r_board = runner.invoke(app, ["team", "board", "--json"])
    assert r_board.exit_code == EXIT_OK, r_board.output
    board = json.loads(r_board.output)
    assert board["board_path"] == "docs/team/BOARD.md"
    assert paths.team_board_file.is_file()
    assert b"\r\n" not in paths.team_board_file.read_bytes()
    assert board["status_counts"]["IN PROGRESS"] == 1
    assert board["status_counts"]["BLOCKED"] == 1
    assert board["status_counts"]["PLANNED"] == 2
    assert board["shared_resources"][0]["id"] == "ui-kit"
    assert board["shared_resources"][0]["available_for_use"] is False

    # Filter board by owner
    r_filt = runner.invoke(app, ["team", "board", "--no-render", "--owner", "dev-b", "--json"])
    assert r_filt.exit_code == EXIT_OK
    assert [f["spec_id"] for f in json.loads(r_filt.output)["features"]] == ["FEAT-002"]

    # `atool team my-work` unresolved -> exit 2; explicit `--dev dev-b` -> exit 0 with assignments/contracts/shared
    assert runner.invoke(app, ["team", "my-work", "--json"]).exit_code == EXIT_WARN
    r_mw = runner.invoke(app, ["team", "my-work", "--dev", "dev-b", "--json"])
    assert r_mw.exit_code == EXIT_OK, r_mw.output
    mw = json.loads(r_mw.output)
    assert mw["developer"]["id"] == "dev-b"
    assert [f["spec_id"] for f in mw["assigned_features"]] == ["FEAT-002"]
    assert mw["assigned_features"][0]["can_start"] is True
    assert [c["id"] for c in mw["relevant_contracts"]] == ["auth-api"]
    assert [s["id"] for s in mw["available_shared_resources"]] == ["ui-kit"]

    # `atool brief --json` in Team Mode includes `team` digest & docs/team/* in recommended_read_order
    r_brief_team = runner.invoke(app, ["brief", "--json"])
    assert r_brief_team.exit_code == EXIT_OK, r_brief_team.output
    brief_team = json.loads(r_brief_team.output)
    assert "team" in brief_team
    assert brief_team["team"]["roster_count"] == 3
    assert brief_team["team"]["contracts_summary"]["approved"] == 1
    assert "docs/team/BOARD.md" in brief_team["recommended_read_order"]
    assert "docs/team/architecture-map.yaml" in brief_team["recommended_read_order"]

    # Individual Mode: `atool brief --json` omits `team` and `roadmap complete` goes straight to IMPLEMENTED
    monkeypatch.setenv("ATOOL_DEVELOPER", "plat")
    assert runner.invoke(app, ["team", "mode", "individual", "--no-sync", "--json"]).exit_code == EXIT_OK
    brief_ind = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert "team" not in brief_ind
    assert "docs/team/BOARD.md" not in brief_ind["recommended_read_order"]

    _write_verified_spec(paths, "FEAT-001")
    c1_ind = runner.invoke(app, ["roadmap", "complete", "FEAT-001", "--json"])
    assert c1_ind.exit_code == EXIT_OK, c1_ind.output
    assert json.loads(c1_ind.output)["spec_status"] == "IMPLEMENTED"
    assert "PENDING INTEGRATION" not in paths.roadmap_md_file.read_text(encoding="utf-8")
