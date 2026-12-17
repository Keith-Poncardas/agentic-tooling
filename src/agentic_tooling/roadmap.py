"""Development Roadmap (`roadmap.yaml`) validation, transitions, rollups, and `ROADMAP.md` rendering."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import yaml

from agentic_tooling.frontmatter import (
    compute_current_upstream_hashes,
    parse_frontmatter,
    render_frontmatter,
)
from agentic_tooling.git_utils import ensure_spec_branch, inspect_git_repo, start_work_branch
from agentic_tooling.paths import ProjectPaths

VALID_SPEC_STATUSES: tuple[str, ...] = (
    "PLANNED",
    "IN PROGRESS",
    "IMPLEMENTED",
    "PENDING INTEGRATION",
    "INTEGRATION COMPLETED",
    "BLOCKED",
    "SUPERSEDED",
)

COMPLETED_SPEC_STATUSES: frozenset[str] = frozenset({"IMPLEMENTED", "INTEGRATION COMPLETED"})

VALID_SPEC_KINDS: tuple[str, ...] = ("spec", "feature", "fix")
VALID_SPEC_ORIGINS: tuple[str, ...] = ("sdd", "baseline")
VALID_SPEC_PRIORITIES: tuple[str, ...] = ("critical", "high", "medium", "low")
PRIORITY_RANK: dict[str, int] = {"critical": 0, "high": 1, "medium": 2, "low": 3}
VALID_SPEC_COORDINATION: tuple[str, ...] = ("independent", "coordinated")

_FEAT_ID_RE = re.compile(r"^FEAT-(\d+)$", re.IGNORECASE)
_FIX_ID_RE = re.compile(r"^FIX-(\d+)$", re.IGNORECASE)
_OWNER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")

_UNCHECKED_BOX_RE = re.compile(r"^\s*[-*]\s+\[\s\]", re.MULTILINE)
_CHECKED_BOX_RE = re.compile(r"^\s*[-*]\s+\[[xX]\]", re.MULTILINE)


class RoadmapError(ValueError):
    """Raised when `roadmap.yaml` violates schema, dependency, or transition rules."""


@dataclass(frozen=True)
class TransitionResult:
    spec_id: str
    status: str
    phase_id: str
    phase_status: str
    spec_dir: str | None = None
    git_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "spec_status": self.status,
            "phase_id": self.phase_id,
            "phase_status": self.phase_status,
            "spec_dir": self.spec_dir,
            "git_message": self.git_message,
        }


def load_roadmap(paths: ProjectPaths) -> dict[str, Any]:
    """Load `docs/roadmap/roadmap.yaml`."""
    if not paths.roadmap_yaml_file.is_file():
        raise RoadmapError(
            f"Roadmap file not found: {paths.roadmap_yaml_file}. Run /agentic-roadmap first."
        )
    raw = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise RoadmapError("docs/roadmap/roadmap.yaml must be a YAML mapping.")
    return raw


def normalize_spec_priority(raw: str | None) -> str:
    """Validate and normalize an optional spec priority (`critical|high|medium|low`)."""
    if raw is None:
        return ""
    clean = str(raw).strip().lower()
    if not clean:
        return ""
    if clean not in VALID_SPEC_PRIORITIES:
        raise RoadmapError(
            f"Invalid priority '{raw}'. Allowed: {', '.join(VALID_SPEC_PRIORITIES)}"
        )
    return clean


def normalize_spec_coordination(raw: str | None) -> str:
    """Validate and normalize an optional spec coordination mode (`independent|coordinated`)."""
    if raw is None:
        return ""
    clean = str(raw).strip().lower()
    if not clean:
        return ""
    if clean not in VALID_SPEC_COORDINATION:
        raise RoadmapError(
            f"Invalid coordination '{raw}'. Allowed: {', '.join(VALID_SPEC_COORDINATION)}"
        )
    return clean


def resolve_spec_coordination(
    spec: dict[str, Any],
    assignment: Any | None = None,
) -> tuple[str, bool]:
    """Return effective `(coordination_mode, parallelizable)` for a roadmap specification."""
    raw_coord = spec.get("coordination")
    explicit_coord = (
        str(raw_coord).strip().lower()
        if raw_coord is not None and str(raw_coord).strip()
        else ""
    )
    raw_par = spec.get("parallelizable")
    explicit_parallel = raw_par if isinstance(raw_par, bool) else None

    has_signals = bool(spec.get("depends_on")) or bool(spec.get("conflict_risks")) or bool(
        str(spec.get("coordination_notes") or "").strip()
    )
    if assignment is not None:
        has_signals = has_signals or any(
            bool(getattr(assignment, attr, None))
            for attr in (
                "consumes_contracts",
                "provides_contracts",
                "shared_resources_used",
                "integration_points",
            )
        )

    if explicit_coord in VALID_SPEC_COORDINATION:
        mode = explicit_coord
    elif explicit_parallel is True:
        mode = "independent"
    elif explicit_parallel is False:
        mode = "coordinated"
    else:
        mode = "coordinated" if has_signals else "independent"

    parallelizable = (
        explicit_parallel if explicit_parallel is not None else (mode == "independent")
    )
    return mode, parallelizable


def detect_concurrent_conflict_risks(
    data: dict[str, Any],
    assignments: dict[str, Any],
) -> dict[str, list[str]]:
    """Combine explicit `conflict_risks` with deterministic concurrent boundary/resource signals."""
    from agentic_tooling.team_boundaries import paths_overlap

    active_specs: list[tuple[str, dict[str, Any], Any | None, str]] = []
    risks_by_spec: dict[str, list[str]] = {}

    for phase in data.get("phases", []):
        for spec in phase.get("specs", []):
            sid = str(spec.get("id", "")).strip()
            if not sid:
                continue
            explicit = [
                str(r).strip() for r in (spec.get("conflict_risks") or []) if str(r).strip()
            ]
            risks_by_spec[sid] = list(explicit)
            st = str(spec.get("status", "PLANNED")).strip().upper()
            if st in {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}:
                continue
            assign = assignments.get(sid)
            owner = (
                assign.owner
                if assign is not None and getattr(assign, "owner", "")
                else str(spec.get("owner") or "").strip().lower()
            )
            active_specs.append((sid, spec, assign, owner))

    def _add_risk(sid: str, note: str) -> None:
        bucket = risks_by_spec.setdefault(sid, [])
        if note not in bucket:
            bucket.append(note)

    for idx, (sid_a, _, assign_a, owner_a) in enumerate(active_specs):
        if assign_a is None:
            continue
        paths_a = list(getattr(assign_a, "owned_paths", []) or [])
        shared_a = set(getattr(assign_a, "shared_resources_used", []) or [])
        db_a = {s.lower() for s in (getattr(assign_a, "db_schemas", []) or [])}
        mod_a = str(getattr(assign_a, "module", "") or "").strip().lower()

        for sid_b, _, assign_b, owner_b in active_specs[idx + 1 :]:
            if assign_b is None:
                continue
            paths_b = list(getattr(assign_b, "owned_paths", []) or [])
            shared_b = set(getattr(assign_b, "shared_resources_used", []) or [])
            db_b = {s.lower() for s in (getattr(assign_b, "db_schemas", []) or [])}
            mod_b = str(getattr(assign_b, "module", "") or "").strip().lower()

            other_a = f"{sid_b} ({owner_b or 'unassigned'})"
            other_b = f"{sid_a} ({owner_a or 'unassigned'})"

            # Overlapping owned path globs across concurrent active specs
            for pa in paths_a:
                for pb in paths_b:
                    if paths_overlap(pa, pb):
                        _add_risk(
                            sid_a,
                            f"Overlapping owned paths with {other_a}: `{pa}` <-> `{pb}`",
                        )
                        _add_risk(
                            sid_b,
                            f"Overlapping owned paths with {other_b}: `{pb}` <-> `{pa}`",
                        )
                        break

            # Shared resources consumed concurrently
            for res_id in sorted(shared_a & shared_b):
                _add_risk(
                    sid_a,
                    f"Shares resource `{res_id}` concurrently with {other_a}",
                )
                _add_risk(
                    sid_b,
                    f"Shares resource `{res_id}` concurrently with {other_b}",
                )

            # Shared DB schemas across concurrent active specs
            for schema in sorted(db_a & db_b):
                _add_risk(
                    sid_a,
                    f"Concurrent DB schema `{schema}` access with {other_a}",
                )
                _add_risk(
                    sid_b,
                    f"Concurrent DB schema `{schema}` access with {other_b}",
                )

            # Same module assigned to distinct owners concurrently
            if mod_a and mod_a == mod_b and owner_a and owner_b and owner_a != owner_b:
                _add_risk(
                    sid_a,
                    f"Concurrent work in module `{mod_a}` with {other_a}",
                )
                _add_risk(
                    sid_b,
                    f"Concurrent work in module `{mod_a}` with {other_b}",
                )

    return risks_by_spec


def _build_team_render_context(
    paths: ProjectPaths,
    data: dict[str, Any],
    config: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    resolved_cfg = _resolve_optional_config(paths, config)
    if resolved_cfg is None:
        return None
    mode = str(resolved_cfg.get("workflow", {}).get("mode", "individual")).strip().lower()
    if mode != "team":
        return None

    from agentic_tooling.team import TeamError, list_members
    from agentic_tooling.team_boundaries import load_feature_assignments

    try:
        members = list_members(paths)
    except TeamError:
        members = []
    try:
        assignments = load_feature_assignments(paths)
    except TeamError:
        assignments = {}

    conflict_map = detect_concurrent_conflict_risks(data, assignments)
    preset = str(resolved_cfg.get("workflow", {}).get("team", {}).get("preset", "lite"))
    return {
        "preset": preset,
        "members": members,
        "assignments": assignments,
        "conflict_map": conflict_map,
    }


def save_roadmap(
    paths: ProjectPaths,
    data: dict[str, Any],
    *,
    config: dict[str, Any] | None = None,
) -> None:
    """Validate, roll up phase statuses, save `roadmap.yaml`, and regenerate `ROADMAP.md`."""
    apply_phase_rollups(data)
    validate_roadmap_data(data)
    paths.roadmap_yaml_file.parent.mkdir(parents=True, exist_ok=True)
    paths.roadmap_yaml_file.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
        newline="\n",
    )
    team_context = _build_team_render_context(paths, data, config=config)
    paths.roadmap_md_file.write_text(
        render_roadmap_markdown(data, team_context=team_context),
        encoding="utf-8",
        newline="\n",
    )


def sync_roadmap_owner(
    paths: ProjectPaths,
    config: dict[str, Any] | None,
    spec_id: str,
    owner: str | None,
) -> bool:
    """Synchronize `spec.owner` in `docs/roadmap/roadmap.yaml` and re-render `ROADMAP.md`."""
    if not paths.roadmap_yaml_file.is_file():
        return False
    clean_id = spec_id.strip()
    if not clean_id:
        return False
    data = load_roadmap(paths)
    index = _index_specs(data)
    if clean_id not in index:
        return False
    _, spec = index[clean_id]
    clean_owner = str(owner or "").strip().lower()
    if clean_owner:
        spec["owner"] = clean_owner
    else:
        spec.pop("owner", None)
    save_roadmap(paths, data, config=config)
    return True


def validate_roadmap_data(
    data: dict[str, Any],
    *,
    known_members: set[str] | None = None,
) -> list[str]:
    """Validate phases, unique spec IDs, statuses, collaborative fields, dependency existence, and DAG acyclicity."""
    if not isinstance(data, dict):
        raise RoadmapError("Roadmap root must be a mapping.")
    phases = data.get("phases")
    if not isinstance(phases, list):
        raise RoadmapError("'phases' must be a list.")

    seen_ids: set[str] = set()
    spec_deps: dict[str, list[str]] = {}

    for p_idx, phase in enumerate(phases):
        if not isinstance(phase, dict):
            raise RoadmapError(f"Phase at index {p_idx} must be a mapping.")
        if not phase.get("id") or not phase.get("title"):
            raise RoadmapError(f"Phase at index {p_idx} requires 'id' and 'title'.")
        specs = phase.get("specs", [])
        if not isinstance(specs, list):
            raise RoadmapError(f"Phase '{phase['id']}' 'specs' must be a list.")

        for s_idx, spec in enumerate(specs):
            if not isinstance(spec, dict):
                raise RoadmapError(
                    f"Spec at index {s_idx} in phase '{phase['id']}' must be a mapping."
                )
            spec_id = str(spec.get("id", "")).strip()
            if not spec_id:
                raise RoadmapError(f"Spec at index {s_idx} in phase '{phase['id']}' missing 'id'.")
            if spec_id in seen_ids:
                raise RoadmapError(f"Duplicate specification ID '{spec_id}'.")
            seen_ids.add(spec_id)

            if not spec.get("title"):
                raise RoadmapError(f"Spec '{spec_id}' missing 'title'.")
            raw_kind = spec.get("kind")
            if raw_kind is not None:
                kind = str(raw_kind).strip().lower()
                if kind not in VALID_SPEC_KINDS:
                    raise RoadmapError(
                        f"Spec '{spec_id}' has invalid kind '{raw_kind}'. "
                        f"Allowed: {', '.join(VALID_SPEC_KINDS)}"
                    )
            raw_origin = spec.get("origin")
            if raw_origin is not None:
                origin = str(raw_origin).strip().lower()
                if origin not in VALID_SPEC_ORIGINS:
                    raise RoadmapError(
                        f"Spec '{spec_id}' has invalid origin '{raw_origin}'. "
                        f"Allowed: {', '.join(VALID_SPEC_ORIGINS)}"
                    )
            evidence = spec.get("evidence")
            if evidence is not None and (
                not isinstance(evidence, list)
                or not all(isinstance(item, str) for item in evidence)
            ):
                raise RoadmapError(f"Spec '{spec_id}' 'evidence' must be a list of strings.")
            raw_owner = spec.get("owner")
            if raw_owner is not None:
                if not isinstance(raw_owner, str):
                    raise RoadmapError(f"Spec '{spec_id}' 'owner' must be a string member ID.")
                norm_owner = raw_owner.strip().lower()
                if norm_owner:
                    if not _OWNER_ID_RE.match(norm_owner):
                        raise RoadmapError(
                            f"Spec '{spec_id}' has invalid owner '{raw_owner}'. "
                            "Use a lowercase member ID (letters, digits, '-' or '_')."
                        )
                    if known_members and norm_owner not in known_members:
                        avail = ", ".join(sorted(known_members))
                        raise RoadmapError(
                            f"Spec '{spec_id}' owner '{norm_owner}' is not in docs/team/roster.yaml "
                            f"(available: {avail})."
                        )
            raw_priority = spec.get("priority")
            if raw_priority is not None:
                if not isinstance(raw_priority, str):
                    raise RoadmapError(
                        f"Spec '{spec_id}' 'priority' must be a string "
                        f"({', '.join(VALID_SPEC_PRIORITIES)})."
                    )
                normalize_spec_priority(raw_priority)
            raw_coord = spec.get("coordination")
            if raw_coord is not None:
                if not isinstance(raw_coord, str):
                    raise RoadmapError(
                        f"Spec '{spec_id}' 'coordination' must be a string "
                        f"({', '.join(VALID_SPEC_COORDINATION)})."
                    )
                normalize_spec_coordination(raw_coord)
            raw_parallel = spec.get("parallelizable")
            if raw_parallel is not None and not isinstance(raw_parallel, bool):
                raise RoadmapError(
                    f"Spec '{spec_id}' 'parallelizable' must be a boolean (true or false)."
                )
            raw_coord_notes = spec.get("coordination_notes")
            if raw_coord_notes is not None and not isinstance(raw_coord_notes, str):
                raise RoadmapError(f"Spec '{spec_id}' 'coordination_notes' must be a string.")
            raw_risks = spec.get("conflict_risks")
            if raw_risks is not None and (
                not isinstance(raw_risks, list)
                or not all(isinstance(item, str) for item in raw_risks)
            ):
                raise RoadmapError(
                    f"Spec '{spec_id}' 'conflict_risks' must be a list of strings."
                )
            status = str(spec.get("status", "PLANNED")).strip().upper()
            if status not in VALID_SPEC_STATUSES:
                raise RoadmapError(
                    f"Spec '{spec_id}' has invalid status '{status}'. "
                    f"Allowed: {', '.join(VALID_SPEC_STATUSES)}"
                )
            deps = spec.get("depends_on", [])
            if not isinstance(deps, list):
                raise RoadmapError(f"Spec '{spec_id}' 'depends_on' must be a list.")
            spec_deps[spec_id] = [str(d).strip() for d in deps if str(d).strip()]

    # Verify dependency targets exist
    for spec_id, deps in spec_deps.items():
        for dep in deps:
            if dep == spec_id:
                raise RoadmapError(f"Spec '{spec_id}' cannot depend on itself.")
            if dep not in seen_ids:
                raise RoadmapError(f"Spec '{spec_id}' depends on unknown spec '{dep}'.")

    # Verify DAG acyclicity (DFS 3-color)
    color: dict[str, int] = {sid: 0 for sid in seen_ids}  # 0=white, 1=gray, 2=black

    def dfs(node: str, trail: list[str]) -> None:
        color[node] = 1
        for dep in spec_deps[node]:
            if color[dep] == 1:
                cycle = " -> ".join([*trail, dep])
                raise RoadmapError(f"Circular specification dependency detected: {cycle}")
            if color[dep] == 0:
                dfs(dep, [*trail, dep])
        color[node] = 2

    for sid in seen_ids:
        if color[sid] == 0:
            dfs(sid, [sid])

    return list(seen_ids)


def compute_phase_status(specs: list[dict[str, Any]]) -> str:
    """Roll up phase status from its non-SUPERSEDED specifications."""
    active = [s for s in specs if str(s.get("status", "PLANNED")).upper() != "SUPERSEDED"]
    if not active:
        return "SUPERSEDED" if specs else "PLANNED"
    statuses = [str(s.get("status", "PLANNED")).upper() for s in active]
    if all(st in COMPLETED_SPEC_STATUSES for st in statuses):
        return "IMPLEMENTED"
    if any(st in {"IN PROGRESS", "PENDING INTEGRATION"} for st in statuses):
        return "IN PROGRESS"
    if any(st == "BLOCKED" for st in statuses):
        return "BLOCKED"
    if any(st in COMPLETED_SPEC_STATUSES for st in statuses):
        return "IN PROGRESS"
    return "PLANNED"


def apply_phase_rollups(data: dict[str, Any]) -> None:
    """Update every phase's `status` field based on its specs."""
    for phase in data.get("phases", []):
        if isinstance(phase, dict):
            phase["status"] = compute_phase_status(phase.get("specs", []))


