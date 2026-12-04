"""Deterministic zero-LLM brownfield repository scanner and legacy context snapshotter."""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agentic_tooling.config import detect_project_commands
from agentic_tooling.git_utils import is_git_repo
from agentic_tooling.paths import ProjectPaths

_IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        ".tox",
        ".nox",
        ".next",
        ".nuxt",
        ".svelte-kit",
        ".turbo",
        "dist",
        "build",
        "target",
        "out",
        "coverage",
        ".agentic",
        ".agents",
        ".claude",
        ".cursor",
        ".gemini",
    }
)

_CANONICAL_SDD_DOC_SUBDIRS: frozenset[str] = frozenset(
    {"context", "database", "design", "roadmap", "changes", "architecture"}
)

_SOURCE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".py",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".go",
        ".rs",
        ".java",
        ".kt",
        ".rb",
        ".php",
        ".cs",
        ".swift",
        ".vue",
        ".svelte",
        ".astro",
    }
)

_RELATIONAL_DEP_SIGNALS: tuple[tuple[str, str], ...] = (
    ("prisma", "Prisma ORM"),
    ("drizzle-orm", "Drizzle ORM"),
    ("typeorm", "TypeORM"),
    ("sequelize", "Sequelize"),
    ("knex", "Knex.js"),
    ("sqlalchemy", "SQLAlchemy"),
    ("sqlmodel", "SQLModel"),
    ("alembic", "Alembic"),
    ("django", "Django ORM"),
    ("psycopg", "PostgreSQL (psycopg)"),
    ("asyncpg", "PostgreSQL (asyncpg)"),
    ("pg", "PostgreSQL (pg)"),
    ("mysql2", "MySQL"),
    ("pymysql", "MySQL"),
    ("sqlite3", "SQLite"),
    ("better-sqlite3", "SQLite"),
    ("supabase", "Supabase"),
    ("gorm.io", "GORM"),
    ("sqlx", "SQLx"),
    ("diesel", "Diesel"),
)

_DOCUMENT_DEP_SIGNALS: tuple[tuple[str, str], ...] = (
    ("mongoose", "MongoDB (Mongoose)"),
    ("mongodb", "MongoDB"),
    ("pymongo", "MongoDB (PyMongo)"),
    ("motor", "MongoDB (Motor)"),
    ("firebase", "Firebase / Firestore"),
    ("firestore", "Firestore"),
    ("dynamodb", "DynamoDB"),
    ("boto3", "AWS SDK (check DynamoDB/RDS)"),
    ("redis", "Redis"),
    ("ioredis", "Redis"),
    ("upstash", "Upstash Redis"),
)

_UI_DEP_SIGNALS: tuple[tuple[str, str], ...] = (
    ("next", "Next.js"),
    ("react", "React"),
    ("vue", "Vue"),
    ("nuxt", "Nuxt"),
    ("svelte", "Svelte"),
    ("@angular/core", "Angular"),
    ("astro", "Astro"),
    ("tailwindcss", "Tailwind CSS"),
    ("@mui/material", "Material UI"),
    ("@chakra-ui/react", "Chakra UI"),
    ("shadcn", "shadcn/ui"),
    ("storybook", "Storybook"),
    ("streamlit", "Streamlit"),
    ("gradio", "Gradio"),
)

_TEST_FILE_RE = re.compile(
    r"(^test_.*|_test\.[^.]+|\.test\.[^.]+|\.spec\.[^.]+)$", re.IGNORECASE
)


@dataclass(frozen=True)
class LegacyDocEntry:
    path: str
    category: str
    lines: int
    size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "category": self.category,
            "lines": self.lines,
            "size_bytes": self.size_bytes,
        }


@dataclass(frozen=True)
class LegacyAIConfigEntry:
    path: str
    kind: str  # "root-instructions" | "agent-dir" | "legacy-rules"
    agent_hint: str | None = None
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "kind": self.kind,
            "agent_hint": self.agent_hint,
            "note": self.note,
        }


