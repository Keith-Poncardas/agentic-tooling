"""`atool skill new|list` subcommands for custom skills and overrides."""

from __future__ import annotations

import re
from typing import Annotated

import typer
from rich.table import Table

from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.adapters.base import load_merged_assets
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config
from agentic_tooling.paths import (
    ProjectNotInitializedError,
    get_bundled_assets_root,
    get_project_paths,
)

skill_app = typer.Typer(
    help="Create custom skills in '.agentic/custom/skills/' and inspect active skills."
)

_VALID_SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


@skill_app.command("new")
def skill_new(
    name: Annotated[
        str, typer.Argument(help="Skill name (e.g., myteam.release or agentic.grill to override).")
    ],
    description: Annotated[
        str,
        typer.Option("--description", "-d", help="Short description of what this skill does."),
    ] = "Custom project workflow skill.",
    force: Annotated[
        bool,
        typer.Option("--force", help="Overwrite if custom skill already exists."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Scaffold a custom skill under `.agentic/custom/skills/<name>/SKILL.md` and run `atool sync`."""
    clean_name = name.strip().lower()
    if not _VALID_SKILL_NAME_RE.match(clean_name):
        fail(
            f"Invalid skill name '{name}'. Use lowercase letters, digits, dots, underscores, or hyphens.",
            as_json=as_json,
        )

    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    dest = paths.custom_dir / "skills" / clean_name / "SKILL.md"
    if dest.exists() and not force:
        fail(
            f"Custom skill already exists at '{dest}'. Pass --force to overwrite.", as_json=as_json
        )

    template_path = get_bundled_assets_root() / "core" / "templates" / "custom-skill.md"
    template_text = template_path.read_text(encoding="utf-8")
    rendered = template_text.replace("{{name}}", clean_name).replace("{{description}}", description)

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(rendered, encoding="utf-8")

    sync_report = sync_all_adapters(paths, config)
    rel = dest.relative_to(paths.root).as_posix()

    if as_json:
        emit_json({"status": "ok", "skill": clean_name, "path": rel, "sync": sync_report.to_dict()})
        return
    console.print(
        f"[bold green]Created custom skill[/bold green] [cyan]/{clean_name}[/cyan] at {rel}"
    )
    console.print(f"[dim]Synced to adapters: {', '.join(sync_report.adapters_synced)}[/dim]")


@skill_app.command("list")
def skill_list(
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """List all active skills (showing whether each comes from `core` or `custom`)."""
    try:
        paths = get_project_paths()
    except ProjectNotInitializedError as exc:
        fail(str(exc), as_json=as_json)

    assets = load_merged_assets(paths)
    items = [
        {
            "name": s.name,
            "layer": s.source_layer,
            "description": s.description,
            "source_path": s.source_path,
        }
        for s in sorted(
            assets.skills.values(), key=lambda x: (int(x.metadata.get("phase", 99)), x.name)
        )
    ]
    if as_json:
        emit_json({"status": "ok", "skills": items})
        return

    table = Table(title="Active Skills")
    table.add_column("Command", style="bold cyan")
    table.add_column("Layer")
    table.add_column("Description")
    for item in items:
        layer_badge = "[yellow]custom[/yellow]" if item["layer"] == "custom" else "core"
        table.add_row(f"/{item['name']}", layer_badge, item["description"])
    console.print(table)
