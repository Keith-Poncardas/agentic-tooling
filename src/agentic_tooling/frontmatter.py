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

VALID_STATUSES = {"draft", "approved", "not-applicable"}
VALID_ARTIFACTS = {"project-context", "database", "design", "roadmap", "spec"}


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


def check_project_state(
    paths: ProjectPaths,
    config: dict[str, Any],
    phase: str | None = None,
) -> CheckReport:
    """Evaluate artifact approvals and upstream SHA-256 hash drift across phases."""
    findings: list[CheckFinding] = []
    artifacts: dict[str, ArtifactState] = {}

    db_enabled = bool(config.get("workflow", {}).get("database", {}).get("enabled", True))
    design_enabled = bool(config.get("workflow", {}).get("design", {}).get("enabled", True))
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

    if paths.specs_dir.is_dir():
        for spec_folder in sorted(paths.specs_dir.iterdir()):
            spec_md = spec_folder / "spec.md"
            if spec_folder.is_dir() and spec_md.is_file():
                key = f"spec:{spec_folder.name}"
                try:
                    spec_state = read_markdown_artifact(spec_md, key)
                except (ArtifactError, yaml.YAMLError) as exc:
                    spec_state = ArtifactState(name=key, path=spec_md.as_posix(), exists=True)
                    findings.append(CheckFinding("error", key, "invalid_frontmatter", str(exc)))
                artifacts[key] = spec_state

    db_active = db_enabled and db_state.status != "not-applicable"
    design_active = design_enabled and design_state.status != "not-applicable"

    # Prerequisite & gate evaluation per requested phase
    if norm_phase in {"context", "grill"}:
        if not ctx_state.exists:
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
    elif norm_phase in {"spec", "plan", "implement", "verify"}:
        _require_approved(ctx_state, findings, label="Project Context (Phase 3)")
        if db_active:
            _require_approved(db_state, findings, label="Database Architecture (Phase 4a)")
        if design_active:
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
            if key.startswith("spec:"):
                _check_upstream_hash(state, "project_context", ctx_state, findings)
                if db_active and db_state.exists:
                    _check_upstream_hash(state, "database", db_state, findings)
                if design_active and design_state.exists:
                    _check_upstream_hash(state, "design", design_state, findings)

    return CheckReport(phase=norm_phase, artifacts=artifacts, findings=findings)


def approve_artifact(
    paths: ProjectPaths,
    config: dict[str, Any],
    artifact: str,
    spec_id: str | None = None,
    status: str = "approved",
) -> ApprovalResult:
    """Stamp an artifact (`project-context`, `database`, `design`, `roadmap`, or `spec`) as approved."""
    norm_artifact = artifact.strip().lower()
    if norm_artifact not in VALID_ARTIFACTS:
        raise ArtifactError(
            f"Unknown artifact '{artifact}'. Choose from: {', '.join(sorted(VALID_ARTIFACTS))}"
        )
    if status not in VALID_STATUSES:
        raise ArtifactError(f"Invalid status '{status}'.")

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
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
        upstream = {"project_context": ctx_hash} if ctx_hash else {}
        updated_files: list[str] = []
        version, content_hash = _stamp_markdown(
            paths.database_architecture_file,
            artifact_name="database-architecture",
            status=status,
            now=now,
            upstream_hashes=upstream,
        )
        updated_files.append(paths.database_architecture_file.relative_to(paths.root).as_posix())
        if paths.database_erd_file.is_file():
            _stamp_markdown(
                paths.database_erd_file,
                artifact_name="database-erd",
                status=status,
                now=now,
                upstream_hashes=upstream,
            )
            updated_files.append(paths.database_erd_file.relative_to(paths.root).as_posix())
        return ApprovalResult(
            artifact="database",
            files_updated=updated_files,
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes=upstream,
        )

    if norm_artifact == "design":
        if not paths.design_system_file.is_file():
            raise ArtifactError(f"Missing {paths.design_system_file}. Run /agentic-design first.")
        upstream = {"project_context": ctx_hash} if ctx_hash else {}
        version, content_hash = _stamp_markdown(
            paths.design_system_file,
            artifact_name="design-system",
            status=status,
            now=now,
            upstream_hashes=upstream,
        )
        return ApprovalResult(
            artifact="design",
            files_updated=[paths.design_system_file.relative_to(paths.root).as_posix()],
            status=status,
            version=version,
            updated_at=now,
            content_hash=content_hash,
            upstream_hashes=upstream,
        )

    upstream = {}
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

    # norm_artifact == "spec"
    if not spec_id:
        raise ArtifactError(
            "Spec ID is required when approving a spec (e.g., 'atool approve spec P1-S1')."
        )
    spec_folder = paths.find_spec_dir(spec_id)
    if spec_folder is None or not (spec_folder / "spec.md").is_file():
        raise ArtifactError(f"Spec workspace or spec.md not found for '{spec_id}'.")
    spec_md = spec_folder / "spec.md"
    version, content_hash = _stamp_markdown(
        spec_md,
        artifact_name=f"spec:{spec_id}",
        status=status,
        now=now,
        upstream_hashes=upstream,
    )
    return ApprovalResult(
        artifact=f"spec:{spec_id}",
        files_updated=[spec_md.relative_to(paths.root).as_posix()],
        status=status,
        version=version,
        updated_at=now,
        content_hash=content_hash,
        upstream_hashes=upstream,
    )


def _stamp_markdown(
    path: Path,
    artifact_name: str,
    status: str,
    now: str,
    upstream_hashes: dict[str, str],
) -> tuple[int, str]:
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    version = int(meta.get("version", 0)) + 1
    new_meta: dict[str, Any] = {
        "artifact": meta.get("artifact", artifact_name),
        "status": status,
        "version": version,
        "updated_at": now,
    }
    if upstream_hashes:
        new_meta["upstream_hashes"] = upstream_hashes
    path.write_text(render_frontmatter(new_meta, body), encoding="utf-8")
    return version, compute_body_hash(body)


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
