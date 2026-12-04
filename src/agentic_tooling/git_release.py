"""SemVer versioning, manifest/changelog sync, conflict-safe merging, hotfix & release engine."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tomllib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.commands.verify_cmd import CHECK_ORDER, run_configured_checks
from agentic_tooling.git_utils import (
    GitGuardFinding,
    evaluate_git_preflight,
    inspect_git_repo,
    parse_conventional_commit,
)

SUPPORTED_BUMP_LEVELS: tuple[str, ...] = ("auto", "major", "minor", "patch")
SUPPORTED_PRE_IDS: tuple[str, ...] = ("alpha", "beta", "rc")

_SEMVER_RE = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<pre>[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*))?$"
)
_PRE_NUM_RE = re.compile(r"^(?P<id>[a-zA-Z-]+)\.(?P<num>\d+)$")
_PYPROJECT_VER_RE = re.compile(r'(?m)^(\s*version\s*=\s*")([^"]+)(")')
_PY_INIT_VER_RE = re.compile(r'(?m)^(__version__\s*=\s*["\'])([^"\']+)(["\'])')


@dataclass(frozen=True, order=True)
class SemVer:
    major: int
    minor: int
    patch: int
    prerelease: str | None = None

    @property
    def sort_key(self) -> tuple[int, int, int, int, str]:
        # Final releases sort higher than pre-releases for the same major.minor.patch
        is_final = 1 if self.prerelease is None else 0
        return (self.major, self.minor, self.patch, is_final, self.prerelease or "")

    def format(self, tag_prefix: str = "") -> str:
        core = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            core = f"{core}-{self.prerelease}"
        return f"{tag_prefix}{core}"

    def bump(self, level: str, pre_id: str | None = None) -> SemVer:
        norm_level = level.strip().lower()
        clean_pre = pre_id.strip().lower() if pre_id else None
        if clean_pre and clean_pre not in SUPPORTED_PRE_IDS:
            raise ValueError(
                f"Unsupported pre-release identifier '{pre_id}'. "
                f"Allowed: {', '.join(SUPPORTED_PRE_IDS)}"
            )

        # Promoting an existing pre-release directly to final release
        if self.prerelease and clean_pre is None and norm_level in {"auto", "patch", "minor", "major"}:
            if norm_level == "auto":
                return SemVer(self.major, self.minor, self.patch, None)
            if norm_level == "major" and (self.minor > 0 or self.patch > 0):
                return SemVer(self.major + 1, 0, 0, None)
            if norm_level == "minor" and self.patch > 0:
                return SemVer(self.major, self.minor + 1, 0, None)
            return SemVer(self.major, self.minor, self.patch, None)

        # Incrementing an existing pre-release with a pre_id
        if self.prerelease and clean_pre is not None:
            match = _PRE_NUM_RE.match(self.prerelease)
            if match and match.group("id").lower() == clean_pre:
                next_num = int(match.group("num")) + 1
                return SemVer(self.major, self.minor, self.patch, f"{clean_pre}.{next_num}")
            return SemVer(self.major, self.minor, self.patch, f"{clean_pre}.1")

        # Standard SemVer increment from a stable version
        if norm_level == "major":
            base = SemVer(self.major + 1, 0, 0)
        elif norm_level == "minor":
            base = SemVer(self.major, self.minor + 1, 0)
        elif norm_level in {"patch", "auto"}:
            base = SemVer(self.major, self.minor, self.patch + 1)
        else:
            raise ValueError(
                f"Unsupported bump level '{level}'. Choose from: {', '.join(SUPPORTED_BUMP_LEVELS)}"
            )

        if clean_pre:
            return SemVer(base.major, base.minor, base.patch, f"{clean_pre}.1")
        return base


@dataclass(frozen=True)
class CommitEntry:
    sha: str
    subject: str
    commit_type: str
    scope: str | None
    description: str
    breaking: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "sha": self.sha,
            "subject": self.subject,
            "commit_type": self.commit_type,
            "scope": self.scope,
            "description": self.description,
            "breaking": self.breaking,
        }


@dataclass(frozen=True)
class VersionPlan:
    current_version: str
    current_tag: str | None
    recommended_bump: str  # "major" | "minor" | "patch" | "none"
    next_version: str
    next_tag: str
    is_prerelease: bool
    commits: list[CommitEntry] = field(default_factory=list)
    version_files: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "current_version": self.current_version,
            "current_tag": self.current_tag,
            "recommended_bump": self.recommended_bump,
            "next_version": self.next_version,
            "next_tag": self.next_tag,
            "is_prerelease": self.is_prerelease,
            "commit_count": len(self.commits),
            "commits": [c.to_dict() for c in self.commits],
            "version_files": list(self.version_files),
        }


@dataclass(frozen=True)
class MergeResult:
    ok: bool
    message: str
    source_branch: str
    target_branch: str
    merge_mode: str = "local"
    merged: bool = False
    back_merged_branch: str | None = None
    conflicting_files: list[str] = field(default_factory=list)
    pushed: bool = False
    deleted_source_branch: bool = False
    pr_command: str | None = None
    pr_url: str | None = None
    checks: list[dict[str, Any]] = field(default_factory=list)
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
            "source_branch": self.source_branch,
            "target_branch": self.target_branch,
            "merge_mode": self.merge_mode,
            "merged": self.merged,
            "back_merged_branch": self.back_merged_branch,
            "conflicting_files": list(self.conflicting_files),
            "pushed": self.pushed,
            "deleted_source_branch": self.deleted_source_branch,
            "pr_command": self.pr_command,
            "pr_url": self.pr_url,
            "checks": list(self.checks),
            "workflow_mode": self.workflow_mode,
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True)
class ReleaseResult:
    ok: bool
    message: str
    version: str = ""
    tag: str = ""
    target_branch: str = ""
    is_prerelease: bool = False
    dry_run: bool = False
    merged_from: str | None = None
    synced_files: list[str] = field(default_factory=list)
    changelog_updated: bool = False
    pushed: bool = False
    deployed: bool = False
    checks: list[dict[str, Any]] = field(default_factory=list)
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
            "version": self.version,
            "tag": self.tag,
            "target_branch": self.target_branch,
            "is_prerelease": self.is_prerelease,
            "dry_run": self.dry_run,
            "merged_from": self.merged_from,
            "synced_files": list(self.synced_files),
            "changelog_updated": self.changelog_updated,
            "pushed": self.pushed,
            "deployed": self.deployed,
            "checks": list(self.checks),
            "workflow_mode": self.workflow_mode,
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True)
class PushResult:
    ok: bool
    message: str
    remote: str
    branch: str | None = None
    pushed_tags: bool = False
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
            "remote": self.remote,
            "branch": self.branch,
            "pushed_tags": self.pushed_tags,
            "workflow_mode": self.workflow_mode,
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True)
class DeployPrepResult:
    ok: bool
    message: str
    environment: str
    ready: bool = False
    deployed: bool = False
    branch: str | None = None
    tag: str | None = None
    deploy_command: str = ""
    deploy_command_configured: bool = False
    deploy_exit_code: int | None = None
    deploy_stdout: str = ""
    deploy_stderr: str = ""
    checks: list[dict[str, Any]] = field(default_factory=list)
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
            "environment": self.environment,
            "ready": self.ready,
            "deployed": self.deployed,
            "branch": self.branch,
            "tag": self.tag,
            "deploy_command": self.deploy_command,
            "deploy_command_configured": self.deploy_command_configured,
            "deploy_exit_code": self.deploy_exit_code,
            "deploy_stdout": self.deploy_stdout,
            "deploy_stderr": self.deploy_stderr,
            "checks": list(self.checks),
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


def parse_semver(raw: str, tag_prefix: str = "") -> SemVer:
    """Parse a SemVer string (optionally stripping `tag_prefix` such as `v`)."""
    text = raw.strip()
    if tag_prefix and text.startswith(tag_prefix):
        text = text[len(tag_prefix) :]
    match = _SEMVER_RE.match(text)
    if not match:
        raise ValueError(f"Invalid SemVer string: '{raw}'")
    return SemVer(
        major=int(match.group("major")),
        minor=int(match.group("minor")),
        patch=int(match.group("patch")),
        prerelease=match.group("pre"),
    )


def discover_version_files(root: Path, configured: list[str] | None = None) -> list[str]:
    """Return relative POSIX paths of version files to sync during releases."""
    if configured:
        return [
            p.strip().replace("\\", "/")
            for p in configured
            if p.strip() and (root / p.strip()).is_file()
        ]

    found: list[str] = []
    for name in ("pyproject.toml", "package.json", "Cargo.toml", "VERSION"):
        if (root / name).is_file():
            found.append(name)

    src_dir = root / "src"
    if src_dir.is_dir():
        for init_py in sorted(src_dir.glob("*/__init__.py")):
            text = init_py.read_text(encoding="utf-8", errors="ignore")
            if _PY_INIT_VER_RE.search(text):
                found.append(init_py.relative_to(root).as_posix())
    return found


def _read_manifest_version(root: Path) -> SemVer | None:
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
            ver = data.get("project", {}).get("version")
            if isinstance(ver, str):
                return parse_semver(ver)
        except (OSError, tomllib.TOMLDecodeError, ValueError):
            pass

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            ver = data.get("version")
            if isinstance(ver, str):
                return parse_semver(ver)
        except (OSError, json.JSONDecodeError, ValueError):
            pass

    cargo = root / "Cargo.toml"
    if cargo.is_file():
        try:
            data = tomllib.loads(cargo.read_text(encoding="utf-8"))
            ver = data.get("package", {}).get("version")
            if isinstance(ver, str):
                return parse_semver(ver)
        except (OSError, tomllib.TOMLDecodeError, ValueError):
            pass

    ver_file = root / "VERSION"
    if ver_file.is_file():
        try:
            return parse_semver(ver_file.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            pass

    return None


def _find_latest_semver_tag(root: Path, tag_prefix: str) -> tuple[str | None, SemVer | None]:
    proc = _run_git(root, ["tag", "--list"])
    if proc.returncode != 0:
        return None, None

    best_tag: str | None = None
    best_ver: SemVer | None = None
    for line in proc.stdout.splitlines():
        tag = line.strip()
        if not tag:
            continue
        if tag_prefix and not tag.startswith(tag_prefix):
            continue
        try:
            ver = parse_semver(tag, tag_prefix=tag_prefix)
        except ValueError:
            continue
        if best_ver is None or ver.sort_key > best_ver.sort_key:
            best_ver = ver
            best_tag = tag
    return best_tag, best_ver


def _read_commits_since_tag(root: Path, last_tag: str | None, ref: str = "HEAD") -> list[CommitEntry]:
    rev_range = f"{last_tag}..{ref}" if last_tag else ref
    proc = _run_git(root, ["log", rev_range, "--format=%h%x1f%B%x1e"])
    if proc.returncode != 0:
        return []

    entries: list[CommitEntry] = []
    for raw_record in proc.stdout.split("\x1e"):
        record = raw_record.strip()
        if not record or "\x1f" not in record:
            continue
        sha, body = record.split("\x1f", 1)
        body_clean = body.strip()
        subject = body_clean.splitlines()[0].strip() if body_clean else ""
        try:
            parsed = parse_conventional_commit(body_clean)
            entries.append(
                CommitEntry(
                    sha=sha.strip(),
                    subject=subject,
                    commit_type=parsed.commit_type,
                    scope=parsed.scope,
                    description=parsed.description,
                    breaking=parsed.breaking,
                )
            )
        except ValueError:
            entries.append(
                CommitEntry(
                    sha=sha.strip(),
                    subject=subject,
                    commit_type="other",
                    scope=None,
                    description=subject,
                    breaking="BREAKING CHANGE:" in body_clean,
                )
            )
    return entries


def analyze_next_version(
    root: Path,
    git_config: dict[str, Any] | None = None,
    *,
    bump: str = "auto",
    pre_id: str | None = None,
    ref: str = "HEAD",
) -> VersionPlan:
    """Compute current version, commit-derived SemVer bump, and next release tag."""
    cfg = git_config or {}
    norm_bump = bump.strip().lower()
    if norm_bump not in SUPPORTED_BUMP_LEVELS:
        raise ValueError(
            f"Unsupported bump level '{bump}'. Choose from: {', '.join(SUPPORTED_BUMP_LEVELS)}"
        )
    tag_prefix = str(cfg.get("tag_prefix", "v") if cfg.get("tag_prefix") is not None else "v").strip()
    last_tag, tag_ver = _find_latest_semver_tag(root, tag_prefix=tag_prefix)
    manifest_ver = _read_manifest_version(root)
    current_ver = tag_ver or manifest_ver or SemVer(0, 0, 0)

    commits = _read_commits_since_tag(root, last_tag=last_tag, ref=ref)
    if norm_bump == "auto":
        if any(c.breaking for c in commits):
            recommended = "major"
        elif any(c.commit_type == "feat" for c in commits):
            recommended = "minor"
        elif commits or (current_ver.prerelease and pre_id is None):
            recommended = "patch"
        else:
            recommended = "none"
    else:
        recommended = norm_bump

    if recommended == "none":
        next_ver = current_ver
    else:
        effective_level = "auto" if (norm_bump == "auto" and current_ver.prerelease and pre_id is None) else recommended
        next_ver = current_ver.bump(effective_level, pre_id=pre_id)

    version_files = discover_version_files(root, cfg.get("version_files"))
    return VersionPlan(
        current_version=current_ver.format(),
        current_tag=last_tag,
        recommended_bump=recommended,
        next_version=next_ver.format(),
        next_tag=next_ver.format(tag_prefix=tag_prefix),
        is_prerelease=next_ver.prerelease is not None,
        commits=commits,
        version_files=version_files,
    )


def sync_version_files(root: Path, new_version: str, rel_paths: list[str]) -> list[str]:
    """Update version strings in detected/configured manifest files cleanly."""
    updated: list[str] = []
    for rel in rel_paths:
        target = root / rel
        if not target.is_file():
            continue
        name = target.name
        if name == "package.json":
            try:
                data = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict):
                data["version"] = new_version
                target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
                updated.append(rel)
        elif name in {"pyproject.toml", "Cargo.toml"}:
            text = target.read_text(encoding="utf-8")
            replaced, count = _PYPROJECT_VER_RE.subn(
                rf"\g<1>{new_version}\g<3>", text, count=1
            )
            if count > 0:
                target.write_text(replaced, encoding="utf-8", newline="\n")
                updated.append(rel)
        elif name == "VERSION":
            target.write_text(f"{new_version}\n", encoding="utf-8", newline="\n")
            updated.append(rel)
        elif name == "__init__.py":
            text = target.read_text(encoding="utf-8")
            replaced, count = _PY_INIT_VER_RE.subn(
                rf"\g<1>{new_version}\g<3>", text, count=1
            )
            if count > 0:
                target.write_text(replaced, encoding="utf-8", newline="\n")
                updated.append(rel)
    return updated


def update_changelog(root: Path, version_tag: str, commits: list[CommitEntry]) -> bool:
    """Prepend a structured release section to `CHANGELOG.md` idempotently."""
    changelog_path = root / "CHANGELOG.md"
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    heading = f"## [{version_tag}] - {today}"

    existing = changelog_path.read_text(encoding="utf-8") if changelog_path.is_file() else ""
    if f"## [{version_tag}]" in existing:
        return False

    buckets: dict[str, list[str]] = {
        "Breaking Changes": [],
        "Features": [],
        "Bug Fixes": [],
        "Performance & Refactoring": [],
        "Other Changes": [],
    }
    for c in commits:
        scope_prefix = f"**{c.scope}:** " if c.scope else ""
        bullet = f"- {scope_prefix}{c.description} (`{c.sha}`)"
        if c.breaking:
            buckets["Breaking Changes"].append(bullet)
        if c.commit_type == "feat":
            buckets["Features"].append(bullet)
        elif c.commit_type == "fix":
            buckets["Bug Fixes"].append(bullet)
        elif c.commit_type in {"perf", "refactor"}:
            buckets["Performance & Refactoring"].append(bullet)
        elif c.commit_type != "chore" or not c.description.startswith("release"):
            buckets["Other Changes"].append(bullet)

    section_lines = [heading, ""]
    has_items = False
    for title, items in buckets.items():
        if items:
            has_items = True
            section_lines.append(f"### {title}")
            section_lines.extend(items)
            section_lines.append("")
    if not has_items:
        section_lines.append("- Maintenance release.")
        section_lines.append("")

    section = "\n".join(section_lines).rstrip() + "\n"
    header = "# Changelog\n\nAll notable changes to this project will be documented in this file.\n"

    if not existing.strip():
        content = f"{header}\n{section}"
    elif existing.lstrip().startswith("# Changelog"):
        lines = existing.splitlines()
        insert_idx = 1
        while insert_idx < len(lines) and not lines[insert_idx].startswith("## "):
            insert_idx += 1
        prefix = "\n".join(lines[:insert_idx]).rstrip()
        rest = "\n".join(lines[insert_idx:]).lstrip("\n")
        content = f"{prefix}\n\n{section}\n{rest}".rstrip() + "\n"
    else:
        content = f"{header}\n{section}\n{existing.lstrip()}"

    changelog_path.write_text(content, encoding="utf-8", newline="\n")
    return True


def _resolve_default_merge_target(source: str, git_config: dict[str, Any]) -> str:
    strategy = str(git_config.get("strategy", "gitflow") or "gitflow").strip().lower()
    prod = str(git_config.get("production_branch", "main") or "main").strip() or "main"
    dev = str(git_config.get("development_branch", "develop") or "develop").strip() or "develop"
    hotfix_prefix = str(git_config.get("hotfix_branch_prefix", "hotfix/") or "hotfix/").strip()

    if strategy == "github-flow":
        return prod
    if source == dev or (hotfix_prefix and source.startswith(hotfix_prefix)):
        return prod
    return dev


def push_guarded(
    root: Path,
    *,
    remote: str | None = None,
    branch: str | None = None,
    push_tags: bool = False,
    git_config: dict[str, Any] | None = None,
) -> PushResult:
    """Safely push a branch (and optional tags) only when the expected remote exists."""
    cfg = git_config or {}
    target_remote = (remote or str(cfg.get("remote", "origin") or "origin")).strip() or "origin"

    snapshot = inspect_git_repo(root, git_config=cfg)
    preflight = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=True,
        require_remote=True,
        remote_name=target_remote,
        forbid_detached_head=branch is None,
    )
    if not preflight.ok:
        return PushResult(
            ok=False,
            message="Git preflight guard rails blocked remote push.",
            remote=target_remote,
            branch=branch or snapshot.current_branch,
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    target_branch = branch or snapshot.current_branch or ""
    push_proc = _run_git(root, ["push", "-u", target_remote, target_branch])
    if push_proc.returncode != 0:
        err = push_proc.stderr.strip() or push_proc.stdout.strip() or "git push failed"
        return PushResult(
            ok=False,
            message=err,
            remote=target_remote,
            branch=target_branch,
            workflow_mode=snapshot.workflow_mode,
            findings=[
                *preflight.findings,
                GitGuardFinding(level="error", code="git_push_error", message=err),
            ],
        )

    if push_tags:
        tag_proc = _run_git(root, ["push", target_remote, "--tags"])
        if tag_proc.returncode != 0:
            err = tag_proc.stderr.strip() or tag_proc.stdout.strip() or "git push --tags failed"
            return PushResult(
                ok=False,
                message=err,
                remote=target_remote,
                branch=target_branch,
                pushed_tags=False,
                workflow_mode=snapshot.workflow_mode,
                findings=[
                    *preflight.findings,
                    GitGuardFinding(level="error", code="git_push_tags_error", message=err),
                ],
            )

    tag_note = " (with tags)" if push_tags else ""
    return PushResult(
        ok=True,
        message=f"Pushed '{target_branch}' to '{target_remote}'{tag_note}.",
        remote=target_remote,
        branch=target_branch,
        pushed_tags=push_tags,
        workflow_mode=snapshot.workflow_mode,
        findings=preflight.findings,
    )


def _perform_safe_no_ff_merge(
    root: Path,
    source_branch: str,
    target_branch: str,
    original_branch: str,
) -> tuple[bool, list[str], str]:
    """Checkout `target_branch`, run `git merge --no-ff`, and abort cleanly on any conflict."""
    co = _run_git(root, ["checkout", target_branch])
    if co.returncode != 0:
        err = co.stderr.strip() or co.stdout.strip() or f"Failed to checkout '{target_branch}'."
        return False, [], err

    merge_msg = f"merge: integrate {source_branch} into {target_branch}"
    m_proc = _run_git(root, ["merge", "--no-ff", source_branch, "-m", merge_msg])
    if m_proc.returncode == 0:
        return True, [], ""

    # Inspect conflicting files, then ALWAYS abort to protect working tree & existing changes
    conflict_proc = _run_git(root, ["diff", "--name-only", "--diff-filter=U"])
    conflicts = [
        line.strip() for line in conflict_proc.stdout.splitlines() if line.strip()
    ]
    _run_git(root, ["merge", "--abort"])
    if original_branch:
        _run_git(root, ["checkout", original_branch])

    err = m_proc.stderr.strip() or m_proc.stdout.strip() or "Merge failed due to conflicts."
    return False, conflicts, err


def merge_branch(
    root: Path,
    *,
    source_branch: str | None = None,
    target_branch: str | None = None,
    confirm_prod: bool = False,
    delete_source: bool = False,
    push: bool = False,
    pr_mode: bool = False,
    git_config: dict[str, Any] | None = None,
    commands: dict[str, Any] | None = None,
) -> MergeResult:
    """Safely validate and merge a branch according to workflow strategy, protecting production."""
    cfg = git_config or {}
    strategy = str(cfg.get("strategy", "gitflow") or "gitflow").strip().lower()
    prod = str(cfg.get("production_branch", "main") or "main").strip() or "main"
    dev = str(cfg.get("development_branch", "develop") or "develop").strip() or "develop"
    hotfix_prefix = str(cfg.get("hotfix_branch_prefix", "hotfix/") or "hotfix/").strip()
    effective_mode = "pr" if (pr_mode or str(cfg.get("merge_mode", "local")) == "pr") else "local"

    snapshot = inspect_git_repo(root, git_config=cfg)
    src = (source_branch or snapshot.current_branch or "").strip()
    tgt = (target_branch or (_resolve_default_merge_target(src, cfg) if src else "")).strip()

    preflight = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=True,
        require_clean=True,
        require_remote=(push or effective_mode == "pr"),
        forbid_detached_head=source_branch is None,
    )
    if not preflight.ok:
        return MergeResult(
            ok=False,
            message="Git preflight guard rails blocked merge.",
            source_branch=src,
            target_branch=tgt,
            merge_mode=effective_mode,
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    if not src or src not in snapshot.local_branches:
        finding = GitGuardFinding(
            level="error",
            code="missing_source_branch",
            message=f"Source branch '{src}' does not exist locally.",
            hint="Checkout or specify an existing local branch via --source.",
        )
        return MergeResult(
            ok=False,
            message=finding.message,
            source_branch=src,
            target_branch=tgt,
            merge_mode=effective_mode,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    if src == tgt:
        finding = GitGuardFinding(
            level="error",
            code="same_source_and_target",
            message=f"Source branch and target branch are both '{src}'.",
            hint="Switch to a feature/fix/hotfix/develop branch or specify --target explicitly.",
        )
        return MergeResult(
            ok=False,
            message=finding.message,
            source_branch=src,
            target_branch=tgt,
            merge_mode=effective_mode,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    if tgt not in snapshot.local_branches:
        finding = GitGuardFinding(
            level="error",
            code="missing_target_branch",
            message=f"Target branch '{tgt}' does not exist locally.",
            hint=f"Run 'atool git init-branches' or create '{tgt}' first.",
        )
        return MergeResult(
            ok=False,
            message=finding.message,
            source_branch=src,
            target_branch=tgt,
            merge_mode=effective_mode,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    # Guard against accidental production merges
    if tgt == prod and not confirm_prod and effective_mode != "pr":
        finding = GitGuardFinding(
            level="error",
            code="prod_merge_confirmation_required",
            message=f"Refusing unconfirmed merge into production branch '{prod}'.",
            hint="Re-run with '--confirm-prod' after reviewing tests and release readiness.",
        )
        return MergeResult(
            ok=False,
            message=finding.message,
            source_branch=src,
            target_branch=tgt,
            merge_mode=effective_mode,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    # Mandatory full verification suite before any merge (zero bypass)
    check_results: list[dict[str, Any]] = []
    if commands:
        checks_ok, check_results = run_configured_checks(root, commands, check_names=CHECK_ORDER)
        if not checks_ok:
            failed = [c["name"] for c in check_results if c["status"] == "failed"]
            finding = GitGuardFinding(
                level="error",
                code="pre_merge_checks_failed",
                message=f"Pre-merge verification failed: {', '.join(failed)}.",
                hint="Fix failing tests/lint/typecheck/build checks before merging.",
            )
            return MergeResult(
                ok=False,
                message=finding.message,
                source_branch=src,
                target_branch=tgt,
                merge_mode=effective_mode,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=[*preflight.findings, finding],
            )

    # Optional PR workflow mode (pushes source branch and invokes/emits `gh pr create`)
    if effective_mode == "pr":
        push_res = push_guarded(root, branch=src, git_config=cfg)
        if not push_res.ok:
            return MergeResult(
                ok=False,
                message=push_res.message,
                source_branch=src,
                target_branch=tgt,
                merge_mode="pr",
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=push_res.findings,
            )
        pr_cmd = f'gh pr create --base {tgt} --head {src} --fill'
        pr_url: str | None = None
        if shutil.which("gh"):
            gh_proc = subprocess.run(
                ["gh", "pr", "create", "--base", tgt, "--head", src, "--fill"],
                cwd=str(root),
                capture_output=True,
                text=True,
                check=False,
            )
            if gh_proc.returncode == 0 and gh_proc.stdout.strip():
                pr_url = gh_proc.stdout.strip().splitlines()[-1]
        return MergeResult(
            ok=True,
            message=(
                f"Created Pull Request ({src} -> {tgt}): {pr_url}"
                if pr_url
                else f"Pushed '{src}'; open PR into '{tgt}' with: {pr_cmd}"
            ),
            source_branch=src,
            target_branch=tgt,
            merge_mode="pr",
            merged=False,
            pushed=True,
            pr_command=pr_cmd,
            pr_url=pr_url,
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    # Local conflict-safe `--no-ff` merge
    original = snapshot.current_branch or src
    merged_ok, conflicts, err = _perform_safe_no_ff_merge(root, src, tgt, original)
    if not merged_ok:
        finding = GitGuardFinding(
            level="error",
            code="merge_conflict" if conflicts else "git_merge_error",
            message=(
                f"Merge conflict merging '{src}' into '{tgt}' ({len(conflicts)} file(s)); "
                "aborted cleanly to preserve existing work."
                if conflicts
                else err
            ),
            hint=(
                f"Resolve conflicts manually by checking out '{tgt}', running 'git merge {src}', "
                "fixing conflicted files, and re-running validation."
            ),
        )
        return MergeResult(
            ok=False,
            message=finding.message,
            source_branch=src,
            target_branch=tgt,
            merge_mode="local",
            merged=False,
            conflicting_files=conflicts,
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    # Hotfix back-merge into `develop` when in `gitflow` mode
    back_merged: str | None = None
    is_hotfix = bool(hotfix_prefix and src.startswith(hotfix_prefix))
    if is_hotfix and strategy == "gitflow" and tgt == prod and dev in snapshot.local_branches:
        bm_ok, bm_conflicts, bm_err = _perform_safe_no_ff_merge(root, tgt, dev, tgt)
        if not bm_ok:
            finding = GitGuardFinding(
                level="error",
                code="hotfix_backmerge_conflict" if bm_conflicts else "git_merge_error",
                message=(
                    f"Hotfix merged into '{prod}', but back-merge into '{dev}' hit conflicts "
                    f"({len(bm_conflicts)} file(s)) and was aborted safely."
                    if bm_conflicts
                    else f"Hotfix merged into '{prod}', but back-merge into '{dev}' failed: {bm_err}"
                ),
                hint=f"Manually merge '{prod}' into '{dev}' to sync the hotfix back to development.",
            )
            return MergeResult(
                ok=False,
                message=finding.message,
                source_branch=src,
                target_branch=tgt,
                merge_mode="local",
                merged=True,
                conflicting_files=bm_conflicts,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=[*preflight.findings, finding],
            )
        # Switch back to `tgt` (`main`) after clean back-merge into `develop`
        _run_git(root, ["checkout", tgt])
        back_merged = dev

    deleted_source = False
    if delete_source and src not in {prod, dev}:
        del_proc = _run_git(root, ["branch", "-d", src])
        deleted_source = del_proc.returncode == 0

    pushed = False
    if push:
        p1 = push_guarded(root, branch=tgt, git_config=cfg)
        if not p1.ok:
            return MergeResult(
                ok=False,
                message=p1.message,
                source_branch=src,
                target_branch=tgt,
                merge_mode="local",
                merged=True,
                back_merged_branch=back_merged,
                deleted_source_branch=deleted_source,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=p1.findings,
            )
        if back_merged:
            p2 = push_guarded(root, branch=back_merged, git_config=cfg)
            if not p2.ok:
                return MergeResult(
                    ok=False,
                    message=p2.message,
                    source_branch=src,
                    target_branch=tgt,
                    merge_mode="local",
                    merged=True,
                    back_merged_branch=back_merged,
                    deleted_source_branch=deleted_source,
                    checks=check_results,
                    workflow_mode=snapshot.workflow_mode,
                    findings=p2.findings,
                )
        pushed = True

    bm_note = f" and back-merged into '{back_merged}'" if back_merged else ""
    return MergeResult(
        ok=True,
        message=f"Merged '{src}' into '{tgt}'{bm_note}.",
        source_branch=src,
        target_branch=tgt,
        merge_mode="local",
        merged=True,
        back_merged_branch=back_merged,
        pushed=pushed,
        deleted_source_branch=deleted_source,
        checks=check_results,
        workflow_mode=snapshot.workflow_mode,
        findings=preflight.findings,
    )


def prepare_release(
    root: Path,
    *,
    bump: str = "auto",
    pre_id: str | None = None,
    confirm_prod: bool = False,
    update_changelog_flag: bool | None = None,
    push: bool = False,
    execute_deploy: bool = False,
    dry_run: bool = False,
    git_config: dict[str, Any] | None = None,
    commands: dict[str, Any] | None = None,
) -> ReleaseResult:
    """Prepare a SemVer pre-release (on `develop`) or production release (on `main`)."""
    cfg = git_config or {}
    strategy = str(cfg.get("strategy", "gitflow") or "gitflow").strip().lower()
    prod = str(cfg.get("production_branch", "main") or "main").strip() or "main"
    dev = str(cfg.get("development_branch", "develop") or "develop").strip() or "develop"
    is_pre = bool(pre_id and pre_id.strip())
    want_changelog = (
        bool(cfg.get("changelog", True))
        if update_changelog_flag is None
        else update_changelog_flag
    )

    target_branch = dev if (is_pre and strategy == "gitflow") else prod

    snapshot = inspect_git_repo(root, git_config=cfg)
    preflight = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=True,
        require_clean=True,
        require_remote=(push and not dry_run),
        forbid_detached_head=True,
    )
    if not preflight.ok:
        return ReleaseResult(
            ok=False,
            message="Git preflight guard rails blocked release.",
            target_branch=target_branch,
            is_prerelease=is_pre,
            dry_run=dry_run,
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    if target_branch not in snapshot.local_branches:
        finding = GitGuardFinding(
            level="error",
            code="missing_release_branch",
            message=f"Target release branch '{target_branch}' does not exist locally.",
            hint=f"Run 'atool git init-branches' or ensure '{target_branch}' exists first.",
        )
        return ReleaseResult(
            ok=False,
            message=finding.message,
            target_branch=target_branch,
            is_prerelease=is_pre,
            dry_run=dry_run,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    if not is_pre and not confirm_prod and not dry_run:
        finding = GitGuardFinding(
            level="error",
            code="prod_release_confirmation_required",
            message=f"Refusing unconfirmed production release on '{prod}'.",
            hint="Inspect with '--dry-run' first, then pass '--confirm-prod' to cut the production release.",
        )
        return ReleaseResult(
            ok=False,
            message=finding.message,
            target_branch=target_branch,
            is_prerelease=False,
            dry_run=dry_run,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    # Determine whether `develop` needs to be merged into `main` for a gitflow prod release
    should_merge_dev = False
    if not is_pre and strategy == "gitflow" and dev in snapshot.local_branches:
        ahead_proc = _run_git(root, ["rev-list", "--count", f"{prod}..{dev}"])
        if ahead_proc.returncode == 0 and int(ahead_proc.stdout.strip() or "0") > 0:
            should_merge_dev = True

    analysis_ref = dev if should_merge_dev else target_branch
    plan = analyze_next_version(
        root, git_config=cfg, bump=bump, pre_id=pre_id, ref=analysis_ref
    )
    if plan.recommended_bump == "none":
        finding = GitGuardFinding(
            level="error",
            code="no_releasable_changes",
            message="No new commits found since the last release tag.",
            hint="Pass '--bump patch|minor|major' to force a release, or commit changes first.",
        )
        return ReleaseResult(
            ok=False,
            message=finding.message,
            version=plan.current_version,
            tag=plan.current_tag or "",
            target_branch=target_branch,
            is_prerelease=is_pre,
            dry_run=dry_run,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    # Ensure tag does not already exist
    existing_tag = _run_git(root, ["rev-parse", "--verify", f"refs/tags/{plan.next_tag}"])
    if existing_tag.returncode == 0:
        finding = GitGuardFinding(
            level="error",
            code="tag_already_exists",
            message=f"Release tag '{plan.next_tag}' already exists.",
            hint="Pass an explicit '--bump' or '--pre' to target a newer version.",
        )
        return ReleaseResult(
            ok=False,
            message=finding.message,
            version=plan.next_version,
            tag=plan.next_tag,
            target_branch=target_branch,
            is_prerelease=is_pre,
            dry_run=dry_run,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    # Mandatory full verification checks before cutting a release
    check_results: list[dict[str, Any]] = []
    if commands:
        checks_ok, check_results = run_configured_checks(root, commands, check_names=CHECK_ORDER)
        if not checks_ok:
            failed = [c["name"] for c in check_results if c["status"] == "failed"]
            finding = GitGuardFinding(
                level="error",
                code="release_checks_failed",
                message=f"Release blocked: verification failed ({', '.join(failed)}).",
                hint="Fix all failing tests/lint/typecheck/build checks before releasing.",
            )
            return ReleaseResult(
                ok=False,
                message=finding.message,
                version=plan.next_version,
                tag=plan.next_tag,
                target_branch=target_branch,
                is_prerelease=is_pre,
                dry_run=dry_run,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=[*preflight.findings, finding],
            )

    if dry_run:
        return ReleaseResult(
            ok=True,
            message=(
                f"Dry-run: ready to release {plan.next_tag} on '{target_branch}'"
                + (f" (merging '{dev}' -> '{prod}')" if should_merge_dev else "")
                + "."
            ),
            version=plan.next_version,
            tag=plan.next_tag,
            target_branch=target_branch,
            is_prerelease=is_pre,
            dry_run=True,
            merged_from=dev if should_merge_dev else None,
            synced_files=list(plan.version_files),
            changelog_updated=want_changelog,
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    original_branch = snapshot.current_branch or target_branch
    merged_from: str | None = None
    if should_merge_dev:
        m_ok, m_conflicts, m_err = _perform_safe_no_ff_merge(root, dev, prod, original_branch)
        if not m_ok:
            finding = GitGuardFinding(
                level="error",
                code="merge_conflict" if m_conflicts else "git_merge_error",
                message=(
                    f"Release aborted: conflict merging '{dev}' into '{prod}' "
                    f"({len(m_conflicts)} file(s))."
                    if m_conflicts
                    else m_err
                ),
                hint=f"Resolve conflicts between '{dev}' and '{prod}' manually, then re-run release.",
            )
            return ReleaseResult(
                ok=False,
                message=finding.message,
                version=plan.next_version,
                tag=plan.next_tag,
                target_branch=target_branch,
                is_prerelease=is_pre,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=[*preflight.findings, finding],
            )
        merged_from = dev
    elif original_branch != target_branch:
        co = _run_git(root, ["checkout", target_branch])
        if co.returncode != 0:
            err = co.stderr.strip() or co.stdout.strip() or f"Failed to checkout '{target_branch}'."
            return ReleaseResult(
                ok=False,
                message=err,
                version=plan.next_version,
                tag=plan.next_tag,
                target_branch=target_branch,
                is_prerelease=is_pre,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=[
                    *preflight.findings,
                    GitGuardFinding(level="error", code="git_checkout_error", message=err),
                ],
            )

    synced_files = sync_version_files(root, plan.next_version, plan.version_files)
    changelog_updated = False
    if want_changelog:
        changelog_updated = update_changelog(root, plan.next_tag, plan.commits)

    files_to_stage = [*synced_files]
    if changelog_updated:
        files_to_stage.append("CHANGELOG.md")

    if files_to_stage:
        _run_git(root, ["add", *files_to_stage])
        commit_proc = _run_git(root, ["commit", "-m", f"chore(release): {plan.next_tag}"])
        if commit_proc.returncode != 0:
            err = commit_proc.stderr.strip() or commit_proc.stdout.strip() or "Release commit failed."
            return ReleaseResult(
                ok=False,
                message=err,
                version=plan.next_version,
                tag=plan.next_tag,
                target_branch=target_branch,
                is_prerelease=is_pre,
                merged_from=merged_from,
                synced_files=synced_files,
                changelog_updated=changelog_updated,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=[
                    *preflight.findings,
                    GitGuardFinding(level="error", code="git_commit_error", message=err),
                ],
            )

    tag_proc = _run_git(root, ["tag", "-a", plan.next_tag, "-m", f"Release {plan.next_tag}"])
    if tag_proc.returncode != 0:
        err = tag_proc.stderr.strip() or tag_proc.stdout.strip() or f"Failed to create tag '{plan.next_tag}'."
        return ReleaseResult(
            ok=False,
            message=err,
            version=plan.next_version,
            tag=plan.next_tag,
            target_branch=target_branch,
            is_prerelease=is_pre,
            merged_from=merged_from,
            synced_files=synced_files,
            changelog_updated=changelog_updated,
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=[
                *preflight.findings,
                GitGuardFinding(level="error", code="git_tag_error", message=err),
            ],
        )

    # Sync release commit back to `develop` in gitflow when prod release created version/changelog commit
    if not is_pre and strategy == "gitflow" and dev in snapshot.local_branches and files_to_stage:
        _perform_safe_no_ff_merge(root, prod, dev, prod)
        _run_git(root, ["checkout", prod])

    pushed = False
    if push:
        p_res = push_guarded(root, branch=target_branch, push_tags=True, git_config=cfg)
        if not p_res.ok:
            return ReleaseResult(
                ok=False,
                message=p_res.message,
                version=plan.next_version,
                tag=plan.next_tag,
                target_branch=target_branch,
                is_prerelease=is_pre,
                merged_from=merged_from,
                synced_files=synced_files,
                changelog_updated=changelog_updated,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=p_res.findings,
            )
        pushed = True

    deployed = False
    if execute_deploy:
        deploy_env = "dev" if is_pre else "prod"
        dep_res = prepare_deployment(
            root,
            environment=deploy_env,
            execute_deploy=True,
            confirm_prod=confirm_prod,
            skip_checks=True,
            git_config=cfg,
            commands=commands,
        )
        if not dep_res.ok:
            return ReleaseResult(
                ok=False,
                message=dep_res.message,
                version=plan.next_version,
                tag=plan.next_tag,
                target_branch=target_branch,
                is_prerelease=is_pre,
                dry_run=False,
                merged_from=merged_from,
                synced_files=synced_files,
                changelog_updated=changelog_updated,
                pushed=pushed,
                deployed=False,
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=dep_res.findings,
            )
        deployed = dep_res.deployed

    kind_label = "pre-release" if is_pre else "production release"
    deploy_note = (
        f" and deployed to {('dev' if is_pre else 'prod')}"
        if deployed
        else " (deployment not executed)"
    )
    return ReleaseResult(
        ok=True,
        message=f"Prepared {kind_label} '{plan.next_tag}' on '{target_branch}'{deploy_note}.",
        version=plan.next_version,
        tag=plan.next_tag,
        target_branch=target_branch,
        is_prerelease=is_pre,
        dry_run=False,
        merged_from=merged_from,
        synced_files=synced_files,
        changelog_updated=changelog_updated,
        pushed=pushed,
        deployed=deployed,
        checks=check_results,
        workflow_mode=snapshot.workflow_mode,
        findings=preflight.findings,
    )


def _find_semver_tag_on_head(root: Path, tag_prefix: str) -> str | None:
    proc = _run_git(root, ["tag", "--points-at", "HEAD"])
    if proc.returncode != 0:
        return None
    best_tag: str | None = None
    best_ver: SemVer | None = None
    for line in proc.stdout.splitlines():
        tag = line.strip()
        if not tag or (tag_prefix and not tag.startswith(tag_prefix)):
            continue
        try:
            ver = parse_semver(tag, tag_prefix=tag_prefix)
        except ValueError:
            continue
        if best_ver is None or ver.sort_key > best_ver.sort_key:
            best_ver = ver
            best_tag = tag
    return best_tag


def prepare_deployment(
    root: Path,
    *,
    environment: str = "prod",
    execute_deploy: bool = False,
    confirm_prod: bool = False,
    skip_checks: bool = False,
    git_config: dict[str, Any] | None = None,
    commands: dict[str, Any] | None = None,
) -> DeployPrepResult:
    """Validate deployment readiness for `dev` or `prod`; never auto-deploys unless opted in."""
    env = environment.strip().lower()
    if env not in {"dev", "prod"}:
        raise ValueError(f"Unsupported deployment environment '{environment}'. Choose 'dev' or 'prod'.")

    cfg = git_config or {}
    cmds = commands or {}
    strategy = str(cfg.get("strategy", "gitflow") or "gitflow").strip().lower()
    prod = str(cfg.get("production_branch", "main") or "main").strip() or "main"
    dev = str(cfg.get("development_branch", "develop") or "develop").strip() or "develop"
    tag_prefix = str(cfg.get("tag_prefix", "v") if cfg.get("tag_prefix") is not None else "v").strip()
    cmd_key = "deploy_prod" if env == "prod" else "deploy_dev"
    deploy_cmd = str(cmds.get(cmd_key, "") or "").strip()

    snapshot = inspect_git_repo(root, git_config=cfg)
    preflight = evaluate_git_preflight(
        snapshot,
        require_repo=True,
        require_commits=True,
        require_clean=True,
        forbid_detached_head=True,
    )
    if not preflight.ok:
        return DeployPrepResult(
            ok=False,
            message="Git preflight guard rails blocked deployment preparation.",
            environment=env,
            branch=snapshot.current_branch,
            deploy_command=deploy_cmd,
            deploy_command_configured=bool(deploy_cmd),
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    # Separate development and production deployment branches cleanly
    if env == "prod" and snapshot.current_branch != prod:
        finding = GitGuardFinding(
            level="error",
            code="wrong_deploy_branch",
            message=(
                f"Production deployment must run from '{prod}', "
                f"but current branch is '{snapshot.current_branch}'."
            ),
            hint=f"Cut a production release on '{prod}' with 'atool git release --confirm-prod' first.",
        )
        return DeployPrepResult(
            ok=False,
            message=finding.message,
            environment=env,
            branch=snapshot.current_branch,
            deploy_command=deploy_cmd,
            deploy_command_configured=bool(deploy_cmd),
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    if env == "dev" and strategy == "gitflow" and snapshot.current_branch == prod:
        finding = GitGuardFinding(
            level="error",
            code="wrong_deploy_branch",
            message=(
                f"Development deployment should run from '{dev}' (or a dev branch), "
                f"not production branch '{prod}'."
            ),
            hint=f"Checkout '{dev}' before preparing a development deployment.",
        )
        return DeployPrepResult(
            ok=False,
            message=finding.message,
            environment=env,
            branch=snapshot.current_branch,
            deploy_command=deploy_cmd,
            deploy_command_configured=bool(deploy_cmd),
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    head_tag = _find_semver_tag_on_head(root, tag_prefix=tag_prefix)
    if env == "prod" and not head_tag:
        finding = GitGuardFinding(
            level="error",
            code="missing_release_tag",
            message=f"HEAD on '{prod}' has no SemVer release tag.",
            hint="Run 'atool git release --confirm-prod' to version and tag the production release before deploying.",
        )
        return DeployPrepResult(
            ok=False,
            message=finding.message,
            environment=env,
            branch=snapshot.current_branch,
            tag=None,
            deploy_command=deploy_cmd,
            deploy_command_configured=bool(deploy_cmd),
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    check_results: list[dict[str, Any]] = []
    if not skip_checks and cmds:
        checks_ok, check_results = run_configured_checks(root, cmds, check_names=CHECK_ORDER)
        if not checks_ok:
            failed = [c["name"] for c in check_results if c["status"] == "failed"]
            finding = GitGuardFinding(
                level="error",
                code="deploy_checks_failed",
                message=f"Deployment blocked: verification failed ({', '.join(failed)}).",
                hint="Fix all failing checks before deploying.",
            )
            return DeployPrepResult(
                ok=False,
                message=finding.message,
                environment=env,
                ready=False,
                branch=snapshot.current_branch,
                tag=head_tag,
                deploy_command=deploy_cmd,
                deploy_command_configured=bool(deploy_cmd),
                checks=check_results,
                workflow_mode=snapshot.workflow_mode,
                findings=[*preflight.findings, finding],
            )

    if not execute_deploy:
        return DeployPrepResult(
            ok=True,
            message=(
                f"Deployment prep passed for '{env}' ({head_tag or snapshot.current_branch}); "
                "deploy command was NOT executed (pass --deploy to execute)."
            ),
            environment=env,
            ready=True,
            deployed=False,
            branch=snapshot.current_branch,
            tag=head_tag,
            deploy_command=deploy_cmd,
            deploy_command_configured=bool(deploy_cmd),
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=preflight.findings,
        )

    if env == "prod" and not confirm_prod:
        finding = GitGuardFinding(
            level="error",
            code="prod_deploy_confirmation_required",
            message="Refusing unconfirmed production deployment.",
            hint="Pass '--deploy --confirm-prod' explicitly to execute commands.deploy_prod.",
        )
        return DeployPrepResult(
            ok=False,
            message=finding.message,
            environment=env,
            ready=True,
            deployed=False,
            branch=snapshot.current_branch,
            tag=head_tag,
            deploy_command=deploy_cmd,
            deploy_command_configured=bool(deploy_cmd),
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    if not deploy_cmd:
        finding = GitGuardFinding(
            level="error",
            code="deploy_command_not_configured",
            message=f"No deployment command configured at 'commands.{cmd_key}'.",
            hint=f"Configure it first with: atool config set commands.{cmd_key} \"<your-deploy-command>\"",
        )
        return DeployPrepResult(
            ok=False,
            message=finding.message,
            environment=env,
            ready=True,
            deployed=False,
            branch=snapshot.current_branch,
            tag=head_tag,
            deploy_command="",
            deploy_command_configured=False,
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    proc = subprocess.run(
        deploy_cmd,
        cwd=str(root),
        shell=True,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        finding = GitGuardFinding(
            level="error",
            code="deploy_command_failed",
            message=f"Deployment command 'commands.{cmd_key}' failed (exit {proc.returncode}).",
            hint="Inspect command output and verify deployment target configuration.",
        )
        return DeployPrepResult(
            ok=False,
            message=finding.message,
            environment=env,
            ready=True,
            deployed=False,
            branch=snapshot.current_branch,
            tag=head_tag,
            deploy_command=deploy_cmd,
            deploy_command_configured=True,
            deploy_exit_code=proc.returncode,
            deploy_stdout=proc.stdout.strip(),
            deploy_stderr=proc.stderr.strip(),
            checks=check_results,
            workflow_mode=snapshot.workflow_mode,
            findings=[*preflight.findings, finding],
        )

    return DeployPrepResult(
        ok=True,
        message=f"Deployed '{env}' ({head_tag or snapshot.current_branch}) via commands.{cmd_key}.",
        environment=env,
        ready=True,
        deployed=True,
        branch=snapshot.current_branch,
        tag=head_tag,
        deploy_command=deploy_cmd,
        deploy_command_configured=True,
        deploy_exit_code=0,
        deploy_stdout=proc.stdout.strip(),
        deploy_stderr=proc.stderr.strip(),
        checks=check_results,
        workflow_mode=snapshot.workflow_mode,
        findings=preflight.findings,
    )
