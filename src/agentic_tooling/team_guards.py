"""Cross-feature dependency analysis, contract-first readiness, and boundary conflict guards."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.frontmatter import check_project_state
from agentic_tooling.git_utils import inspect_git_repo
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.roadmap import RoadmapError, load_roadmap
from agentic_tooling.team import TeamError, is_team_mode, list_members
from agentic_tooling.team_boundaries import (
    FeatureAssignment,
    list_contracts,
    load_architecture_map,
    load_feature_assignments,
    normalize_glob,
    paths_overlap,
)

_SATISFIED_STATUSES: set[str] = {"IMPLEMENTED", "INTEGRATION COMPLETED"}
_INACTIVE_STATUSES: set[str] = {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}
_PRIVILEGED_SHARED_ROLES: set[str] = {"lead", "shared-owner"}


@dataclass(frozen=True)
class DependencyStatus:
    """Status of one upstream roadmap dependency for a feature specification."""

    dep_id: str
    dep_status: str
    mode: str  # "satisfied" | "contract_ready" | "blocked"
    shared_contracts: list[str] = field(default_factory=list)
    blocking_reason: str = ""
    hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "dep_id": self.dep_id,
            "dep_status": self.dep_status,
            "mode": self.mode,
            "shared_contracts": list(self.shared_contracts),
            "blocking_reason": self.blocking_reason,
            "hint": self.hint,
        }


@dataclass(frozen=True)
class DependencyAnalysisReport:
    """Complete pre-start dependency, contract-readiness, and foundation-spec analysis."""

    spec_id: str
    owner: str
    can_start: bool
    dependencies: list[DependencyStatus]
    missing_contracts: list[str]
    unapproved_contracts: list[str]
    missing_foundation_specs: list[dict[str, str]]
    hints: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "owner": self.owner,
            "can_start": self.can_start,
            "dependencies": [d.to_dict() for d in self.dependencies],
            "missing_contracts": list(self.missing_contracts),
            "unapproved_contracts": list(self.unapproved_contracts),
            "missing_foundation_specs": list(self.missing_foundation_specs),
            "hints": list(self.hints),
        }


@dataclass(frozen=True)
class BoundaryViolation:
    """A single file/boundary/shared-resource/DB-migration violation detected during work."""

    level: str  # "error" | "warn" | "info"
    code: str
    file_path: str
    message: str
    hint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "code": self.code,
            "file_path": self.file_path,
            "message": self.message,
            "hint": self.hint,
        }


@dataclass(frozen=True)
class BoundaryGuardReport:
    """Result of evaluating changed files + contract drift against a spec's declared boundaries."""

    spec_id: str
    owner: str
    policy: str
    context: str
    ok: bool
    exit_code: int
    checked_files: list[str]
    violations: list[BoundaryViolation]
    contract_drift: list[dict[str, str]]
    overridden: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "owner": self.owner,
            "policy": self.policy,
            "context": self.context,
            "ok": self.ok,
            "exit_code": self.exit_code,
            "overridden": self.overridden,
            "checked_files": list(self.checked_files),
            "violations": [v.to_dict() for v in self.violations],
            "contract_drift": list(self.contract_drift),
        }


