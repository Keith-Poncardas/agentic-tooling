"""Optional Git helpers and deterministic repository guard rails.

Every core `atool` workflow works cleanly with or without Git. When the optional Git workflow
module is used, these helpers inspect repository state and enforce safety guard rails before
any Git mutation or remote operation runs.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agentic_tooling import EXIT_ERROR, EXIT_OK

SUPPORTED_WORK_TYPES: tuple[str, ...] = ("feature", "fix", "refactor", "hotfix")
_ALL_INTERNAL_WORK_TYPES: tuple[str, ...] = (*SUPPORTED_WORK_TYPES, "spec")
CONVENTIONAL_COMMIT_TYPES: tuple[str, ...] = (
    "feat",
    "fix",
    "refactor",
    "docs",
    "test",
    "chore",
    "perf",
    "build",
    "ci",
    "style",
    "revert",
)
PRE_COMMIT_CHECK_NAMES: tuple[str, ...] = ("lint", "typecheck")

_CONVENTIONAL_HEADER_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-zA-Z0-9._/-]+)\))?(?P<breaking>!)?:\s+(?P<desc>.+)$"
)
_BREAKING_FOOTER_RE = re.compile(r"^BREAKING[ -]CHANGE:\s+.+", re.MULTILINE)


@dataclass(frozen=True)
class GitResult:
    ok: bool
    message: str
    skipped: bool = False


@dataclass(frozen=True)
class GitGuardFinding:
    level: str  # "error" | "warn" | "info"
    code: str
    message: str
    hint: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "level": self.level,
            "code": self.code,
            "message": self.message,
            "hint": self.hint,
        }


@dataclass(frozen=True)
class GitRepoSnapshot:
    git_available: bool
    is_repo: bool
    repo_root: str | None = None
    has_commits: bool = False
    current_branch: str | None = None
    is_detached_head: bool = False
    is_dirty: bool = False
    staged_files: list[str] = field(default_factory=list)
    unstaged_files: list[str] = field(default_factory=list)
    untracked_files: list[str] = field(default_factory=list)
    remotes: dict[str, str] = field(default_factory=dict)
    expected_remote: str = "origin"
    expected_remote_configured: bool = False
    workflow_mode: str = "no-git"  # "no-git" | "local-only" | "remote-connected"
    local_branches: list[str] = field(default_factory=list)
    production_branch: str = "main"
    development_branch: str = "develop"
    is_on_production_branch: bool = False
    is_on_development_branch: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "git_available": self.git_available,
            "is_repo": self.is_repo,
            "repo_root": self.repo_root,
            "has_commits": self.has_commits,
            "current_branch": self.current_branch,
            "is_detached_head": self.is_detached_head,
            "is_dirty": self.is_dirty,
            "staged_files": list(self.staged_files),
            "unstaged_files": list(self.unstaged_files),
            "untracked_files": list(self.untracked_files),
            "remotes": dict(self.remotes),
            "expected_remote": self.expected_remote,
            "expected_remote_configured": self.expected_remote_configured,
            "workflow_mode": self.workflow_mode,
            "local_branches": list(self.local_branches),
            "production_branch": self.production_branch,
            "development_branch": self.development_branch,
            "is_on_production_branch": self.is_on_production_branch,
            "is_on_development_branch": self.is_on_development_branch,
        }


@dataclass(frozen=True)
class GitPreflightReport:
    ok: bool
    snapshot: GitRepoSnapshot
    findings: list[GitGuardFinding] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return EXIT_OK if self.ok else EXIT_ERROR

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "exit_code": self.exit_code,
            "workflow_mode": self.snapshot.workflow_mode,
            "findings": [f.to_dict() for f in self.findings],
            "snapshot": self.snapshot.to_dict(),
        }


@dataclass(frozen=True)
class BranchStartResult:
    ok: bool
    work_type: str
    branch: str
    base_branch: str
    created: bool = False
    switched: bool = False
    bootstrapped_base_branch: bool = False
    workflow_mode: str = "no-git"
    message: str = ""
    findings: list[GitGuardFinding] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return EXIT_OK if self.ok else EXIT_ERROR

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "exit_code": self.exit_code,
            "work_type": self.work_type,
            "branch": self.branch,
            "base_branch": self.base_branch,
            "created": self.created,
            "switched": self.switched,
            "bootstrapped_base_branch": self.bootstrapped_base_branch,
            "workflow_mode": self.workflow_mode,
            "message": self.message,
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True)
class ParsedConventionalCommit:
    commit_type: str
    scope: str | None
    breaking: bool
    description: str
    body: str = ""
    raw_message: str = ""

    @property
    def header(self) -> str:
        scope_part = f"({self.scope})" if self.scope else ""
        bang = "!" if self.breaking and "BREAKING CHANGE:" not in self.body else ""
        return f"{self.commit_type}{scope_part}{bang}: {self.description}"


@dataclass(frozen=True)
class CommitResult:
    ok: bool
    message: str
    commit_sha: str | None = None
    commit_message: str = ""
    commit_type: str | None = None
    scope: str | None = None
    breaking: bool = False
    staged_files: list[str] = field(default_factory=list)
    checks: list[dict[str, Any]] = field(default_factory=list)
    dry_run: bool = False
    workflow_mode: str = "no-git"
    findings: list[GitGuardFinding] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return EXIT_OK if self.ok else EXIT_ERROR

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "exit_code": self.exit_code,
            "message": self.message,
            "commit_sha": self.commit_sha,
            "commit_message": self.commit_message,
            "commit_type": self.commit_type,
            "scope": self.scope,
            "breaking": self.breaking,
            "staged_files": list(self.staged_files),
            "checks": list(self.checks),
            "dry_run": self.dry_run,
            "workflow_mode": self.workflow_mode,
            "findings": [f.to_dict() for f in self.findings],
        }


def _run_git(root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )


def is_git_available() -> bool:
    """Return True when the `git` executable is available on PATH."""
    return shutil.which("git") is not None


def is_git_repo(root: Path) -> bool:
    """Return True when `root` is inside a Git working tree."""
    if not is_git_available():
        return False
    proc = _run_git(root, ["rev-parse", "--is-inside-work-tree"])
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def init_git_repo(root: Path) -> GitResult:
    """Initialize a Git repository in `root` if not already initialized."""
    if not is_git_available():
        return GitResult(
            ok=False, message="Git executable not found on PATH; skipped.", skipped=True
        )
    if is_git_repo(root):
        return GitResult(ok=True, message="Existing Git repository detected.", skipped=True)

    proc = _run_git(root, ["init"])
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

    exists = _run_git(root, ["rev-parse", "--verify", branch_name])
    cmd = (
        ["checkout", branch_name]
        if exists.returncode == 0
        else ["checkout", "-b", branch_name]
    )
    proc = _run_git(root, cmd)
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f"Failed to checkout {branch_name}"
        return GitResult(ok=False, message=err)
    action = (
        "Switched to existing branch"
        if exists.returncode == 0
        else "Created and switched to branch"
    )
    return GitResult(ok=True, message=f"{action} '{branch_name}'.")


def inspect_git_repo(
    root: Path,
    git_config: dict[str, Any] | None = None,
) -> GitRepoSnapshot:
    """Deterministically inspect Git repository state, remotes, branches, and working tree."""
    cfg = git_config or {}
    expected_remote = str(cfg.get("remote", "origin") or "origin").strip() or "origin"
    prod_branch = str(cfg.get("production_branch", "main") or "main").strip() or "main"
    dev_branch = str(cfg.get("development_branch", "develop") or "develop").strip() or "develop"

    if not is_git_available():
        return GitRepoSnapshot(
            git_available=False,
            is_repo=False,
            expected_remote=expected_remote,
            production_branch=prod_branch,
            development_branch=dev_branch,
            workflow_mode="no-git",
        )

    resolved = root.resolve()
    if not is_git_repo(resolved):
        return GitRepoSnapshot(
            git_available=True,
            is_repo=False,
            expected_remote=expected_remote,
            production_branch=prod_branch,
            development_branch=dev_branch,
            workflow_mode="no-git",
        )

    top_proc = _run_git(resolved, ["rev-parse", "--show-toplevel"])
    repo_root = (
        Path(top_proc.stdout.strip()).resolve().as_posix()
        if top_proc.returncode == 0 and top_proc.stdout.strip()
        else resolved.as_posix()
    )

    head_proc = _run_git(resolved, ["rev-parse", "--verify", "HEAD"])
    has_commits = head_proc.returncode == 0

    sym_proc = _run_git(resolved, ["symbolic-ref", "--short", "HEAD"])
    if sym_proc.returncode == 0 and sym_proc.stdout.strip():
        current_branch: str | None = sym_proc.stdout.strip()
        is_detached = False
    else:
        current_branch = None
        is_detached = has_commits

    staged_files, unstaged_files, untracked_files = _parse_porcelain_status(resolved)
    is_dirty = bool(staged_files or unstaged_files or untracked_files)

    remotes = _parse_remotes(resolved)
    expected_remote_configured = expected_remote in remotes
    workflow_mode = "remote-connected" if remotes else "local-only"

    branches_proc = _run_git(resolved, ["for-each-ref", "--format=%(refname:short)", "refs/heads"])
    local_branches = (
        [line.strip() for line in branches_proc.stdout.splitlines() if line.strip()]
        if branches_proc.returncode == 0
        else []
    )

    return GitRepoSnapshot(
        git_available=True,
        is_repo=True,
        repo_root=repo_root,
        has_commits=has_commits,
        current_branch=current_branch,
        is_detached_head=is_detached,
        is_dirty=is_dirty,
        staged_files=staged_files,
        unstaged_files=unstaged_files,
        untracked_files=untracked_files,
        remotes=remotes,
        expected_remote=expected_remote,
        expected_remote_configured=expected_remote_configured,
        workflow_mode=workflow_mode,
        local_branches=local_branches,
        production_branch=prod_branch,
        development_branch=dev_branch,
        is_on_production_branch=current_branch == prod_branch,
        is_on_development_branch=current_branch == dev_branch,
    )


def evaluate_git_preflight(
    snapshot: GitRepoSnapshot,
    *,
    require_repo: bool = True,
    require_commits: bool = False,
    require_clean: bool = False,
    require_remote: bool = False,
    remote_name: str | None = None,
    forbid_production_branch: bool = False,
    forbid_detached_head: bool = False,
) -> GitPreflightReport:
    """Evaluate repository guard rails before executing a Git workflow operation."""
    findings: list[GitGuardFinding] = []
    target_remote = (remote_name or snapshot.expected_remote or "origin").strip()

    if not snapshot.git_available:
        findings.append(
            GitGuardFinding(
                level="error",
                code="git_missing",
                message="Git executable was not found on PATH.",
                hint="Install Git and ensure 'git' is available on your PATH.",
            )
        )
        return GitPreflightReport(ok=False, snapshot=snapshot, findings=findings)

    if require_repo and not snapshot.is_repo:
        findings.append(
            GitGuardFinding(
                level="error",
                code="not_a_git_repo",
                message="Current directory is not inside a Git repository.",
                hint="Initialize a repository first with 'git init' before running Git workflow commands.",
            )
        )
        return GitPreflightReport(ok=False, snapshot=snapshot, findings=findings)

    if snapshot.is_repo:
        if require_commits and not snapshot.has_commits:
            findings.append(
                GitGuardFinding(
                    level="error",
                    code="no_commits",
                    message="Git repository has no commit history yet (unborn HEAD).",
                    hint='Create an initial commit first (e.g., git add . && git commit -m "chore: initial commit").',
                )
            )

        if forbid_detached_head and snapshot.is_detached_head:
            findings.append(
                GitGuardFinding(
                    level="error",
                    code="detached_head",
                    message="Repository is currently in a detached HEAD state.",
                    hint="Switch to or create a named branch (e.g., 'git checkout -b <branch>') before continuing.",
                )
            )

        if require_clean and snapshot.is_dirty:
            summary = (
                f"{len(snapshot.staged_files)} staged, "
                f"{len(snapshot.unstaged_files)} unstaged, "
                f"{len(snapshot.untracked_files)} untracked"
            )
            findings.append(
                GitGuardFinding(
                    level="error",
                    code="dirty_working_tree",
                    message=f"Working tree has uncommitted changes ({summary}).",
                    hint="Commit, stash, or discard uncommitted changes before switching branches or merging.",
                )
            )

        if forbid_production_branch and snapshot.is_on_production_branch:
            findings.append(
                GitGuardFinding(
                    level="error",
                    code="on_production_branch",
                    message=(
                        f"Direct work on production branch '{snapshot.production_branch}' is blocked."
                    ),
                    hint=(
                        f"Switch to '{snapshot.development_branch}' or start a dedicated "
                        "feature/fix/refactor/hotfix branch first."
                    ),
                )
            )

        if require_remote:
            if target_remote not in snapshot.remotes:
                available = (
                    f" Configured remotes: {', '.join(sorted(snapshot.remotes))}."
                    if snapshot.remotes
                    else " No remotes are configured (local-only repository)."
                )
                findings.append(
                    GitGuardFinding(
                        level="error",
                        code="missing_remote",
                        message=f"Expected Git remote '{target_remote}' is not configured.{available}",
                        hint=(
                            f"Run 'git remote add {target_remote} <repo-url>' to connect a remote, "
                            "or omit remote push operations to work in local-only mode."
                        ),
                    )
                )
        elif snapshot.workflow_mode == "local-only":
            findings.append(
                GitGuardFinding(
                    level="info",
                    code="local_only_mode",
                    message="Repository is running in local-only mode (no remote configured).",
                    hint="Local branching and committing are fully supported without a remote.",
                )
            )

    has_errors = any(f.level == "error" for f in findings)
    return GitPreflightReport(ok=not has_errors, snapshot=snapshot, findings=findings)


def _parse_porcelain_status(root: Path) -> tuple[list[str], list[str], list[str]]:
    proc = _run_git(root, ["status", "--porcelain=v1"])
    staged: list[str] = []
    unstaged: list[str] = []
    untracked: list[str] = []
    if proc.returncode != 0:
        return staged, unstaged, untracked

    for line in proc.stdout.splitlines():
        if len(line) < 3:
            continue
        x_code = line[0]
        y_code = line[1]
        rel_path = line[3:].strip()
        if x_code == "?" and y_code == "?":
            untracked.append(rel_path)
            continue
        if x_code not in {" ", "?"}:
            staged.append(rel_path)
        if y_code not in {" ", "?"}:
            unstaged.append(rel_path)
    return staged, unstaged, untracked


def _parse_remotes(root: Path) -> dict[str, str]:
    proc = _run_git(root, ["remote", "-v"])
    remotes: dict[str, str] = {}
    if proc.returncode != 0:
        return remotes
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] not in remotes:
            remotes[parts[0]] = parts[1]
    return remotes


def _slugify_branch_segment(raw: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", raw.strip().lower()).strip("-")


def resolve_branch_plan(
    work_type: str,
    name: str,
    git_config: dict[str, Any] | None = None,
    base_override: str | None = None,
) -> tuple[str, str, str]:
    """Compute `(normalized_work_type, target_branch_name, base_branch)` from config & strategy."""
    cfg = git_config or {}
    norm_type = work_type.strip().lower()
    if norm_type not in _ALL_INTERNAL_WORK_TYPES:
        raise ValueError(
            f"Unsupported work type '{work_type}'. Choose from: {', '.join(SUPPORTED_WORK_TYPES)}"
        )

    prefix_map = {
        "feature": str(cfg.get("feature_branch_prefix", "feature/") or "feature/").strip(),
        "fix": str(cfg.get("fix_branch_prefix", "fix/") or "fix/").strip(),
        "refactor": str(cfg.get("refactor_branch_prefix", "refactor/") or "refactor/").strip(),
        "hotfix": str(cfg.get("hotfix_branch_prefix", "hotfix/") or "hotfix/").strip(),
        "spec": str(cfg.get("branch_prefix", "spec/") or "spec/").strip(),
    }
    prefix = prefix_map[norm_type]
    if prefix and not prefix.endswith("/"):
        prefix = f"{prefix}/"

    raw_name = name.strip()
    if prefix and raw_name.lower().startswith(prefix.lower()):
        raw_name = raw_name[len(prefix) :]
    slug = _slugify_branch_segment(raw_name)
    if not slug:
        raise ValueError("Branch name must contain at least one alphanumeric character.")

    prod = str(cfg.get("production_branch", "main") or "main").strip() or "main"
    dev = str(cfg.get("development_branch", "develop") or "develop").strip() or "develop"
    strategy = str(cfg.get("strategy", "gitflow") or "gitflow").strip().lower()

    target_branch = f"{prefix}{slug}"
    if target_branch in {prod, dev}:
        raise ValueError(
            f"Target branch '{target_branch}' collides with protected branch '{prod}' or '{dev}'."
        )

    if base_override and base_override.strip():
        base_branch = base_override.strip()
    elif norm_type == "hotfix" or strategy == "github-flow":
        base_branch = prod
    else:
        base_branch = dev

    return norm_type, target_branch, base_branch


def ensure_integration_branch(
    root: Path,
    git_config: dict[str, Any] | None = None,
) -> BranchStartResult:
    """Ensure the `development_branch` exists off `production_branch` in `gitflow` mode."""
    cfg = git_config or {}
    strategy = str(cfg.get("strategy", "gitflow") or "gitflow").strip().lower()
    prod = str(cfg.get("production_branch", "main") or "main").strip() or "main"
    dev = str(cfg.get("development_branch", "develop") or "develop").strip() or "develop"

    snapshot = inspect_git_repo(root, git_config=cfg)
    preflight = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=True,
        require_clean=True,
    )
    if not preflight.ok:
        return BranchStartResult(
            ok=False,
            work_type="integration",
            branch=dev,
            base_branch=prod,
            workflow_mode=snapshot.workflow_mode,
            message="Git preflight guard rails blocked branch initialization.",
            findings=preflight.findings,
        )

    if strategy == "github-flow":
        return BranchStartResult(
            ok=True,
            work_type="integration",
            branch=prod,
            base_branch=prod,
            created=False,
            switched=False,
            workflow_mode=snapshot.workflow_mode,
            message=f"Strategy is 'github-flow'; using '{prod}' directly without a separate integration branch.",
            findings=preflight.findings,
        )

    if dev in snapshot.local_branches:
        return BranchStartResult(
            ok=True,
            work_type="integration",
            branch=dev,
            base_branch=prod,
            created=False,
            switched=False,
            workflow_mode=snapshot.workflow_mode,
            message=f"Development branch '{dev}' already exists.",
            findings=preflight.findings,
        )

    if prod not in snapshot.local_branches:
        finding = GitGuardFinding(
            level="error",
            code="missing_base_branch",
            message=f"Production branch '{prod}' does not exist locally.",
            hint=f"Ensure '{prod}' exists (or update workflow.git.production_branch) before initializing '{dev}'.",
        )
        return BranchStartResult(
            ok=False,
            work_type="integration",
            branch=dev,
            base_branch=prod,
            workflow_mode=snapshot.workflow_mode,
            message=finding.message,
            findings=[*preflight.findings, finding],
        )

    proc = _run_git(root, ["branch", dev, prod])
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f"Failed to create '{dev}' from '{prod}'."
        return BranchStartResult(
            ok=False,
            work_type="integration",
            branch=dev,
            base_branch=prod,
            workflow_mode=snapshot.workflow_mode,
            message=err,
            findings=[
                *preflight.findings,
                GitGuardFinding(level="error", code="git_branch_error", message=err),
            ],
        )

    return BranchStartResult(
        ok=True,
        work_type="integration",
        branch=dev,
        base_branch=prod,
        created=True,
        switched=False,
        bootstrapped_base_branch=True,
        workflow_mode=snapshot.workflow_mode,
        message=f"Created development branch '{dev}' from '{prod}'.",
        findings=preflight.findings,
    )


def start_work_branch(
    root: Path,
    work_type: str,
    name: str,
    git_config: dict[str, Any] | None = None,
    base_override: str | None = None,
) -> BranchStartResult:
    """Create or safely switch to a work branch after enforcing repository guard rails."""
    cfg = git_config or {}
    norm_type, target_branch, base_branch = resolve_branch_plan(
        work_type=work_type,
        name=name,
        git_config=cfg,
        base_override=base_override,
    )
    strategy = str(cfg.get("strategy", "gitflow") or "gitflow").strip().lower()
    prod = str(cfg.get("production_branch", "main") or "main").strip() or "main"
    dev = str(cfg.get("development_branch", "develop") or "develop").strip() or "develop"

    snapshot = inspect_git_repo(root, git_config=cfg)
    preflight = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=True,
        require_clean=True,
    )
    if not preflight.ok:
        return BranchStartResult(
            ok=False,
            work_type=norm_type,
            branch=target_branch,
            base_branch=base_branch,
            workflow_mode=snapshot.workflow_mode,
            message="Git preflight guard rails blocked branch creation/switching.",
            findings=preflight.findings,
        )

    # Switch cleanly if target branch already exists
    if target_branch in snapshot.local_branches:
        if snapshot.current_branch == target_branch:
            return BranchStartResult(
                ok=True,
                work_type=norm_type,
                branch=target_branch,
                base_branch=base_branch,
                created=False,
                switched=False,
                workflow_mode=snapshot.workflow_mode,
                message=f"Already on branch '{target_branch}'.",
                findings=preflight.findings,
            )
        proc = _run_git(root, ["checkout", target_branch])
        if proc.returncode != 0:
            err = proc.stderr.strip() or proc.stdout.strip() or f"Failed to checkout '{target_branch}'."
            return BranchStartResult(
                ok=False,
                work_type=norm_type,
                branch=target_branch,
                base_branch=base_branch,
                workflow_mode=snapshot.workflow_mode,
                message=err,
                findings=[
                    *preflight.findings,
                    GitGuardFinding(level="error", code="git_checkout_error", message=err),
                ],
            )
        return BranchStartResult(
            ok=True,
            work_type=norm_type,
            branch=target_branch,
            base_branch=base_branch,
            created=False,
            switched=True,
            workflow_mode=snapshot.workflow_mode,
            message=f"Switched to existing branch '{target_branch}'.",
            findings=preflight.findings,
        )

    bootstrapped = False
    if base_branch not in snapshot.local_branches:
        if strategy == "gitflow" and base_branch == dev and not base_override:
            if prod not in snapshot.local_branches:
                finding = GitGuardFinding(
                    level="error",
                    code="missing_base_branch",
                    message=(
                        f"Neither development branch '{dev}' nor production branch '{prod}' "
                        "exists locally."
                    ),
                    hint=(
                        f"Create '{prod}' or update workflow.git.production_branch in .agentic/config.yaml."
                    ),
                )
                return BranchStartResult(
                    ok=False,
                    work_type=norm_type,
                    branch=target_branch,
                    base_branch=base_branch,
                    workflow_mode=snapshot.workflow_mode,
                    message=finding.message,
                    findings=[*preflight.findings, finding],
                )
            boot_proc = _run_git(root, ["branch", dev, prod])
            if boot_proc.returncode != 0:
                err = (
                    boot_proc.stderr.strip()
                    or boot_proc.stdout.strip()
                    or f"Failed to bootstrap '{dev}' from '{prod}'."
                )
                return BranchStartResult(
                    ok=False,
                    work_type=norm_type,
                    branch=target_branch,
                    base_branch=base_branch,
                    workflow_mode=snapshot.workflow_mode,
                    message=err,
                    findings=[
                        *preflight.findings,
                        GitGuardFinding(level="error", code="git_branch_error", message=err),
                    ],
                )
            bootstrapped = True
        else:
            finding = GitGuardFinding(
                level="error",
                code="missing_base_branch",
                message=f"Base branch '{base_branch}' does not exist locally.",
                hint=f"Create '{base_branch}' first or pass --base <existing-branch>.",
            )
            return BranchStartResult(
                ok=False,
                work_type=norm_type,
                branch=target_branch,
                base_branch=base_branch,
                workflow_mode=snapshot.workflow_mode,
                message=finding.message,
                findings=[*preflight.findings, finding],
            )

    proc = _run_git(root, ["checkout", "-b", target_branch, base_branch])
    if proc.returncode != 0:
        err = (
            proc.stderr.strip()
            or proc.stdout.strip()
            or f"Failed to create branch '{target_branch}' from '{base_branch}'."
        )
        return BranchStartResult(
            ok=False,
            work_type=norm_type,
            branch=target_branch,
            base_branch=base_branch,
            bootstrapped_base_branch=bootstrapped,
            workflow_mode=snapshot.workflow_mode,
            message=err,
            findings=[
                *preflight.findings,
                GitGuardFinding(level="error", code="git_checkout_error", message=err),
            ],
        )

    boot_note = f" (bootstrapped '{dev}' from '{prod}')" if bootstrapped else ""
    return BranchStartResult(
        ok=True,
        work_type=norm_type,
        branch=target_branch,
        base_branch=base_branch,
        created=True,
        switched=True,
        bootstrapped_base_branch=bootstrapped,
        workflow_mode=snapshot.workflow_mode,
        message=f"Created and switched to '{target_branch}' from '{base_branch}'{boot_note}.",
        findings=preflight.findings,
    )


def parse_conventional_commit(message: str) -> ParsedConventionalCommit:
    """Parse and validate a Conventional Commits v1.0.0 message."""
    clean = message.replace("\r\n", "\n").strip()
    if not clean:
        raise ValueError(
            "Commit message must not be empty. Expected '<type>[(scope)][!]: <description>'."
        )

    lines = clean.split("\n")
    header = lines[0].strip()
    match = _CONVENTIONAL_HEADER_RE.match(header)
    if not match:
        raise ValueError(
            f"Invalid Conventional Commit header '{header}'. "
            "Expected '<type>[(scope)][!]: <description>' "
            "(e.g., 'feat(auth): add OAuth login' or 'fix: handle empty payload')."
        )

    commit_type = match.group("type")
    if commit_type not in CONVENTIONAL_COMMIT_TYPES:
        raise ValueError(
            f"Unsupported Conventional Commit type '{commit_type}'. "
            f"Allowed types: {', '.join(CONVENTIONAL_COMMIT_TYPES)}"
        )

    scope = match.group("scope")
    desc = match.group("desc").strip()
    if not desc:
        raise ValueError("Conventional Commit description must not be empty.")

    body = "\n".join(lines[1:]).strip()
    breaking = bool(match.group("breaking")) or bool(_BREAKING_FOOTER_RE.search(body))
    return ParsedConventionalCommit(
        commit_type=commit_type,
        scope=scope,
        breaking=breaking,
        description=desc,
        body=body,
        raw_message=clean,
    )


def format_conventional_commit(
    commit_type: str,
    description: str,
    *,
    scope: str | None = None,
    breaking: bool = False,
    body: str | None = None,
    breaking_note: str | None = None,
) -> str:
    """Format and validate a Conventional Commit message from structured fields."""
    norm_type = commit_type.strip().lower()
    if norm_type not in CONVENTIONAL_COMMIT_TYPES:
        raise ValueError(
            f"Unsupported Conventional Commit type '{commit_type}'. "
            f"Allowed types: {', '.join(CONVENTIONAL_COMMIT_TYPES)}"
        )
    clean_desc = description.strip()
    if not clean_desc:
        raise ValueError("Commit description must not be empty.")

    clean_scope = (scope or "").strip()
    scope_part = f"({clean_scope})" if clean_scope else ""
    bang = "!" if (breaking or (breaking_note and breaking_note.strip())) else ""
    header = f"{norm_type}{scope_part}{bang}: {clean_desc}"

    parts = [header]
    clean_body = (body or "").strip()
    if clean_body:
        parts.append(clean_body)
    clean_breaking = (breaking_note or "").strip()
    if clean_breaking:
        parts.append(f"BREAKING CHANGE: {clean_breaking}")

    full_message = "\n\n".join(parts)
    parse_conventional_commit(full_message)
    return full_message


def suggest_conventional_commit(
    staged_files: list[str],
    branch_name: str | None = None,
) -> tuple[str, str | None, str]:
    """Deterministic zero-LLM heuristic suggesting `(commit_type, scope, description)`."""
    if not staged_files:
        return "chore", None, "update repository files"

    normalized = [p.replace("\\", "/").strip() for p in staged_files if p.strip()]
    branch = (branch_name or "").strip().lower()

    def _is_test(path: str) -> bool:
        lower = path.lower()
        name = Path(lower).name
        return (
            "/tests/" in f"/{lower}"
            or "/test/" in f"/{lower}"
            or name.startswith("test_")
            or ".test." in name
            or ".spec." in name
        )

    def _is_doc(path: str) -> bool:
        lower = path.lower()
        return lower.endswith((".md", ".rst", ".txt")) or lower.startswith("docs/")

    if all(_is_test(p) for p in normalized):
        commit_type = "test"
    elif all(_is_doc(p) for p in normalized):
        commit_type = "docs"
    elif branch.startswith(("fix/", "hotfix/")):
        commit_type = "fix"
    elif branch.startswith("refactor/"):
        commit_type = "refactor"
    elif branch.startswith(("feature/", "feat/")):
        commit_type = "feat"
    else:
        commit_type = "chore"

    # Derive concise scope from common top directory or module stem
    scope: str | None = None
    first_parts = [Path(p).parts[0] for p in normalized if len(Path(p).parts) > 1]
    if first_parts and len(set(first_parts)) == 1:
        candidate = first_parts[0]
        if candidate in {"src", "lib", "app"} and len(Path(normalized[0]).parts) > 2:
            candidate = Path(normalized[0]).parts[1]
        cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", candidate).strip("-")
        if cleaned and not cleaned.startswith("."):
            scope = cleaned

    if len(normalized) == 1:
        desc = f"update {Path(normalized[0]).name}"
    elif len(normalized) <= 3:
        names = ", ".join(Path(p).name for p in normalized)
        desc = f"update {names}"
    else:
        desc = f"update {len(normalized)} files"

    return commit_type, scope, desc


def create_conventional_commit(
    root: Path,
    *,
    message: str | None = None,
    commit_type: str | None = None,
    scope: str | None = None,
    description: str | None = None,
    body: str | None = None,
    breaking: bool = False,
    breaking_note: str | None = None,
    auto: bool = False,
    stage_all: bool = False,
    no_verify: bool = False,
    allow_prod: bool = False,
    dry_run: bool = False,
    git_config: dict[str, Any] | None = None,
    commands: dict[str, Any] | None = None,
) -> CommitResult:
    """Validate guard rails, Conventional Commit format, and lightweight checks, then commit locally."""
    from agentic_tooling.commands.verify_cmd import run_configured_checks

    cfg = git_config or {}
    snapshot = inspect_git_repo(root, git_config=cfg)
    preflight = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=False,
        require_clean=False,
        forbid_production_branch=not allow_prod,
        forbid_detached_head=True,
    )
    if not preflight.ok:
        return CommitResult(
            ok=False,
            message="Git preflight guard rails blocked commit.",
            workflow_mode=snapshot.workflow_mode,
            dry_run=dry_run,
            findings=preflight.findings,
        )

    if no_verify and snapshot.is_on_production_branch:
        finding = GitGuardFinding(
            level="error",
            code="no_verify_blocked_on_prod",
            message=f"--no-verify is not permitted on production branch '{snapshot.production_branch}'.",
            hint="Run configured checks before committing or switch to a non-production branch.",
        )
        return CommitResult(
            ok=False,
            message=finding.message,
            workflow_mode=snapshot.workflow_mode,
            dry_run=dry_run,
            findings=[*preflight.findings, finding],
        )

    if stage_all and not dry_run:
        add_proc = _run_git(root, ["add", "-A"])
        if add_proc.returncode != 0:
            err = add_proc.stderr.strip() or add_proc.stdout.strip() or "git add -A failed"
            return CommitResult(
                ok=False,
                message=err,
                workflow_mode=snapshot.workflow_mode,
                dry_run=dry_run,
                findings=[
                    *preflight.findings,
                    GitGuardFinding(level="error", code="git_add_error", message=err),
                ],
            )

    if stage_all and dry_run:
        # Preview what would be committed without mutating the Git index during --dry-run
        staged_files = list(
            dict.fromkeys(
                [*snapshot.staged_files, *snapshot.unstaged_files, *snapshot.untracked_files]
            )
        )
    else:
        staged_proc = _run_git(root, ["diff", "--cached", "--name-only"])
        staged_files = (
            [line.strip() for line in staged_proc.stdout.splitlines() if line.strip()]
            if staged_proc.returncode == 0
            else []
        )

    if not staged_files:
        finding = GitGuardFinding(
            level="error",
            code="nothing_staged",
            message="No staged changes found to commit.",
            hint="Stage files with 'git add <paths>' or pass '--all' ('-a') to stage all changes.",
        )
        return CommitResult(
            ok=False,
            message=finding.message,
            workflow_mode=snapshot.workflow_mode,
            dry_run=dry_run,
            findings=[*preflight.findings, finding],
        )

    # Resolve Conventional Commit message
    try:
        if message and message.strip():
            full_msg = message.replace("\r\n", "\n").strip()
            if body and body.strip():
                full_msg = f"{full_msg}\n\n{body.strip()}"
            if breaking_note and breaking_note.strip():
                full_msg = f"{full_msg}\n\nBREAKING CHANGE: {breaking_note.strip()}"
            parsed = parse_conventional_commit(full_msg)
        elif commit_type and description:
            full_msg = format_conventional_commit(
                commit_type,
                description,
                scope=scope,
                breaking=breaking,
                body=body,
                breaking_note=breaking_note,
            )
            parsed = parse_conventional_commit(full_msg)
        elif auto:
            s_type, s_scope, s_desc = suggest_conventional_commit(
                staged_files, branch_name=snapshot.current_branch
            )
            full_msg = format_conventional_commit(
                commit_type or s_type,
                description or s_desc,
                scope=scope if scope is not None else s_scope,
                breaking=breaking,
                body=body,
                breaking_note=breaking_note,
            )
            parsed = parse_conventional_commit(full_msg)
        else:
            raise ValueError(
                "Provide a Conventional Commit message via -m, structured --type + --description, or --auto."
            )
    except ValueError as exc:
        finding = GitGuardFinding(
            level="error",
            code="invalid_commit_message",
            message=str(exc),
            hint="Use '<type>[(scope)][!]: <description>' (types: feat, fix, refactor, docs, test, chore, perf).",
        )
        return CommitResult(
            ok=False,
            message=finding.message,
            staged_files=staged_files,
            workflow_mode=snapshot.workflow_mode,
            dry_run=dry_run,
            findings=[*preflight.findings, finding],
        )

    # Lightweight pre-commit checks (lint & typecheck) unless --no-verify
    check_results: list[dict[str, Any]] = []
    if not no_verify and commands:
        checks_ok, check_results = run_configured_checks(
            root, commands, check_names=PRE_COMMIT_CHECK_NAMES
        )
        if not checks_ok:
            failed_names = [c["name"] for c in check_results if c["status"] == "failed"]
            finding = GitGuardFinding(
                level="error",
                code="pre_commit_checks_failed",
                message=f"Pre-commit validation failed: {', '.join(failed_names)}.",
                hint="Fix the reported lint/typecheck issues before committing (or pass --no-verify on a non-production branch).",
            )
            return CommitResult(
                ok=False,
                message=finding.message,
                commit_message=parsed.raw_message,
                commit_type=parsed.commit_type,
                scope=parsed.scope,
                breaking=parsed.breaking,
                staged_files=staged_files,
                checks=check_results,
                dry_run=dry_run,
                workflow_mode=snapshot.workflow_mode,
                findings=[*preflight.findings, finding],
            )

    if dry_run:
        return CommitResult(
            ok=True,
            message="Dry-run passed: commit message, guard rails, and pre-commit checks are valid.",
            commit_sha=None,
            commit_message=parsed.raw_message,
            commit_type=parsed.commit_type,
            scope=parsed.scope,
            breaking=parsed.breaking,
            staged_files=staged_files,
            checks=check_results,
            dry_run=True,
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    commit_args = ["commit", "-m", parsed.raw_message]
    commit_proc = _run_git(root, commit_args)
    if commit_proc.returncode != 0:
        err = commit_proc.stderr.strip() or commit_proc.stdout.strip() or "git commit failed"
        return CommitResult(
            ok=False,
            message=err,
            commit_message=parsed.raw_message,
            commit_type=parsed.commit_type,
            scope=parsed.scope,
            breaking=parsed.breaking,
            staged_files=staged_files,
            checks=check_results,
            dry_run=False,
            workflow_mode=snapshot.workflow_mode,
            findings=[
                *preflight.findings,
                GitGuardFinding(level="error", code="git_commit_error", message=err),
            ],
        )

    sha_proc = _run_git(root, ["rev-parse", "--short", "HEAD"])
    commit_sha = sha_proc.stdout.strip() if sha_proc.returncode == 0 else None
    return CommitResult(
        ok=True,
        message=f"Committed {commit_sha or ''} ({parsed.commit_type}): {parsed.description}".strip(),
        commit_sha=commit_sha,
        commit_message=parsed.raw_message,
        commit_type=parsed.commit_type,
        scope=parsed.scope,
        breaking=parsed.breaking,
        staged_files=staged_files,
        checks=check_results,
        dry_run=False,
        workflow_mode=snapshot.workflow_mode,
        findings=preflight.findings,
    )
