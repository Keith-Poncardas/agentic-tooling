"""Architectural feature boundaries, shared resource governance, contracts, and validation."""

from __future__ import annotations

import contextlib
import fnmatch
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.frontmatter import (
    compute_current_upstream_hashes,
    find_unresolved_ambiguities,
    parse_frontmatter,
    render_frontmatter,
)
from agentic_tooling.paths import ProjectPaths
from agentic_tooling.roadmap import RoadmapError, load_roadmap
from agentic_tooling.team import TeamError, list_members, normalize_member_id

SUPPORTED_SHARED_RESOURCE_KINDS: tuple[str, ...] = (
    "component",
    "service",
    "utility",
    "resource",
    "schema",
)
SUPPORTED_CONTRACT_KINDS: tuple[str, ...] = (
    "api",
    "service",
    "data",
    "event",
    "ui",
    "schema",
)
SUPPORTED_CONTRACT_STATUSES: tuple[str, ...] = ("draft", "approved")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
_INACTIVE_SPEC_STATUSES: set[str] = {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}


@dataclass(frozen=True)
class ModuleBoundary:
    """An architectural module boundary declared in `docs/team/architecture-map.yaml`."""

    id: str
    name: str
    owner: str
    responsibilities: list[str] = field(default_factory=list)
    paths: list[str] = field(default_factory=list)
    db_schemas: list[str] = field(default_factory=list)
    migration_paths: list[str] = field(default_factory=list)
    provides_contracts: list[str] = field(default_factory=list)
    consumes_contracts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "owner": self.owner,
            "responsibilities": list(self.responsibilities),
            "paths": list(self.paths),
            "db_schemas": list(self.db_schemas),
            "migration_paths": list(self.migration_paths),
            "provides_contracts": list(self.provides_contracts),
            "consumes_contracts": list(self.consumes_contracts),
        }


@dataclass(frozen=True)
class SharedResource:
    """A shared component, service, utility, resource, or schema in `architecture-map.yaml`."""

    id: str
    kind: str
    name: str
    owner: str
    paths: list[str] = field(default_factory=list)
    foundation_spec: str = ""
    contract: str = ""
    read_only_for_consumers: bool = True

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "kind": self.kind,
            "name": self.name,
            "owner": self.owner,
            "paths": list(self.paths),
            "read_only_for_consumers": self.read_only_for_consumers,
        }
        if self.foundation_spec:
            data["foundation_spec"] = self.foundation_spec
        if self.contract:
            data["contract"] = self.contract
        return data


@dataclass(frozen=True)
class ContractSummary:
    """Parsed metadata summary for a `docs/team/contracts/<id>.md` contract document."""

    id: str
    path: str
    kind: str
    owner: str
    provider_module: str
    consumers: list[str]
    status: str
    version: int
    updated_at: str
    unresolved_ambiguities: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "path": self.path,
            "kind": self.kind,
            "owner": self.owner,
            "provider_module": self.provider_module,
            "consumers": list(self.consumers),
            "contract_status": self.status,
            "version": self.version,
            "updated_at": self.updated_at,
            "unresolved_ambiguities": self.unresolved_ambiguities,
        }


@dataclass(frozen=True)
class FeatureAssignment:
    """Isolated per-spec assignment & boundary declaration (`docs/team/features/<spec-id>.yaml`)."""

    spec_id: str
    owner: str
    module: str = ""
    owned_paths: list[str] = field(default_factory=list)
    shared_resources_used: list[str] = field(default_factory=list)
    provides_contracts: list[str] = field(default_factory=list)
    consumes_contracts: list[str] = field(default_factory=list)
    db_schemas: list[str] = field(default_factory=list)
    migration_paths: list[str] = field(default_factory=list)
    integration_points: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "owner": self.owner,
            "module": self.module,
            "owned_paths": list(self.owned_paths),
            "shared_resources_used": list(self.shared_resources_used),
            "provides_contracts": list(self.provides_contracts),
            "consumes_contracts": list(self.consumes_contracts),
            "db_schemas": list(self.db_schemas),
            "migration_paths": list(self.migration_paths),
            "integration_points": list(self.integration_points),
        }


@dataclass(frozen=True)
class BoundaryFinding:
    """A single deterministic validation finding from `validate_team_boundaries()`."""

    level: str  # "error" | "warn"
    code: str
    message: str
    hint: str = ""
    items: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "code": self.code,
            "message": self.message,
            "hint": self.hint,
            "items": list(self.items),
        }


@dataclass(frozen=True)
class TeamValidationReport:
    """Aggregated validation report for Team Mode boundaries, contracts, and assignments."""

    valid: bool
    exit_code: int
    findings: list[BoundaryFinding]
    summary: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "exit_code": self.exit_code,
            "summary": dict(self.summary),
            "findings": [f.to_dict() for f in self.findings],
        }


def normalize_slug(raw: str, label: str = "identifier") -> str:
    """Validate and normalize a lowercase slug (`a-z0-9`, `-`, `_`)."""
    clean = str(raw or "").strip().lower()
    if not clean or not _SLUG_RE.match(clean):
        raise TeamError(
            f"Invalid {label} '{raw}'. Use lowercase letters, digits, '-' or '_' "
            "(starting with a letter or digit)."
        )
    return clean


def normalize_glob(pattern: str) -> str:
    """Normalize a file/directory glob pattern to POSIX forward slashes."""
    clean = str(pattern or "").strip().replace("\\", "/")
    while clean.startswith("./"):
        clean = clean[2:]
    clean = re.sub(r"/+", "/", clean)
    if clean.endswith("/") and len(clean) > 1:
        clean = clean.rstrip("/") + "/**"
    return clean.strip("/")


def _is_bare_directory_prefix(segment: str) -> bool:
    return not _has_glob_chars(segment) and "." not in segment


def _has_glob_chars(segment: str) -> bool:
    return any(ch in segment for ch in ("*", "?", "["))


