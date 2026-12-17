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
    _inject_dynamic_team_workflow_rule(assets, config, paths)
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


def _inject_dynamic_team_workflow_rule(
    assets: AssetBundle,
    config: dict[str, Any],
    paths: ProjectPaths | None = None,
) -> None:
    """Synthesize a `team-workflow` rule across all enabled adapters when `workflow.mode` is `team`."""
    workflow_cfg = config.get("workflow", {})
    mode = str(workflow_cfg.get("mode", "individual") or "individual").strip().lower()
    if mode != "team":
        return
    if "team-workflow" in assets.rules:
        return

    team_cfg = workflow_cfg.get("team", {})
    preset = str(team_cfg.get("preset", "lite") or "lite").strip().lower()
    enforcement = str(team_cfg.get("boundary_enforcement", "warn") or "warn").strip()
    parallel_across = bool(team_cfg.get("allow_parallel_across_owners", True))
    max_per_dev = int(team_cfg.get("max_active_per_developer", 1) or 1)
    integration_gate = bool(team_cfg.get("require_integration_gate", False))
    auto_branch = bool(team_cfg.get("auto_branch_per_feature", False))
    require_arch_map = bool(team_cfg.get("require_architecture_map", False))
    require_lead = bool(team_cfg.get("require_lead", True))
    require_email = bool(team_cfg.get("require_email", True))
    lead_only_completion = bool(team_cfg.get("lead_only_completion", False))
    allow_dev_bug_draft = bool(team_cfg.get("allow_dev_bug_draft", False))

    completion_rule = (
        "Only a Lead Developer may run `atool roadmap complete <spec-id>` (`lead_only_completion: true`)."
        if lead_only_completion
        else "Developers may run `atool roadmap complete <spec-id>` only on their own verified assigned specs (`lead_only_completion: false`)."
    )
    bug_fix_rule = (
        "Developers may draft bug reports (`/agentic-fix` in `status: draft`) for Lead triage (`allow_dev_bug_draft: true`), but only the Lead assigns fixes."
        if allow_dev_bug_draft
        else "Bug fixes (`/agentic-fix` / `FIX-NNN`) are created and assigned by the Lead Developer (`allow_dev_bug_draft: false`)."
    )

    artifacts_list = (
        "`docs/team/roster.yaml`, `docs/team/guidelines.md`, `docs/team/architecture-map.yaml`, "
        "`docs/team/contracts/<id>.md`, isolated `docs/team/features/<spec-id>.yaml`, and generated `docs/team/BOARD.md`"
        if require_arch_map
        else "`docs/team/roster.yaml`, `docs/team/guidelines.md`, isolated `docs/team/features/<spec-id>.yaml`, and generated `docs/team/BOARD.md`"
    )

    safeguards: list[str] = [
        (
            "1. **Feature Access != Feature Authorization (Hard Rule):** Every developer may have read access "
            "to the full repository and `specs/`, but access does NOT grant permission to work on every feature. "
            "Always verify active developer identity (`git config user.email` or `ATOOL_DEVELOPER`; `--dev` is read-only) "
            "and assignment authorization before creating features, drafting/modifying specs, claiming tasks, or writing code. "
            "If an action is unauthorized for the developer's role or assignment, **STOP immediately** and explain the exact policy violation."
        ),
        (
            "2. **Lead Developer Authority vs. Developer Scope:**\n"
            "   - **Lead Developer (`lead`):** Full authority over Team Mode config, roster (`/agentic-assign-team`), "
            "roadmap and feature creation, spec ownership assignment/reassignment (`atool team assign|unassign`), "
            "and project-wide canonical approvals (`project-context`, `database`, `design`, `roadmap`, `architecture-map`, `contract`, `batch`).\n"
            "   - **Developer (`developer` / `shared-owner`):** Authorized **only** on specs explicitly assigned to them "
            "(`/agentic-spec`, `/agentic-plan`, `/agentic-implement`, `/agentic-verify`, `atool roadmap block`). "
            "Strictly forbidden from creating new features, claiming unassigned tasks, modifying other developers' features or specs, "
            "or bypassing Lead authorization (zero `--force` bypass for non-Lead developers).\n"
            f"   - **Completion Policy:** {completion_rule}\n"
            f"   - **Bug Fix Policy:** {bug_fix_rule}"
        ),
        (
            "3. **Respect Ownership Boundaries & Run Boundary Checks:** Keep edits strictly within your assigned spec's "
            "`owned_paths` (`docs/team/features/<spec-id>.yaml`). Never modify another developer's module/migrations or a read-only "
            "`shared_resources` path unless you are its designated `shared-owner`/`lead` or implementing its `foundation_spec`. "
            "Run `atool team check <spec-id> --json` during implementation (`--context dev`) and before verification (`--context verify`)."
        ),
    ]

    next_num = 4
    if require_arch_map:
        safeguards.append(
            f"{next_num}. **Architecture Map & Contract-First Dependencies:** Establish disjoint module ownership, "
            "file/directory globs, shared resources, and DB schema/migration boundaries in `docs/team/architecture-map.yaml`, "
            "validate with `atool team validate --json` + `atool approve architecture-map`, and lock cross-feature contracts "
            "(`docs/team/contracts/<id>.md` → `atool approve contract <id>`) before dependent specs start in parallel (`atool team deps <spec-id> --json`)."
        )
        next_num += 1
    if integration_gate:
        safeguards.append(
            f"{next_num}. **Explicit Integration Verification Gate:** Features with dependencies, contracts, or integration points "
            "transition to `PENDING INTEGRATION` after `/agentic-verify`. Complete `specs/<id>/integration.md` (contract compatibility "
            "+ cross-feature tests), pass `atool verify`, and obtain explicit confirmation before running `atool team integrate <id>` (`INTEGRATION COMPLETED`)."
        )
        next_num += 1

    safeguards.append(
        f"{next_num}. **Stay Synced via Role-Aware Views:** Use `atool team my-work`, `atool team board`, `atool roadmap next`, "
        "`/agentic-assign-team`, and `/agentic-team` to track authorized assignments, dependencies, and potential conflict zones."
    )

    body_parts: list[str] = [
        "# Team-Based Agentic Workflow & Role Governance Rules\n\n"
        f"- **Development Mode:** `team` (preset: `{preset}`, boundary enforcement: `{enforcement}`, "
        f"parallel across distinct owners: `{parallel_across}`, max active per developer: `{max_per_dev}`, "
        f"architecture map required: `{require_arch_map}`, integration gate: `{integration_gate}`, "
        f"auto-branch with Git workflow: `{auto_branch}`)\n"
        f"- **Governance Policy:** `require_lead: {require_lead}`, `require_email: {require_email}`, "
        f"`lead_only_completion: {lead_only_completion}`, `allow_dev_bug_draft: {allow_dev_bug_draft}`\n"
        f"- **Canonical Team Artifacts:** {artifacts_list}\n\n"
        "## Mandatory Team Governance & Safeguards\n"
        + "\n".join(safeguards)
    ]

    if paths is not None:
        from agentic_tooling.team import read_team_guidelines

        guidelines = read_team_guidelines(paths)
        if guidelines:
            normalized_guidelines = guidelines.replace("\r\n", "\n").strip()
            body_parts.append(
                "\n\n## Team Collaboration Guidelines (`docs/team/guidelines.md`)\n\n"
                + normalized_guidelines
            )

    body = "".join(body_parts)
    assets.rules["team-workflow"] = CanonicalAsset(
        name="team-workflow",
        description=f"Enforce Team Mode ({preset} preset, {enforcement} boundaries), Lead vs Developer role authorization, and team collaboration guidelines.",
        body=body,
        metadata={"name": "team-workflow", "always_apply": True},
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
