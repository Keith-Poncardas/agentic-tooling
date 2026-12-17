"""`atool migrate` command — deterministic brownfield scanner, non-destructive init, and legacy context snapshot."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from agentic_tooling.adapters import sync_all_adapters
from agentic_tooling.commands._output import console, emit_json, fail, is_interactive_tty
from agentic_tooling.commands.init_cmd import parse_agents, scaffold_project_directories
from agentic_tooling.config import (
    SUPPORTED_AGENTS,
    SUPPORTED_TEAM_PRESETS,
    SUPPORTED_WORKFLOW_MODES,
    ConfigError,
    default_config,
    load_config,
    save_config,
)
from agentic_tooling.git_utils import init_git_repo
from agentic_tooling.manifest import install_core_assets, load_manifest, save_manifest
from agentic_tooling.migrate import (
    MigrationScanReport,
    SnapshotResult,
    scan_repository,
    snapshot_legacy_sources,
)
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.team import ensure_team_workspace


def migrate_command(
    from_files: Annotated[
        list[str] | None,
        typer.Option(
            "--from",
            "-f",
            help="Legacy context/PRD/spec file(s) to snapshot verbatim into docs/context/raw-requirements.md (repeatable).",
        ),
    ] = None,
    scan_only: Annotated[
        bool,
        typer.Option(
            "--scan-only",
            help="Inspect the repository and emit the brownfield inventory report without modifying any files.",
        ),
    ] = False,
    agent: Annotated[
        list[str] | None,
        typer.Option(
            "--agent",
            "-a",
            help="Target AI agent(s) to enable when initializing (repeatable or comma-separated).",
        ),
    ] = None,
    no_db: Annotated[
        bool,
        typer.Option(
            "--no-db",
            help="Force Phase 4a database workflow disabled (overrides auto-detection).",
        ),
    ] = False,
    db: Annotated[
        bool,
        typer.Option(
            "--db",
            help="Force Phase 4a database workflow enabled (overrides auto-detection).",
        ),
    ] = False,
    no_design: Annotated[
        bool,
        typer.Option(
            "--no-design",
            help="Force Phase 4b UI/UX design workflow disabled (overrides auto-detection).",
        ),
    ] = False,
    design: Annotated[
        bool,
        typer.Option(
            "--design",
            help="Force Phase 4b UI/UX design workflow enabled (overrides auto-detection).",
        ),
    ] = False,
    design_skill: Annotated[
        str | None,
        typer.Option(
            "--design-skill",
            help="Preferred external or custom design skill name (e.g., frontend-design).",
        ),
    ] = None,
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
        typer.Option("--no-git", help="Skip Git repository initialization if not already a Git repo."),
    ] = False,
    non_interactive: Annotated[
        bool,
        typer.Option(
            "--non-interactive",
            "-y",
            help="Accept smart scan recommendations and CLI flags without interactive prompts.",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Scan an existing project, initialize `.agentic/` non-destructively, and snapshot legacy context."""
    if no_db and db:
        fail("Pass either --no-db OR --db, not both.", as_json=as_json)
    if no_design and design:
        fail("Pass either --no-design OR --design, not both.", as_json=as_json)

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

    root = Path.cwd().resolve()
    paths = ProjectPaths(root=root)
    scan = scan_repository(root)

    if scan_only:
        payload = {
            "status": "ok",
            "mode": "scan-only",
            "scan": scan.to_dict(),
        }
        if as_json:
            emit_json(payload)
            return
        _render_scan_output(scan, initialized_now=False, snapshot=None, scan_only=True)
        return

    initialized_now = False
    sync_payload: dict[str, object] | None = None
    git_status = "already-git" if scan.is_git_repo else "skipped (--no-git)"

    if not paths.config_file.is_file():
        interactive = not non_interactive and not as_json and is_interactive_tty()
        project_name = scan.project_name
        selected_agents = parse_agents(agent)
        db_enabled = False if no_db else (True if db else scan.database_recommended)
        design_enabled = False if no_design else (True if design else scan.design_recommended)
        preferred_design_skill = (design_skill or "").strip()
        workflow_mode = "team" if team else (normalized_mode or "individual")
        resolved_team_preset = normalized_team_preset or "lite"

        if interactive:
            console.print(Panel.fit(f"[bold cyan]atool migrate[/bold cyan] — {root}"))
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
                default_agents = ",".join(scan.recommended_agents)
                raw_agents = Prompt.ask(
                    f"Enabled AI agents (comma-separated from: {', '.join(SUPPORTED_AGENTS)})",
                    default=default_agents,
                )
                selected_agents = parse_agents([raw_agents])
            if not no_db and not db:
                db_enabled = Confirm.ask(
                    "Enable Phase 4a database workflow (auto-detected)?",
                    default=db_enabled,
                )
            if not no_design and not design:
                design_enabled = Confirm.ask(
                    "Enable Phase 4b UI/UX design workflow (auto-detected)?",
                    default=design_enabled,
                )
                if design_enabled and not preferred_design_skill:
                    preferred_design_skill = Prompt.ask(
                        "Preferred design skill name (leave blank for built-in /agentic-design)",
                        default="",
                    ).strip()

        if selected_agents is None:
            selected_agents = list(scan.recommended_agents)

        try:
            config = default_config(
                project_name=project_name,
                enabled_agents=selected_agents,
                database_enabled=db_enabled,
                database_paradigm=scan.database_paradigm if db_enabled else "auto",
                design_enabled=design_enabled,
                preferred_design_skill=preferred_design_skill if design_enabled else "",
                design_framework=scan.design_framework if design_enabled else "auto",
                git_workflow_enabled=git_workflow,
                workflow_mode=workflow_mode,
                team_preset=resolved_team_preset,
                commands=scan.detected_commands,
            )
            config = save_config(paths.config_file, config)
        except ConfigError as exc:
            fail(str(exc), as_json=as_json)

        scaffold_project_directories(paths)
        if config["workflow"]["mode"] == "team":
            ensure_team_workspace(paths, seed_from_git=False, config=config)
        core_hashes = install_core_assets(paths, overwrite=True)
        manifest = load_manifest(paths)
        manifest["core_files"] = core_hashes
        save_manifest(paths, manifest)
        sync_report = sync_all_adapters(paths, config)
        sync_payload = sync_report.to_dict()
        initialized_now = True

        if not no_git:
            git_res = init_git_repo(root)
            git_status = git_res.message
    else:
        try:
            config = load_config(paths.config_file)
        except ConfigError as exc:
            fail(str(exc), as_json=as_json)
        scaffold_project_directories(paths)

    snapshot_res = SnapshotResult(snapshotted=[], skipped_duplicates=[])
    if from_files:
        resolved_sources: list[Path] = []
        for item in from_files:
            candidate = Path(item)
            if not candidate.is_absolute():
                candidate = root / candidate
            resolved_sources.append(candidate)
        try:
            snapshot_res = snapshot_legacy_sources(paths, resolved_sources)
        except (FileNotFoundError, OSError, UnicodeDecodeError) as exc:
            fail(str(exc), as_json=as_json)

    # Re-scan post-setup so existing_sdd_artifacts reflects current state accurately
    refreshed_scan = scan_repository(root)

    payload = {
        "status": "ok",
        "mode": "migrate",
        "workflow_mode": config["workflow"]["mode"],
        "team_preset": config["workflow"]["team"]["preset"],
        "initialized_now": initialized_now,
        "git": git_status,
        "config": {
            "project_name": config["project"]["name"],
            "workflow_mode": config["workflow"]["mode"],
            "team_preset": config["workflow"]["team"]["preset"],
            "enabled_agents": config["agents"]["enabled"],
            "database_enabled": config["workflow"]["database"]["enabled"],
            "database_paradigm": config["workflow"]["database"]["paradigm"],
            "design_enabled": config["workflow"]["design"]["enabled"],
            "design_framework": config["workflow"]["design"]["framework"],
            "commands": config["commands"],
        },
        "snapshot": snapshot_res.to_dict(),
        "sync": sync_payload,
        "scan": refreshed_scan.to_dict(),
    }

    if as_json:
        emit_json(payload)
        return

    _render_scan_output(
        refreshed_scan,
        initialized_now=initialized_now,
        snapshot=snapshot_res,
        scan_only=False,
    )


