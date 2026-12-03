"""`atool sync` and `atool upgrade` commands."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.table import Table

from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config, migrate_config_file
from agentic_tooling.manifest import check_core_upgrade_available, upgrade_core_assets
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths


def sync_command(
    upgrade: Annotated[
        bool,
        typer.Option(
            "--upgrade",
            "-u",
            help="Also safely upgrade .agentic/core/ and migrate missing config defaults before syncing.",
        ),
    ] = False,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            help="When combined with --upgrade, overwrite locally modified files in .agentic/core/.",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Compile `.agentic/core/` + `.agentic/custom/` into all enabled AI agent adapters."""
    if upgrade:
        upgrade_command(force=force, as_json=as_json)
        return

    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    report = sync_all_adapters(paths, config)
    pending_upgrade = check_core_upgrade_available(paths)
    has_pending = any(pending_upgrade.values())

    if as_json:
        payload = {"status": "ok", **report.to_dict()}
        if has_pending:
            payload["core_upgrade_available"] = pending_upgrade
        emit_json(payload)
        return

    table = Table(title="atool sync")
    table.add_column("Metric", style="bold cyan")
    table.add_column("Details")
    table.add_row("Adapters synced", ", ".join(report.adapters_synced))
    table.add_row("Skills compiled", ", ".join("/" + s for s in report.skills_compiled))
    table.add_row(
        "Custom overrides",
        ", ".join(report.custom_overrides) if report.custom_overrides else "None",
    )
    table.add_row("Managed files written", str(len(report.owned_files) + len(report.block_files)))
    if report.pruned_files:
        table.add_row("Orphaned files pruned", str(len(report.pruned_files)))
    console.print(table)

    if has_pending:
        parts = []
        if pending_upgrade["added"]:
            parts.append(f"{len(pending_upgrade['added'])} added")
        if pending_upgrade["updated"]:
            parts.append(f"{len(pending_upgrade['updated'])} updated")
        if pending_upgrade["removed"]:
            parts.append(f"{len(pending_upgrade['removed'])} obsolete")
        summary = ", ".join(parts)
        console.print(
            f"[bold yellow]Tip:[/bold yellow] Newer bundled core assets are available ({summary}). "
            "Run [bold]atool upgrade[/bold] (or [bold]atool sync --upgrade[/bold]) to pull them into this project."
        )


def upgrade_command(
    force: Annotated[
        bool,
        typer.Option("--force", help="Overwrite locally modified files in .agentic/core/."),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Safely upgrade `.agentic/core/`, migrate missing config defaults, and re-run `atool sync`."""
    try:
        paths = get_project_paths()
        config, config_keys_added = migrate_config_file(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    upgrade_report = upgrade_core_assets(paths, force=force)
    sync_report = sync_all_adapters(paths, config)

    payload = {
        "status": "ok" if not upgrade_report.conflicts else "conflicts",
        "config_keys_added": config_keys_added,
        "upgrade": upgrade_report.to_dict(),
        "sync": sync_report.to_dict(),
    }
    if as_json:
        emit_json(payload)
        return

    console.print(
        f"[bold green]Upgrade complete:[/bold green] "
        f"{len(upgrade_report.updated)} updated, {len(upgrade_report.added)} added, "
        f"{len(upgrade_report.removed)} removed, {len(upgrade_report.unchanged)} unchanged, "
        f"{len(upgrade_report.conflicts)} conflict(s)."
    )
    if config_keys_added:
        console.print(
            f"[cyan]Config defaults added to .agentic/config.yaml:[/cyan] "
            f"{', '.join(config_keys_added)}"
        )
    console.print(
        f"[dim]Synced {len(sync_report.skills_compiled)} skills across "
        f"{', '.join(sync_report.adapters_synced)}.[/dim]"
    )
    if upgrade_report.conflict_files:
        console.print(
            "[bold yellow]Locally modified core files were preserved; new versions written to:[/bold yellow]"
        )
        for cf in upgrade_report.conflict_files:
            console.print(f"  - {cf}")
        console.print(
            "[dim]Tip: Move project-specific overrides into .agentic/custom/ to keep upgrades conflict-free.[/dim]"
        )
