"""`atool init` command — greenfield and brownfield project initialization."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.panel import Panel
from rich.prompt import Confirm, Prompt

from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.commands._output import console, emit_json, fail, is_interactive_tty
from agentic_tooling.config import (
    SUPPORTED_AGENTS,
    SUPPORTED_TEAM_PRESETS,
    SUPPORTED_WORKFLOW_MODES,
    ConfigError,
    default_config,
    detect_project_commands,
    save_config,
)
from agentic_tooling.git_utils import init_git_repo
from agentic_tooling.manifest import install_core_assets, load_manifest, save_manifest
from agentic_tooling.paths import ProjectPaths, get_bundled_assets_root
from agentic_tooling.team import ensure_team_workspace


def init_command(
    target_dir: Annotated[
        str | None,
        typer.Argument(help="Directory name for a new project (omit when using --here)."),
    ] = None,
    here: Annotated[
        bool,
        typer.Option("--here", help="Initialize inside the current directory (brownfield safe)."),
    ] = False,
    agent: Annotated[
        list[str] | None,
        typer.Option(
            "--agent",
            "-a",
            help="Target AI agent(s) to enable (repeatable or comma-separated: antigravity, claude, cursor, copilot, gemini).",
        ),
    ] = None,
    no_db: Annotated[
        bool,
        typer.Option(
            "--no-db", help="Disable Phase 4a database workflow for database-free projects."
        ),
    ] = False,
    no_design: Annotated[
        bool,
        typer.Option(
            "--no-design", help="Disable Phase 4b UI/UX design workflow for UI-free projects."
        ),
    ] = False,
    design_skill: Annotated[
        str | None,
        typer.Option(
            "--design-skill",
            help="Preferred external or custom design skill name (e.g., frontend-design, ui-ux-pro-max).",
        ),
    ] = None,
    branch_per_spec: Annotated[
        bool,
        typer.Option(
            "--branch-per-spec", help="Auto-create a Git branch on 'atool roadmap start'."
        ),
    ] = False,
    git_workflow: Annotated[
        bool,
        typer.Option(
            "--git-workflow",
            help="Opt in to the optional Git Workflow & Release Management rules (workflow.git.enabled: true).",
        ),
    ] = False,
    mode: Annotated[
        str | None,
        typer.Option(
            "--mode",
            help="Development mode: 'individual' (default) or 'team'.",
        ),
    ] = None,
    team: Annotated[
        bool,
        typer.Option(
            "--team",
            help="Shorthand for '--mode team' to enable multi-developer Team Mode.",
        ),
    ] = False,
    team_preset: Annotated[
        str | None,
        typer.Option(
            "--team-preset",
            help=f"Team Mode governance preset ({' | '.join(SUPPORTED_TEAM_PRESETS)}, default: lite).",
        ),
    ] = None,
    no_git: Annotated[
        bool,
        typer.Option("--no-git", help="Skip Git repository initialization."),
    ] = False,
    non_interactive: Annotated[
        bool,
        typer.Option(
            "--non-interactive", "-y", help="Accept defaults/flags without interactive prompts."
        ),
    ] = False,
    force: Annotated[
        bool,
        typer.Option(
            "--force", help="Overwrite existing .agentic/config.yaml if already initialized."
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Initialize a new or existing project with the canonical `.agentic/` SDD environment."""
    if here and target_dir:
        fail("Pass either a target directory OR --here, not both.", as_json=as_json)

    normalized_mode = mode.strip().lower() if mode is not None else None
    if normalized_mode is not None and normalized_mode not in SUPPORTED_WORKFLOW_MODES:
        fail(
            f"Unsupported workflow mode '{mode}'. Supported: {', '.join(SUPPORTED_WORKFLOW_MODES)}",
            as_json=as_json,
        )
    if team and normalized_mode == "individual":
        fail("Pass either --mode individual OR --team, not both.", as_json=as_json)

    normalized_team_preset = team_preset.strip().lower() if team_preset is not None else None
    if (
        normalized_team_preset is not None
        and normalized_team_preset not in SUPPORTED_TEAM_PRESETS
    ):
        fail(
            f"Unsupported team preset '{team_preset}'. Supported: {', '.join(SUPPORTED_TEAM_PRESETS)}",
            as_json=as_json,
        )

    if here:
        root = Path.cwd().resolve()
    elif target_dir:
        root = (Path.cwd() / target_dir).resolve()
    else:
        fail(
            "Specify a project directory (e.g., 'atool init my-app') or pass '--here'.",
            as_json=as_json,
        )

    paths = ProjectPaths(root=root)
    if paths.config_file.is_file() and not force:
        fail(
            f"Project already initialized at '{root}'. Use 'atool upgrade' or pass '--force'.",
            as_json=as_json,
        )

    root.mkdir(parents=True, exist_ok=True)
    interactive = not non_interactive and not as_json and is_interactive_tty()

    project_name = root.name
    selected_agents = parse_agents(agent)
    db_enabled = not no_db
    design_enabled = not no_design
    preferred_design_skill = (design_skill or "").strip()
    use_branch_per_spec = branch_per_spec
    workflow_mode = "team" if team else (normalized_mode or "individual")
    resolved_team_preset = normalized_team_preset or "lite"
    detected_commands = detect_project_commands(root)

    if interactive:
        console.print(Panel.fit(f"[bold cyan]atool init[/bold cyan] — {root}"))
        project_name = Prompt.ask("Project name", default=project_name)
        if normalized_mode is None and not team:
            workflow_mode = Prompt.ask(
                "Development mode",
                choices=list(SUPPORTED_WORKFLOW_MODES),
                default="individual",
            )
        if workflow_mode == "team" and normalized_team_preset is None:
            resolved_team_preset = Prompt.ask(
                "Team workflow preset",
                choices=list(SUPPORTED_TEAM_PRESETS),
                default="lite",
            )
        if selected_agents is None:
            raw_agents = Prompt.ask(
                f"Enabled AI agents (comma-separated from: {', '.join(SUPPORTED_AGENTS)})",
                default="antigravity,claude",
            )
            selected_agents = parse_agents([raw_agents])
        if not no_db:
            db_enabled = Confirm.ask("Does this project use a database (Phase 4a)?", default=True)
        if not no_design:
            design_enabled = Confirm.ask(
                "Does this project have a UI/UX layer (Phase 4b)?", default=True
            )
            if design_enabled and not preferred_design_skill:
                preferred_design_skill = Prompt.ask(
                    "Preferred design skill name (leave blank for built-in /agentic-design)",
                    default="",
                ).strip()
        if not branch_per_spec:
            use_branch_per_spec = Confirm.ask(
                "Auto-create a Git branch per specification in Phase 6?",
                default=False,
            )

    if selected_agents is None:
        selected_agents = ["antigravity", "claude"]

    try:
        config = default_config(
            project_name=project_name,
            enabled_agents=selected_agents,
            database_enabled=db_enabled,
            design_enabled=design_enabled,
            preferred_design_skill=preferred_design_skill if design_enabled else "",
            branch_per_spec=use_branch_per_spec,
            git_workflow_enabled=git_workflow,
            workflow_mode=workflow_mode,
            team_preset=resolved_team_preset,
            commands=detected_commands,
        )
        config = save_config(paths.config_file, config)
    except ConfigError as exc:
        fail(str(exc), as_json=as_json)

    # Scaffold user-owned directories & starters (non-destructive on brownfield)
    scaffold_project_directories(paths)
    if config["workflow"]["mode"] == "team":
        ensure_team_workspace(paths, seed_from_git=False, config=config)
    core_hashes = install_core_assets(paths, overwrite=True)

    manifest = load_manifest(paths)
    manifest["core_files"] = core_hashes
    save_manifest(paths, manifest)

    sync_report = sync_all_adapters(paths, config)

    git_status = "skipped (--no-git)"
    if not no_git:
        git_res = init_git_repo(root)
        git_status = git_res.message

    payload = {
        "status": "ok",
        "root": root.as_posix(),
        "project_name": project_name,
        "workflow_mode": config["workflow"]["mode"],
        "team_preset": config["workflow"]["team"]["preset"],
        "enabled_agents": config["agents"]["enabled"],
        "database_enabled": config["workflow"]["database"]["enabled"],
        "design_enabled": config["workflow"]["design"]["enabled"],
        "preferred_design_skill": config["workflow"]["design"]["preferred_skill"],
        "detected_commands": detected_commands,
        "git": git_status,
        "core_files_installed": len(core_hashes),
        "sync": sync_report.to_dict(),
    }

    if as_json:
        emit_json(payload)
        return

    design_summary = (
        f"enabled (preferred skill: {config['workflow']['design']['preferred_skill']})"
        if config["workflow"]["design"]["enabled"]
        and config["workflow"]["design"]["preferred_skill"]
        else (
            "enabled (built-in /agentic-design)"
            if config["workflow"]["design"]["enabled"]
            else "not-applicable"
        )
    )

    console.print(
        Panel(
            f"[bold green]Initialized agentic environment[/bold green] in [cyan]{root}[/cyan]\n"
            f"• Development mode: [bold]{config['workflow']['mode']}[/bold]\n"
            f"• Agents enabled: [bold]{', '.join(sync_report.adapters_synced)}[/bold]\n"
            f"• Core assets installed: [bold]{len(core_hashes)}[/bold]\n"
            f"• Design Phase: [bold]{design_summary}[/bold]\n"
            f"• Skills compiled: [bold]{len(sync_report.skills_compiled)}[/bold] "
            f"({', '.join('/' + s for s in sync_report.skills_compiled)})\n"
            f"• Git: {git_status}\n\n"
            f"[bold]Next step:[/bold] Open your AI coding agent and run [cyan]/agentic-context[/cyan] "
            f"with your raw project vision.",
            title="atool init",
        )
    )


