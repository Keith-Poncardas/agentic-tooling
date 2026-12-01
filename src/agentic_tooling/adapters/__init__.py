"""Adapter registry and multi-agent sync compiler."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agentic_tooling.adapters.antigravity import AntigravityAdapter
from agentic_tooling.adapters.base import BaseAdapter, load_merged_assets
from agentic_tooling.adapters.claude import ClaudeAdapter
from agentic_tooling.adapters.copilot import CopilotAdapter
from agentic_tooling.adapters.cursor import CursorAdapter
from agentic_tooling.adapters.gemini import GeminiAdapter
from agentic_tooling.adapters.generic import GenericAdapter
from agentic_tooling.manifest import load_manifest, save_manifest
from agentic_tooling.paths import ProjectPaths

ADAPTER_REGISTRY: dict[str, BaseAdapter] = {
    "generic": GenericAdapter(),
    "antigravity": AntigravityAdapter(),
    "claude": ClaudeAdapter(),
    "cursor": CursorAdapter(),
    "copilot": CopilotAdapter(),
    "gemini": GeminiAdapter(),
}


@dataclass
class SyncReport:
    adapters_synced: list[str] = field(default_factory=list)
    skills_compiled: list[str] = field(default_factory=list)
    custom_overrides: list[str] = field(default_factory=list)
    owned_files: list[str] = field(default_factory=list)
    block_files: list[str] = field(default_factory=list)
    pruned_files: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "adapters_synced": self.adapters_synced,
            "skills_compiled": self.skills_compiled,
            "custom_overrides": self.custom_overrides,
            "owned_files": self.owned_files,
            "block_files": self.block_files,
            "pruned_files": self.pruned_files,
        }


def sync_all_adapters(paths: ProjectPaths, config: dict[str, Any]) -> SyncReport:
    """Compile `.agentic/core/` + `.agentic/custom/` into all enabled agent adapters and prune orphans."""
    assets = load_merged_assets(paths)
    enabled = ["generic", *config.get("agents", {}).get("enabled", [])]

    report = SyncReport(
        skills_compiled=sorted(assets.skills.keys()),
        custom_overrides=sorted(
            name for name, asset in assets.skills.items() if asset.source_layer == "custom"
        ),
    )

    new_owned_rel: set[str] = set()
    block_rel: set[str] = set()

    for key in enabled:
        adapter = ADAPTER_REGISTRY.get(key)
        if adapter is None:
            continue
        res = adapter.sync(paths, config, assets)
        report.adapters_synced.append(key)
        for p in res.owned_files:
            new_owned_rel.add(p.relative_to(paths.root).as_posix())
        for p in res.block_files:
            block_rel.add(p.relative_to(paths.root).as_posix())

    manifest = load_manifest(paths)
    prev_owned = set(manifest.get("adapter_files", []))
    orphans = sorted(prev_owned - new_owned_rel)
    for rel in orphans:
        orphan_path = paths.root / rel
        if orphan_path.is_file():
            orphan_path.unlink()
            report.pruned_files.append(rel)
            _prune_empty_parents(orphan_path.parent, stop_at=paths.root)

    manifest["adapter_files"] = sorted(new_owned_rel)
    save_manifest(paths, manifest)

    report.owned_files = sorted(new_owned_rel)
    report.block_files = sorted(block_rel)
    return report


def _prune_empty_parents(directory: Path, stop_at: Path) -> None:
    current = directory
    while current != stop_at and stop_at in current.parents:
        try:
            if any(current.iterdir()):
                break
            current.rmdir()
        except OSError:
            break
        current = current.parent
