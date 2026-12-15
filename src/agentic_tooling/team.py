"""Team Mode domain logic: roster management, workspace scaffolding, and developer resolution."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from agentic_tooling.paths import ProjectPaths

SUPPORTED_MEMBER_ROLES: tuple[str, ...] = ("lead", "developer", "shared-owner")
_MEMBER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class TeamError(ValueError):
    """Raised when team roster, workspace, or developer identity validation fails."""


@dataclass(frozen=True)
class TeamMember:
    """A registered developer or squad handle in `docs/team/roster.yaml`."""

    id: str
    name: str
    email: str = ""
    role: str = "developer"
    team: str = ""

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "role": self.role,
        }
        if self.email:
            data["email"] = self.email
        if self.team:
            data["team"] = self.team
        return data


@dataclass(frozen=True)
class DeveloperResolution:
    """Result of resolving the currently active developer identity."""

    resolved: bool
    member: TeamMember | None
    source: str  # "flag" | "env" | "git-email" | "none"
    hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "resolved": self.resolved,
            "source": self.source,
            "member": self.member.to_dict() if self.member else None,
            "hint": self.hint,
        }


def is_team_mode(config: dict[str, Any]) -> bool:
    """Return True when `workflow.mode` is configured as `'team'`."""
    return str(config.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"


def normalize_member_id(raw_id: str) -> str:
    """Validate and normalize a roster member ID (lowercase slug)."""
    clean = str(raw_id or "").strip().lower()
    if not clean or not _MEMBER_ID_RE.match(clean):
        raise TeamError(
            f"Invalid member ID '{raw_id}'. Use lowercase letters, digits, '-' or '_' "
            "(starting with a letter or digit, e.g., 'dev-a', 'alice')."
        )
    return clean


def normalize_member_role(raw_role: str | None) -> str:
    """Validate and normalize a roster member role."""
    role = str(raw_role or "developer").strip().lower() or "developer"
    if role not in SUPPORTED_MEMBER_ROLES:
        raise TeamError(
            f"Unsupported member role '{raw_role}'. "
            f"Supported roles: {', '.join(SUPPORTED_MEMBER_ROLES)}"
        )
    return role


def _slugify_handle(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    if slug and _MEMBER_ID_RE.match(slug):
        return slug
    return "lead"


def get_git_user_identity(root: Path) -> tuple[str, str]:
    """Safely read `(user.name, user.email)` from Git config without failing if Git is absent."""
    if shutil.which("git") is None:
        return "", ""

    def _read_key(key: str) -> str:
        try:
            proc = subprocess.run(
                ["git", "config", "--get", key],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
                timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        if proc.returncode != 0:
            return ""
        return proc.stdout.strip()

    return _read_key("user.name"), _read_key("user.email")


def validate_roster_data(data: dict[str, Any]) -> list[TeamMember]:
    """Validate parsed `docs/team/roster.yaml` mapping and return normalized `TeamMember` list."""
    if not isinstance(data, dict):
        raise TeamError("docs/team/roster.yaml must be a YAML mapping.")
    raw_members = data.get("members", [])
    if raw_members is None:
        raw_members = []
    if not isinstance(raw_members, list):
        raise TeamError("'members' in docs/team/roster.yaml must be a list.")

    seen_ids: set[str] = set()
    members: list[TeamMember] = []
    for idx, item in enumerate(raw_members):
        if not isinstance(item, dict):
            raise TeamError(f"Roster entry at index {idx} must be a mapping.")
        member_id = normalize_member_id(str(item.get("id", "")))
        if member_id in seen_ids:
            raise TeamError(f"Duplicate member ID '{member_id}' in docs/team/roster.yaml.")
        seen_ids.add(member_id)

        name = str(item.get("name", "") or "").strip()
        if not name:
            raise TeamError(f"Roster member '{member_id}' requires a non-empty 'name'.")
        role = normalize_member_role(item.get("role"))
        email = str(item.get("email", "") or "").strip()
        team = str(item.get("team", "") or "").strip()
        members.append(TeamMember(id=member_id, name=name, email=email, role=role, team=team))
    return members


def _starter_roster_data(members: list[TeamMember] | None = None) -> dict[str, Any]:
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "metadata": {
            "artifact": "team-roster",
            "version": 1,
            "updated_at": now,
        },
        "members": [m.to_dict() for m in (members or [])],
    }


def load_roster(paths: ProjectPaths) -> dict[str, Any]:
    """Load and validate `docs/team/roster.yaml`."""
    if not paths.team_roster_file.is_file():
        raise TeamError(
            f"Team roster file not found: {paths.team_roster_file}. "
            "Run 'atool team init' or 'atool team mode team' first."
        )
    try:
        raw = yaml.safe_load(paths.team_roster_file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise TeamError(f"Invalid YAML in {paths.team_roster_file}: {exc}") from exc
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise TeamError("docs/team/roster.yaml must be a YAML mapping.")
    validate_roster_data(raw)
    return raw


def save_roster(paths: ProjectPaths, data: dict[str, Any]) -> dict[str, Any]:
    """Validate and persist `docs/team/roster.yaml` with UTF-8 LF line endings."""
    members = validate_roster_data(data)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = dict(data.get("metadata")) if isinstance(data.get("metadata"), dict) else {}
    meta["artifact"] = "team-roster"
    meta["version"] = int(meta.get("version", 1) or 1)
    meta["updated_at"] = now

    normalized = {
        "metadata": meta,
        "members": [m.to_dict() for m in members],
    }
    paths.team_roster_file.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# Agentic Tooling (atool) Team Roster\n"
        "# Managed via 'atool team member add|remove' or edited carefully in Git.\n\n"
    )
    rendered = yaml.safe_dump(normalized, sort_keys=False, allow_unicode=True)
    paths.team_roster_file.write_text(header + rendered, encoding="utf-8", newline="\n")
    return normalized


def ensure_team_workspace(
    paths: ProjectPaths,
    *,
    seed_from_git: bool = False,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Non-destructively scaffold `docs/team/` directories, starter `roster.yaml`, and `architecture-map.yaml`."""
    from agentic_tooling.team_boundaries import (
        save_architecture_map,
        starter_architecture_map_data,
    )

    created_dirs: list[str] = []
    created_files: list[str] = []
    seeded_member: TeamMember | None = None

    for directory in (paths.team_dir, paths.team_contracts_dir, paths.team_features_dir):
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            created_dirs.append(directory.relative_to(paths.root).as_posix())

    if not paths.team_roster_file.exists():
        initial_members: list[TeamMember] = []
        if seed_from_git:
            git_name, git_email = get_git_user_identity(paths.root)
            if git_name and git_email:
                handle_source = git_email.split("@", 1)[0] if "@" in git_email else git_name
                seeded_member = TeamMember(
                    id=_slugify_handle(handle_source),
                    name=git_name,
                    email=git_email,
                    role="lead",
                )
                initial_members.append(seeded_member)
        save_roster(paths, _starter_roster_data(initial_members))
        created_files.append(paths.team_roster_file.relative_to(paths.root).as_posix())

    if not paths.team_architecture_map_file.exists():
        save_architecture_map(paths, starter_architecture_map_data(paths=paths, config=config))
        created_files.append(paths.team_architecture_map_file.relative_to(paths.root).as_posix())

    return {
        "created_dirs": created_dirs,
        "created_files": created_files,
        "seeded_member": seeded_member.to_dict() if seeded_member else None,
    }


