"""`atool check`, `atool approve`, and `atool status` commands."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.table import Table

from agentic_tooling import EXIT_OK
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config
from agentic_tooling.frontmatter import ArtifactError, approve_artifact, check_project_state
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths
from agentic_tooling.roadmap import RoadmapError, compute_phase_status, load_roadmap
from agentic_tooling.team import TeamError


def check_command(
    phase: Annotated[
        str | None,
        typer.Option(
            "--phase",
            "-p",
            help="Phase gate to validate (context, grill, db, design, roadmap, spec, plan, implement, verify, feature, fix).",
        ),
    ] = None,
    spec: Annotated[
        str | None,
        typer.Option(
            "--spec",
            "-s",
            help="Optional spec, fix, or batch ID (e.g., FEAT-001, FIX-001, BATCH-001) to validate approval & ambiguity gates.",
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output for AI agent consumption."),
    ] = False,
) -> None:
    """Validate prerequisite approval gates and detect upstream SHA-256 hash drift."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    report = check_project_state(paths, config, phase=phase, spec_id=spec)
    if as_json:
        emit_json(report.to_dict())
        raise typer.Exit(code=report.exit_code)

    color = {"ok": "green", "warn": "yellow", "error": "red"}[report.summary_status]
    console.print(
        f"[bold {color}]Check ({report.phase or 'all'}): {report.summary_status.upper()}[/bold {color}]"
    )
    if not report.findings:
        console.print("All checked prerequisites are approved with no upstream drift.")
    else:
        for finding in report.findings:
            badge = "[red]ERROR[/red]" if finding.level == "error" else "[yellow]WARN[/yellow]"
            console.print(f"  {badge} [{finding.artifact}] ({finding.code}): {finding.message}")

    raise typer.Exit(code=report.exit_code)


def approve_command(
    artifact: Annotated[
        str,
        typer.Argument(
            help="Artifact to approve: project-context, database, design, roadmap, architecture-map, contract, spec, fix, or batch."
        ),
    ],
    spec_id: Annotated[
        str | None,
        typer.Argument(
            help="Target ID (required when artifact is 'spec', 'fix', 'batch', or 'contract', e.g., FEAT-001, auth-api)."
        ),
    ] = None,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            help="Override unresolved Open Questions & Ambiguities gate (not recommended).",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Explicitly approve an artifact, bumping its version and recording upstream hashes."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        result = approve_artifact(paths, config, artifact=artifact, spec_id=spec_id, force=force)
    except (ProjectNotInitializedError, ConfigError, ArtifactError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **result.to_dict()})
        return

    console.print(
        f"[bold green]Approved[/bold green] [cyan]{result.artifact}[/cyan] "
        f"(v{result.version}, hash {result.content_hash[:8]})"
    )
    for rel in result.files_updated:
        console.print(f"  • Updated {rel}")


def status_command(
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON status dashboard."),
    ] = False,
) -> None:
    """Display project approval state, upstream drift warnings, and roadmap progress."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    report = check_project_state(paths, config, phase=None)
    roadmap_summary = _collect_roadmap_summary(paths)

    design_cfg = config["workflow"]["design"]
    design_enabled = bool(design_cfg["enabled"])
    preferred_design = str(design_cfg.get("preferred_skill", "") or "")

    payload = {
        "project": config["project"]["name"],
        "root": paths.root.as_posix(),
        "enabled_agents": config["agents"]["enabled"],
        "database_enabled": config["workflow"]["database"]["enabled"],
        "design_enabled": design_enabled,
        "preferred_design_skill": preferred_design,
        "check": report.to_dict(),
        "roadmap": roadmap_summary,
    }
    if as_json:
        emit_json(payload)
        raise typer.Exit(code=EXIT_OK)

    design_banner = (
        f"enabled (skill: {preferred_design})"
        if design_enabled and preferred_design
        else ("enabled" if design_enabled else "not-applicable")
    )

    console.print(
        Panel.fit(
            f"[bold cyan]{config['project']['name']}[/bold cyan]  ({paths.root})\n"
            f"Agents: {', '.join(['generic', *config['agents']['enabled']])} | "
            f"Database: {'enabled' if config['workflow']['database']['enabled'] else 'not-applicable'} | "
            f"Design: {design_banner}",
            title="atool status",
        )
    )

    art_table = Table(title="Workflow Artifacts")
    art_table.add_column("Artifact", style="bold")
    art_table.add_column("Exists")
    art_table.add_column("Status")
    art_table.add_column("Version")
    art_table.add_column("Hash")
    for name, state in report.artifacts.items():
        art_table.add_row(
            name,
            "yes" if state.exists else "no",
            state.status or "-",
            f"v{state.version}" if state.version is not None else "-",
            state.content_hash[:8] if state.content_hash else "-",
        )
    console.print(art_table)

    if roadmap_summary["exists"]:
        rm_table = Table(title="Roadmap Progress")
        rm_table.add_column("Phase", style="bold")
        rm_table.add_column("Status")
        rm_table.add_column("Implemented / Active")
        for p in roadmap_summary["phases"]:
            rm_table.add_row(
                f"{p['id']} — {p['title']}", p["status"], f"{p['implemented']}/{p['active']}"
            )
        console.print(rm_table)
        if roadmap_summary["in_progress"]:
            console.print(
                f"[bold cyan]In Progress:[/bold cyan] {', '.join(roadmap_summary['in_progress'])}"
            )
    else:
        console.print("[dim]Roadmap not generated yet (run /agentic-roadmap after Phase 4).[/dim]")

    if report.findings:
        console.print("\n[bold yellow]Gate / Drift Findings:[/bold yellow]")
        for f in report.findings:
            console.print(f"  - [{f.level.upper()}] {f.artifact}: {f.message}")


def _collect_roadmap_summary(paths) -> dict:
    try:
        data = load_roadmap(paths)
    except RoadmapError:
        return {"exists": False, "phases": [], "in_progress": []}

    phases_out = []
    in_progress = []
    for phase in data.get("phases", []):
        specs = phase.get("specs", [])
        active = [s for s in specs if str(s.get("status", "")).upper() != "SUPERSEDED"]
        impl = [s for s in active if str(s.get("status", "")).upper() == "IMPLEMENTED"]
        for s in active:
            if str(s.get("status", "")).upper() == "IN PROGRESS":
                in_progress.append(str(s["id"]))
        phases_out.append(
            {
                "id": phase.get("id", ""),
                "title": phase.get("title", ""),
                "status": compute_phase_status(specs),
                "implemented": len(impl),
                "active": len(active),
            }
        )
    return {"exists": True, "phases": phases_out, "in_progress": in_progress}