def _single_segment_overlap(seg_a: str, seg_b: str) -> bool:
    if seg_a == seg_b:
        return True
    glob_a = _has_glob_chars(seg_a)
    glob_b = _has_glob_chars(seg_b)
    if not glob_a and not glob_b:
        return False
    if glob_a and not glob_b:
        return fnmatch.fnmatchcase(seg_b, seg_a)
    if glob_b and not glob_a:
        return fnmatch.fnmatchcase(seg_a, seg_b)

    # Both contain wildcards: compare literal prefix before first glob and suffix after last glob
    prefix_a = re.split(r"[*?[]", seg_a, maxsplit=1)[0]
    prefix_b = re.split(r"[*?[]", seg_b, maxsplit=1)[0]
    min_pre = min(len(prefix_a), len(prefix_b))
    if min_pre and prefix_a[:min_pre] != prefix_b[:min_pre]:
        return False

    suffix_a = re.split(r"[*?\]\[]", seg_a)[-1] if not seg_a.endswith("]") else ""
    suffix_b = re.split(r"[*?\]\[]", seg_b)[-1] if not seg_b.endswith("]") else ""
    min_suf = min(len(suffix_a), len(suffix_b))
    return not (min_suf and suffix_a[-min_suf:] != suffix_b[-min_suf:])


def _expand_bare_dir(segments: tuple[str, ...]) -> tuple[str, ...]:
    if segments and segments[-1] != "**" and _is_bare_directory_prefix(segments[-1]):
        return (*segments, "**")
    return segments


def paths_overlap(pattern_a: str, pattern_b: str) -> bool:
    """Return True if two POSIX path/glob ownership patterns can match a common file path."""
    norm_a = normalize_glob(pattern_a)
    norm_b = normalize_glob(pattern_b)
    if not norm_a or not norm_b:
        return False
    if norm_a == norm_b:
        return True

    raw_a = tuple(p for p in norm_a.split("/") if p)
    raw_b = tuple(p for p in norm_b.split("/") if p)
    segs_a = _expand_bare_dir(raw_a)
    segs_b = _expand_bare_dir(raw_b)

    @cache
    def _match(i: int, j: int) -> bool:
        if i == len(segs_a) and j == len(segs_b):
            return True
        if i < len(segs_a) and segs_a[i] == "**":
            return _match(i + 1, j) or (j < len(segs_b) and _match(i, j + 1))
        if j < len(segs_b) and segs_b[j] == "**":
            return _match(i, j + 1) or (i < len(segs_a) and _match(i + 1, j))
        if i == len(segs_a) or j == len(segs_b):
            return False
        if _single_segment_overlap(segs_a[i], segs_b[j]):
            return _match(i + 1, j + 1)
        return False

    return _match(0, 0)