def list_members(
    paths: ProjectPaths,
    *,
    role: str | None = None,
    team: str | None = None,
) -> list[TeamMember]:
    """Return validated roster members optionally filtered by `role` and/or `team`."""
    if not paths.team_roster_file.is_file():
        return []
    data = load_roster(paths)
    members = validate_roster_data(data)
    if role is not None and role.strip():
        norm_role = normalize_member_role(role)
        members = [m for m in members if m.role == norm_role]
    if team is not None and team.strip():
        target_team = team.strip().lower()
        members = [m for m in members if m.team.lower() == target_team]
    return members


def add_member(
    paths: ProjectPaths,
    member_id: str,
    name: str,
    *,
    role: str = "developer",
    email: str = "",
    team: str = "",
) -> TeamMember:
    """Add a new member to `docs/team/roster.yaml`."""
    norm_id = normalize_member_id(member_id)
    clean_name = str(name or "").strip()
    if not clean_name:
        raise TeamError("Member '--name' must not be empty.")
    norm_role = normalize_member_role(role)
    clean_email = str(email or "").strip()
    clean_team = str(team or "").strip()

    if paths.team_roster_file.is_file():
        data = load_roster(paths)
        existing = validate_roster_data(data)
    else:
        data = _starter_roster_data()
        existing = []

    if any(m.id == norm_id for m in existing):
        raise TeamError(f"Member '{norm_id}' already exists in docs/team/roster.yaml.")

    new_member = TeamMember(
        id=norm_id,
        name=clean_name,
        email=clean_email,
        role=norm_role,
        team=clean_team,
    )
    data["members"] = [m.to_dict() for m in [*existing, new_member]]
    save_roster(paths, data)
    return new_member


