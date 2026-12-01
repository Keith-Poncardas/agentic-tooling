"""Claude Code adapter (`CLAUDE.md` managed block + `.claude/skills/*/SKILL.md`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agentic_tooling.adapters.base import (
    GENERATED_HEADER,
    AdapterSyncResult,
    AssetBundle,
    BaseAdapter,
    copy_skill_companions,
    render_entrypoint_block,
    sanitize_agent_skill_name,
    upsert_managed_block,
)
from agentic_tooling.frontmatter import render_frontmatter
from agentic_tooling.paths import ProjectPaths


class ClaudeAdapter(BaseAdapter):
    key = "claude"
    display_name = "Claude Code"

    def sync(
        self,
        paths: ProjectPaths,
        config: dict[str, Any],
        assets: AssetBundle,
    ) -> AdapterSyncResult:
        claude_md = upsert_managed_block(
            paths.root / "CLAUDE.md",
            render_entrypoint_block(config, assets),
        )

        owned: list[Path] = []
        skills_root = paths.root / ".claude" / "skills"
        for skill in sorted(assets.skills.values(), key=lambda s: s.name):
            safe_name = sanitize_agent_skill_name(skill.name)
            dest = skills_root / safe_name / "SKILL.md"
            dest.parent.mkdir(parents=True, exist_ok=True)
            meta: dict[str, Any] = {
                "name": safe_name,
                "description": skill.description,
            }
            if skill.metadata.get("argument_hint"):
                meta["argument-hint"] = str(skill.metadata["argument_hint"])
            content = render_frontmatter(meta, f"{GENERATED_HEADER}\n\n{skill.body}\n")
            dest.write_text(content, encoding="utf-8", newline="\n")
            owned.append(dest)
            owned.extend(copy_skill_companions(skill.source_dir, dest.parent))

        return AdapterSyncResult(adapter=self.key, owned_files=owned, block_files=[claude_md])
