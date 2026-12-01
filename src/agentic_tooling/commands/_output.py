"""Shared Rich console, JSON serialization, and exit helpers for CLI commands."""

from __future__ import annotations

import json
import sys
from typing import Any

import typer
from rich.console import Console

from agentic_tooling import EXIT_ERROR

console = Console()
err_console = Console(stderr=True)


def emit_json(payload: Any) -> None:
    """Write deterministic UTF-8 JSON to stdout."""
    typer.echo(json.dumps(payload, indent=2, ensure_ascii=False))


def fail(message: str, as_json: bool = False, code: int = EXIT_ERROR) -> None:
    """Emit an error message (Rich or JSON) and exit with `code`."""
    if as_json:
        emit_json({"status": "error", "error": message, "exit_code": code})
    else:
        err_console.print(f"[bold red]Error:[/bold red] {message}")
    raise typer.Exit(code=code)


def is_interactive_tty() -> bool:
    """Return True when stdin and stdout are attached to an interactive terminal."""
    return sys.stdin.isatty() and sys.stdout.isatty()
