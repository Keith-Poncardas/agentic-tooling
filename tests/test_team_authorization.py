"""Tests for FEAT-019: deterministic role-based feature authorization, fail-closed identity, and SDD skill gates."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.team_auth import SUPPORTED_AUTH_ACTIONS

runner = CliRunner()


def _init_team_with_lead_and_two_devs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str = "authz-proj",
    preset: str = "lite",
    with_git: bool = False,
) -> ProjectPaths:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    init_args = [
        "init",
        name,
        "--team",
        "--team-preset",
        preset,
        "--agent",
        "antigravity,claude",
        "--no-db",
        "--no-design",
        "-y",
        "--json",
    ]
    if not with_git:
        init_args.append("--no-git")
    res = runner.invoke(app, init_args)
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / name
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)

    # Clear any git-seeded member if present so roster is deterministic
    if paths.team_roster_file.is_file():
        paths.team_roster_file.unlink()

    # Bootstrap Lead Developer (`keith`), then add two Developers (`john`, `maria`) as Lead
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
                "Architecture & feature assignment",
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    for args in (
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
            "Auth module",
            "--json",
        ],
        [
            "team",
            "member",
            "add",
            "maria",
            "--name",
            "Maria Cruz",
            "--role",
            "developer",
            "--email",
            "maria@example.com",
            "--responsibilities",
            "Billing module",
            "--json",
        ],
    ):
        r = runner.invoke(app, args)
        assert r.exit_code == EXIT_OK, r.output

    # Approve project-context & seed 3 roadmap features as Lead
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Context\n\nTeam App.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["approve", "project-context", "--json"]).exit_code == EXIT_OK

    for title in ("Auth Login", "Billing Checkout", "Analytics Export"):
        r = runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", title, "--json"])
        assert r.exit_code == EXIT_OK, r.output
    assert runner.invoke(app, ["approve", "roadmap", "--json"]).exit_code == EXIT_OK

    # Assign FEAT-001 -> john, FEAT-002 -> maria, leave FEAT-003 unassigned
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-001", "--owner", "john", "--path", "src/auth/**", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-002", "--owner", "maria", "--path", "src/billing/**", "--json"],
        ).exit_code
        == EXIT_OK
    )
    return paths


def test_individual_mode_has_zero_authorization_overhead(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    res = runner.invoke(
        app,
        ["init", "solo-app", "--agent", "antigravity", "--no-git", "--no-db", "--no-design", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    monkeypatch.chdir(tmp_path / "solo-app")

    auth = runner.invoke(app, ["team", "authorize", "roadmap.create_feature", "--json"])
    assert auth.exit_code == EXIT_OK, auth.output
    payload = json.loads(auth.output)
    assert payload["allowed"] is True
    assert payload["mode"] == "individual"
    assert payload["code"] == "individual_mode"

    # Mutations work without any roster or identity
    r_add = runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Solo Feature", "--json"])
    assert r_add.exit_code == EXIT_OK, r_add.output


def test_fail_closed_missing_lead_and_unresolved_identity_on_team_mutations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)
    res = runner.invoke(
        app,
        ["init", "no-lead-app", "--team", "--agent", "antigravity", "--no-git", "--no-db", "--no-design", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    monkeypatch.chdir(tmp_path / "no-lead-app")

    # 0 Leads registered: non-bootstrap governed action fails closed with missing_lead
    r_add = runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Unowned", "--json"])
    assert r_add.exit_code == EXIT_ERROR
    assert "lead" in r_add.output.lower()

    r_auth_missing = runner.invoke(app, ["team", "authorize", "roadmap.create_feature", "--json"])
    assert r_auth_missing.exit_code == EXIT_ERROR
    assert json.loads(r_auth_missing.output)["code"] == "missing_lead"

    # Now set up full Lead + 2 Devs repo and clear identity -> all mutations fail closed
    _init_team_with_lead_and_two_devs(tmp_path, monkeypatch, name="unresolved-app")
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)

    for cmd in (
        ["team", "preset", "strict", "--json"],
        ["team", "mode", "individual", "--no-sync", "--json"],
        ["team", "assign", "FEAT-003", "--owner", "john", "--json"],
        ["team", "unassign", "FEAT-001", "--json"],
        ["team", "contract", "new", "auth-api", "--owner", "john", "--json"],
        ["roadmap", "add", "--kind", "feature", "--title", "Rogue Feature", "--json"],
        ["roadmap", "start", "FEAT-001", "--json"],
        ["roadmap", "block", "FEAT-001", "--reason", "Blocked", "--json"],
        ["roadmap", "supersede", "FEAT-003", "--by", "FEAT-001", "--json"],
        ["roadmap", "sync-hashes", "--json"],
        ["approve", "roadmap", "--json"],
    ):
        r = runner.invoke(app, cmd)
        assert r.exit_code == EXIT_ERROR, f"Expected fail-closed exit 1 for {cmd}, got {r.exit_code}: {r.output}"

    # Read-only `--dev` inspection works on `atool team authorize`
    diag = runner.invoke(
        app,
        ["team", "authorize", "spec.implement", "--spec", "FEAT-001", "--dev", "john", "--json"],
    )
    assert diag.exit_code == EXIT_OK, diag.output
    diag_data = json.loads(diag.output)
    assert diag_data["allowed"] is True
    assert diag_data["identity_source"] == "flag"
    assert diag_data["actor"]["id"] == "john"

    diag_denied = runner.invoke(
        app,
        ["team", "authorize", "spec.implement", "--spec", "FEAT-002", "--dev", "john", "--json"],
    )
    assert diag_denied.exit_code == EXIT_ERROR
    assert json.loads(diag_denied.output)["code"] == "spec_owned_by_other"


def test_balanced_role_permissions_matrix_and_zero_force_bypass_for_developers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _init_team_with_lead_and_two_devs(tmp_path, monkeypatch, name="matrix-app")

    # Switch active developer to `john` (role: developer; owns FEAT-001 only)
    monkeypatch.setenv("ATOOL_DEVELOPER", "john")

    # 1. Blocked from creating features, creating bug fixes (default allow_dev_bug_draft=False), and team governance
    for cmd in (
        ["roadmap", "add", "--kind", "feature", "--title", "Unauthorized Feature", "--json"],
        ["roadmap", "add", "--kind", "fix", "--title", "Unauthorized Fix", "--json"],
        ["team", "assign", "FEAT-003", "--owner", "john", "--json"],
        ["team", "assign", "FEAT-003", "--owner", "john", "--force", "--json"],
        ["team", "unassign", "FEAT-002", "--json"],
        ["team", "contract", "new", "billing-api", "--owner", "john", "--json"],
        ["team", "preset", "strict", "--json"],
        ["team", "mode", "individual", "--no-sync", "--json"],
        ["roadmap", "supersede", "FEAT-003", "--by", "FEAT-001", "--json"],
        ["roadmap", "sync-hashes", "--json"],
        ["approve", "project-context", "--json"],
        ["approve", "roadmap", "--json"],
    ):
        r = runner.invoke(app, cmd)
        assert r.exit_code == EXIT_ERROR, f"Developer should be blocked on {cmd}: {r.output}"

    # 2. Blocked from claiming/starting/blocking unassigned FEAT-003 or maria's FEAT-002 (even with --force!)
    for bad_spec, expected_code in (("FEAT-003", "spec_unassigned"), ("FEAT-002", "spec_owned_by_other")):
        auth_r = runner.invoke(app, ["team", "authorize", "spec.implement", "--spec", bad_spec, "--json"])
        assert auth_r.exit_code == EXIT_ERROR
        assert json.loads(auth_r.output)["code"] == expected_code

        assert runner.invoke(app, ["roadmap", "start", bad_spec, "--json"]).exit_code == EXIT_ERROR
        assert runner.invoke(app, ["roadmap", "start", bad_spec, "--force", "--json"]).exit_code == EXIT_ERROR
        assert runner.invoke(app, ["roadmap", "block", bad_spec, "--reason", "Nope", "--json"]).exit_code == EXIT_ERROR
        assert runner.invoke(app, ["roadmap", "complete", bad_spec, "--force", "--json"]).exit_code == EXIT_ERROR

    # 3. Developer IS authorized on his own assigned spec FEAT-001 (start, draft, plan, implement, verify, block)
    for action in ("spec.start", "spec.draft", "spec.plan", "spec.implement", "spec.verify", "spec.block", "spec.complete"):
        ok_r = runner.invoke(app, ["team", "authorize", action, "--spec", "FEAT-001", "--json"])
        assert ok_r.exit_code == EXIT_OK, f"Expected {action} allowed on FEAT-001 for john: {ok_r.output}"
        assert json.loads(ok_r.output)["code"] == "owner_authorized"

    # Zero --force bypass even on john's own assigned spec!
    r_force_own = runner.invoke(app, ["roadmap", "start", "FEAT-001", "--force", "--json"])
    assert r_force_own.exit_code == EXIT_ERROR
    assert "--force" in r_force_own.output

    # Normal start on own assigned spec succeeds
    r_start_own = runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"])
    assert r_start_own.exit_code == EXIT_OK, r_start_own.output

    # Self-block on own spec succeeds, then restart succeeds
    assert runner.invoke(app, ["roadmap", "block", "FEAT-001", "--reason", "Need clarification", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK

    # Draft spec.md as john, verify john CANNOT self-approve `spec` (even with --force)
    s1_dir = paths.find_spec_dir("FEAT-001")
    assert s1_dir is not None
    (s1_dir / "spec.md").write_text(
        "---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n# FEAT-001\n\n## Open Questions & Ambiguities\nNone.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["approve", "spec", "FEAT-001", "--json"]).exit_code == EXIT_ERROR
    assert runner.invoke(app, ["approve", "spec", "FEAT-001", "--force", "--json"]).exit_code == EXIT_ERROR

    # Lead (`keith`) approves FEAT-001 spec
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    assert runner.invoke(app, ["approve", "spec", "FEAT-001", "--json"]).exit_code == EXIT_OK

    # Back to `john`: check --phase implement passes on FEAT-001, fails on FEAT-002 & feature creation
    monkeypatch.setenv("ATOOL_DEVELOPER", "john")
    chk_own = runner.invoke(app, ["check", "--phase", "implement", "--spec", "FEAT-001", "--json"])
    assert chk_own.exit_code == EXIT_OK, chk_own.output

    chk_other = runner.invoke(app, ["check", "--phase", "implement", "--spec", "FEAT-002", "--json"])
    assert chk_other.exit_code == EXIT_ERROR
    other_findings = json.loads(chk_other.output)["findings"]
    assert any(f["artifact"] == "team-auth" and f["code"] == "spec_owned_by_other" for f in other_findings)

    chk_feat = runner.invoke(app, ["check", "--phase", "feature", "--json"])
    assert chk_feat.exit_code == EXIT_ERROR
    assert any(f["artifact"] == "team-auth" and f["code"] == "lead_only_action" for f in json.loads(chk_feat.output)["findings"])

    # Verified FEAT-001 can be completed by john under lite (`lead_only_completion: false`), NOT via --force
    assert runner.invoke(app, ["roadmap", "complete", "FEAT-001", "--force", "--json"]).exit_code == EXIT_ERROR
    (s1_dir / "verification.md").write_text("# Verification\n- [x] All tests pass\n", encoding="utf-8", newline="\n")
    comp_own = runner.invoke(app, ["roadmap", "complete", "FEAT-001", "--json"])
    assert comp_own.exit_code == EXIT_OK, comp_own.output
    assert json.loads(comp_own.output)["spec_status"] == "IMPLEMENTED"


def test_lead_only_completion_and_allow_dev_bug_draft_toggles_plus_brief_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _init_team_with_lead_and_two_devs(tmp_path, monkeypatch, name="toggles-app")

    # Lead enables `lead_only_completion: true` and `allow_dev_bug_draft: true`
    assert (
        runner.invoke(
            app, ["config", "set", "workflow.team.lead_only_completion", "true", "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app, ["config", "set", "workflow.team.allow_dev_bug_draft", "true", "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )

    # Brief as Lead shows full authority + all 3 active specs
    brief_lead = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert brief_lead["team"]["leads"] == ["keith"]
    assert brief_lead["team"]["permissions"]["is_lead"] is True
    assert brief_lead["team"]["permissions"]["can_create_features"] is True
    assert set(brief_lead["team"]["authorized_specs"]) == {"FEAT-001", "FEAT-002", "FEAT-003"}

    # Switch to `john` (Developer): brief shows exact restricted permissions & only FEAT-001 authorized
    monkeypatch.setenv("ATOOL_DEVELOPER", "john")
    brief_dev = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert brief_dev["team"]["active_developer"]["member"]["id"] == "john"
    assert brief_dev["team"]["permissions"]["is_lead"] is False
    assert brief_dev["team"]["permissions"]["can_create_features"] is False
    assert brief_dev["team"]["permissions"]["can_create_bug_draft"] is True
    assert brief_dev["team"]["permissions"]["can_complete_own_specs"] is False
    assert brief_dev["team"]["authorized_specs"] == ["FEAT-001"]

    # `allow_dev_bug_draft: true`: john can submit a draft FIX-001 WITHOUT --start, but CANNOT pass --start
    r_fix_start = runner.invoke(
        app, ["roadmap", "add", "--kind", "fix", "--title", "Login 500", "--start", "--json"]
    )
    assert r_fix_start.exit_code == EXIT_ERROR
    assert "--start" in r_fix_start.output

    r_fix_draft = runner.invoke(
        app, ["roadmap", "add", "--kind", "fix", "--title", "Login 500", "--json"]
    )
    assert r_fix_draft.exit_code == EXIT_OK, r_fix_draft.output
    assert json.loads(r_fix_draft.output)["spec_id"] == "FIX-001"

    # `lead_only_completion: true`: john can start & verify FEAT-001, but CANNOT complete it
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK
    s1_dir = paths.find_spec_dir("FEAT-001")
    assert s1_dir is not None
    (s1_dir / "verification.md").write_text("# Verify\n- [x] Verified\n", encoding="utf-8", newline="\n")

    r_dev_complete = runner.invoke(app, ["roadmap", "complete", "FEAT-001", "--json"])
    assert r_dev_complete.exit_code == EXIT_ERROR
    assert "lead_only_completion" in r_dev_complete.output

    # Lead (`keith`) completes FEAT-001 cleanly
    monkeypatch.setenv("ATOOL_DEVELOPER", "keith")
    assert runner.invoke(app, ["roadmap", "complete", "FEAT-001", "--json"]).exit_code == EXIT_OK


@pytest.mark.skipif(shutil.which("git") is None, reason="git CLI required for git-email identity test")
def test_mutation_identity_resolves_from_git_config_email_without_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _init_team_with_lead_and_two_devs(tmp_path, monkeypatch, name="git-id-app", with_git=True)
    monkeypatch.delenv("ATOOL_DEVELOPER", raising=False)

    # Configure git user.email to john@example.com -> john is authorized on FEAT-001, blocked on FEAT-002
    subprocess.run(["git", "config", "user.name", "John Doe"], cwd=paths.root, check=True)
    subprocess.run(["git", "config", "user.email", "john@example.com"], cwd=paths.root, check=True)

    auth_ok = runner.invoke(app, ["team", "authorize", "spec.start", "--spec", "FEAT-001", "--json"])
    assert auth_ok.exit_code == EXIT_OK, auth_ok.output
    assert json.loads(auth_ok.output)["identity_source"] == "git-email"

    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "start", "FEAT-002", "--json"]).exit_code == EXIT_ERROR


def test_core_sdd_skills_include_mandatory_team_authorization_gates_and_unix_lf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            "skills-gate-app",
            "--team",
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
    root = tmp_path / "skills-gate-app"

    expected_gates = {
        "agentic-feature": "atool team authorize roadmap.create_feature",
        "agentic-fix": "atool team authorize roadmap.create_fix",
        "agentic-spec": "atool team authorize spec.draft",
        "agentic-plan": "atool team authorize spec.plan",
        "agentic-implement": "atool team authorize spec.implement",
        "agentic-verify": "atool team authorize spec.verify",
        "agentic-team": "atool team authorize",
    }
    for skill_name, expected_snippet in expected_gates.items():
        for compiled in (
            root / ".agents" / "skills" / skill_name / "SKILL.md",
            root / ".agents" / "workflows" / f"{skill_name}.md",
            root / ".claude" / "skills" / skill_name / "SKILL.md",
        ):
            assert compiled.is_file(), f"Missing {compiled}"
            raw = compiled.read_bytes()
            assert b"\r\n" not in raw, f"CRLF found in {compiled}"
            assert expected_snippet in raw.decode("utf-8"), f"Missing gate '{expected_snippet}' in {compiled}"

    assert "spec.implement" in SUPPORTED_AUTH_ACTIONS
    assert "roadmap.create_feature" in SUPPORTED_AUTH_ACTIONS