def starter_architecture_map_data(
    paths: ProjectPaths | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a clean starter `docs/team/architecture-map.yaml` dictionary."""
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    upstream: dict[str, str] = {}
    if paths is not None and config is not None:
        upstream = compute_current_upstream_hashes(paths, config)
    return {
        "metadata": {
            "artifact": "architecture-map",
            "status": "draft",
            "version": 1,
            "updated_at": now,
            "upstream_hashes": upstream,
        },
        "modules": [],
        "shared_resources": [],
    }


def save_architecture_map(paths: ProjectPaths, data: dict[str, Any]) -> dict[str, Any]:
    """Persist `docs/team/architecture-map.yaml` with UTF-8 LF line endings."""
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = dict(data.get("metadata")) if isinstance(data.get("metadata"), dict) else {}
    meta["artifact"] = "architecture-map"
    meta.setdefault("status", "draft")
    meta["version"] = int(meta.get("version", 1) or 1)
    meta["updated_at"] = now
    if not isinstance(meta.get("upstream_hashes"), dict):
        meta["upstream_hashes"] = {}

    payload = {
        "metadata": meta,
        "modules": data.get("modules", []) if isinstance(data.get("modules"), list) else [],
        "shared_resources": (
            data.get("shared_resources", [])
            if isinstance(data.get("shared_resources"), list)
            else []
        ),
    }
    paths.team_architecture_map_file.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# Agentic Tooling (atool) Team Architecture & Boundary Map\n"
        "# Defines module ownership, file/directory globs, shared resources, and DB schema boundaries.\n\n"
    )
    rendered = yaml.safe_dump(payload, sort_keys=False, allow_unicode=True)
    paths.team_architecture_map_file.write_text(header + rendered, encoding="utf-8", newline="\n")
    return payload


def load_architecture_map(paths: ProjectPaths) -> dict[str, Any]:
    """Load `docs/team/architecture-map.yaml` as a raw mapping (or starter if absent)."""
    if not paths.team_architecture_map_file.is_file():
        return starter_architecture_map_data()
    try:
        raw = yaml.safe_load(paths.team_architecture_map_file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise TeamError(f"Invalid YAML in {paths.team_architecture_map_file}: {exc}") from exc
    if raw is None:
        return starter_architecture_map_data()
    if not isinstance(raw, dict):
        raise TeamError("docs/team/architecture-map.yaml must be a YAML mapping.")
    return raw


def create_contract(
    paths: ProjectPaths,
    contract_id: str,
    owner: str,
    *,
    kind: str = "api",
    provider_module: str = "",
    consumers: list[str] | None = None,
    title: str = "",
    config: dict[str, Any] | None = None,
) -> ContractSummary:
    """Create a new versioned contract document at `docs/team/contracts/<id>.md`."""
    norm_id = normalize_slug(contract_id, "contract ID")
    norm_kind = str(kind or "api").strip().lower()
    if norm_kind not in SUPPORTED_CONTRACT_KINDS:
        raise TeamError(
            f"Unsupported contract kind '{kind}'. "
            f"Supported: {', '.join(SUPPORTED_CONTRACT_KINDS)}"
        )

    members = list_members(paths)
    member_ids = {m.id for m in members}
    norm_owner = normalize_member_id(owner)
    if norm_owner not in member_ids:
        available = ", ".join(sorted(member_ids)) or "none"
        raise TeamError(
            f"Contract owner '{norm_owner}' is not in docs/team/roster.yaml. "
            f"Available members: {available}."
        )

    contract_path = paths.team_contracts_dir / f"{norm_id}.md"
    if contract_path.exists():
        raise TeamError(f"Contract '{norm_id}' already exists at {contract_path.relative_to(paths.root).as_posix()}.")

    clean_provider = provider_module.strip().lower() if provider_module else ""
    clean_consumers = [str(c).strip() for c in (consumers or []) if str(c).strip()]
    clean_title = title.strip() or norm_id.replace("-", " ").replace("_", " ").title()
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    upstream = compute_current_upstream_hashes(paths, config) if config is not None else {}

    metadata: dict[str, Any] = {
        "artifact": "contract",
        "id": norm_id,
        "kind": norm_kind,
        "owner": norm_owner,
        "provider_module": clean_provider,
        "consumers": clean_consumers,
        "status": "draft",
        "version": 1,
        "updated_at": now,
        "upstream_hashes": upstream,
    }
    consumers_text = ", ".join(clean_consumers) if clean_consumers else "TBD"
    provider_text = clean_provider or "TBD"
    body = (
        f"# Contract: {norm_id} — {clean_title}\n\n"
        "## 1. Overview & Ownership\n"
        f"- **Contract ID:** `{norm_id}`\n"
        f"- **Kind:** `{norm_kind}`\n"
        f"- **Owner:** `{norm_owner}`\n"
        f"- **Provider Module:** `{provider_text}`\n"
        f"- **Consumers:** {consumers_text}\n\n"
        "## 2. Interface & Schema Contract\n"
        "<!-- Define exact endpoints, method signatures, payloads, events, or shared schemas. -->\n\n"
        "## 3. Compatibility & Versioning Rules\n"
        "- Document backward-compatibility and breaking-change expectations.\n\n"
        "## 4. Integration Verification Expectations\n"
        "- Define contract-compatibility tests required prior to `INTEGRATION COMPLETED`.\n\n"
        "## 5. Open Questions & Ambiguities\n"
        "- [ ] Finalize exact interface payloads, error cases, and compatibility guarantees before approving this contract.\n"
    )
    paths.team_contracts_dir.mkdir(parents=True, exist_ok=True)
    contract_path.write_text(render_frontmatter(metadata, body), encoding="utf-8", newline="\n")

    return ContractSummary(
        id=norm_id,
        path=contract_path.relative_to(paths.root).as_posix(),
        kind=norm_kind,
        owner=norm_owner,
        provider_module=clean_provider,
        consumers=clean_consumers,
        status="draft",
        version=1,
        updated_at=now,
        unresolved_ambiguities=1,
    )


def list_contracts(
    paths: ProjectPaths,
    *,
    status: str | None = None,
    owner: str | None = None,
) -> list[ContractSummary]:
    """List parsed contracts from `docs/team/contracts/*.md`."""
    if not paths.team_contracts_dir.is_dir():
        return []
    contracts: list[ContractSummary] = []
    for file_path in sorted(paths.team_contracts_dir.glob("*.md")):
        meta, body = parse_frontmatter(file_path.read_text(encoding="utf-8"))
        cid = str(meta.get("id") or file_path.stem).strip().lower()
        c_kind = str(meta.get("kind") or "api").strip().lower()
        c_owner = str(meta.get("owner") or "").strip().lower()
        c_provider = str(meta.get("provider_module") or "").strip().lower()
        raw_consumers = meta.get("consumers") or []
        c_consumers = (
            [str(x).strip() for x in raw_consumers if str(x).strip()]
            if isinstance(raw_consumers, list)
            else []
        )
        c_status = str(meta.get("status") or "draft").strip().lower()
        try:
            c_ver = int(meta.get("version") or 1)
        except (TypeError, ValueError):
            c_ver = 1
        c_updated = str(meta.get("updated_at") or "")
        unresolved = len(find_unresolved_ambiguities(body))
        contracts.append(
            ContractSummary(
                id=cid,
                path=file_path.relative_to(paths.root).as_posix(),
                kind=c_kind,
                owner=c_owner,
                provider_module=c_provider,
                consumers=c_consumers,
                status=c_status,
                version=c_ver,
                updated_at=c_updated,
                unresolved_ambiguities=unresolved,
            )
        )

    if status is not None and status.strip():
        norm_status = status.strip().lower()
        if norm_status not in SUPPORTED_CONTRACT_STATUSES:
            raise TeamError(
                f"Unsupported contract status '{status}'. "
                f"Supported: {', '.join(SUPPORTED_CONTRACT_STATUSES)}"
            )
        contracts = [c for c in contracts if c.status == norm_status]
    if owner is not None and owner.strip():
        norm_owner = normalize_member_id(owner)
        contracts = [c for c in contracts if c.owner == norm_owner]
    return contracts


def feature_assignment_path(paths: ProjectPaths, spec_id: str) -> Path:
    """Return `docs/team/features/<spec-id>.yaml` for a specification ID."""
    return paths.team_features_dir / f"{spec_id.strip()}.yaml"


def load_feature_assignments(paths: ProjectPaths) -> dict[str, FeatureAssignment]:
    """Load all isolated per-spec feature assignment files under `docs/team/features/*.yaml`."""
    assignments: dict[str, FeatureAssignment] = {}
    if not paths.team_features_dir.is_dir():
        return assignments
    for file_path in sorted(paths.team_features_dir.glob("*.yaml")):
        try:
            raw = yaml.safe_load(file_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise TeamError(f"Invalid YAML in {file_path}: {exc}") from exc
        if not isinstance(raw, dict):
            raise TeamError(f"{file_path.relative_to(paths.root).as_posix()} must be a YAML mapping.")
        spec_id = str(raw.get("spec_id") or file_path.stem).strip()
        owner = str(raw.get("owner") or "").strip().lower()
        module = str(raw.get("module") or "").strip().lower()
        assignments[spec_id] = FeatureAssignment(
            spec_id=spec_id,
            owner=owner,
            module=module,
            owned_paths=_str_list(raw.get("owned_paths")),
            shared_resources_used=_str_list(raw.get("shared_resources_used")),
            provides_contracts=[s.lower() for s in _str_list(raw.get("provides_contracts"))],
            consumes_contracts=[s.lower() for s in _str_list(raw.get("consumes_contracts"))],
            db_schemas=_str_list(raw.get("db_schemas")),
            migration_paths=_str_list(raw.get("migration_paths")),
            integration_points=_str_list(raw.get("integration_points")),
        )
    return assignments


def save_feature_assignment(paths: ProjectPaths, assignment: FeatureAssignment) -> Path:
    """Persist an isolated per-spec assignment file `docs/team/features/<spec-id>.yaml`."""
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    file_path = feature_assignment_path(paths, assignment.spec_id)
    version = 1
    if file_path.is_file():
        try:
            existing = yaml.safe_load(file_path.read_text(encoding="utf-8"))
            if isinstance(existing, dict) and isinstance(existing.get("metadata"), dict):
                version = int(existing["metadata"].get("version", 1) or 1) + 1
        except (yaml.YAMLError, TypeError, ValueError):
            version = 1

    payload = {
        "metadata": {
            "artifact": "team-feature",
            "spec_id": assignment.spec_id,
            "version": version,
            "updated_at": now,
        },
        **assignment.to_dict(),
    }
    file_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"# Isolated Team Feature Assignment — {assignment.spec_id}\n"
        "# Stored per-spec to prevent Git merge conflicts across parallel developers.\n\n"
    )
    rendered = yaml.safe_dump(payload, sort_keys=False, allow_unicode=True)
    file_path.write_text(header + rendered, encoding="utf-8", newline="\n")
    return file_path


def assign_feature(
    paths: ProjectPaths,
    config: dict[str, Any],
    spec_id: str,
    owner: str,
    *,
    module: str = "",
    owned_paths: list[str] | None = None,
    shared_resources_used: list[str] | None = None,
    provides_contracts: list[str] | None = None,
    consumes_contracts: list[str] | None = None,
    db_schemas: list[str] | None = None,
    migration_paths: list[str] | None = None,
    integration_points: list[str] | None = None,
    force: bool = False,
) -> tuple[FeatureAssignment, TeamValidationReport, Path]:
    """Validate ownership, boundaries, and contracts, then save `docs/team/features/<spec-id>.yaml`."""
    clean_spec_id = spec_id.strip()
    if not clean_spec_id:
        raise TeamError("A non-empty specification ID is required.")

    # Verify spec exists in roadmap.yaml
    roadmap_statuses = _load_roadmap_spec_statuses(paths)
    if roadmap_statuses is not None and clean_spec_id not in roadmap_statuses:
        raise TeamError(
            f"Specification '{clean_spec_id}' not found in docs/roadmap/roadmap.yaml."
        )

    # Verify owner exists in roster.yaml
    member_ids = {m.id for m in list_members(paths)}
    norm_owner = normalize_member_id(owner)
    if norm_owner not in member_ids:
        available = ", ".join(sorted(member_ids)) or "none"
        raise TeamError(
            f"Owner '{norm_owner}' is not in docs/team/roster.yaml. Available members: {available}."
        )

    arch_raw = load_architecture_map(paths)
    modules_by_id = _index_modules_raw(arch_raw)
    norm_module = module.strip().lower() if module else ""
    mod_entry: dict[str, Any] | None = None
    if norm_module:
        if norm_module not in modules_by_id:
            avail_mods = ", ".join(sorted(modules_by_id.keys())) or "none"
            raise TeamError(
                f"Module '{norm_module}' not found in docs/team/architecture-map.yaml. "
                f"Available modules: {avail_mods}."
            )
        mod_entry = modules_by_id[norm_module]

    # Inherit module boundaries/contracts when explicit flags are omitted
    resolved_paths = (
        [normalize_glob(p) for p in owned_paths if str(p).strip()]
        if owned_paths
        else ([normalize_glob(p) for p in _str_list(mod_entry.get("paths"))] if mod_entry else [])
    )
    resolved_db = (
        [s.strip() for s in db_schemas if s.strip()]
        if db_schemas
        else (_str_list(mod_entry.get("db_schemas")) if mod_entry else [])
    )
    resolved_mig = (
        [normalize_glob(p) for p in migration_paths if str(p).strip()]
        if migration_paths
        else (
            [normalize_glob(p) for p in _str_list(mod_entry.get("migration_paths"))]
            if mod_entry
            else []
        )
    )
    resolved_provides = (
        [normalize_slug(c, "contract ID") for c in provides_contracts if str(c).strip()]
        if provides_contracts
        else ([s.lower() for s in _str_list(mod_entry.get("provides_contracts"))] if mod_entry else [])
    )
    resolved_consumes = (
        [normalize_slug(c, "contract ID") for c in consumes_contracts if str(c).strip()]
        if consumes_contracts
        else ([s.lower() for s in _str_list(mod_entry.get("consumes_contracts"))] if mod_entry else [])
    )
    resolved_shared = [
        normalize_slug(s, "shared resource ID")
        for s in (shared_resources_used or [])
        if str(s).strip()
    ]
    resolved_integration = [s.strip() for s in (integration_points or []) if s.strip()]

    candidate = FeatureAssignment(
        spec_id=clean_spec_id,
        owner=norm_owner,
        module=norm_module,
        owned_paths=resolved_paths,
        shared_resources_used=resolved_shared,
        provides_contracts=resolved_provides,
        consumes_contracts=resolved_consumes,
        db_schemas=resolved_db,
        migration_paths=resolved_mig,
        integration_points=resolved_integration,
    )

    # Dry-run validate with candidate overlaid before writing to disk
    report = validate_team_boundaries(paths, config, candidate_override=candidate)
    if not report.valid and not force:
        error_msgs = "; ".join(f"[{f.code}] {f.message}" for f in report.findings if f.level == "error")
        raise TeamError(
            f"Cannot assign '{clean_spec_id}' to '{norm_owner}' due to boundary/contract errors: "
            f"{error_msgs}. Fix the conflicts or pass --force to override."
        )

    saved_path = save_feature_assignment(paths, candidate)
    from agentic_tooling.roadmap import RoadmapError, sync_roadmap_owner

    with contextlib.suppress(RoadmapError):
        sync_roadmap_owner(paths, config, clean_spec_id, norm_owner)
    return candidate, report, saved_path


def unassign_feature(
    paths: ProjectPaths,
    spec_id: str,
    *,
    config: dict[str, Any] | None = None,
) -> Path:
    """Remove `docs/team/features/<spec-id>.yaml` and clear `spec.owner` in `roadmap.yaml`."""
    from agentic_tooling.roadmap import RoadmapError, load_roadmap, sync_roadmap_owner

    clean_id = spec_id.strip()
    file_path = feature_assignment_path(paths, clean_id)
    removed_file = False
    if file_path.is_file():
        file_path.unlink()
        removed_file = True

    had_roadmap_owner = False
    if paths.roadmap_yaml_file.is_file():
        try:
            rm_data = load_roadmap(paths)
            for phase in rm_data.get("phases", []):
                for spec in phase.get("specs", []):
                    if str(spec.get("id", "")).strip() == clean_id and str(
                        spec.get("owner") or ""
                    ).strip():
                        had_roadmap_owner = True
                        break
        except RoadmapError:
            had_roadmap_owner = False

    if not removed_file and not had_roadmap_owner:
        raise TeamError(
            f"No team feature assignment found for '{clean_id}' "
            f"({file_path.relative_to(paths.root).as_posix()})."
        )

    with contextlib.suppress(RoadmapError):
        sync_roadmap_owner(paths, config, clean_id, None)
    return file_path if removed_file else paths.roadmap_yaml_file


def validate_team_boundaries(
    paths: ProjectPaths,
    config: dict[str, Any],
    *,
    candidate_override: FeatureAssignment | None = None,
) -> TeamValidationReport:
    """Run all deterministic ownership, boundary, DB schema, shared resource, and contract checks."""
    findings: list[BoundaryFinding] = []

    member_ids = {m.id for m in list_members(paths)}
    roadmap_statuses = _load_roadmap_spec_statuses(paths)

    # 1. Parse architecture-map.yaml
    modules: list[dict[str, Any]] = []
    shared_resources: list[dict[str, Any]] = []
    if paths.team_architecture_map_file.is_file():
        try:
            arch_raw = load_architecture_map(paths)
            raw_mods = arch_raw.get("modules", [])
            raw_shared = arch_raw.get("shared_resources", [])
            if isinstance(raw_mods, list):
                modules = [m for m in raw_mods if isinstance(m, dict)]
            else:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="invalid_architecture_map",
                        message="'modules' in docs/team/architecture-map.yaml must be a list.",
                    )
                )
            if isinstance(raw_shared, list):
                shared_resources = [s for s in raw_shared if isinstance(s, dict)]
            else:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="invalid_architecture_map",
                        message="'shared_resources' in docs/team/architecture-map.yaml must be a list.",
                    )
                )
        except TeamError as exc:
            findings.append(
                BoundaryFinding(level="error", code="invalid_architecture_map", message=str(exc))
            )

    # 2. Parse contract documents & validate frontmatter
    contracts_by_id: dict[str, ContractSummary] = {}
    if paths.team_contracts_dir.is_dir():
        for cpath in sorted(paths.team_contracts_dir.glob("*.md")):
            rel = cpath.relative_to(paths.root).as_posix()
            try:
                meta, body = parse_frontmatter(cpath.read_text(encoding="utf-8"))
            except Exception as exc:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="invalid_contract_frontmatter",
                        message=f"Malformed frontmatter in {rel}: {exc}",
                        items=[rel],
                    )
                )
                continue

            if str(meta.get("artifact") or "").strip() != "contract":
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="invalid_contract_frontmatter",
                        message=f"{rel} must set frontmatter 'artifact: contract'.",
                        items=[rel],
                    )
                )
            cid = str(meta.get("id") or "").strip().lower()
            if not cid or not _SLUG_RE.match(cid):
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="invalid_contract_frontmatter",
                        message=f"{rel} is missing a valid slug 'id' in frontmatter.",
                        items=[rel],
                    )
                )
                cid = cpath.stem.lower()
            c_kind = str(meta.get("kind") or "").strip().lower()
            if c_kind not in SUPPORTED_CONTRACT_KINDS:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="invalid_contract_frontmatter",
                        message=f"{rel} has invalid kind '{c_kind}'. Allowed: {', '.join(SUPPORTED_CONTRACT_KINDS)}.",
                        items=[rel],
                    )
                )
            c_status = str(meta.get("status") or "").strip().lower()
            if c_status not in SUPPORTED_CONTRACT_STATUSES:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="invalid_contract_frontmatter",
                        message=f"{rel} has invalid status '{c_status}'. Allowed: {', '.join(SUPPORTED_CONTRACT_STATUSES)}.",
                        items=[rel],
                    )
                )
            c_owner = str(meta.get("owner") or "").strip().lower()
            if not c_owner or c_owner not in member_ids:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="unknown_owner",
                        message=f"Contract '{cid}' ({rel}) owner '{c_owner}' is not in docs/team/roster.yaml.",
                        hint="Add the member with 'atool team member add' or update the contract owner.",
                        items=[cid, c_owner],
                    )
                )
            raw_consumers = meta.get("consumers") or []
            c_consumers = (
                [str(x).strip() for x in raw_consumers if str(x).strip()]
                if isinstance(raw_consumers, list)
                else []
            )
            contracts_by_id[cid] = ContractSummary(
                id=cid,
                path=rel,
                kind=c_kind or "api",
                owner=c_owner,
                provider_module=str(meta.get("provider_module") or "").strip().lower(),
                consumers=c_consumers,
                status=c_status or "draft",
                version=int(meta.get("version") or 1),
                updated_at=str(meta.get("updated_at") or ""),
                unresolved_ambiguities=len(find_unresolved_ambiguities(body)),
            )

    # 3. Load feature assignments (+ optional candidate override)
    assignments = load_feature_assignments(paths)
    if candidate_override is not None:
        assignments[candidate_override.spec_id] = candidate_override

    # 4. Validate shared resources
    shared_by_id: dict[str, dict[str, Any]] = {}
    for idx, res in enumerate(shared_resources):
        sid = str(res.get("id") or "").strip().lower()
        if not sid or not _SLUG_RE.match(sid):
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="invalid_architecture_map",
                    message=f"shared_resources[{idx}] has invalid or missing slug 'id'.",
                )
            )
            continue
        if sid in shared_by_id:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="duplicate_shared_resource",
                    message=f"Duplicate shared resource ID '{sid}' in docs/team/architecture-map.yaml.",
                    items=[sid],
                )
            )
            continue
        shared_by_id[sid] = res

        r_kind = str(res.get("kind") or "").strip().lower()
        if r_kind not in SUPPORTED_SHARED_RESOURCE_KINDS:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="invalid_architecture_map",
                    message=f"Shared resource '{sid}' has invalid kind '{r_kind}'. Allowed: {', '.join(SUPPORTED_SHARED_RESOURCE_KINDS)}.",
                    items=[sid],
                )
            )
        r_owner = str(res.get("owner") or "").strip().lower()
        if not r_owner:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="unowned_shared_resource",
                    message=f"Shared resource '{sid}' has no declared owner.",
                    hint="Assign an explicit owner (e.g., lead or shared-owner) in docs/team/architecture-map.yaml.",
                    items=[sid],
                )
            )
        elif r_owner not in member_ids:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="unknown_owner",
                    message=f"Shared resource '{sid}' owner '{r_owner}' is not in docs/team/roster.yaml.",
                    items=[sid, r_owner],
                )
            )
        r_paths = _str_list(res.get("paths"))
        if not r_paths:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="empty_shared_resource_paths",
                    message=f"Shared resource '{sid}' must declare at least one owned path glob.",
                    items=[sid],
                )
            )
        f_spec = str(res.get("foundation_spec") or "").strip()
        if f_spec and roadmap_statuses is not None and f_spec not in roadmap_statuses:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="unknown_foundation_spec",
                    message=f"Shared resource '{sid}' references unknown foundation_spec '{f_spec}'.",
                    items=[sid, f_spec],
                )
            )
        r_contract = str(res.get("contract") or "").strip().lower()
        if r_contract and r_contract not in contracts_by_id:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="missing_contract",
                    message=f"Shared resource '{sid}' references missing contract '{r_contract}'.",
                    hint=f"Run 'atool team contract new {r_contract} --owner {r_owner or '<owner>'}'.",
                    items=[sid, r_contract],
                )
            )

    # 5. Validate modules & cross-module collisions
    modules_by_id: dict[str, dict[str, Any]] = {}
    mod_contract_providers: dict[str, list[str]] = {}
    mod_db_owners: dict[str, list[str]] = {}

    for idx, mod in enumerate(modules):
        mid = str(mod.get("id") or "").strip().lower()
        if not mid or not _SLUG_RE.match(mid):
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="invalid_architecture_map",
                    message=f"modules[{idx}] has invalid or missing slug 'id'.",
                )
            )
            continue
        if mid in modules_by_id:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="duplicate_module",
                    message=f"Duplicate module ID '{mid}' in docs/team/architecture-map.yaml.",
                    items=[mid],
                )
            )
            continue
        modules_by_id[mid] = mod

        m_owner = str(mod.get("owner") or "").strip().lower()
        if not m_owner or m_owner not in member_ids:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="unknown_owner",
                    message=f"Module '{mid}' owner '{m_owner}' is not in docs/team/roster.yaml.",
                    items=[mid, m_owner],
                )
            )

        for cid in [s.lower() for s in _str_list(mod.get("provides_contracts"))]:
            mod_contract_providers.setdefault(cid, []).append(mid)
            if cid not in contracts_by_id:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="missing_contract",
                        message=f"Module '{mid}' provides missing contract '{cid}'.",
                        hint=f"Run 'atool team contract new {cid} --owner {m_owner or '<owner>'} --provider {mid}'.",
                        items=[mid, cid],
                    )
                )

        for cid in [s.lower() for s in _str_list(mod.get("consumes_contracts"))]:
            if cid not in contracts_by_id:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="missing_contract",
                        message=f"Module '{mid}' consumes missing contract '{cid}'.",
                        hint=f"Create 'docs/team/contracts/{cid}.md' before assigning dependent features.",
                        items=[mid, cid],
                    )
                )
            else:
                _check_consumed_contract_readiness(findings, f"Module '{mid}'", contracts_by_id[cid])

        for schema_name in _str_list(mod.get("db_schemas")):
            mod_db_owners.setdefault(schema_name.lower(), []).append(mid)

        # Check module paths against shared resources owned by someone else
        m_paths = _str_list(mod.get("paths"))
        for sid, sres in shared_by_id.items():
            s_owner = str(sres.get("owner") or "").strip().lower()
            if s_owner == m_owner:
                continue
            for mp in m_paths:
                for sp in _str_list(sres.get("paths")):
                    if paths_overlap(mp, sp):
                        findings.append(
                            BoundaryFinding(
                                level="error",
                                code="shared_path_collision",
                                message=(
                                    f"Module '{mid}' path '{mp}' overlaps shared resource '{sid}' "
                                    f"path '{sp}' (owned by '{s_owner}')."
                                ),
                                hint="Reference the shared resource read-only instead of claiming ownership of its files.",
                                items=[mid, sid, mp, sp],
                            )
                        )

    # Duplicate contract providers across modules
    for cid, providers in sorted(mod_contract_providers.items()):
        if len(providers) > 1:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="duplicate_contract_provider",
                    message=f"Contract '{cid}' is provided by multiple modules: {', '.join(providers)}.",
                    items=[cid, *providers],
                )
            )

    # DB schema conflicts across modules
    for schema_key, owners in sorted(mod_db_owners.items()):
        if len(owners) > 1:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="db_schema_conflict",
                    message=f"Database schema/table '{schema_key}' is claimed by multiple modules: {', '.join(owners)}.",
                    hint="Assign each table/schema to a single owning module or declare it as a shared resource.",
                    items=[schema_key, *owners],
                )
            )

    # Pairwise module path & migration overlaps
    mod_list = list(modules_by_id.values())
    for i in range(len(mod_list)):
        for j in range(i + 1, len(mod_list)):
            mod_a = mod_list[i]
            mod_b = mod_list[j]
            id_a = str(mod_a["id"]).strip().lower()
            id_b = str(mod_b["id"]).strip().lower()
            for pa in _str_list(mod_a.get("paths")):
                for pb in _str_list(mod_b.get("paths")):
                    if paths_overlap(pa, pb):
                        findings.append(
                            BoundaryFinding(
                                level="error",
                                code="module_path_overlap",
                                message=f"Modules '{id_a}' ({pa}) and '{id_b}' ({pb}) have overlapping file ownership.",
                                hint="Refine path globs in docs/team/architecture-map.yaml so module boundaries are disjoint.",
                                items=[id_a, id_b, pa, pb],
                            )
                        )
            for ma in _str_list(mod_a.get("migration_paths")):
                for mb in _str_list(mod_b.get("migration_paths")):
                    if paths_overlap(ma, mb):
                        findings.append(
                            BoundaryFinding(
                                level="error",
                                code="db_migration_path_overlap",
                                message=f"Modules '{id_a}' ({ma}) and '{id_b}' ({mb}) have overlapping DB migration paths.",
                                hint="Separate migration directories or route shared schema migrations through a single owner.",
                                items=[id_a, id_b, ma, mb],
                            )
                        )

    # 6. Validate isolated per-spec feature assignments
    active_assignments: list[FeatureAssignment] = []
    feat_contract_providers: dict[str, list[str]] = {}
    feat_db_claims: dict[str, list[FeatureAssignment]] = {}

    for spec_id, feat in sorted(assignments.items()):
        spec_status = roadmap_statuses.get(spec_id, "PLANNED") if roadmap_statuses is not None else "PLANNED"
        if roadmap_statuses is not None and spec_id not in roadmap_statuses:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="unknown_roadmap_spec",
                    message=f"Feature assignment '{spec_id}' does not exist in docs/roadmap/roadmap.yaml.",
                    items=[spec_id],
                )
            )
        if not feat.owner or feat.owner not in member_ids:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="unknown_owner",
                    message=f"Feature '{spec_id}' owner '{feat.owner}' is not in docs/team/roster.yaml.",
                    items=[spec_id, feat.owner],
                )
            )
        if feat.module and feat.module not in modules_by_id:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="unknown_module",
                    message=f"Feature '{spec_id}' references unknown module '{feat.module}'.",
                    items=[spec_id, feat.module],
                )
            )
        for s_ref in feat.shared_resources_used:
            if s_ref not in shared_by_id:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="unknown_shared_resource",
                        message=f"Feature '{spec_id}' references unknown shared resource '{s_ref}'.",
                        items=[spec_id, s_ref],
                    )
                )
        for cid in feat.provides_contracts:
            if cid not in contracts_by_id:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="missing_contract",
                        message=f"Feature '{spec_id}' provides missing contract '{cid}'.",
                        hint=f"Run 'atool team contract new {cid} --owner {feat.owner or '<owner>'}'.",
                        items=[spec_id, cid],
                    )
                )
        for cid in feat.consumes_contracts:
            if cid not in contracts_by_id:
                findings.append(
                    BoundaryFinding(
                        level="error",
                        code="missing_contract",
                        message=f"Feature '{spec_id}' consumes missing contract '{cid}'.",
                        items=[spec_id, cid],
                    )
                )
            elif spec_status not in _INACTIVE_SPEC_STATUSES:
                _check_consumed_contract_readiness(findings, f"Feature '{spec_id}'", contracts_by_id[cid])

        if spec_status not in _INACTIVE_SPEC_STATUSES:
            active_assignments.append(feat)
            for cid in feat.provides_contracts:
                feat_contract_providers.setdefault(cid, []).append(spec_id)
            for schema_name in feat.db_schemas:
                feat_db_claims.setdefault(schema_name.lower(), []).append(feat)

            # Check feature owned_paths against shared resources owned by someone else
            for sid, sres in shared_by_id.items():
                s_owner = str(sres.get("owner") or "").strip().lower()
                s_foundation = str(sres.get("foundation_spec") or "").strip()
                if feat.owner == s_owner or (s_foundation and feat.spec_id == s_foundation):
                    continue
                for fp in feat.owned_paths:
                    for sp in _str_list(sres.get("paths")):
                        if paths_overlap(fp, sp):
                            findings.append(
                                BoundaryFinding(
                                    level="error",
                                    code="shared_path_collision",
                                    message=(
                                        f"Feature '{spec_id}' (owner '{feat.owner}') path '{fp}' overlaps "
                                        f"shared resource '{sid}' path '{sp}' (owned by '{s_owner}')."
                                    ),
                                    hint="Consume the shared resource via shared_resources_used instead of claiming its path.",
                                    items=[spec_id, sid, fp, sp],
                                )
                            )

    # Duplicate contract providers among active features
    for cid, spec_ids in sorted(feat_contract_providers.items()):
        if len(spec_ids) > 1:
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="duplicate_contract_provider",
                    message=f"Contract '{cid}' is provided by multiple active features: {', '.join(spec_ids)}.",
                    items=[cid, *spec_ids],
                )
            )

    # DB schema conflicts among active features owned by different developers
    for schema_key, claimers in sorted(feat_db_claims.items()):
        distinct_owners = {c.owner for c in claimers}
        if len(claimers) > 1 and len(distinct_owners) > 1:
            ids = [c.spec_id for c in claimers]
            findings.append(
                BoundaryFinding(
                    level="error",
                    code="db_schema_conflict",
                    message=(
                        f"Database schema/table '{schema_key}' is claimed by multiple active features "
                        f"with different owners: {', '.join(ids)}."
                    ),
                    hint="Assign table ownership to one feature/module or move shared schema changes to a foundation spec.",
                    items=[schema_key, *ids],
                )
            )

    # Pairwise active feature path & migration overlaps across different owners
    for i in range(len(active_assignments)):
        for j in range(i + 1, len(active_assignments)):
            fa = active_assignments[i]
            fb = active_assignments[j]
            if fa.owner == fb.owner:
                continue
            for pa in fa.owned_paths:
                for pb in fb.owned_paths:
                    if paths_overlap(pa, pb):
                        findings.append(
                            BoundaryFinding(
                                level="error",
                                code="feature_path_overlap",
                                message=(
                                    f"Active features '{fa.spec_id}' ({fa.owner}: {pa}) and "
                                    f"'{fb.spec_id}' ({fb.owner}: {pb}) have overlapping owned_paths."
                                ),
                                hint="Narrow owned_paths or extract shared files into shared_resources.",
                                items=[fa.spec_id, fb.spec_id, pa, pb],
                            )
                        )
            for ma in fa.migration_paths:
                for mb in fb.migration_paths:
                    if paths_overlap(ma, mb):
                        findings.append(
                            BoundaryFinding(
                                level="error",
                                code="db_migration_path_overlap",
                                message=(
                                    f"Active features '{fa.spec_id}' ({fa.owner}: {ma}) and "
                                    f"'{fb.spec_id}' ({fb.owner}: {mb}) have overlapping DB migration paths."
                                ),
                                hint="Serialize migrations via depends_on or split migration ownership boundaries.",
                                items=[fa.spec_id, fb.spec_id, ma, mb],
                            )
                        )

    # Advisory DB doc check when database workflow is enabled and db_schemas are used
    any_db_claims = bool(mod_db_owners or feat_db_claims)
    if (
        any_db_claims
        and bool(config.get("workflow", {}).get("database", {}).get("enabled", False))
        and not paths.database_architecture_file.is_file()
    ):
        findings.append(
            BoundaryFinding(
                level="warn",
                code="missing_database_architecture",
                message="Modules/features declare db_schemas, but docs/database/architecture.md does not exist yet.",
                hint="Run /agentic-db to establish the canonical database architecture alongside team schema ownership.",
            )
        )

    errors = sum(1 for f in findings if f.level == "error")
    warnings = sum(1 for f in findings if f.level == "warn")
    exit_code = EXIT_ERROR if errors else (EXIT_WARN if warnings else EXIT_OK)
    summary = {
        "modules": len(modules_by_id),
        "shared_resources": len(shared_by_id),
        "contracts": len(contracts_by_id),
        "contracts_approved": sum(1 for c in contracts_by_id.values() if c.status == "approved"),
        "assigned_features": len(assignments),
        "errors": errors,
        "warnings": warnings,
    }
    return TeamValidationReport(
        valid=(errors == 0),
        exit_code=exit_code,
        findings=findings,
        summary=summary,
    )


def _check_consumed_contract_readiness(
    findings: list[BoundaryFinding],
    consumer_label: str,
    contract: ContractSummary,
) -> None:
    if contract.status != "approved" or contract.unresolved_ambiguities > 0:
        reason = (
            f"status is '{contract.status}'"
            if contract.status != "approved"
            else f"has {contract.unresolved_ambiguities} unresolved open question(s)"
        )
        findings.append(
            BoundaryFinding(
                level="warn",
                code="unapproved_consumed_contract",
                message=f"{consumer_label} consumes contract '{contract.id}', which {reason}.",
                hint=f"Resolve ambiguities and approve '{contract.path}' before parallel implementation starts.",
                items=[contract.id, contract.path],
            )
        )


def _load_roadmap_spec_statuses(paths: ProjectPaths) -> dict[str, str] | None:
    if not paths.roadmap_yaml_file.is_file():
        return None
    try:
        data = load_roadmap(paths)
    except RoadmapError:
        return None
    statuses: dict[str, str] = {}
    for phase in data.get("phases", []):
        if not isinstance(phase, dict):
            continue
        for spec in phase.get("specs", []):
            if isinstance(spec, dict) and spec.get("id"):
                statuses[str(spec["id"]).strip()] = str(spec.get("status", "PLANNED")).strip().upper()
    return statuses


def _index_modules_raw(arch_raw: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    raw_mods = arch_raw.get("modules", [])
    if isinstance(raw_mods, list):
        for mod in raw_mods:
            if isinstance(mod, dict) and mod.get("id"):
                result[str(mod["id"]).strip().lower()] = mod
    return result


def _str_list(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item).strip() for item in raw if str(item).strip()]
