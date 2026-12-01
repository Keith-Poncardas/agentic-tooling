"""Tests for roadmap DAG validation, sequential lock, status transitions, verification gate, and rollups."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def _write_sample_roadmap(paths: ProjectPaths) -> None:
    roadmap = {
        "metadata": {
            "artifact": "roadmap",
            "status": "approved",
            "version": 1,
            "updated_at": "2026-01-01T00:00:00Z",
        },
        "phases": [
            {
                "id": "PHASE-1",
                "title": "Foundation",
                "milestone": "Core ready",
                "status": "PLANNED",
                "specs": [
                    {
                        "id": "P1-S1",
                        "slug": "core-setup",
                        "title": "Core Setup",
                        "objective": "Bootstrap app",
                        "depends_on": [],
                        "acceptance_criteria": ["Installs cleanly"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S2",
                        "slug": "auth-layer",
                        "title": "Auth Layer",
                        "objective": "Add login",
                        "depends_on": ["P1-S1"],
                        "acceptance_criteria": ["Users can authenticate"],
                        "status": "PLANNED",
                    },
                    {
                        "id": "P1-S3",
                        "slug": "legacy-opt",
                        "title": "Legacy Option",
                        "objective": "Old approach",
                        "depends_on": [],
                        "acceptance_criteria": ["Deprecated"],
                        "status": "PLANNED",
                    },
                ],
            }
        ],
    }
    paths.roadmap_yaml_file.write_text(yaml.safe_dump(roadmap, sort_keys=False), encoding="utf-8")


def test_roadmap_cycle_detection(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["init", "cyc", "--no-git", "--non-interactive"])
    root = tmp_path / "cyc"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    cyclic = {
        "metadata": {"artifact": "roadmap", "status": "draft", "version": 1},
        "phases": [
            {
                "id": "PHASE-1",
                "title": "Broken",
                "specs": [
                    {"id": "A", "title": "Spec A", "depends_on": ["B"], "status": "PLANNED"},
                    {"id": "B", "title": "Spec B", "depends_on": ["A"], "status": "PLANNED"},
                ],
            }
        ],
    }
    paths.roadmap_yaml_file.write_text(yaml.safe_dump(cyclic), encoding="utf-8")
    res = runner.invoke(app, ["roadmap", "validate", "--json"])
    assert res.exit_code == 1
    assert "Circular" in res.output


def test_roadmap_full_lifecycle_and_verification_gate(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    runner.invoke(app, ["init", "rm-app", "--no-git", "--non-interactive"])
    root = tmp_path / "rm-app"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)
    _write_sample_roadmap(paths)

    assert runner.invoke(app, ["roadmap", "validate"]).exit_code == 0

    # Next eligible spec must be P1-S1
    nxt = json.loads(runner.invoke(app, ["roadmap", "next", "--json"]).output)
    assert nxt["next"]["id"] == "P1-S1"

    # Cannot start P1-S2 before P1-S1 is IMPLEMENTED
    dep_fail = runner.invoke(app, ["roadmap", "start", "P1-S2"])
    assert dep_fail.exit_code == 1

    # Start P1-S1
    start1 = runner.invoke(app, ["roadmap", "start", "P1-S1", "--json"])
    assert start1.exit_code == 0, start1.output
    assert (root / "specs" / "P1-S1-core-setup").is_dir()

    # Sequential lock blocks starting P1-S3 concurrently without --allow-parallel
    seq_fail = runner.invoke(app, ["roadmap", "start", "P1-S3"])
    assert seq_fail.exit_code == 1

    # Supersede P1-S3 by P1-S2 to preserve history
    sup = runner.invoke(app, ["roadmap", "supersede", "P1-S3", "--by", "P1-S2", "--json"])
    assert sup.exit_code == 0

    # Block and resume P1-S1
    blk = runner.invoke(app, ["roadmap", "block", "P1-S1", "--reason", "Waiting on API key"])
    assert blk.exit_code == 0
    assert "[BLOCKED" in paths.roadmap_md_file.read_text(encoding="utf-8")
    assert runner.invoke(app, ["roadmap", "start", "P1-S1"]).exit_code == 0

    # Complete fails without verification.md
    assert runner.invoke(app, ["roadmap", "complete", "P1-S1"]).exit_code == 1

    # Complete fails with unchecked criteria
    ver_file = root / "specs" / "P1-S1-core-setup" / "verification.md"
    ver_file.write_text("# Verification\n- [ ] Installs cleanly\n", encoding="utf-8")
    assert runner.invoke(app, ["roadmap", "complete", "P1-S1"]).exit_code == 1

    # Complete succeeds when verification.md checks off criteria
    ver_file.write_text("# Verification\n- [x] Installs cleanly — verified\n", encoding="utf-8")
    comp1 = runner.invoke(app, ["roadmap", "complete", "P1-S1", "--json"])
    assert comp1.exit_code == 0, comp1.output
    assert json.loads(comp1.output)["phase_status"] == "IN PROGRESS"

    # Now start and complete P1-S2 -> PHASE-1 rolls up to IMPLEMENTED (ignoring SUPERSEDED P1-S3)
    assert runner.invoke(app, ["roadmap", "start", "P1-S2"]).exit_code == 0
    (root / "specs" / "P1-S2-auth-layer" / "verification.md").write_text(
        "# Verification\n- [x] Users can authenticate\n",
        encoding="utf-8",
    )
    comp2 = runner.invoke(app, ["roadmap", "complete", "P1-S2", "--json"])
    assert comp2.exit_code == 0, comp2.output
    assert json.loads(comp2.output)["phase_status"] == "IMPLEMENTED"

    md_text = paths.roadmap_md_file.read_text(encoding="utf-8")
    assert "PHASE-1 — Foundation  [STATUS: IMPLEMENTED]" in md_text
    assert "[SUPERSEDED ]" in md_text
