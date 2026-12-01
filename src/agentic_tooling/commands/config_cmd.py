"""`atool config get|set|show` subcommands."""

from __future__ import annotations

from typing import Annotated

import typer
import yaml

from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import (
    ConfigError,
    get_config_value,
    load_config,
    save_config,
    set_config_value,
)
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths

config_app = typer.Typer(help="Read or modify '.agentic/config.yaml' settings.")


@config_app.command("show")
def config_show(
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Display the complete validated `.agentic/config.yaml`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json(config)
        return
    console.print(yaml.safe_dump(config, sort_keys=False, allow_unicode=True).strip())


@config_app.command("get")
def config_get(
    key: Annotated[
        str, typer.Argument(help="Dotted config key (e.g., workflow.database.enabled).")
    ],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Read a single value from `.agentic/config.yaml`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        value = get_config_value(config, key)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"key": key, "value": value})
        return
    typer.echo(value)


@config_app.command("set")
def config_set(
    key: Annotated[
        str, typer.Argument(help="Dotted config key (e.g., workflow.database.enabled).")
    ],
    value: Annotated[
        str, typer.Argument(help="New value (booleans: true/false; lists: comma-separated).")
    ],
    sync: Annotated[
        bool,
        typer.Option(
            "--sync/--no-sync",
            help="Automatically re-run 'atool sync' when agents or workflow settings change.",
        ),
    ] = True,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Update a setting in `.agentic/config.yaml`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        updated = set_config_value(config, key, value)
        saved = save_config(paths.config_file, updated)
        new_value = get_config_value(saved, key)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    synced = False
    if sync and (
        key.startswith("agents.") or key.startswith("workflow.") or key.startswith("project.")
    ):
        sync_all_adapters(paths, saved)
        synced = True

    if as_json:
        emit_json({"status": "ok", "key": key, "value": new_value, "synced": synced})
        return

    console.print(f"[bold green]Updated[/bold green] [cyan]{key}[/cyan] = {new_value!r}")
    if synced:
        console.print("[dim]Synchronized agent adapters automatically.[/dim]")
