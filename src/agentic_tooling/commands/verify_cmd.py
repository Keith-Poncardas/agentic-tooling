"""`atool verify` command — runs configured test/lint/typecheck/build checks for Phase 6d."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.table import Table

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.commands._output import console, emit_json, fail
from agentic_tooling.config import ConfigError, load_config
from agentic_tooling.paths import ProjectNotInitializedError, get_project_paths

CHECK_ORDER: tuple[str, ...] = ("test", "lint", "typecheck", "build")


def run_configured_checks(
    root: Path,
    commands: dict[str, Any],
    check_names: tuple[str, ...] = CHECK_ORDER,
) -> tuple[bool, list[dict[str, Any]]]:
    """Execute configured check commands from `.agentic/config.yaml` and return `(all_passed, results)`."""
    results: list[dict[str, Any]] = []
    all_passed = True

    for name in check_names:
        cmd = str(commands.get(name, "") or "").strip()
        if not cmd:
            results.append(
                {
                    "name": name,
                    "command": "",
                    "status": "skipped",
                    "exit_code": 0,
                    "duration_seconds": 0.0,
                    "stdout": "",
                    "stderr": "",
                }
            )
            continue

        started = time.monotonic()
        proc = subprocess.run(
            cmd,
            cwd=str(root),
            shell=True,
            capture_output=True,
            text=True,
            check=False,
        )
        duration = round(time.monotonic() - started, 3)
        passed = proc.returncode == 0
        if not passed:
            all_passed = False

        results.append(
            {
                "name": name,
                "command": cmd,
                "status": "passed" if passed else "failed",
                "exit_code": proc.returncode,
                "duration_seconds": duration,
                "stdout": proc.stdout.strip(),
                "stderr": proc.stderr.strip(),
            }
        )

    return all_passed, results


def verify_command(
    spec_id: Annotated[
        str | None,
        typer.Argument(help="Optional specification ID being verified (for reporting context)."),
    ] = None,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Emit structured JSON output for verification.md."),
    ] = False,
) -> None:
    """Execute all configured commands (`test`, `lint`, `typecheck`, `build`) from `.agentic/config.yaml`."""
    try:
        paths = get_project_paths()
        config = load_config(paths.config_file)
    except (ProjectNotInitializedError, ConfigError) as exc:
        fail(str(exc), as_json=as_json)

    commands = config.get("commands", {})
    all_passed, results = run_configured_checks(paths.root, commands, check_names=CHECK_ORDER)

    payload = {
        "spec_id": spec_id,
        "status": "passed" if all_passed else "failed",
        "exit_code": EXIT_OK if all_passed else EXIT_ERROR,
        "checks": results,
    }
    if as_json:
        emit_json(payload)
        raise typer.Exit(code=payload["exit_code"])

    title = f"atool verify ({spec_id})" if spec_id else "atool verify"
    table = Table(title=title)
    table.add_column("Check", style="bold")
    table.add_column("Command")
    table.add_column("Status")
    table.add_column("Duration")
    for r in results:
        color = {"passed": "green", "failed": "red", "skipped": "dim"}[r["status"]]
        table.add_row(
            r["name"],
            r["command"] or "(not configured)",
            f"[{color}]{r['status'].upper()}[/{color}]",
            f"{r['duration_seconds']}s" if r["status"] != "skipped" else "-",
        )
    console.print(table)

    for r in results:
        if r["status"] == "failed":
            console.print(
                f"\n[bold red]Failed check '{r['name']}' (exit {r['exit_code']}):[/bold red]"
            )
            if r["stdout"]:
                console.print(r["stdout"])
            if r["stderr"]:
                console.print(r["stderr"])

    raise typer.Exit(code=payload["exit_code"])
