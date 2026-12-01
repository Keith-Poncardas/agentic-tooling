"""`atool skill new|import|list` subcommands for custom skills, imported design skills, and overrides."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.adapters.base import load_merged_assets
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config, save_config
from agentic_tooling.frontmatter import ArtifactError, parse_frontmatter, render_frontmatter
from agentic_tooling.paths import (
    ProjectNotInitializedError,
    get_bundled_assets_root,
    get_project_paths,
)

skill_app = typer.Typer(
    help="Create, import, and inspect custom skills in '.agentic/custom/skills/'."
)

_VALID_SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


@skill_app.command("new")
def skill_new(
    name: Annotated[
        str,
        typer.Argument(help="Skill name (e.g., myteam.release or agentic-design to override)."),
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


@skill_app.command("import")
def skill_import(
    source: Annotated[
        str,
        typer.Argument(help="Path to a local SKILL.md file, Markdown file, or skill directory."),
    ],
    name: Annotated[
        str | None,
        typer.Option(
            "--name",
            "-n",
            help="Override imported skill name (defaults to frontmatter/folder name).",
        ),
    ] = None,
    set_design: Annotated[
        bool,
        typer.Option(
            "--set-design",
            help="Also register this imported skill as workflow.design.preferred_skill in .agentic/config.yaml.",
        ),
    ] = False,
    force: Annotated[
        bool,
        typer.Option("--force", help="Overwrite existing custom skill with the same name."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON output.")] = False,
) -> None:
    """Import an external/team skill file or directory into `.agentic/custom/skills/` and sync all agents."""
    src_path = Path(source).expanduser().resolve()
    if not src_path.exists():
        fail(f"Source skill path not found: {src_path}", as_json=as_json)

    if src_path.is_dir():
        skill_md = src_path / "SKILL.md"
        if not skill_md.is_file():
            fail(
                f"Skill directory '{src_path}' must contain a 'SKILL.md' file.",
                as_json=as_json,
            )
        inferred_default = src_path.name
    else:
        if src_path.suffix.lower() != ".md":
            fail(f"Skill file must be a Markdown (.md) file: {src_path}", as_json=as_json)
        skill_md = src_path
        inferred_default = (
            src_path.parent.name if src_path.name.upper() == "SKILL.MD" else src_path.stem
        )

    try:
        meta, body = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    except ArtifactError as exc:
        fail(f"Invalid frontmatter in '{skill_md}': {exc}", as_json=as_json)

    raw_name = (name or str(meta.get("name") or "") or inferred_default).strip().lower()
    clean_name = re.sub(r"[^a-z0-9._-]+", "-", raw_name).strip("-")
    if not clean_name or not _VALID_SKILL_NAME_RE.match(clean_name):
        fail(
            f"Could not determine a valid skill name from '{raw_name}'. Pass --name.",
            as_json=as_json,
        )

    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    dest_dir = paths.custom_dir / "skills" / clean_name
    if dest_dir.exists() and not force:
        fail(
            f"Custom skill '{clean_name}' already exists at '{dest_dir}'. Pass --force to overwrite.",
            as_json=as_json,
        )
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    copied_files: list[str] = []
    if src_path.is_dir():
        for item in sorted(src_path.rglob("*")):
            if not item.is_file():
                continue
            rel_item = item.relative_to(src_path)
            if rel_item.as_posix() == "SKILL.md":
                continue
            target = dest_dir / rel_item
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(item.read_bytes())
            copied_files.append(target.relative_to(paths.root).as_posix())

    updated_meta = dict(meta)
    updated_meta["name"] = clean_name
    if not updated_meta.get("description"):
        updated_meta["description"] = f"Imported custom skill ({clean_name})."
    dest_skill_md = dest_dir / "SKILL.md"
    dest_skill_md.write_text(render_frontmatter(updated_meta, body), encoding="utf-8")
    copied_files.insert(0, dest_skill_md.relative_to(paths.root).as_posix())

    if set_design:
        config["workflow"]["design"]["enabled"] = True
        config["workflow"]["design"]["preferred_skill"] = clean_name
        config = save_config(paths.config_file, config)

    sync_report = sync_all_adapters(paths, config)
    payload = {
        "status": "ok",
        "skill": clean_name,
        "set_design": set_design,
        "files_imported": copied_files,
        "sync": sync_report.to_dict(),
    }
    if as_json:
        emit_json(payload)
        return

    console.print(
        f"[bold green]Imported skill[/bold green] [cyan]/{clean_name}[/cyan] "
        f"({len(copied_files)} file(s)) into .agentic/custom/skills/{clean_name}/"
    )
    if set_design:
        console.print(f"[bold cyan]Set as preferred design skill:[/bold cyan] {clean_name}")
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
