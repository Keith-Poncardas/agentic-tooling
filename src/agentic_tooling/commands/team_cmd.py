"""`atool team` subcommands — development mode switching, roster management, and developer identity."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.table import Table

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import (
    SUPPORTED_TEAM_PRESETS,
    SUPPORTED_WORKFLOW_MODES,
    ConfigError,
    apply_team_preset,
    load_config,
    save_config,
    set_config_value,
)
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths
from agentic_tooling.team import (
    SUPPORTED_MEMBER_ROLES,
    TeamError,
    add_member,
    check_roster_mutation_allowed,
    ensure_team_workspace,
    is_team_mode,
    list_members,
    remove_member,
    resolve_active_developer,
    update_member,
    validate_roster_conflicts,
)
from agentic_tooling.team_auth import (
    SUPPORTED_AUTH_ACTIONS,
    authorize_action,
    require_authorized,
)
from agentic_tooling.team_board import (
    STATUS_DISPLAY_LABELS,
    build_developer_view,
    build_team_board_data,
    integrate_feature,
    save_team_board,
)
from agentic_tooling.team_boundaries import (
    SUPPORTED_CONTRACT_KINDS,
    SUPPORTED_CONTRACT_STATUSES,
    assign_feature,
    create_contract,
    list_contracts,
    load_architecture_map,
    load_feature_assignments,
    unassign_feature,
    validate_team_boundaries,
)
from agentic_tooling.team_guards import (
    analyze_feature_dependencies,
    check_boundary_violations,
)

team_app = typer.Typer(
    help="Manage Individual vs Team Mode, developer roster, boundaries, contracts, and assignments.",
    no_args_is_help=True,
)
member_app = typer.Typer(
    help="Manage team members in `docs/team/roster.yaml`.",
    no_args_is_help=True,
)
contract_app = typer.Typer(
    help="Create and inspect cross-feature contracts in `docs/team/contracts/`.",
    no_args_is_help=True,
)
team_app.add_typer(member_app, name="member")
team_app.add_typer(contract_app, name="contract")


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
        arch_raw = load_architecture_map(paths) if paths.team_architecture_map_file.is_file() else {}
        contracts = list_contracts(paths)
        assignments = load_feature_assignments(paths)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    mode = config["workflow"]["mode"]
    team_cfg = config["workflow"]["team"]
    role_counts = {role: sum(1 for m in members if m.role == role) for role in SUPPORTED_MEMBER_ROLES}
    modules_count = len(arch_raw.get("modules", [])) if isinstance(arch_raw.get("modules"), list) else 0
    shared_count = (
        len(arch_raw.get("shared_resources", []))
        if isinstance(arch_raw.get("shared_resources"), list)
        else 0
    )
    contracts_approved = sum(1 for c in contracts if c.status == "approved")

    payload = {
        "status": "ok",
        "workflow_mode": mode,
        "team_mode_enabled": is_team_mode(config),
        "preset": team_cfg.get("preset", "lite"),
        "team_config": team_cfg,
        "workspace": {
            "team_dir_exists": paths.team_dir.is_dir(),
            "roster_exists": paths.team_roster_file.is_file(),
            "roster_path": paths.team_roster_file.relative_to(paths.root).as_posix(),
            "guidelines_exists": paths.team_guidelines_file.is_file(),
            "guidelines_path": paths.team_guidelines_file.relative_to(paths.root).as_posix(),
            "architecture_map_exists": paths.team_architecture_map_file.is_file(),
            "architecture_map_path": paths.team_architecture_map_file.relative_to(paths.root).as_posix(),
        },
        "architecture": {
            "modules_count": modules_count,
            "shared_resources_count": shared_count,
            "contracts_total": len(contracts),
            "contracts_approved": contracts_approved,
            "assigned_features_count": len(assignments),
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
            f"\n• Preset: [bold]{team_cfg.get('preset', 'lite')}[/bold]"
            f" | Boundary enforcement: [bold]{team_cfg['boundary_enforcement']}[/bold]"
            f" | Architecture map: [bold]{team_cfg.get('require_architecture_map', False)}[/bold]"
            f" | Integration gate: [bold]{team_cfg['require_integration_gate']}[/bold]"
            f"\n• Governance: require_lead=[bold]{team_cfg.get('require_lead', True)}[/bold]"
            f" | require_email=[bold]{team_cfg.get('require_email', True)}[/bold]"
            f" | lead_only_completion=[bold]{team_cfg.get('lead_only_completion', False)}[/bold]"
            f" | allow_dev_bug_draft=[bold]{team_cfg.get('allow_dev_bug_draft', False)}[/bold]"
            f"\n• Guidelines (`docs/team/guidelines.md`): [bold]{'present' if paths.team_guidelines_file.is_file() else 'absent'}[/bold]"
            f" | Parallel across owners: [bold]{team_cfg['allow_parallel_across_owners']}[/bold]"
            f" | Max active/dev: [bold]{team_cfg['max_active_per_developer']}[/bold]"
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
    preset: Annotated[
        str | None,
        typer.Option(
            "--preset",
            help=f"Team workflow preset ({' | '.join(SUPPORTED_TEAM_PRESETS)}). Defaults to current preset (lite for fresh projects).",
        ),
    ] = None,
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
        if preset is not None:
            updated = apply_team_preset(updated, preset)
        saved = save_config(paths.config_file, updated)
        workspace = ensure_team_workspace(paths, seed_from_git=seed_git, config=saved)
        sync_payload = sync_all_adapters(paths, saved).to_dict() if sync else None
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    active_preset = saved["workflow"]["team"]["preset"]
    payload = {
        "status": "ok",
        "workflow_mode": saved["workflow"]["mode"],
        "preset": active_preset,
        "team_config": saved["workflow"]["team"],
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
            f"[bold green]Enabled Team Mode[/bold green] (`workflow.mode = team`, preset: `[bold]{active_preset}[/bold]`)\n"
            f"• Workspace: `docs/team/` ({len(workspace['created_dirs'])} dir(s), {len(workspace['created_files'])} file(s) created)"
            f"{seed_line}\n"
            f"• Adapters synced: [bold]{sync}[/bold]\n\n"
            f"[bold]Next step:[/bold] Add team members with [cyan]atool team member add <id> --name \"...\" --email \"...\"[/cyan].",
            title="atool team init",
        )
    )


@team_app.command("preset")
def team_preset_command(
    target_preset: Annotated[
        str,
        typer.Argument(help=f"Team workflow preset ({' | '.join(SUPPORTED_TEAM_PRESETS)})."),
    ],
    sync: Annotated[
        bool,
        typer.Option("--sync/--no-sync", help="Re-run 'atool sync' after applying preset."),
    ] = True,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Apply a progressive Team Mode preset (`lite`, `standard`, or `strict`) and re-sync rules."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        require_authorized(paths, config, action="team.config")
        previous_preset = config["workflow"]["team"]["preset"]
        updated = apply_team_preset(config, target_preset)
        saved = save_config(paths.config_file, updated)
        workspace = (
            ensure_team_workspace(paths, seed_from_git=False, config=saved)
            if is_team_mode(saved)
            else None
        )
        sync_payload = sync_all_adapters(paths, saved).to_dict() if sync else None
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    new_preset = saved["workflow"]["team"]["preset"]
    payload = {
        "status": "ok",
        "previous_preset": previous_preset,
        "preset": new_preset,
        "workflow_mode": saved["workflow"]["mode"],
        "team_config": saved["workflow"]["team"],
        "workspace": workspace,
        "synced": sync,
        "sync": sync_payload,
    }
    if as_json:
        emit_json(payload)
        return

    console.print(
        Panel(
            f"[bold green]Applied Team Mode preset[/bold green]: `{previous_preset}` -> `[bold]{new_preset}[/bold]`\n"
            f"• Boundary enforcement: [bold]{saved['workflow']['team']['boundary_enforcement']}[/bold]"
            f" | Architecture map: [bold]{saved['workflow']['team']['require_architecture_map']}[/bold]"
            f" | Integration gate: [bold]{saved['workflow']['team']['require_integration_gate']}[/bold]"
            f" | Lead-only completion: [bold]{saved['workflow']['team']['lead_only_completion']}[/bold]\n"
            f"• Adapters synced: [bold]{sync}[/bold]",
            title="atool team preset",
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
        if is_team_mode(config):
            require_authorized(paths, config, action="team.config")
        previous_mode = config["workflow"]["mode"]
        updated = set_config_value(config, "workflow.mode", target_mode)
        saved = save_config(paths.config_file, updated)
        new_mode = saved["workflow"]["mode"]
        workspace = (
            ensure_team_workspace(paths, seed_from_git=False, config=saved)
            if new_mode == "team"
            else None
        )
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


@team_app.command("authorize")
def team_authorize(
    action: Annotated[
        str,
        typer.Argument(
            help=f"Canonical action to authorize ({', '.join(SUPPORTED_AUTH_ACTIONS)})."
        ),
    ],
    spec: Annotated[
        str | None,
        typer.Option("--spec", "-s", help="Target specification or fix ID for spec-scoped actions."),
    ] = None,
    dev: Annotated[
        str | None,
        typer.Option(
            "--dev",
            help="Read-only inspection override to check authorization for a specific developer ID.",
        ),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Deterministically evaluate role and feature-ownership authorization for an action."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        decision = authorize_action(
            paths,
            config,
            action=action,
            spec_id=spec,
            explicit_dev=dev,
            allow_explicit_dev=True,
        )
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok" if decision.allowed else "denied",
        **decision.to_dict(),
    }
    if as_json:
        emit_json(payload)
        if not decision.allowed:
            raise typer.Exit(code=decision.exit_code)
        return

    badge = "[bold green]AUTHORIZED[/bold green]" if decision.allowed else "[bold red]UNAUTHORIZED[/bold red]"
    actor_line = (
        f"[bold]{decision.actor.id}[/bold] (role: {decision.actor.role}, via `{decision.identity_source}`)"
        if decision.actor is not None
        else f"[yellow]unresolved[/yellow] (source: `{decision.identity_source}`)"
    )
    lines = [
        f"• Decision: {badge} (`{decision.code}`)",
        f"• Action: [cyan]{decision.action}[/cyan]"
        + (f" | Spec: [bold]{decision.spec_id}[/bold] (owner: {decision.spec_owner or 'unassigned'})" if decision.spec_id else ""),
        f"• Actor: {actor_line}",
        f"• Reason: {decision.reason}",
    ]
    if decision.hint:
        lines.append(f"• Hint: [dim]{decision.hint}[/dim]")
    console.print(Panel("\n".join(lines), title="atool team authorize"))
    if not decision.allowed:
        raise typer.Exit(code=decision.exit_code)


@member_app.command("add")
def team_member_add(
    member_id: Annotated[
        str | None,
        typer.Argument(
            help="Optional unique lowercase handle (auto-derived from email local-part or name when omitted)."
        ),
    ] = None,
    name: Annotated[
        str,
        typer.Option("--name", "-n", help="Display name for the developer or squad."),
    ] = "",
    role: Annotated[
        str,
        typer.Option("--role", "-r", help=f"Role: {', '.join(SUPPORTED_MEMBER_ROLES)}."),
    ] = "developer",
    email: Annotated[
        str,
        typer.Option(
            "--email",
            "-e",
            help="Unique valid email address for identity matching (required in Team Mode when require_email is true).",
        ),
    ] = "",
    team: Annotated[
        str,
        typer.Option("--team", "-t", help="Optional sub-team or squad label."),
    ] = "",
    responsibilities: Annotated[
        str,
        typer.Option(
            "--responsibilities",
            help="Optional concise summary of this member's responsibilities.",
        ),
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
        check_roster_mutation_allowed(paths, config)
        ensure_team_workspace(paths, seed_from_git=False, config=config)
        require_email = (
            bool(config["workflow"]["team"].get("require_email", True))
            if is_team_mode(config)
            else False
        )
        member = add_member(
            paths,
            member_id=member_id,
            name=name,
            role=role,
            email=email,
            team=team,
            responsibilities=responsibilities,
            require_email=require_email,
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


@member_app.command("update")
def team_member_update(
    member_id: Annotated[str, typer.Argument(help="Existing member ID to update.")],
    name: Annotated[
        str | None,
        typer.Option("--name", "-n", help="Updated display name."),
    ] = None,
    role: Annotated[
        str | None,
        typer.Option("--role", "-r", help=f"Updated role: {', '.join(SUPPORTED_MEMBER_ROLES)}."),
    ] = None,
    email: Annotated[
        str | None,
        typer.Option("--email", "-e", help="Updated unique email address."),
    ] = None,
    team: Annotated[
        str | None,
        typer.Option("--team", "-t", help="Updated sub-team / squad label."),
    ] = None,
    responsibilities: Annotated[
        str | None,
        typer.Option("--responsibilities", help="Updated responsibilities description."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Update an existing team member's role, email, team, or responsibilities."""
    if all(v is None for v in (name, role, email, team, responsibilities)):
        fail(
            "Provide at least one option to update (--name, --role, --email, --team, or --responsibilities).",
            as_json=as_json,
        )
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        check_roster_mutation_allowed(paths, config)
        team_mode = is_team_mode(config)
        require_email = bool(config["workflow"]["team"].get("require_email", True)) if team_mode else False
        require_lead = bool(config["workflow"]["team"].get("require_lead", True)) if team_mode else False
        member = update_member(
            paths,
            member_id=member_id,
            name=name,
            role=role,
            email=email,
            team=team,
            responsibilities=responsibilities,
            require_email=require_email,
            require_lead=require_lead,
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
        f"[bold green]Updated team member[/bold green] [cyan]{member.id}[/cyan] "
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
    table.add_column("Responsibilities")
    for m in members:
        table.add_row(
            m.id,
            m.name,
            m.role,
            m.email or "-",
            m.team or "-",
            m.responsibilities or "-",
        )
    console.print(table)


@member_app.command("remove")
def team_member_remove(
    member_id: Annotated[str, typer.Argument(help="Member ID to remove from docs/team/roster.yaml.")],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Remove a developer or squad member from `docs/team/roster.yaml`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        check_roster_mutation_allowed(paths, config)
        require_lead = (
            bool(config["workflow"]["team"].get("require_lead", True))
            if is_team_mode(config)
            else False
        )
        removed = remove_member(paths, member_id, require_lead=require_lead)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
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


@team_app.command("validate-roster")
def team_validate_roster(
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Audit `docs/team/roster.yaml` for missing Lead Developer, email conflicts, and role errors."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        report = validate_roster_conflicts(paths, config)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    status_str = (
        "ok"
        if report.exit_code == EXIT_OK
        else ("warn" if report.exit_code == EXIT_WARN else "error")
    )
    payload = {
        "status": status_str,
        **report.to_dict(),
    }
    if as_json:
        emit_json(payload)
        if report.exit_code != EXIT_OK:
            raise typer.Exit(code=report.exit_code)
        return

    badge = (
        "[bold green]VALID[/bold green]"
        if report.exit_code == EXIT_OK
        else ("[bold yellow]WARNINGS[/bold yellow]" if report.exit_code == EXIT_WARN else "[bold red]INVALID[/bold red]")
    )
    lines = [
        f"• Roster status: {badge} ({report.members_count} member(s), leads: {', '.join(report.leads) or 'none'})"
    ]
    for issue in report.errors:
        lines.append(f"[red]ERROR[/red] ({issue.code}): {issue.message}")
    for issue in report.warnings:
        lines.append(f"[yellow]WARN[/yellow] ({issue.code}): {issue.message}")
    console.print(Panel("\n".join(lines), title="atool team validate-roster"))
    if report.exit_code != EXIT_OK:
        raise typer.Exit(code=report.exit_code)


@contract_app.command("new")
def team_contract_new(
    contract_id: Annotated[
        str,
        typer.Argument(help="Unique lowercase contract slug (e.g., auth-api, user-events)."),
    ],
    owner: Annotated[
        str,
        typer.Option("--owner", "-o", help="Owner member ID from docs/team/roster.yaml."),
    ],
    kind: Annotated[
        str,
        typer.Option("--kind", "-k", help=f"Contract kind: {', '.join(SUPPORTED_CONTRACT_KINDS)}."),
    ] = "api",
    provider: Annotated[
        str,
        typer.Option("--provider", "-p", help="Optional providing module ID from architecture-map.yaml."),
    ] = "",
    consumer: Annotated[
        list[str] | None,
        typer.Option("--consumer", "-c", help="Consuming module or spec ID (repeatable)."),
    ] = None,
    title: Annotated[
        str,
        typer.Option("--title", "-t", help="Human-readable contract title."),
    ] = "",
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Create a versioned contract file at `docs/team/contracts/<contract-id>.md`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        if not is_team_mode(config) and not paths.team_roster_file.is_file():
            raise TeamError(
                "Project is currently in Individual Mode (`workflow.mode: individual`). "
                "Run 'atool team init' first."
            )
        require_authorized(paths, config, action="team.contract.create")
        ensure_team_workspace(paths, seed_from_git=False, config=config)
        summary = create_contract(
            paths,
            contract_id=contract_id,
            owner=owner,
            kind=kind,
            provider_module=provider,
            consumers=consumer,
            title=title,
            config=config,
        )
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {"status": "ok", "contract": summary.to_dict()}
    if as_json:
        emit_json(payload)
        return
    console.print(
        f"[bold green]Created contract[/bold green] [cyan]{summary.id}[/cyan] "
        f"({summary.path}, owner: {summary.owner}, status: {summary.status})"
    )


@contract_app.command("list")
def team_contract_list(
    status: Annotated[
        str | None,
        typer.Option("--status", "-s", help=f"Filter by status ({', '.join(SUPPORTED_CONTRACT_STATUSES)})."),
    ] = None,
    owner: Annotated[
        str | None,
        typer.Option("--owner", "-o", help="Filter by owner member ID."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """List cross-feature contracts under `docs/team/contracts/`."""
    try:
        paths = get_project_paths()
        contracts = list_contracts(paths, status=status, owner=owner)
    except (ProjectNotInitializedError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok",
        "count": len(contracts),
        "contracts": [c.to_dict() for c in contracts],
    }
    if as_json:
        emit_json(payload)
        return

    if not contracts:
        console.print("[dim]No contracts found in docs/team/contracts/.[/dim]")
        return

    table = Table(title="Team Contracts (docs/team/contracts/)")
    table.add_column("ID", style="cyan")
    table.add_column("Kind")
    table.add_column("Status", style="magenta")
    table.add_column("Owner", style="bold")
    table.add_column("Provider")
    table.add_column("Open Qs", justify="right")
    for c in contracts:
        table.add_row(
            c.id,
            c.kind,
            c.status,
            c.owner or "-",
            c.provider_module or "-",
            str(c.unresolved_ambiguities),
        )
    console.print(table)


@team_app.command("assign")
def team_assign(
    spec_id: Annotated[str, typer.Argument(help="Roadmap specification ID (e.g., P1-S1, FEAT-007).")],
    owner: Annotated[
        str,
        typer.Option("--owner", "-o", help="Assigned developer or squad ID from docs/team/roster.yaml."),
    ],
    module: Annotated[
        str,
        typer.Option("--module", "-m", help="Optional module ID from docs/team/architecture-map.yaml (inherits boundaries/contracts)."),
    ] = "",
    path: Annotated[
        list[str] | None,
        typer.Option("--path", "-p", help="Owned file/directory glob (repeatable)."),
    ] = None,
    shared: Annotated[
        list[str] | None,
        typer.Option("--shared", help="Consumed shared resource ID from architecture-map.yaml (repeatable)."),
    ] = None,
    provides: Annotated[
        list[str] | None,
        typer.Option("--provides", help="Contract ID provided by this spec (repeatable)."),
    ] = None,
    consumes: Annotated[
        list[str] | None,
        typer.Option("--consumes", help="Contract ID consumed by this spec (repeatable)."),
    ] = None,
    db_schema: Annotated[
        list[str] | None,
        typer.Option("--db-schema", help="Owned database table/schema name (repeatable)."),
    ] = None,
    migration_path: Annotated[
        list[str] | None,
        typer.Option("--migration-path", help="Owned database migration glob (repeatable)."),
    ] = None,
    integration_point: Annotated[
        list[str] | None,
        typer.Option("--integration-point", help="Cross-feature integration requirement note (repeatable)."),
    ] = None,
    force: Annotated[
        bool,
        typer.Option("--force", help="Write assignment even if boundary/contract validation reports errors."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Validate ownership/boundaries/contracts and assign a roadmap spec to a team member."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        if not is_team_mode(config):
            raise TeamError(
                "Project is currently in Individual Mode (`workflow.mode: individual`). "
                "Enable Team Mode via 'atool team init' or 'atool team mode team' first."
            )
        require_authorized(paths, config, action="team.assign", spec_id=spec_id, force=force)
        ensure_team_workspace(paths, seed_from_git=False, config=config)
        assignment, report, saved_path = assign_feature(
            paths,
            config,
            spec_id=spec_id,
            owner=owner,
            module=module,
            owned_paths=path,
            shared_resources_used=shared,
            provides_contracts=provides,
            consumes_contracts=consumes,
            db_schemas=db_schema,
            migration_paths=migration_path,
            integration_points=integration_point,
            force=force,
        )
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    warnings = [f.to_dict() for f in report.findings if f.level == "warn"]
    payload = {
        "status": "ok",
        "assignment": assignment.to_dict(),
        "path": saved_path.relative_to(paths.root).as_posix(),
        "warnings": warnings,
        "forced": force and not report.valid,
    }
    if as_json:
        emit_json(payload)
        return

    console.print(
        f"[bold green]Assigned[/bold green] [cyan]{assignment.spec_id}[/cyan] -> "
        f"[bold]{assignment.owner}[/bold] ({saved_path.relative_to(paths.root).as_posix()})"
    )
    for w in warnings:
        console.print(f"[yellow]Warning [{w['code']}]:[/yellow] {w['message']}")


@team_app.command("unassign")
def team_unassign(
    spec_id: Annotated[str, typer.Argument(help="Specification ID to unassign.")],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Remove an isolated per-spec assignment (`docs/team/features/<spec-id>.yaml`)."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        require_authorized(paths, config, action="team.assign", spec_id=spec_id)
        removed_path = unassign_feature(paths, spec_id, config=config)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {
        "status": "ok",
        "spec_id": spec_id.strip(),
        "removed_path": removed_path.relative_to(paths.root).as_posix(),
    }
    if as_json:
        emit_json(payload)
        return
    console.print(f"[bold green]Unassigned[/bold green] [cyan]{spec_id.strip()}[/cyan]")


@team_app.command("validate")
def team_validate(
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Validate architectural boundaries, shared resources, DB ownership, contracts, and assignments."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        report = validate_team_boundaries(paths, config)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    status_label = (
        "ok"
        if report.exit_code == EXIT_OK
        else ("warn" if report.exit_code == EXIT_WARN else "error")
    )
    payload = {"status": status_label, **report.to_dict()}
    if as_json:
        emit_json(payload)
        if report.exit_code != EXIT_OK:
            raise typer.Exit(code=report.exit_code)
        return

    if not report.findings:
        s = report.summary
        console.print(
            f"[bold green]Team boundaries valid[/bold green] "
            f"({s['modules']} module(s), {s['shared_resources']} shared resource(s), "
            f"{s['contracts_approved']}/{s['contracts']} approved contract(s), "
            f"{s['assigned_features']} assigned feature(s))."
        )
        return

    table = Table(title="Team Boundary & Contract Validation Findings")
    table.add_column("Level", style="bold")
    table.add_column("Code", style="cyan")
    table.add_column("Message")
    table.add_column("Hint", style="dim")
    for f in report.findings:
        lvl = "[red]ERROR[/red]" if f.level == "error" else "[yellow]WARN[/yellow]"
        table.add_row(lvl, f.code, f.message, f.hint or "-")
    console.print(table)

    if report.exit_code == EXIT_ERROR:
        raise typer.Exit(code=EXIT_ERROR)
    if report.exit_code == EXIT_WARN:
        raise typer.Exit(code=EXIT_WARN)


@team_app.command("deps")
def team_deps(
    spec_id: Annotated[str, typer.Argument(help="Roadmap specification ID to analyze.")],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Analyze cross-feature dependencies, contract-first readiness, and shared foundation specs."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        report = analyze_feature_dependencies(paths, config, spec_id)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    exit_code = EXIT_OK if report.can_start else EXIT_WARN
    payload = {
        "status": "ok" if report.can_start else "warn",
        "exit_code": exit_code,
        **report.to_dict(),
    }
    if as_json:
        emit_json(payload)
        if exit_code != EXIT_OK:
            raise typer.Exit(code=exit_code)
        return

    badge = "[bold green]READY TO START[/bold green]" if report.can_start else "[bold yellow]BLOCKED[/bold yellow]"
    console.print(f"{badge} — [cyan]{report.spec_id}[/cyan] (owner: {report.owner or 'unassigned'})")
    if report.dependencies:
        table = Table(title="Upstream Dependencies")
        table.add_column("Dependency", style="cyan")
        table.add_column("Roadmap Status")
        table.add_column("Readiness", style="bold")
        table.add_column("Shared Contracts")
        table.add_column("Details")
        for d in report.dependencies:
            table.add_row(
                d.dep_id,
                d.dep_status,
                d.mode,
                ", ".join(d.shared_contracts) or "-",
                d.blocking_reason or d.hint or "-",
            )
        console.print(table)
    for hint in report.hints:
        console.print(f"  [dim]• {hint}[/dim]")
    if exit_code != EXIT_OK:
        raise typer.Exit(code=exit_code)


@team_app.command("check")
def team_check(
    spec_id: Annotated[str, typer.Argument(help="Assigned specification ID to check boundaries for.")],
    files: Annotated[
        list[str] | None,
        typer.Option("--file", "-f", help="Explicit file path(s) to check instead of reading Git status (repeatable)."),
    ] = None,
    context: Annotated[
        str,
        typer.Option("--context", "-c", help="Enforcement context: dev, check, verify, or integrate."),
    ] = "dev",
    override: Annotated[
        bool,
        typer.Option("--override", help="Explicitly override boundary/drift gate findings."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Check modified files and contract drift against `<spec_id>` ownership boundaries."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        report = check_boundary_violations(
            paths,
            config,
            spec_id,
            changed_files=files,
            context=context,
            override=override,
        )
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    status_label = (
        "ok"
        if report.exit_code == EXIT_OK
        else ("warn" if report.exit_code == EXIT_WARN else "error")
    )
    payload = {"status": status_label, **report.to_dict()}
    if as_json:
        emit_json(payload)
        if report.exit_code != EXIT_OK:
            raise typer.Exit(code=report.exit_code)
        return

    if not report.violations and not report.contract_drift:
        console.print(
            f"[bold green]Boundary check passed[/bold green] for [cyan]{report.spec_id}[/cyan] "
            f"({len(report.checked_files)} file(s) checked, policy: {report.policy})."
        )
        return

    if report.violations:
        table = Table(title=f"Boundary Violations — {report.spec_id} (policy: {report.policy}, context: {report.context})")
        table.add_column("Level", style="bold")
        table.add_column("Code", style="cyan")
        table.add_column("File")
        table.add_column("Message")
        for v in report.violations:
            table.add_row(v.level.upper(), v.code, v.file_path, v.message)
        console.print(table)
    for d in report.contract_drift:
        console.print(f"[yellow]Contract Drift [{d['artifact']}]:[/yellow] {d['message']}")

    if report.exit_code != EXIT_OK:
        raise typer.Exit(code=report.exit_code)


@team_app.command("board")
def team_board(
    render: Annotated[
        bool,
        typer.Option("--render/--no-render", help="Write/refresh generated `docs/team/BOARD.md`."),
    ] = True,
    owner: Annotated[
        str | None,
        typer.Option("--owner", "-o", help="Filter displayed features by owner ID."),
    ] = None,
    status: Annotated[
        str | None,
        typer.Option("--status", "-s", help="Filter displayed features by status (e.g., PLANNED, PENDING INTEGRATION)."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Display the centralized Team Mode coordination board and optionally render `docs/team/BOARD.md`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        board = build_team_board_data(paths, config)
        board_path: str | None = None
        if render and is_team_mode(config):
            written = save_team_board(paths, config)
            board_path = written.relative_to(paths.root).as_posix()
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    filtered_features = list(board["features"])
    if owner is not None and owner.strip():
        target_owner = owner.strip().lower()
        filtered_features = [f for f in filtered_features if f["owner"] == target_owner]
    if status is not None and status.strip():
        target_status = status.strip().upper()
        filtered_features = [
            f
            for f in filtered_features
            if f["status"] == target_status or f["display_status"].upper() == target_status
        ]

    payload = {
        "status": "ok",
        "board_path": board_path,
        **board,
        "features": filtered_features,
    }
    if as_json:
        emit_json(payload)
        return

    counts = board["status_counts"]
    summary_line = " | ".join(
        f"{STATUS_DISPLAY_LABELS[st]}: [bold]{counts.get(st, 0)}[/bold]"
        for st in (
            "PLANNED",
            "IN PROGRESS",
            "IMPLEMENTED",
            "PENDING INTEGRATION",
            "INTEGRATION COMPLETED",
            "BLOCKED",
        )
    )
    console.print(Panel(summary_line, title="Team Coordination Board"))

    table = Table(title="Assigned & Tracked Features")
    table.add_column("Spec", style="cyan")
    table.add_column("Title")
    table.add_column("Owner", style="bold")
    table.add_column("State", style="magenta")
    table.add_column("Depends On")
    table.add_column("Ready / Notes")
    for f in filtered_features:
        if f["status"] == "SUPERSEDED":
            continue
        deps = ", ".join(f["depends_on"]) if f["depends_on"] else "None"
        note = (
            "Ready"
            if f["status"] == "PLANNED" and f["can_start"]
            else ("; ".join(f["blocking_reasons"]) or "-")
        )
        table.add_row(
            f["spec_id"],
            f["title"],
            f["owner"] or "(unassigned)",
            f["display_status"],
            deps,
            note,
        )
    console.print(table)
    if board_path:
        console.print(f"[dim]Rendered {board_path}[/dim]")


@team_app.command("my-work")
def team_my_work(
    dev: Annotated[
        str | None,
        typer.Option("--dev", help="Explicit developer ID override."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Show the active developer's assigned features, consumable shared components, contracts, and blockers."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        resolution, view = build_developer_view(paths, config, explicit_dev=dev)
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    if not resolution.resolved or resolution.member is None:
        payload = {
            "status": "warn",
            "exit_code": EXIT_WARN,
            **resolution.to_dict(),
        }
        if as_json:
            emit_json(payload)
            raise typer.Exit(code=EXIT_WARN)
        console.print(f"[bold yellow]Active developer unresolved:[/bold yellow] {resolution.hint}")
        raise typer.Exit(code=EXIT_WARN)

    payload = {"status": "ok", **view}
    if as_json:
        emit_json(payload)
        return

    dev_info = view["developer"]
    actionable_count = len(view.get("actionable_next", []))
    console.print(
        Panel.fit(
            f"[bold cyan]{dev_info['id']}[/bold cyan] — {dev_info['name']} "
            f"(role: {dev_info['role']}, via `{view['resolution_source']}`)\n"
            f"Assigned features: [bold]{len(view['assigned_features'])}[/bold] "
            f"(ready to start: [bold green]{actionable_count}[/bold green]) | "
            f"Shared components available: [bold]{sum(1 for s in view['available_shared_resources'] if s['available_for_use'])}/{len(view['available_shared_resources'])}[/bold]",
            title="atool team my-work",
        )
    )
    if view["assigned_features"]:
        table = Table(title="Your Assigned Features")
        table.add_column("Spec", style="cyan")
        table.add_column("Title")
        table.add_column("Priority", style="magenta")
        table.add_column("State", style="bold")
        table.add_column("Mode")
        table.add_column("Can Start")
        table.add_column("Blockers / Conflict Risks")
        for f in view["assigned_features"]:
            mode_s = str(f.get("coordination") or "independent") + (
                " (parallel)" if f.get("parallelizable") else ""
            )
            notes = list(f.get("blocking_reasons") or [])
            if f.get("conflict_risks"):
                notes.append("Risks: " + "; ".join(f["conflict_risks"]))
            table.add_row(
                f["spec_id"],
                f["title"],
                f.get("priority") or "-",
                f["display_status"],
                mode_s,
                "Yes" if f["can_start"] else "No",
                "; ".join(notes) or "-",
            )
        console.print(table)
    lead_overview = view.get("lead_overview")
    if isinstance(lead_overview, dict) and lead_overview.get("unassigned_backlog"):
        ids = ", ".join(item["spec_id"] for item in lead_overview["unassigned_backlog"])
        console.print(
            f"[yellow]Lead Overview — Unassigned Backlog ({len(lead_overview['unassigned_backlog'])}):[/yellow] {ids}"
        )


@team_app.command("integrate")
def team_integrate(
    spec_id: Annotated[str, typer.Argument(help="Specification ID to mark INTEGRATION COMPLETED.")],
    skip_verify: Annotated[
        bool,
        typer.Option("--skip-verify", help="Skip re-running configured `atool verify` checks."),
    ] = False,
    force: Annotated[
        bool,
        typer.Option("--force", help="Override integration.md, drift, verify, and upstream dependency gates."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Validate `integration.md`, automated checks, zero drift, and upstream deps, then stamp `INTEGRATION COMPLETED`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        result = integrate_feature(
            paths,
            config,
            spec_id=spec_id,
            run_verify=not skip_verify,
            force=force,
        )
    except (ProjectNotInitializedError, ConfigError, TeamError) as exc:
        fail(str(exc), as_json=as_json)

    payload = {"status": "ok", **result.to_dict()}
    if as_json:
        emit_json(payload)
        return
    console.print(
        f"[bold green]Integrated[/bold green] [cyan]{result.spec_id}[/cyan] -> "
        f"[bold]{result.spec_status}[/bold] (phase {result.phase_id}: {result.phase_status})"
    )
    if result.board_path:
        console.print(f"[dim]Updated {result.board_path}[/dim]")
