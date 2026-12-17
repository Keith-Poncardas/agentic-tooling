"""Project configuration schema, persistence, dotted key access, and stack auto-detection."""

from __future__ import annotations

import json
import tomllib
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

SUPPORTED_AGENTS: tuple[str, ...] = (
    "antigravity",
    "claude",
    "cursor",
    "copilot",
    "gemini",
)

SUPPORTED_PARADIGMS: tuple[str, ...] = ("auto", "relational", "document", "hybrid")
SUPPORTED_GIT_STRATEGIES: tuple[str, ...] = ("gitflow", "github-flow")
SUPPORTED_GIT_MERGE_MODES: tuple[str, ...] = ("local", "pr")
SUPPORTED_WORKFLOW_MODES: tuple[str, ...] = ("individual", "team")
SUPPORTED_BOUNDARY_ENFORCEMENTS: tuple[str, ...] = ("strict", "warn", "off")
SUPPORTED_TEAM_PRESETS: tuple[str, ...] = ("lite", "standard", "strict")

TEAM_PRESET_PROFILES: dict[str, dict[str, Any]] = {
    "lite": {
        "boundary_enforcement": "warn",
        "allow_parallel_across_owners": True,
        "max_active_per_developer": 1,
        "require_integration_gate": False,
        "auto_branch_per_feature": False,
        "require_architecture_map": False,
        "require_lead": True,
        "require_email": True,
        "lead_only_completion": False,
        "allow_dev_bug_draft": False,
    },
    "standard": {
        "boundary_enforcement": "warn",
        "allow_parallel_across_owners": True,
        "max_active_per_developer": 1,
        "require_integration_gate": True,
        "auto_branch_per_feature": True,
        "require_architecture_map": True,
        "require_lead": True,
        "require_email": True,
        "lead_only_completion": False,
        "allow_dev_bug_draft": False,
    },
    "strict": {
        "boundary_enforcement": "strict",
        "allow_parallel_across_owners": True,
        "max_active_per_developer": 1,
        "require_integration_gate": True,
        "auto_branch_per_feature": True,
        "require_architecture_map": True,
        "require_lead": True,
        "require_email": True,
        "lead_only_completion": True,
        "allow_dev_bug_draft": False,
    },
}


class ConfigError(ValueError):
    """Raised when configuration values or keys are invalid."""


