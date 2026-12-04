"""Tests for Day-2 future features, bug fixes, hotfix bypass, smart drift scope, and `atool brief`."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from agentic_tooling.cli import app
from agentic_tooling.paths import ProjectPaths

runner = CliRunner()


def _init_project(tmp_path: Path, monkeypatch, name: str = "day2-app") -> Path:
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(
        app,
        [
            "init",
            name,
            "--agent",
            "antigravity,claude",
            "--no-git",
            "--non-interactive",
            "--json",
        ],
    )
    assert res.exit_code == 0, res.output
    root = tmp_path / name
    monkeypatch.chdir(root)
    return root


def _approve_context(paths: ProjectPaths, body: str = "# Project Context\n\nInitial scope.\n") -> None:
    paths.project_context_file.write_text(
        "---\nartifact: project-context\nstatus: draft\nversion: 1\n---\n\n" + body,
        encoding="utf-8",
    )
    res = runner.invoke(app, ["approve", "project-context", "--json"])
    assert res.exit_code == 0, res.output


def test_brownfield_roadmap_add_auto_bootstraps_and_allocates_ids(
    tmp_path: Path, monkeypatch
) -> None:
    root = _init_project(tmp_path, monkeypatch, "brownfield-day2")
    paths = ProjectPaths(root)

    # Before context exists, check --phase feature warns (exit code 2)
    warn_res = runner.invoke(app, ["check", "--phase", "feature", "--json"])
    assert warn_res.exit_code == 2

    # Once context is approved, --phase feature and --phase fix pass even without Phase 5 roadmap
    _approve_context(paths)
    assert runner.invoke(app, ["check", "--phase", "feature", "--json"]).exit_code == 0
    assert runner.invoke(app, ["check", "--phase", "fix", "--json"]).exit_code == 0

    # Adding a feature auto-bootstraps roadmap.yaml + creates FEATURES phase + FEAT-001
    add1 = runner.invoke(
        app,
        [
            "roadmap",
            "add",
            "--kind",
            "feature",
            "--title",
            "User Stories",
            "--objective",
            "Add 24-hour disappearing stories",
            "--criteria",
            "Stories expire after 24 hours",
            "--start",
            "--json",
        ],
    )
    assert add1.exit_code == 0, add1.output
    p1 = json.loads(add1.output)
    assert p1["spec_id"] == "FEAT-001"
    assert p1["phase_id"] == "FEATURES"
    assert p1["spec_status"] == "IN PROGRESS"
    assert (root / "specs" / "FEAT-001-user-stories").is_dir()
    assert paths.roadmap_yaml_file.is_file()
    assert "[FEATURE]" in paths.roadmap_md_file.read_text(encoding="utf-8")

    # Sequential lock blocks starting a second FEAT without --allow-parallel
    add2_blocked = runner.invoke(
        app,
        [
            "roadmap",
            "add",
            "--kind",
            "feature",
            "--title",
            "Post Bookmarks",
            "--start",
            "--json",
        ],
    )
    assert add2_blocked.exit_code == 1
    assert "Sequential mode active" in add2_blocked.output


def test_hotfix_bypasses_sequential_lock_and_supports_fix_approval_and_completion(
    tmp_path: Path, monkeypatch
) -> None:
    root = _init_project(tmp_path, monkeypatch, "hotfix-app")
    paths = ProjectPaths(root)
    _approve_context(paths)

    # Start FEAT-001 so a feature is IN PROGRESS
    feat = runner.invoke(
        app,
        ["roadmap", "add", "--kind", "feature", "--title", "Dark Mode", "--start", "--json"],
    )
    assert feat.exit_code == 0, feat.output

    # Urgent bug fix FIX-001 MUST succeed even though FEAT-001 is IN PROGRESS
    fix = runner.invoke(
        app,
        [
            "roadmap",
            "add",
            "--kind",
            "fix",
            "--title",
            "Upload 500 on large image",
            "--objective",
            "Return 413 instead of 500 when image exceeds 5MB",
            "--start",
            "--json",
        ],
    )
    assert fix.exit_code == 0, fix.output
    fix_payload = json.loads(fix.output)
    assert fix_payload["spec_id"] == "FIX-001"
    assert fix_payload["phase_id"] == "FIXES"
    assert fix_payload["spec_status"] == "IN PROGRESS"

    fix_dir = root / "specs" / "FIX-001-upload-500-on-large-image"
    assert fix_dir.is_dir()

    # Write fix.md and approve via `atool approve fix FIX-001`
    fix_md = fix_dir / "fix.md"
    fix_md.write_text(
        "---\nartifact: fix\nstatus: draft\nversion: 1\n---\n\n# Bug Fix: FIX-001\n\nRoot cause fixed.\n",
        encoding="utf-8",
    )
    appr = runner.invoke(app, ["approve", "fix", "FIX-001", "--json"])
    assert appr.exit_code == 0, appr.output
    assert json.loads(appr.output)["artifact"] == "fix:FIX-001"

    # Complete fails until verification.md records verified criteria
    assert runner.invoke(app, ["roadmap", "complete", "FIX-001"]).exit_code == 1
    (fix_dir / "verification.md").write_text(
        "# Verification\n\n- [x] Returns 413 on >5MB upload — verified by regression test\n",
        encoding="utf-8",
    )
    comp = runner.invoke(app, ["roadmap", "complete", "FIX-001", "--json"])
    assert comp.exit_code == 0, comp.output
    assert json.loads(comp.output)["phase_status"] == "IMPLEMENTED"


def test_smart_drift_skips_implemented_specs_and_sync_hashes_clears_active_drift(
    tmp_path: Path, monkeypatch
) -> None:
    root = _init_project(tmp_path, monkeypatch, "drift-scope-app")
    paths = ProjectPaths(root)
    _approve_context(paths, "# Project Context\n\nV1 scope.\n")

    # Create & complete FEAT-001
    assert (
        runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", "Core Feed", "--start", "--json"],
        ).exit_code
        == 0
    )
    feat1_dir = root / "specs" / "FEAT-001-core-feed"
    (feat1_dir / "spec.md").write_text(
        "---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n# FEAT-001\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "spec", "FEAT-001"]).exit_code == 0
    (feat1_dir / "verification.md").write_text(
        "# Verification\n- [x] Feed loads\n", encoding="utf-8"
    )
    assert runner.invoke(app, ["roadmap", "complete", "FEAT-001"]).exit_code == 0

    # Create active FEAT-002 (IN PROGRESS)
    assert (
        runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", "Reactions", "--start", "--json"],
        ).exit_code
        == 0
    )
    feat2_dir = root / "specs" / "FEAT-002-reactions"
    (feat2_dir / "spec.md").write_text(
        "---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n# FEAT-002\n",
        encoding="utf-8",
    )
    assert runner.invoke(app, ["approve", "spec", "FEAT-002"]).exit_code == 0

    # Now apply a surgical delta update to project-context.md and re-approve it
    _approve_context(paths, "# Project Context\n\nV1 scope.\n\n## Delta\nAdded reaction emojis.\n")

    # Full check must warn on roadmap and active FEAT-002, but NOT on already-IMPLEMENTED FEAT-001!
    chk = runner.invoke(app, ["check", "--json"])
    assert chk.exit_code == 2
    findings = json.loads(chk.output)["findings"]
    drifted_artifacts = {f["artifact"] for f in findings if f["code"] == "upstream_drift"}
    assert "roadmap" in drifted_artifacts
    assert "spec:FEAT-002-reactions" in drifted_artifacts
    assert "spec:FEAT-001-core-feed" not in drifted_artifacts

    # Re-baseline upstream hashes cleanly via `atool roadmap sync-hashes --include-active-specs`
    sync_res = runner.invoke(
        app, ["roadmap", "sync-hashes", "--include-active-specs", "--json"]
    )
    assert sync_res.exit_code == 0, sync_res.output
    updated = json.loads(sync_res.output)["updated_files"]
    assert "docs/roadmap/roadmap.yaml" in updated
    assert "specs/FEAT-002-reactions/spec.md" in updated
    assert "specs/FEAT-001-core-feed/spec.md" not in updated

    # Project check is now completely clean (exit 0)
    clean_chk = runner.invoke(app, ["check", "--json"])
    assert clean_chk.exit_code == 0, clean_chk.output


def test_atool_brief_emits_structured_context_roadmap_and_memory(
    tmp_path: Path, monkeypatch
) -> None:
    root = _init_project(tmp_path, monkeypatch, "brief-app")
    paths = ProjectPaths(root)
    _approve_context(paths)

    assert (
        runner.invoke(
            app,
            [
                "memory",
                "add",
                "lessons",
                "--title",
                "FIX-001: Always validate upload size",
                "--body",
                "Enforce 5MB limit in middleware.",
                "--tags",
                "uploads,bugfix",
            ],
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", "Stories", "--start", "--json"],
        ).exit_code
        == 0
    )

    res = runner.invoke(app, ["brief", "--json"])
    assert res.exit_code == 0, res.output
    payload = json.loads(res.output)
    assert payload["status"] == "ok"
    assert payload["project"]["name"] == "brief-app"
    assert payload["canonical_docs"]["project_context"]["status"] == "approved"
    assert payload["roadmap"]["exists"] is True
    assert payload["roadmap"]["in_progress"][0]["id"] == "FEAT-001"
    assert any(
        "FIX-001" in entry["heading"] for entry in payload["memory"]["lessons-learned"]
    )
    assert "docs/context/project-context.md" in payload["recommended_read_order"]
    assert ".agentic/memory/lessons-learned.md" in payload["recommended_read_order"]
    assert payload["workflow"]["git"]["feature_branch_prefix"] == "feature/"
    assert payload["workflow"]["git"]["fix_branch_prefix"] == "fix/"


def test_batch_epic_named_phase_queuing_and_dependency_order(
    tmp_path: Path, monkeypatch
) -> None:
    root = _init_project(tmp_path, monkeypatch, "batch-epic-app")
    paths = ProjectPaths(root)
    _approve_context(paths)

    # Unknown --phase without --phase-title fails cleanly to catch typos
    typo_res = runner.invoke(
        app,
        [
            "roadmap",
            "add",
            "--kind",
            "feature",
            "--phase",
            "V2-STORIES",
            "--title",
            "Stories API",
            "--json",
        ],
    )
    assert typo_res.exit_code == 1
    assert "--phase-title" in typo_res.output

    # First epic spec creates named phase V2-STORIES as PLANNED (no --start)
    q1 = runner.invoke(
        app,
        [
            "roadmap",
            "add",
            "--kind",
            "feature",
            "--phase",
            "V2-STORIES",
            "--phase-title",
            "Social Stories",
            "--phase-milestone",
            "Launch 24h stories end-to-end",
            "--title",
            "Stories Schema and API",
            "--criteria",
            "Stories persist and expire after 24h",
            "--json",
        ],
    )
    assert q1.exit_code == 0, q1.output
    assert json.loads(q1.output)["spec_id"] == "FEAT-001"
    assert json.loads(q1.output)["spec_status"] == "PLANNED"

    # Second epic spec appends into existing V2-STORIES with depends_on FEAT-001
    q2 = runner.invoke(
        app,
        [
            "roadmap",
            "add",
            "--kind",
            "feature",
            "--phase",
            "V2-STORIES",
            "--title",
            "Stories Viewer UI",
            "--depends-on",
            "FEAT-001",
            "--json",
        ],
    )
    assert q2.exit_code == 0, q2.output
    assert json.loads(q2.output)["spec_id"] == "FEAT-002"

    # Batch queue two fixes into FIXES without --start
    f1 = runner.invoke(
        app,
        ["roadmap", "add", "--kind", "fix", "--title", "Fix login redirect loop", "--json"],
    )
    f2 = runner.invoke(
        app,
        ["roadmap", "add", "--kind", "fix", "--title", "Fix dark mode flicker", "--json"],
    )
    assert f1.exit_code == 0 and json.loads(f1.output)["spec_id"] == "FIX-001"
    assert f2.exit_code == 0 and json.loads(f2.output)["spec_id"] == "FIX-002"

    # `roadmap next` must pick FEAT-001 first (respecting DAG order)
    nxt = json.loads(runner.invoke(app, ["roadmap", "next", "--json"]).output)
    assert nxt["next"]["id"] == "FEAT-001"
    assert nxt["next"]["phase_id"] == "V2-STORIES"

    # Starting queued FEAT-001 and FIX-001 works cleanly without creating duplicates
    assert runner.invoke(app, ["roadmap", "start", "FEAT-001"]).exit_code == 0
    assert runner.invoke(app, ["roadmap", "start", "FIX-001"]).exit_code == 0
    assert (root / "specs" / "FEAT-001-stories-schema-and-api").is_dir()
    assert (root / "specs" / "FIX-001-fix-login-redirect-loop").is_dir()


def test_existing_project_sync_detects_upgrade_and_migrates_config_safely(
    tmp_path: Path, monkeypatch
) -> None:
    import shutil

    import yaml

    root = _init_project(tmp_path, monkeypatch, "legacy-proj")
    paths = ProjectPaths(root)

    # Simulate an older initialized project:
    # 1. Remove newly added git branch prefix keys while setting a custom user test command
    cfg = yaml.safe_load(paths.config_file.read_text(encoding="utf-8"))
    cfg["commands"]["test"] = "npm test"
    cfg["workflow"]["git"].pop("feature_branch_prefix", None)
    cfg["workflow"]["git"].pop("fix_branch_prefix", None)
    paths.config_file.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    # 2. Remove new Day-2 skills from .agentic/core/ and manifest.json
    shutil.rmtree(paths.core_dir / "skills" / "agentic-feature")
    shutil.rmtree(paths.core_dir / "skills" / "agentic-fix")
    manifest = json.loads(paths.manifest_file.read_text(encoding="utf-8"))
    manifest["core_files"].pop("skills/agentic-feature/SKILL.md", None)
    manifest["core_files"].pop("skills/agentic-fix/SKILL.md", None)
    paths.manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Plain `atool sync --json` detects that newer bundled core assets are available
    sync_res = runner.invoke(app, ["sync", "--json"])
    assert sync_res.exit_code == 0, sync_res.output
    sync_payload = json.loads(sync_res.output)
    assert "core_upgrade_available" in sync_payload
    assert "skills/agentic-feature/SKILL.md" in sync_payload["core_upgrade_available"]["added"]
    assert "skills/agentic-fix/SKILL.md" in sync_payload["core_upgrade_available"]["added"]

    # `atool sync --upgrade --json` installs new core skills, migrates missing config keys,
    # preserves user settings, and compiles Antigravity skills + workflows
    upg_res = runner.invoke(app, ["sync", "--upgrade", "--json"])
    assert upg_res.exit_code == 0, upg_res.output
    upg_payload = json.loads(upg_res.output)
    assert upg_payload["status"] == "ok"
    assert "workflow.git.feature_branch_prefix" in upg_payload["config_keys_added"]
    assert "workflow.git.fix_branch_prefix" in upg_payload["config_keys_added"]
    assert "skills/agentic-feature/SKILL.md" in upg_payload["upgrade"]["added"]
    assert "skills/agentic-fix/SKILL.md" in upg_payload["upgrade"]["added"]

    # User's custom test command is preserved and new defaults are written to config.yaml
    migrated_cfg = yaml.safe_load(paths.config_file.read_text(encoding="utf-8"))
    assert migrated_cfg["commands"]["test"] == "npm test"
    assert migrated_cfg["workflow"]["git"]["feature_branch_prefix"] == "feature/"
    assert migrated_cfg["workflow"]["git"]["fix_branch_prefix"] == "fix/"

    # Compiled Antigravity skills and IDE workflows now include both Day-2 skills
    assert (root / ".agents" / "skills" / "agentic-feature" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-feature.md").is_file()
    assert (root / ".agents" / "skills" / "agentic-fix" / "SKILL.md").is_file()
    assert (root / ".agents" / "workflows" / "agentic-fix.md").is_file()


def test_deterministic_ambiguity_gate_blocks_approval_and_implement_until_grilled(
    tmp_path: Path, monkeypatch
) -> None:
    root = _init_project(tmp_path, monkeypatch, "ambiguity-gate-app")
    paths = ProjectPaths(root)
    _approve_context(paths)

    # Create FEAT-001 with unchecked tasks, acceptance criteria, AND open questions
    assert (
        runner.invoke(
            app,
            ["roadmap", "add", "--kind", "feature", "--title", "Stories", "--start", "--json"],
        ).exit_code
        == 0
    )
    spec_md = root / "specs" / "FEAT-001-stories" / "spec.md"
    spec_md.write_text(
        "---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n"
        "# Feature: FEAT-001 — Stories\n\n"
        "## 4. Concise Implementation Plan & Tasks\n- [ ] Add stories API\n\n"
        "## 5. Acceptance Criteria\n- [ ] Stories expire after 24h\n\n"
        "## 6. Open Questions & Ambiguities\n"
        "- [ ] Should stories support video or images only?\n"
        "- [ ] Who can view a user's story (public vs friends-only)?\n",
        encoding="utf-8",
    )

    # Implement check MUST warn (exit 2) for both unapproved_spec and unresolved_ambiguities
    imp_chk = runner.invoke(
        app, ["check", "--phase", "implement", "--spec", "FEAT-001", "--json"]
    )
    assert imp_chk.exit_code == 2
    codes = {f["code"] for f in json.loads(imp_chk.output)["findings"]}
    assert "unapproved_spec" in codes
    assert "unresolved_ambiguities" in codes

    # `atool approve spec FEAT-001` MUST fail while open questions remain
    appr_fail = runner.invoke(app, ["approve", "spec", "FEAT-001", "--json"])
    assert appr_fail.exit_code == 1
    assert "unresolved item(s)" in appr_fail.output

    # Simulate `/agentic-grill FEAT-001` resolving open questions (keeping Tasks & Criteria `- [ ]`)
    spec_md.write_text(
        "---\nartifact: spec\nstatus: draft\nversion: 1\n---\n\n"
        "# Feature: FEAT-001 — Stories\n\n"
        "## 4. Concise Implementation Plan & Tasks\n- [ ] Add stories API\n\n"
        "## 5. Acceptance Criteria\n- [ ] Stories expire after 24h\n\n"
        "## 6. Open Questions & Ambiguities\n"
        "None — all ambiguities resolved.\n",
        encoding="utf-8",
    )

    # Approval now succeeds (normal `- [ ]` Tasks & Acceptance Criteria do NOT trigger false positives)
    appr_ok = runner.invoke(app, ["approve", "spec", "FEAT-001", "--json"])
    assert appr_ok.exit_code == 0, appr_ok.output

    # Implement check is now completely green (exit 0)
    imp_ok = runner.invoke(
        app, ["check", "--phase", "implement", "--spec", "FEAT-001", "--json"]
    )
    assert imp_ok.exit_code == 0, imp_ok.output


def test_batch_intake_brief_discovery_grill_check_and_approval_gate(
    tmp_path: Path, monkeypatch
) -> None:
    root = _init_project(tmp_path, monkeypatch, "batch-intake-app")
    paths = ProjectPaths(root)
    _approve_context(paths)

    # Before any batch exists, `atool brief --json` suggests BATCH-001
    brief1 = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert brief1["next_ids"]["batch"] == "BATCH-001"
    assert brief1["active_batches"] == []

    # Create a sanitized draft batch with 1 open ambiguity
    paths.changes_dir.mkdir(parents=True, exist_ok=True)
    batch_file = paths.changes_dir / "BATCH-001-social-v2.md"
    batch_file.write_text(
        "---\nartifact: batch\nkind: feature\nstatus: draft\nversion: 1\n---\n\n"
        "# Batch: BATCH-001\n\n"
        "## 5. Open Questions & Ambiguities\n"
        "- [ ] Should bookmarks be private only?\n",
        encoding="utf-8",
    )

    # Brief surfaces the active batch & bumps next_ids.batch to BATCH-002
    brief2 = json.loads(runner.invoke(app, ["brief", "--json"]).output)
    assert brief2["next_ids"]["batch"] == "BATCH-002"
    assert brief2["active_batches"][0]["id"] == "BATCH-001"
    assert brief2["active_batches"][0]["unresolved_ambiguities"] == 1

    # Grill check finds the draft and notes 1 open ambiguity (info, exit 0)
    grill_chk = runner.invoke(app, ["check", "--phase", "grill", "--spec", "BATCH-001", "--json"])
    assert grill_chk.exit_code == 0, grill_chk.output
    assert any(
        f["code"] == "open_ambiguities" for f in json.loads(grill_chk.output)["findings"]
    )

    # Approve blocks until cleared, or allows --force
    assert runner.invoke(app, ["approve", "batch", "BATCH-001"]).exit_code == 1
    assert runner.invoke(app, ["approve", "batch", "BATCH-001", "--force", "--json"]).exit_code == 0


