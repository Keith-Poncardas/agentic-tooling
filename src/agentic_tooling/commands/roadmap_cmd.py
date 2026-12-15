"""`atool roadmap` subcommands for managing `roadmap.yaml` and `ROADMAP.md`."""

from __future__ import annotations

from typing import Annotated

import typer

from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths
from agentic_tooling.roadmap import (
    RoadmapError,
    add_change_spec,
    block_spec,
    complete_spec,
    get_next_eligible_spec,
    load_roadmap,
    save_roadmap,
    start_spec,
    supersede_spec,
    sync_roadmap_upstream_hashes,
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
        config = load_config(paths.config_file)
        res = complete_spec(paths, spec_id=spec_id, force=force, config=config)
    except (ProjectNotInitializedError, ConfigError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **res.to_dict()})
        return
    console.print(
        f"[bold green]Completed[/bold green] [cyan]{res.spec_id}[/cyan] -> [bold]{res.status}[/bold] "
        f"(phase {res.phase_id}: {res.phase_status})"
    )


@roadmap_app.command("add")
def roadmap_add(
    kind: Annotated[
        str,
        typer.Option("--kind", "-k", help="Change type: 'feature' (FEAT-NNN) or 'fix' (FIX-NNN)."),
    ],
    title: Annotated[
        str,
        typer.Option("--title", "-t", help="Concise title for the feature or bug fix."),
    ],
    objective: Annotated[
        str,
        typer.Option("--objective", "-o", help="Short objective or symptom -> root-cause summary."),
    ] = "",
    phase: Annotated[
        str | None,
        typer.Option(
            "--phase",
            "-p",
            help="Target phase ID (defaults to auto-managed FEATURES or FIXES phase).",
        ),
    ] = None,
    phase_title: Annotated[
        str | None,
        typer.Option(
            "--phase-title",
            help="Title for a new named phase when --phase does not yet exist (e.g., for an epic batch).",
        ),
    ] = None,
    phase_milestone: Annotated[
        str | None,
        typer.Option(
            "--phase-milestone",
            help="Optional milestone summary when creating a new named phase.",
        ),
    ] = None,
    depends_on: Annotated[
        list[str] | None,
        typer.Option("--depends-on", "-d", help="Upstream spec ID dependency (repeatable)."),
    ] = None,
    criteria: Annotated[
        list[str] | None,
        typer.Option("--criteria", "-c", help="Acceptance criterion (repeatable)."),
    ] = None,
    start: Annotated[
        bool,
        typer.Option(
            "--start",
            help="Immediately transition to IN PROGRESS and create specs/<id>-<slug>/ workspace.",
        ),
    ] = False,
    allow_parallel: Annotated[
        bool,
        typer.Option(
            "--allow-parallel",
            help="Override sequential single-active-spec policy when used with --start.",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Register a Day-2 feature (`FEAT-NNN`) or bug fix (`FIX-NNN`) into `roadmap.yaml`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        res = add_change_spec(
            paths=paths,
            config=config,
            kind=kind,
            title=title,
            objective=objective,
            phase_id=phase,
            phase_title=phase_title,
            phase_milestone=phase_milestone,
            depends_on=depends_on,
            acceptance_criteria=criteria,
            start=start,
            allow_parallel=allow_parallel,
        )
    except (ProjectNotInitializedError, ConfigError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **res.to_dict()})
        return
    verb = "Added & started" if start else "Added"
    console.print(
        f"[bold green]{verb}[/bold green] [cyan]{res.spec_id}[/cyan] -> [bold]{res.status}[/bold] "
        f"(phase {res.phase_id}: {res.phase_status})"
    )
    if res.spec_dir:
        console.print(f"  Workspace: {res.spec_dir}")
    if res.git_message:
        console.print(f"  Git: {res.git_message}")


@roadmap_app.command("sync-hashes")
def roadmap_sync_hashes(
    include_active_specs: Annotated[
        bool,
        typer.Option(
            "--include-active-specs",
            help="Also refresh upstream hashes on PLANNED/IN PROGRESS spec.md and fix.md files.",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Re-baseline `roadmap.yaml` upstream hashes after an approved Day-2 doc delta."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        result = sync_roadmap_upstream_hashes(
            paths, config, include_active_specs=include_active_specs
        )
    except (ProjectNotInitializedError, ConfigError, RoadmapError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **result})
        return
    console.print(
        f"[bold green]Synced upstream hashes[/bold green] across {len(result['updated_files'])} file(s)."
    )
    for rel in result["updated_files"]:
        console.print(f"  • Updated {rel}")