def default_config(
    project_name: str,
    description: str = "",
    enabled_agents: list[str] | None = None,
    database_enabled: bool = True,
    database_paradigm: str = "auto",
    design_enabled: bool = True,
    preferred_design_skill: str = "",
    design_framework: str = "auto",
    branch_per_spec: bool = False,
    git_workflow_enabled: bool = False,
    workflow_mode: str = "individual",
    team_preset: str = "lite",
    commands: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Return a clean default `.agentic/config.yaml` dictionary."""
    clean_preset = str(team_preset or "lite").strip().lower() or "lite"
    if clean_preset not in SUPPORTED_TEAM_PRESETS:
        raise ConfigError(
            f"Unsupported team preset '{team_preset}'. "
            f"Supported: {', '.join(SUPPORTED_TEAM_PRESETS)}"
        )
    agents = list(enabled_agents) if enabled_agents is not None else ["antigravity", "claude"]
    cmds = {
        "test": "",
        "lint": "",
        "typecheck": "",
        "build": "",
        "deploy_dev": "",
        "deploy_prod": "",
    }
    if commands:
        for k in cmds:
            if k in commands and commands[k]:
                cmds[k] = str(commands[k])

    return {
        "project": {
            "name": project_name,
            "description": description,
        },
        "agents": {
            "enabled": agents,
        },
        "workflow": {
            "mode": workflow_mode.strip().lower() if workflow_mode else "individual",
            "database": {
                "enabled": database_enabled,
                "paradigm": database_paradigm,
            },
            "design": {
                "enabled": design_enabled,
                "preferred_skill": preferred_design_skill.strip(),
                "framework": design_framework.strip() or "auto",
            },
            "roadmap": {
                "allow_parallel_specs": False,
            },
            "team": {
                "preset": clean_preset,
                **deepcopy(TEAM_PRESET_PROFILES[clean_preset]),
            },
            "git": {
                "enabled": git_workflow_enabled,
                "strategy": "gitflow",
                "production_branch": "main",
                "development_branch": "develop",
                "branch_per_spec": branch_per_spec,
                "branch_prefix": "spec/",
                "feature_branch_prefix": "feature/",
                "fix_branch_prefix": "fix/",
                "refactor_branch_prefix": "refactor/",
                "hotfix_branch_prefix": "hotfix/",
                "remote": "origin",
                "merge_mode": "local",
                "tag_prefix": "v",
                "changelog": True,
                "version_files": [],
                "deploy": {
                    "auto_deploy": False,
                },
            },
        },
        "commands": cmds,
    }


def validate_config(data: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a loaded configuration mapping."""
    if not isinstance(data, dict):
        raise ConfigError("Configuration root must be a YAML mapping.")

    merged = default_config(
        project_name=str(data.get("project", {}).get("name", "unnamed-project"))
        if isinstance(data.get("project"), dict)
        else "unnamed-project"
    )
    _deep_merge(merged, data)

    enabled = merged["agents"].get("enabled", [])
    if not isinstance(enabled, list):
        raise ConfigError("'agents.enabled' must be a list of agent adapter keys.")
    normalized_agents: list[str] = []
    for item in enabled:
        key = str(item).strip().lower()
        if key == "generic":
            continue
        if key not in SUPPORTED_AGENTS:
            raise ConfigError(
                f"Unsupported agent adapter '{key}'. "
                f"Supported adapters: {', '.join(SUPPORTED_AGENTS)}"
            )
        if key not in normalized_agents:
            normalized_agents.append(key)
    merged["agents"]["enabled"] = normalized_agents

    workflow_mode = str(merged["workflow"].get("mode", "individual") or "individual").strip().lower()
    if workflow_mode not in SUPPORTED_WORKFLOW_MODES:
        raise ConfigError(
            f"Unsupported workflow mode '{workflow_mode}'. "
            f"Supported: {', '.join(SUPPORTED_WORKFLOW_MODES)}"
        )
    merged["workflow"]["mode"] = workflow_mode

    raw_workflow = data.get("workflow") if isinstance(data.get("workflow"), dict) else {}
    raw_team = raw_workflow.get("team") if isinstance(raw_workflow.get("team"), dict) else {}

    if "preset" in raw_team and raw_team.get("preset") is not None:
        team_preset = str(raw_team.get("preset", "")).strip().lower()
    elif raw_team.get("require_integration_gate") is True:
        # Preserve v0.4.0 upgraded Team Mode repositories as `standard`.
        team_preset = "standard"
    else:
        team_preset = "lite"

    if team_preset not in SUPPORTED_TEAM_PRESETS:
        raise ConfigError(
            f"Unsupported team preset '{raw_team.get('preset', team_preset)}'. "
            f"Supported: {', '.join(SUPPORTED_TEAM_PRESETS)}"
        )

    team_cfg = deepcopy(TEAM_PRESET_PROFILES[team_preset])
    for key, val in raw_team.items():
        if key != "preset":
            team_cfg[key] = val

    enforcement = (
        str(team_cfg.get("boundary_enforcement", "warn") or "warn").strip().lower()
    )
    if enforcement not in SUPPORTED_BOUNDARY_ENFORCEMENTS:
        raise ConfigError(
            f"Unsupported team boundary enforcement '{enforcement}'. "
            f"Supported: {', '.join(SUPPORTED_BOUNDARY_ENFORCEMENTS)}"
        )
    raw_max_active = team_cfg.get("max_active_per_developer", 1)
    if isinstance(raw_max_active, bool):
        raise ConfigError("'workflow.team.max_active_per_developer' must be an integer >= 1.")
    try:
        max_active = int(raw_max_active)
    except (TypeError, ValueError) as exc:
        raise ConfigError(
            "'workflow.team.max_active_per_developer' must be an integer >= 1."
        ) from exc
    if max_active < 1:
        raise ConfigError("'workflow.team.max_active_per_developer' must be an integer >= 1.")
    merged["workflow"]["team"] = {
        "preset": team_preset,
        "boundary_enforcement": enforcement,
        "allow_parallel_across_owners": bool(
            team_cfg.get("allow_parallel_across_owners", True)
        ),
        "max_active_per_developer": max_active,
        "require_integration_gate": bool(team_cfg.get("require_integration_gate", False)),
        "auto_branch_per_feature": bool(team_cfg.get("auto_branch_per_feature", False)),
        "require_architecture_map": bool(team_cfg.get("require_architecture_map", False)),
        "require_lead": bool(team_cfg.get("require_lead", True)),
        "require_email": bool(team_cfg.get("require_email", True)),
        "lead_only_completion": bool(team_cfg.get("lead_only_completion", False)),
        "allow_dev_bug_draft": bool(team_cfg.get("allow_dev_bug_draft", False)),
    }

    paradigm = str(merged["workflow"]["database"].get("paradigm", "auto")).strip().lower()
    if paradigm not in SUPPORTED_PARADIGMS:
        raise ConfigError(
            f"Unsupported database paradigm '{paradigm}'. "
            f"Supported: {', '.join(SUPPORTED_PARADIGMS)}"
        )
    merged["workflow"]["database"]["paradigm"] = paradigm
    merged["workflow"]["database"]["enabled"] = bool(
        merged["workflow"]["database"].get("enabled", True)
    )
    merged["workflow"]["design"]["enabled"] = bool(
        merged["workflow"]["design"].get("enabled", True)
    )
    merged["workflow"]["design"]["preferred_skill"] = str(
        merged["workflow"]["design"].get("preferred_skill", "") or ""
    ).strip()
    merged["workflow"]["design"]["framework"] = (
        str(merged["workflow"]["design"].get("framework", "auto") or "auto").strip() or "auto"
    )
    merged["workflow"]["roadmap"]["allow_parallel_specs"] = bool(
        merged["workflow"]["roadmap"].get("allow_parallel_specs", False)
    )
    git_cfg = merged["workflow"]["git"]
    git_cfg["enabled"] = bool(git_cfg.get("enabled", False))
    strategy = str(git_cfg.get("strategy", "gitflow") or "gitflow").strip().lower()
    if strategy not in SUPPORTED_GIT_STRATEGIES:
        raise ConfigError(
            f"Unsupported git strategy '{strategy}'. "
            f"Supported: {', '.join(SUPPORTED_GIT_STRATEGIES)}"
        )
    git_cfg["strategy"] = strategy
    git_cfg["production_branch"] = (
        str(git_cfg.get("production_branch", "main") or "main").strip() or "main"
    )
    git_cfg["development_branch"] = (
        str(git_cfg.get("development_branch", "develop") or "develop").strip() or "develop"
    )
    git_cfg["branch_per_spec"] = bool(git_cfg.get("branch_per_spec", False))
    git_cfg["branch_prefix"] = (
        str(git_cfg.get("branch_prefix", "spec/") or "spec/").strip() or "spec/"
    )
    git_cfg["feature_branch_prefix"] = (
        str(git_cfg.get("feature_branch_prefix", "feature/") or "feature/").strip() or "feature/"
    )
    git_cfg["fix_branch_prefix"] = (
        str(git_cfg.get("fix_branch_prefix", "fix/") or "fix/").strip() or "fix/"
    )
    git_cfg["refactor_branch_prefix"] = (
        str(git_cfg.get("refactor_branch_prefix", "refactor/") or "refactor/").strip()
        or "refactor/"
    )
    git_cfg["hotfix_branch_prefix"] = (
        str(git_cfg.get("hotfix_branch_prefix", "hotfix/") or "hotfix/").strip() or "hotfix/"
    )
    git_cfg["remote"] = str(git_cfg.get("remote", "origin") or "origin").strip() or "origin"
    merge_mode = str(git_cfg.get("merge_mode", "local") or "local").strip().lower()
    if merge_mode not in SUPPORTED_GIT_MERGE_MODES:
        raise ConfigError(
            f"Unsupported git merge mode '{merge_mode}'. "
            f"Supported: {', '.join(SUPPORTED_GIT_MERGE_MODES)}"
        )
    git_cfg["merge_mode"] = merge_mode
    git_cfg["tag_prefix"] = str(git_cfg.get("tag_prefix", "v") if git_cfg.get("tag_prefix") is not None else "v").strip()
    git_cfg["changelog"] = bool(git_cfg.get("changelog", True))
    raw_version_files = git_cfg.get("version_files", [])
    if not isinstance(raw_version_files, list):
        raise ConfigError("'workflow.git.version_files' must be a list of file paths.")
    git_cfg["version_files"] = [str(item).strip() for item in raw_version_files if str(item).strip()]
    deploy_cfg = git_cfg.get("deploy")
    if not isinstance(deploy_cfg, dict):
        deploy_cfg = {}
    git_cfg["deploy"] = {
        "auto_deploy": bool(deploy_cfg.get("auto_deploy", False)),
    }
    return merged


def load_config(config_path: Path) -> dict[str, Any]:
    """Load and validate `.agentic/config.yaml`."""
    if not config_path.is_file():
        raise ConfigError(f"Configuration file not found: {config_path}")
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return validate_config(raw or {})


def save_config(config_path: Path, data: dict[str, Any]) -> dict[str, Any]:
    """Validate and persist `.agentic/config.yaml`."""
    validated = validate_config(data)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# Agentic Tooling (atool) project configuration\n"
        "# Edit safely — preserved across 'atool upgrade'. Run 'atool sync' after changing agents.\n\n"
    )
    rendered = yaml.safe_dump(validated, sort_keys=False, allow_unicode=True)
    config_path.write_text(header + rendered, encoding="utf-8", newline="\n")
    return validated