def _render_scan_output(
    scan: MigrationScanReport,
    *,
    initialized_now: bool,
    snapshot: SnapshotResult | None,
    scan_only: bool,
) -> None:
    title = "atool migrate --scan-only" if scan_only else "atool migrate"
    status_line = (
        "[bold cyan]Brownfield scan complete (no files modified)[/bold cyan]"
        if scan_only
        else (
            "[bold green]Initialized `.agentic/` for brownfield migration[/bold green]"
            if initialized_now
            else "[bold green]Repository already initialized — refreshed migration inventory[/bold green]"
        )
    )

    langs = ", ".join(scan.languages) if scan.languages else "Unknown"
    db_line = (
        f"enabled ({scan.database_paradigm}) — {', '.join(scan.database_signals[:3])}"
        if scan.database_recommended
        else "not-applicable (no database signals detected)"
    )
    ui_line = (
        f"enabled ({scan.design_framework}) — {', '.join(scan.design_signals[:3])}"
        if scan.design_recommended
        else "not-applicable (no UI framework signals detected)"
    )
    snap_lines = ""
    if snapshot is not None:
        if snapshot.snapshotted:
            snap_lines += f"\n• Snapshotted into raw-requirements.md: [bold]{', '.join(snapshot.snapshotted)}[/bold]"
        if snapshot.skipped_duplicates:
            snap_lines += (
                f"\n• Already snapshotted (skipped): {', '.join(snapshot.skipped_duplicates)}"
            )

    console.print(
        Panel(
            f"{status_line} in [cyan]{scan.root}[/cyan]\n"
            f"• Languages: [bold]{langs}[/bold] | Source files: [bold]{scan.source_file_count}[/bold] | Test files: [bold]{scan.test_file_count}[/bold]\n"
            f"• Recommended Database: [bold]{db_line}[/bold]\n"
            f"• Recommended Design: [bold]{ui_line}[/bold]\n"
            f"• Legacy Docs Found: [bold]{len(scan.legacy_docs)}[/bold] | Legacy AI Configs: [bold]{len(scan.legacy_ai_configs)}[/bold]"
            f"{snap_lines}\n\n"
            f"[bold]Next step:[/bold] Open your AI coding agent and run [cyan]/agentic-migrate[/cyan] "
            f"to draft aligned SDD artifacts and a baseline roadmap for review.",
            title=title,
        )
    )

    if scan.legacy_docs:
        table = Table(title="Discovered Legacy Documentation")
        table.add_column("Path", style="cyan")
        table.add_column("Category", style="magenta")
        table.add_column("Lines", justify="right")
        for doc in scan.legacy_docs[:15]:
            table.add_row(doc.path, doc.category, str(doc.lines))
        console.print(table)

    if scan.legacy_ai_configs:
        ai_table = Table(title="Discovered Existing AI Configs")
        ai_table.add_column("Path", style="cyan")
        ai_table.add_column("Kind", style="yellow")
        ai_table.add_column("Notes")
        for cfg in scan.legacy_ai_configs:
            ai_table.add_row(cfg.path, cfg.kind, cfg.note)
        console.print(ai_table)
