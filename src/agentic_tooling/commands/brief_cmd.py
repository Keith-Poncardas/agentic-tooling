"""`atool brief` command — emits a deterministic project context manifest for Day-2 work."""

from __future__ import annotations

from typing import Annotated

import typer
from rich.panel import Panel
from rich.table import Table

from agentic_tooling.brief import build_project_brief
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths


def brief_command(
    memory_limit: Annotated[
        int,
        typer.Option(
            "--memory-limit",
            min=1,
            max=100,
            help="Maximum recent memory entries to include per category.",
        ),
    ] = 10,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit compact JSON context brief for AI agent consumption."),
    ] = False,
) -> None:
    """Emit a deterministic project context brief (canonical docs, roadmap, memory, and drift)."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        brief = build_project_brief(paths, config, memory_limit=memory_limit)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json({"status": "ok", **brief})
        return

    proj = brief["project"]
    wf = brief["workflow"]
    design_skill = wf["design"].get("preferred_skill") or "built-in"
    console.print(
        Panel.fit(
            f"[bold cyan]{proj['name']}[/bold cyan]  ({proj['root']})\n"
            f"DB: {'enabled (' + wf['database']['paradigm'] + ')' if wf['database']['enabled'] else 'disabled'} | "
            f"Design: {'enabled (' + design_skill + ')' if wf['design']['enabled'] else 'disabled'}",
            title="atool brief",
        )
    )

    doc_table = Table(title="Canonical Context Docs")
    doc_table.add_column("Doc", style="bold")
    doc_table.add_column("Path")
    doc_table.add_column("Exists")
    doc_table.add_column("Status")
    for key, info in brief["canonical_docs"].items():
        doc_table.add_row(
            key,
            str(info.get("path") or "-"),
            "yes" if info.get("exists") else "no",
            str(info.get("status") or "-"),
        )
    console.print(doc_table)

    rm = brief["roadmap"]
    if rm["exists"]:
        counts = rm["counts"]
        console.print(
            f"[bold]Roadmap:[/bold] {counts['IMPLEMENTED']} implemented | "
            f"{counts['IN PROGRESS']} in progress | {counts['PLANNED']} planned | "
            f"{counts['BLOCKED']} blocked"
        )
        if rm["in_progress"]:
            active_list = ", ".join(f"{s['id']} ({s['kind']})" for s in rm["in_progress"])
            console.print(f"  Active: [cyan]{active_list}[/cyan]")
    else:
        console.print("[dim]Roadmap not yet created (brownfield auto-bootstrap available).[/dim]")

    mem_counts = [f"{k}={len(v)}" for k, v in brief["memory"].items() if v]
    if mem_counts:
        console.print(f"[bold]Memory Entries:[/bold] {', '.join(mem_counts)}")

    if brief["recommended_read_order"]:
        console.print("\n[bold]Recommended Context Read Order:[/bold]")
        for rel in brief["recommended_read_order"]:
            console.print(f"  • {rel}")

    if brief["drift_findings"]:
        console.print("\n[bold yellow]Active Gate / Drift Findings:[/bold yellow]")
        for finding in brief["drift_findings"]:
            console.print(
                f"  - [{finding['level'].upper()}] {finding['artifact']}: {finding['message']}"
            )
