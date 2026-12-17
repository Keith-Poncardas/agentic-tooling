"""Tests for FEAT-008: contract/map approvals & SHA-256 drift, contract-first starts, and boundary guards."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.cli import app
from agentic_tooling.frontmatter import parse_frontmatter, render_frontmatter
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.team_boundaries import save_architecture_map, starter_architecture_map_data

runner = CliRunner()


def _setup_team_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str = "guards-proj") -> ProjectPaths:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        ["init", name, "--team", "--agent", "antigravity", "--no-git", "--no-db", "--no-design", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / name
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)

    # Register roster members (plat as Lead Developer for fail-closed Team Mode governance)
    r_lead = runner.invoke(
        app,
        ["team", "member", "add", "plat", "--name", "Priya", "--role", "lead", "--email", "priya@example.com", "--json"],
    )
    assert r_lead.exit_code == EXIT_OK, r_lead.output
    monkeypatch.setenv("ATOOL_DEVELOPER", "plat")
    for args in (
        ["team", "member", "add", "dev-a", "--name", "Alice", "--role", "developer", "--email", "alice@example.com", "--json"],
        ["team", "member", "add", "dev-b", "--name", "Bob", "--role", "developer", "--email", "bob@example.com", "--json"],
    ):
        r = runner.invoke(app, args)
        assert r.exit_code == EXIT_OK, r.output

    # Approve project-context
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Context\n\nTeam app.\n",
        encoding="utf-8",
        newline="\n",
    )
    assert runner.invoke(app, ["approve", "project-context", "--json"]).exit_code == EXIT_OK

    # Queue FEAT-001 (Auth), FEAT-002 (Users depends on FEAT-001), FEAT-003 (Auth Admin), FEAT-004 (Shared Core)
    assert (
        runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Auth", "--json"]).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", "Users", "--depends-on", "FEAT-001", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Auth Admin", "--json"]).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["roadmap", "add", "--kind", "feature", "--title", "Shared Core", "--json"]).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["approve", "roadmap", "--json"]).exit_code == EXIT_OK
    return paths


def _clear_contract_open_questions(contract_path: Path) -> None:
    meta, body = parse_frontmatter(contract_path.read_text(encoding="utf-8"))
    clean = body.replace(
        "- [ ] Finalize exact interface payloads, error cases, and compatibility guarantees before approving this contract.",
        "None — all ambiguities resolved.",
    )
    contract_path.write_text(render_frontmatter(meta, clean), encoding="utf-8", newline="\n")


def test_approve_architecture_map_and_contract_with_ambiguity_gate_and_sha256_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_team_repo(tmp_path, monkeypatch, name="drift-proj")

    # Approve architecture-map
    arch = starter_architecture_map_data()
    arch["modules"] = [
        {
            "id": "auth",
            "name": "Auth",
            "owner": "dev-a",
            "paths": ["src/auth/**"],
            "provides_contracts": ["auth-api"],
        }
    ]
    save_architecture_map(paths, arch)

    r_arch = runner.invoke(app, ["approve", "architecture-map", "--json"])
    assert r_arch.exit_code == EXIT_OK, r_arch.output
    assert json.loads(r_arch.output)["artifact"] == "architecture-map"

    # Create contract: Hard Ambiguity Gate rejects approval while open question remains
    assert (
        runner.invoke(
            app,
            ["team", "contract", "new", "auth-api", "--owner", "dev-a", "--provider", "auth", "--json"],
        ).exit_code
        == EXIT_OK
    )
    r_blocked = runner.invoke(app, ["approve", "contract", "auth-api", "--json"])
    assert r_blocked.exit_code == EXIT_ERROR
    assert "unresolved" in r_blocked.output.lower()

    # Clear open question -> approve contract succeeds and preserves contract metadata
    contract_path = paths.team_contracts_dir / "auth-api.md"
    _clear_contract_open_questions(contract_path)
    r_ok = runner.invoke(app, ["approve", "contract", "auth-api", "--json"])
    assert r_ok.exit_code == EXIT_OK, r_ok.output
    meta_after, body_after = parse_frontmatter(contract_path.read_text(encoding="utf-8"))
    assert meta_after["status"] == "approved"
    assert meta_after["id"] == "auth-api"
    assert meta_after["owner"] == "dev-a"
    assert meta_after["provider_module"] == "auth"
    assert "architecture_map" in meta_after["upstream_hashes"]

    # Assign FEAT-001, start it, draft & approve spec.md -> records architecture_map & contract:auth-api hashes
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-001", "--owner", "dev-a", "--module", "auth", "--json"],
        ).exit_code
        == EXIT_OK
    )
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK
    spec_dir = paths.find_spec_dir("FEAT-001")
    assert spec_dir is not None
    (spec_dir / "spec.md").write_text(
        "---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n# FEAT-001\n\n## Open Questions & Ambiguities\nNone.\n",
        encoding="utf-8",
        newline="\n",
    )
    r_spec_app = runner.invoke(app, ["approve", "spec", "FEAT-001", "--json"])
    assert r_spec_app.exit_code == EXIT_OK, r_spec_app.output
    spec_upstream = json.loads(r_spec_app.output)["upstream_hashes"]
    assert "architecture_map" in spec_upstream
    assert "contract:auth-api" in spec_upstream

    # Clean check exits 0
    assert runner.invoke(app, ["check", "--phase", "implement", "--spec", "FEAT-001", "--json"]).exit_code == EXIT_OK

    # Mutate contract body -> `atool check` immediately detects SHA-256 upstream drift (exit 2)
    contract_path.write_text(
        render_frontmatter(meta_after, body_after + "\n## Breaking Change\nRenamed token field.\n"),
        encoding="utf-8",
        newline="\n",
    )
    r_drift = runner.invoke(app, ["check", "--phase", "implement", "--spec", "FEAT-001", "--json"])
    assert r_drift.exit_code == EXIT_WARN, r_drift.output
    drift_codes = [f["code"] for f in json.loads(r_drift.output)["findings"]]
    assert "upstream_drift" in drift_codes

    # Switching to Individual Mode produces zero contract/architecture-map noise in `atool check`
    assert runner.invoke(app, ["team", "mode", "individual", "--no-sync", "--json"]).exit_code == EXIT_OK
    r_ind = runner.invoke(app, ["check", "--phase", "implement", "--spec", "FEAT-001", "--json"])
    assert r_ind.exit_code == EXIT_OK, r_ind.output


def test_contract_first_parallel_start_owner_isolation_and_foundation_spec_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_team_repo(tmp_path, monkeypatch, name="parallel-proj")

    assert (
        runner.invoke(
            app, ["team", "contract", "new", "auth-api", "--owner", "dev-a", "--json"]
        ).exit_code
        == EXIT_OK
    )
    arch = starter_architecture_map_data()
    arch["shared_resources"] = [
        {
            "id": "core-lib",
            "kind": "utility",
            "name": "Core Lib",
            "owner": "plat",
            "foundation_spec": "FEAT-004",
            "paths": ["src/shared/core/**"],
        }
    ]
    save_architecture_map(paths, arch)

    # Assign FEAT-001 (dev-a provides auth-api), FEAT-002 (dev-b consumes auth-api, depends on FEAT-001)
    assert (
        runner.invoke(
            app,
            [
                "team",
                "assign",
                "FEAT-001",
                "--owner",
                "dev-a",
                "--path",
                "src/auth/**",
                "--provides",
                "auth-api",
                "--json",
            ],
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
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )

    # Start FEAT-001 (dev-a)
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001", "--json"]).exit_code == EXIT_OK

    # FEAT-002 is blocked while auth-api is still draft
    deps_blocked = runner.invoke(app, ["team", "deps", "FEAT-002", "--json"])
    assert deps_blocked.exit_code == EXIT_WARN
    assert json.loads(deps_blocked.output)["can_start"] is False
    assert runner.invoke(app, ["roadmap", "start", "FEAT-002", "--json"]).exit_code == EXIT_ERROR

    # Approve auth-api -> FEAT-002 becomes contract_ready and starts IN PARALLEL with FEAT-001 (distinct owners!)
    _clear_contract_open_questions(paths.team_contracts_dir / "auth-api.md")
    assert runner.invoke(app, ["approve", "contract", "auth-api", "--json"]).exit_code == EXIT_OK

    deps_ready = runner.invoke(app, ["team", "deps", "FEAT-002", "--json"])
    assert deps_ready.exit_code == EXIT_OK, deps_ready.output
    ready_payload = json.loads(deps_ready.output)
    assert ready_payload["can_start"] is True
    assert ready_payload["dependencies"][0]["mode"] == "contract_ready"

    r_start_2 = runner.invoke(app, ["roadmap", "start", "FEAT-002", "--json"])
    assert r_start_2.exit_code == EXIT_OK, r_start_2.output

    # Same owner (dev-a) cannot start a 2nd concurrent spec (max_active_per_developer=1) without --allow-parallel
    assert (
        runner.invoke(
            app,
            ["team", "assign", "FEAT-003", "--owner", "dev-a", "--path", "src/admin/**", "--json"],
        ).exit_code
        == EXIT_OK
    )
    r_same_dev = runner.invoke(app, ["roadmap", "start", "FEAT-003", "--json"])
    assert r_same_dev.exit_code == EXIT_ERROR
    assert "max_active_per_developer" in r_same_dev.output

    # Consuming a shared resource whose foundation_spec (FEAT-004) is still PLANNED blocks start
    assert (
        runner.invoke(
            app,
            [
                "team",
                "assign",
                "FEAT-003",
                "--owner",
                "plat",
                "--path",
                "src/admin/**",
                "--shared",
                "core-lib",
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )
    deps_found = runner.invoke(app, ["team", "deps", "FEAT-003", "--json"])
    assert deps_found.exit_code == EXIT_WARN
    assert json.loads(deps_found.output)["missing_foundation_specs"][0]["foundation_spec"] == "FEAT-004"
    assert runner.invoke(app, ["roadmap", "start", "FEAT-003", "--json"]).exit_code == EXIT_ERROR


def test_boundary_conflict_guards_enforcement_policies_and_shared_owner_permissions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _setup_team_repo(tmp_path, monkeypatch, name="boundary-guard-proj")

    arch = starter_architecture_map_data()
    arch["shared_resources"] = [
        {
            "id": "core-errors",
            "kind": "utility",
            "name": "Core Errors",
            "owner": "plat",
            "foundation_spec": "FEAT-004",
            "paths": ["src/shared/errors/**"],
        }
    ]
    save_architecture_map(paths, arch)

    assert (
        runner.invoke(
            app,
            [
                "team",
                "assign",
                "FEAT-001",
                "--owner",
                "dev-a",
                "--path",
                "src/auth/**",
                "--migration-path",
                "migrations/auth/**",
                "--json",
            ],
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
                "--migration-path",
                "migrations/users/**",
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(
            app,
            [
                "team",
                "assign",
                "FEAT-004",
                "--owner",
                "plat",
                "--path",
                "src/shared/errors/**",
                "--json",
            ],
        ).exit_code
        == EXIT_OK
    )

    # Clean files inside boundary + SDD metadata pass (exit 0)
    r_ok = runner.invoke(
        app,
        [
            "team",
            "check",
            "FEAT-002",
            "--file",
            "src/users/profile.py",
            "--file",
            "specs/FEAT-002-users/spec.md",
            "--json",
        ],
    )
    assert r_ok.exit_code == EXIT_OK, r_ok.output

    # Cross-boundary edits under default policy=warn: dev -> exit 2, verify -> exit 1
    bad_files = [
        "--file",
        "src/auth/login.py",
        "--file",
        "src/shared/errors/base.py",
        "--file",
        "migrations/auth/001.sql",
        "--file",
        "src/unclaimed/foo.py",
    ]
    r_warn = runner.invoke(app, ["team", "check", "FEAT-002", *bad_files, "--context", "dev", "--json"])
    assert r_warn.exit_code == EXIT_WARN, r_warn.output
    codes = {v["code"] for v in json.loads(r_warn.output)["violations"]}
    assert codes == {
        "other_developer_boundary_violation",
        "shared_resource_unauthorized_edit",
        "db_migration_boundary_violation",
        "outside_declared_boundary",
    }

    r_verify = runner.invoke(app, ["team", "check", "FEAT-002", *bad_files, "--context", "verify", "--json"])
    assert r_verify.exit_code == EXIT_ERROR

    # Explicit --override exits 0
    r_override = runner.invoke(
        app, ["team", "check", "FEAT-002", *bad_files, "--context", "verify", "--override", "--json"]
    )
    assert r_override.exit_code == EXIT_OK
    assert json.loads(r_override.output)["overridden"] is True

    # Shared-owner editing shared resource passes cleanly (exit 0)
    r_shared_ok = runner.invoke(
        app,
        ["team", "check", "FEAT-004", "--file", "src/shared/errors/base.py", "--json"],
    )
    assert r_shared_ok.exit_code == EXIT_OK, r_shared_ok.output

    # Policy=strict fails on dev context (exit 1); policy=off passes (exit 0)
    assert (
        runner.invoke(
            app, ["config", "set", "workflow.team.boundary_enforcement", "strict", "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["team", "check", "FEAT-002", "--file", "src/auth/login.py", "--context", "dev", "--json"]).exit_code
        == EXIT_ERROR
    )

    assert (
        runner.invoke(
            app, ["config", "set", "workflow.team.boundary_enforcement", "off", "--no-sync", "--json"]
        ).exit_code
        == EXIT_OK
    )
    assert (
        runner.invoke(app, ["team", "check", "FEAT-002", "--file", "src/auth/login.py", "--context", "dev", "--json"]).exit_code
        == EXIT_OK
    )
