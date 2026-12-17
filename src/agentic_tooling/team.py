"""Team Mode domain logic: roster management, workspace scaffolding, and developer resolution."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.paths import ProjectPaths

SUPPORTED_MEMBER_ROLES: tuple[str, ...] = ("lead", "developer", "shared-owner")
_MEMBER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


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
    responsibilities: str = ""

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
        if self.responsibilities:
            data["responsibilities"] = self.responsibilities
        return data


@dataclass(frozen=True)
class RosterValidationIssue:
    """A single error or warning discovered while auditing `docs/team/roster.yaml`."""

    level: str  # "error" | "warn"
    code: str
    message: str
    member_id: str = ""
    hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "level": self.level,
            "code": self.code,
            "message": self.message,
        }
        if self.member_id:
            data["member_id"] = self.member_id
        if self.hint:
            data["hint"] = self.hint
        return data


@dataclass(frozen=True)
class RosterValidationReport:
    """Structured audit report from `validate_roster_conflicts()`."""

    ok: bool
    exit_code: int
    members_count: int
    leads: list[str] = field(default_factory=list)
    errors: list[RosterValidationIssue] = field(default_factory=list)
    warnings: list[RosterValidationIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "exit_code": self.exit_code,
            "members_count": self.members_count,
            "leads": list(self.leads),
            "errors": [e.to_dict() for e in self.errors],
            "warnings": [w.to_dict() for w in self.warnings],
        }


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


def normalize_member_email(raw_email: str | None, *, required: bool = False) -> str:
    """Validate and normalize a roster member email address."""
    clean = str(raw_email or "").strip()
    if not clean:
        if required:
            raise TeamError(
                "A valid member '--email' is required in Team Mode (`workflow.team.require_email: true`)."
            )
        return ""
    if not _EMAIL_RE.match(clean):
        raise TeamError(
            f"Invalid email address '{clean}'. Expected format like 'developer@example.com'."
        )
    return clean


def derive_member_id(
    *,
    name: str = "",
    email: str = "",
    existing_ids: Collection[str] = (),
) -> str:
    """Derive a clean, collision-free member handle from email local-part or slugified name."""
    taken = {str(item).strip().lower() for item in existing_ids if str(item).strip()}
    clean_email = str(email or "").strip()
    clean_name = str(name or "").strip()

    raw_source = ""
    if "@" in clean_email:
        raw_source = clean_email.split("@", 1)[0]
    elif clean_name:
        raw_source = clean_name

    base = re.sub(r"[^a-z0-9]+", "-", raw_source.lower()).strip("-")
    if not base or not _MEMBER_ID_RE.match(base):
        fallback = re.sub(r"[^a-z0-9]+", "-", clean_name.lower()).strip("-")
        base = fallback if (fallback and _MEMBER_ID_RE.match(fallback)) else "member"

    if base not in taken:
        return base
    suffix = 2
    while f"{base}-{suffix}" in taken:
        suffix += 1
    return f"{base}-{suffix}"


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


def validate_roster_data(
    data: dict[str, Any],
    *,
    require_email: bool = False,
    require_lead: bool = False,
) -> list[TeamMember]:
    """Validate parsed `docs/team/roster.yaml` mapping and return normalized `TeamMember` list."""
    if not isinstance(data, dict):
        raise TeamError("docs/team/roster.yaml must be a YAML mapping.")
    raw_members = data.get("members", [])
    if raw_members is None:
        raw_members = []
    if not isinstance(raw_members, list):
        raise TeamError("'members' in docs/team/roster.yaml must be a list.")

    seen_ids: set[str] = set()
    seen_emails: dict[str, str] = {}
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
        email = normalize_member_email(item.get("email"), required=require_email)
        if email:
            email_key = email.lower()
            if email_key in seen_emails:
                raise TeamError(
                    f"Duplicate email '{email}' in docs/team/roster.yaml "
                    f"(conflicts with member '{seen_emails[email_key]}')."
                )
            seen_emails[email_key] = member_id
        team = str(item.get("team", "") or "").strip()
        responsibilities = str(item.get("responsibilities", "") or "").strip()
        members.append(
            TeamMember(
                id=member_id,
                name=name,
                email=email,
                role=role,
                team=team,
                responsibilities=responsibilities,
            )
        )

    if require_lead and members and not any(m.role == "lead" for m in members):
        raise TeamError(
            "Team Mode requires at least one Lead Developer (`role: lead`) in docs/team/roster.yaml."
        )
    return members


def validate_roster_conflicts(
    paths: ProjectPaths,
    config: dict[str, Any],
) -> RosterValidationReport:
    """Audit `docs/team/roster.yaml` for missing Lead, email conflicts, invalid roles, and duplicates."""
    team_mode = is_team_mode(config)
    team_cfg = config.get("workflow", {}).get("team", {}) if isinstance(config.get("workflow"), dict) else {}
    require_lead = bool(team_cfg.get("require_lead", True)) if team_mode else False
    require_email = bool(team_cfg.get("require_email", True)) if team_mode else False

    errors: list[RosterValidationIssue] = []
    warnings: list[RosterValidationIssue] = []

    if not paths.team_roster_file.is_file():
        if team_mode:
            errors.append(
                RosterValidationIssue(
                    level="error",
                    code="roster_missing",
                    message="docs/team/roster.yaml not found.",
                    hint="Run 'atool team init' or '/agentic-assign-team' to create the team roster.",
                )
            )
        return RosterValidationReport(
            ok=not errors,
            exit_code=EXIT_ERROR if errors else EXIT_OK,
            members_count=0,
            leads=[],
            errors=errors,
            warnings=warnings,
        )

    try:
        raw = yaml.safe_load(paths.team_roster_file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        errors.append(
            RosterValidationIssue(
                level="error",
                code="invalid_yaml",
                message=f"Invalid YAML in docs/team/roster.yaml: {exc}",
            )
        )
        return RosterValidationReport(
            ok=False,
            exit_code=EXIT_ERROR,
            members_count=0,
            leads=[],
            errors=errors,
            warnings=warnings,
        )

    if not isinstance(raw, dict):
        errors.append(
            RosterValidationIssue(
                level="error",
                code="invalid_roster",
                message="docs/team/roster.yaml must be a YAML mapping.",
            )
        )
        return RosterValidationReport(
            ok=False,
            exit_code=EXIT_ERROR,
            members_count=0,
            leads=[],
            errors=errors,
            warnings=warnings,
        )

    raw_members = raw.get("members", [])
    if raw_members is None:
        raw_members = []
    if not isinstance(raw_members, list):
        errors.append(
            RosterValidationIssue(
                level="error",
                code="invalid_members_list",
                message="'members' in docs/team/roster.yaml must be a list.",
            )
        )
        return RosterValidationReport(
            ok=False,
            exit_code=EXIT_ERROR,
            members_count=0,
            leads=[],
            errors=errors,
            warnings=warnings,
        )

    seen_ids: set[str] = set()
    seen_emails: dict[str, str] = {}
    seen_names: dict[str, str] = {}
    leads: list[str] = []

    for idx, item in enumerate(raw_members):
        if not isinstance(item, dict):
            errors.append(
                RosterValidationIssue(
                    level="error",
                    code="invalid_entry",
                    message=f"Roster entry at index {idx} must be a mapping.",
                )
            )
            continue

        raw_id = str(item.get("id", "") or "").strip()
        try:
            member_id = normalize_member_id(raw_id)
        except TeamError as exc:
            errors.append(
                RosterValidationIssue(
                    level="error",
                    code="invalid_id",
                    message=str(exc),
                    member_id=raw_id,
                )
            )
            member_id = raw_id or f"entry-{idx}"
        else:
            if member_id in seen_ids:
                errors.append(
                    RosterValidationIssue(
                        level="error",
                        code="duplicate_id",
                        message=f"Duplicate member ID '{member_id}' in docs/team/roster.yaml.",
                        member_id=member_id,
                    )
                )
            seen_ids.add(member_id)

        name = str(item.get("name", "") or "").strip()
        if not name:
            errors.append(
                RosterValidationIssue(
                    level="error",
                    code="missing_name",
                    message=f"Roster member '{member_id}' requires a non-empty 'name'.",
                    member_id=member_id,
                )
            )
        else:
            name_key = name.lower()
            if name_key in seen_names:
                warnings.append(
                    RosterValidationIssue(
                        level="warn",
                        code="duplicate_name",
                        message=(
                            f"Display name '{name}' is shared by '{seen_names[name_key]}' and '{member_id}'."
                        ),
                        member_id=member_id,
                        hint="Verify these are distinct team members rather than a duplicate roster entry.",
                    )
                )
            else:
                seen_names[name_key] = member_id

        try:
            role = normalize_member_role(item.get("role"))
        except TeamError as exc:
            errors.append(
                RosterValidationIssue(
                    level="error",
                    code="invalid_role",
                    message=str(exc),
                    member_id=member_id,
                )
            )
            role = ""
        else:
            if role == "lead":
                leads.append(member_id)

        raw_email = str(item.get("email", "") or "").strip()
        if not raw_email:
            if require_email:
                errors.append(
                    RosterValidationIssue(
                        level="error",
                        code="missing_email",
                        message=f"Member '{member_id}' is missing a required email address.",
                        member_id=member_id,
                        hint=f"Run: atool team member update {member_id} --email <email>",
                    )
                )
        elif not _EMAIL_RE.match(raw_email):
            errors.append(
                RosterValidationIssue(
                    level="error",
                    code="invalid_email",
                    message=f"Member '{member_id}' has an invalid email address '{raw_email}'.",
                    member_id=member_id,
                )
            )
        else:
            email_key = raw_email.lower()
            if email_key in seen_emails:
                errors.append(
                    RosterValidationIssue(
                        level="error",
                        code="duplicate_email",
                        message=(
                            f"Duplicate email '{raw_email}' is assigned to both "
                            f"'{seen_emails[email_key]}' and '{member_id}'."
                        ),
                        member_id=member_id,
                        hint="Assign a unique email address to each team member.",
                    )
                )
            else:
                seen_emails[email_key] = member_id

    if team_mode and len(raw_members) == 0 and require_lead:
        errors.append(
            RosterValidationIssue(
                level="error",
                code="empty_roster",
                message="Team roster has no members; at least one Lead Developer is required.",
                hint="Run '/agentic-assign-team' or 'atool team member add --name \"...\" --role lead --email \"...\"'.",
            )
        )
    elif require_lead and len(raw_members) > 0 and not leads:
        errors.append(
            RosterValidationIssue(
                level="error",
                code="missing_lead",
                message="Team Mode requires at least one Lead Developer (`role: lead`) in docs/team/roster.yaml.",
                hint="Promote an existing member with 'atool team member update <id> --role lead' or add a Lead Developer.",
            )
        )

    exit_code = EXIT_ERROR if errors else (EXIT_WARN if warnings else EXIT_OK)
    return RosterValidationReport(
        ok=not errors,
        exit_code=exit_code,
        members_count=len(raw_members),
        leads=leads,
        errors=errors,
        warnings=warnings,
    )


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


def starter_team_guidelines_markdown() -> str:
    """Return a concise, human-editable starter `docs/team/guidelines.md`."""
    return (
        "# Team Collaboration Guidelines\n\n"
        "> Edit this file to document project-specific team conventions, review expectations,\n"
        "> branching etiquette, and escalation rules. Run `atool sync` to compile updates into\n"
        "> all enabled AI agent rules.\n\n"
        "- **Assignments First:** Only work on specifications explicitly assigned to you by the Lead Developer.\n"
        "- **Scope Discipline:** Keep code and spec changes within your assigned feature's declared ownership boundaries.\n"
        "- **Escalation:** If you discover a blocker, missing shared dependency, or out-of-scope bug, block the spec with a clear reason and coordinate with the Lead Developer.\n"
    )


def read_team_guidelines(paths: ProjectPaths) -> str:
    """Read custom collaboration guidelines from `docs/team/guidelines.md` (empty string if absent)."""
    if not paths.team_guidelines_file.is_file():
        return ""
    try:
        return paths.team_guidelines_file.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def ensure_team_workspace(
    paths: ProjectPaths,
    *,
    seed_from_git: bool = False,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Non-destructively scaffold `docs/team/` directories, starter `roster.yaml`, `guidelines.md`, and conditional `architecture-map.yaml`."""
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

    if not paths.team_guidelines_file.exists():
        paths.team_guidelines_file.write_text(
            starter_team_guidelines_markdown(),
            encoding="utf-8",
            newline="\n",
        )
        created_files.append(paths.team_guidelines_file.relative_to(paths.root).as_posix())

    team_cfg = (
        config.get("workflow", {}).get("team", {})
        if isinstance(config, dict) and isinstance(config.get("workflow"), dict)
        else {}
    )
    require_arch_map = bool(team_cfg.get("require_architecture_map", False))
    if require_arch_map and not paths.team_architecture_map_file.exists():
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
    member_id: str | None = None,
    name: str = "",
    *,
    role: str = "developer",
    email: str = "",
    team: str = "",
    responsibilities: str = "",
    require_email: bool = False,
) -> TeamMember:
    """Add a new member to `docs/team/roster.yaml` (auto-deriving `member_id` if omitted)."""
    clean_name = str(name or "").strip()
    if not clean_name:
        raise TeamError("Member '--name' must not be empty.")
    norm_role = normalize_member_role(role)
    clean_email = normalize_member_email(email, required=require_email)
    clean_team = str(team or "").strip()
    clean_resp = str(responsibilities or "").strip()

    if paths.team_roster_file.is_file():
        data = load_roster(paths)
        existing = validate_roster_data(data)
    else:
        data = _starter_roster_data()
        existing = []

    if member_id is not None and str(member_id).strip():
        norm_id = normalize_member_id(member_id)
    else:
        norm_id = derive_member_id(
            name=clean_name,
            email=clean_email,
            existing_ids=[m.id for m in existing],
        )

    if any(m.id == norm_id for m in existing):
        raise TeamError(f"Member '{norm_id}' already exists in docs/team/roster.yaml.")
    if clean_email:
        for other in existing:
            if other.email and other.email.lower() == clean_email.lower():
                raise TeamError(
                    f"Email '{clean_email}' is already assigned to member '{other.id}' in docs/team/roster.yaml."
                )

    new_member = TeamMember(
        id=norm_id,
        name=clean_name,
        email=clean_email,
        role=norm_role,
        team=clean_team,
        responsibilities=clean_resp,
    )
    data["members"] = [m.to_dict() for m in [*existing, new_member]]
    save_roster(paths, data)
    return new_member


