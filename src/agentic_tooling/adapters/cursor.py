"""Cursor adapter (`.cursor/rules/*.mdc` and `.cursor/commands/*.md`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agentic_tooling.adapters.base import (
    GENERATED_HEADER,
    AdapterSyncResult,
    AssetBundle,
    BaseAdapter,
)
from agentic_tooling.frontmatter import render_frontmatter
from agentic_tooling.paths import ProjectPaths


class CursorAdapter(BaseAdapter):
    key = "cursor"
    display_name = "Cursor"

    def sync(
        self,
        paths: ProjectPaths,
        config: dict[str, Any],
        assets: AssetBundle,
    ) -> AdapterSyncResult:
        owned: list[Path] = []
        rules_dir = paths.root / ".cursor" / "rules"
        commands_dir = paths.root / ".cursor" / "commands"

        for rule in sorted(assets.rules.values(), key=lambda r: r.name):
            dest = rules_dir / f"{rule.name}.mdc"
            dest.parent.mkdir(parents=True, exist_ok=True)
            meta = {
                "description": rule.description,
                "alwaysApply": bool(rule.metadata.get("always_apply", True)),
            }
            content = render_frontmatter(meta, f"{GENERATED_HEADER}\n\n{rule.body}\n")
            dest.write_text(content, encoding="utf-8", newline="\n")
            owned.append(dest)

        for skill in sorted(assets.skills.values(), key=lambda s: s.name):
            dest = commands_dir / f"{skill.name}.md"
            dest.parent.mkdir(parents=True, exist_ok=True)
            content = (
                f"{GENERATED_HEADER}\n\n<!-- Description: {skill.description} -->\n\n{skill.body}\n"
            )
            dest.write_text(content, encoding="utf-8", newline="\n")
            owned.append(dest)

        return AdapterSyncResult(adapter=self.key, owned_files=owned)