def analyze_feature_dependencies(
    paths: ProjectPaths,
    config: dict[str, Any],
    spec_id: str,
    *,
    roadmap_data: dict[str, Any] | None = None,
) -> DependencyAnalysisReport:
    """Analyze upstream dependencies, shared contract approval, and shared foundation specs."""
    data = roadmap_data
    if data is None:
        try:
            data = load_roadmap(paths)
        except RoadmapError as exc:
            raise TeamError(str(exc)) from exc

    spec_index = _index_roadmap_specs(data)
    clean_id = spec_id.strip()
    if clean_id not in spec_index:
        raise TeamError(f"Specification '{clean_id}' not found in docs/roadmap/roadmap.yaml.")

    spec_entry = spec_index[clean_id]
    team_mode = is_team_mode(config)
    assignments = load_feature_assignments(paths)
    arch_raw = load_architecture_map(paths)
    modules_by_id = _index_dict_list(arch_raw.get("modules"))
    shared_by_id = _index_dict_list(arch_raw.get("shared_resources"))
    contracts_by_id = {c.id: c for c in list_contracts(paths)}

    assignment = assignments.get(clean_id)
    owner = assignment.owner if assignment else ""
    spec_consumes = _collect_spec_consumes(assignment, modules_by_id)

    dep_statuses: list[DependencyStatus] = []
    hints: list[str] = []

    for dep_id in _str_list(spec_entry.get("depends_on")):
        dep_entry = spec_index.get(dep_id)
        dep_status = (
            str(dep_entry.get("status", "PLANNED")).strip().upper() if dep_entry else "UNKNOWN"
        )
        if dep_status in _SATISFIED_STATUSES:
            dep_statuses.append(
                DependencyStatus(dep_id=dep_id, dep_status=dep_status, mode="satisfied")
            )
            continue

        if team_mode:
            dep_assignment = assignments.get(dep_id)
            dep_provides = _collect_spec_provides(dep_assignment, modules_by_id, contracts_by_id)
            shared_contracts = sorted(set(dep_provides) & set(spec_consumes))

            if shared_contracts:
                unready: list[str] = []
                for cid in shared_contracts:
                    c = contracts_by_id.get(cid)
                    if c is None:
                        unready.append(f"{cid} (missing)")
                    elif c.status != "approved":
                        unready.append(f"{cid} (status: {c.status})")
                    elif c.unresolved_ambiguities > 0:
                        unready.append(f"{cid} ({c.unresolved_ambiguities} open question(s))")

                if not unready:
                    dep_statuses.append(
                        DependencyStatus(
                            dep_id=dep_id,
                            dep_status=dep_status,
                            mode="contract_ready",
                            shared_contracts=shared_contracts,
                            hint=f"Contract-first parallel start unlocked via approved contract(s): {', '.join(shared_contracts)}.",
                        )
                    )
                    continue

                reason = (
                    f"Dependency '{dep_id}' is '{dep_status}' and shared contract(s) are not approved: "
                    f"{', '.join(unready)}."
                )
                hint = "Resolve contract ambiguities and run 'atool approve contract <id>' to unlock parallel work."
                hints.append(hint)
                dep_statuses.append(
                    DependencyStatus(
                        dep_id=dep_id,
                        dep_status=dep_status,
                        mode="blocked",
                        shared_contracts=shared_contracts,
                        blocking_reason=reason,
                        hint=hint,
                    )
                )
                continue

            reason = (
                f"Dependency '{dep_id}' is '{dep_status}' and no approved shared contract connects "
                f"'{clean_id}' with '{dep_id}'."
            )
            hint = (
                f"Complete '{dep_id}' first, or define & approve a shared contract between "
                f"'{dep_id}' and '{clean_id}' for contract-first parallel execution."
            )
            hints.append(hint)
            dep_statuses.append(
                DependencyStatus(
                    dep_id=dep_id,
                    dep_status=dep_status,
                    mode="blocked",
                    blocking_reason=reason,
                    hint=hint,
                )
            )
        else:
            reason = f"Dependency '{dep_id}' is '{dep_status}' (expected IMPLEMENTED)."
            hint = f"Complete '{dep_id}' before starting '{clean_id}'."
            hints.append(hint)
            dep_statuses.append(
                DependencyStatus(
                    dep_id=dep_id,
                    dep_status=dep_status,
                    mode="blocked",
                    blocking_reason=reason,
                    hint=hint,
                )
            )

    missing_contracts: list[str] = []
    unapproved_contracts: list[str] = []
    if team_mode:
        for cid in sorted(set(spec_consumes)):
            c = contracts_by_id.get(cid)
            if c is None:
                missing_contracts.append(cid)
                hints.append(f"Create missing contract 'docs/team/contracts/{cid}.md'.")
            elif c.status != "approved" or c.unresolved_ambiguities > 0:
                unapproved_contracts.append(cid)
                hints.append(
                    f"Approve consumed contract '{cid}' via 'atool approve contract {cid}' before coding."
                )

    missing_foundation_specs: list[dict[str, str]] = []
    if team_mode and assignment is not None:
        for res_id in assignment.shared_resources_used:
            sres = shared_by_id.get(res_id)
            if not sres:
                continue
            f_spec = str(sres.get("foundation_spec") or "").strip()
            if not f_spec or f_spec == clean_id:
                continue
            f_entry = spec_index.get(f_spec)
            f_status = (
                str(f_entry.get("status", "PLANNED")).strip().upper() if f_entry else "UNKNOWN"
            )
            if f_status not in _SATISFIED_STATUSES:
                missing_foundation_specs.append(
                    {
                        "resource_id": res_id,
                        "foundation_spec": f_spec,
                        "status": f_status,
                    }
                )
                hints.append(
                    f"Complete shared resource '{res_id}' foundation spec '{f_spec}' (currently {f_status}) first."
                )

    can_start = (
        all(d.mode in {"satisfied", "contract_ready"} for d in dep_statuses)
        and not missing_contracts
        and not unapproved_contracts
        and not missing_foundation_specs
    )
    dedup_hints = list(dict.fromkeys(hints))
    return DependencyAnalysisReport(
        spec_id=clean_id,
        owner=owner,
        can_start=can_start,
        dependencies=dep_statuses,
        missing_contracts=missing_contracts,
        unapproved_contracts=unapproved_contracts,
        missing_foundation_specs=missing_foundation_specs,
        hints=dedup_hints,
    )


