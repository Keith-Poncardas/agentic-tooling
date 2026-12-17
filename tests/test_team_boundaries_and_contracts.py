"""Tests for FEAT-007: architectural boundaries, shared resources, contracts, assignment, and validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.cli import app
from agentic_tooling.frontmatter import parse_frontmatter, render_frontmatter
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.team_boundaries import (
    paths_overlap,
    save_architecture_map,
    starter_architecture_map_data,
)

runner = CliRunner()


def _bootstrap_team_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str = "team-proj") -> ProjectPaths:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        ["init", name, "--team", "--team-preset", "standard", "--agent", "antigravity", "--no-git", "--no-db", "--no-design", "-y", "--json"],
    )
    assert res.exit_code == EXIT_OK, res.output
    root = tmp_path / name
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)

    # Register three roster members (plat acts as Lead / shared-resource owner under fail-closed authz)
    for args in (
        ["team", "member", "add", "plat", "--name", "Priya", "--role", "lead", "--email", "priya@example.com", "--json"],
    ):
        r = runner.invoke(app, args)
        assert r.exit_code == EXIT_OK, r.output
    monkeypatch.setenv("ATOOL_DEVELOPER", "plat")
    for args in (
        ["team", "member", "add", "dev-a", "--name", "Alice", "--role", "developer", "--email", "alice@example.com", "--json"],
        ["team", "member", "add", "dev-b", "--name", "Bob", "--role", "developer", "--email", "bob@example.com", "--json"],
    ):
        r = runner.invoke(app, args)
        assert r.exit_code == EXIT_OK, r.output

    # Bootstrap roadmap with 3 features
    for title in ("Authentication", "User Management", "Shared Core Errors"):
        r = runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", title, "--json"],
        )
        assert r.exit_code == EXIT_OK, r.output

    return paths


def _mark_contract_approved(contract_path: Path) -> None:
    meta, body = parse_frontmatter(contract_path.read_text(encoding="utf-8"))
    meta["status"] = "approved"
    clean_body = body.replace(
        "- [ ] Finalize exact interface payloads, error cases, and compatibility guarantees before approving this contract.",
        "None — all ambiguities resolved.",
    )
    contract_path.write_text(render_frontmatter(meta, clean_body), encoding="utf-8", newline="\n")


def test_paths_overlap_handles_globs_directories_and_disjoint_siblings() -> None:
    assert paths_overlap("src/auth/**", "src/auth/**") is True
    assert paths_overlap("src/**", "src/auth/**") is True
    assert paths_overlap("src/auth/**", "src/auth/login.py") is True
    assert paths_overlap("src/auth", "src/auth/login.py") is True
    assert paths_overlap(r"src\auth\**", "src/auth/service.py") is True
    assert paths_overlap("src/auth/*.py", "src/auth/**") is True
    assert paths_overlap("src/auth/*.py", "src/auth/login.py") is True
    assert paths_overlap("migrations/*.sql", "migrations/001_users.sql") is True

    # Disjoint patterns must NOT falsely overlap
    assert paths_overlap("src/auth/**", "src/users/**") is False
    assert paths_overlap("src/auth", "src/auth-admin/x.py") is False
    assert paths_overlap("src/auth/login.py", "src/auth/logout.py") is False
    assert paths_overlap("src/auth/*.py", "src/auth/*.ts") is False
    assert paths_overlap("migrations/001_*.sql", "migrations/002_*.sql") is False


def test_team_scaffolding_contracts_module_inheritance_and_clean_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _bootstrap_team_project(tmp_path, monkeypatch)

    # Starter architecture-map.yaml was created with Unix LF
    assert paths.team_architecture_map_file.is_file()
    assert b"\r\n" not in paths.team_architecture_map_file.read_bytes()

    # Create contracts via CLI
    r_c1 = runner.invoke(
        app,
        [
            "team",
            "contract",
            "new",
            "auth-api",
            "--owner",
            "dev-a",
            "--kind",
            "api",
            "--provider",
            "auth",
            "--consumer",
            "users",
            "--title",
            "Auth Token API",
            "--json",
        ],
    )
    assert r_c1.exit_code == EXIT_OK, r_c1.output
    c1_data = json.loads(r_c1.output)["contract"]
    assert c1_data["id"] == "auth-api"
    assert c1_data["contract_status"] == "draft"
    assert c1_data["unresolved_ambiguities"] == 1
    assert b"\r\n" not in (paths.team_contracts_dir / "auth-api.md").read_bytes()

    # Duplicate contract ID & unknown owner rejected
    assert (
        runner.invoke(app, ["team", "contract", "new", "auth-api", "--owner", "dev-a", "--json"]).exit_code
        == EXIT_ERROR
    )
    assert (
        runner.invoke(app, ["team", "contract", "new", "other-api", "--owner", "ghost", "--json"]).exit_code
        == EXIT_ERROR
    )

    assert (
        runner.invoke(
            app,
            ["team", "contract", "new", "core-errors", "--owner", "plat", "--kind", "service", "--json"],
        ).exit_code
        == EXIT_OK
    )

    # Populate valid disjoint architecture-map.yaml
    arch = starter_architecture_map_data()
    arch["modules"] = [
        {
            "id": "auth",
            "name": "Authentication",
            "owner": "dev-a",
            "paths": ["src/auth/**", "tests/auth/**"],
            "db_schemas": ["users", "sessions"],
            "migration_paths": ["migrations/auth/**"],
            "provides_contracts": ["auth-api"],
            "consumes_contracts": ["core-errors"],
        },
        {
            "id": "users",
            "name": "User Management",
            "owner": "dev-b",
            "paths": ["src/users/**", "tests/users/**"],
            "db_schemas": ["profiles"],
            "migration_paths": ["migrations/users/**"],
            "provides_contracts": [],
            "consumes_contracts": ["auth-api", "core-errors"],
        },
    ]
    arch["shared_resources"] = [
        {
            "id": "core-errors",
            "kind": "utility",
            "name": "Core Errors",
            "owner": "plat",
            "foundation_spec": "FEAT-003",
            "paths": ["src/shared/errors/**"],
            "contract": "core-errors",
            "read_only_for_consumers": True,
        }
    ]
    save_architecture_map(paths, arch)

    # Assign FEAT-001 inheriting auth module and FEAT-002 inheriting users module
    r_a1 = runner.invoke(
        app,
        [
            "team",
            "assign",
            "FEAT-001",
            "--owner",
            "dev-a",
            "--module",
            "auth",
            "--shared",
            "core-errors",
            "--json",
        ],
    )
    assert r_a1.exit_code == EXIT_OK, r_a1.output
    a1 = json.loads(r_a1.output)["assignment"]
    assert a1["owned_paths"] == ["src/auth/**", "tests/auth/**"]
    assert a1["db_schemas"] == ["users", "sessions"]
    assert a1["provides_contracts"] == ["auth-api"]
    assert a1["consumes_contracts"] == ["core-errors"]
    assert (paths.team_features_dir / "FEAT-001.yaml").is_file()
    assert b"\r\n" not in (paths.team_features_dir / "FEAT-001.yaml").read_bytes()

    r_a2 = runner.invoke(
        app,
        [
            "team",
            "assign",
            "FEAT-002",
            "--owner",
            "dev-b",
            "--module",
            "users",
            "--shared",
            "core-errors",
            "--integration-point",
            "Verify auth token middleware with FEAT-001",
            "--json",
        ],
    )
    assert r_a2.exit_code == EXIT_OK, r_a2.output
    # Consumed contracts are still draft -> warnings reported, validate exits 2
    val_warn = runner.invoke(app, ["team", "validate", "--json"])
    assert val_warn.exit_code == EXIT_WARN, val_warn.output
    warn_payload = json.loads(val_warn.output)
    assert warn_payload["valid"] is True
    assert any(f["code"] == "unapproved_consumed_contract" for f in warn_payload["findings"])

    # Approve both contracts -> validate exits 0 with 0 findings
    _mark_contract_approved(paths.team_contracts_dir / "auth-api.md")
    _mark_contract_approved(paths.team_contracts_dir / "core-errors.md")

    val_ok = runner.invoke(app, ["team", "validate", "--json"])
    assert val_ok.exit_code == EXIT_OK, val_ok.output
    ok_payload = json.loads(val_ok.output)
    assert ok_payload["valid"] is True
    assert ok_payload["findings"] == []
    assert ok_payload["summary"]["modules"] == 2
    assert ok_payload["summary"]["shared_resources"] == 1
    assert ok_payload["summary"]["contracts_approved"] == 2
    assert ok_payload["summary"]["assigned_features"] == 2

    # List contracts with filter & enriched status
    lst_approved = json.loads(
        runner.invoke(app, ["team", "contract", "list", "--status", "approved", "--json"]).output
    )
    assert lst_approved["count"] == 2
    st_data = json.loads(runner.invoke(app, ["team", "status", "--json"]).output)
    assert st_data["workspace"]["architecture_map_exists"] is True
    assert st_data["architecture"] == {
        "modules_count": 2,
        "shared_resources_count": 1,
        "contracts_total": 2,
        "contracts_approved": 2,
        "assigned_features_count": 2,
    }

    # Unassign FEAT-002 cleanly
    r_un = runner.invoke(app, ["team", "unassign", "FEAT-002", "--json"])
    assert r_un.exit_code == EXIT_OK, r_un.output
    assert not (paths.team_features_dir / "FEAT-002.yaml").exists()
    assert runner.invoke(app, ["team", "unassign", "FEAT-002", "--json"]).exit_code == EXIT_ERROR


def test_validate_and_assign_detect_overlaps_db_conflicts_shared_collisions_and_missing_contracts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _bootstrap_team_project(tmp_path, monkeypatch, name="conflict-proj")

    assert (
        runner.invoke(
            app, ["team", "contract", "new", "auth-api", "--owner", "dev-a", "--json"]
        ).exit_code
        == EXIT_OK
    )
    _mark_contract_approved(paths.team_contracts_dir / "auth-api.md")

    # Configure shared resource owned by plat
    arch = starter_architecture_map_data()
    arch["shared_resources"] = [
        {
            "id": "ui-kit",
            "kind": "component",
            "name": "Shared UI Kit",
            "owner": "plat",
            "paths": ["src/shared/ui/**"],
        }
    ]
    save_architecture_map(paths, arch)

    # Assign FEAT-001 to dev-a
    r1 = runner.invoke(
        app,
        [
            "team",
            "assign",
            "FEAT-001",
            "--owner",
            "dev-a",
            "--path",
            "src/auth/**",
            "--db-schema",
            "users",
            "--migration-path",
            "migrations/auth/**",
            "--provides",
            "auth-api",
            "--json",
        ],
    )
    assert r1.exit_code == EXIT_OK, r1.output

    # Assigning FEAT-002 to dev-b with overlapping path fails cleanly (blocked before write)
    r_overlap = runner.invoke(
        app,
        [
            "team",
            "assign",
            "FEAT-002",
            "--owner",
            "dev-b",
            "--path",
            "src/auth/profile.py",
            "--json",
        ],
    )
    assert r_overlap.exit_code == EXIT_ERROR
    assert "feature_path_overlap" in r_overlap.output
    assert not (paths.team_features_dir / "FEAT-002.yaml").exists()

    # Overlapping shared resource path fails
    r_shared = runner.invoke(
        app,
        [
            "team",
            "assign",
            "FEAT-002",
            "--owner",
            "dev-b",
            "--path",
            "src/shared/ui/button.tsx",
            "--json",
        ],
    )
    assert r_shared.exit_code == EXIT_ERROR
    assert "shared_path_collision" in r_shared.output

    # Duplicate DB schema & migration path & duplicate contract provider fail
    r_db = runner.invoke(
        app,
        [
            "team",
            "assign",
            "FEAT-002",
            "--owner",
            "dev-b",
            "--path",
            "src/users/**",
            "--db-schema",
            "USERS",
            "--migration-path",
            "migrations/auth/002.sql",
            "--provides",
            "auth-api",
            "--consumes",
            "missing-contract",
            "--json",
        ],
    )
    assert r_db.exit_code == EXIT_ERROR
    assert "db_schema_conflict" in r_db.output
    assert "db_migration_path_overlap" in r_db.output
    assert "duplicate_contract_provider" in r_db.output
    assert "missing_contract" in r_db.output

    # Passing --force persists it, and `atool team validate --json` exits 1 reporting all error codes
    r_forced = runner.invoke(
        app,
        [
            "team",
            "assign",
            "FEAT-002",
            "--owner",
            "dev-b",
            "--path",
            "src/users/**",
            "--db-schema",
            "users",
            "--consumes",
            "missing-contract",
            "--force",
            "--json",
        ],
    )
    assert r_forced.exit_code == EXIT_OK, r_forced.output
    assert json.loads(r_forced.output)["forced"] is True

    # Introduce module overlap, unowned shared resource, and malformed contract frontmatter
    arch["modules"] = [
        {"id": "m1", "name": "M1", "owner": "dev-a", "paths": ["src/core/**"], "db_schemas": ["orders"]},
        {"id": "m2", "name": "M2", "owner": "ghost", "paths": ["src/core/sub/**"], "db_schemas": ["orders"]},
    ]
    arch["shared_resources"].append({"id": "orphan-util", "kind": "utility", "name": "Orphan", "owner": "", "paths": []})
    save_architecture_map(paths, arch)
    (paths.team_contracts_dir / "bad.md").write_text("---\nartifact: spec\n---\n# Bad\n", encoding="utf-8")

    val_err = runner.invoke(app, ["team", "validate", "--json"])
    assert val_err.exit_code == EXIT_ERROR
    codes = {f["code"] for f in json.loads(val_err.output)["findings"]}
    assert {
        "module_path_overlap",
        "db_schema_conflict",
        "unknown_owner",
        "unowned_shared_resource",
        "empty_shared_resource_paths",
        "missing_contract",
        "invalid_contract_frontmatter",
    }.issubset(codes)
