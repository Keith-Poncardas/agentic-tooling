"""`atool git` command group — opt-in Git workflow status and deterministic preflight guard rails."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

import typer
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from agentic_tooling.commands._output import console, emit_json, fail, is_interactive_tty
from agentic_tooling.config import ConfigError, default_config, load_config
from agentic_tooling.git_release import (
    DeployPrepResult,
    MergeResult,
    PushResult,
    ReleaseResult,
    analyze_next_version,
    merge_branch,
    prepare_deployment,
    prepare_release,
    push_guarded,
)
from agentic_tooling.git_utils import (
    CONVENTIONAL_COMMIT_TYPES,
    SUPPORTED_WORK_TYPES,
    BranchStartResult,
    CommitResult,
    GitPreflightReport,
    GitRepoSnapshot,
    create_conventional_commit,
    ensure_integration_branch,
    evaluate_git_preflight,
    inspect_git_repo,
    start_work_branch,
    suggest_conventional_commit,
)
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths

git_app = typer.Typer(
    help="Optional Git workflow inspection, repository guard rails, and release management helpers.",
    no_args_is_help=True,
)


def _load_git_context(as_json: bool) -> tuple[Path, dict[str, Any], dict[str, Any], bool]:
    """Return `(root, workflow_git_config, commands, project_initialized)` cleanly."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
        return paths.root, config["workflow"]["git"], config.get("commands", {}), True
    except ProjectNotInitializedError:
        cwd = Path.cwd().resolve()
        defaults = default_config(project_name=cwd.name)
        return cwd, defaults["workflow"]["git"], defaults["commands"], False
    except ConfigError as exc:
        fail(str(exc), as_json=as_json)


@git_app.command("status")
def git_status(
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Inspect Git repository state, workflow mode (local-only vs remote), and guard-rail context."""
    root, git_cfg, _commands, initialized = _load_git_context(as_json=as_json)
    snapshot = inspect_git_repo(root, git_config=git_cfg)

    payload = {
        "status": "ok",
        "project_initialized": initialized,
        "git_workflow_enabled": bool(git_cfg.get("enabled", False)),
        "strategy": str(git_cfg.get("strategy", "gitflow")),
        "merge_mode": str(git_cfg.get("merge_mode", "local")),
        "snapshot": snapshot.to_dict(),
    }
    if as_json:
        emit_json(payload)
        return

    _render_status(snapshot, git_cfg=git_cfg, initialized=initialized)


@git_app.command("preflight")
def git_preflight(
    remote: Annotated[
        str | None,
        typer.Option(
            "--remote",
            help="Remote name to verify when --require-remote is passed (defaults to workflow.git.remote).",
        ),
    ] = None,
    require_commits: Annotated[
        bool,
        typer.Option(
            "--require-commits",
            help="Fail if the repository has no initial commit history yet (unborn HEAD).",
        ),
    ] = False,
    require_clean: Annotated[
        bool,
        typer.Option(
            "--require-clean",
            help="Fail if the working tree has staged, unstaged, or untracked changes.",
        ),
    ] = False,
    require_remote: Annotated[
        bool,
        typer.Option(
            "--require-remote",
            help="Fail if the expected remote (e.g., origin) is not configured.",
        ),
    ] = False,
    forbid_prod: Annotated[
        bool,
        typer.Option(
            "--forbid-prod",
            help="Fail if the currently checked-out branch is the configured production branch.",
        ),
    ] = False,
    forbid_detached: Annotated[
        bool,
        typer.Option(
            "--forbid-detached",
            help="Fail if the repository is currently in a detached HEAD state.",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Run deterministic Git repository guard rails before branching, committing, merging, or pushing."""
    root, git_cfg, _commands, initialized = _load_git_context(as_json=as_json)
    snapshot = inspect_git_repo(root, git_config=git_cfg)
    report = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=require_commits,
        require_clean=require_clean,
        require_remote=require_remote,
        remote_name=remote,
        forbid_production_branch=forbid_prod,
        forbid_detached_head=forbid_detached,
    )

    if as_json:
        emit_json(
            {
                "status": "ok" if report.ok else "error",
                "project_initialized": initialized,
                "git_workflow_enabled": bool(git_cfg.get("enabled", False)),
                **report.to_dict(),
            }
        )
        raise typer.Exit(code=report.exit_code)

    _render_preflight(report)
    raise typer.Exit(code=report.exit_code)