@dataclass
class MigrationScanReport:
    root: str
    project_name: str
    already_initialized: bool
    is_git_repo: bool
    languages: list[str] = field(default_factory=list)
    manifests: list[str] = field(default_factory=list)
    detected_commands: dict[str, str] = field(default_factory=dict)
    database_recommended: bool = False
    database_paradigm: str = "auto"
    database_signals: list[str] = field(default_factory=list)
    design_recommended: bool = False
    design_framework: str = "auto"
    design_signals: list[str] = field(default_factory=list)
    recommended_agents: list[str] = field(default_factory=list)
    legacy_docs: list[LegacyDocEntry] = field(default_factory=list)
    legacy_ai_configs: list[LegacyAIConfigEntry] = field(default_factory=list)
    top_level_dirs: list[str] = field(default_factory=list)
    source_roots: list[str] = field(default_factory=list)
    source_file_count: int = 0
    test_file_count: int = 0
    existing_sdd_artifacts: dict[str, bool] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "project_name": self.project_name,
            "already_initialized": self.already_initialized,
            "is_git_repo": self.is_git_repo,
            "languages": self.languages,
            "manifests": self.manifests,
            "detected_commands": self.detected_commands,
            "recommendations": {
                "database_enabled": self.database_recommended,
                "database_paradigm": self.database_paradigm,
                "database_signals": self.database_signals,
                "design_enabled": self.design_recommended,
                "design_framework": self.design_framework,
                "design_signals": self.design_signals,
                "agents": self.recommended_agents,
            },
            "legacy_docs": [d.to_dict() for d in self.legacy_docs],
            "legacy_ai_configs": [c.to_dict() for c in self.legacy_ai_configs],
            "codebase": {
                "top_level_dirs": self.top_level_dirs,
                "source_roots": self.source_roots,
                "source_file_count": self.source_file_count,
                "test_file_count": self.test_file_count,
            },
            "existing_sdd_artifacts": self.existing_sdd_artifacts,
        }


@dataclass(frozen=True)
class SnapshotResult:
    snapshotted: list[str]
    skipped_duplicates: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshotted": self.snapshotted,
            "skipped_duplicates": self.skipped_duplicates,
        }


