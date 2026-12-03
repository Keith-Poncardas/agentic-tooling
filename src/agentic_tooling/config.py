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
    commands: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Return a clean default `.agentic/config.yaml` dictionary."""
    agents = list(enabled_agents) if enabled_agents is not None else ["antigravity", "claude"]
    cmds = {
        "test": "",
        "lint": "",
        "typecheck": "",
        "build": "",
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
            "git": {
                "branch_per_spec": branch_per_spec,
                "branch_prefix": "spec/",
                "feature_branch_prefix": "feat/",
                "fix_branch_prefix": "fix/",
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
    merged["workflow"]["git"]["branch_per_spec"] = bool(
        merged["workflow"]["git"].get("branch_per_spec", False)
    )
    merged["workflow"]["git"]["branch_prefix"] = (
        str(merged["workflow"]["git"].get("branch_prefix", "spec/") or "spec/").strip() or "spec/"
    )
    merged["workflow"]["git"]["feature_branch_prefix"] = (
        str(merged["workflow"]["git"].get("feature_branch_prefix", "feat/") or "feat/").strip()
        or "feat/"
    )
    merged["workflow"]["git"]["fix_branch_prefix"] = (
        str(merged["workflow"]["git"].get("fix_branch_prefix", "fix/") or "fix/").strip() or "fix/"
    )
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


def set_config_value(data: dict[str, Any], dotted_key: str, raw_value: str) -> dict[str, Any]:
    """Return a validated copy of `data` with `dotted_key` updated to `raw_value`."""
    parts = [p for p in dotted_key.split(".") if p]
    if not parts:
        raise ConfigError("Config key must not be empty.")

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
