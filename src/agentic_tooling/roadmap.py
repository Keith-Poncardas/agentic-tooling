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

_FEAT_ID_RE = re.compile(r"^FEAT-(\d+)$", re.IGNORECASE)
_FIX_ID_RE = re.compile(r"^FIX-(\d+)$", re.IGNORECASE)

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


def save_roadmap(paths: ProjectPaths, data: dict[str, Any]) -> None:
    """Validate, roll up phase statuses, save `roadmap.yaml`, and regenerate `ROADMAP.md`."""
    apply_phase_rollups(data)
    validate_roadmap_data(data)
    paths.roadmap_yaml_file.parent.mkdir(parents=True, exist_ok=True)
    paths.roadmap_yaml_file.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
        newline="\n",
    )
    paths.roadmap_md_file.write_text(
        render_roadmap_markdown(data), encoding="utf-8", newline="\n"
    )


def validate_roadmap_data(data: dict[str, Any]) -> list[str]:
    """Validate phases, unique spec IDs, statuses, dependency existence, and DAG acyclicity."""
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


def get_next_eligible_spec(data: dict[str, Any]) -> dict[str, Any] | None:
    """Return the first `PLANNED` spec whose `depends_on` are all `IMPLEMENTED`."""
    validate_roadmap_data(data)
    index = _index_specs(data)
    for phase in data.get("phases", []):
        for spec in phase.get("specs", []):
            if str(spec.get("status", "PLANNED")).upper() != "PLANNED":
                continue
            deps = spec.get("depends_on", []) or []
            if all(
                str(index[d][1].get("status", "")).upper() in COMPLETED_SPEC_STATUSES
                for d in deps
            ):
                return {
                    "phase_id": phase["id"],
                    "phase_title": phase["title"],
                    **spec,
                }
    return None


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
    if clean_criteria:
        entry["acceptance_criteria"] = clean_criteria

    target_phase.setdefault("specs", []).append(entry)
    save_roadmap(paths, data)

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

    save_roadmap(paths, data)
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
            allow_across = bool(team_cfg.get("allow_parallel_across_owners", True))
            max_per_dev = int(team_cfg.get("max_active_per_developer", 1) or 1)

            if allow_across and target_assignment is not None and target_assignment.owner:
                same_owner_active = [
                    sid
                    for sid in in_progress
                    if (a := assignments.get(sid)) is not None
                    and a.owner == target_assignment.owner
                ]
                if not parallel_allowed and len(same_owner_active) >= max_per_dev:
                    raise RoadmapError(
                        f"Developer '{target_assignment.owner}' already has {len(same_owner_active)} "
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

    save_roadmap(paths, data)
    return TransitionResult(
        spec_id=spec_id,
        status=spec["status"],
        phase_id=str(phase["id"]),
        phase_status=str(phase["status"]),
        spec_dir=spec_dir.relative_to(paths.root).as_posix(),
        git_message=git_message,
    )


def block_spec(paths: ProjectPaths, spec_id: str, reason: str) -> TransitionResult:
    """Mark a specification as `BLOCKED` with an explicit reason."""
    if not reason.strip():
        raise RoadmapError("A non-empty --reason is required when blocking a specification.")
    data = load_roadmap(paths)
    validate_roadmap_data(data)
    index = _index_specs(data)
    if spec_id not in index:
        raise RoadmapError(f"Specification '{spec_id}' not found in roadmap.")

    phase, spec = index[spec_id]
    spec["status"] = "BLOCKED"
    spec["blocked_reason"] = reason.strip()
    save_roadmap(paths, data)
    return TransitionResult(
        spec_id=spec_id,
        status=spec["status"],
        phase_id=str(phase["id"]),
        phase_status=str(phase["status"]),
    )


def supersede_spec(paths: ProjectPaths, spec_id: str, by_id: str) -> TransitionResult:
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

    phase, spec = index[spec_id]
    spec["status"] = "SUPERSEDED"
    spec["superseded_by"] = by_id
    save_roadmap(paths, data)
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

    resolved_cfg = config
    if resolved_cfg is None and paths.config_file.is_file():
        from agentic_tooling.config import ConfigError, load_config

        try:
            resolved_cfg = load_config(paths.config_file)
        except ConfigError:
            resolved_cfg = None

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
    save_roadmap(paths, data)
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


def render_roadmap_markdown(data: dict[str, Any]) -> str:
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

    show_team_statuses = (
        counts["PENDING INTEGRATION"] > 0 or counts["INTEGRATION COMPLETED"] > 0
    )

    lines: list[str] = [
        "<!-- Generated from docs/roadmap/roadmap.yaml by 'atool roadmap render'. Do not hand-edit statuses. -->",
        "",
        "# Development Roadmap",
        "",
        f"- **Roadmap Status:** `{meta.get('status', 'draft')}` (v{meta.get('version', 1)})",
        f"- **Progress:** {done}/{total_active} specifications implemented ({pct}%)",
        "",
        "| Status | Count |",
        "|---|---:|",
        f"| IMPLEMENTED | {counts['IMPLEMENTED']} |",
    ]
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
            lines.append(f"    [{st:<11}] {spec['id']} — {spec['title']}")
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