def parse_agents(raw: list[str] | None) -> list[str] | None:
    if not raw:
        return None
    parsed: list[str] = []
    for entry in raw:
        for item in entry.split(","):
            clean = item.strip().lower()
            if clean and clean not in parsed:
                parsed.append(clean)
    return parsed


def scaffold_project_directories(paths: ProjectPaths) -> None:
    starters = get_bundled_assets_root() / "starters"
    templates = get_bundled_assets_root() / "core" / "templates"

    # Custom override directories
    for sub in ("skills", "rules", "agents", "prompts"):
        (paths.custom_dir / sub).mkdir(parents=True, exist_ok=True)

    # Documentation & spec workspaces
    for d in (
        paths.context_dir,
        paths.database_dir,
        paths.design_references_dir,
        paths.roadmap_dir,
        paths.architecture_dir,
        paths.specs_dir,
        paths.memory_dir,
        paths.tools_dir,
    ):
        d.mkdir(parents=True, exist_ok=True)

    # Copy starter files only if absent (brownfield-safe)
    memory_starters = starters / "memory"
    if memory_starters.is_dir():
        for src in sorted(memory_starters.glob("*.md")):
            dest = paths.memory_dir / src.name
            if not dest.exists():
                dest.write_bytes(src.read_bytes())

    mcp_src = starters / "tools" / "mcp-template.json"
    mcp_dest = paths.tools_dir / "mcp-template.json"
    if mcp_src.is_file() and not mcp_dest.exists():
        mcp_dest.write_bytes(mcp_src.read_bytes())

    arch_src = starters / "architecture-overview.md"
    arch_dest = paths.architecture_dir / "overview.md"
    if arch_src.is_file() and not arch_dest.exists():
        arch_dest.write_bytes(arch_src.read_bytes())

    raw_src = templates / "raw-requirements.md"
    if raw_src.is_file() and not paths.raw_requirements_file.exists():
        paths.raw_requirements_file.write_bytes(raw_src.read_bytes())

    design_ref_src = starters / "design-references-readme.md"
    design_ref_dest = paths.design_references_dir / "README.md"
    if design_ref_src.is_file() and not design_ref_dest.exists():
        design_ref_dest.write_bytes(design_ref_src.read_bytes())
