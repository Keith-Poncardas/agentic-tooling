"""Canonical project path resolution for agentic-tooling."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from agentic_tooling import AGENTIC_DIR, CONFIG_FILENAME, MANIFEST_FILENAME


class ProjectNotInitializedError(RuntimeError):
    """Raised when no .agentic/config.yaml is found in the current directory hierarchy."""


@dataclass(frozen=True)
class ProjectPaths:
    """Resolved canonical paths for an initialized agentic project."""

    root: Path

    @property
    def agentic_dir(self) -> Path:
        return self.root / AGENTIC_DIR

    @property
    def config_file(self) -> Path:
        return self.agentic_dir / CONFIG_FILENAME

    @property
    def manifest_file(self) -> Path:
        return self.agentic_dir / MANIFEST_FILENAME

    @property
    def core_dir(self) -> Path:
        return self.agentic_dir / "core"

    @property
    def custom_dir(self) -> Path:
        return self.agentic_dir / "custom"

    @property
    def memory_dir(self) -> Path:
        return self.agentic_dir / "memory"

    @property
    def tools_dir(self) -> Path:
        return self.agentic_dir / "tools"

    @property
    def docs_dir(self) -> Path:
        return self.root / "docs"

    @property
    def context_dir(self) -> Path:
        return self.docs_dir / "context"

    @property
    def raw_requirements_file(self) -> Path:
        return self.context_dir / "raw-requirements.md"

    @property
    def project_context_file(self) -> Path:
        return self.context_dir / "project-context.md"

    @property
    def database_dir(self) -> Path:
        return self.docs_dir / "database"

    @property
    def database_erd_file(self) -> Path:
        return self.database_dir / "erd.md"

    @property
    def database_architecture_file(self) -> Path:
        return self.database_dir / "architecture.md"

    @property
    def design_dir(self) -> Path:
        return self.docs_dir / "design"

    @property
    def design_references_dir(self) -> Path:
        return self.design_dir / "references"

    @property
    def design_system_file(self) -> Path:
        return self.design_dir / "design-system.md"

    @property
    def design_tokens_file(self) -> Path:
        return self.design_dir / "tokens.json"

    @property
    def roadmap_dir(self) -> Path:
        return self.docs_dir / "roadmap"

    @property
    def roadmap_yaml_file(self) -> Path:
        return self.roadmap_dir / "roadmap.yaml"

    @property
    def roadmap_md_file(self) -> Path:
        return self.roadmap_dir / "ROADMAP.md"

    @property
    def architecture_dir(self) -> Path:
        return self.docs_dir / "architecture"

    @property
    def changes_dir(self) -> Path:
        return self.docs_dir / "changes"

    @property
    def team_dir(self) -> Path:
        return self.docs_dir / "team"

    @property
    def team_roster_file(self) -> Path:
        return self.team_dir / "roster.yaml"

    @property
    def team_architecture_map_file(self) -> Path:
        return self.team_dir / "architecture-map.yaml"

    @property
    def team_contracts_dir(self) -> Path:
        return self.team_dir / "contracts"

    @property
    def team_features_dir(self) -> Path:
        return self.team_dir / "features"

    @property
    def team_board_file(self) -> Path:
        return self.team_dir / "BOARD.md"

    @property
    def team_guidelines_file(self) -> Path:
        return self.team_dir / "guidelines.md"

    @property
    def specs_dir(self) -> Path:
        return self.root / "specs"

    @property
    def agents_md_file(self) -> Path:
        return self.root / "AGENTS.md"

    def spec_dir(self, spec_id: str, slug: str) -> Path:
        return self.specs_dir / f"{spec_id}-{slug}"

    def find_spec_dir(self, spec_id: str) -> Path | None:
        """Locate an existing spec workspace matching `<spec_id>-*` or `<spec_id>`."""
        if not self.specs_dir.exists():
            return None
        exact = self.specs_dir / spec_id
        if exact.is_dir():
            return exact
        prefix = f"{spec_id}-"
        for child in sorted(self.specs_dir.iterdir()):
            if child.is_dir() and child.name.startswith(prefix):
                return child
        return None

    def find_batch_file(self, batch_id: str) -> Path | None:
        """Locate a batch intake document matching `docs/changes/<batch_id>.md` or `<batch_id>-*.md`."""
        if not self.changes_dir.is_dir():
            return None
        clean = batch_id.strip()
        exact = self.changes_dir / f"{clean}.md"
        if exact.is_file():
            return exact
        prefix = f"{clean.upper()}-"
        for child in sorted(self.changes_dir.glob("*.md")):
            if child.stem.upper() == clean.upper() or child.stem.upper().startswith(prefix):
                return child
        return None


def find_project_root(start: Path | None = None) -> Path:
    """Walk upward from `start` (or CWD) to find the nearest `.agentic/config.yaml`."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / AGENTIC_DIR / CONFIG_FILENAME).is_file():
            return candidate
    raise ProjectNotInitializedError(
        "No initialized agentic project found (missing '.agentic/config.yaml'). "
        "Run 'atool init' or 'atool init --here' first."
    )


def get_project_paths(start: Path | None = None) -> ProjectPaths:
    """Resolve `ProjectPaths` for the enclosing agentic project."""
    return ProjectPaths(root=find_project_root(start))


def get_bundled_assets_root() -> Path:
    """Return the path to bundled package assets inside `agentic_tooling/assets`."""
    return Path(__file__).resolve().parent / "assets"
