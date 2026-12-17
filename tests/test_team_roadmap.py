"""Tests for FEAT-020: Team-oriented roadmap engine, collaborative metadata, and role-filtered views."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.roadmap import RoadmapError, validate_roadmap_data

runner = CliRunner()


def _init_team_workspace(
    tmp_path: Path,
    monkeypatch,
    name: str = "team-rm",
    *,
    preset: str = "lite",
) -> Path:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    res = runner.invoke(
        app,
        [
            "init",
            name,
            "--mode",
            "team",
            "--team-preset",
            preset,
            "--no-git",
            "--non-interactive",
        ],
    )
    assert res.exit_code == 0, res.output
    root = tmp_path / name
    monkeypatch.chdir(root)

    # Bootstrap 1 Lead + 2 Developers
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "keith",
                "--name",
                "Keith Poncardas",
                "--role",
                "lead",
                "--email",
                "keith@example.com",
                "--responsibilities",
                "Architecture, shared foundations, and roadmap governance",
            ],
        ).exit_code
        == 0
    )
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "john",
                "--name",
                "John Doe",
                "--role",
                "developer",
                "--email",
                "john@example.com",
                "--responsibilities",
                "Authentication and user profile features",
            ],
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "maria",
                "--name",
                "Maria Santos",
                "--role",
                "developer",
                "--email",
                "maria@example.com",
                "--responsibilities",
                "Analytics dashboard and reporting",
            ],
        ).exit_code
        == 0
    )
    return root


def _write_collaborative_roadmap(paths: ProjectPaths) -> None:
    roadmap = {
        "metadata": {
            "artifact": "roadmap",
            "status": "approved",
            "version": 1,
            "updated_at": "2026-12-17T00:00:00Z",
        },
        "phases": [
            {
                "id": "PHASE-1",
                "title": "Collaborative Delivery",
                "milestone": "Core platform plus parallel feature tracks",
                "status": "PLANNED",
                "specs": [
                    {
                        "id": "P1-S1",
                        "slug": "core-foundation",
                        "title": "Core API Foundation",
                        "objective": "Establish shared API router and auth middleware.",
                        "owner": "keith",
                        "priority": "critical",
                        "coordination": "independent",
                        "parallelizable": True,
                        "depends_on": [],
                        "acceptance_criteria": ["Core router boots cleanly"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S3",
                        "slug": "profile-settings",
                        "title": "User Profile Settings",
                        "objective": "Allow users to edit display name and preferences.",
                        "owner": "john",
                        "priority": "low",
                        "coordination": "independent",
                        "parallelizable": True,
                        "depends_on": [],
                        "acceptance_criteria": ["Profile settings persist"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S2",
                        "slug": "user-login",
                        "title": "User Login Flow",
                        "objective": "Implement email/password login and session tokens.",
                        "owner": "john",
                        "priority": "high",
                        "coordination": "independent",
                        "parallelizable": True,
                        "conflict_risks": [
                            "Touches src/app/router.py — keep route registration isolated"
                        ],
                        "depends_on": [],
                        "acceptance_criteria": ["Users can log in"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S4",
                        "slug": "analytics-dashboard",
                        "title": "Analytics Dashboard",
                        "objective": "Build metrics dashboard consuming Core API endpoints.",
                        "owner": "maria",
                        "priority": "medium",
                        "coordination": "coordinated",
                        "parallelizable": False,
                        "coordination_notes": "Coordinate auth middleware and API contract with keith.",
                        "depends_on": ["P1-S1"],
                        "acceptance_criteria": ["Dashboard renders live metrics"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S5",
                        "slug": "audit-export",
                        "title": "Audit Log CSV Export",
                        "objective": "Export compliance events to CSV.",
                        "priority": "high",
                        "depends_on": [],
                        "acceptance_criteria": ["CSV export downloads cleanly"],
                        "status": "PLANNED",
                    },
                ],
            }
        ],
    }
    paths.roadmap_yaml_file.parent.mkdir(parents=True, exist_ok=True)
    paths.roadmap_yaml_file.write_text(
        yaml.safe_dump(roadmap, sort_keys=False), encoding="utf-8", newline="\n"
    )


def test_collaborative_roadmap_schema_validation(tmp_path: Path, monkeypatch) -> None:
    root = _init_team_workspace(tmp_path, monkeypatch, "rm-schema")
    paths = ProjectPaths(root)
    _write_collaborative_roadmap(paths)

    valid_res = runner.invoke(app, ["roadmap", "validate", "--json"])
    assert valid_res.exit_code == 0, valid_res.output
    assert json.loads(valid_res.output)["spec_count"] == 5

    # Unknown owner in Team Mode must fail `atool roadmap validate`
    raw = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
    raw["phases"][0]["specs"][0]["owner"] = "ghost-dev"
    paths.roadmap_yaml_file.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    bad_owner = runner.invoke(app, ["roadmap", "validate", "--json"])
    assert bad_owner.exit_code == 1
    assert "ghost-dev" in bad_owner.output

    # Direct schema validation checks for priority, coordination, parallelizable, conflict_risks
    base_spec = {"id": "S1", "title": "Spec", "depends_on": [], "status": "PLANNED"}
    for bad_fields, expected in [
        ({"priority": "urgent"}, "Invalid priority"),
        ({"coordination": "manual"}, "Invalid coordination"),
        ({"parallelizable": "yes"}, "must be a boolean"),
        ({"conflict_risks": "single string"}, "must be a list of strings"),
        ({"owner": "Invalid Owner!"}, "invalid owner"),
    ]:
        data = {
            "metadata": {"artifact": "roadmap", "status": "draft", "version": 1},
            "phases": [{"id": "P1", "title": "P1", "specs": [{**base_spec, **bad_fields}]}],
        }
        try:
            validate_roadmap_data(data)
        except RoadmapError as exc:
            assert expected in str(exc)
        else:
            raise AssertionError(f"Expected RoadmapError for {bad_fields}")


def test_owner_sync_and_lite_parallel_start(tmp_path: Path, monkeypatch) -> None:
    root = _init_team_workspace(tmp_path, monkeypatch, "rm-sync", preset="lite")
    paths = ProjectPaths(root)
    _write_collaborative_roadmap(paths)

    # `atool team assign` updates both docs/team/features/P1-S5.yaml and roadmap.yaml owner
    assign_res = runner.invoke(
        app,
        ["team", "assign", "P1-S5", "--owner", "maria", "--path", "src/export/**", "--json"],
    )
    assert assign_res.exit_code == 0, assign_res.output
    assert (paths.team_features_dir / "P1-S5.yaml").is_file()
    rm_after_assign = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
    p1_s5 = next(s for s in rm_after_assign["phases"][0]["specs"] if s["id"] == "P1-S5")
    assert p1_s5["owner"] == "maria"
    assert "P1-S5" in paths.roadmap_md_file.read_text(encoding="utf-8")

    # `atool team unassign` removes feature file and clears owner in roadmap.yaml
    unassign_res = runner.invoke(app, ["team", "unassign", "P1-S5", "--json"])
    assert unassign_res.exit_code == 0, unassign_res.output
    assert not (paths.team_features_dir / "P1-S5.yaml").is_file()
    rm_after_unassign = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
    p1_s5_after = next(s for s in rm_after_unassign["phases"][0]["specs"] if s["id"] == "P1-S5")
    assert "owner" not in p1_s5_after

    # `atool roadmap add --owner` persists collaborative fields and creates isolated feature assignment
    add_res = runner.invoke(
        app,
        [
            "roadmap",
            "add",
            "--kind",
            "feature",
            "--title",
            "Webhook Notifications",
            "--objective",
            "Send outbound webhook events on state changes",
            "--owner",
            "maria",
            "--priority",
            "high",
            "--coordination",
            "coordinated",
            "--parallelizable",
            "--coordination-notes",
            "Sync webhook payload schema with keith",
            "--conflict-risk",
            "Touches shared event dispatcher",
            "--json",
        ],
    )
    assert add_res.exit_code == 0, add_res.output
    added_id = json.loads(add_res.output)["spec_id"]
    assert (paths.team_features_dir / f"{added_id}.yaml").is_file()
    rm_after_add = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
    added_spec = next(
        s
        for ph in rm_after_add["phases"]
        for s in ph["specs"]
        if s["id"] == added_id
    )
    assert added_spec["owner"] == "maria"
    assert added_spec["priority"] == "high"
    assert added_spec["coordination"] == "coordinated"
    assert added_spec["parallelizable"] is True
    assert added_spec["coordination_notes"] == "Sync webhook payload schema with keith"
    assert added_spec["conflict_risks"] == ["Touches shared event dispatcher"]

    # Lite preset parallel execution across distinct owners declared in roadmap.yaml (without features/*.yaml)
    start_lead = runner.invoke(app, ["roadmap", "start", "P1-S1", "--json"])
    assert start_lead.exit_code == 0, start_lead.output
    monkeypatch.setenv("ATOOL_DEVELOPER", "john")
    start_dev = runner.invoke(app, ["roadmap", "start", "P1-S2", "--json"])
    assert start_dev.exit_code == 0, start_dev.output


def test_team_vs_individual_roadmap_markdown_rendering(tmp_path: Path, monkeypatch) -> None:
    # 1. Individual Mode must produce zero team noise
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(app, ["init", "solo-rm", "--no-git", "--non-interactive"]).exit_code == 0
    )
    solo_root = tmp_path / "solo-rm"
    solo_paths = ProjectPaths(solo_root)
    monkeypatch.chdir(solo_root)
    _write_collaborative_roadmap(solo_paths)
    assert runner.invoke(app, ["roadmap", "render"]).exit_code == 0
    solo_md = solo_paths.roadmap_md_file.read_text(encoding="utf-8")
    assert "## Team Ownership & Responsibilities" not in solo_md
    assert "## Coordination & Conflict Risk Map" not in solo_md
    assert "- **Priority:** `critical`" in solo_md

    # 2. Team Mode renders Lead + per-Developer sections, unassigned backlog, coordination & conflict risks
    team_root = _init_team_workspace(tmp_path, monkeypatch, "team-render", preset="standard")
    team_paths = ProjectPaths(team_root)
    _write_collaborative_roadmap(team_paths)

    # Declare a shared resource in architecture-map and assign two specs using it to test auto conflict detection
    arch = {
        "metadata": {"artifact": "architecture-map", "status": "approved", "version": 1},
        "modules": [],
        "shared_resources": [
            {
                "id": "ui-shell",
                "kind": "component",
                "name": "UI Shell",
                "owner": "keith",
                "paths": ["src/shared/shell/**"],
            }
        ],
    }
    team_paths.team_architecture_map_file.write_text(
        yaml.safe_dump(arch, sort_keys=False), encoding="utf-8"
    )
    assert (
        runner.invoke(
            app,
            [
                "team",
                "assign",
                "P1-S2",
                "--owner",
                "john",
                "--path",
                "src/auth/**",
                "--shared",
                "ui-shell",
            ],
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app,
            [
                "team",
                "assign",
                "P1-S4",
                "--owner",
                "maria",
                "--path",
                "src/analytics/**",
                "--shared",
                "ui-shell",
            ],
        ).exit_code
        == 0
    )

    render_res = runner.invoke(app, ["roadmap", "render", "--json"])
    assert render_res.exit_code == 0, render_res.output
    team_md = team_paths.roadmap_md_file.read_text(encoding="utf-8")

    assert "- **Workflow Mode:** `team` (preset: `standard`)" in team_md
    assert "## Team Ownership & Responsibilities" in team_md
    assert "### Lead Developer Responsibilities" in team_md
    assert "Keith Poncardas" in team_md
    assert "### Developer Assignments" in team_md
    assert "#### John Doe (`john`, `developer`)" in team_md
    assert "#### Maria Santos (`maria`, `developer`)" in team_md
    assert "### Unassigned Backlog (Lead Triage Required)" in team_md
    assert "`P1-S5`" in team_md
    assert "## Coordination & Conflict Risk Map" in team_md
    assert "### Independent / Parallelizable Tasks" in team_md
    assert "### Tasks Requiring Coordination" in team_md
    assert "### Potential Concurrent Conflict Risks" in team_md
    assert "Touches src/app/router.py" in team_md
    assert "Shares resource `ui-shell` concurrently" in team_md
    assert "- **Execution Mode:** `coordinated` (parallelizable: `no`)" in team_md


def test_role_filtered_roadmap_next_my_work_and_brief(tmp_path: Path, monkeypatch) -> None:
    root = _init_team_workspace(tmp_path, monkeypatch, "rm-roles", preset="lite")
    paths = ProjectPaths(root)
    _write_collaborative_roadmap(paths)

    # 1. Developer John: sees ONLY his own assigned ready specs, priority-sorted (P1-S2 high before P1-S3 low)
    monkeypatch.setenv("ATOOL_DEVELOPER", "john")
    john_next_res = runner.invoke(app, ["roadmap", "next", "--json"])
    assert john_next_res.exit_code == 0, john_next_res.output
    john_next = json.loads(john_next_res.output)
    assert john_next["role"] == "developer"
    assert john_next["is_lead"] is False
    assert john_next["next"]["id"] == "P1-S2"
    assert [s["id"] for s in john_next["eligible"]] == ["P1-S2", "P1-S3"]
    assert john_next["unassigned_backlog"] == []

    john_work_res = runner.invoke(app, ["team", "my-work", "--json"])
    assert john_work_res.exit_code == 0, john_work_res.output
    john_work = json.loads(john_work_res.output)
    assert {f["spec_id"] for f in john_work["assigned_features"]} == {"P1-S2", "P1-S3"}
    assert [f["spec_id"] for f in john_work["actionable_next"]] == ["P1-S2", "P1-S3"]
    assert "lead_overview" not in john_work

    john_brief = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert john_brief["roadmap"]["next_eligible"]["id"] == "P1-S2"
    assert [s["id"] for s in john_brief["team"]["actionable_next"]] == ["P1-S2", "P1-S3"]
    assert "unassigned_backlog" not in john_brief["team"]

    # 2. Developer Maria: her only spec (P1-S4) is blocked on P1-S1 -> zero actionable tasks
    monkeypatch.setenv("ATOOL_DEVELOPER", "maria")
    maria_next_res = runner.invoke(app, ["roadmap", "next", "--json"])
    assert maria_next_res.exit_code == 0, maria_next_res.output
    maria_next = json.loads(maria_next_res.output)
    assert maria_next["next"] is None
    assert maria_next["eligible"] == []
    assert [s["id"] for s in maria_next["blocked_owned"]] == ["P1-S4"]

    maria_brief = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert maria_brief["roadmap"]["next_eligible"] is None
    assert maria_brief["team"]["actionable_next"] == []

    # 3. Lead Keith: sees his own ready spec first PLUS full team eligible queue & unassigned backlog
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    lead_next_res = runner.invoke(app, ["roadmap", "next", "--json"])
    assert lead_next_res.exit_code == 0, lead_next_res.output
    lead_next = json.loads(lead_next_res.output)
    assert lead_next["is_lead"] is True
    assert lead_next["next"]["id"] == "P1-S1"
    assert [s["id"] for s in lead_next["lead_own_eligible"]] == ["P1-S1"]
    assert {s["id"] for s in lead_next["eligible"]} == {"P1-S1", "P1-S2", "P1-S3", "P1-S5"}
    assert [s["id"] for s in lead_next["unassigned_backlog"]] == ["P1-S5"]

    lead_work = json.loads(runner.invoke(app, ["team", "my-work", "--json"]).output)
    assert "lead_overview" in lead_work
    assert [u["spec_id"] for u in lead_work["lead_overview"]["unassigned_backlog"]] == ["P1-S5"]
    assert lead_work["lead_overview"]["team_distribution"]["john"]["total"] == 2

    lead_brief = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert lead_brief["roadmap"]["next_eligible"]["id"] == "P1-S1"
    assert lead_brief["team"]["unassigned_backlog"] == ["P1-S5"]
    assert "team_distribution" in lead_brief["team"]

    # 4. Read-only --dev override works cleanly on `atool roadmap next`
    inspect_john = json.loads(
        runner.invoke(app, ["roadmap", "next", "--dev", "john", "--json"]).output
    )
    assert inspect_john["next"]["id"] == "P1-S2"
    assert [s["id"] for s in inspect_john["eligible"]] == ["P1-S2", "P1-S3"]

    # 5. Unresolved identity returns exit code 2 (warn) and zero actionable items
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    unres = runner.invoke(app, ["roadmap", "next", "--json"])
    assert unres.exit_code == 2
    unres_data = json.loads(unres.output)
    assert unres_data["resolved"] is False
    assert unres_data["next"] is None
    assert unres_data["eligible"] == []


def test_agentic_roadmap_skill_and_all_adapters_sync(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "all-adapters-rm",
            "--mode",
            "team",
            "--agent",
            "antigravity",
            "--agent",
            "claude",
            "--agent",
            "cursor",
            "--agent",
            "copilot",
            "--agent",
            "gemini",
            "--no-git",
            "--non-interactive",
        ],
    )
    assert res.exit_code == 0, res.output
    root = tmp_path / "all-adapters-rm"

    ag_skill = root / ".agents" / "skills" / "agentic-roadmap" / "SKILL.md"
    ag_wf = root / ".agents" / "workflows" / "agentic-roadmap.md"
    claude_skill = root / ".claude" / "skills" / "agentic-roadmap" / "SKILL.md"
    cursor_cmd = root / ".cursor" / "commands" / "agentic-roadmap.md"
    copilot_prompt = root / ".github" / "prompts" / "agentic-roadmap.prompt.md"
    gemini_cmd = root / ".gemini" / "commands" / "agentic-roadmap.toml"

    for path in (ag_skill, ag_wf, claude_skill, cursor_cmd, copilot_prompt, gemini_cmd):
        assert path.is_file(), f"Missing compiled adapter file: {path}"
        raw_bytes = path.read_bytes()
        assert b"\r\n" not in raw_bytes, f"CRLF found in {path}"
        text = raw_bytes.decode("utf-8")
        assert "atool team authorize approve.project --json" in text
        assert "Team Mode Collaborative Roadmap Planning" in text
        assert "conflict_risks" in text
