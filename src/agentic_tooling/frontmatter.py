"""YAML frontmatter parsing, SHA-256 hashing, approval stamping, and drift detection."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from agentic_tooling import EXIT_ERROR, EXIT_OK, EXIT_WARN
from agentic_tooling.paths import ProjectPaths

_FRONTMATTER_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
_OPEN_QUESTIONS_HEADING_RE = re.compile(
    r"^(#{2,3})\s+.*open questions.*$", re.IGNORECASE | re.MULTILINE
)
_ANY_HEADING_RE = re.compile(r"^(#{1,6})\s+", re.MULTILINE)
_UNCHECKED_ITEM_RE = re.compile(r"^\s*[-*]\s+\[\s\]\s+(.+?)\s*$", re.MULTILINE)

VALID_STATUSES = {"draft", "approved", "not-applicable"}
VALID_ARTIFACTS = {
    "project-context",
    "database",
    "design",
    "roadmap",
    "spec",
    "fix",
    "batch",
    "architecture-map",
    "contract",
}
_TERMINAL_SPEC_STATUSES = {"IMPLEMENTED", "INTEGRATION COMPLETED", "SUPERSEDED"}


class ArtifactError(ValueError):
    """Raised when an artifact is missing or has invalid metadata/frontmatter."""


@dataclass
class CheckFinding:
    level: str  # "error" | "warn" | "info"
    artifact: str
    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "level": self.level,
            "artifact": self.artifact,
            "code": self.code,
            "message": self.message,
        }


@dataclass
class ArtifactState:
    name: str
    path: str
    exists: bool
    status: str | None = None
    version: int | None = None
    updated_at: str | None = None
    content_hash: str | None = None
    upstream_hashes: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "path": self.path,
            "exists": self.exists,
            "status": self.status,
            "version": self.version,
            "updated_at": self.updated_at,
            "content_hash": self.content_hash,
            "upstream_hashes": self.upstream_hashes,
        }


@dataclass
class CheckReport:
    phase: str | None
    artifacts: dict[str, ArtifactState]
    findings: list[CheckFinding]

    @property
    def has_errors(self) -> bool:
        return any(f.level == "error" for f in self.findings)

    @property
    def has_warnings(self) -> bool:
        return any(f.level == "warn" for f in self.findings)

    @property
    def exit_code(self) -> int:
        if self.has_errors:
            return EXIT_ERROR
        if self.has_warnings:
            return EXIT_WARN
        return EXIT_OK

    @property
    def summary_status(self) -> str:
        if self.has_errors:
            return "error"
        if self.has_warnings:
            return "warn"
        return "ok"

    def to_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase or "all",
            "status": self.summary_status,
            "exit_code": self.exit_code,
            "artifacts": {k: v.to_dict() for k, v in self.artifacts.items()},
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True)
class ApprovalResult:
    artifact: str
    files_updated: list[str]
    status: str
    version: int
    updated_at: str
    content_hash: str
    upstream_hashes: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact": self.artifact,
            "files_updated": self.files_updated,
            "artifact_status": self.status,
            "version": self.version,
            "updated_at": self.updated_at,
            "content_hash": self.content_hash,
            "upstream_hashes": self.upstream_hashes,
        }


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Split YAML frontmatter and Markdown body. Returns `(metadata, body)`."""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw_yaml = match.group(1)
    parsed = yaml.safe_load(raw_yaml)
    if parsed is None:
        metadata: dict[str, Any] = {}
    elif isinstance(parsed, dict):
        metadata = parsed
    else:
        raise ArtifactError("YAML frontmatter must be a mapping.")
    body = text[match.end() :]
    return metadata, body


def render_frontmatter(metadata: dict[str, Any], body: str) -> str:
    """Serialize metadata dict + Markdown body back into a single document string."""
    dumped = yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True, width=1000).strip()
    clean_body = body.lstrip("\r\n")
    return f"---\n{dumped}\n---\n\n{clean_body}"


