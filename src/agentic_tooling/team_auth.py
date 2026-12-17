"""Deterministic zero-LLM role-based feature authorization engine for Team Mode."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import yaml

from agentic_tooling import EXIT_ERROR, EXIT_OK
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.team import (
    DeveloperResolution,
    TeamError,
    TeamMember,
    is_team_mode,
    load_roster,
    resolve_active_developer,
    validate_roster_data,
)

SUPPORTED_AUTH_ACTIONS: tuple[str, ...] = (
    "team.config",
    "team.roster",
    "team.assign",
    "team.contract.create",
    "team.integrate",
    "roadmap.create_feature",
    "roadmap.create_fix",
    "roadmap.supersede",
    "roadmap.sync_hashes",
    "approve.project",
    "spec.start",
    "spec.draft",
    "spec.plan",
    "spec.implement",
    "spec.verify",
    "spec.block",
    "spec.approve",
    "spec.complete",
)

SPEC_SCOPED_ACTIONS: frozenset[str] = frozenset(
    {
        "spec.start",
        "spec.draft",
        "spec.plan",
        "spec.implement",
        "spec.verify",
        "spec.block",
        "spec.approve",
        "spec.complete",
        "team.integrate",
    }
)

LEAD_ONLY_ACTIONS: frozenset[str] = frozenset(
    {
        "team.config",
        "team.roster",
        "team.assign",
        "team.contract.create",
        "roadmap.create_feature",
        "roadmap.supersede",
        "roadmap.sync_hashes",
        "approve.project",
        "spec.approve",
    }
)

_LEAD_ACTION_LABELS: dict[str, str] = {
    "team.config": "modify Team Mode configuration or workflow presets",
    "team.roster": "add, update, or remove members in docs/team/roster.yaml",
    "team.assign": "assign, reassign, or unassign feature ownership",
    "team.contract.create": "create cross-feature contracts",
    "roadmap.create_feature": "create new roadmap features",
    "roadmap.supersede": "supersede roadmap specifications",
    "roadmap.sync_hashes": "re-baseline roadmap upstream hashes",
    "approve.project": "approve project-wide canonical documents (context, DB, design, roadmap, architecture-map, contract, batch)",
    "spec.approve": "approve specifications or bug-fix plans",
}

_TERMINAL_SPEC_STATUSES: frozenset[str] = frozenset(
    {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}
)


@dataclass(frozen=True)
class AuthorizationDecision:
    """Structured result of evaluating a Team Mode authorization check."""

    allowed: bool
    exit_code: int
    mode: str
    action: str
    spec_id: str = ""
    spec_owner: str = ""
    actor: TeamMember | None = None
    identity_source: str = "none"
    code: str = "allowed"
    reason: str = ""
    hint: str = ""
    leads: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "exit_code": self.exit_code,
            "mode": self.mode,
            "action": self.action,
            "spec_id": self.spec_id or None,
            "spec_owner": self.spec_owner or None,
            "actor": self.actor.to_dict() if self.actor else None,
            "identity_source": self.identity_source,
            "code": self.code,
            "reason": self.reason,
            "hint": self.hint,
            "leads": list(self.leads),
        }


class TeamAuthorizationError(TeamError):
    """Raised when a Team Mode mutation is denied by role or ownership authorization."""

    def __init__(
        self,
        message: str,
        *,
        decision: AuthorizationDecision | None = None,
    ) -> None:
        super().__init__(message)
        self.decision = decision


def resolve_mutation_identity(
    paths: ProjectPaths,
    *,
    env: Mapping[str, str] | None = None,
) -> DeveloperResolution:
    """Resolve active developer strictly for mutating operations (`ATOOL_DEVELOPER` -> `git config user.email`)."""
    return resolve_active_developer(paths, explicit_dev=None, env=env)


def get_spec_owner(
    paths: ProjectPaths,
    spec_id: str,
    *,
    roadmap_data: dict[str, Any] | None = None,
) -> str:
    """Resolve assigned owner handle for `spec_id` from `docs/team/features/<spec-id>.yaml` or `roadmap.yaml`."""
    clean_id = str(spec_id or "").strip()
    if not clean_id:
        return ""

    feat_file = paths.team_features_dir / f"{clean_id}.yaml"
    if feat_file.is_file():
        try:
            raw = yaml.safe_load(feat_file.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            raw = None
        if isinstance(raw, dict):
            owner = str(raw.get("owner") or "").strip().lower()
            if owner:
                return owner

    rm_data = roadmap_data
    if rm_data is None and paths.roadmap_yaml_file.is_file():
        try:
            loaded = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                rm_data = loaded
        except (OSError, yaml.YAMLError):
            rm_data = None

    if isinstance(rm_data, dict):
        for phase in rm_data.get("phases", []) or []:
            if not isinstance(phase, dict):
                continue
            for spec in phase.get("specs", []) or []:
                if not isinstance(spec, dict):
                    continue
                if str(spec.get("id", "")).strip() == clean_id:
                    owner = str(spec.get("owner") or "").strip().lower()
                    if owner:
                        return owner
    return ""


def _load_roster_members_safe(paths: ProjectPaths) -> tuple[list[TeamMember], str | None]:
    if not paths.team_roster_file.is_file():
        return [], None
    try:
        raw = load_roster(paths)
        return validate_roster_data(raw), None
    except TeamError as exc:
        return [], str(exc)


def authorize_action(
    paths: ProjectPaths,
    config: dict[str, Any],
    *,
    action: str,
    spec_id: str | None = None,
    explicit_dev: str | None = None,
    allow_explicit_dev: bool = False,
    force: bool = False,
    start: bool = False,
    env: Mapping[str, str] | None = None,
    roadmap_data: dict[str, Any] | None = None,
) -> AuthorizationDecision:
    """Evaluate whether the active developer is authorized to perform `action` (optionally scoped to `spec_id`)."""
    norm_action = str(action or "").strip().lower()
    if norm_action not in SUPPORTED_AUTH_ACTIONS:
        raise TeamError(
            f"Unsupported authorization action '{action}'. "
            f"Supported actions: {', '.join(SUPPORTED_AUTH_ACTIONS)}"
        )

    clean_spec = str(spec_id or "").strip()

    if not is_team_mode(config):
        return AuthorizationDecision(
            allowed=True,
            exit_code=EXIT_OK,
            mode="individual",
            action=norm_action,
            spec_id=clean_spec,
            code="individual_mode",
            reason="Individual Mode is active; Team Mode role authorization is not enforced.",
        )

    team_cfg = (
        config.get("workflow", {}).get("team", {})
        if isinstance(config.get("workflow"), dict)
        else {}
    )
    require_lead = bool(team_cfg.get("require_lead", True))
    lead_only_completion = bool(team_cfg.get("lead_only_completion", False))
    allow_dev_bug_draft = bool(team_cfg.get("allow_dev_bug_draft", False))

    members, roster_error = _load_roster_members_safe(paths)
    if roster_error is not None:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            code="roster_invalid",
            reason=f"Team roster validation failed: {roster_error}",
            hint="Fix docs/team/roster.yaml and run 'atool team validate-roster --json'.",
        )

    leads = [m.id for m in members if m.role == "lead"]
    lead_str = ", ".join(leads) or "none"

    # Bootstrap exception: before any Lead Developer exists, allow initial roster/config setup.
    if norm_action in {"team.roster", "team.config"} and not leads:
        return AuthorizationDecision(
            allowed=True,
            exit_code=EXIT_OK,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            code="bootstrap_open",
            reason=(
                "No Lead Developer is registered yet in docs/team/roster.yaml; "
                f"initial bootstrap is allowed for '{norm_action}'."
            ),
            leads=[],
        )

    if require_lead and not leads:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            code="missing_lead",
            reason=(
                "Team Mode requires at least one Lead Developer (`role: lead`) in "
                f"docs/team/roster.yaml before '{norm_action}' can proceed."
            ),
            hint=(
                "Run '/agentic-assign-team' or "
                "'atool team member add --name \"<Lead>\" --role lead --email \"<email>\"'."
            ),
            leads=[],
        )

    try:
        if allow_explicit_dev and explicit_dev is not None and explicit_dev.strip():
            resolution = resolve_active_developer(paths, explicit_dev=explicit_dev, env=env)
        else:
            resolution = resolve_mutation_identity(paths, env=env)
    except TeamError as exc:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            code="identity_invalid",
            reason=f"Unauthorized '{norm_action}': {exc}",
            hint=(
                "Configure 'git config user.email' matching a registered member in "
                "docs/team/roster.yaml or set ATOOL_DEVELOPER=<member-id>."
            ),
            leads=leads,
        )

    if not resolution.resolved or resolution.member is None:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            identity_source=resolution.source,
            code="identity_unresolved",
            reason=(
                f"Unauthorized '{norm_action}': active developer identity could not be verified "
                "(Team Mode mutations fail closed without a verified identity)."
            ),
            hint=(
                "Configure 'git config user.email' matching your entry in docs/team/roster.yaml "
                "or set ATOOL_DEVELOPER=<your-member-id>."
            ),
            leads=leads,
        )

    actor = resolution.member
    spec_owner = get_spec_owner(paths, clean_spec, roadmap_data=roadmap_data) if clean_spec else ""

    if norm_action in SPEC_SCOPED_ACTIONS and not clean_spec:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            actor=actor,
            identity_source=resolution.source,
            code="missing_spec_id",
            reason=f"Action '{norm_action}' requires a target specification ID ('--spec <SPEC-ID>').",
            hint=f"Run: atool team authorize {norm_action} --spec <SPEC-ID>",
            leads=leads,
        )

    if actor.role == "lead":
        return AuthorizationDecision(
            allowed=True,
            exit_code=EXIT_OK,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            spec_owner=spec_owner,
            actor=actor,
            identity_source=resolution.source,
            code="lead_authorized",
            reason=f"Lead Developer '{actor.id}' is authorized for '{norm_action}'.",
            leads=leads,
        )

    # Non-Lead developer (`developer` | `shared-owner`): zero `--force` bypass allowed.
    if force:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            spec_owner=spec_owner,
            actor=actor,
            identity_source=resolution.source,
            code="force_requires_lead",
            reason=(
                f"Unauthorized '--force' override on '{norm_action}': '{actor.id}' "
                f"(role: {actor.role}) cannot bypass workflow or authorization gates with '--force'. "
                f"Only a Lead Developer ({lead_str}) may use '--force'."
            ),
            hint=f"Remove '--force' or ask a Lead Developer ({lead_str}) to perform the override.",
            leads=leads,
        )

    if norm_action in LEAD_ONLY_ACTIONS:
        label = _LEAD_ACTION_LABELS.get(norm_action, f"perform '{norm_action}'")
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            spec_owner=spec_owner,
            actor=actor,
            identity_source=resolution.source,
            code="lead_only_action",
            reason=(
                f"Unauthorized '{norm_action}': '{actor.id}' (role: {actor.role}) is not "
                f"authorized to {label}. Only a Lead Developer ({lead_str}) holds authority "
                "for this action (having codebase access does not grant governance or feature authority)."
            ),
            hint=f"Coordinate with a Lead Developer ({lead_str}) to execute or assign this work.",
            leads=leads,
        )

    if norm_action == "roadmap.create_fix":
        if allow_dev_bug_draft:
            if start:
                return AuthorizationDecision(
                    allowed=False,
                    exit_code=EXIT_ERROR,
                    mode="team",
                    action=norm_action,
                    spec_id=clean_spec,
                    actor=actor,
                    identity_source=resolution.source,
                    code="fix_start_requires_assignment",
                    reason=(
                        f"Unauthorized bug-fix start: '{actor.id}' (role: {actor.role}) may "
                        "create a draft bug entry (`workflow.team.allow_dev_bug_draft: true`), "
                        f"but cannot pass '--start' until a Lead Developer ({lead_str}) assigns it."
                    ),
                    hint="Re-run without '--start' to submit the draft bug report for Lead triage.",
                    leads=leads,
                )
            return AuthorizationDecision(
                allowed=True,
                exit_code=EXIT_OK,
                mode="team",
                action=norm_action,
                spec_id=clean_spec,
                actor=actor,
                identity_source=resolution.source,
                code="dev_bug_draft_allowed",
                reason=(
                    f"Developer '{actor.id}' is authorized to submit a draft bug report for Lead "
                    "triage (`workflow.team.allow_dev_bug_draft: true`)."
                ),
                leads=leads,
            )
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            actor=actor,
            identity_source=resolution.source,
            code="lead_only_action",
            reason=(
                f"Unauthorized '{norm_action}': '{actor.id}' (role: {actor.role}) cannot create "
                f"bug fixes independently. Only a Lead Developer ({lead_str}) may register fixes "
                "(unless `workflow.team.allow_dev_bug_draft: true` is configured)."
            ),
            hint=f"Report the defect to a Lead Developer ({lead_str}) for triage and assignment.",
            leads=leads,
        )

    # Spec-scoped execution actions for non-Lead developers: must be explicitly assigned owner.
    if not spec_owner:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            spec_owner="",
            actor=actor,
            identity_source=resolution.source,
            code="spec_unassigned",
            reason=(
                f"Unauthorized '{norm_action}' on '{clean_spec}': feature is unassigned. "
                "Having access to the codebase and specifications does not grant permission to "
                f"claim or work on unassigned features—a Lead Developer ({lead_str}) must assign it first."
            ),
            hint=f"Ask a Lead Developer ({lead_str}) to run: atool team assign {clean_spec} --owner {actor.id}",
            leads=leads,
        )

    if spec_owner != actor.id:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            spec_owner=spec_owner,
            actor=actor,
            identity_source=resolution.source,
            code="spec_owned_by_other",
            reason=(
                f"Unauthorized '{norm_action}' on '{clean_spec}': feature is assigned to "
                f"'{spec_owner}', not '{actor.id}'. Having access to the codebase does not grant "
                "authorization to modify or work on another developer's assigned feature."
            ),
            hint=(
                f"Check your assigned work with 'atool team my-work' or coordinate with "
                f"'{spec_owner}' / a Lead Developer ({lead_str})."
            ),
            leads=leads,
        )

    if norm_action in {"spec.complete", "team.integrate"} and lead_only_completion:
        return AuthorizationDecision(
            allowed=False,
            exit_code=EXIT_ERROR,
            mode="team",
            action=norm_action,
            spec_id=clean_spec,
            spec_owner=spec_owner,
            actor=actor,
            identity_source=resolution.source,
            code="lead_only_completion",
            reason=(
                f"Unauthorized '{norm_action}' on '{clean_spec}': "
                "`workflow.team.lead_only_completion` is enabled, so only a Lead Developer "
                f"({lead_str}) may finalize or integrate specs."
            ),
            hint=f"Finish verification evidence and ask a Lead Developer ({lead_str}) to complete '{clean_spec}'.",
            leads=leads,
        )

    return AuthorizationDecision(
        allowed=True,
        exit_code=EXIT_OK,
        mode="team",
        action=norm_action,
        spec_id=clean_spec,
        spec_owner=spec_owner,
        actor=actor,
        identity_source=resolution.source,
        code="owner_authorized",
        reason=(
            f"Developer '{actor.id}' is explicitly assigned as owner of '{clean_spec}' "
            f"and is authorized for '{norm_action}'."
        ),
        leads=leads,
    )


def require_authorized(
    paths: ProjectPaths,
    config: dict[str, Any],
    *,
    action: str,
    spec_id: str | None = None,
    force: bool = False,
    start: bool = False,
    env: Mapping[str, str] | None = None,
    roadmap_data: dict[str, Any] | None = None,
) -> AuthorizationDecision:
    """Enforce authorization on a mutating operation (never accepts `--dev`; raises `TeamAuthorizationError`)."""
    decision = authorize_action(
        paths,
        config,
        action=action,
        spec_id=spec_id,
        explicit_dev=None,
        allow_explicit_dev=False,
        force=force,
        start=start,
        env=env,
        roadmap_data=roadmap_data,
    )
    if not decision.allowed:
        msg = decision.reason
        if decision.hint:
            msg = f"{msg} {decision.hint}"
        raise TeamAuthorizationError(msg, decision=decision)
    return decision


def summarize_actor_permissions(
    paths: ProjectPaths,
    config: dict[str, Any],
    *,
    explicit_dev: str | None = None,
    env: Mapping[str, str] | None = None,
    roadmap_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Summarize the active developer's resolved identity, role permissions, and authorized specs."""
    members, roster_error = _load_roster_members_safe(paths)
    leads = [m.id for m in members if m.role == "lead"]
    team_cfg = (
        config.get("workflow", {}).get("team", {})
        if isinstance(config.get("workflow"), dict)
        else {}
    )
    lead_only_completion = bool(team_cfg.get("lead_only_completion", False))
    allow_dev_bug_draft = bool(team_cfg.get("allow_dev_bug_draft", False))

    try:
        resolution = resolve_active_developer(paths, explicit_dev=explicit_dev, env=env)
    except TeamError as exc:
        resolution = DeveloperResolution(
            resolved=False,
            member=None,
            source="none",
            hint=str(exc),
        )

    actor = resolution.member if resolution.resolved else None
    is_lead = actor is not None and actor.role == "lead"

    rm_data = roadmap_data
    if rm_data is None and paths.roadmap_yaml_file.is_file():
        try:
            loaded = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                rm_data = loaded
        except (OSError, yaml.YAMLError):
            rm_data = None

    authorized_specs: list[str] = []
    if actor is not None and isinstance(rm_data, dict):
        for phase in rm_data.get("phases", []) or []:
            if not isinstance(phase, dict):
                continue
            for spec in phase.get("specs", []) or []:
                if not isinstance(spec, dict):
                    continue
                sid = str(spec.get("id", "")).strip()
                st = str(spec.get("status", "PLANNED")).strip().upper()
                if not sid or st in _TERMINAL_SPEC_STATUSES:
                    continue
                if is_lead or get_spec_owner(paths, sid, roadmap_data=rm_data) == actor.id:
                    authorized_specs.append(sid)

    return {
        "active_developer": resolution.to_dict(),
        "leads": leads,
        "roster_error": roster_error,
        "permissions": {
            "resolved": actor is not None,
            "role": actor.role if actor is not None else None,
            "is_lead": is_lead,
            "can_manage_team": is_lead or (not leads),
            "can_create_features": is_lead,
            "can_create_bug_draft": is_lead or (actor is not None and allow_dev_bug_draft),
            "can_assign_features": is_lead,
            "can_approve_artifacts": is_lead,
            "can_complete_own_specs": is_lead or (actor is not None and not lead_only_completion),
            "can_use_force": is_lead,
        },
        "authorized_specs": authorized_specs,
    }