def remove_member(paths: ProjectPaths, member_id: str) -> TeamMember:
    """Remove an existing member by ID from `docs/team/roster.yaml`."""
    norm_id = normalize_member_id(member_id)
    data = load_roster(paths)
    existing = validate_roster_data(data)
    kept: list[TeamMember] = []
    removed: TeamMember | None = None
    for member in existing:
        if member.id == norm_id:
            removed = member
        else:
            kept.append(member)
    if removed is None:
        available = ", ".join(m.id for m in existing) or "none"
        raise TeamError(
            f"Member '{norm_id}' not found in docs/team/roster.yaml. Available: {available}."
        )
    data["members"] = [m.to_dict() for m in kept]
    save_roster(paths, data)
    return removed


def resolve_active_developer(
    paths: ProjectPaths,
    *,
    explicit_dev: str | None = None,
    env: Mapping[str, str] | None = None,
) -> DeveloperResolution:
    """Resolve active developer in priority order: `--dev` -> `ATOOL_DEVELOPER` -> `git config user.email`."""
    environ = env if env is not None else os.environ
    env_dev = str(environ.get("ATOOL_DEVELOPER", "") or "").strip()

    if not paths.team_roster_file.is_file():
        if explicit_dev and explicit_dev.strip():
            raise TeamError(
                f"Cannot resolve developer '{explicit_dev.strip()}': docs/team/roster.yaml not found. "
                "Run 'atool team init' and add members first."
            )
        if env_dev:
            raise TeamError(
                f"Cannot resolve ATOOL_DEVELOPER='{env_dev}': docs/team/roster.yaml not found. "
                "Run 'atool team init' and add members first."
            )
        return DeveloperResolution(
            resolved=False,
            member=None,
            source="none",
            hint="No docs/team/roster.yaml found. Enable Team Mode via 'atool team init'.",
        )

    members = validate_roster_data(load_roster(paths))
    by_id = {m.id: m for m in members}
    available = ", ".join(sorted(by_id.keys())) or "none"

    if explicit_dev is not None and explicit_dev.strip():
        target = normalize_member_id(explicit_dev)
        if target not in by_id:
            raise TeamError(
                f"Developer '{target}' (from --dev) is not in docs/team/roster.yaml. "
                f"Available members: {available}."
            )
        return DeveloperResolution(resolved=True, member=by_id[target], source="flag")

    if env_dev:
        target = normalize_member_id(env_dev)
        if target not in by_id:
            raise TeamError(
                f"Developer '{target}' (from ATOOL_DEVELOPER) is not in docs/team/roster.yaml. "
                f"Available members: {available}."
            )
        return DeveloperResolution(resolved=True, member=by_id[target], source="env")

    _, git_email = get_git_user_identity(paths.root)
    if git_email:
        matches = [m for m in members if m.email and m.email.lower() == git_email.lower()]
        if len(matches) == 1:
            return DeveloperResolution(resolved=True, member=matches[0], source="git-email")
        if len(matches) > 1:
            ids = ", ".join(m.id for m in matches)
            raise TeamError(
                f"Multiple roster members match git email '{git_email}' ({ids}). "
                "Pass --dev <id> or set ATOOL_DEVELOPER."
            )

    hint = (
        "Add members via 'atool team member add <id> --name \"...\" --email \"...\"' "
        "or pass --dev <id> / set ATOOL_DEVELOPER."
    )
    return DeveloperResolution(resolved=False, member=None, source="none", hint=hint)
