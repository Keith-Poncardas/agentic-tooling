"""Deterministic zero-LLM project context brief for Day-2 features and bug fixes."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from agentic_tooling.frontmatter import (
    ArtifactState,
    check_project_state,
    find_unresolved_ambiguities,
    parse_frontmatter,
)
from agentic_tooling.memory import CANONICAL_MEMORY_KINDS, MEMORY_FILES, list_memory_entries
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.roadmap import (
    COMPLETED_SPEC_STATUSES,
    VALID_SPEC_STATUSES,
    RoadmapError,
    get_next_eligible_spec,
    get_team_next_work,
    load_roadmap,
    next_change_id,
)

_BATCH_ID_RE = re.compile(r"^BATCH-(\d+)(?:-|$)", re.IGNORECASE)


def next_batch_id(paths: ProjectPaths) -> str:
    """Allocate the next sequential `BATCH-NNN` identifier under `docs/changes/`."""
    highest = 0
    if paths.changes_dir.is_dir():
        for path in paths.changes_dir.glob("*.md"):
            match = _BATCH_ID_RE.match(path.stem)
            if match:
                highest = max(highest, int(match.group(1)))
    return f"BATCH-{highest + 1:03d}"


def build_project_brief(
    paths: ProjectPaths,
    config: dict[str, Any],
    memory_limit: int = 10,
) -> dict[str, Any]:
    """Assemble a compact, structured manifest of project context, roadmap, memory, and drift."""
    report = check_project_state(paths, config, phase=None)
    db_enabled = bool(config["workflow"]["database"]["enabled"])
    design_enabled = bool(config["workflow"]["design"]["enabled"])
    team_mode = str(config.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"

    canonical_docs = {
        "raw_requirements": _file_summary(paths, paths.raw_requirements_file),
        "project_context": _artifact_summary(paths, report.artifacts.get("project-context")),
        "database_erd": _file_summary(paths, paths.database_erd_file),
        "database_architecture": _artifact_summary(paths, report.artifacts.get("database")),
        "design_system": _artifact_summary(paths, report.artifacts.get("design")),
        "design_tokens": _file_summary(paths, paths.design_tokens_file),
        "roadmap": _artifact_summary(paths, report.artifacts.get("roadmap")),
    }

    roadmap_digest = _collect_roadmap_digest(paths, config=config)
    memory_digest = _collect_memory_digest(paths, limit=max(1, memory_limit))
    active_batches = _collect_active_batches(paths)
    next_ids = _compute_next_ids(paths)

    recommended_read_order: list[str] = []
    if paths.project_context_file.is_file():
        recommended_read_order.append(paths.project_context_file.relative_to(paths.root).as_posix())
    if db_enabled:
        for db_file in (paths.database_architecture_file, paths.database_erd_file):
            if db_file.is_file():
                recommended_read_order.append(db_file.relative_to(paths.root).as_posix())
    if design_enabled:
        for design_file in (paths.design_system_file, paths.design_tokens_file):
            if design_file.is_file():
                recommended_read_order.append(design_file.relative_to(paths.root).as_posix())
    if paths.roadmap_yaml_file.is_file():
        recommended_read_order.append(paths.roadmap_yaml_file.relative_to(paths.root).as_posix())
    if team_mode:
        for team_file in (
            paths.team_roster_file,
            paths.team_guidelines_file,
            paths.team_architecture_map_file,
            paths.team_board_file,
        ):
            if team_file.is_file():
                recommended_read_order.append(team_file.relative_to(paths.root).as_posix())
    for kind in CANONICAL_MEMORY_KINDS:
        mem_file = paths.memory_dir / MEMORY_FILES[kind]
        if mem_file.is_file() and memory_digest.get(kind):
            recommended_read_order.append(mem_file.relative_to(paths.root).as_posix())

    result: dict[str, Any] = {
        "project": {
            "name": config["project"]["name"],
            "description": config["project"].get("description", ""),
            "root": paths.root.as_posix(),
            "enabled_agents": config["agents"]["enabled"],
            "commands": config["commands"],
        },
        "workflow": config["workflow"],
        "canonical_docs": canonical_docs,
        "roadmap": roadmap_digest,
        "next_ids": next_ids,
        "active_batches": active_batches,
        "memory": memory_digest,
        "drift_findings": [f.to_dict() for f in report.findings],
        "recommended_read_order": recommended_read_order,
    }
    if team_mode:
        result["team"] = _collect_team_digest(paths, config)
    return result


def _file_summary(paths: ProjectPaths, file_path: Path) -> dict[str, Any]:
    return {
        "path": file_path.relative_to(paths.root).as_posix(),
        "exists": file_path.is_file(),
    }


def _artifact_summary(paths: ProjectPaths, state: ArtifactState | None) -> dict[str, Any]:
    if state is None:
        return {"path": "", "exists": False, "status": None, "version": None, "hash": None}
    try:
        rel = Path(state.path).relative_to(paths.root).as_posix()
    except ValueError:
        rel = state.path
    return {
        "path": rel,
        "exists": state.exists,
        "status": state.status,
        "version": state.version,
        "hash": state.content_hash[:8] if state.content_hash else None,
    }


def _collect_roadmap_digest(
    paths: ProjectPaths,
    *,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    empty: dict[str, Any] = {
        "exists": False,
        "counts": {st: 0 for st in VALID_SPEC_STATUSES},
        "in_progress": [],
        "implemented": [],
        "pending_integration": [],
        "integration_completed": [],
        "planned": [],
        "blocked": [],
        "next_eligible": None,
    }
    try:
        data = load_roadmap(paths)
    except RoadmapError:
        return empty

    team_mode = (
        config is not None
        and str(config.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"
    )

    counts: dict[str, int] = {st: 0 for st in VALID_SPEC_STATUSES}
    buckets: dict[str, list[dict[str, Any]]] = {
        "IN PROGRESS": [],
        "IMPLEMENTED": [],
        "PENDING INTEGRATION": [],
        "INTEGRATION COMPLETED": [],
        "PLANNED": [],
        "BLOCKED": [],
    }
    for phase in data.get("phases", []):
        phase_id = str(phase.get("id", ""))
        for spec in phase.get("specs", []):
            sid = str(spec.get("id", ""))
            st = str(spec.get("status", "PLANNED")).upper()
            counts[st] = counts.get(st, 0) + 1
            if st in buckets:
                spec_dir = paths.find_spec_dir(sid)
                kind = str(spec.get("kind") or _infer_kind(sid)).lower()
                origin = str(spec.get("origin") or "sdd").strip().lower()
                item: dict[str, Any] = {
                    "id": sid,
                    "kind": kind,
                    "origin": origin,
                    "phase_id": phase_id,
                    "title": str(spec.get("title", "")),
                    "slug": str(spec.get("slug", "")),
                    "dir": spec_dir.relative_to(paths.root).as_posix() if spec_dir else None,
                }
                if spec.get("owner"):
                    item["owner"] = str(spec["owner"]).strip().lower()
                if spec.get("priority"):
                    item["priority"] = str(spec["priority"]).strip().lower()
                buckets[st].append(item)

    next_spec: dict[str, Any] | None = None
    try:
        if team_mode and config is not None:
            from agentic_tooling.team import TeamError

            try:
                team_next = get_team_next_work(paths, config, roadmap_data=data)
                next_spec = team_next.get("next") if team_next.get("resolved") else None
            except TeamError:
                next_spec = None
        else:
            next_spec = get_next_eligible_spec(data)
    except RoadmapError:
        next_spec = None

    next_payload: dict[str, Any] | None = None
    if next_spec:
        next_payload = {
            "id": next_spec["id"],
            "phase_id": next_spec["phase_id"],
            "title": next_spec["title"],
        }
        if team_mode:
            next_payload["owner"] = next_spec.get("owner")
            next_payload["priority"] = next_spec.get("priority")
            next_payload["coordination"] = next_spec.get("coordination")

    return {
        "exists": True,
        "counts": counts,
        "in_progress": buckets["IN PROGRESS"],
        "implemented": buckets["IMPLEMENTED"],
        "pending_integration": buckets["PENDING INTEGRATION"],
        "integration_completed": buckets["INTEGRATION COMPLETED"],
        "planned": buckets["PLANNED"],
        "blocked": buckets["BLOCKED"],
        "next_eligible": next_payload,
    }


def _collect_memory_digest(paths: ProjectPaths, limit: int) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {kind: [] for kind in CANONICAL_MEMORY_KINDS}
    for entry in list_memory_entries(paths):
        grouped.setdefault(entry.kind, []).append(
            {
                "heading": entry.heading,
                "date": entry.date,
                "tags": entry.tags,
            }
        )
    return {kind: entries[-limit:] for kind, entries in grouped.items()}


def _infer_kind(spec_id: str) -> str:
    upper = spec_id.upper()
    if upper.startswith("FIX-"):
        return "fix"
    if upper.startswith("FEAT-"):
        return "feature"
    return "spec"


def _compute_next_ids(paths: ProjectPaths) -> dict[str, str]:
    try:
        data = load_roadmap(paths)
    except RoadmapError:
        data = {"phases": []}
    return {
        "feature": next_change_id(data, "feature"),
        "fix": next_change_id(data, "fix"),
        "batch": next_batch_id(paths),
    }


def _collect_team_digest(paths: ProjectPaths, config: dict[str, Any]) -> dict[str, Any]:
    from agentic_tooling.team import TeamError, list_members
    from agentic_tooling.team_auth import summarize_actor_permissions
    from agentic_tooling.team_board import build_team_board_data

    board = build_team_board_data(paths, config)
    members = list_members(paths)
    contracts = board["contracts"]
    actor_summary = summarize_actor_permissions(paths, config)
    active_member = actor_summary["active_developer"].get("member")
    actor_id = active_member["id"] if isinstance(active_member, dict) else None
    is_lead = bool(actor_summary["permissions"].get("is_lead", False))

    actionable_next: list[dict[str, Any]] = []
    if paths.roadmap_yaml_file.is_file():
        try:
            team_next = get_team_next_work(paths, config)
            if team_next.get("resolved"):
                actionable_next = [
                    {
                        "id": item["id"],
                        "title": item["title"],
                        "owner": item["owner"],
                        "priority": item["priority"],
                        "coordination": item["coordination"],
                        "parallelizable": item["parallelizable"],
                    }
                    for item in team_next.get("eligible", [])
                ]
        except (RoadmapError, TeamError):
            actionable_next = []

    my_assigned_specs = (
        [
            {
                "spec_id": f["spec_id"],
                "title": f["title"],
                "status": f["status"],
                "priority": f["priority"],
                "coordination": f["coordination"],
                "parallelizable": f["parallelizable"],
                "can_start": f["can_start"],
                "conflict_risks": list(f["conflict_risks"]),
            }
            for f in board["features"]
            if f["owner"] == actor_id
        ]
        if actor_id
        else []
    )

    active_conflict_risks = [
        {
            "spec_id": f["spec_id"],
            "owner": f["owner"] or None,
            "risks": list(f["conflict_risks"]),
        }
        for f in board["features"]
        if f["conflict_risks"]
        and f["status"] not in COMPLETED_SPEC_STATUSES
        and f["status"] != "SUPERSEDED"
        and (is_lead or f["owner"] == actor_id)
    ]

    digest: dict[str, Any] = {
        "mode": "team",
        "preset": str(config.get("workflow", {}).get("team", {}).get("preset", "lite")),
        "roster_count": len(members),
        "leads": actor_summary["leads"],
        "active_developer": actor_summary["active_developer"],
        "permissions": actor_summary["permissions"],
        "authorized_specs": actor_summary["authorized_specs"],
        "actionable_next": actionable_next,
        "my_assigned_specs": my_assigned_specs,
        "conflict_risks": active_conflict_risks,
        "status_counts": board["status_counts"],
        "pending_integration": board["integration_queue"],
        "shared_resources": board["shared_resources"],
        "contracts_summary": {
            "total": len(contracts),
            "approved": sum(1 for c in contracts if c["contract_status"] == "approved"),
            "draft": sum(1 for c in contracts if c["contract_status"] != "approved"),
        },
        "assigned_features_count": sum(1 for f in board["features"] if f["owner"]),
    }
    if is_lead:
        digest["unassigned_backlog"] = [f["spec_id"] for f in board["unassigned"]]
        digest["team_distribution"] = {
            m.id: {
                "name": m.name,
                "role": m.role,
                "total": len(board["by_developer"].get(m.id, [])),
                "in_progress": sum(
                    1
                    for r in board["by_developer"].get(m.id, [])
                    if r["status"] == "IN PROGRESS"
                ),
                "planned": sum(
                    1 for r in board["by_developer"].get(m.id, []) if r["status"] == "PLANNED"
                ),
            }
            for m in members
        }
    return digest


def _collect_active_batches(paths: ProjectPaths) -> list[dict[str, Any]]:
    batches: list[dict[str, Any]] = []
    if not paths.changes_dir.is_dir():
        return batches
    for batch_file in sorted(paths.changes_dir.glob("*.md")):
        meta, body = parse_frontmatter(batch_file.read_text(encoding="utf-8"))
        status = str(meta.get("status") or "draft").strip().lower()
        unresolved = find_unresolved_ambiguities(body)
        match = _BATCH_ID_RE.match(batch_file.stem)
        batch_id = f"BATCH-{int(match.group(1)):03d}" if match else batch_file.stem
        batches.append(
            {
                "id": batch_id,
                "path": batch_file.relative_to(paths.root).as_posix(),
                "kind": str(meta.get("kind") or "feature"),
                "status": status,
                "unresolved_ambiguities": len(unresolved),
            }
        )
    return batches
