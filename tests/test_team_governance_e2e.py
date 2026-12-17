"""End-to-end verification tests for FEAT-021: 1 Lead + 2 Developers Team Governance & Individual Mode zero-regression."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import yaml
from typer.testing import CliRunner

from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def _write_approved_context(paths: ProjectPaths) -> None:
    paths.project_context_file.parent.mkdir(parents=True, exist_ok=True)
    paths.project_context_file.write_text(
        "---\n"
        "artifact: project-context\n"
        "status: draft\n"
        "version: 1\n"
        "updated_at: '2026-12-17T00:00:00Z'\n"
        "---\n\n"
        "# Project Context\n\n"
        "## Vision\n"
        "Multi-developer collaborative SaaS platform.\n\n"
        "## Open Questions & Ambiguities\n"
        "None — all ambiguities resolved.\n",
        encoding="utf-8",
        newline="\n",
    )


def _write_clean_spec(paths: ProjectPaths, spec_id: str, slug: str) -> None:
    spec_dir = paths.spec_dir(spec_id, slug)
    spec_dir.mkdir(parents=True, exist_ok=True)
    (spec_dir / "spec.md").write_text(
        "---\n"
        "artifact: spec\n"
        "status: draft\n"
        "version: 1\n"
        "updated_at: '2026-12-17T00:00:00Z'\n"
        "---\n\n"
        f"# Specification: {spec_id}\n\n"
        "## Open Questions & Ambiguities\n"
        "None — all ambiguities resolved.\n",
        encoding="utf-8",
        newline="\n",
    )


def _write_verified_report(paths: ProjectPaths, spec_id: str, slug: str) -> None:
    spec_dir = paths.spec_dir(spec_id, slug)
    spec_dir.mkdir(parents=True, exist_ok=True)
    (spec_dir / "verification.md").write_text(
        f"# Verification: {spec_id}\n\n- [x] Acceptance criteria verified with automated tests\n",
        encoding="utf-8",
        newline="\n",
    )


def test_e2e_one_lead_two_developers_full_team_governance_lifecycle(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)

    # 1. Initialize Team Mode repo (default `lite` preset) across all 6 adapters
    init_res = runner.invoke(
        app,
        [
            "init",
            "acme-team",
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
            "--no-db",
            "--no-design",
            "--no-git",
            "--non-interactive",
        ],
    )
    assert init_res.exit_code == 0, init_res.output
    root = tmp_path / "acme-team"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # Customize team guidelines and verify all 6 adapters compile team-workflow + /agentic-assign-team + /agentic-roadmap in LF
    paths.team_guidelines_file.write_text(
        "# Team Collaboration Guidelines\n\n"
        "- Always respect Lead-assigned feature boundaries.\n"
        "- Keep shared API contracts approved before parallel integration.\n",
        encoding="utf-8",
        newline="\n",
    )
    sync_res = runner.invoke(app, ["sync", "--json"])
    assert sync_res.exit_code == 0, sync_res.output

    expected_adapter_files = [
        root / "AGENTS.md",
        root / ".agents" / "rules" / "team-workflow.md",
        root / ".agents" / "skills" / "agentic-assign-team" / "SKILL.md",
        root / ".agents" / "workflows" / "agentic-assign-team.md",
        root / ".agents" / "workflows" / "agentic-roadmap.md",
        root / ".claude" / "skills" / "agentic-assign-team" / "SKILL.md",
        root / ".cursor" / "rules" / "team-workflow.mdc",
        root / ".cursor" / "commands" / "agentic-assign-team.md",
        root / ".github" / "prompts" / "agentic-assign-team.prompt.md",
        root / ".gemini" / "commands" / "agentic-assign-team.toml",
    ]
    for fpath in expected_adapter_files:
        assert fpath.is_file(), f"Missing adapter file: {fpath}"
        assert b"\r\n" not in fpath.read_bytes(), f"CRLF detected in {fpath}"
    assert "Always respect Lead-assigned feature boundaries." in (
        root / ".agents" / "rules" / "team-workflow.md"
    ).read_text(encoding="utf-8")

    # 2. Bootstrap Lead Developer (auto-derived ID `keith` from email) and add 2 Developers
    add_lead = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "Keith Poncardas",
            "--role",
            "lead",
            "--email",
            "keith@acme.dev",
            "--responsibilities",
            "Architecture, core foundation, and feature assignment",
            "--json",
        ],
    )
    assert add_lead.exit_code == 0, add_lead.output
    assert json.loads(add_lead.output)["member"]["id"] == "keith"

    # Post-bootstrap: unresolved identity fails closed on roster mutation
    unres_add = runner.invoke(
        app,
        [
            "team",
            "member",
            "add",
            "--name",
            "John Doe",
            "--role",
            "developer",
            "--email",
            "john@acme.dev",
        ],
    )
    assert unres_add.exit_code == 1

    # Authenticate as Lead Keith to register John & Maria
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "--name",
                "John Doe",
                "--role",
                "developer",
                "--email",
                "john@acme.dev",
                "--responsibilities",
                "Authentication and profile workflows",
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
                "--name",
                "Maria Santos",
                "--role",
                "developer",
                "--email",
                "maria@acme.dev",
                "--responsibilities",
                "Analytics dashboard and CSV exports",
            ],
        ).exit_code
        == 0
    )
    val_roster = runner.invoke(app, ["team", "validate-roster", "--json"])
    assert val_roster.exit_code == 0, val_roster.output
    assert json.loads(val_roster.output)["members_count"] == 3

    # Approve project-context as Lead
    _write_approved_context(paths)
    assert runner.invoke(app, ["approve", "project-context", "--json"]).exit_code == 0

    # 3. Lead authors collaborative roadmap with Lead, John, Maria, and Unassigned specs
    roadmap = {
        "metadata": {"artifact": "roadmap", "status": "draft", "version": 1},
        "phases": [
            {
                "id": "PHASE-1",
                "title": "Team Governance E2E Delivery",
                "milestone": "Core foundation + parallel developer tracks",
                "status": "PLANNED",
                "specs": [
                    {
                        "id": "P1-S1",
                        "slug": "core-foundation",
                        "title": "Core API Foundation",
                        "objective": "Establish core router and middleware.",
                        "owner": "keith",
                        "priority": "critical",
                        "coordination": "independent",
                        "parallelizable": True,
                        "depends_on": [],
                        "acceptance_criteria": ["Router initializes cleanly"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S2",
                        "slug": "auth-login",
                        "title": "User Authentication",
                        "objective": "Implement user login and session management.",
                        "owner": "john",
                        "priority": "high",
                        "coordination": "independent",
                        "parallelizable": True,
                        "conflict_risks": ["Avoid editing shared router directly"],
                        "depends_on": [],
                        "acceptance_criteria": ["Users authenticate securely"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S3",
                        "slug": "analytics-dashboard",
                        "title": "Analytics Dashboard",
                        "objective": "Display team metrics on dashboard.",
                        "owner": "maria",
                        "priority": "medium",
                        "coordination": "coordinated",
                        "parallelizable": False,
                        "coordination_notes": "Depends on Core API Foundation from keith.",
                        "depends_on": ["P1-S1"],
                        "acceptance_criteria": ["Dashboard renders metrics"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S4",
                        "slug": "csv-export",
                        "title": "Audit CSV Export",
                        "objective": "Export audit trail to CSV.",
                        "priority": "low",
                        "depends_on": [],
                        "acceptance_criteria": ["CSV export downloads"],
                        "status": "PLANNED",
                    },
                ],
            }
        ],
    }
    paths.roadmap_yaml_file.write_text(
        yaml.safe_dump(roadmap, sort_keys=False), encoding="utf-8", newline="\n"
    )
    assert runner.invoke(app, ["roadmap", "validate", "--json"]).exit_code == 0
    assert runner.invoke(app, ["approve", "roadmap", "--json"]).exit_code == 0
    assert runner.invoke(app, ["roadmap", "render", "--json"]).exit_code == 0

    rm_md = paths.roadmap_md_file.read_text(encoding="utf-8")
    assert "## Team Ownership & Responsibilities" in rm_md
    assert "### Lead Developer Responsibilities" in rm_md
    assert "#### John Doe (`john`, `developer`)" in rm_md
    assert "#### Maria Santos (`maria`, `developer`)" in rm_md
    assert "### Unassigned Backlog (Lead Triage Required)" in rm_md
    assert "Avoid editing shared router directly" in rm_md

    # 4. Non-bypassable unauthorized Developer blocks (Developer John)
    monkeypatch.setenv("ATOOL_DEVELOPER", "john")

    # Cannot add/modify team members or presets
    assert (
        runner.invoke(
            app,
            ["team", "member", "add", "--name", "Rogue", "--role", "lead", "--email", "rogue@acme.dev"],
        ).exit_code
        == 1
    )
    assert runner.invoke(app, ["team", "preset", "strict"]).exit_code == 1
    # Cannot create new features or bug fixes (allow_dev_bug_draft=false)
    assert (
        runner.invoke(
            app, ["roadmap", "add", "--kind", "feature", "--title", "Unauthorized Feature"]
        ).exit_code
        == 1
    )
    assert (
        runner.invoke(
            app, ["roadmap", "add", "--kind", "fix", "--title", "Unauthorized Fix"]
        ).exit_code
        == 1
    )
    # Cannot claim unassigned P1-S4 or touch Maria's P1-S3 / Keith's P1-S1 — even with --force!
    assert runner.invoke(app, ["roadmap", "start", "P1-S4"]).exit_code == 1
    assert runner.invoke(app, ["roadmap", "start", "P1-S4", "--force"]).exit_code == 1
    assert runner.invoke(app, ["roadmap", "start", "P1-S3", "--force"]).exit_code == 1
    assert runner.invoke(app, ["roadmap", "block", "P1-S1", "--reason", "hijack"]).exit_code == 1
    assert runner.invoke(app, ["team", "authorize", "spec.implement", "--spec", "P1-S4"]).exit_code == 1
    assert runner.invoke(app, ["check", "--phase", "implement", "--spec", "P1-S3"]).exit_code == 1

    # Role-filtered views for John: sees ONLY P1-S2 as actionable
    john_next = json.loads(runner.invoke(app, ["roadmap", "next", "--json"]).output)
    assert john_next["next"]["id"] == "P1-S2"
    assert [s["id"] for s in john_next["eligible"]] == ["P1-S2"]
    john_brief = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert john_brief["roadmap"]["next_eligible"]["id"] == "P1-S2"
    assert [s["id"] for s in john_brief["team"]["actionable_next"]] == ["P1-S2"]

    # John IS authorized to start, implement, and verify his own P1-S2 (and complete while lead_only_completion=false)
    assert runner.invoke(app, ["team", "authorize", "spec.implement", "--spec", "P1-S2"]).exit_code == 0
    assert runner.invoke(app, ["roadmap", "start", "P1-S2", "--json"]).exit_code == 0
    _write_clean_spec(paths, "P1-S2", "auth-login")

    # John cannot approve his own spec (Lead-only approval)
    assert runner.invoke(app, ["approve", "spec", "P1-S2"]).exit_code == 1
    assert runner.invoke(app, ["approve", "spec", "P1-S2", "--force"]).exit_code == 1

    # Lead approves P1-S2 spec
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    assert runner.invoke(app, ["approve", "spec", "P1-S2", "--json"]).exit_code == 0

    # John verifies and completes P1-S2 under `lite` preset (`lead_only_completion: false`)
    monkeypatch.setenv("ATOOL_DEVELOPER", "john")
    assert runner.invoke(app, ["check", "--phase", "implement", "--spec", "P1-S2"]).exit_code == 0
    _write_verified_report(paths, "P1-S2", "auth-login")
    comp_john = runner.invoke(app, ["roadmap", "complete", "P1-S2", "--json"])
    assert comp_john.exit_code == 0, comp_john.output
    assert json.loads(comp_john.output)["spec_status"] == "IMPLEMENTED"

    # 5. Developer Maria checks her queue while P1-S3 is blocked on P1-S1
    monkeypatch.setenv("ATOOL_DEVELOPER", "maria")
    maria_next = json.loads(runner.invoke(app, ["roadmap", "next", "--json"]).output)
    assert maria_next["next"] is None
    assert maria_next["eligible"] == []
    assert [s["id"] for s in maria_next["blocked_owned"]] == ["P1-S3"]

    # 6. Lead switches preset to `strict` (`lead_only_completion: true`), finishes P1-S1, and assigns P1-S4 to Maria
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    lead_next = json.loads(runner.invoke(app, ["roadmap", "next", "--json"]).output)
    assert lead_next["next"]["id"] == "P1-S1"
    assert [s["id"] for s in lead_next["unassigned_backlog"]] == ["P1-S4"]

    assert runner.invoke(app, ["roadmap", "start", "P1-S1", "--json"]).exit_code == 0
    _write_verified_report(paths, "P1-S1", "core-foundation")
    assert runner.invoke(app, ["roadmap", "complete", "P1-S1", "--json"]).exit_code == 0

    assert runner.invoke(app, ["team", "preset", "strict", "--json"]).exit_code == 0
    assert (
        runner.invoke(
            app,
            ["team", "assign", "P1-S4", "--owner", "maria", "--path", "src/export/**", "--json"],
        ).exit_code
        == 0
    )

    # Maria now has both P1-S3 and P1-S4 unlocked; she starts P1-S3, writes verification,
    # and is blocked from finalizing completion under `strict` (`lead_only_completion: true`)
    monkeypatch.setenv("ATOOL_DEVELOPER", "maria")
    maria_next2 = json.loads(runner.invoke(app, ["roadmap", "next", "--json"]).output)
    assert {s["id"] for s in maria_next2["eligible"]} == {"P1-S3", "P1-S4"}
    assert maria_next2["next"]["id"] == "P1-S3"  # medium priority before low P1-S4
    assert runner.invoke(app, ["roadmap", "start", "P1-S3", "--json"]).exit_code == 0
    _write_verified_report(paths, "P1-S3", "analytics-dashboard")
    strict_block = runner.invoke(app, ["roadmap", "complete", "P1-S3", "--json"])
    assert strict_block.exit_code == 1
    assert "lead_only_completion" in strict_block.output or "Lead Developer" in strict_block.output

    # Lead Keith finalizes P1-S3 cleanly (routes to PENDING INTEGRATION under strict preset due to depends_on)
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    lead_comp = runner.invoke(app, ["roadmap", "complete", "P1-S3", "--json"])
    assert lead_comp.exit_code == 0, lead_comp.output
    assert json.loads(lead_comp.output)["spec_status"] == "PENDING INTEGRATION"


def test_e2e_git_email_identity_and_dev_bug_draft_triage(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)

    res = runner.invoke(
        app,
        ["init", "git-team", "--mode", "team", "--team-preset", "lite", "--non-interactive"],
    )
    assert res.exit_code == 0, res.output
    root = tmp_path / "git-team"
    monkeypatch.chdir(root)

    # Ensure git repo exists and configure Lead's git email
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.name", "Keith Poncardas"], cwd=root, check=True, capture_output=True
    )
    subprocess.run(
        ["git", "config", "user.email", "keith@acme.dev"], cwd=root, check=True, capture_output=True
    )

    # Bootstrap Lead and add Developer using git email identity (NO ATOOL_DEVELOPER env var!)
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "--name",
                "Keith Poncardas",
                "--role",
                "lead",
                "--email",
                "keith@acme.dev",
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
                "--name",
                "John Doe",
                "--role",
                "developer",
                "--email",
                "john@acme.dev",
            ],
        ).exit_code
        == 0
    )

    # Enable opt-in Developer draft bug intake
    assert runner.invoke(app, ["config", "set", "workflow.team.allow_dev_bug_draft", "true"]).exit_code == 0

    # Switch git user.email to Developer John
    subprocess.run(
        ["git", "config", "user.email", "john@acme.dev"], cwd=root, check=True, capture_output=True
    )
    whoami = json.loads(runner.invoke(app, ["team", "whoami", "--json"]).output)
    assert whoami["resolved"] is True
    assert whoami["source"] == "git-email"
    assert whoami["member"]["id"] == "john"

    # John CANNOT pass --start on bug draft, but CAN submit a draft FIX-001 for Lead triage
    blocked_start = runner.invoke(
        app, ["roadmap", "add", "--kind", "fix", "--title", "Session timeout crash", "--start"]
    )
    assert blocked_start.exit_code == 1

    draft_fix = runner.invoke(
        app, ["roadmap", "add", "--kind", "fix", "--title", "Session timeout crash", "--json"]
    )
    assert draft_fix.exit_code == 0, draft_fix.output
    fix_id = json.loads(draft_fix.output)["spec_id"]
    assert fix_id == "FIX-001"

    # John still cannot start unassigned FIX-001 until Lead assigns it
    assert runner.invoke(app, ["roadmap", "start", fix_id]).exit_code == 1

    # Switch git user.email back to Lead Keith and assign FIX-001 to John
    subprocess.run(
        ["git", "config", "user.email", "keith@acme.dev"], cwd=root, check=True, capture_output=True
    )
    assert runner.invoke(app, ["team", "assign", fix_id, "--owner", "john"]).exit_code == 0

    # Switch back to John -> now authorized to start FIX-001
    subprocess.run(
        ["git", "config", "user.email", "john@acme.dev"], cwd=root, check=True, capture_output=True
    )
    assert runner.invoke(app, ["roadmap", "start", fix_id, "--json"]).exit_code == 0


def test_e2e_individual_mode_zero_regression_and_clean_mode_switch(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)

    # 1. Pure Individual Mode lifecycle has zero team overhead
    assert (
        runner.invoke(app, ["init", "solo-e2e", "--no-git", "--non-interactive"]).exit_code == 0
    )
    solo_root = tmp_path / "solo-e2e"
    solo_paths = ProjectPaths(solo_root)
    monkeypatch.chdir(solo_root)

    assert not solo_paths.team_dir.exists()
    assert not (solo_root / ".agents" / "rules" / "team-workflow.md").exists()

    _write_approved_context(solo_paths)
    assert runner.invoke(app, ["approve", "project-context"]).exit_code == 0
    add_solo = runner.invoke(
        app,
        ["roadmap", "add", "--kind", "feature", "--title", "Solo Feature", "--start", "--json"],
    )
    assert add_solo.exit_code == 0, add_solo.output
    solo_id = json.loads(add_solo.output)["spec_id"]
    _write_verified_report(solo_paths, solo_id, "solo-feature")
    assert runner.invoke(app, ["roadmap", "complete", solo_id]).exit_code == 0
    solo_md = solo_paths.roadmap_md_file.read_text(encoding="utf-8")
    assert "## Team Ownership & Responsibilities" not in solo_md
    assert "## Coordination & Conflict Risk Map" not in solo_md

    # 2. Switching a Team Mode project back to Individual Mode prunes team rules and restores solo ROADMAP.md
    monkeypatch.chdir(tmp_path)
    assert (
        runner.invoke(
            app, ["init", "switch-e2e", "--mode", "team", "--no-git", "--non-interactive"]
        ).exit_code
        == 0
    )
    sw_root = tmp_path / "switch-e2e"
    sw_paths = ProjectPaths(sw_root)
    monkeypatch.chdir(sw_root)

    assert (sw_root / ".agents" / "rules" / "team-workflow.md").is_file()
    assert (
        runner.invoke(
            app,
            [
                "team",
                "member",
                "add",
                "keith",
                "--name",
                "Keith",
                "--role",
                "lead",
                "--email",
                "keith@acme.dev",
            ],
        ).exit_code
        == 0
    )
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    assert (
        runner.invoke(
            app, ["roadmap", "add", "--kind", "feature", "--title", "Team Feature", "--owner", "keith"]
        ).exit_code
        == 0
    )
    assert "## Team Ownership & Responsibilities" in sw_paths.roadmap_md_file.read_text(
        encoding="utf-8"
    )

    # Switch back to Individual Mode as Lead
    sw_res = runner.invoke(app, ["team", "mode", "individual", "--json"])
    assert sw_res.exit_code == 0, sw_res.output
    assert sw_paths.team_roster_file.is_file()  # non-destructive preservation
    assert not (sw_root / ".agents" / "rules" / "team-workflow.md").exists()  # pruned cleanly
    assert runner.invoke(app, ["roadmap", "render"]).exit_code == 0
    assert "## Team Ownership & Responsibilities" not in sw_paths.roadmap_md_file.read_text(
        encoding="utf-8"
    )