def find_active_boundary_conflicts(
    paths: ProjectPaths,
    spec_id: str,
    active_spec_ids: list[str],
) -> list[str]:
    """Return human-readable conflict messages if `spec_id` overlaps any currently `IN PROGRESS` spec."""
    assignments = load_feature_assignments(paths)
    target = assignments.get(spec_id)
    if target is None:
        return []

    conflicts: list[str] = []
    for other_id in active_spec_ids:
        if other_id == spec_id:
            continue
        other = assignments.get(other_id)
        if other is None or other.owner == target.owner:
            continue

        for pa in target.owned_paths:
            for pb in other.owned_paths:
                if paths_overlap(pa, pb):
                    conflicts.append(
                        f"owned path '{pa}' overlaps active spec '{other_id}' ({other.owner}: '{pb}')"
                    )
        shared_schemas = sorted(
            {s.lower() for s in target.db_schemas} & {s.lower() for s in other.db_schemas}
        )
        for schema_name in shared_schemas:
            conflicts.append(
                f"DB schema '{schema_name}' overlaps active spec '{other_id}' ({other.owner})"
            )
        for ma in target.migration_paths:
            for mb in other.migration_paths:
                if paths_overlap(ma, mb):
                    conflicts.append(
                        f"migration path '{ma}' overlaps active spec '{other_id}' ({other.owner}: '{mb}')"
                    )
    return conflicts


