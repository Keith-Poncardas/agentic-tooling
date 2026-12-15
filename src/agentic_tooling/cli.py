"""Root Typer CLI entrypoint (`atool`) for agentic-tooling."""

from __future__ import annotations

from typing import Annotated

import typer

from agentic_tooling import __version__
from agentic_tooling.commands.brief_cmd import brief_command
from agentic_tooling.commands.check_cmd import approve_command, check_command, status_command
from agentic_tooling.commands.config_cmd import config_app
from agentic_tooling.commands.git_cmd import git_app
from agentic_tooling.commands.init_cmd import init_command
from agentic_tooling.commands.memory_cmd import memory_app
from agentic_tooling.commands.migrate_cmd import migrate_command
from agentic_tooling.commands.roadmap_cmd import roadmap_app
from agentic_tooling.commands.skill_cmd import skill_app
from agentic_tooling.commands.sync_cmd import sync_command, upgrade_command
from agentic_tooling.commands.team_cmd import team_app
from agentic_tooling.commands.verify_cmd import verify_command

app = typer.Typer(
    name="atool",
    help="Universal Spec-Driven Development (SDD) scaffolding, multi-agent sync, and workflow CLI.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(show_version: bool) -> None:
    if show_version:
        typer.echo(f"atool {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show the installed agentic-tooling version and exit.",
        ),
    ] = False,
) -> None:
    """Universal agentic development tooling CLI."""


app.command("init")(init_command)
app.command("migrate")(migrate_command)
app.command("sync")(sync_command)
app.command("upgrade")(upgrade_command)
app.command("status")(status_command)
app.command("brief")(brief_command)
app.command("check")(check_command)
app.command("approve")(approve_command)
app.command("verify")(verify_command)

app.add_typer(config_app, name="config")
app.add_typer(git_app, name="git")
app.add_typer(roadmap_app, name="roadmap")
app.add_typer(team_app, name="team")
app.add_typer(memory_app, name="memory")
app.add_typer(skill_app, name="skill")


if __name__ == "__main__":
    app()
