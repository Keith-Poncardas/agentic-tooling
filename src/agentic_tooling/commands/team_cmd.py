"""`atool team` subcommands — development mode switching, roster management, and developer identity."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.table import Table

from agentic_tooling import EXIT_WARN
from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import (
    SUPPORTED_WORKFLOW_MODES,
    ConfigError,
    load_config,
    save_config,
    set_config_value,
)
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths
from agentic_tooling.team import (
    SUPPORTED_MEMBER_ROLES,
    TeamError,
    add_member,
    ensure_team_workspace,
    is_team_mode,
    list_members,
    remove_member,
    resolve_active_developer,
)

team_app = typer.Typer(
    help="Manage Individual vs Team Mode, developer roster, and team identity.",
    no_args_is_help=True,
)
member_app = typer.Typer(
    help="Manage team members in `docs/team/roster.yaml`.",
    no_args_is_help=True,
)
team_app.add_typer(member_app, name="member")


@team_app.command("status")
def team_status(
    dev: Annotated[
        str | None,
        typer.Option("--dev", help="Explicit developer ID to resolve against docs/team/roster.yaml."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Inspect current development mode (`individual` vs `team`), roster, and active developer."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        members = list_members(paths)
        resolution = resolve_active_developer(paths, explicit_dev=dev)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    mode = config["workflow"]["mode"]
    team_cfg = config["workflow"]["team"]
    role_counts = {role: sum(1 for m in members if m.role == role) for role in SUPPORTED_MEMBER_ROLES}

    payload = {
        "status": "ok",
        "workflow_mode": mode,
        "team_mode_enabled": is_team_mode(config),
        "team_config": team_cfg,
        "workspace": {
            "team_dir_exists": paths.team_dir.is_dir(),
            "roster_exists": paths.team_roster_file.is_file(),
            "roster_path": paths.team_roster_file.relative_to(paths.root).as_posix(),
        },
        "roster": {
            "count": len(members),
            "roles": role_counts,
            "members": [m.to_dict() for m in members],
        },
        "active_developer": resolution.to_dict(),
    }

    if as_json:
        emit_json(payload)
        return

    mode_badge = "[bold green]team[/bold green]" if mode == "team" else "[bold cyan]individual[/bold cyan]"
    active_line = (
        f"[bold]{resolution.member.id}[/bold] ({resolution.member.name}, role: {resolution.member.role}, via `{resolution.source}`)"
        if resolution.resolved and resolution.member is not None
        else f"[yellow]unresolved[/yellow] ({resolution.hint})"
    )
    extra = (
        "\n[dim]Individual Mode is active (zero team overhead). Run `atool team init` or `atool team mode team` to enable Team Mode.[/dim]"
        if mode == "individual"
        else (
            f"\n• Boundary enforcement: [bold]{team_cfg['boundary_enforcement']}[/bold]"
            f" | Parallel across owners: [bold]{team_cfg['allow_parallel_across_owners']}[/bold]"
            f" | Max active/dev: [bold]{team_cfg['max_active_per_developer']}[/bold]"
            f" | Integration gate: [bold]{team_cfg['require_integration_gate']}[/bold]"
        )
    )
    console.print(
        Panel(
            f"• Development mode: {mode_badge}\n"
            f"• Roster (`docs/team/roster.yaml`): [bold]{'present' if paths.team_roster_file.is_file() else 'not initialized'}[/bold] ({len(members)} member(s))\n"
            f"• Active developer: {active_line}"
            f"{extra}",
            title="atool team status",
        )
    )


@team_app.command("init")
def team_init(
    seed_git: Annotated[
        bool,
        typer.Option(
            "--seed-git/--no-seed-git",
            help="Seed initial lead member from `git config user.name/email` when creating a fresh roster.",
        ),
    ] = True,
    sync: Annotated[
        bool,
        typer.Option("--sync/--no-sync", help="Re-run 'atool sync' after enabling Team Mode."),
    ] = True,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Enable Team Mode (`workflow.mode: team`) and scaffold `docs/team/` non-destructively."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        updated = set_config_value(config, "workflow.mode", "team")
        saved = save_config(paths.config_file, updated)
        workspace = ensure_team_workspace(paths, seed_from_git=seed_git)
        sync_payload = sync_all_adapters(paths, saved).to_dict() if sync else None
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok",
        "workflow_mode": saved["workflow"]["mode"],
        "workspace": workspace,
        "synced": sync,
        "sync": sync_payload,
    }
    if as_json:
        emit_json(payload)
        return

    seeded = workspace.get("seeded_member")
    seed_line = (
        f"\n• Seeded initial lead: [bold]{seeded['id']}[/bold] ({seeded['name']} <{seeded.get('email', '')}>)"
        if isinstance(seeded, dict)
        else ""
    )
    console.print(
        Panel(
            f"[bold green]Enabled Team Mode[/bold green] (`workflow.mode = team`)\n"
            f"• Workspace: `docs/team/` ({len(workspace['created_dirs'])} dir(s), {len(workspace['created_files'])} file(s) created)"
            f"{seed_line}\n"
            f"• Adapters synced: [bold]{sync}[/bold]\n\n"
            f"[bold]Next step:[/bold] Add team members with [cyan]atool team member add <id> --name \"...\" --email \"...\"[/cyan].",
            title="atool team init",
        )
    )


@team_app.command("mode")
def team_mode(
    target_mode: Annotated[
        str,
        typer.Argument(help=f"Development mode ({' | '.join(SUPPORTED_WORKFLOW_MODES)})."),
    ],
    sync: Annotated[
        bool,
        typer.Option("--sync/--no-sync", help="Re-run 'atool sync' after switching modes."),
    ] = True,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Switch between `individual` and `team` development modes non-destructively."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        previous_mode = config["workflow"]["mode"]
        updated = set_config_value(config, "workflow.mode", target_mode)
        saved = save_config(paths.config_file, updated)
        new_mode = saved["workflow"]["mode"]
        workspace = ensure_team_workspace(paths, seed_from_git=False) if new_mode == "team" else None
        sync_payload = sync_all_adapters(paths, saved).to_dict() if sync else None
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok",
        "previous_mode": previous_mode,
        "workflow_mode": new_mode,
        "workspace": workspace,
        "synced": sync,
        "sync": sync_payload,
    }
    if as_json:
        emit_json(payload)
        return

    console.print(
        f"[bold green]Development mode updated:[/bold green] [cyan]{previous_mode}[/cyan] -> [bold]{new_mode}[/bold]"
    )
    if new_mode == "individual" and paths.team_dir.is_dir():
        console.print("[dim]Existing docs/team/ files were preserved non-destructively.[/dim]")
    if sync:
        console.print("[dim]Synchronized agent adapters automatically.[/dim]")


@team_app.command("whoami")
def team_whoami(
    dev: Annotated[
        str | None,
        typer.Option("--dev", help="Explicit developer ID override."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Show the resolved active developer identity (`--dev` -> `ATOOL_DEVELOPER` -> `git config user.email`)."""
    try:
        paths = get_project_paths()
        resolution = resolve_active_developer(paths, explicit_dev=dev)
    except (ProjectNotInitializedError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    exit_code = 0 if resolution.resolved else EXIT_WARN
    payload = {
        "status": "ok" if resolution.resolved else "warn",
        "exit_code": exit_code,
        **resolution.to_dict(),
    }
    if as_json:
        emit_json(payload)
        if exit_code != 0:
            raise typer.Exit(code=exit_code)
        return

    if resolution.resolved and resolution.member is not None:
        m = resolution.member
        extra = f" | team: {m.team}" if m.team else ""
        email = f" <{m.email}>" if m.email else ""
        console.print(
            f"[bold green]{m.id}[/bold green] — {m.name}{email} "
            f"(role: [cyan]{m.role}[/cyan]{extra}, source: `{resolution.source}`)"
        )
        return

    console.print(f"[bold yellow]Active developer unresolved:[/bold yellow] {resolution.hint}")
    raise typer.Exit(code=exit_code)


@member_app.command("add")
def team_member_add(
    member_id: Annotated[
        str,
        typer.Argument(help="Unique lowercase handle (e.g., dev-a, alice, auth-squad)."),
    ],
    name: Annotated[
        str,
        typer.Option("--name", "-n", help="Display name for the developer or squad."),
    ],
    role: Annotated[
        str,
        typer.Option("--role", "-r", help=f"Role: {', '.join(SUPPORTED_MEMBER_ROLES)}."),
    ] = "developer",
    email: Annotated[
        str,
        typer.Option("--email", "-e", help="Optional Git email for automatic identity matching."),
    ] = "",
    team: Annotated[
        str,
        typer.Option("--team", "-t", help="Optional sub-team or squad label."),
    ] = "",
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Add a developer or squad member to `docs/team/roster.yaml`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        if not is_team_mode(config) and not paths.team_roster_file.is_file():
            raise TeamError(
                "Project is currently in Individual Mode (`workflow.mode: individual`). "
                "Run 'atool team init' or 'atool team mode team' before adding team members."
            )
        ensure_team_workspace(paths, seed_from_git=False)
        member = add_member(
            paths,
            member_id=member_id,
            name=name,
            role=role,
            email=email,
            team=team,
        )
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok",
        "member": member.to_dict(),
        "roster_path": paths.team_roster_file.relative_to(paths.root).as_posix(),
    }
    if as_json:
        emit_json(payload)
        return
    console.print(
        f"[bold green]Added team member[/bold green] [cyan]{member.id}[/cyan] "
        f"({member.name}, role: {member.role})"
    )


@member_app.command("list")
def team_member_list(
    role: Annotated[
        str | None,
        typer.Option("--role", "-r", help=f"Filter by role ({', '.join(SUPPORTED_MEMBER_ROLES)})."),
    ] = None,
    team: Annotated[
        str | None,
        typer.Option("--team", "-t", help="Filter by sub-team / squad label."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """List registered team members from `docs/team/roster.yaml`."""
    try:
        paths = get_project_paths()
        members = list_members(paths, role=role, team=team)
    except (ProjectNotInitializedError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok",
        "count": len(members),
        "members": [m.to_dict() for m in members],
    }
    if as_json:
        emit_json(payload)
        return

    if not members:
        console.print("[dim]No team members found in docs/team/roster.yaml.[/dim]")
        return

    table = Table(title="Team Roster (docs/team/roster.yaml)")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Role", style="magenta")
    table.add_column("Email")
    table.add_column("Team / Squad")
    for m in members:
        table.add_row(m.id, m.name, m.role, m.email or "-", m.team or "-")
    console.print(table)


@member_app.command("remove")
def team_member_remove(
    member_id: Annotated[str, typer.Argument(help="Member ID to remove from docs/team/roster.yaml.")],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Remove a developer or squad member from `docs/team/roster.yaml`."""
    try:
        paths = get_project_paths()
        removed = remove_member(paths, member_id)
    except (ProjectNotInitializedError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok",
        "removed": removed.to_dict(),
        "roster_path": paths.team_roster_file.relative_to(paths.root).as_posix(),
    }
    if as_json:
        emit_json(payload)
        return
    console.print(f"[bold green]Removed team member[/bold green] [cyan]{removed.id}[/cyan]")
