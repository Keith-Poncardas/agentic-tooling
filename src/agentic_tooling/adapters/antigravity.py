"""Google Antigravity adapter (`.agents/skills/*/SKILL.md`, `.agents/workflows/*.md`, `.agents/rules/*.md`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agentic_tooling.adapters.base import (
    GENERATED_HEADER,
    AdapterSyncResult,
    AssetBundle,
    BaseAdapter,
    copy_skill_companions,
    sanitize_agent_skill_name,
)
from agentic_tooling.frontmatter import render_frontmatter
from agentic_tooling.paths import ProjectPaths


class AntigravityAdapter(BaseAdapter):
    key = "antigravity"
    display_name = "Google Antigravity"

    def sync(
        self,
        paths: ProjectPaths,
        config: dict[str, Any],
        assets: AssetBundle,
    ) -> AdapterSyncResult:
        owned: list[Path] = []
        base = paths.root / ".agents"

        for skill in sorted(assets.skills.values(), key=lambda s: s.name):
            safe_name = sanitize_agent_skill_name(skill.name)
            meta = {
                "name": safe_name,
                "description": skill.description,
            }
            content = render_frontmatter(meta, f"{GENERATED_HEADER}\n\n{skill.body}\n")

            # 1. Standard Agent Skill bundle (Antigravity App, CLI, & IDE semantic discovery)
            skill_dest = base / "skills" / safe_name / "SKILL.md"
            skill_dest.parent.mkdir(parents=True, exist_ok=True)
            skill_dest.write_text(content, encoding="utf-8", newline="\n")
            owned.append(skill_dest)
            owned.extend(copy_skill_companions(skill.source_dir, skill_dest.parent))

            # 2. IDE slash-command workflow file (Antigravity IDE `/` autocomplete dropdown)
            workflow_dest = base / "workflows" / f"{safe_name}.md"
            workflow_dest.parent.mkdir(parents=True, exist_ok=True)
            workflow_meta = {
                "description": skill.description,
            }
            workflow_content = render_frontmatter(
                workflow_meta, f"{GENERATED_HEADER}\n\n{skill.body}\n"
            )
            workflow_dest.write_text(workflow_content, encoding="utf-8", newline="\n")
            owned.append(workflow_dest)

        for rule in sorted(assets.rules.values(), key=lambda r: r.name):
            dest = base / "rules" / f"{rule.name}.md"
            dest.parent.mkdir(parents=True, exist_ok=True)
            meta = {
                "name": rule.name,
                "description": rule.description,
                "trigger": "always_on"
                if rule.metadata.get("always_apply", True)
                else "model_decision",
            }
            content = render_frontmatter(meta, f"{GENERATED_HEADER}\n\n{rule.body}\n")
            dest.write_text(content, encoding="utf-8", newline="\n")
            owned.append(dest)

        return AdapterSyncResult(adapter=self.key, owned_files=owned)
