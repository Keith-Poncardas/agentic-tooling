"""End-to-end 6-phase SDD lifecycle test simulating a real developer + AI agent session."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml
from typer.testing import CliRunner

from agentic_tooling import EXIT_OK
from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def test_full_six_phase_end_to_end_workflow(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    # Phase 1: Initialize project
    init_res = runner.invoke(
        app,
        [
            "init",
            "invoice-hub",
            "--agent",
            "antigravity,claude,cursor,copilot,gemini",
            "--no-git",
            "--non-interactive",
            "--json",
        ],
    )
    assert init_res.exit_code == EXIT_OK, init_res.output
    root = tmp_path / "invoice-hub"
    paths = ProjectPaths(root)
    monkeypatch.chdir(root)

    # Configure a real automated check command
    py = f'"{sys.executable}"'
    assert (
        runner.invoke(
            app, ["config", "set", "commands.test", f'{py} -c "assert 1 + 1 == 2"']
        ).exit_code
        == EXIT_OK
    )

    # Phase 2: Capture raw requirements & generate draft Project Context
    paths.raw_requirements_file.write_text(
        "# Raw Project Requirements\n\n## Raw Input — 2026-12-01\nBuild an invoicing API.\n",
        encoding="utf-8",
    )
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n# Invoice Hub Context\n",
        encoding="utf-8",
    )

    # Phase 3: Grill refines context -> developer approves
    assert runner.invoke(app, ["approve", "project-context"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["check", "--phase", "db"]).exit_code == EXIT_OK

    # Phase 4a: Generate Mermaid ERD & DB Architecture -> developer approves
    paths.database_erd_file.write_text(
        "---\nartifact: database-erd\nstatus: draft\nversion: 1\n---\n\n"
        "```mermaid\nerDiagram\n  INVOICE { uuid id PK }\n```\n",
        encoding="utf-8",
    )
    paths.database_architecture_file.write_text(
        "---\nartifact: database-architecture\nstatus: draft\nversion: 1\n---\n\n# PostgreSQL Design\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "database"]).exit_code == EXIT_OK

    # Phase 4b: Generate UI/UX Design System -> developer approves
    assert runner.invoke(app, ["check", "--phase", "design"]).exit_code == EXIT_OK
    paths.design_system_file.write_text(
        "---\nartifact: design-system\nstatus: draft\nversion: 1\n---\n\n# Invoice Hub Design System\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "design"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["check", "--phase", "roadmap"]).exit_code == EXIT_OK

    # Phase 5: Generate roadmap.yaml, validate, render, and approve
    roadmap_data = {
        "metadata": {"artifact": "roadmap", "status": "draft", "version": 1},
        "phases": [
            {
                "id": "PHASE-1",
                "title": "Invoice Core",
                "milestone": "Create and read invoices",
                "specs": [
                    {
                        "id": "P1-S1",
                        "slug": "invoice-crud",
                        "title": "Invoice CRUD",
                        "objective": "Implement invoice creation and retrieval",
                        "depends_on": [],
                        "acceptance_criteria": ["POST /invoices creates an invoice"],
                        "status": "PLANNED",
                    }
                ],
            }
        ],
    }
    paths.roadmap_yaml_file.write_text(
        yaml.safe_dump(roadmap_data, sort_keys=False), encoding="utf-8"
    )
    assert runner.invoke(app, ["roadmap", "validate"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["approve", "roadmap"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["roadmap", "render"]).exit_code == EXIT_OK
    assert runner.invoke(app, ["check", "--phase", "spec"]).exit_code == EXIT_OK

    # Phase 6: Start spec, approve spec.md, plan, implement, verify, and complete
    assert runner.invoke(app, ["roadmap", "start", "P1-S1"]).exit_code == EXIT_OK
    spec_dir = root / "specs" / "P1-S1-invoice-crud"
    (spec_dir / "spec.md").write_text(
        "---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n# P1-S1\n- [ ] POST /invoices\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "spec", "P1-S1"]).exit_code == EXIT_OK
    (spec_dir / "plan.md").write_text("# Plan\nImplement invoice route.\n", encoding="utf-8")
    (spec_dir / "tasks.md").write_text("- [x] Implement invoice route\n", encoding="utf-8")

    # Run automated verify & write verification.md
    ver_res = runner.invoke(app, ["verify", "P1-S1", "--json"])
    assert ver_res.exit_code == EXIT_OK
    assert json.loads(ver_res.output)["status"] == "passed"
    (spec_dir / "verification.md").write_text(
        "# Verification\n- [x] POST /invoices creates an invoice\n",
        encoding="utf-8",
    )

    comp = runner.invoke(app, ["roadmap", "complete", "P1-S1", "--json"])
    assert comp.exit_code == EXIT_OK
    assert json.loads(comp.output)["phase_status"] == "IMPLEMENTED"

    # Final status check is 100% clean (exit 0)
    final_status = runner.invoke(app, ["status", "--json"])
    assert final_status.exit_code == EXIT_OK
    status_data = json.loads(final_status.output)
    assert status_data["check"]["status"] == "ok"
    assert status_data["roadmap"]["phases"][0]["status"] == "IMPLEMENTED"
