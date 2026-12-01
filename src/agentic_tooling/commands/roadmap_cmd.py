"""`atool roadmap` subcommands for managing `roadmap.yaml` and `ROADMAP.md`."""

from __future__ import annotations

from typing import Annotated

import typer

from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths
from agentic_tooling.roadmap import (
    RoadmapError,
    block_spec,
    complete_spec,
    get_next_eligible_spec,
    load_roadmap,
    save_roadmap,
    start_spec,
    supersede_spec,
    validate_roadmap_data,
)

roadmap_app = typer.Typer(
    help="Validate, render, and transition specifications in docs/roadmap/roadmap.yaml."
)


@roadmap_app.command("validate")
def roadmap_validate(
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Validate `docs/roadmap/roadmap.yaml` schema, statuses, and acyclic dependencies."""
    try:
        paths = get_project_paths()
        data = load_roadmap(paths)
        spec_ids = validate_roadmap_data(data)
    except (ProjectNotInitializedError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json(
            {"status": "ok", "valid": True, "spec_count": len(spec_ids), "spec_ids": spec_ids}
        )
        return
    console.print(
        f"[bold green]Roadmap valid:[/bold green] {len(spec_ids)} specification(s) verified."
    )


@roadmap_app.command("render")
def roadmap_render(
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Validate `roadmap.yaml`, roll up phase statuses, and regenerate `docs/roadmap/ROADMAP.md`."""
    try:
        paths = get_project_paths()
        data = load_roadmap(paths)
        save_roadmap(paths, data)
    except (ProjectNotInitializedError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    rel = paths.roadmap_md_file.relative_to(paths.root).as_posix()
    if as_json:
        emit_json({"status": "ok", "rendered": rel})
        return
    console.print(f"[bold green]Rendered[/bold green] {rel}")


@roadmap_app.command("next")
def roadmap_next(
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Show the next eligible `PLANNED` specification whose dependencies are all `IMPLEMENTED`."""
    try:
        paths = get_project_paths()
        data = load_roadmap(paths)
        nxt = get_next_eligible_spec(data)
    except (ProjectNotInitializedError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", "next": nxt})
        return

    if nxt is None:
        console.print("[yellow]No eligible PLANNED specification found.[/yellow]")
        return
    console.print(
        f"[bold cyan]{nxt['id']}[/bold cyan] — {nxt['title']} "
        f"[dim]({nxt['phase_id']}: {nxt['phase_title']})[/dim]"
    )
    if nxt.get("objective"):
        console.print(f"  Objective: {nxt['objective']}")


@roadmap_app.command("start")
def roadmap_start(
    spec_id: Annotated[str, typer.Argument(help="Specification ID to start (e.g., P1-S1).")],
    allow_parallel: Annotated[
        bool,
        typer.Option("--allow-parallel", help="Override sequential single-active-spec policy."),
    ] = False,
    force: Annotated[
        bool,
        typer.Option("--force", help="Bypass unmet dependency and parallel checks."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Mark a specification `IN PROGRESS`, create its workspace, and re-render `ROADMAP.md`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        res = start_spec(paths, config, spec_id=spec_id, allow_parallel=allow_parallel, force=force)
    except (ProjectNotInitializedError, ConfigError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **res.to_dict()})
        return
    console.print(
        f"[bold green]Started[/bold green] [cyan]{res.spec_id}[/cyan] -> [bold]{res.status}[/bold] "
        f"(phase {res.phase_id}: {res.phase_status})"
    )
    if res.spec_dir:
        console.print(f"  Workspace: {res.spec_dir}")
    if res.git_message:
        console.print(f"  Git: {res.git_message}")


@roadmap_app.command("block")
def roadmap_block(
    spec_id: Annotated[str, typer.Argument(help="Specification ID to block.")],
    reason: Annotated[str, typer.Option("--reason", "-r", help="Explanation of the blocker.")],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Mark a specification `BLOCKED` with an explicit reason."""
    try:
        paths = get_project_paths()
        res = block_spec(paths, spec_id=spec_id, reason=reason)
    except (ProjectNotInitializedError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **res.to_dict()})
        return
    console.print(f"[bold yellow]Blocked[/bold yellow] [cyan]{res.spec_id}[/cyan]: {reason}")


@roadmap_app.command("supersede")
def roadmap_supersede(
    spec_id: Annotated[str, typer.Argument(help="Specification ID being superseded.")],
    by: Annotated[str, typer.Option("--by", help="Replacement specification ID.")],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Mark a specification `SUPERSEDED` while preserving audit history."""
    try:
        paths = get_project_paths()
        res = supersede_spec(paths, spec_id=spec_id, by_id=by)
    except (ProjectNotInitializedError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **res.to_dict()})
        return
    console.print(f"[bold yellow]Superseded[/bold yellow] [cyan]{res.spec_id}[/cyan] -> `{by}`")


@roadmap_app.command("complete")
def roadmap_complete(
    spec_id: Annotated[str, typer.Argument(help="Specification ID to stamp IMPLEMENTED.")],
    force: Annotated[
        bool,
        typer.Option("--force", help="Skip verification.md audit gate (not recommended)."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Validate `verification.md`, stamp spec `IMPLEMENTED`, roll up phase, and render `ROADMAP.md`."""
    try:
        paths = get_project_paths()
        res = complete_spec(paths, spec_id=spec_id, force=force)
    except (ProjectNotInitializedError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **res.to_dict()})
        return
    console.print(
        f"[bold green]Completed[/bold green] [cyan]{res.spec_id}[/cyan] -> [bold]IMPLEMENTED[/bold] "
        f"(phase {res.phase_id}: {res.phase_status})"
    )
