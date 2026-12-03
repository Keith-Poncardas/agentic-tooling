"""SHA-256 manifest management for tool-managed `.agentic/core/` and safe upgrades."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agentic_tooling import __version__
from agentic_tooling.paths import ProjectPaths, get_bundled_assets_root


@dataclass
class UpgradeReport:
    updated: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    conflict_files: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "updated": self.updated,
            "added": self.added,
            "removed": self.removed,
            "unchanged": self.unchanged,
            "conflicts": self.conflicts,
            "conflict_files": self.conflict_files,
        }


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of normalized file bytes (UTF-8 text normalized to LF)."""
    raw = path.read_bytes()
    try:
        normalized = raw.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
    except UnicodeDecodeError:
        normalized = raw
    return hashlib.sha256(normalized).hexdigest()


def load_manifest(paths: ProjectPaths) -> dict[str, Any]:
    """Load `.agentic/manifest.json` or return an empty template if missing."""
    if not paths.manifest_file.is_file():
        return {
            "tool_version": __version__,
            "updated_at": "",
            "core_files": {},
            "adapter_files": [],
        }
    return json.loads(paths.manifest_file.read_text(encoding="utf-8"))


def save_manifest(paths: ProjectPaths, manifest: dict[str, Any]) -> None:
    """Persist `.agentic/manifest.json`."""
    manifest["tool_version"] = __version__
    manifest["updated_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    paths.manifest_file.parent.mkdir(parents=True, exist_ok=True)
    paths.manifest_file.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def iter_bundled_core_files() -> list[tuple[str, Path]]:
    """Return sorted `(relative_posix_path, source_path)` for all bundled `assets/core/**` files."""
    core_src = get_bundled_assets_root() / "core"
    if not core_src.is_dir():
        return []
    items: list[tuple[str, Path]] = []
    for path in sorted(core_src.rglob("*")):
        if path.is_file():
            rel = path.relative_to(core_src).as_posix()
            items.append((rel, path))
    return items


def install_core_assets(paths: ProjectPaths, overwrite: bool = True) -> dict[str, str]:
    """Copy all bundled `assets/core/**` files into `.agentic/core/` and return hash map."""
    core_hashes: dict[str, str] = {}
    for rel, src in iter_bundled_core_files():
        dest = paths.core_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if overwrite or not dest.exists():
            dest.write_bytes(src.read_bytes())
        core_hashes[rel] = sha256_file(dest)
    return core_hashes


def upgrade_core_assets(
    paths: ProjectPaths,
    force: bool = False,
) -> UpgradeReport:
    """Safely upgrade `.agentic/core/` using `.agentic/manifest.json` without clobbering local edits."""
    manifest = load_manifest(paths)
    recorded_hashes: dict[str, str] = dict(manifest.get("core_files", {}))
    report = UpgradeReport()

    bundled_items = iter_bundled_core_files()
    bundled_rels = {rel for rel, _ in bundled_items}

    new_hashes: dict[str, str] = {}
    for rel, src in bundled_items:
        dest = paths.core_dir / rel
        src_hash = sha256_file(src)

        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(src.read_bytes())
            new_hashes[rel] = src_hash
            report.added.append(rel)
            continue

        current_hash = sha256_file(dest)
        if current_hash == src_hash:
            new_hashes[rel] = src_hash
            report.unchanged.append(rel)
            continue

        recorded = recorded_hashes.get(rel)
        is_unmodified = recorded is not None and current_hash == recorded

        if force or is_unmodified:
            dest.write_bytes(src.read_bytes())
            new_hashes[rel] = src_hash
            report.updated.append(rel)
        else:
            conflict_path = dest.with_name(dest.name + ".new")
            conflict_path.write_bytes(src.read_bytes())
            new_hashes[rel] = recorded or current_hash
            report.conflicts.append(rel)
            report.conflict_files.append(conflict_path.relative_to(paths.root).as_posix())

    # Safely prune obsolete/renamed core files that were previously tracked in manifest.json
    for rel in sorted(set(recorded_hashes) - bundled_rels):
        dest = paths.core_dir / rel
        if not dest.exists():
            continue
        current_hash = sha256_file(dest)
        if force or current_hash == recorded_hashes[rel]:
            dest.unlink()
            _prune_empty_core_dirs(dest.parent, stop_at=paths.core_dir)
            report.removed.append(rel)
        else:
            # Locally edited obsolete file: preserve on disk and flag as conflict
            new_hashes[rel] = recorded_hashes[rel]
            report.conflicts.append(rel)

    manifest["core_files"] = new_hashes
    save_manifest(paths, manifest)
    return report


def check_core_upgrade_available(paths: ProjectPaths) -> dict[str, list[str]]:
    """Read-only check comparing installed bundled core assets against `.agentic/core/`."""
    manifest = load_manifest(paths)
    recorded_hashes: dict[str, str] = dict(manifest.get("core_files", {}))
    bundled_items = iter_bundled_core_files()
    bundled_rels = {rel for rel, _ in bundled_items}

    added: list[str] = []
    updated: list[str] = []
    removed: list[str] = []

    for rel, src in bundled_items:
        dest = paths.core_dir / rel
        if not dest.exists():
            added.append(rel)
            continue
        if sha256_file(dest) != sha256_file(src):
            updated.append(rel)

    for rel in sorted(set(recorded_hashes) - bundled_rels):
        if (paths.core_dir / rel).exists():
            removed.append(rel)

    return {"added": added, "updated": updated, "removed": removed}


def _prune_empty_core_dirs(directory: Path, stop_at: Path) -> None:
    current = directory
    while current != stop_at and stop_at in current.parents:
        try:
            if any(current.iterdir()):
                break
            current.rmdir()
        except OSError:
            break
        current = current.parent
