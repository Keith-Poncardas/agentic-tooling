"""Optional Git helpers — every atool workflow works cleanly with or without Git."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GitResult:
    ok: bool
    message: str
    skipped: bool = False


def is_git_available() -> bool:
    """Return True when the `git` executable is available on PATH."""
    return shutil.which("git") is not None


def is_git_repo(root: Path) -> bool:
    """Return True when `root` is inside a Git working tree."""
    if not is_git_available():
        return False
    proc = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def init_git_repo(root: Path) -> GitResult:
    """Initialize a Git repository in `root` if not already initialized."""
    if not is_git_available():
        return GitResult(
            ok=False, message="Git executable not found on PATH; skipped.", skipped=True
        )
    if is_git_repo(root):
        return GitResult(ok=True, message="Existing Git repository detected.", skipped=True)

    proc = subprocess.run(
        ["git", "init"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or "git init failed"
        return GitResult(ok=False, message=err)
    return GitResult(ok=True, message="Initialized Git repository.")


def ensure_spec_branch(root: Path, branch_name: str) -> GitResult:
    """Create or switch to `branch_name` for an active specification."""
    if not is_git_available():
        return GitResult(
            ok=False,
            message="Git executable not found; skipping branch creation.",
            skipped=True,
        )
    if not is_git_repo(root):
        return GitResult(
            ok=False,
            message="Not a Git repository; skipping branch creation.",
            skipped=True,
        )

    exists = subprocess.run(
        ["git", "rev-parse", "--verify", branch_name],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    cmd = (
        ["git", "checkout", branch_name]
        if exists.returncode == 0
        else ["git", "checkout", "-b", branch_name]
    )
    proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f"Failed to checkout {branch_name}"
        return GitResult(ok=False, message=err)
    action = (
        "Switched to existing branch"
        if exists.returncode == 0
        else "Created and switched to branch"
    )
    return GitResult(ok=True, message=f"{action} '{branch_name}'.")