def update_member(
    paths: ProjectPaths,
    member_id: str,
    *,
    name: str | None = None,
    role: str | None = None,
    email: str | None = None,
    team: str | None = None,
    responsibilities: str | None = None,
    require_email: bool = False,
    require_lead: bool = False,
) -> TeamMember:
    """Update fields on an existing roster member while enforcing uniqueness and last-Lead rules."""
    norm_id = normalize_member_id(member_id)
    data = load_roster(paths)
    existing = validate_roster_data(data)

    target_idx = -1
    for idx, member in enumerate(existing):
        if member.id == norm_id:
            target_idx = idx
            break
    if target_idx < 0:
        available = ", ".join(m.id for m in existing) or "none"
        raise TeamError(
            f"Member '{norm_id}' not found in docs/team/roster.yaml. Available: {available}."
        )

    current = existing[target_idx]
    next_name = current.name if name is None else str(name).strip()
    if not next_name:
        raise TeamError("Member '--name' must not be empty.")
    next_role = current.role if role is None else normalize_member_role(role)
    next_email = (
        current.email
        if email is None
        else normalize_member_email(email, required=require_email)
    )
    next_team = current.team if team is None else str(team).strip()
    next_resp = (
        current.responsibilities
        if responsibilities is None
        else str(responsibilities).strip()
    )

    if next_email:
        for other in existing:
            if other.id != norm_id and other.email and other.email.lower() == next_email.lower():
                raise TeamError(
                    f"Email '{next_email}' is already assigned to member '{other.id}' in docs/team/roster.yaml."
                )

    if require_lead and current.role == "lead" and next_role != "lead":
        other_leads = [m for m in existing if m.id != norm_id and m.role == "lead"]
        if not other_leads:
            raise TeamError(
                f"Cannot demote '{norm_id}': at least one Lead Developer (`role: lead`) is required "
                "in docs/team/roster.yaml. Promote another member to 'lead' first."
            )

    updated_member = TeamMember(
        id=norm_id,
        name=next_name,
        email=next_email,
        role=next_role,
        team=next_team,
        responsibilities=next_resp,
    )
    updated_list = [*existing[:target_idx], updated_member, *existing[target_idx + 1 :]]
    data["members"] = [m.to_dict() for m in updated_list]
    save_roster(paths, data)
    return updated_member


