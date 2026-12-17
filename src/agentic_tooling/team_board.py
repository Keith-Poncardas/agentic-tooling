"""Team Mode coordination board aggregation, developer views, and integration verification gate."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agentic_tooling.commands.verify_cmd import CHECK_ORDER, run_configured_checks
from agentic_tooling.frontmatter import check_project_state
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.roadmap import (
    COMPLETED_SPEC_STATUSES,
    PRIORITY_RANK,
    VALID_SPEC_STATUSES,
    RoadmapError,
    detect_concurrent_conflict_risks,
    load_roadmap,
    resolve_spec_coordination,
    save_roadmap,
    validate_roadmap_data,
)
from agentic_tooling.team import (
    DeveloperResolution,
    TeamError,
    list_members,
    resolve_active_developer,
)
from agentic_tooling.team_auth import require_authorized
from agentic_tooling.team_boundaries import (
    list_contracts,
    load_architecture_map,
    load_feature_assignments,
)
from agentic_tooling.team_guards import analyze_feature_dependencies

STATUS_DISPLAY_LABELS: dict[str, str] = {
    "PLANNED": "Not Started",
    "IN PROGRESS": "In Progress",
    "IMPLEMENTED": "Implemented",
    "PENDING INTEGRATION": "Pending Integration",
    "INTEGRATION COMPLETED": "Integration Completed",
    "BLOCKED": "Blocked",
    "SUPERSEDED": "Superseded",
}

_UNCHECKED_BOX_RE = re.compile(r"^\s*[-*]\s+\[\s\]", re.MULTILINE)
_CHECKED_BOX_RE = re.compile(r"^\s*[-*]\s+\[[xX]\]", re.MULTILINE)


@dataclass(frozen=True)
class IntegrationResult:
    """Result of transitioning a feature specification to `INTEGRATION COMPLETED`."""

    spec_id: str
    spec_status: str
    phase_id: str
    phase_status: str
    spec_dir: str | None = None
    board_path: str | None = None
    checks: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "spec_status": self.spec_status,
            "phase_id": self.phase_id,
            "phase_status": self.phase_status,
            "spec_dir": self.spec_dir,
            "board_path": self.board_path,
            "checks": list(self.checks),
        }


def integrate_feature(
    paths: ProjectPaths,
    config: dict[str, Any],
    spec_id: str,
    *,
    run_verify: bool = True,
    force: bool = False,
) -> IntegrationResult:
    """Enforce integration.md + verify + drift + upstream gates and stamp `INTEGRATION COMPLETED`."""
    try:
        data = load_roadmap(paths)
        validate_roadmap_data(data)
    except RoadmapError as exc:
        raise TeamError(str(exc)) from exc

    index = _index_roadmap(data)
    clean_id = spec_id.strip()
    if clean_id not in index:
        raise TeamError(f"Specification '{clean_id}' not found in docs/roadmap/roadmap.yaml.")

    require_authorized(
        paths,
        config,
        action="team.integrate",
        spec_id=clean_id,
        force=force,
        roadmap_data=data,
    )

    phase, spec = index[clean_id]
    current_status = str(spec.get("status", "PLANNED")).strip().upper()
    if current_status == "INTEGRATION COMPLETED":
        raise TeamError(f"Specification '{clean_id}' is already INTEGRATION COMPLETED.")
    if not force and current_status not in {"PENDING INTEGRATION", "IMPLEMENTED"}:
        raise TeamError(
            f"Cannot integrate '{clean_id}' from status '{current_status}'. "
            "Complete feature verification first (expected 'PENDING INTEGRATION' or 'IMPLEMENTED')."
        )

    spec_dir = paths.find_spec_dir(clean_id)
    checks_output: list[dict[str, Any]] = []

    if not force:
        # 1. Upstream dependencies must be IMPLEMENTED or INTEGRATION COMPLETED
        unmet = [
            f"{dep} ({str(index[dep][1].get('status', 'PLANNED')).upper()})"
            for dep in (spec.get("depends_on") or [])
            if str(index[dep][1].get("status", "PLANNED")).upper() not in COMPLETED_SPEC_STATUSES
        ]
        if unmet:
            raise TeamError(
                f"Cannot mark '{clean_id}' INTEGRATION COMPLETED: upstream dependencies not yet "
                f"completed/integrated: {', '.join(unmet)}."
            )

        # 2. Explicit integration.md checklist gate
        if spec_dir is None or not (spec_dir / "integration.md").is_file():
            raise TeamError(
                f"Cannot mark '{clean_id}' INTEGRATION COMPLETED: missing integration.md in "
                f"specs/{clean_id}-*/. Record contract compatibility and cross-feature test evidence "
                "in integration.md first (or pass --force to override)."
            )
        integ_text = (spec_dir / "integration.md").read_text(encoding="utf-8")
        if _UNCHECKED_BOX_RE.search(integ_text):
            raise TeamError(
                f"Cannot mark '{clean_id}' INTEGRATION COMPLETED: integration.md still has unchecked '[ ]' criteria."
            )
        if not _CHECKED_BOX_RE.search(integ_text):
            raise TeamError(
                f"Cannot mark '{clean_id}' INTEGRATION COMPLETED: integration.md must record at least one verified '[x]' criterion."
            )

        # 3. Zero upstream contract / architecture-map drift
        check_report = check_project_state(paths, config, phase="verify", spec_id=clean_id)
        drift_findings = [
            f
            for f in check_report.findings
            if f.code in {"upstream_drift", "unapproved_contract", "missing_contract"}
        ]
        if drift_findings:
            details = "; ".join(f"[{f.artifact}] {f.message}" for f in drift_findings)
            raise TeamError(
                f"Cannot mark '{clean_id}' INTEGRATION COMPLETED due to contract/architecture drift: {details}"
            )

        # 4. Configured automated verification checks
        if run_verify:
            all_passed, checks_output = run_configured_checks(
                paths.root, config.get("commands", {}), check_names=CHECK_ORDER
            )
            if not all_passed:
                failed = [c["name"] for c in checks_output if c["status"] == "failed"]
                raise TeamError(
                    f"Cannot mark '{clean_id}' INTEGRATION COMPLETED: configured checks failed ({', '.join(failed)})."
                )

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    spec["status"] = "INTEGRATION COMPLETED"
    spec["integrated_at"] = now
    spec["completed_at"] = spec.get("completed_at") or now
    spec.pop("blocked_reason", None)
    save_roadmap(paths, data, config=config)

    board_path = save_team_board(paths, config)
    return IntegrationResult(
        spec_id=clean_id,
        spec_status=spec["status"],
        phase_id=str(phase["id"]),
        phase_status=str(phase["status"]),
        spec_dir=spec_dir.relative_to(paths.root).as_posix() if spec_dir else None,
        board_path=board_path.relative_to(paths.root).as_posix(),
        checks=checks_output,
    )


def build_team_board_data(paths: ProjectPaths, config: dict[str, Any]) -> dict[str, Any]:
    """Aggregate roadmap, roster, architecture-map, contracts, and per-spec assignments into one board."""
    status_counts: dict[str, int] = {st: 0 for st in VALID_SPEC_STATUSES}
    display_counts: dict[str, int] = {
        STATUS_DISPLAY_LABELS[st]: 0 for st in VALID_SPEC_STATUSES
    }

    members = list_members(paths)
    assignments = load_feature_assignments(paths)
    contracts = list_contracts(paths)
    arch_raw = load_architecture_map(paths)

    roadmap_data: dict[str, Any] | None = None
    spec_status_by_id: dict[str, str] = {}
    if paths.roadmap_yaml_file.is_file():
        try:
            roadmap_data = load_roadmap(paths)
            for phase in roadmap_data.get("phases", []):
                for spec in phase.get("specs", []):
                    sid = str(spec.get("id", "")).strip()
                    if sid:
                        spec_status_by_id[sid] = str(spec.get("status", "PLANNED")).strip().upper()
        except RoadmapError:
            roadmap_data = None

    features: list[dict[str, Any]] = []
    by_developer: dict[str, list[dict[str, Any]]] = {m.id: [] for m in members}
    unassigned: list[dict[str, Any]] = []
    integration_queue: list[dict[str, Any]] = []

    if roadmap_data is not None:
        conflict_map = detect_concurrent_conflict_risks(roadmap_data, assignments)
        for phase in roadmap_data.get("phases", []):
            phase_id = str(phase.get("id", ""))
            for spec in phase.get("specs", []):
                sid = str(spec.get("id", "")).strip()
                st = str(spec.get("status", "PLANNED")).strip().upper()
                status_counts[st] = status_counts.get(st, 0) + 1
                disp = STATUS_DISPLAY_LABELS.get(st, st)
                display_counts[disp] = display_counts.get(disp, 0) + 1

                assign = assignments.get(sid)
                owner = (
                    assign.owner
                    if assign is not None and assign.owner
                    else str(spec.get("owner") or "").strip().lower()
                )
                deps = [str(d).strip() for d in (spec.get("depends_on") or []) if str(d).strip()]
                priority = str(spec.get("priority") or "").strip().lower()
                coord_mode, parallelizable = resolve_spec_coordination(spec, assign)
                coord_notes = str(spec.get("coordination_notes") or "").strip()
                conflict_risks = list(conflict_map.get(sid, []))

                can_start = st == "PLANNED"
                blocking_reasons: list[str] = []
                if st == "PLANNED":
                    try:
                        dep_rep = analyze_feature_dependencies(
                            paths, config, sid, roadmap_data=roadmap_data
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
                    except TeamError:
                        can_start = False
                elif st == "BLOCKED" and spec.get("blocked_reason"):
                    blocking_reasons.append(str(spec["blocked_reason"]))

                row = {
                    "spec_id": sid,
                    "title": str(spec.get("title", "")),
                    "phase_id": phase_id,
                    "status": st,
                    "display_status": disp,
                    "owner": owner,
                    "module": assign.module if assign else "",
                    "priority": priority or None,
                    "coordination": coord_mode,
                    "parallelizable": parallelizable,
                    "coordination_notes": coord_notes or None,
                    "conflict_risks": conflict_risks,
                    "depends_on": deps,
                    "can_start": can_start,
                    "blocking_reasons": blocking_reasons,
                    "owned_paths": list(assign.owned_paths) if assign else [],
                    "provides_contracts": list(assign.provides_contracts) if assign else [],
                    "consumes_contracts": list(assign.consumes_contracts) if assign else [],
                    "shared_resources_used": list(assign.shared_resources_used) if assign else [],
                    "integration_points": list(assign.integration_points) if assign else [],
                }
                features.append(row)

                if owner:
                    by_developer.setdefault(owner, []).append(row)
                elif st not in {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}:
                    unassigned.append(row)

                if st == "PENDING INTEGRATION":
                    waiting_on = [
                        d
                        for d in deps
                        if spec_status_by_id.get(d, "PLANNED") not in COMPLETED_SPEC_STATUSES
                    ]
                    integration_queue.append(
                        {
                            "spec_id": sid,
                            "title": row["title"],
                            "owner": owner,
                            "ready_to_integrate": len(waiting_on) == 0,
                            "waiting_on": waiting_on,
                            "integration_points": row["integration_points"],
                        }
                    )

    shared_catalog: list[dict[str, Any]] = []
    raw_shared = arch_raw.get("shared_resources", [])
    if isinstance(raw_shared, list):
        for res in raw_shared:
            if not isinstance(res, dict) or not res.get("id"):
                continue
            f_spec = str(res.get("foundation_spec") or "").strip()
            f_status = spec_status_by_id.get(f_spec, "UNKNOWN") if f_spec else "READY"
            available = (not f_spec) or (f_status in COMPLETED_SPEC_STATUSES)
            shared_catalog.append(
                {
                    "id": str(res["id"]).strip().lower(),
                    "kind": str(res.get("kind") or "utility").strip().lower(),
                    "name": str(res.get("name") or res["id"]).strip(),
                    "owner": str(res.get("owner") or "").strip().lower(),
                    "foundation_spec": f_spec,
                    "foundation_status": f_status,
                    "available_for_use": available,
                    "contract": str(res.get("contract") or "").strip().lower(),
                    "paths": [str(p).strip() for p in (res.get("paths") or []) if str(p).strip()],
                }
            )

    return {
        "project": config.get("project", {}).get("name", ""),
        "workflow_mode": config.get("workflow", {}).get("mode", "individual"),
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status_counts": status_counts,
        "display_counts": display_counts,
        "features": features,
        "by_developer": by_developer,
        "unassigned": unassigned,
        "integration_queue": integration_queue,
        "shared_resources": shared_catalog,
        "contracts": [c.to_dict() for c in contracts],
    }


def render_team_board_markdown(board: dict[str, Any]) -> str:
    """Render deterministic `docs/team/BOARD.md` from aggregated team board data."""
    counts = board["status_counts"]
    lines: list[str] = [
        "<!-- Generated from docs/roadmap/roadmap.yaml + docs/team/ by 'atool team board'. Do not hand-edit. -->",
        "",
        f"# Team Coordination Board — {board.get('project') or 'Project'}",
        "",
        f"- **Development Mode:** `{board.get('workflow_mode', 'team')}`",
        f"- **Updated At:** `{board.get('generated_at', '')}`",
        "",
        "## Status Summary",
        "",
        "| State | Roadmap Status | Count |",
        "|---|---|---:|",
    ]
    for st in (
        "PLANNED",
        "IN PROGRESS",
        "IMPLEMENTED",
        "PENDING INTEGRATION",
        "INTEGRATION COMPLETED",
        "BLOCKED",
        "SUPERSEDED",
    ):
        lines.append(f"| {STATUS_DISPLAY_LABELS[st]} | `{st}` | {counts.get(st, 0)} |")

    lines.extend(
        [
            "",
            "## Feature Coordination Matrix",
            "",
            "| Spec | Title | Owner | Module | Status | Depends On | Ready / Notes |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for f in board["features"]:
        if f["status"] == "SUPERSEDED":
            continue
        deps = ", ".join(f["depends_on"]) if f["depends_on"] else "None"
        if f["status"] == "PLANNED":
            note = "Ready" if f["can_start"] else "; ".join(f["blocking_reasons"]) or "Blocked"
        elif f["status"] == "BLOCKED":
            note = "; ".join(f["blocking_reasons"]) or "Blocked"
        elif f["status"] == "PENDING INTEGRATION":
            note = "Awaiting `atool team integrate`"
        else:
            note = "-"
        lines.append(
            f"| `{f['spec_id']}` | {f['title']} | {f['owner'] or '_unassigned_'} | "
            f"{f['module'] or '-'} | `{f['display_status']}` | {deps} | {note} |"
        )

    lines.extend(["", "## Pending Integration Queue", ""])
    if board["integration_queue"]:
        lines.append("| Spec | Owner | Ready To Integrate | Waiting On |")
        lines.append("|---|---|---|---|")
        for item in board["integration_queue"]:
            ready = "Yes" if item["ready_to_integrate"] else "No"
            waiting = ", ".join(item["waiting_on"]) if item["waiting_on"] else "None"
            lines.append(
                f"| `{item['spec_id']}` | {item['owner'] or '-'} | {ready} | {waiting} |"
            )
    else:
        lines.append("_No features currently pending integration._")

    lines.extend(["", "## Shared Components & Resources", ""])
    if board["shared_resources"]:
        lines.append("| ID | Kind | Owner | Available | Foundation Spec | Contract | Paths |")
        lines.append("|---|---|---|---|---|---|---|")
        for sr in board["shared_resources"]:
            avail = "Yes" if sr["available_for_use"] else f"Waiting ({sr['foundation_status']})"
            paths_str = ", ".join(f"`{p}`" for p in sr["paths"]) if sr["paths"] else "-"
            lines.append(
                f"| `{sr['id']}` | `{sr['kind']}` | {sr['owner'] or '-'} | {avail} | "
                f"{sr['foundation_spec'] or '-'} | {sr['contract'] or '-'} | {paths_str} |"
            )
    else:
        lines.append("_No shared resources declared in `docs/team/architecture-map.yaml`._")

    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def save_team_board(paths: ProjectPaths, config: dict[str, Any]) -> Path:
    """Aggregate and write `docs/team/BOARD.md` with UTF-8 LF line endings."""
    board = build_team_board_data(paths, config)
    paths.team_board_file.parent.mkdir(parents=True, exist_ok=True)
    paths.team_board_file.write_text(
        render_team_board_markdown(board), encoding="utf-8", newline="\n"
    )
    return paths.team_board_file


def build_developer_view(
    paths: ProjectPaths,
    config: dict[str, Any],
    *,
    explicit_dev: str | None = None,
) -> tuple[DeveloperResolution, dict[str, Any]]:
    """Build a focused view for the active developer: assigned features, shared components, contracts, blockers."""
    resolution = resolve_active_developer(paths, explicit_dev=explicit_dev)
    if not resolution.resolved or resolution.member is None:
        return resolution, {}

    member = resolution.member
    board = build_team_board_data(paths, config)
    assigned = [f for f in board["features"] if f["owner"] == member.id]
    actionable_next = sorted(
        [f for f in assigned if f["status"] == "PLANNED" and f["can_start"]],
        key=lambda f: PRIORITY_RANK.get(str(f.get("priority") or "").strip().lower(), 4),
    )

    contract_ids: set[str] = set()
    blocking_dependencies: list[dict[str, Any]] = []
    for feat in assigned:
        contract_ids.update(feat["provides_contracts"])
        contract_ids.update(feat["consumes_contracts"])
        if feat["blocking_reasons"]:
            blocking_dependencies.append(
                {
                    "spec_id": feat["spec_id"],
                    "status": feat["status"],
                    "reasons": list(feat["blocking_reasons"]),
                }
            )

    relevant_contracts = [
        c for c in board["contracts"] if c["id"] in contract_ids or c["owner"] == member.id
    ]
    view: dict[str, Any] = {
        "developer": member.to_dict(),
        "resolution_source": resolution.source,
        "assigned_features": assigned,
        "actionable_next": actionable_next,
        "available_shared_resources": board["shared_resources"],
        "relevant_contracts": relevant_contracts,
        "blocking_dependencies": blocking_dependencies,
    }
    if member.role == "lead":
        members = list_members(paths)
        team_distribution: dict[str, dict[str, Any]] = {}
        for m in members:
            rows = board["by_developer"].get(m.id, [])
            team_distribution[m.id] = {
                "name": m.name,
                "role": m.role,
                "total": len(rows),
                "in_progress": sum(1 for r in rows if r["status"] == "IN PROGRESS"),
                "planned": sum(1 for r in rows if r["status"] == "PLANNED"),
                "blocked": sum(1 for r in rows if r["status"] == "BLOCKED"),
                "implemented": sum(1 for r in rows if r["status"] in COMPLETED_SPEC_STATUSES),
            }
        view["lead_overview"] = {
            "unassigned_backlog": [
                {
                    "spec_id": f["spec_id"],
                    "title": f["title"],
                    "status": f["status"],
                    "priority": f["priority"],
                }
                for f in board["unassigned"]
            ],
            "team_distribution": team_distribution,
            "conflict_risks": [
                {
                    "spec_id": f["spec_id"],
                    "owner": f["owner"] or None,
                    "risks": list(f["conflict_risks"]),
                }
                for f in board["features"]
                if f["conflict_risks"]
                and f["status"] not in COMPLETED_SPEC_STATUSES
                and f["status"] != "SUPERSEDED"
            ],
        }
    return resolution, view


def _index_roadmap(data: dict[str, Any]) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    index: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for phase in data.get("phases", []):
        for spec in phase.get("specs", []):
            index[str(spec["id"])] = (phase, spec)
    return index
