"""GitHub Copilot adapter (`.github/copilot-instructions.md` + `.github/prompts/*.prompt.md`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agentic_tooling.adapters.base import (
    GENERATED_HEADER,
    AdapterSyncResult,
    AssetBundle,
    BaseAdapter,
    render_entrypoint_block,
    upsert_managed_block,
)
from agentic_tooling.frontmatter import render_frontmatter
from agentic_tooling.paths import ProjectPaths


class CopilotAdapter(BaseAdapter):
    key = "copilot"
    display_name = "GitHub Copilot"

    def sync(
        self,
        paths: ProjectPaths,
        config: dict[str, Any],
        assets: AssetBundle,
    ) -> AdapterSyncResult:
        instructions_md = upsert_managed_block(
            paths.root / ".github" / "copilot-instructions.md",
            render_entrypoint_block(config, assets),
        )

        owned: list[Path] = []
        prompts_dir = paths.root / ".github" / "prompts"
        for skill in sorted(assets.skills.values(), key=lambda s: s.name):
            dest = prompts_dir / f"{skill.name}.prompt.md"
            dest.parent.mkdir(parents=True, exist_ok=True)
            meta: dict[str, Any] = {
                "name": skill.name,
                "description": skill.description,
                "agent": "agent",
            }
            if skill.metadata.get("argument_hint"):
                meta["argument-hint"] = str(skill.metadata["argument_hint"])
            content = render_frontmatter(meta, f"{GENERATED_HEADER}\n\n{skill.body}\n")
            dest.write_text(content, encoding="utf-8", newline="\n")
            owned.append(dest)

        return AdapterSyncResult(adapter=self.key, owned_files=owned, block_files=[instructions_md])