def scan_repository(root: Path) -> MigrationScanReport:
    """Inspect an existing repository deterministically without mutating any files."""
    resolved = root.resolve()
    paths = ProjectPaths(root=resolved)

    languages: list[str] = []
    manifests: list[str] = []
    dep_tokens: set[str] = set()

    def _add_lang(lang: str) -> None:
        if lang not in languages:
            languages.append(lang)

    def _add_manifest(rel: str) -> None:
        if rel not in manifests:
            manifests.append(rel)

    # Detect manifests and extract dependency tokens
    if (resolved / "pyproject.toml").is_file():
        _add_lang("Python")
        _add_manifest("pyproject.toml")
        dep_tokens.update(_extract_text_tokens(resolved / "pyproject.toml"))
    for req_name in ("requirements.txt", "requirements-dev.txt", "setup.py", "Pipfile"):
        if (resolved / req_name).is_file():
            _add_lang("Python")
            _add_manifest(req_name)
            dep_tokens.update(_extract_text_tokens(resolved / req_name))

    pkg_json = resolved / "package.json"
    if pkg_json.is_file():
        _add_manifest("package.json")
        if (resolved / "tsconfig.json").is_file():
            _add_lang("TypeScript")
            _add_manifest("tsconfig.json")
        else:
            _add_lang("JavaScript")
        dep_tokens.update(_extract_package_json_deps(pkg_json))

    if (resolved / "go.mod").is_file():
        _add_lang("Go")
        _add_manifest("go.mod")
        dep_tokens.update(_extract_text_tokens(resolved / "go.mod"))

    if (resolved / "Cargo.toml").is_file():
        _add_lang("Rust")
        _add_manifest("Cargo.toml")
        dep_tokens.update(_extract_text_tokens(resolved / "Cargo.toml"))

    for java_manifest in ("pom.xml", "build.gradle", "build.gradle.kts"):
        if (resolved / java_manifest).is_file():
            _add_lang("Java/Kotlin")
            _add_manifest(java_manifest)

    if (resolved / "Gemfile").is_file():
        _add_lang("Ruby")
        _add_manifest("Gemfile")
        dep_tokens.update(_extract_text_tokens(resolved / "Gemfile"))

    if (resolved / "composer.json").is_file():
        _add_lang("PHP")
        _add_manifest("composer.json")
        dep_tokens.update(_extract_text_tokens(resolved / "composer.json"))

    for csproj in sorted(resolved.glob("*.csproj")):
        _add_lang("C#/.NET")
        _add_manifest(csproj.name)

    for infra_file in ("Dockerfile", "docker-compose.yml", "docker-compose.yaml", "Makefile"):
        if (resolved / infra_file).is_file():
            _add_manifest(infra_file)

    if (resolved / ".github" / "workflows").is_dir():
        _add_manifest(".github/workflows/")

    # Commands auto-detection
    commands = detect_project_commands(resolved)
    if (
        commands.get("lint", "").endswith("ruff check .")
        and (resolved / "src").is_dir()
        and (resolved / "tests").is_dir()
    ):
        commands["lint"] = commands["lint"].removesuffix(".") + "src tests"

    # Database & UI/Design signals
    db_signals, db_paradigm = _detect_database_signals(resolved, dep_tokens)
    ui_signals, ui_framework = _detect_ui_signals(resolved, dep_tokens)

    # Top-level structure & file counts
    top_level_dirs: list[str] = []
    source_roots: list[str] = []
    for child in sorted(resolved.iterdir()):
        if child.is_dir() and child.name not in _IGNORED_DIRS:
            top_level_dirs.append(child.name)
            if child.name in {"src", "app", "apps", "lib", "pkg", "cmd", "packages", "server", "web"}:
                source_roots.append(child.name)

    source_count, test_count, ui_file_count = _count_codebase_files(resolved)
    if ui_file_count > 0 and not ui_signals:
        ui_signals.append(f"{ui_file_count} UI component/stylesheet file(s) detected")

    # Legacy documentation & existing AI configs
    legacy_docs = _discover_legacy_docs(resolved)
    legacy_ai_configs = _discover_legacy_ai_configs(resolved)

    recommended_agents: list[str] = []
    for cfg in legacy_ai_configs:
        if cfg.agent_hint and cfg.agent_hint not in recommended_agents:
            recommended_agents.append(cfg.agent_hint)
    if not recommended_agents:
        recommended_agents = ["antigravity", "claude"]

    existing_sdd_artifacts = {
        "config": paths.config_file.is_file(),
        "raw_requirements": paths.raw_requirements_file.is_file(),
        "project_context": paths.project_context_file.is_file(),
        "database_architecture": paths.database_architecture_file.is_file(),
        "design_system": paths.design_system_file.is_file(),
        "roadmap": paths.roadmap_yaml_file.is_file(),
        "architecture_overview": (paths.architecture_dir / "overview.md").is_file(),
    }

    return MigrationScanReport(
        root=resolved.as_posix(),
        project_name=resolved.name,
        already_initialized=paths.config_file.is_file(),
        is_git_repo=is_git_repo(resolved),
        languages=languages,
        manifests=manifests,
        detected_commands=commands,
        database_recommended=bool(db_signals),
        database_paradigm=db_paradigm,
        database_signals=db_signals,
        design_recommended=bool(ui_signals),
        design_framework=ui_framework,
        design_signals=ui_signals,
        recommended_agents=recommended_agents,
        legacy_docs=legacy_docs,
        legacy_ai_configs=legacy_ai_configs,
        top_level_dirs=top_level_dirs,
        source_roots=source_roots,
        source_file_count=source_count,
        test_file_count=test_count,
        existing_sdd_artifacts=existing_sdd_artifacts,
    )


def snapshot_legacy_sources(paths: ProjectPaths, sources: list[Path]) -> SnapshotResult:
    """Append verbatim legacy doc snapshots into `docs/context/raw-requirements.md` idempotently."""
    paths.context_dir.mkdir(parents=True, exist_ok=True)
    raw_file = paths.raw_requirements_file
    if raw_file.is_file():
        existing_text = raw_file.read_text(encoding="utf-8")
    else:
        existing_text = (
            "# Raw Project Requirements\n\n"
            "> Immutable append-only archive of raw developer notes and migrated legacy context.\n"
        )

    snapshotted: list[str] = []
    skipped_duplicates: list[str] = []
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    additions: list[str] = []

    for src in sources:
        resolved = src.resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"Legacy source file not found: '{src}'")
        content = resolved.read_text(encoding="utf-8")
        normalized = content.replace("\r\n", "\n").replace("\r", "\n").strip()
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]

        try:
            rel_label = resolved.relative_to(paths.root).as_posix()
        except ValueError:
            rel_label = resolved.as_posix()

        marker = f"<!-- ATOOL-MIGRATE-SOURCE: {rel_label} sha256:{digest} -->"
        if marker in existing_text or any(marker in block for block in additions):
            skipped_duplicates.append(rel_label)
            continue

        block = (
            f"\n---\n\n"
            f"## Migrated Legacy Context — `{rel_label}` ({now})\n\n"
            f"{marker}\n"
            f"- **Source:** `{rel_label}`\n"
            f"- **Content SHA-256 (prefix):** `{digest}`\n\n"
            f"{normalized}\n"
        )
        additions.append(block)
        snapshotted.append(rel_label)

    if additions:
        combined = existing_text.rstrip() + "\n" + "".join(additions)
        raw_file.write_text(combined, encoding="utf-8", newline="\n")

    return SnapshotResult(snapshotted=snapshotted, skipped_duplicates=skipped_duplicates)