def check_boundary_violations(
    paths: ProjectPaths,
    config: dict[str, Any],
    spec_id: str,
    *,
    changed_files: list[str] | None = None,
    context: str = "dev",
    override: bool = False,
) -> BoundaryGuardReport:
    """Inspect changed files and contract drift against `<spec_id>` ownership boundaries."""
    clean_id = spec_id.strip()
    assignments = load_feature_assignments(paths)
    assignment = assignments.get(clean_id)
    if assignment is None:
        raise TeamError(
            f"Specification '{clean_id}' has no team assignment (docs/team/features/{clean_id}.yaml). "
            f"Run 'atool team assign {clean_id} --owner <id>' first."
        )

    policy = str(
        config.get("workflow", {}).get("team", {}).get("boundary_enforcement", "warn") or "warn"
    ).strip().lower()
    norm_ctx = str(context or "dev").strip().lower()
    if norm_ctx not in {"dev", "check", "verify", "integrate"}:
        raise TeamError(
            f"Unsupported boundary check context '{context}'. Choose: dev, check, verify, integrate."
        )

    raw_files: list[str]
    if changed_files is not None:
        raw_files = list(changed_files)
    else:
        snap = inspect_git_repo(paths.root, config.get("workflow", {}).get("git"))
        raw_files = (
            [*snap.staged_files, *snap.unstaged_files, *snap.untracked_files]
            if snap.is_repo
            else []
        )
    normalized_files = list(
        dict.fromkeys(normalize_glob(f) for f in raw_files if normalize_glob(f))
    )

    arch_raw = load_architecture_map(paths)
    modules_by_id = _index_dict_list(arch_raw.get("modules"))
    shared_by_id = _index_dict_list(arch_raw.get("shared_resources"))
    members_by_id = {m.id: m for m in list_members(paths)}
    owner_member = members_by_id.get(assignment.owner)
    owner_is_privileged = bool(
        owner_member is not None and owner_member.role in _PRIVILEGED_SHARED_ROLES
    )

    roadmap_statuses = _load_roadmap_statuses_safe(paths)
    active_others = [
        other
        for oid, other in assignments.items()
        if oid != clean_id
        and other.owner != assignment.owner
        and roadmap_statuses.get(oid, "PLANNED") not in _INACTIVE_STATUSES
    ]

    strict_level = (
        "info"
        if policy == "off"
        else ("error" if (policy == "strict" or norm_ctx in {"verify", "integrate"}) else "warn")
    )

    violations: list[BoundaryViolation] = []
    for rel_file in normalized_files:
        if _is_ignored_sdd_metadata(rel_file, clean_id):
            continue

        matched_specific = False

        # 1. Shared resource unauthorized edits
        authorized_shared = False
        for sid, sres in shared_by_id.items():
            s_owner = str(sres.get("owner") or "").strip().lower()
            s_foundation = str(sres.get("foundation_spec") or "").strip()
            if any(paths_overlap(rel_file, sp) for sp in _str_list(sres.get("paths"))):
                if assignment.owner == s_owner or s_foundation == clean_id or owner_is_privileged:
                    authorized_shared = True
                else:
                    matched_specific = True
                    violations.append(
                        BoundaryViolation(
                            level=strict_level,
                            code="shared_resource_unauthorized_edit",
                            file_path=rel_file,
                            message=(
                                f"File '{rel_file}' belongs to shared resource '{sid}' "
                                f"(owned by '{s_owner}'); '{assignment.owner}' is a read-only consumer."
                            ),
                            hint="Propose changes via a foundation spec or obtain shared-owner/lead approval.",
                        )
                    )

        # 2. DB migration path collisions with other owners
        for other in active_others:
            if any(paths_overlap(rel_file, mp) for mp in other.migration_paths):
                matched_specific = True
                violations.append(
                    BoundaryViolation(
                        level=strict_level,
                        code="db_migration_boundary_violation",
                        file_path=rel_file,
                        message=(
                            f"File '{rel_file}' touches DB migration path owned by "
                            f"'{other.spec_id}' (owner '{other.owner}')."
                        ),
                        hint="Coordinate migration ordering or move shared schema changes to a foundation spec.",
                    )
                )
        for mid, mod in modules_by_id.items():
            m_owner = str(mod.get("owner") or "").strip().lower()
            if m_owner == assignment.owner:
                continue
            if any(paths_overlap(rel_file, mp) for mp in _str_list(mod.get("migration_paths"))):
                matched_specific = True
                violations.append(
                    BoundaryViolation(
                        level=strict_level,
                        code="db_migration_boundary_violation",
                        file_path=rel_file,
                        message=(
                            f"File '{rel_file}' touches DB migration path owned by module '{mid}' "
                            f"(owner '{m_owner}')."
                        ),
                        hint="Keep migrations scoped to your module's migration_paths.",
                    )
                )

        # 3. Other developer's feature or module boundary
        for other in active_others:
            if any(paths_overlap(rel_file, op) for op in other.owned_paths):
                matched_specific = True
                violations.append(
                    BoundaryViolation(
                        level=strict_level,
                        code="other_developer_boundary_violation",
                        file_path=rel_file,
                        message=(
                            f"File '{rel_file}' belongs to active feature '{other.spec_id}' "
                            f"(owner '{other.owner}')."
                        ),
                        hint="Communicate via an approved contract instead of editing another developer's files.",
                    )
                )
        for mid, mod in modules_by_id.items():
            m_owner = str(mod.get("owner") or "").strip().lower()
            if m_owner == assignment.owner:
                continue
            if any(paths_overlap(rel_file, mp) for mp in _str_list(mod.get("paths"))):
                matched_specific = True
                violations.append(
                    BoundaryViolation(
                        level=strict_level,
                        code="other_developer_boundary_violation",
                        file_path=rel_file,
                        message=(
                            f"File '{rel_file}' belongs to module '{mid}' (owner '{m_owner}')."
                        ),
                        hint="Request changes through the module owner or update the shared contract.",
                    )
                )

        # 4. Outside declared boundary (only if not already flagged & not an authorized shared file)
        if not matched_specific and not authorized_shared and assignment.owned_paths:
            allowed_globs = [*assignment.owned_paths, *assignment.migration_paths]
            if not any(paths_overlap(rel_file, pat) for pat in allowed_globs):
                violations.append(
                    BoundaryViolation(
                        level=strict_level,
                        code="outside_declared_boundary",
                        file_path=rel_file,
                        message=(
                            f"File '{rel_file}' is outside declared owned_paths for '{clean_id}' "
                            f"({', '.join(assignment.owned_paths)})."
                        ),
                        hint=f"Keep edits within owned_paths or update docs/team/features/{clean_id}.yaml.",
                    )
                )

    # Check contract / architecture-map drift for this spec
    check_report = check_project_state(paths, config, phase="implement", spec_id=clean_id)
    contract_drift = [
        f.to_dict()
        for f in check_report.findings
        if f.code in {"upstream_drift", "unapproved_contract", "missing_contract"}
    ]

    if override or policy == "off":
        ok = True
        exit_code = EXIT_OK
    elif violations:
        if policy == "strict" or norm_ctx in {"verify", "integrate"}:
            ok = False
            exit_code = EXIT_ERROR
        else:
            ok = False
            exit_code = EXIT_WARN
    elif contract_drift:
        ok = False
        exit_code = EXIT_ERROR if norm_ctx in {"verify", "integrate"} else EXIT_WARN
    else:
        ok = True
        exit_code = EXIT_OK

    return BoundaryGuardReport(
        spec_id=clean_id,
        owner=assignment.owner,
        policy=policy,
        context=norm_ctx,
        ok=ok,
        exit_code=exit_code,
        checked_files=normalized_files,
        violations=violations,
        contract_drift=contract_drift,
        overridden=override and bool(violations or contract_drift),
    )