def remove_member(
    paths: ProjectPaths,
    member_id: str,
    *,
    require_lead: bool = False,
) -> TeamMember:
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
    if require_lead and removed.role == "lead" and kept and not any(m.role == "lead" for m in kept):
        raise TeamError(
            f"Cannot remove '{norm_id}': it is the last Lead Developer while other team members remain. "
            "Promote another member to 'lead' first."
        )
    data["members"] = [m.to_dict() for m in kept]
    save_roster(paths, data)
    return removed


def check_roster_mutation_allowed(
    paths: ProjectPaths,
    config: dict[str, Any],
    *,
    env: Mapping[str, str] | None = None,
) -> DeveloperResolution | None:
    """Enforce Lead-only roster mutations after initial bootstrap (open when 0 Leads exist)."""
    if not is_team_mode(config):
        return None
    team_cfg = config.get("workflow", {}).get("team", {}) if isinstance(config.get("workflow"), dict) else {}
    if not bool(team_cfg.get("require_lead", True)):
        return None
    if not paths.team_roster_file.is_file():
        return None

    members = validate_roster_data(load_roster(paths))
    leads = [m for m in members if m.role == "lead"]
    if not leads:
        # Bootstrap exception: allow registering the initial Lead Developer.
        return None

    resolution = resolve_active_developer(paths, explicit_dev=None, env=env)
    lead_ids = ", ".join(m.id for m in leads)
    if not resolution.resolved or resolution.member is None:
        raise TeamError(
            "Unauthorized roster mutation: active developer identity could not be verified. "
            f"Configure 'git config user.email' matching a Lead Developer ({lead_ids}) "
            "or set ATOOL_DEVELOPER=<lead-id>."
        )
    if resolution.member.role != "lead":
        raise TeamError(
            f"Unauthorized roster mutation: '{resolution.member.id}' has role "
            f"'{resolution.member.role}'. Only a Lead Developer ({lead_ids}) may modify "
            "docs/team/roster.yaml."
        )
    return resolution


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