def migrate_config_file(config_path: Path) -> tuple[dict[str, Any], list[str]]:
    """Non-destructively add newly introduced default keys to `.agentic/config.yaml`."""
    if not config_path.is_file():
        raise ConfigError(f"Configuration file not found: {config_path}")
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ConfigError("Configuration root must be a YAML mapping.")

    validated = validate_config(raw)
    added_keys = _find_missing_dotted_keys(raw, validated)
    if added_keys:
        save_config(config_path, validated)
    return validated, added_keys


def _find_missing_dotted_keys(
    existing: dict[str, Any],
    target: dict[str, Any],
    prefix: str = "",
) -> list[str]:
    missing: list[str] = []
    for key, val in target.items():
        dotted = f"{prefix}.{key}" if prefix else key
        if key not in existing:
            missing.append(dotted)
        elif isinstance(val, dict) and isinstance(existing.get(key), dict):
            missing.extend(_find_missing_dotted_keys(existing[key], val, prefix=dotted))
    return missing


def get_config_value(data: dict[str, Any], dotted_key: str) -> Any:
    """Retrieve a nested configuration value using dot notation (e.g., `workflow.database.enabled`)."""
    parts = [p for p in dotted_key.split(".") if p]
    if not parts:
        raise ConfigError("Config key must not be empty.")
    cursor: Any = data
    for part in parts:
        if not isinstance(cursor, dict) or part not in cursor:
            raise ConfigError(f"Unknown configuration key: '{dotted_key}'")
        cursor = cursor[part]
    return cursor