def _is_ignored_sdd_metadata(rel_file: str, spec_id: str) -> bool:
    if rel_file.startswith(("docs/roadmap/", ".agentic/memory/")):
        return True
    if rel_file == f"docs/team/features/{spec_id}.yaml":
        return True
    return rel_file.startswith((f"specs/{spec_id}-", f"specs/{spec_id}/"))


def _index_roadmap_specs(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for phase in data.get("phases", []):
        if not isinstance(phase, dict):
            continue
        for spec in phase.get("specs", []):
            if isinstance(spec, dict) and spec.get("id"):
                result[str(spec["id"]).strip()] = spec
    return result


def _load_roadmap_statuses_safe(paths: ProjectPaths) -> dict[str, str]:
    if not paths.roadmap_yaml_file.is_file():
        return {}
    try:
        data = load_roadmap(paths)
    except RoadmapError:
        return {}
    return {
        sid: str(spec.get("status", "PLANNED")).strip().upper()
        for sid, spec in _index_roadmap_specs(data).items()
    }


def _index_dict_list(raw: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and item.get("id"):
                result[str(item["id"]).strip().lower()] = item
    return result


def _collect_spec_consumes(
    assignment: FeatureAssignment | None,
    modules_by_id: dict[str, dict[str, Any]],
) -> list[str]:
    if assignment is None:
        return []
    consumed = list(assignment.consumes_contracts)
    if assignment.module and assignment.module in modules_by_id:
        for cid in _str_list(modules_by_id[assignment.module].get("consumes_contracts")):
            low = cid.lower()
            if low not in consumed:
                consumed.append(low)
    return consumed


def _collect_spec_provides(
    assignment: FeatureAssignment | None,
    modules_by_id: dict[str, dict[str, Any]],
    contracts_by_id: dict[str, Any],
) -> list[str]:
    if assignment is None:
        return []
    provided = list(assignment.provides_contracts)
    if assignment.module and assignment.module in modules_by_id:
        for cid in _str_list(modules_by_id[assignment.module].get("provides_contracts")):
            low = cid.lower()
            if low not in provided:
                provided.append(low)
        for cid, contract in contracts_by_id.items():
            if contract.provider_module == assignment.module and cid not in provided:
                provided.append(cid)
    return provided


def _str_list(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item).strip() for item in raw if str(item).strip()]