def compute_body_hash(body: str) -> str:
    """Return deterministic SHA-256 hex digest of normalized Markdown body text."""
    normalized = body.replace("\r\n", "\n").replace("\r", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def compute_payload_hash(payload: Any) -> str:
    """Return deterministic SHA-256 hex digest of a structured YAML/JSON payload."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def find_unresolved_ambiguities(body: str) -> list[str]:
    """Return unchecked `- [ ]` items inside any `## Open Questions ...` section of `body`."""
    unresolved: list[str] = []
    for match in _OPEN_QUESTIONS_HEADING_RE.finditer(body):
        section_level = len(match.group(1))
        start = match.end()
        end = len(body)
        for next_heading in _ANY_HEADING_RE.finditer(body, pos=start):
            if len(next_heading.group(1)) <= section_level:
                end = next_heading.start()
                break
        section_text = body[start:end]
        for item_match in _UNCHECKED_ITEM_RE.finditer(section_text):
            unresolved.append(item_match.group(1).strip())
    return unresolved


def read_markdown_artifact(path: Path, name: str) -> ArtifactState:
    """Inspect a Markdown artifact with YAML frontmatter."""
    rel = path.as_posix()
    if not path.is_file():
        return ArtifactState(name=name, path=rel, exists=False)
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    upstream = meta.get("upstream_hashes")
    return ArtifactState(
        name=name,
        path=rel,
        exists=True,
        status=str(meta["status"]) if "status" in meta and meta["status"] is not None else None,
        version=int(meta["version"]) if "version" in meta and meta["version"] is not None else None,
        updated_at=str(meta["updated_at"]) if meta.get("updated_at") else None,
        content_hash=compute_body_hash(body),
        upstream_hashes=dict(upstream) if isinstance(upstream, dict) else {},
    )


def read_roadmap_artifact(path: Path) -> ArtifactState:
    """Inspect `docs/roadmap/roadmap.yaml` metadata and phases hash."""
    rel = path.as_posix()
    if not path.is_file():
        return ArtifactState(name="roadmap", path=rel, exists=False)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ArtifactError(f"Roadmap YAML must be a mapping: {path}")
    meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    phases = raw.get("phases", [])
    upstream = meta.get("upstream_hashes")
    return ArtifactState(
        name="roadmap",
        path=rel,
        exists=True,
        status=str(meta["status"]) if "status" in meta and meta["status"] is not None else None,
        version=int(meta["version"]) if "version" in meta and meta["version"] is not None else None,
        updated_at=str(meta["updated_at"]) if meta.get("updated_at") else None,
        content_hash=compute_payload_hash(phases),
        upstream_hashes=dict(upstream) if isinstance(upstream, dict) else {},
    )


def read_architecture_map_artifact(path: Path) -> ArtifactState:
    """Inspect `docs/team/architecture-map.yaml` metadata and structural payload hash."""
    rel = path.as_posix()
    if not path.is_file():
        return ArtifactState(name="architecture-map", path=rel, exists=False)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ArtifactError(f"Architecture map YAML must be a mapping: {path}")
    meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    payload = {
        "modules": raw.get("modules", []),
        "shared_resources": raw.get("shared_resources", []),
    }
    upstream = meta.get("upstream_hashes")
    return ArtifactState(
        name="architecture-map",
        path=rel,
        exists=True,
        status=str(meta["status"]) if "status" in meta and meta["status"] is not None else None,
        version=int(meta["version"]) if "version" in meta and meta["version"] is not None else None,
        updated_at=str(meta["updated_at"]) if meta.get("updated_at") else None,
        content_hash=compute_payload_hash(payload),
        upstream_hashes=dict(upstream) if isinstance(upstream, dict) else {},
    )


def check_project_state(
    paths: ProjectPaths,
    config: dict[str, Any],
    phase: str | None = None,
    spec_id: str | None = None,
) -> CheckReport:
    """Evaluate artifact approvals and upstream SHA-256 hash drift across phases."""
    findings: list[CheckFinding] = []
    artifacts: dict[str, ArtifactState] = {}

    db_enabled = bool(config.get("workflow", {}).get("database", {}).get("enabled", True))
    design_enabled = bool(config.get("workflow", {}).get("design", {}).get("enabled", True))
    team_mode = str(config.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"
    norm_phase = phase.strip().lower() if phase else None

    try:
        ctx_state = read_markdown_artifact(paths.project_context_file, "project-context")
    except (ArtifactError, yaml.YAMLError) as exc:
        ctx_state = ArtifactState(
            name="project-context",
            path=paths.project_context_file.as_posix(),
            exists=paths.project_context_file.is_file(),
        )
        findings.append(CheckFinding("error", "project-context", "invalid_frontmatter", str(exc)))
    artifacts["project-context"] = ctx_state

    try:
        db_state = read_markdown_artifact(paths.database_architecture_file, "database")
    except (ArtifactError, yaml.YAMLError) as exc:
        db_state = ArtifactState(
            name="database",
            path=paths.database_architecture_file.as_posix(),
            exists=paths.database_architecture_file.is_file(),
        )
        findings.append(CheckFinding("error", "database", "invalid_frontmatter", str(exc)))
    if not db_enabled and not db_state.exists:
        db_state.status = "not-applicable"
    artifacts["database"] = db_state

    try:
        design_state = read_markdown_artifact(paths.design_system_file, "design")
    except (ArtifactError, yaml.YAMLError) as exc:
        design_state = ArtifactState(
            name="design",
            path=paths.design_system_file.as_posix(),
            exists=paths.design_system_file.is_file(),
        )
        findings.append(CheckFinding("error", "design", "invalid_frontmatter", str(exc)))
    if not design_enabled and not design_state.exists:
        design_state.status = "not-applicable"
    artifacts["design"] = design_state

    try:
        roadmap_state = read_roadmap_artifact(paths.roadmap_yaml_file)
    except (ArtifactError, yaml.YAMLError) as exc:
        roadmap_state = ArtifactState(
            name="roadmap",
            path=paths.roadmap_yaml_file.as_posix(),
            exists=paths.roadmap_yaml_file.is_file(),
        )
        findings.append(CheckFinding("error", "roadmap", "invalid_yaml", str(exc)))
    artifacts["roadmap"] = roadmap_state

    roadmap_spec_statuses = _load_roadmap_spec_statuses(paths)
    known_spec_ids = set(roadmap_spec_statuses)

    if paths.specs_dir.is_dir():
        for spec_folder in sorted(paths.specs_dir.iterdir()):
            if not spec_folder.is_dir():
                continue
            spec_md = spec_folder / "spec.md"
            fix_md = spec_folder / "fix.md"
            if spec_md.is_file():
                target_file = spec_md
                key = f"spec:{spec_folder.name}"
            elif fix_md.is_file():
                target_file = fix_md
                key = f"fix:{spec_folder.name}"
            else:
                continue
            try:
                spec_state = read_markdown_artifact(target_file, key)
            except (ArtifactError, yaml.YAMLError) as exc:
                spec_state = ArtifactState(name=key, path=target_file.as_posix(), exists=True)
                findings.append(CheckFinding("error", key, "invalid_frontmatter", str(exc)))
            artifacts[key] = spec_state

    if paths.changes_dir.is_dir():
        for batch_file in sorted(paths.changes_dir.glob("*.md")):
            key = f"batch:{batch_file.stem}"
            try:
                batch_state = read_markdown_artifact(batch_file, key)
            except (ArtifactError, yaml.YAMLError) as exc:
                batch_state = ArtifactState(name=key, path=batch_file.as_posix(), exists=True)
                findings.append(CheckFinding("error", key, "invalid_frontmatter", str(exc)))
            artifacts[key] = batch_state

    arch_state: ArtifactState | None = None
    contract_states: dict[str, ArtifactState] = {}
    if team_mode:
        if paths.team_architecture_map_file.is_file():
            try:
                arch_state = read_architecture_map_artifact(paths.team_architecture_map_file)
            except (ArtifactError, yaml.YAMLError) as exc:
                arch_state = ArtifactState(
                    name="architecture-map",
                    path=paths.team_architecture_map_file.as_posix(),
                    exists=True,
                )
                findings.append(
                    CheckFinding("error", "architecture-map", "invalid_yaml", str(exc))
                )
            artifacts["architecture-map"] = arch_state
        if paths.team_contracts_dir.is_dir():
            for contract_file in sorted(paths.team_contracts_dir.glob("*.md")):
                cid = contract_file.stem.strip().lower()
                key = f"contract:{cid}"
                try:
                    c_state = read_markdown_artifact(contract_file, key)
                except (ArtifactError, yaml.YAMLError) as exc:
                    c_state = ArtifactState(
                        name=key, path=contract_file.as_posix(), exists=True
                    )
                    findings.append(CheckFinding("error", key, "invalid_frontmatter", str(exc)))
                artifacts[key] = c_state
                contract_states[cid] = c_state

    db_active = db_enabled and db_state.status != "not-applicable"
    design_active = design_enabled and design_state.status != "not-applicable"

    # Prerequisite & gate evaluation per requested phase
    if norm_phase in {"context", "grill"}:
        if norm_phase == "grill" and spec_id:
            target_path, target_label = _resolve_target_change_doc(paths, spec_id)
            if target_path is None:
                findings.append(
                    CheckFinding(
                        "warn",
                        spec_id,
                        "missing_artifact",
                        f"Draft document for '{spec_id}' not found in specs/ or docs/changes/. "
                        "Run /agentic-feature or /agentic-fix first.",
                    )
                )
            else:
                _meta, body = parse_frontmatter(target_path.read_text(encoding="utf-8"))
                unresolved = find_unresolved_ambiguities(body)
                if unresolved:
                    findings.append(
                        CheckFinding(
                            "info",
                            f"{target_label}:{spec_id}",
                            "open_ambiguities",
                            f"{len(unresolved)} unresolved item(s) under 'Open Questions & Ambiguities' ready for grilling.",
                        )
                    )
        elif not ctx_state.exists:
            findings.append(
                CheckFinding(
                    "warn",
                    "project-context",
                    "missing_artifact",
                    "docs/context/project-context.md does not exist yet. Run /agentic-context first.",
                )
            )
    elif norm_phase == "db":
        _require_approved(ctx_state, findings, label="Project Context (Phase 3)")
        if db_active and db_state.exists:
            _check_upstream_hash(db_state, "project_context", ctx_state, findings)
    elif norm_phase == "design":
        _require_approved(ctx_state, findings, label="Project Context (Phase 3)")
        if design_active and design_state.exists:
            _check_upstream_hash(design_state, "project_context", ctx_state, findings)
    elif norm_phase == "roadmap":
        _require_approved(ctx_state, findings, label="Project Context (Phase 3)")
        if db_active:
            _require_approved(db_state, findings, label="Database Architecture (Phase 4a)")
            if db_state.exists:
                _check_upstream_hash(db_state, "project_context", ctx_state, findings)
        if design_active:
            _require_approved(design_state, findings, label="Design System (Phase 4b)")
            if design_state.exists:
                _check_upstream_hash(design_state, "project_context", ctx_state, findings)
        if roadmap_state.exists:
            _check_upstream_hash(roadmap_state, "project_context", ctx_state, findings)
            if db_active and db_state.exists:
                _check_upstream_hash(roadmap_state, "database", db_state, findings)
            if design_active and design_state.exists:
                _check_upstream_hash(roadmap_state, "design", design_state, findings)
    elif norm_phase in {"feature", "fix"}:
        _require_approved(ctx_state, findings, label="Project Context (Phase 3)")
        if db_active and db_state.exists:
            _require_approved(db_state, findings, label="Database Architecture (Phase 4a)")
            _check_upstream_hash(db_state, "project_context", ctx_state, findings)
        if design_active and design_state.exists:
            _require_approved(design_state, findings, label="Design System (Phase 4b)")
            _check_upstream_hash(design_state, "project_context", ctx_state, findings)
        if roadmap_state.exists:
            _check_upstream_hash(roadmap_state, "project_context", ctx_state, findings)
            if db_active and db_state.exists:
                _check_upstream_hash(roadmap_state, "database", db_state, findings)
            if design_active and design_state.exists:
                _check_upstream_hash(roadmap_state, "design", design_state, findings)
    elif norm_phase in {"spec", "plan", "implement", "verify"}:
        is_day2_spec = bool(spec_id and spec_id.strip().upper().startswith(("FEAT-", "FIX-")))
        _require_approved(ctx_state, findings, label="Project Context (Phase 3)")
        if db_active and (not is_day2_spec or db_state.exists):
            _require_approved(db_state, findings, label="Database Architecture (Phase 4a)")
        if design_active and (not is_day2_spec or design_state.exists):
            _require_approved(design_state, findings, label="Design System (Phase 4b)")
        _require_approved(roadmap_state, findings, label="Development Roadmap (Phase 5)")
        if db_active and db_state.exists:
            _check_upstream_hash(db_state, "project_context", ctx_state, findings)
        if design_active and design_state.exists:
            _check_upstream_hash(design_state, "project_context", ctx_state, findings)
        if roadmap_state.exists:
            _check_upstream_hash(roadmap_state, "project_context", ctx_state, findings)
            if db_active and db_state.exists:
                _check_upstream_hash(roadmap_state, "database", db_state, findings)
            if design_active and design_state.exists:
                _check_upstream_hash(roadmap_state, "design", design_state, findings)
        if norm_phase in {"plan", "implement", "verify"} and spec_id:
            _check_spec_readiness_gate(paths, spec_id, findings)
            if team_mode:
                _check_team_spec_contracts_and_drift(
                    paths, spec_id, artifacts, arch_state, contract_states, findings
                )
    else:
        # Full project check across all existing artifacts
        if ctx_state.exists and ctx_state.status != "approved":
            findings.append(
                CheckFinding(
                    "warn",
                    "project-context",
                    "not_approved",
                    f"docs/context/project-context.md status is '{ctx_state.status or 'unset'}' (expected 'approved').",
                )
            )
        if db_active and db_state.exists:
            if db_state.status != "approved":
                findings.append(
                    CheckFinding(
                        "warn",
                        "database",
                        "not_approved",
                        f"docs/database/architecture.md status is '{db_state.status or 'unset'}' (expected 'approved').",
                    )
                )
            _check_upstream_hash(db_state, "project_context", ctx_state, findings)
        if design_active and design_state.exists:
            if design_state.status != "approved":
                findings.append(
                    CheckFinding(
                        "warn",
                        "design",
                        "not_approved",
                        f"docs/design/design-system.md status is '{design_state.status or 'unset'}' (expected 'approved').",
                    )
                )
            _check_upstream_hash(design_state, "project_context", ctx_state, findings)
        if roadmap_state.exists:
            if roadmap_state.status != "approved":
                findings.append(
                    CheckFinding(
                        "warn",
                        "roadmap",
                        "not_approved",
                        f"docs/roadmap/roadmap.yaml status is '{roadmap_state.status or 'unset'}' (expected 'approved').",
                    )
                )
            _check_upstream_hash(roadmap_state, "project_context", ctx_state, findings)
            if db_active and db_state.exists:
                _check_upstream_hash(roadmap_state, "database", db_state, findings)
            if design_active and design_state.exists:
                _check_upstream_hash(roadmap_state, "design", design_state, findings)
        for key, state in artifacts.items():
            if key.startswith(("spec:", "fix:")):
                folder_name = key.split(":", 1)[1]
                matched_id = _extract_spec_id_from_folder(folder_name, known_spec_ids)
                if matched_id and roadmap_spec_statuses.get(matched_id) in _TERMINAL_SPEC_STATUSES:
                    continue
                _check_upstream_hash(state, "project_context", ctx_state, findings)
                if db_active and db_state.exists:
                    _check_upstream_hash(state, "database", db_state, findings)
                if design_active and design_state.exists:
                    _check_upstream_hash(state, "design", design_state, findings)
                if team_mode:
                    if arch_state is not None and arch_state.exists:
                        _check_upstream_hash(state, "architecture_map", arch_state, findings)
                    for u_key in state.upstream_hashes:
                        if u_key.startswith("contract:"):
                            cid = u_key.split(":", 1)[1].strip().lower()
                            c_up = contract_states.get(cid)
                            if c_up is not None and c_up.exists:
                                _check_upstream_hash(state, u_key, c_up, findings)
        if team_mode:
            require_arch_map = bool(
                config.get("workflow", {}).get("team", {}).get("require_architecture_map", False)
            )
            if arch_state is not None and arch_state.exists:
                if require_arch_map and arch_state.status != "approved":
                    findings.append(
                        CheckFinding(
                            "warn",
                            "architecture-map",
                            "not_approved",
                            f"docs/team/architecture-map.yaml status is '{arch_state.status or 'unset'}' (expected 'approved').",
                        )
                    )
                if require_arch_map or arch_state.status == "approved":
                    _check_upstream_hash(arch_state, "project_context", ctx_state, findings)
                    if db_active and db_state.exists:
                        _check_upstream_hash(arch_state, "database", db_state, findings)
                    if design_active and design_state.exists:
                        _check_upstream_hash(arch_state, "design", design_state, findings)
            for cid, c_state in sorted(contract_states.items()):
                if c_state.status != "approved":
                    findings.append(
                        CheckFinding(
                            "warn",
                            f"contract:{cid}",
                            "not_approved",
                            f"docs/team/contracts/{cid}.md status is '{c_state.status or 'unset'}' (expected 'approved').",
                        )
                    )
                _check_upstream_hash(c_state, "project_context", ctx_state, findings)
                if arch_state is not None and arch_state.exists:
                    _check_upstream_hash(c_state, "architecture_map", arch_state, findings)

    if team_mode and norm_phase in {"roadmap", "feature", "fix", "spec", "plan", "implement", "verify"}:
        _check_team_phase_authorization(paths, config, norm_phase, spec_id, findings)

    return CheckReport(phase=norm_phase, artifacts=artifacts, findings=findings)


def compute_current_upstream_hashes(
    paths: ProjectPaths,
    config: dict[str, Any],
) -> dict[str, str]:
    """Compute current SHA-256 content hashes for active upstream canonical docs."""
    db_enabled = bool(config.get("workflow", {}).get("database", {}).get("enabled", True))
    design_enabled = bool(config.get("workflow", {}).get("design", {}).get("enabled", True))

    ctx_hash = (
        read_markdown_artifact(paths.project_context_file, "project-context").content_hash
        if paths.project_context_file.is_file()
        else None
    )
    db_art = (
        read_markdown_artifact(paths.database_architecture_file, "database")
        if paths.database_architecture_file.is_file()
        else None
    )
    design_art = (
        read_markdown_artifact(paths.design_system_file, "design")
        if paths.design_system_file.is_file()
        else None
    )

    upstream: dict[str, str] = {}
    if ctx_hash:
        upstream["project_context"] = ctx_hash
    if db_enabled and db_art and db_art.content_hash and db_art.status != "not-applicable":
        upstream["database"] = db_art.content_hash
    if (
        design_enabled
        and design_art
        and design_art.content_hash
        and design_art.status != "not-applicable"
    ):
        upstream["design"] = design_art.content_hash
    return upstream


def approve_artifact(
    paths: ProjectPaths,
    config: dict[str, Any],
    artifact: str,
    spec_id: str | None = None,
    status: str = "approved",
    force: bool = False,
) -> ApprovalResult:
    """Stamp an artifact (`project-context`, `database`, `design`, `roadmap`, `spec`, `fix`, or `batch`) as approved."""
    norm_artifact = artifact.strip().lower()
    if norm_artifact not in VALID_ARTIFACTS:
        raise ArtifactError(
            f"Unknown artifact '{artifact}'. Choose from: {', '.join(sorted(VALID_ARTIFACTS))}"
        )
    if status not in VALID_STATUSES:
        raise ArtifactError(f"Invalid status '{status}'.")

    from agentic_tooling.team_auth import require_authorized

    if norm_artifact in {
        "project-context",
        "database",
        "design",
        "roadmap",
        "architecture-map",
        "contract",
        "batch",
    }:
        require_authorized(
            paths,
            config,
            action="approve.project",
            spec_id=spec_id,
            force=force,
        )

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    upstream = compute_current_upstream_hashes(paths, config)
    ctx_hash = upstream.get("project_context")

    if norm_artifact == "project-context":
        if not paths.project_context_file.is_file():
            raise ArtifactError(
                f"Missing {paths.project_context_file}. Run /agentic-context first."
            )
        version, content_hash = _stamp_markdown(
            paths.project_context_file,
            artifact_name="project-context",
            status=status,
            now=now,
            upstream_hashes={},
        )
        return ApprovalResult(
            artifact="project-context",
            files_updated=[paths.project_context_file.relative_to(paths.root).as_posix()],
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes={},
        )

    if norm_artifact == "database":
        if not paths.database_architecture_file.is_file():
            raise ArtifactError(
                f"Missing {paths.database_architecture_file}. Run /agentic-db first."
            )
        db_upstream = {"project_context": ctx_hash} if ctx_hash else {}
        updated_files: list[str] = []
        version, content_hash = _stamp_markdown(
            paths.database_architecture_file,
            artifact_name="database-architecture",
            status=status,
            now=now,
            upstream_hashes=db_upstream,
        )
        updated_files.append(paths.database_architecture_file.relative_to(paths.root).as_posix())
        if paths.database_erd_file.is_file():
            _stamp_markdown(
                paths.database_erd_file,
                artifact_name="database-erd",
                status=status,
                now=now,
                upstream_hashes=db_upstream,
            )
            updated_files.append(paths.database_erd_file.relative_to(paths.root).as_posix())
        return ApprovalResult(
            artifact="database",
            files_updated=updated_files,
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes=db_upstream,
        )

    if norm_artifact == "design":
        if not paths.design_system_file.is_file():
            raise ArtifactError(f"Missing {paths.design_system_file}. Run /agentic-design first.")
        design_upstream = {"project_context": ctx_hash} if ctx_hash else {}
        version, content_hash = _stamp_markdown(
            paths.design_system_file,
            artifact_name="design-system",
            status=status,
            now=now,
            upstream_hashes=design_upstream,
        )
        return ApprovalResult(
            artifact="design",
            files_updated=[paths.design_system_file.relative_to(paths.root).as_posix()],
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes=design_upstream,
        )

    if norm_artifact == "roadmap":
        if not paths.roadmap_yaml_file.is_file():
            raise ArtifactError(f"Missing {paths.roadmap_yaml_file}. Run /agentic-roadmap first.")
        raw = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ArtifactError("docs/roadmap/roadmap.yaml must be a YAML mapping.")
        meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
        version = int(meta.get("version", 0)) + 1
        raw["metadata"] = {
            "artifact": "roadmap",
            "status": status,
            "version": version,
            "updated_at": now,
            "upstream_hashes": upstream,
        }
        paths.roadmap_yaml_file.write_text(
            yaml.safe_dump(raw, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
            newline="\n",
        )
        content_hash = compute_payload_hash(raw.get("phases", []))
        return ApprovalResult(
            artifact="roadmap",
            files_updated=[paths.roadmap_yaml_file.relative_to(paths.root).as_posix()],
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes=upstream,
        )

    if norm_artifact == "architecture-map":
        if not paths.team_architecture_map_file.is_file():
            raise ArtifactError(
                f"Missing {paths.team_architecture_map_file}. Run 'atool team init' first."
            )
        raw = yaml.safe_load(paths.team_architecture_map_file.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ArtifactError("docs/team/architecture-map.yaml must be a YAML mapping.")
        meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
        version = int(meta.get("version", 0)) + 1
        raw["metadata"] = {
            "artifact": "architecture-map",
            "status": status,
            "version": version,
            "updated_at": now,
            "upstream_hashes": upstream,
        }
        header = (
            "# Agentic Tooling (atool) Team Architecture & Boundary Map\n"
            "# Defines module ownership, file/directory globs, shared resources, and DB schema boundaries.\n\n"
        )
        paths.team_architecture_map_file.write_text(
            header + yaml.safe_dump(raw, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
            newline="\n",
        )
        content_hash = compute_payload_hash(
            {
                "modules": raw.get("modules", []),
                "shared_resources": raw.get("shared_resources", []),
            }
        )
        return ApprovalResult(
            artifact="architecture-map",
            files_updated=[paths.team_architecture_map_file.relative_to(paths.root).as_posix()],
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes=upstream,
        )

    if norm_artifact == "contract":
        if not spec_id:
            raise ArtifactError(
                "Contract ID is required when approving a contract (e.g., 'atool approve contract auth-api')."
            )
        cid = spec_id.strip().lower()
        contract_md = paths.team_contracts_dir / f"{cid}.md"
        if not contract_md.is_file():
            raise ArtifactError(
                f"Contract file not found: docs/team/contracts/{cid}.md. "
                f"Create it with 'atool team contract new {cid} --owner <id>'."
            )
        if status == "approved" and not force:
            _meta, raw_body = parse_frontmatter(contract_md.read_text(encoding="utf-8"))
            unresolved = find_unresolved_ambiguities(raw_body)
            if unresolved:
                raise ArtifactError(
                    f"Cannot approve contract:{cid}: {len(unresolved)} unresolved item(s) remain "
                    "under 'Open Questions & Ambiguities'. Resolve them first (or pass --force to override)."
                )
        contract_upstream = dict(upstream)
        if paths.team_architecture_map_file.is_file():
            arch_hash = read_architecture_map_artifact(paths.team_architecture_map_file).content_hash
            if arch_hash:
                contract_upstream["architecture_map"] = arch_hash
        version, content_hash = _stamp_markdown(
            contract_md,
            artifact_name="contract",
            status=status,
            now=now,
            upstream_hashes=contract_upstream,
            preserve_extra_keys=True,
        )
        return ApprovalResult(
            artifact=f"contract:{cid}",
            files_updated=[contract_md.relative_to(paths.root).as_posix()],
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes=contract_upstream,
        )

    # norm_artifact in {"spec", "fix", "batch"}
    if not spec_id:
        examples = {"fix": "FIX-001", "batch": "BATCH-001", "spec": "P1-S1"}
        example = examples[norm_artifact]
        raise ArtifactError(
            f"ID is required when approving a {norm_artifact} (e.g., 'atool approve {norm_artifact} {example}')."
        )

    if norm_artifact in {"spec", "fix"}:
        require_authorized(
            paths,
            config,
            action="spec.approve",
            spec_id=spec_id,
            force=force,
        )

    if norm_artifact == "batch":
        target_md = paths.find_batch_file(spec_id)
        if target_md is None:
            raise ArtifactError(
                f"Batch intake file not found for '{spec_id}' under docs/changes/."
            )
        label = "batch"
    else:
        spec_folder = paths.find_spec_dir(spec_id)
        if spec_folder is None:
            raise ArtifactError(f"Spec workspace not found for '{spec_id}'.")

        if norm_artifact == "fix":
            target_md = spec_folder / "fix.md"
            if not target_md.is_file():
                raise ArtifactError(f"fix.md not found in workspace '{spec_folder.name}'.")
            label = "fix"
        else:
            spec_md = spec_folder / "spec.md"
            fix_md = spec_folder / "fix.md"
            if spec_md.is_file():
                target_md = spec_md
                label = "spec"
            elif fix_md.is_file():
                target_md = fix_md
                label = "fix"
            else:
                raise ArtifactError(
                    f"Neither spec.md nor fix.md found in workspace '{spec_folder.name}'."
                )

    if status == "approved" and not force:
        _meta, raw_body = parse_frontmatter(target_md.read_text(encoding="utf-8"))
        unresolved = find_unresolved_ambiguities(raw_body)
        if unresolved:
            raise ArtifactError(
                f"Cannot approve {label}:{spec_id}: {len(unresolved)} unresolved item(s) remain "
                f"under 'Open Questions & Ambiguities'. Run /agentic-grill {spec_id} first "
                "(or pass --force to override)."
            )

    spec_upstream = dict(upstream)
    team_mode = str(config.get("workflow", {}).get("mode", "individual")).strip().lower() == "team"
    if team_mode and label in {"spec", "fix"} and spec_id:
        if paths.team_architecture_map_file.is_file():
            arch_hash = read_architecture_map_artifact(paths.team_architecture_map_file).content_hash
            if arch_hash:
                spec_upstream["architecture_map"] = arch_hash
        for cid in _read_feature_contract_ids(paths, spec_id):
            c_path = paths.team_contracts_dir / f"{cid}.md"
            if c_path.is_file():
                c_hash = read_markdown_artifact(c_path, f"contract:{cid}").content_hash
                if c_hash:
                    spec_upstream[f"contract:{cid}"] = c_hash

    version, content_hash = _stamp_markdown(
        target_md,
        artifact_name=f"{label}:{spec_id}",
        status=status,
        now=now,
        upstream_hashes=spec_upstream,
    )
    return ApprovalResult(
        artifact=f"{label}:{spec_id}",
        files_updated=[target_md.relative_to(paths.root).as_posix()],
        status=status,
        version=version,
        updated_at=now,
        content_hash=content_hash,
        upstream_hashes=spec_upstream,
    )


def _stamp_markdown(
    path: Path,
    artifact_name: str,
    status: str,
    now: str,
    upstream_hashes: dict[str, str],
    preserve_extra_keys: bool = False,
) -> tuple[int, str]:
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    version = int(meta.get("version", 0)) + 1
    new_meta: dict[str, Any] = {
        "artifact": meta.get("artifact", artifact_name),
    }
    if preserve_extra_keys:
        for key, value in meta.items():
            if key not in {"artifact", "status", "version", "updated_at", "upstream_hashes"}:
                new_meta[key] = value
    new_meta["status"] = status
    new_meta["version"] = version
    new_meta["updated_at"] = now
    if upstream_hashes:
        new_meta["upstream_hashes"] = upstream_hashes
    path.write_text(render_frontmatter(new_meta, body), encoding="utf-8", newline="\n")
    return version, compute_body_hash(body)


def _read_feature_contract_ids(paths: ProjectPaths, spec_id: str) -> list[str]:
    feat_file = paths.team_features_dir / f"{spec_id.strip()}.yaml"
    if not feat_file.is_file():
        return []
    try:
        raw = yaml.safe_load(feat_file.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return []
    if not isinstance(raw, dict):
        return []
    ids: list[str] = []
    for field_name in ("consumes_contracts", "provides_contracts"):
        vals = raw.get(field_name) or []
        if isinstance(vals, list):
            for item in vals:
                clean = str(item).strip().lower()
                if clean and clean not in ids:
                    ids.append(clean)
    return ids


def _check_team_phase_authorization(
    paths: ProjectPaths,
    config: dict[str, Any],
    norm_phase: str,
    spec_id: str | None,
    findings: list[CheckFinding],
) -> None:
    from agentic_tooling.team_auth import authorize_action

    clean_spec = str(spec_id or "").strip() or None
    auth_action: str | None = None
    if norm_phase == "feature":
        auth_action = "spec.draft" if clean_spec else "roadmap.create_feature"
    elif norm_phase == "fix":
        auth_action = "spec.draft" if clean_spec else "roadmap.create_fix"
    elif norm_phase == "roadmap":
        auth_action = "approve.project"
    elif norm_phase == "spec" and clean_spec:
        auth_action = "spec.draft"
    elif norm_phase == "plan" and clean_spec:
        auth_action = "spec.plan"
    elif norm_phase == "implement" and clean_spec:
        auth_action = "spec.implement"
    elif norm_phase == "verify" and clean_spec:
        auth_action = "spec.verify"

    if auth_action is None:
        return

    decision = authorize_action(
        paths,
        config,
        action=auth_action,
        spec_id=clean_spec,
        allow_explicit_dev=False,
    )
    if not decision.allowed:
        msg = decision.reason
        if decision.hint:
            msg = f"{msg} {decision.hint}"
        findings.append(CheckFinding("error", "team-auth", decision.code, msg))


def _check_team_spec_contracts_and_drift(
    paths: ProjectPaths,
    spec_id: str,
    artifacts: dict[str, ArtifactState],
    arch_state: ArtifactState | None,
    contract_states: dict[str, ArtifactState],
    findings: list[CheckFinding],
) -> None:
    feat_file = paths.team_features_dir / f"{spec_id.strip()}.yaml"
    if not feat_file.is_file():
        return
    try:
        raw = yaml.safe_load(feat_file.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return
    if not isinstance(raw, dict):
        return

    consumes = raw.get("consumes_contracts") or []
    if isinstance(consumes, list):
        for item in consumes:
            cid = str(item).strip().lower()
            if not cid:
                continue
            c_state = contract_states.get(cid)
            if c_state is None or not c_state.exists:
                findings.append(
                    CheckFinding(
                        "warn",
                        f"contract:{cid}",
                        "missing_contract",
                        f"Spec '{spec_id}' consumes missing contract 'docs/team/contracts/{cid}.md'.",
                    )
                )
                continue
            if c_state.status != "approved":
                findings.append(
                    CheckFinding(
                        "warn",
                        f"contract:{cid}",
                        "unapproved_contract",
                        f"Spec '{spec_id}' consumes contract '{cid}' whose status is '{c_state.status or 'unset'}' (expected 'approved').",
                    )
                )
            else:
                c_path = paths.team_contracts_dir / f"{cid}.md"
                if c_path.is_file():
                    _, c_body = parse_frontmatter(c_path.read_text(encoding="utf-8"))
                    unresolved = find_unresolved_ambiguities(c_body)
                    if unresolved:
                        findings.append(
                            CheckFinding(
                                "warn",
                                f"contract:{cid}",
                                "unapproved_contract",
                                f"Spec '{spec_id}' consumes contract '{cid}' which still has {len(unresolved)} unresolved open question(s).",
                            )
                        )

    # Check spec upstream drift against architecture_map and recorded contract hashes
    spec_folder = paths.find_spec_dir(spec_id)
    if spec_folder is None:
        return
    spec_state = artifacts.get(f"spec:{spec_folder.name}") or artifacts.get(f"fix:{spec_folder.name}")
    if spec_state is None:
        return
    if arch_state is not None and arch_state.exists:
        _check_upstream_hash(spec_state, "architecture_map", arch_state, findings)
    for u_key in spec_state.upstream_hashes:
        if u_key.startswith("contract:"):
            cid = u_key.split(":", 1)[1].strip().lower()
            c_up = contract_states.get(cid)
            if c_up is not None and c_up.exists:
                _check_upstream_hash(spec_state, u_key, c_up, findings)


def _load_roadmap_spec_statuses(paths: ProjectPaths) -> dict[str, str]:
    """Return `{spec_id: UPPER_STATUS}` from `docs/roadmap/roadmap.yaml`, or empty if absent/invalid."""
    if not paths.roadmap_yaml_file.is_file():
        return {}
    try:
        raw = yaml.safe_load(paths.roadmap_yaml_file.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    if not isinstance(raw, dict):
        return {}
    statuses: dict[str, str] = {}
    for phase in raw.get("phases", []):
        if not isinstance(phase, dict):
            continue
        for spec in phase.get("specs", []):
            if not isinstance(spec, dict):
                continue
            sid = str(spec.get("id", "")).strip()
            if sid:
                statuses[sid] = str(spec.get("status", "PLANNED")).strip().upper()
    return statuses


def _extract_spec_id_from_folder(folder_name: str, known_ids: set[str]) -> str | None:
    """Match a `specs/<id>-<slug>` folder name to its roadmap spec ID."""
    if folder_name in known_ids:
        return folder_name
    for sid in sorted(known_ids, key=len, reverse=True):
        if folder_name.startswith(f"{sid}-"):
            return sid
    return None


def _resolve_target_change_doc(paths: ProjectPaths, target_id: str) -> tuple[Path | None, str]:
    """Locate a `spec.md`, `fix.md`, or `docs/changes/BATCH-*.md` for `target_id`."""
    batch_file = paths.find_batch_file(target_id)
    if batch_file is not None:
        return batch_file, "batch"
    spec_folder = paths.find_spec_dir(target_id)
    if spec_folder is not None:
        if (spec_folder / "fix.md").is_file():
            return spec_folder / "fix.md", "fix"
        if (spec_folder / "spec.md").is_file():
            return spec_folder / "spec.md", "spec"
    return None, "spec"


def _check_spec_readiness_gate(
    paths: ProjectPaths,
    spec_id: str,
    findings: list[CheckFinding],
) -> None:
    """Ensure target spec/fix exists, is explicitly approved, and has zero open ambiguities."""
    target_path, label = _resolve_target_change_doc(paths, spec_id)
    if target_path is None:
        findings.append(
            CheckFinding(
                "warn",
                f"{label}:{spec_id}",
                "missing_spec",
                f"Workspace document for '{spec_id}' not found. Run /agentic-feature, /agentic-fix, or /agentic-spec first.",
            )
        )
        return

    meta, body = parse_frontmatter(target_path.read_text(encoding="utf-8"))
    status = str(meta.get("status") or "").strip().lower()
    if status != "approved":
        findings.append(
            CheckFinding(
                "warn",
                f"{label}:{spec_id}",
                "unapproved_spec",
                f"{target_path.relative_to(paths.root).as_posix()} status is '{status or 'unset'}' (expected 'approved'). "
                f"Run /agentic-grill {spec_id} and 'atool approve {label} {spec_id}' before implementing.",
            )
        )
    unresolved = find_unresolved_ambiguities(body)
    if unresolved:
        findings.append(
            CheckFinding(
                "warn",
                f"{label}:{spec_id}",
                "unresolved_ambiguities",
                f"{len(unresolved)} unresolved item(s) remain under 'Open Questions & Ambiguities' in "
                f"{target_path.relative_to(paths.root).as_posix()}. Run /agentic-grill {spec_id} first.",
            )
        )


def _require_approved(state: ArtifactState, findings: list[CheckFinding], label: str) -> None:
    if not state.exists:
        findings.append(
            CheckFinding(
                "warn",
                state.name,
                "missing_prerequisite",
                f"{label} ({state.path}) has not been created yet.",
            )
        )
    elif state.status != "approved":
        findings.append(
            CheckFinding(
                "warn",
                state.name,
                "unapproved_prerequisite",
                f"{label} status is '{state.status or 'unset'}'; explicit approval required before proceeding.",
            )
        )


def _check_upstream_hash(
    downstream: ArtifactState,
    upstream_key: str,
    upstream_state: ArtifactState,
    findings: list[CheckFinding],
) -> None:
    if not upstream_state.exists or not upstream_state.content_hash:
        return
    recorded = downstream.upstream_hashes.get(upstream_key)
    if not recorded:
        return
    if recorded != upstream_state.content_hash:
        findings.append(
            CheckFinding(
                "warn",
                downstream.name,
                "upstream_drift",
                (
                    f"'{downstream.name}' is stale: upstream '{upstream_key}' changed "
                    f"(recorded {recorded[:8]} != current {upstream_state.content_hash[:8]}). "
                    "Reassess downstream artifact before proceeding."
                ),
            )
        )
