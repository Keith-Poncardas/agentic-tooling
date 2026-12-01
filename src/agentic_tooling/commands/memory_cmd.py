"""`atool memory add|list` subcommands."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.table import Table

from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.memory import MemoryError, add_memory_entry, list_memory_entries
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths

memory_app = typer.Typer(
    help="Manage Git-tracked structured project memory under '.agentic/memory/'."
)


@memory_app.command("add")
def memory_add(
    kind: Annotated[
        str,
        typer.Argument(
            help="Memory category: decisions, conventions, glossary, or lessons-learned."
        ),
    ],
    title: Annotated[str, typer.Option("--title", "-t", help="Entry title.")],
    body: Annotated[str, typer.Option("--body", "-b", help="Entry body content.")],
    tags: Annotated[
        str | None,
        typer.Option("--tags", help="Optional comma-separated tags."),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Append a structured entry to `.agentic/memory/<kind>.md`."""
    try:
        paths = get_project_paths()
        tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        entry = add_memory_entry(paths, kind=kind, title=title, body=body, tags=tag_list)
    except (ProjectNotInitializedError, MemoryError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", "entry": entry.to_dict()})
        return
    console.print(
        f"[bold green]Recorded[/bold green] in [cyan]{entry.kind}[/cyan]: {entry.heading}"
    )


@memory_app.command("list")
def memory_list(
    kind: Annotated[
        str | None,
        typer.Argument(
            help="Optional category filter (decisions, conventions, glossary, lessons-learned)."
        ),
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """List entries recorded in `.agentic/memory/`."""
    try:
        paths = get_project_paths()
        entries = list_memory_entries(paths, kind=kind)
    except (ProjectNotInitializedError, MemoryError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", "entries": [e.to_dict() for e in entries]})
        return

    if not entries:
        console.print("[dim]No memory entries recorded yet.[/dim]")
        return

    table = Table(title="Project Memory")
    table.add_column("Category", style="cyan")
    table.add_column("Heading", style="bold")
    table.add_column("Date")
    table.add_column("Tags")
    for e in entries:
        table.add_row(e.kind, e.heading, e.date or "-", ", ".join(e.tags) if e.tags else "-")
    console.print(table)