def apply_team_preset(data: dict[str, Any], preset: str) -> dict[str, Any]:
    """Return a validated copy of `data` with `workflow.team` reset to the named preset profile."""
    norm_preset = str(preset or "").strip().lower()
    if norm_preset not in SUPPORTED_TEAM_PRESETS:
        raise ConfigError(
            f"Unsupported team preset '{preset}'. "
            f"Supported: {', '.join(SUPPORTED_TEAM_PRESETS)}"
        )
    updated = deepcopy(data)
    workflow = updated.setdefault("workflow", {})
    if not isinstance(workflow, dict):
        workflow = {}
        updated["workflow"] = workflow
    workflow["team"] = {
        "preset": norm_preset,
        **deepcopy(TEAM_PRESET_PROFILES[norm_preset]),
    }
    return validate_config(updated)


def set_config_value(data: dict[str, Any], dotted_key: str, raw_value: str) -> dict[str, Any]:
    """Return a validated copy of `data` with `dotted_key` updated to `raw_value`."""
    parts = [p for p in dotted_key.split(".") if p]
    if not parts:
        raise ConfigError("Config key must not be empty.")

    if parts == ["workflow", "team", "preset"]:
        return apply_team_preset(data, raw_value)

    updated = deepcopy(data)
    cursor: Any = updated
    for part in parts[:-1]:
        if not isinstance(cursor, dict) or part not in cursor:
            raise ConfigError(f"Unknown configuration key: '{dotted_key}'")
        cursor = cursor[part]

    leaf = parts[-1]
    if not isinstance(cursor, dict) or leaf not in cursor:
        raise ConfigError(f"Unknown configuration key: '{dotted_key}'")

    existing = cursor[leaf]
    cursor[leaf] = _coerce_value(raw_value, existing)
    return validate_config(updated)


