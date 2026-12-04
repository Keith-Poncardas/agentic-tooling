"""Adapter registry and multi-agent sync compiler."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agentic_tooling.adapters.antigravity import AntigravityAdapter
from agentic_tooling.adapters.base import (
    AssetBundle,
    BaseAdapter,
    CanonicalAsset,
    load_merged_assets,
)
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
    _inject_dynamic_design_rule(assets, config)
    _inject_dynamic_git_workflow_rule(assets, config)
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


def _inject_dynamic_design_rule(assets: AssetBundle, config: dict[str, Any]) -> None:
    """Synthesize a `design-preferences` rule when `workflow.design.preferred_skill` is configured."""
    design_cfg = config.get("workflow", {}).get("design", {})
    if not bool(design_cfg.get("enabled", True)):
        return
    preferred = str(design_cfg.get("preferred_skill", "") or "").strip()
    if not preferred or "design-preferences" in assets.rules:
        return

    framework = str(design_cfg.get("framework", "auto") or "auto").strip()
    in_repo = preferred in assets.skills
    source_note = (
        f"Imported project skill (`/{preferred}` in `.agentic/custom/skills/{preferred}/`)"
        if in_repo
        else f"External/global agent skill (`{preferred}`)"
    )
    body = (
        "# Preferred Design Skill & UI Context\n\n"
        f"- **Preferred Design Skill:** `{preferred}` ({source_note})\n"
        f"- **UI Framework Hint:** `{framework}`\n"
        "- **Authoritative Design System:** `docs/design/design-system.md` (and optional `docs/design/tokens.json`)\n"
        "- **Custom Design References:** `docs/design/references/`\n\n"
        f"Whenever designing, planning, implementing, or verifying UI-scoped work, "
        f"load and follow `{preferred}` alongside `docs/design/design-system.md`. "
        "Preserve all explicit developer brand tokens and reference choices."
    )
    assets.rules["design-preferences"] = CanonicalAsset(
        name="design-preferences",
        description=f"Enforce preferred design skill ({preferred}) and docs/design/design-system.md on UI work.",
        body=body,
        metadata={"name": "design-preferences", "always_apply": True},
        source_layer="generated",
        source_path=".agentic/config.yaml",
    )


def _inject_dynamic_git_workflow_rule(assets: AssetBundle, config: dict[str, Any]) -> None:
    """Synthesize a `git-workflow` rule across all enabled adapters when `workflow.git.enabled` is true."""
    git_cfg = config.get("workflow", {}).get("git", {})
    if not bool(git_cfg.get("enabled", False)):
        return
    if "git-workflow" in assets.rules:
        return

    strategy = str(git_cfg.get("strategy", "gitflow") or "gitflow").strip()
    prod = str(git_cfg.get("production_branch", "main") or "main").strip()
    dev = str(git_cfg.get("development_branch", "develop") or "develop").strip()
    feat_p = str(git_cfg.get("feature_branch_prefix", "feature/") or "feature/").strip()
    fix_p = str(git_cfg.get("fix_branch_prefix", "fix/") or "fix/").strip()
    ref_p = str(git_cfg.get("refactor_branch_prefix", "refactor/") or "refactor/").strip()
    hf_p = str(git_cfg.get("hotfix_branch_prefix", "hotfix/") or "hotfix/").strip()
    remote = str(git_cfg.get("remote", "origin") or "origin").strip()
    merge_mode = str(git_cfg.get("merge_mode", "local") or "local").strip()
    tag_prefix = str(git_cfg.get("tag_prefix", "v") if git_cfg.get("tag_prefix") is not None else "v").strip()

    body = (
        "# Optional Git Workflow & Release Management Rules\n\n"
        f"- **Strategy:** `{strategy}` (production: `{prod}`, integration/dev: `{dev}`, merge mode: `{merge_mode}`)\n"
        f"- **Branch Prefixes:** `{feat_p}*`, `{fix_p}*`, `{ref_p}*`, `{hf_p}*`\n"
        f"- **Expected Remote:** `{remote}` (never assume a remote exists; support local-only repos cleanly)\n"
        f"- **Versioning:** Semantic Versioning (`{tag_prefix}MAJOR.MINOR.PATCH` + pre-releases on `{dev}`, final releases on `{prod}`)\n\n"
        "## Mandatory Safeguards\n"
        "1. **Run Preflight First:** Run `atool git status --json` or `atool git preflight --json` before Git mutations. Never attempt pushes when the expected remote is absent.\n"
        f"2. **Protect Production (`{prod}`):** Never develop features/fixes directly on `{prod}`. Use `atool git start <feature|fix|refactor|hotfix> <name>`.\n"
        "3. **Conventional Commits Only:** Use `/agentic-git` or `atool git commit` (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`) with pre-commit validation.\n"
        f"4. **Validated Merges & Releases:** Always use `atool git merge` / `atool git release` (full verification gate, safe conflict abort, explicit `--confirm-prod` required for `{prod}`).\n"
        "5. **Zero Auto-Deploy:** Never deploy automatically; use `atool git deploy-prep` and pass `--deploy` only when explicitly confirmed and configured."
    )
    assets.rules["git-workflow"] = CanonicalAsset(
        name="git-workflow",
        description=f"Enforce opt-in Git workflow ({strategy}), Conventional Commits, SemVer tags, and repository guard rails.",
        body=body,
        metadata={"name": "git-workflow", "always_apply": True},
        source_layer="generated",
        source_path=".agentic/config.yaml",
    )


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
