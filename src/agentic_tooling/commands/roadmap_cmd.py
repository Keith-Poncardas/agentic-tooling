"""`atool roadmap` subcommands for managing `roadmap.yaml` and `ROADMAP.md`."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.table import Table

from agentic_tooling import EXIT_WARN
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths
from agentic_tooling.roadmap import (
    VALID_SPEC_COORDINATION,
    VALID_SPEC_PRIORITIES,
    RoadmapError,
    add_change_spec,
    block_spec,
    complete_spec,
    get_next_eligible_spec,
    get_team_next_work,
    load_roadmap,
    save_roadmap,
    start_spec,
    supersede_spec,
    sync_roadmap_upstream_hashes,
    validate_roadmap_data,
)
from agentic_tooling.team import TeamError, is_team_mode, list_members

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
        known_members: set[str] | None = None
        if paths.config_file.is_file():
            config = load_config(paths.config_file)
            if is_team_mode(config):
                members = list_members(paths)
                if members:
                    known_members = {m.id for m in members}
        spec_ids = validate_roadmap_data(data, known_members=known_members)
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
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
        config = load_config(paths.config_file) if paths.config_file.is_file() else None
        data = load_roadmap(paths)
        save_roadmap(paths, data, config=config)
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    rel = paths.roadmap_md_file.relative_to(paths.root).as_posix()
    if as_json:
        emit_json({"status": "ok", "rendered": rel})
        return
    console.print(f"[bold green]Rendered[/bold green] {rel}")


@roadmap_app.command("next")
def roadmap_next(
    dev: Annotated[
        str | None,
        typer.Option(
            "--dev",
            help="Read-only developer ID override in Team Mode (inspects that member's authorized queue).",
        ),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Show the next eligible `PLANNED` specification (role-filtered in Team Mode)."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file) if paths.config_file.is_file() else None
        data = load_roadmap(paths)
        team_mode = config is not None and is_team_mode(config)
        if team_mode:
            assert config is not None
            team_view = get_team_next_work(
                paths,
                config,
                explicit_dev=dev,
                roadmap_data=data,
            )
        else:
            nxt = get_next_eligible_spec(data)
            team_view = None
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    if team_view is not None:
        if not team_view["resolved"]:
            payload = {"status": "warn", **team_view}
            if as_json:
                emit_json(payload)
                raise typer.Exit(code=EXIT_WARN)
            console.print(f"[yellow]Active developer unresolved:[/yellow] {team_view['hint']}")
            raise typer.Exit(code=EXIT_WARN)

        if as_json:
            emit_json({"status": "ok", **team_view})
            return

        actor = team_view["active_developer"]["member"]
        nxt_item = team_view["next"]
        if team_view["is_lead"]:
            console.print(
                f"[bold cyan]Lead Roadmap View[/bold cyan] — {actor['name']} (`{actor['id']}`, role: lead)"
            )
            if nxt_item is not None:
                console.print(
                    f"  Next recommended: [bold cyan]{nxt_item['id']}[/bold cyan] — {nxt_item['title']} "
                    f"[dim](owner: {nxt_item['owner'] or 'unassigned'}, priority: {nxt_item['priority'] or '-'})[/dim]"
                )
            else:
                console.print("  [yellow]No eligible PLANNED specifications ready across the team.[/yellow]")

            if team_view["eligible"]:
                table = Table(title="Team Eligible PLANNED Specifications")
                table.add_column("Spec", style="cyan")
                table.add_column("Title")
                table.add_column("Owner", style="bold")
                table.add_column("Priority", style="magenta")
                table.add_column("Mode")
                for item in team_view["eligible"]:
                    mode_s = item["coordination"] + (" (parallel)" if item["parallelizable"] else "")
                    table.add_row(
                        item["id"],
                        item["title"],
                        item["owner"] or "(unassigned)",
                        item["priority"] or "-",
                        mode_s,
                    )
                console.print(table)
            if team_view["unassigned_backlog"]:
                ids = ", ".join(s["id"] for s in team_view["unassigned_backlog"])
                console.print(
                    f"[yellow]Unassigned Backlog ({len(team_view['unassigned_backlog'])}):[/yellow] {ids}"
                )
            return

        console.print(
            f"[bold cyan]Authorized Work Queue[/bold cyan] — {actor['name']} (`{actor['id']}`, role: {actor['role']})"
        )
        if nxt_item is None:
            console.print(f"[yellow]No eligible assigned specifications ready.[/yellow] {team_view['hint']}")
            return
        console.print(
            f"[bold cyan]{nxt_item['id']}[/bold cyan] — {nxt_item['title']} "
            f"[dim]({nxt_item['phase_id']}: {nxt_item['phase_title']}, priority: {nxt_item['priority'] or '-'})[/dim]"
        )
        if nxt_item.get("objective"):
            console.print(f"  Objective: {nxt_item['objective']}")
        if nxt_item.get("coordination_notes"):
            console.print(f"  Coordination: {nxt_item['coordination_notes']}")
        if nxt_item.get("conflict_risks"):
            console.print(f"  [yellow]Conflict risks:[/yellow] {'; '.join(nxt_item['conflict_risks'])}")
        return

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
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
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
        config = load_config(paths.config_file)
        res = block_spec(paths, spec_id=spec_id, reason=reason, config=config)
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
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
        config = load_config(paths.config_file)
        res = supersede_spec(paths, spec_id=spec_id, by_id=by, config=config)
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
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
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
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
    owner: Annotated[
        str | None,
        typer.Option("--owner", help="Optional assigned member ID (synced with Team Mode roster/features)."),
    ] = None,
    priority: Annotated[
        str | None,
        typer.Option(
            "--priority",
            help=f"Optional development priority ({', '.join(VALID_SPEC_PRIORITIES)}).",
        ),
    ] = None,
    coordination: Annotated[
        str | None,
        typer.Option(
            "--coordination",
            help=f"Optional execution coordination mode ({', '.join(VALID_SPEC_COORDINATION)}).",
        ),
    ] = None,
    parallelizable: Annotated[
        bool | None,
        typer.Option(
            "--parallelizable/--no-parallelizable",
            help="Explicitly mark whether this task can be developed concurrently with peers.",
        ),
    ] = None,
    coordination_notes: Annotated[
        str | None,
        typer.Option(
            "--coordination-notes",
            help="Optional coordination note describing peer sync/contract touchpoints.",
        ),
    ] = None,
    conflict_risk: Annotated[
        list[str] | None,
        typer.Option(
            "--conflict-risk",
            help="Optional potential concurrent conflict risk note (repeatable).",
        ),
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
            owner=owner,
            priority=priority,
            coordination=coordination,
            parallelizable=parallelizable,
            coordination_notes=coordination_notes,
            conflict_risks=conflict_risk,
            start=start,
            allow_parallel=allow_parallel,
        )
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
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
    except (ProjectNotInitializedError, ConfigError, RoadmapError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **result})
        return
    console.print(
        f"[bold green]Synced upstream hashes[/bold green] across {len(result['updated_files'])} file(s)."
    )
    for rel in result["updated_files"]:
        console.print(f"  • Updated {rel}")