def _extract_text_tokens(path: Path) -> set[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
    except OSError:
        return set()
    return set(re.findall(r"[a-z0-9@._/-]{2,}", text))


def _extract_package_json_deps(pkg_json: Path) -> set[str]:
    try:
        parsed = json.loads(pkg_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    tokens: set[str] = set()
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps = parsed.get(section)
        if isinstance(deps, dict):
            for name in deps:
                tokens.add(str(name).lower())
    return tokens


def _token_matches(dep_tokens: set[str], needle: str) -> bool:
    if needle in dep_tokens:
        return True
    for tok in dep_tokens:
        if tok == needle or tok.startswith(f"{needle}==") or tok.startswith(f"{needle}>="):
            return True
        if "/" in needle and needle in tok:
            return True
    return False


def _detect_database_signals(root: Path, dep_tokens: set[str]) -> tuple[list[str], str]:
    signals: list[str] = []
    has_relational = False
    has_document = False

    # Schema / migration files
    schema_checks: tuple[tuple[str, str, str], ...] = (
        ("prisma/schema.prisma", "Prisma schema (prisma/schema.prisma)", "relational"),
        ("alembic.ini", "Alembic migrations (alembic.ini)", "relational"),
        ("alembic", "Alembic directory (alembic/)", "relational"),
        ("supabase", "Supabase directory (supabase/)", "relational"),
        ("migrations", "Database migrations directory (migrations/)", "relational"),
    )
    for rel, label, kind in schema_checks:
        if (root / rel).exists():
            signals.append(label)
            if kind == "relational":
                has_relational = True

    for drizzle in sorted(root.glob("drizzle.config.*")):
        signals.append(f"Drizzle config ({drizzle.name})")
        has_relational = True

    for sql_file in sorted(root.glob("*.sql"))[:3]:
        signals.append(f"SQL schema ({sql_file.name})")
        has_relational = True

    for needle, label in _RELATIONAL_DEP_SIGNALS:
        if _token_matches(dep_tokens, needle):
            signals.append(f"Dependency: {label}")
            has_relational = True

    for needle, label in _DOCUMENT_DEP_SIGNALS:
        if needle == "boto3":
            continue
        if _token_matches(dep_tokens, needle):
            signals.append(f"Dependency: {label}")
            has_document = True

    if has_relational and has_document:
        paradigm = "hybrid"
    elif has_relational:
        paradigm = "relational"
    elif has_document:
        paradigm = "document"
    else:
        paradigm = "auto"

    return signals, paradigm


def _detect_ui_signals(root: Path, dep_tokens: set[str]) -> tuple[list[str], str]:
    signals: list[str] = []
    frameworks: list[str] = []

    for needle, label in _UI_DEP_SIGNALS:
        if _token_matches(dep_tokens, needle):
            signals.append(f"Dependency: {label}")
            if label not in frameworks:
                frameworks.append(label)

    for cfg_name in (
        "tailwind.config.js",
        "tailwind.config.ts",
        "tailwind.config.mjs",
        "tailwind.config.cjs",
        "components.json",
        "next.config.js",
        "next.config.ts",
        "next.config.mjs",
        "vite.config.ts",
        "vite.config.js",
        "nuxt.config.ts",
        "svelte.config.js",
        "astro.config.mjs",
    ):
        if (root / cfg_name).is_file():
            signals.append(f"Config: {cfg_name}")

    framework_str = " + ".join(frameworks[:3]) if frameworks else "auto"
    return signals, framework_str


def _count_codebase_files(root: Path) -> tuple[int, int, int]:
    source_count = 0
    test_count = 0
    ui_count = 0
    ui_exts = {".tsx", ".jsx", ".vue", ".svelte", ".astro"}

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in _IGNORED_DIRS and not d.startswith(".")]
        rel_dir = Path(dirpath).relative_to(root)
        in_test_dir = any(part.lower() in {"tests", "test", "__tests__", "spec"} for part in rel_dir.parts)

        for fname in filenames:
            suffix = Path(fname).suffix.lower()
            if suffix in ui_exts:
                ui_count += 1
            if suffix in _SOURCE_EXTENSIONS:
                if in_test_dir or _TEST_FILE_RE.search(fname):
                    test_count += 1
                else:
                    source_count += 1

    return source_count, test_count, ui_count


def _discover_legacy_docs(root: Path) -> list[LegacyDocEntry]:
    entries: list[LegacyDocEntry] = []
    seen: set[str] = set()

    def _record(path: Path, category: str) -> None:
        if not path.is_file():
            return
        rel = path.relative_to(root).as_posix()
        if rel in seen:
            return
        seen.add(rel)
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
            size = path.stat().st_size
        except OSError:
            return
        line_count = len(text.splitlines())
        entries.append(LegacyDocEntry(path=rel, category=category, lines=line_count, size_bytes=size))

    # Root-level markdown docs (excluding managed agent entrypoints)
    skip_root = {"AGENTS.md", "CLAUDE.md", "GEMINI.md"}
    for md in sorted(root.glob("*.md")):
        if md.name in skip_root:
            continue
        _record(md, _classify_doc(md.name))

    # Common legacy context/spec directories
    for folder_name, default_cat in (
        ("context", "context"),
        ("notes", "context"),
        ("prds", "spec"),
        (".spec-kit", "spec"),
    ):
        folder = root / folder_name
        if folder.is_dir():
            for doc in sorted(folder.rglob("*.md")):
                _record(doc, default_cat)

    # Non-canonical files inside docs/ (preserves existing user guides & legacy docs)
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for doc in sorted(docs_dir.rglob("*.md")):
            rel_parts = doc.relative_to(docs_dir).parts
            if rel_parts and rel_parts[0] in _CANONICAL_SDD_DOC_SUBDIRS:
                continue
            _record(doc, _classify_doc(doc.name, default="guide"))

    return entries


def _classify_doc(filename: str, default: str = "doc") -> str:
    lower = filename.lower()
    if lower == "readme.md":
        return "readme"
    if any(k in lower for k in ("prd", "spec", "requirement", "context", "project")):
        return "context"
    if "arch" in lower or "design" in lower:
        return "architecture"
    if "roadmap" in lower or "todo" in lower:
        return "roadmap"
    if "changelog" in lower or "history" in lower:
        return "changelog"
    return default


def _discover_legacy_ai_configs(root: Path) -> list[LegacyAIConfigEntry]:
    found: list[LegacyAIConfigEntry] = []

    checks: tuple[tuple[str, str, str | None, str], ...] = (
        ("AGENTS.md", "root-instructions", None, "Preserved via <!-- ATOOL:BEGIN/END --> markers."),
        ("CLAUDE.md", "root-instructions", "claude", "Preserved via <!-- ATOOL:BEGIN/END --> markers."),
        (".claude", "agent-dir", "claude", "Existing Claude Code configuration directory."),
        (".agents", "agent-dir", "antigravity", "Existing Antigravity configuration directory."),
        (
            ".github/copilot-instructions.md",
            "root-instructions",
            "copilot",
            "Preserved via <!-- ATOOL:BEGIN/END --> markers.",
        ),
        ("GEMINI.md", "root-instructions", "gemini", "Preserved via <!-- ATOOL:BEGIN/END --> markers."),
        (".gemini", "agent-dir", "gemini", "Existing Gemini CLI configuration directory."),
        (".cursor", "agent-dir", "cursor", "Existing Cursor rules/commands directory."),
        (
            ".cursorrules",
            "legacy-rules",
            "cursor",
            "Legacy Cursor rules file; review and import durable rules into .agentic/custom/rules/.",
        ),
        (
            ".windsurfrules",
            "legacy-rules",
            None,
            "Legacy Windsurf rules file; review and import durable rules into .agentic/custom/rules/.",
        ),
        (
            ".clinerules",
            "legacy-rules",
            None,
            "Legacy Cline rules file; review and import durable rules into .agentic/custom/rules/.",
        ),
    )

    for rel, kind, agent_hint, note in checks:
        target = root / rel
        if target.exists():
            found.append(LegacyAIConfigEntry(path=rel, kind=kind, agent_hint=agent_hint, note=note))

    return found