def detect_project_commands(root: Path) -> dict[str, str]:
    """Inspect common manifests in `root` to suggest default test/lint/typecheck/build commands."""
    detected: dict[str, str] = {"test": "", "lint": "", "typecheck": "", "build": ""}

    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        _detect_python_commands(pyproject, detected)
        return detected

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        _detect_node_commands(root, pkg_json, detected)
        return detected

    if (root / "go.mod").is_file():
        detected["test"] = "go test ./..."
        detected["lint"] = "go vet ./..."
        detected["build"] = "go build ./..."
        return detected

    if (root / "Cargo.toml").is_file():
        detected["test"] = "cargo test"
        detected["lint"] = "cargo clippy --all-targets"
        detected["build"] = "cargo build"
        return detected

    return detected


def _detect_python_commands(pyproject: Path, detected: dict[str, str]) -> None:
    try:
        parsed = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        parsed = {}

    raw_text = pyproject.read_text(encoding="utf-8", errors="ignore").lower()
    use_uv = (pyproject.parent / "uv.lock").is_file() or "dependency-groups" in parsed
    prefix = "uv run " if use_uv else ""

    if "pytest" in raw_text or (pyproject.parent / "tests").is_dir():
        detected["test"] = f"{prefix}pytest"
    if "ruff" in raw_text:
        detected["lint"] = f"{prefix}ruff check ."
    if "mypy" in raw_text:
        detected["typecheck"] = f"{prefix}mypy ."
    elif "pyright" in raw_text:
        detected["typecheck"] = f"{prefix}pyright"


def _detect_node_commands(root: Path, pkg_json: Path, detected: dict[str, str]) -> None:
    try:
        parsed = json.loads(pkg_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return

    scripts = parsed.get("scripts")
    if not isinstance(scripts, dict):
        return

    if (root / "pnpm-lock.yaml").is_file():
        runner = "pnpm"
    elif (root / "yarn.lock").is_file():
        runner = "yarn"
    elif (root / "bun.lockb").is_file() or (root / "bun.lock").is_file():
        runner = "bun run"
    else:
        runner = "npm run"

    if "test" in scripts:
        detected["test"] = f"{runner} test" if runner != "npm run" else "npm test"
    if "lint" in scripts:
        detected["lint"] = f"{runner} lint"
    if "typecheck" in scripts:
        detected["typecheck"] = f"{runner} typecheck"
    elif "type-check" in scripts:
        detected["typecheck"] = f"{runner} type-check"
    if "build" in scripts:
        detected["build"] = f"{runner} build"


def _coerce_value(raw_value: str, existing: Any) -> Any:
    text = raw_value.strip()
    if isinstance(existing, bool):
        lowered = text.lower()
        if lowered in {"true", "1", "yes", "on"}:
            return True
        if lowered in {"false", "0", "no", "off"}:
            return False
        raise ConfigError(f"Expected boolean value (true/false), got '{raw_value}'.")
    if isinstance(existing, int):
        try:
            return int(text)
        except ValueError as exc:
            raise ConfigError(f"Expected integer value, got '{raw_value}'.") from exc
    if isinstance(existing, list):
        if not text:
            return []
        return [item.strip() for item in text.split(",") if item.strip()]
    return text


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> None:
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