@git_app.command("init-branches")
def git_init_branches(
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Initialize the configured development branch (e.g., `develop`) off production (`main`) in gitflow mode."""
    root, git_cfg, _commands, initialized = _load_git_context(as_json=as_json)
    result = ensure_integration_branch(root, git_config=git_cfg)

    if as_json:
        emit_json(
            {
                "status": "ok" if result.ok else "error",
                "project_initialized": initialized,
                **result.to_dict(),
            }
        )
        raise typer.Exit(code=result.exit_code)

    _render_branch_result(result, title="atool git init-branches")
    raise typer.Exit(code=result.exit_code)


@git_app.command("start")
def git_start(
    work_type: Annotated[
        str,
        typer.Argument(
            help=f"Work type determining branch prefix and base branch ({', '.join(SUPPORTED_WORK_TYPES)})."
        ),
    ],
    name: Annotated[
        str,
        typer.Argument(help="Short descriptive branch name (auto-slugified)."),
    ],
    base: Annotated[
        str | None,
        typer.Option(
            "--base",
            help="Optional base branch override (defaults to develop in gitflow, main for hotfix/github-flow).",
        ),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Safely create or switch to a standardized work branch (`feature/`, `fix/`, `refactor/`, `hotfix/`)."""
    root, git_cfg, _commands, initialized = _load_git_context(as_json=as_json)
    try:
        result = start_work_branch(
            root=root,
            work_type=work_type,
            name=name,
            git_config=git_cfg,
            base_override=base,
        )
    except ValueError as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json(
            {
                "status": "ok" if result.ok else "error",
                "project_initialized": initialized,
                **result.to_dict(),
            }
        )
        raise typer.Exit(code=result.exit_code)

    _render_branch_result(result, title="atool git start")
    raise typer.Exit(code=result.exit_code)


@git_app.command("commit")
def git_commit(
    message: Annotated[
        str | None,
        typer.Option(
            "--message",
            "-m",
            help="Full Conventional Commit message (e.g., 'feat(git): add preflight checks').",
        ),
    ] = None,
    commit_type: Annotated[
        str | None,
        typer.Option(
            "--type",
            "-t",
            help=f"Conventional Commit type ({', '.join(CONVENTIONAL_COMMIT_TYPES[:7])}, ...).",
        ),
    ] = None,
    scope: Annotated[
        str | None,
        typer.Option("--scope", "-s", help="Optional Conventional Commit scope (e.g., auth, cli)."),
    ] = None,
    description: Annotated[
        str | None,
        typer.Option("--description", "-d", help="Concise Conventional Commit description."),
    ] = None,
    body: Annotated[
        str | None,
        typer.Option("--body", help="Optional multi-line commit body."),
    ] = None,
    breaking: Annotated[
        bool,
        typer.Option("--breaking", help="Mark commit as a breaking SemVer MAJOR change (`!`)."),
    ] = False,
    breaking_note: Annotated[
        str | None,
        typer.Option("--breaking-note", help="Optional `BREAKING CHANGE:` footer description."),
    ] = None,
    auto: Annotated[
        bool,
        typer.Option(
            "--auto",
            help="Generate a deterministic Conventional Commit message from staged files & branch.",
        ),
    ] = False,
    stage_all: Annotated[
        bool,
        typer.Option("--all", "-a", help="Stage all modified and untracked files before committing."),
    ] = False,
    no_verify: Annotated[
        bool,
        typer.Option(
            "--no-verify",
            help="Skip lightweight lint/typecheck pre-commit checks (forbidden on production branch).",
        ),
    ] = False,
    allow_prod: Annotated[
        bool,
        typer.Option(
            "--allow-prod",
            help="Explicitly allow committing on the production branch (still requires checks).",
        ),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Validate commit, guard rails, and checks without committing."),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Validate and create a standardized Conventional Commit with lightweight pre-commit checks."""
    root, git_cfg, commands, initialized = _load_git_context(as_json=as_json)

    # Interactive TTY builder when no message/type/auto flags are supplied
    if (
        not message
        and not (commit_type and description)
        and not auto
        and not as_json
        and is_interactive_tty()
    ):
        snap = inspect_git_repo(root, git_config=git_cfg)
        preview_files = (
            list(dict.fromkeys([*snap.staged_files, *snap.unstaged_files, *snap.untracked_files]))
            if stage_all
            else list(snap.staged_files)
        )
        s_type, s_scope, s_desc = suggest_conventional_commit(
            preview_files, branch_name=snap.current_branch
        )
        commit_type = Prompt.ask(
            f"Commit type ({', '.join(CONVENTIONAL_COMMIT_TYPES[:7])})",
            default=commit_type or s_type,
        ).strip()
        scope_in = Prompt.ask("Scope (optional)", default=scope or s_scope or "").strip()
        scope = scope_in or None
        description = Prompt.ask("Description", default=description or s_desc).strip()
        if not breaking:
            breaking = Confirm.ask("Is this a breaking change (SemVer MAJOR)?", default=False)

    result = create_conventional_commit(
        root,
        message=message,
        commit_type=commit_type,
        scope=scope,
        description=description,
        body=body,
        breaking=breaking,
        breaking_note=breaking_note,
        auto=auto,
        stage_all=stage_all,
        no_verify=no_verify,
        allow_prod=allow_prod,
        dry_run=dry_run,
        git_config=git_cfg,
        commands=commands,
    )

    if as_json:
        emit_json(
            {
                "status": "ok" if result.ok else "error",
                "project_initialized": initialized,
                **result.to_dict(),
            }
        )
        raise typer.Exit(code=result.exit_code)

    _render_commit_result(result)
    raise typer.Exit(code=result.exit_code)


@git_app.command("version")
def git_version(
    bump: Annotated[
        str,
        typer.Option("--bump", help="SemVer increment: auto, major, minor, or patch."),
    ] = "auto",
    pre: Annotated[
        str | None,
        typer.Option("--pre", help="Optional pre-release identifier: alpha, beta, or rc."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Analyze Conventional Commit history and compute the next SemVer version & tag."""
    root, git_cfg, _commands, initialized = _load_git_context(as_json=as_json)
    snap = inspect_git_repo(root, git_config=git_cfg)
    if not snap.is_repo:
        fail("Current directory is not inside a Git repository.", as_json=as_json)
    try:
        plan = analyze_next_version(root, git_config=git_cfg, bump=bump, pre_id=pre)
    except ValueError as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json(
            {
                "status": "ok",
                "project_initialized": initialized,
                **plan.to_dict(),
            }
        )
        return

    console.print(
        Panel(
            f"• Current Version: [bold]{plan.current_version}[/bold] "
            f"(tag: [cyan]{plan.current_tag or 'none'}[/cyan])\n"
            f"• Recommended Bump: [bold yellow]{plan.recommended_bump}[/bold yellow] "
            f"({len(plan.commits)} commit(s) analyzed)\n"
            f"• Next Version: [bold green]{plan.next_version}[/bold green] "
            f"(tag: [cyan]{plan.next_tag}[/cyan])\n"
            f"• Version Files Detected: {', '.join(plan.version_files) if plan.version_files else 'None (tags only)'}",
            title="atool git version",
        )
    )


@git_app.command("merge")
def git_merge(
    source: Annotated[
        str | None,
        typer.Option("--source", help="Source branch to merge (defaults to current branch)."),
    ] = None,
    target: Annotated[
        str | None,
        typer.Option(
            "--target",
            help="Target branch (auto-routed to develop or main based on branch type & strategy).",
        ),
    ] = None,
    confirm_prod: Annotated[
        bool,
        typer.Option(
            "--confirm-prod",
            help="Explicit confirmation required when merging into the production branch.",
        ),
    ] = False,
    delete_branch: Annotated[
        bool,
        typer.Option("--delete-branch", help="Delete the merged local source branch after success."),
    ] = False,
    push: Annotated[
        bool,
        typer.Option("--push", help="Push updated target branch(es) after verifying remote exists."),
    ] = False,
    pr: Annotated[
        bool,
        typer.Option("--pr", help="Use Pull Request mode (push branch & create PR via gh CLI)."),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Safely validate and merge a branch with full checks, conflict abort, and hotfix back-merge."""
    root, git_cfg, commands, initialized = _load_git_context(as_json=as_json)
    result = merge_branch(
        root,
        source_branch=source,
        target_branch=target,
        confirm_prod=confirm_prod,
        delete_source=delete_branch,
        push=push,
        pr_mode=pr,
        git_config=git_cfg,
        commands=commands,
    )
    if as_json:
        emit_json(
            {
                "status": "ok" if result.ok else "error",
                "project_initialized": initialized,
                **result.to_dict(),
            }
        )
        raise typer.Exit(code=result.exit_code)

    _render_merge_result(result)
    raise typer.Exit(code=result.exit_code)


@git_app.command("release")
def git_release(
    bump: Annotated[
        str,
        typer.Option("--bump", help="SemVer bump: auto, major, minor, or patch."),
    ] = "auto",
    pre: Annotated[
        str | None,
        typer.Option("--pre", help="Cut a pre-release on develop: alpha, beta, or rc."),
    ] = None,
    confirm_prod: Annotated[
        bool,
        typer.Option(
            "--confirm-prod",
            help="Explicit confirmation required for cutting a production release on main.",
        ),
    ] = False,
    no_changelog: Annotated[
        bool,
        typer.Option("--no-changelog", help="Skip updating CHANGELOG.md for this release."),
    ] = False,
    push: Annotated[
        bool,
        typer.Option("--push", help="Push release branch and tag after verifying remote exists."),
    ] = False,
    deploy: Annotated[
        bool,
        typer.Option(
            "--deploy",
            help="Explicitly execute configured commands.deploy_dev/deploy_prod after tagging (never auto-deploys without this flag).",
        ),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Preview version, files, and checks without mutating Git."),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Prepare a SemVer pre-release or production release (version sync, changelog, annotated tag)."""
    root, git_cfg, commands, initialized = _load_git_context(as_json=as_json)
    try:
        result = prepare_release(
            root,
            bump=bump,
            pre_id=pre,
            confirm_prod=confirm_prod,
            update_changelog_flag=False if no_changelog else None,
            push=push,
            execute_deploy=deploy,
            dry_run=dry_run,
            git_config=git_cfg,
            commands=commands,
        )
    except ValueError as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json(
            {
                "status": "ok" if result.ok else "error",
                "project_initialized": initialized,
                **result.to_dict(),
            }
        )
        raise typer.Exit(code=result.exit_code)

    _render_release_result(result)
    raise typer.Exit(code=result.exit_code)


@git_app.command("push")
def git_push(
    remote: Annotated[
        str | None,
        typer.Option("--remote", help="Remote name to push to (defaults to workflow.git.remote)."),
    ] = None,
    tags: Annotated[
        bool,
        typer.Option("--tags", help="Also push Git tags to the configured remote."),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Push current branch (and optional tags) only after verifying the expected remote is configured."""
    root, git_cfg, _commands, initialized = _load_git_context(as_json=as_json)
    result = push_guarded(root, remote=remote, push_tags=tags, git_config=git_cfg)
    if as_json:
        emit_json(
            {
                "status": "ok" if result.ok else "error",
                "project_initialized": initialized,
                **result.to_dict(),
            }
        )
        raise typer.Exit(code=result.exit_code)

    _render_push_result(result)
    raise typer.Exit(code=result.exit_code)


@git_app.command("deploy-prep")
def git_deploy_prep(
    env: Annotated[
        str,
        typer.Option("--env", help="Target deployment environment: dev or prod."),
    ] = "prod",
    deploy: Annotated[
        bool,
        typer.Option(
            "--deploy",
            help="Explicitly execute configured commands.deploy_dev/deploy_prod (off by default).",
        ),
    ] = False,
    confirm_prod: Annotated[
        bool,
        typer.Option(
            "--confirm-prod",
            help="Explicit confirmation required when executing --deploy on prod.",
        ),
    ] = False,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output."),
    ] = False,
) -> None:
    """Verify release tags, branch separation, and checks before deployment (never auto-deploys)."""
    root, git_cfg, commands, initialized = _load_git_context(as_json=as_json)
    try:
        result = prepare_deployment(
            root,
            environment=env,
            execute_deploy=deploy,
            confirm_prod=confirm_prod,
            git_config=git_cfg,
            commands=commands,
        )
    except ValueError as exc:
        fail(str(exc), as_json=as_json)

    if as_json:
        emit_json(
            {
                "status": "ok" if result.ok else "error",
                "project_initialized": initialized,
                **result.to_dict(),
            }
        )
        raise typer.Exit(code=result.exit_code)

    _render_deploy_result(result)
    raise typer.Exit(code=result.exit_code)


def _render_status(
    snapshot: GitRepoSnapshot,
    *,
    git_cfg: dict[str, Any],
    initialized: bool,
) -> None:
    enabled_text = (
        "[bold green]enabled[/bold green]"
        if git_cfg.get("enabled")
        else "[yellow]disabled (opt-in: atool config set workflow.git.enabled true)[/yellow]"
    )
    branch_text = (
        "[red]detached HEAD[/red]"
        if snapshot.is_detached_head
        else (snapshot.current_branch or "none")
    )
    tree_text = (
        f"[yellow]dirty[/yellow] ({len(snapshot.staged_files)} staged, "
        f"{len(snapshot.unstaged_files)} unstaged, {len(snapshot.untracked_files)} untracked)"
        if snapshot.is_dirty
        else "[green]clean[/green]"
    )
    mode_color = (
        "green"
        if snapshot.workflow_mode == "remote-connected"
        else ("cyan" if snapshot.workflow_mode == "local-only" else "red")
    )
    remote_summary = (
        ", ".join(f"{name} -> {url}" for name, url in sorted(snapshot.remotes.items()))
        if snapshot.remotes
        else "None (local-only)"
    )

    extra_warn = ""
    if snapshot.is_on_production_branch:
        extra_warn = (
            f"\n[bold yellow]Warning:[/bold yellow] Currently on production branch "
            f"[bold]{snapshot.production_branch}[/bold]."
        )
    if not initialized:
        extra_warn += "\n[dim]Note: Not inside an initialized .agentic/ project; using default Git rules.[/dim]"

    console.print(
        Panel(
            f"• Git Workflow Module: {enabled_text}\n"
            f"• Strategy: [bold]{git_cfg.get('strategy', 'gitflow')}[/bold] "
            f"(prod: [cyan]{snapshot.production_branch}[/cyan], dev: [cyan]{snapshot.development_branch}[/cyan], "
            f"merge mode: [bold]{git_cfg.get('merge_mode', 'local')}[/bold])\n"
            f"• Repository Mode: [{mode_color}]{snapshot.workflow_mode}[/{mode_color}] "
            f"(commits: {'yes' if snapshot.has_commits else 'no / unborn HEAD'})\n"
            f"• Current Branch: [bold]{branch_text}[/bold] | Working Tree: {tree_text}\n"
            f"• Remotes: {remote_summary}"
            f"{extra_warn}",
            title="atool git status",
        )
    )


def _render_preflight(report: GitPreflightReport) -> None:
    if report.ok:
        console.print(
            f"[bold green]Git preflight passed[/bold green] "
            f"(mode: [cyan]{report.snapshot.workflow_mode}[/cyan], "
            f"branch: [bold]{report.snapshot.current_branch or 'detached'}[/bold])."
        )
    else:
        console.print("[bold red]Git preflight failed[/bold red] — resolve guard-rail errors below:")

    if report.findings:
        table = Table(title="Git Preflight Findings")
        table.add_column("Level", style="bold")
        table.add_column("Code", style="cyan")
        table.add_column("Message")
        table.add_column("Actionable Hint", style="dim")
        for f in report.findings:
            color = {"error": "red", "warn": "yellow", "info": "cyan"}.get(f.level, "white")
            table.add_row(f"[{color}]{f.level}[/{color}]", f.code, f.message, f.hint)
        console.print(table)


def _render_branch_result(result: BranchStartResult, *, title: str) -> None:
    if result.ok:
        console.print(
            Panel(
                f"[bold green]{result.message}[/bold green]\n"
                f"• Work Type: [bold]{result.work_type}[/bold]\n"
                f"• Branch: [cyan]{result.branch}[/cyan] (base: [bold]{result.base_branch}[/bold])\n"
                f"• Mode: [bold]{result.workflow_mode}[/bold]",
                title=title,
            )
        )
        return

    console.print(f"[bold red]{result.message}[/bold red]")
    if result.findings:
        table = Table(title="Git Guard-Rail Findings")
        table.add_column("Level", style="bold")
        table.add_column("Code", style="cyan")
        table.add_column("Message")
        table.add_column("Actionable Hint", style="dim")
        for f in result.findings:
            color = {"error": "red", "warn": "yellow", "info": "cyan"}.get(f.level, "white")
            table.add_row(f"[{color}]{f.level}[/{color}]", f.code, f.message, f.hint)
        console.print(table)


def _render_commit_result(result: CommitResult) -> None:
    if result.ok:
        mode_note = " (dry-run)" if result.dry_run else ""
        console.print(
            Panel(
                f"[bold green]{result.message}[/bold green]{mode_note}\n"
                f"• Message: [cyan]{result.commit_message.splitlines()[0]}[/cyan]\n"
                f"• Files: [bold]{len(result.staged_files)}[/bold] | Mode: [bold]{result.workflow_mode}[/bold]",
                title="atool git commit",
            )
        )
        return

    console.print(f"[bold red]{result.message}[/bold red]")
    if result.findings:
        table = Table(title="Git Commit Guard-Rail Findings")
        table.add_column("Level", style="bold")
        table.add_column("Code", style="cyan")
        table.add_column("Message")
        table.add_column("Actionable Hint", style="dim")
        for f in result.findings:
            color = {"error": "red", "warn": "yellow", "info": "cyan"}.get(f.level, "white")
            table.add_row(f"[{color}]{f.level}[/{color}]", f.code, f.message, f.hint)
        console.print(table)
    for chk in result.checks:
        if chk.get("status") == "failed":
            console.print(f"\n[bold red]Failed pre-commit check '{chk['name']}':[/bold red]")
            if chk.get("stdout"):
                console.print(chk["stdout"])
            if chk.get("stderr"):
                console.print(chk["stderr"])


def _render_findings_table(findings: list[Any], title: str) -> None:
    if not findings:
        return
    table = Table(title=title)
    table.add_column("Level", style="bold")
    table.add_column("Code", style="cyan")
    table.add_column("Message")
    table.add_column("Actionable Hint", style="dim")
    for f in findings:
        color = {"error": "red", "warn": "yellow", "info": "cyan"}.get(f.level, "white")
        table.add_row(f"[{color}]{f.level}[/{color}]", f.code, f.message, f.hint)
    console.print(table)


def _render_merge_result(result: MergeResult) -> None:
    if result.ok:
        console.print(
            Panel(
                f"[bold green]{result.message}[/bold green]\n"
                f"• Route: [cyan]{result.source_branch}[/cyan] -> [cyan]{result.target_branch}[/cyan] "
                f"(mode: [bold]{result.merge_mode}[/bold])\n"
                f"• Back-merged: [bold]{result.back_merged_branch or 'No'}[/bold] | "
                f"Pushed: [bold]{'Yes' if result.pushed else 'No'}[/bold]",
                title="atool git merge",
            )
        )
        return
    console.print(f"[bold red]{result.message}[/bold red]")
    if result.conflicting_files:
        console.print(f"Conflicting files: {', '.join(result.conflicting_files)}")
    _render_findings_table(result.findings, "Git Merge Guard-Rail Findings")


def _render_release_result(result: ReleaseResult) -> None:
    if result.ok:
        mode_note = " (dry-run)" if result.dry_run else ""
        console.print(
            Panel(
                f"[bold green]{result.message}[/bold green]{mode_note}\n"
                f"• Version / Tag: [bold]{result.version}[/bold] ([cyan]{result.tag}[/cyan])\n"
                f"• Branch: [cyan]{result.target_branch}[/cyan] | "
                f"Files Synced: [bold]{', '.join(result.synced_files) or 'None'}[/bold] | "
                f"Changelog: [bold]{'Yes' if result.changelog_updated else 'No'}[/bold]",
                title="atool git release",
            )
        )
        return
    console.print(f"[bold red]{result.message}[/bold red]")
    _render_findings_table(result.findings, "Git Release Guard-Rail Findings")


def _render_push_result(result: PushResult) -> None:
    if result.ok:
        console.print(f"[bold green]{result.message}[/bold green]")
        return
    console.print(f"[bold red]{result.message}[/bold red]")
    _render_findings_table(result.findings, "Git Push Guard-Rail Findings")


def _render_deploy_result(result: DeployPrepResult) -> None:
    if result.ok:
        console.print(
            Panel(
                f"[bold green]{result.message}[/bold green]\n"
                f"• Environment: [bold]{result.environment}[/bold] | "
                f"Branch: [cyan]{result.branch}[/cyan] | Tag: [cyan]{result.tag or 'none'}[/cyan]\n"
                f"• Deploy Command Configured: [bold]{'Yes' if result.deploy_command_configured else 'No'}[/bold] | "
                f"Executed: [bold]{'Yes' if result.deployed else 'No'}[/bold]",
                title="atool git deploy-prep",
            )
        )
        return
    console.print(f"[bold red]{result.message}[/bold red]")
    _render_findings_table(result.findings, "Deployment Guard-Rail Findings")