def _index_specs(data: dict[str, Any]) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    index: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for phase in data.get("phases", []):
        for spec in phase.get("specs", []):
            index[str(spec["id"])] = (phase, spec)
    return index


def get_eligible_specs(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Return all `PLANNED` specs whose `depends_on` are completed, priority-ordered within each phase."""
    validate_roadmap_data(data)
    index = _index_specs(data)
    eligible: list[dict[str, Any]] = []
    for phase in data.get("phases", []):
        phase_ready: list[dict[str, Any]] = []
        for spec in phase.get("specs", []):
            if str(spec.get("status", "PLANNED")).upper() != "PLANNED":
                continue
            deps = spec.get("depends_on", []) or []
            if all(
                str(index[d][1].get("status", "")).upper() in COMPLETED_SPEC_STATUSES
                for d in deps
            ):
                phase_ready.append(
                    {
                        "phase_id": phase["id"],
                        "phase_title": phase["title"],
                        **spec,
                    }
                )
        phase_ready.sort(
            key=lambda s: PRIORITY_RANK.get(str(s.get("priority") or "").strip().lower(), 4)
        )
        eligible.extend(phase_ready)
    return eligible


def get_next_eligible_spec(data: dict[str, Any]) -> dict[str, Any] | None:
    """Return the first `PLANNED` spec whose `depends_on` are all `IMPLEMENTED`."""
    eligible = get_eligible_specs(data)
    return eligible[0] if eligible else None


def get_team_next_work(
    paths: ProjectPaths,
    config: dict[str, Any],
    *,
    explicit_dev: str | None = None,
    roadmap_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build role- and authorization-filtered actionable next specs for Team Mode."""
    from agentic_tooling import EXIT_OK, EXIT_WARN
    from agentic_tooling.team import TeamError, list_members, resolve_active_developer
    from agentic_tooling.team_boundaries import load_feature_assignments
    from agentic_tooling.team_guards import analyze_feature_dependencies

    data = roadmap_data if roadmap_data is not None else load_roadmap(paths)
    validate_roadmap_data(data)

    resolution = resolve_active_developer(paths, explicit_dev=explicit_dev)
    if not resolution.resolved or resolution.member is None:
        return {
            "mode": "team",
            "resolved": False,
            "exit_code": EXIT_WARN,
            "active_developer": resolution.to_dict(),
            "role": None,
            "is_lead": False,
            "next": None,
            "eligible": [],
            "lead_own_eligible": [],
            "in_progress_owned": [],
            "blocked_owned": [],
            "unassigned_backlog": [],
            "hint": resolution.hint
            or "Set git config user.email, ATOOL_DEVELOPER, or pass --dev <member-id> to view authorized work.",
        }

    actor = resolution.member
    is_lead = actor.role == "lead"
    members = list_members(paths)
    role_by_id = {m.id: m.role for m in members}
    assignments = load_feature_assignments(paths)
    conflict_map = detect_concurrent_conflict_risks(data, assignments)

    team_eligible: list[dict[str, Any]] = []
    lead_own_eligible: list[dict[str, Any]] = []
    dev_own_eligible: list[dict[str, Any]] = []
    in_progress_owned: list[dict[str, Any]] = []
    blocked_owned: list[dict[str, Any]] = []
    unassigned_backlog: list[dict[str, Any]] = []

    for phase in data.get("phases", []):
        phase_id = str(phase.get("id", ""))
        phase_title = str(phase.get("title", ""))
        phase_specs = list(phase.get("specs", []))
        phase_specs.sort(
            key=lambda s: PRIORITY_RANK.get(str(s.get("priority") or "").strip().lower(), 4)
        )
        for spec in phase_specs:
            sid = str(spec.get("id", "")).strip()
            st = str(spec.get("status", "PLANNED")).strip().upper()
            if st in {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}:
                continue

            assign = assignments.get(sid)
            owner = (
                assign.owner
                if assign is not None and assign.owner
                else str(spec.get("owner") or "").strip().lower()
            )
            priority = str(spec.get("priority") or "").strip().lower()
            coord_mode, parallelizable = resolve_spec_coordination(spec, assign)
            coord_notes = str(spec.get("coordination_notes") or "").strip()
            risks = list(conflict_map.get(sid, []))

            can_start = False
            blocking_reasons: list[str] = []
            if st == "PLANNED":
                try:
                    dep_rep = analyze_feature_dependencies(
                        paths, config, sid, roadmap_data=data
                    )
                    can_start = dep_rep.can_start
                    for d in dep_rep.dependencies:
                        if d.mode == "blocked" and d.blocking_reason:
                            blocking_reasons.append(d.blocking_reason)
                    for cid in dep_rep.missing_contracts:
                        blocking_reasons.append(f"Missing contract '{cid}'")
                    for cid in dep_rep.unapproved_contracts:
                        blocking_reasons.append(f"Unapproved contract '{cid}'")
                    for fs in dep_rep.missing_foundation_specs:
                        blocking_reasons.append(
                            f"Shared '{fs['resource_id']}' waiting on {fs['foundation_spec']} ({fs['status']})"
                        )
                except TeamError as exc:
                    can_start = False
                    blocking_reasons.append(str(exc))
            elif st == "BLOCKED" and spec.get("blocked_reason"):
                blocking_reasons.append(str(spec["blocked_reason"]))

            entry: dict[str, Any] = {
                "id": sid,
                "phase_id": phase_id,
                "phase_title": phase_title,
                "title": str(spec.get("title", "")),
                "objective": str(spec.get("objective", "")),
                "status": st,
                "owner": owner or None,
                "owner_role": role_by_id.get(owner) if owner else None,
                "priority": priority or None,
                "coordination": coord_mode,
                "parallelizable": parallelizable,
                "coordination_notes": coord_notes or None,
                "conflict_risks": risks,
                "depends_on": [str(d).strip() for d in (spec.get("depends_on") or []) if str(d).strip()],
                "can_start": can_start,
                "blocking_reasons": blocking_reasons,
            }

            if not owner:
                unassigned_backlog.append(entry)

            if owner == actor.id:
                if st == "IN PROGRESS":
                    in_progress_owned.append(entry)
                elif st == "BLOCKED" or (st == "PLANNED" and not can_start):
                    blocked_owned.append(entry)

            if st == "PLANNED" and can_start:
                team_eligible.append(entry)
                if owner == actor.id:
                    if is_lead:
                        lead_own_eligible.append(entry)
                    else:
                        dev_own_eligible.append(entry)

    if is_lead:
        next_item = (
            lead_own_eligible[0]
            if lead_own_eligible
            else (team_eligible[0] if team_eligible else None)
        )
        return {
            "mode": "team",
            "resolved": True,
            "exit_code": EXIT_OK,
            "active_developer": resolution.to_dict(),
            "role": actor.role,
            "is_lead": True,
            "next": next_item,
            "eligible": team_eligible,
            "lead_own_eligible": lead_own_eligible,
            "in_progress_owned": in_progress_owned,
            "blocked_owned": blocked_owned,
            "unassigned_backlog": unassigned_backlog,
            "hint": "",
        }

    next_item = dev_own_eligible[0] if dev_own_eligible else None
    hint = ""
    if next_item is None:
        if in_progress_owned:
            hint = f"You already have active spec(s): {', '.join(s['id'] for s in in_progress_owned)}."
        elif blocked_owned:
            hint = "Your assigned spec(s) are currently waiting on upstream dependencies or contracts."
        else:
            hint = (
                f"No PLANNED specifications are currently assigned to '{actor.id}'. "
                "Ask a Lead Developer to assign features via 'atool team assign'."
            )
    return {
        "mode": "team",
        "resolved": True,
        "exit_code": EXIT_OK,
        "active_developer": resolution.to_dict(),
        "role": actor.role,
        "is_lead": False,
        "next": next_item,
        "eligible": dev_own_eligible,
        "lead_own_eligible": [],
        "in_progress_owned": in_progress_owned,
        "blocked_owned": blocked_owned,
        "unassigned_backlog": [],
        "hint": hint,
    }


def _spec_kind(spec: dict[str, Any]) -> str:
    raw = str(spec.get("kind", "") or "").strip().lower()
    if raw in VALID_SPEC_KINDS:
        return raw
    sid = str(spec.get("id", "")).strip().upper()
    if sid.startswith("FIX-"):
        return "fix"
    if sid.startswith("FEAT-"):
        return "feature"
    return "spec"


def _is_fix_spec(spec: dict[str, Any]) -> bool:
    return _spec_kind(spec) == "fix"


def next_change_id(data: dict[str, Any], kind: str) -> str:
    """Allocate the next sequential `FEAT-NNN` or `FIX-NNN` identifier."""
    norm_kind = kind.strip().lower()
    if norm_kind == "feature":
        pattern, prefix = _FEAT_ID_RE, "FEAT"
    elif norm_kind == "fix":
        pattern, prefix = _FIX_ID_RE, "FIX"
    else:
        raise RoadmapError(f"Unsupported change kind '{kind}'. Expected 'feature' or 'fix'.")

    highest = 0
    for phase in data.get("phases", []):
        for spec in phase.get("specs", []):
            match = pattern.match(str(spec.get("id", "")).strip())
            if match:
                highest = max(highest, int(match.group(1)))
    return f"{prefix}-{highest + 1:03d}"


def bootstrap_roadmap(paths: ProjectPaths, config: dict[str, Any]) -> dict[str, Any]:
    """Create a clean initial `roadmap.yaml` structure for brownfield Day-2 usage."""
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    upstream = compute_current_upstream_hashes(paths, config)
    return {
        "metadata": {
            "artifact": "roadmap",
            "status": "approved",
            "version": 1,
            "updated_at": now,
            "upstream_hashes": upstream,
        },
        "phases": [],
    }


def add_change_spec(
    paths: ProjectPaths,
    config: dict[str, Any],
    kind: str,
    title: str,
    objective: str = "",
    phase_id: str | None = None,
    phase_title: str | None = None,
    phase_milestone: str | None = None,
    depends_on: list[str] | None = None,
    acceptance_criteria: list[str] | None = None,
    owner: str | None = None,
    priority: str | None = None,
    coordination: str | None = None,
    parallelizable: bool | None = None,
    coordination_notes: str | None = None,
    conflict_risks: list[str] | None = None,
    start: bool = False,
    allow_parallel: bool = False,
) -> TransitionResult:
    """Register a Day-2 feature (`FEAT-NNN`) or bug fix (`FIX-NNN`) in `roadmap.yaml`."""
    norm_kind = kind.strip().lower()
    if norm_kind not in {"feature", "fix"}:
        raise RoadmapError(f"Invalid change kind '{kind}'. Choose 'feature' or 'fix'.")
    clean_title = title.strip()
    if not clean_title:
        raise RoadmapError("A non-empty --title is required.")

    clean_owner = str(owner or "").strip().lower()
    if clean_owner and not _OWNER_ID_RE.match(clean_owner):
        raise RoadmapError(
            f"Invalid --owner '{owner}'. Use a lowercase member ID (letters, digits, '-' or '_')."
        )
    clean_priority = normalize_spec_priority(priority)
    clean_coord = normalize_spec_coordination(coordination)
    clean_coord_notes = str(coordination_notes or "").strip()
    clean_risks = [str(r).strip() for r in (conflict_risks or []) if str(r).strip()]

    from agentic_tooling.team_auth import require_authorized

    auth_action = "roadmap.create_feature" if norm_kind == "feature" else "roadmap.create_fix"
    require_authorized(paths, config, action=auth_action, start=start)

    team_mode = str(config.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"
    if team_mode and clean_owner:
        from agentic_tooling.team import list_members

        member_ids = {m.id for m in list_members(paths)}
        if clean_owner not in member_ids:
            avail = ", ".join(sorted(member_ids)) or "none"
            raise RoadmapError(
                f"Owner '{clean_owner}' is not in docs/team/roster.yaml (available: {avail})."
            )

    if paths.roadmap_yaml_file.is_file():
        data = load_roadmap(paths)
        validate_roadmap_data(data)
    else:
        data = bootstrap_roadmap(paths, config)

    phases = data.setdefault("phases", [])
    target_phase: dict[str, Any] | None = None
    if phase_id:
        clean_phase_id = phase_id.strip()
        for phase in phases:
            if str(phase.get("id", "")).strip() == clean_phase_id:
                target_phase = phase
                break
        if target_phase is None:
            clean_phase_title = (phase_title or "").strip()
            if not clean_phase_title:
                raise RoadmapError(
                    f"Phase '{clean_phase_id}' not found in roadmap. "
                    "Pass --phase-title to create a new named phase."
                )
            target_phase = {
                "id": clean_phase_id,
                "title": clean_phase_title,
                "milestone": (phase_milestone or "").strip()
                or f"Deliver {clean_phase_title} specifications.",
                "status": "PLANNED",
                "specs": [],
            }
            phases.append(target_phase)
    else:
        default_id = "FEATURES" if norm_kind == "feature" else "FIXES"
        default_title = (
            "Post-MVP Features & Enhancements"
            if norm_kind == "feature"
            else "Bug Fixes & Maintenance"
        )
        default_milestone = (
            "Incremental context-anchored product features."
            if norm_kind == "feature"
            else "Verified bug fixes and regression safeguards."
        )
        for phase in phases:
            if str(phase.get("id", "")).strip() == default_id:
                target_phase = phase
                break
        if target_phase is None:
            target_phase = {
                "id": default_id,
                "title": default_title,
                "milestone": default_milestone,
                "status": "PLANNED",
                "specs": [],
            }
            phases.append(target_phase)

    spec_id = next_change_id(data, norm_kind)
    slug = _slugify(clean_title)
    clean_deps = [d.strip() for d in (depends_on or []) if d.strip()]
    clean_criteria = [c.strip() for c in (acceptance_criteria or []) if c.strip()]

    entry: dict[str, Any] = {
        "id": spec_id,
        "kind": norm_kind,
        "slug": slug,
        "title": clean_title,
        "objective": objective.strip() or clean_title,
        "depends_on": clean_deps,
        "status": "PLANNED",
    }
    if clean_owner:
        entry["owner"] = clean_owner
    if clean_priority:
        entry["priority"] = clean_priority
    if clean_coord:
        entry["coordination"] = clean_coord
    if parallelizable is not None:
        entry["parallelizable"] = parallelizable
    if clean_coord_notes:
        entry["coordination_notes"] = clean_coord_notes
    if clean_risks:
        entry["conflict_risks"] = clean_risks
    if clean_criteria:
        entry["acceptance_criteria"] = clean_criteria

    target_phase.setdefault("specs", []).append(entry)
    save_roadmap(paths, data, config=config)

    if team_mode and clean_owner:
        from agentic_tooling.team_boundaries import (
            FeatureAssignment,
            feature_assignment_path,
            save_feature_assignment,
        )

        if not feature_assignment_path(paths, spec_id).is_file():
            save_feature_assignment(
                paths,
                FeatureAssignment(spec_id=spec_id, owner=clean_owner),
            )
            save_roadmap(paths, data, config=config)

    if start:
        return start_spec(
            paths,
            config,
            spec_id=spec_id,
            allow_parallel=allow_parallel,
        )

    return TransitionResult(
        spec_id=spec_id,
        status=entry["status"],
        phase_id=str(target_phase["id"]),
        phase_status=str(target_phase["status"]),
    )


def sync_roadmap_upstream_hashes(
    paths: ProjectPaths,
    config: dict[str, Any],
    include_active_specs: bool = False,
) -> dict[str, Any]:
    """Re-baseline `roadmap.yaml` (and optionally active specs) to current upstream doc hashes."""
    from agentic_tooling.team_auth import require_authorized

    require_authorized(paths, config, action="roadmap.sync_hashes")
    data = load_roadmap(paths)
    validate_roadmap_data(data)

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    upstream = compute_current_upstream_hashes(paths, config)
    meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    meta.setdefault("artifact", "roadmap")
    meta.setdefault("status", "approved")
    meta.setdefault("version", 1)
    meta["updated_at"] = now
    meta["upstream_hashes"] = upstream
    data["metadata"] = meta

    save_roadmap(paths, data, config=config)
    updated_files = [paths.roadmap_yaml_file.relative_to(paths.root).as_posix()]

    if include_active_specs:
        for phase in data.get("phases", []):
            for spec in phase.get("specs", []):
                status = str(spec.get("status", "PLANNED")).upper()
                if status in {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}:
                    continue
                sid = str(spec["id"])
                spec_dir = paths.find_spec_dir(sid)
                if spec_dir is None:
                    continue
                for filename in ("spec.md", "fix.md"):
                    doc_path = spec_dir / filename
                    if not doc_path.is_file():
                        continue
                    doc_meta, body = parse_frontmatter(doc_path.read_text(encoding="utf-8"))
                    if not doc_meta:
                        continue
                    doc_meta["updated_at"] = now
                    if upstream:
                        doc_meta["upstream_hashes"] = upstream
                    doc_path.write_text(
                        render_frontmatter(doc_meta, body), encoding="utf-8", newline="\n"
                    )
                    updated_files.append(doc_path.relative_to(paths.root).as_posix())

    return {
        "updated_files": updated_files,
        "upstream_hashes": upstream,
        "updated_at": now,
    }


def start_spec(
    paths: ProjectPaths,
    config: dict[str, Any],
    spec_id: str,
    allow_parallel: bool = False,
    force: bool = False,
) -> TransitionResult:
    """Transition a specification to `IN PROGRESS`, validating dependencies and sequential lock."""
    data = load_roadmap(paths)
    validate_roadmap_data(data)
    index = _index_specs(data)
    if spec_id not in index:
        raise RoadmapError(f"Specification '{spec_id}' not found in roadmap.")

    phase, spec = index[spec_id]
    from agentic_tooling.team_auth import require_authorized

    require_authorized(
        paths,
        config,
        action="spec.start",
        spec_id=spec_id,
        force=force,
        roadmap_data=data,
    )
    current_status = str(spec.get("status", "PLANNED")).upper()
    if current_status in COMPLETED_SPEC_STATUSES:
        raise RoadmapError(f"Spec '{spec_id}' is already {current_status}.")
    if current_status == "PENDING INTEGRATION":
        raise RoadmapError(
            f"Spec '{spec_id}' is already verified and PENDING INTEGRATION. "
            f"Run 'atool team integrate {spec_id}' instead."
        )
    if current_status == "SUPERSEDED":
        raise RoadmapError(f"Spec '{spec_id}' is SUPERSEDED and cannot be started.")

    is_fix = _is_fix_spec(spec)
    team_mode = str(config.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"
    team_cfg = config.get("workflow", {}).get("team", {})
    parallel_allowed = allow_parallel or bool(
        config.get("workflow", {}).get("roadmap", {}).get("allow_parallel_specs", False)
    )

    in_progress = [
        sid
        for sid, (_, s) in index.items()
        if sid != spec_id
        and not _is_fix_spec(s)
        and str(s.get("status", "")).upper() == "IN PROGRESS"
    ]

    if not is_fix and not force:
        if team_mode:
            from agentic_tooling.team_boundaries import load_feature_assignments
            from agentic_tooling.team_guards import find_active_boundary_conflicts

            assignments = load_feature_assignments(paths)
            target_assignment = assignments.get(spec_id)
            target_owner = (
                target_assignment.owner
                if target_assignment is not None and target_assignment.owner
                else str(spec.get("owner") or "").strip().lower()
            )
            allow_across = bool(team_cfg.get("allow_parallel_across_owners", True))
            max_per_dev = int(team_cfg.get("max_active_per_developer", 1) or 1)

            if allow_across and target_owner:
                same_owner_active = [
                    sid
                    for sid in in_progress
                    if (
                        (a := assignments.get(sid)) is not None and a.owner == target_owner
                    )
                    or (
                        (assignments.get(sid) is None or not assignments[sid].owner)
                        and str(index[sid][1].get("owner") or "").strip().lower() == target_owner
                    )
                ]
                if not parallel_allowed and len(same_owner_active) >= max_per_dev:
                    raise RoadmapError(
                        f"Developer '{target_owner}' already has {len(same_owner_active)} "
                        f"active spec(s) ({', '.join(same_owner_active)}), reaching "
                        f"max_active_per_developer={max_per_dev}. Complete them first or pass --allow-parallel."
                    )
                conflicts = find_active_boundary_conflicts(paths, spec_id, in_progress)
                if conflicts:
                    raise RoadmapError(
                        f"Cannot start '{spec_id}' in parallel due to active boundary overlap: "
                        + "; ".join(conflicts)
                        + ". Resolve the overlap or pass --force."
                    )
            elif not parallel_allowed and in_progress:
                raise RoadmapError(
                    f"Sequential mode active: spec(s) {', '.join(in_progress)} are already IN PROGRESS. "
                    "Assign distinct owners via 'atool team assign' or pass --allow-parallel."
                )
        elif not parallel_allowed and in_progress:
            raise RoadmapError(
                f"Sequential mode active: spec(s) {', '.join(in_progress)} are already IN PROGRESS. "
                "Complete them first or pass --allow-parallel."
            )

    if not force:
        if team_mode:
            from agentic_tooling.team_guards import analyze_feature_dependencies

            dep_report = analyze_feature_dependencies(paths, config, spec_id, roadmap_data=data)
            if not dep_report.can_start:
                reasons: list[str] = []
                for dep in dep_report.dependencies:
                    if dep.mode == "blocked":
                        reasons.append(dep.blocking_reason)
                if dep_report.missing_contracts:
                    reasons.append(
                        f"missing consumed contract(s): {', '.join(dep_report.missing_contracts)}"
                    )
                if dep_report.unapproved_contracts:
                    reasons.append(
                        f"unapproved consumed contract(s): {', '.join(dep_report.unapproved_contracts)}"
                    )
                if dep_report.missing_foundation_specs:
                    f_desc = ", ".join(
                        f"{item['resource_id']}->{item['foundation_spec']} ({item['status']})"
                        for item in dep_report.missing_foundation_specs
                    )
                    reasons.append(f"incomplete shared foundation spec(s): {f_desc}")
                raise RoadmapError(
                    f"Cannot start '{spec_id}' in Team Mode: "
                    + "; ".join(reasons)
                    + " (or pass --force)."
                )
        else:
            unmet = [
                dep
                for dep in (spec.get("depends_on") or [])
                if str(index[dep][1].get("status", "")).upper() != "IMPLEMENTED"
            ]
            if unmet:
                raise RoadmapError(
                    f"Cannot start '{spec_id}'; unmet dependencies: {', '.join(unmet)}. "
                    "Complete them first or pass --force."
                )

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    spec["status"] = "IN PROGRESS"
    spec["started_at"] = spec.get("started_at") or now
    spec.pop("blocked_reason", None)

    slug = str(spec.get("slug") or _slugify(str(spec.get("title", spec_id))))
    spec["slug"] = slug
    spec_dir = paths.spec_dir(spec_id, slug)
    spec_dir.mkdir(parents=True, exist_ok=True)

    git_message: str | None = None
    git_cfg = config.get("workflow", {}).get("git", {})
    kind = _spec_kind(spec)
    if bool(git_cfg.get("branch_per_spec", False)):
        if bool(git_cfg.get("enabled", False)):
            branch_res = start_work_branch(
                root=paths.root,
                work_type=kind,
                name=f"{spec_id}-{slug}",
                git_config=git_cfg,
            )
            git_message = branch_res.message
        else:
            if kind == "fix":
                prefix = str(git_cfg.get("fix_branch_prefix", "fix/"))
            elif kind == "feature":
                prefix = str(git_cfg.get("feature_branch_prefix", "feature/"))
            else:
                prefix = str(git_cfg.get("branch_prefix", "spec/"))
            git_res = ensure_spec_branch(paths.root, f"{prefix}{spec_id}-{slug}")
            git_message = git_res.message
    elif (
        team_mode
        and bool(git_cfg.get("enabled", False))
        and bool(team_cfg.get("auto_branch_per_feature", True))
    ):
        snap = inspect_git_repo(paths.root, git_cfg)
        if snap.is_repo and snap.has_commits and not snap.is_dirty:
            branch_res = start_work_branch(
                root=paths.root,
                work_type=kind,
                name=f"{spec_id}-{slug}",
                git_config=git_cfg,
            )
            git_message = branch_res.message

    save_roadmap(paths, data, config=config)
    return TransitionResult(
        spec_id=spec_id,
        status=spec["status"],
        phase_id=str(phase["id"]),
        phase_status=str(phase["status"]),
        spec_dir=spec_dir.relative_to(paths.root).as_posix(),
        git_message=git_message,
    )


def _resolve_optional_config(
    paths: ProjectPaths,
    config: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if config is not None:
        return config
    if paths.config_file.is_file():
        from agentic_tooling.config import ConfigError, load_config

        try:
            return load_config(paths.config_file)
        except ConfigError:
            return None
    return None


def block_spec(
    paths: ProjectPaths,
    spec_id: str,
    reason: str,
    config: dict[str, Any] | None = None,
) -> TransitionResult:
    """Mark a specification as `BLOCKED` with an explicit reason."""
    if not reason.strip():
        raise RoadmapError("A non-empty --reason is required when blocking a specification.")
    data = load_roadmap(paths)
    validate_roadmap_data(data)
    index = _index_specs(data)
    if spec_id not in index:
        raise RoadmapError(f"Specification '{spec_id}' not found in roadmap.")

    resolved_cfg = _resolve_optional_config(paths, config)
    if resolved_cfg is not None:
        from agentic_tooling.team_auth import require_authorized

        require_authorized(
            paths,
            resolved_cfg,
            action="spec.block",
            spec_id=spec_id,
            roadmap_data=data,
        )

    phase, spec = index[spec_id]
    spec["status"] = "BLOCKED"
    spec["blocked_reason"] = reason.strip()
    save_roadmap(paths, data, config=resolved_cfg)
    return TransitionResult(
        spec_id=spec_id,
        status=spec["status"],
        phase_id=str(phase["id"]),
        phase_status=str(phase["status"]),
    )


def supersede_spec(
    paths: ProjectPaths,
    spec_id: str,
    by_id: str,
    config: dict[str, Any] | None = None,
) -> TransitionResult:
    """Mark a specification `SUPERSEDED` by another spec while preserving roadmap history."""
    data = load_roadmap(paths)
    validate_roadmap_data(data)
    index = _index_specs(data)
    if spec_id not in index:
        raise RoadmapError(f"Specification '{spec_id}' not found in roadmap.")
    if by_id not in index:
        raise RoadmapError(f"Replacement specification '{by_id}' not found in roadmap.")
    if spec_id == by_id:
        raise RoadmapError("A specification cannot supersede itself.")

    resolved_cfg = _resolve_optional_config(paths, config)
    if resolved_cfg is not None:
        from agentic_tooling.team_auth import require_authorized

        require_authorized(
            paths,
            resolved_cfg,
            action="roadmap.supersede",
            spec_id=spec_id,
            roadmap_data=data,
        )

    phase, spec = index[spec_id]
    spec["status"] = "SUPERSEDED"
    spec["superseded_by"] = by_id
    save_roadmap(paths, data, config=resolved_cfg)
    return TransitionResult(
        spec_id=spec_id,
        status=spec["status"],
        phase_id=str(phase["id"]),
        phase_status=str(phase["status"]),
    )


def complete_spec(
    paths: ProjectPaths,
    spec_id: str,
    force: bool = False,
    config: dict[str, Any] | None = None,
) -> TransitionResult:
    """Validate `verification.md` gate, mark spec `IMPLEMENTED` (or `PENDING INTEGRATION` in Team Mode), and render ROADMAP.md."""
    data = load_roadmap(paths)
    validate_roadmap_data(data)
    index = _index_specs(data)
    if spec_id not in index:
        raise RoadmapError(f"Specification '{spec_id}' not found in roadmap.")

    resolved_cfg = _resolve_optional_config(paths, config)
    if resolved_cfg is not None:
        from agentic_tooling.team_auth import require_authorized

        require_authorized(
            paths,
            resolved_cfg,
            action="spec.complete",
            spec_id=spec_id,
            force=force,
            roadmap_data=data,
        )

    phase, spec = index[spec_id]
    spec_dir = paths.find_spec_dir(spec_id)
    if not force:
        if spec_dir is None or not (spec_dir / "verification.md").is_file():
            raise RoadmapError(
                f"Cannot mark '{spec_id}' IMPLEMENTED: missing verification.md in specs/{spec_id}-*/. "
                "Run /agentic-verify first (or pass --force to override)."
            )
        ver_text = (spec_dir / "verification.md").read_text(encoding="utf-8")
        if _UNCHECKED_BOX_RE.search(ver_text):
            raise RoadmapError(
                f"Cannot mark '{spec_id}' IMPLEMENTED: verification.md still has unchecked '[ ]' criteria."
            )
        if not _CHECKED_BOX_RE.search(ver_text):
            raise RoadmapError(
                f"Cannot mark '{spec_id}' IMPLEMENTED: verification.md must record at least one verified '[x]' criterion."
            )

    team_mode = (
        resolved_cfg is not None
        and str(resolved_cfg.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"
    )
    require_integration = bool(
        resolved_cfg.get("workflow", {}).get("team", {}).get("require_integration_gate", True)
        if resolved_cfg
        else False
    )

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if team_mode and require_integration and _spec_has_integration_points(paths, data, spec_id, spec):
        spec["status"] = "PENDING INTEGRATION"
        spec["implemented_at"] = now
    else:
        spec["status"] = "IMPLEMENTED"
        spec["completed_at"] = now
    spec.pop("blocked_reason", None)
    save_roadmap(paths, data, config=resolved_cfg)
    return TransitionResult(
        spec_id=spec_id,
        status=spec["status"],
        phase_id=str(phase["id"]),
        phase_status=str(phase["status"]),
        spec_dir=spec_dir.relative_to(paths.root).as_posix() if spec_dir else None,
    )


def _spec_has_integration_points(
    paths: ProjectPaths,
    data: dict[str, Any],
    spec_id: str,
    spec: dict[str, Any],
) -> bool:
    if spec.get("depends_on"):
        return True
    for phase in data.get("phases", []):
        for other in phase.get("specs", []):
            if str(other.get("status", "PLANNED")).upper() == "SUPERSEDED":
                continue
            if spec_id in (other.get("depends_on") or []):
                return True
    feat_file = paths.team_features_dir / f"{spec_id}.yaml"
    if feat_file.is_file():
        try:
            raw = yaml.safe_load(feat_file.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            raw = None
        if isinstance(raw, dict):
            for key in ("consumes_contracts", "provides_contracts", "integration_points"):
                vals = raw.get(key)
                if isinstance(vals, list) and any(str(v).strip() for v in vals):
                    return True
    return False


def _escape_md_cell(text: str) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def render_roadmap_markdown(
    data: dict[str, Any],
    *,
    team_context: dict[str, Any] | None = None,
) -> str:
    """Render a deterministic, human-readable `docs/roadmap/ROADMAP.md` from `roadmap.yaml`."""
    meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    phases = data.get("phases", [])

    counts: dict[str, int] = {st: 0 for st in VALID_SPEC_STATUSES}
    for phase in phases:
        for spec in phase.get("specs", []):
            st = str(spec.get("status", "PLANNED")).upper()
            counts[st] = counts.get(st, 0) + 1

    total_active = sum(v for k, v in counts.items() if k != "SUPERSEDED")
    done = counts["IMPLEMENTED"] + counts["INTEGRATION COMPLETED"]
    pct = int(round((done / total_active) * 100)) if total_active else 0

    is_team = team_context is not None
    show_team_statuses = (
        is_team or counts["PENDING INTEGRATION"] > 0 or counts["INTEGRATION COMPLETED"] > 0
    )

    members = list(team_context.get("members", [])) if team_context else []
    assignments = dict(team_context.get("assignments", {})) if team_context else {}
    conflict_map = dict(team_context.get("conflict_map", {})) if team_context else {}
    member_by_id = {m.id: m for m in members}
    leads = [m for m in members if m.role == "lead"]
    non_leads = [m for m in members if m.role != "lead"]

    def _effective_owner(spec: dict[str, Any]) -> str:
        sid = str(spec.get("id", "")).strip()
        assign = assignments.get(sid)
        if assign is not None and getattr(assign, "owner", ""):
            return str(assign.owner).strip().lower()
        return str(spec.get("owner") or "").strip().lower()

    lines: list[str] = [
        "<!-- Generated from docs/roadmap/roadmap.yaml by 'atool roadmap render'. Do not hand-edit statuses. -->",
        "",
        "# Development Roadmap",
        "",
        f"- **Roadmap Status:** `{meta.get('status', 'draft')}` (v{meta.get('version', 1)})",
        f"- **Progress:** {done}/{total_active} specifications implemented ({pct}%)",
    ]
    if is_team:
        preset = str(team_context.get("preset", "lite"))
        lead_desc = (
            ", ".join(f"{m.name} (`{m.id}`)" for m in leads)
            if leads
            else "_None registered (run `/agentic-assign-team`)_"
        )
        lines.append(f"- **Workflow Mode:** `team` (preset: `{preset}`)")
        lines.append(f"- **Lead Developer(s):** {lead_desc}")

    lines.extend(
        [
            "",
            "| Status | Count |",
            "|---|---:|",
            f"| IMPLEMENTED | {counts['IMPLEMENTED']} |",
        ]
    )
    if show_team_statuses:
        lines.append(f"| INTEGRATION COMPLETED | {counts['INTEGRATION COMPLETED']} |")
        lines.append(f"| PENDING INTEGRATION | {counts['PENDING INTEGRATION']} |")
    lines.extend(
        [
            f"| IN PROGRESS | {counts['IN PROGRESS']} |",
            f"| PLANNED | {counts['PLANNED']} |",
            f"| BLOCKED | {counts['BLOCKED']} |",
            f"| SUPERSEDED | {counts['SUPERSEDED']} |",
            "",
        ]
    )

    if is_team:
        all_rows: list[dict[str, Any]] = []
        for phase in phases:
            phase_id = str(phase.get("id", ""))
            for spec in phase.get("specs", []):
                sid = str(spec.get("id", "")).strip()
                st = str(spec.get("status", "PLANNED")).strip().upper()
                if st == "SUPERSEDED":
                    continue
                assign = assignments.get(sid)
                owner = _effective_owner(spec)
                owner_member = member_by_id.get(owner)
                owner_role = owner_member.role if owner_member else ""
                priority = str(spec.get("priority") or "").strip().lower()
                coord_mode, parallelizable = resolve_spec_coordination(spec, assign)
                coord_notes = str(spec.get("coordination_notes") or "").strip()
                risks = list(conflict_map.get(sid, []))
                deps = [str(d).strip() for d in (spec.get("depends_on") or []) if str(d).strip()]
                contracts: list[str] = []
                shared_used: list[str] = []
                if assign is not None:
                    contracts.extend(
                        f"provides:{c}" for c in getattr(assign, "provides_contracts", [])
                    )
                    contracts.extend(
                        f"consumes:{c}" for c in getattr(assign, "consumes_contracts", [])
                    )
                    shared_used.extend(getattr(assign, "shared_resources_used", []))
                all_rows.append(
                    {
                        "id": sid,
                        "phase_id": phase_id,
                        "title": str(spec.get("title", "")),
                        "status": st,
                        "owner": owner,
                        "owner_role": owner_role,
                        "priority": priority,
                        "coordination": coord_mode,
                        "parallelizable": parallelizable,
                        "coordination_notes": coord_notes,
                        "conflict_risks": risks,
                        "depends_on": deps,
                        "contracts": contracts,
                        "shared_resources": shared_used,
                    }
                )

        def _render_owner_table(rows: list[dict[str, Any]], *, include_owner: bool = False) -> None:
            if include_owner:
                lines.append(
                    "| Spec | Title | Owner | Priority | Status | Depends On | Execution Mode | Conflict Risks |"
                )
                lines.append("|---|---|---|---|---|---|---|---|")
            else:
                lines.append(
                    "| Spec | Title | Priority | Status | Depends On | Execution Mode | Conflict Risks |"
                )
                lines.append("|---|---|---|---|---|---|---|")
            ordered = sorted(
                rows,
                key=lambda r: PRIORITY_RANK.get(r["priority"], 4),
            )
            for r in ordered:
                prio = f"`{r['priority']}`" if r["priority"] else "-"
                deps_s = ", ".join(f"`{d}`" for d in r["depends_on"]) if r["depends_on"] else "None"
                mode_s = f"`{r['coordination']}`" + (
                    " (parallel)" if r["parallelizable"] else " (sync)"
                )
                risk_s = (
                    _escape_md_cell("; ".join(r["conflict_risks"]))
                    if r["conflict_risks"]
                    else "None"
                )
                if include_owner:
                    own_s = f"`{r['owner']}`" if r["owner"] else "_unassigned_"
                    lines.append(
                        f"| `{r['id']}` | {_escape_md_cell(r['title'])} | {own_s} | {prio} | "
                        f"`{r['status']}` | {deps_s} | {mode_s} | {risk_s} |"
                    )
                else:
                    lines.append(
                        f"| `{r['id']}` | {_escape_md_cell(r['title'])} | {prio} | "
                        f"`{r['status']}` | {deps_s} | {mode_s} | {risk_s} |"
                    )

        lines.append("## Team Ownership & Responsibilities")
        lines.append("")
        lines.append("### Lead Developer Responsibilities")
        lines.append("")
        if leads:
            for lead in leads:
                resp = f" — {lead.responsibilities}" if lead.responsibilities else ""
                lines.append(f"- **{lead.name}** (`{lead.id}`, `lead`){resp}")
            lines.append("")
        lead_ids = {m.id for m in leads}
        lead_rows = [r for r in all_rows if r["owner"] in lead_ids]
        if lead_rows:
            _render_owner_table(lead_rows, include_owner=len(leads) > 1)
        else:
            lines.append("_No features currently assigned directly to Lead Developer(s)._")
        lines.append("")

        lines.append("### Developer Assignments")
        lines.append("")
        if non_leads:
            for dev in non_leads:
                lines.append(f"#### {dev.name} (`{dev.id}`, `{dev.role}`)")
                if dev.responsibilities:
                    lines.append(f"- **Responsibilities:** {dev.responsibilities}")
                lines.append("")
                dev_rows = [r for r in all_rows if r["owner"] == dev.id]
                if dev_rows:
                    _render_owner_table(dev_rows, include_owner=False)
                else:
                    lines.append("_No features currently assigned._")
                lines.append("")
        else:
            lines.append("_No non-Lead developers registered in `docs/team/roster.yaml`._")
            lines.append("")

        # Also capture any specs assigned to an owner ID not present in roster.yaml
        known_ids = set(member_by_id.keys())
        orphan_owned = [r for r in all_rows if r["owner"] and r["owner"] not in known_ids]
        if orphan_owned:
            lines.append("#### Unregistered Owner References")
            lines.append("")
            _render_owner_table(orphan_owned, include_owner=True)
            lines.append("")

        unassigned_active = [
            r
            for r in all_rows
            if not r["owner"] and r["status"] not in COMPLETED_SPEC_STATUSES
        ]
        lines.append("### Unassigned Backlog (Lead Triage Required)")
        lines.append("")
        if unassigned_active:
            lines.append(
                "_Developers cannot claim or start unassigned features; a Lead Developer must assign ownership via `atool team assign`._"
            )
            lines.append("")
            _render_owner_table(unassigned_active, include_owner=False)
        else:
            lines.append("_All active specifications are currently assigned._")
        lines.append("")

        # Coordination & Conflict Risk Map
        active_rows = [r for r in all_rows if r["status"] not in COMPLETED_SPEC_STATUSES]
        independent_rows = [
            r for r in active_rows if r["coordination"] == "independent" or r["parallelizable"]
        ]
        coordinated_rows = [r for r in active_rows if r["coordination"] == "coordinated"]
        risky_rows = [r for r in active_rows if r["conflict_risks"]]

        lines.append("## Coordination & Conflict Risk Map")
        lines.append("")
        lines.append("### Independent / Parallelizable Tasks")
        lines.append("")
        if independent_rows:
            lines.append("| Spec | Title | Owner | Priority | Status | Mode |")
            lines.append("|---|---|---|---|---|---|")
            for r in sorted(independent_rows, key=lambda x: PRIORITY_RANK.get(x["priority"], 4)):
                own_s = f"`{r['owner']}`" if r["owner"] else "_unassigned_"
                prio = f"`{r['priority']}`" if r["priority"] else "-"
                mode_s = (
                    "`independent`"
                    if r["coordination"] == "independent"
                    else "`coordinated` (parallelizable)"
                )
                lines.append(
                    f"| `{r['id']}` | {_escape_md_cell(r['title'])} | {own_s} | {prio} | `{r['status']}` | {mode_s} |"
                )
        else:
            lines.append("_No active independent or parallelizable tasks._")
        lines.append("")

        lines.append("### Tasks Requiring Coordination")
        lines.append("")
        if coordinated_rows:
            lines.append("| Spec | Owner | Depends On | Contracts / Shared | Coordination Notes |")
            lines.append("|---|---|---|---|---|")
            for r in coordinated_rows:
                own_s = f"`{r['owner']}`" if r["owner"] else "_unassigned_"
                deps_s = ", ".join(f"`{d}`" for d in r["depends_on"]) if r["depends_on"] else "None"
                touchpoints = [*r["contracts"], *(f"shared:{s}" for s in r["shared_resources"])]
                touch_s = ", ".join(f"`{t}`" for t in touchpoints) if touchpoints else "-"
                notes_s = _escape_md_cell(r["coordination_notes"]) if r["coordination_notes"] else "-"
                lines.append(f"| `{r['id']}` | {own_s} | {deps_s} | {touch_s} | {notes_s} |")
        else:
            lines.append("_No active tasks currently require cross-developer coordination._")
        lines.append("")

        lines.append("### Potential Concurrent Conflict Risks")
        lines.append("")
        if risky_rows:
            lines.append("| Spec | Owner | Status | Potential Conflict Risks |")
            lines.append("|---|---|---|---|")
            for r in risky_rows:
                own_s = f"`{r['owner']}`" if r["owner"] else "_unassigned_"
                risk_s = _escape_md_cell("; ".join(r["conflict_risks"]))
                lines.append(f"| `{r['id']}` | {own_s} | `{r['status']}` | {risk_s} |")
        else:
            lines.append("_No concurrent conflict risks detected across active specifications._")
        lines.append("")

    lines.extend(
        [
            "## Overview",
            "",
            "```text",
        ]
    )

    for phase in phases:
        p_status = compute_phase_status(phase.get("specs", []))
        lines.append(f"{phase['id']} — {phase['title']}  [STATUS: {p_status}]")
        for spec in phase.get("specs", []):
            st = str(spec.get("status", "PLANNED")).upper()
            suffix = ""
            if is_team:
                own = _effective_owner(spec)
                prio = str(spec.get("priority") or "").strip().lower()
                tags: list[str] = [f"owner:{own}" if own else "unassigned"]
                if prio:
                    tags.append(f"priority:{prio}")
                suffix = f"  [{', '.join(tags)}]"
            lines.append(f"    [{st:<11}] {spec['id']} — {spec['title']}{suffix}")
        lines.append("")

    lines.append("```")
    lines.append("")
    lines.append("## Phase Details")
    lines.append("")

    for phase in phases:
        p_status = compute_phase_status(phase.get("specs", []))
        lines.append(f"### {phase['id']} — {phase['title']} (`{p_status}`)")
        if phase.get("milestone"):
            lines.append(f"**Milestone:** {phase['milestone']}")
        lines.append("")
        for spec in phase.get("specs", []):
            st = str(spec.get("status", "PLANNED")).upper()
            kind = _spec_kind(spec)
            origin = str(spec.get("origin") or "sdd").strip().lower()
            badge = f" `[{kind.upper()}]`" if kind in {"feature", "fix"} else ""
            if origin == "baseline":
                badge += " `[BASELINE]`"
            lines.append(f"#### `[{st}]`{badge} {spec['id']}: {spec['title']}")
            if spec.get("objective"):
                lines.append(f"- **Objective:** {spec['objective']}")
            if is_team:
                sid = str(spec.get("id", "")).strip()
                assign = assignments.get(sid)
                owner = _effective_owner(spec)
                if owner:
                    m = member_by_id.get(owner)
                    role_txt = f" ({m.role})" if m else ""
                    lines.append(f"- **Owner:** `{owner}`{role_txt}")
                else:
                    lines.append("- **Owner:** _Unassigned (Lead triage required)_")
                prio = str(spec.get("priority") or "").strip().lower()
                if prio:
                    lines.append(f"- **Priority:** `{prio}`")
                coord_mode, parallelizable = resolve_spec_coordination(spec, assign)
                par_label = "yes" if parallelizable else "no"
                lines.append(
                    f"- **Execution Mode:** `{coord_mode}` (parallelizable: `{par_label}`)"
                )
                coord_notes = str(spec.get("coordination_notes") or "").strip()
                if coord_notes:
                    lines.append(f"- **Coordination Notes:** {coord_notes}")
                risks = list(conflict_map.get(sid, []))
                if risks:
                    lines.append(f"- **Conflict Risks:** {'; '.join(risks)}")
            else:
                prio = str(spec.get("priority") or "").strip().lower()
                if prio:
                    lines.append(f"- **Priority:** `{prio}`")
            deps = spec.get("depends_on") or []
            lines.append(f"- **Depends on:** {', '.join(deps) if deps else 'None'}")
            evidence = spec.get("evidence") or []
            if evidence:
                formatted_evidence = ", ".join(f"`{item}`" for item in evidence)
                lines.append(f"- **Evidence:** {formatted_evidence}")
            if spec.get("blocked_reason"):
                lines.append(f"- **Blocked reason:** {spec['blocked_reason']}")
            if spec.get("superseded_by"):
                lines.append(f"- **Superseded by:** `{spec['superseded_by']}`")
            if spec.get("implemented_at"):
                lines.append(f"- **Implemented at:** `{spec['implemented_at']}`")
            if spec.get("integrated_at"):
                lines.append(f"- **Integrated at:** `{spec['integrated_at']}`")
            if spec.get("completed_at"):
                lines.append(f"- **Completed at:** `{spec['completed_at']}`")
            criteria = spec.get("acceptance_criteria") or []
            if criteria:
                lines.append("- **Acceptance Criteria:**")
                box = "x" if st in {"IMPLEMENTED", "PENDING INTEGRATION", "INTEGRATION COMPLETED"} else " "
                for item in criteria:
                    lines.append(f"  - [{box}] {item}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "spec"
