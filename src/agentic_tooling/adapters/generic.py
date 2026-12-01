"""Agent-neutral AGENTS.md adapter (always synced)."""

from __future__ import annotations

from typing import Any

from agentic_tooling.adapters.base import (
    AdapterSyncResult,
    AssetBundle,
    BaseAdapter,
    render_entrypoint_block,
    upsert_managed_block,
)
from agentic_tooling.paths import ProjectPaths


class GenericAdapter(BaseAdapter):
    key = "generic"
    display_name = "Agent-Neutral (AGENTS.md)"

    def sync(
        self,
        paths: ProjectPaths,
        config: dict[str, Any],
        assets: AssetBundle,
    ) -> AdapterSyncResult:
        target = upsert_managed_block(paths.agents_md_file, render_entrypoint_block(config, assets))
        return AdapterSyncResult(adapter=self.key, block_files=[target])
