"""Git-tracked structured Markdown memory system under `.agentic/memory/`."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agentic_tooling.paths import ProjectPaths

MEMORY_FILES: dict[str, str] = {
    "decisions": "decisions.md",
    "conventions": "conventions.md",
    "glossary": "glossary.md",
    "lessons": "lessons-learned.md",
    "lessons-learned": "lessons-learned.md",
}

CANONICAL_MEMORY_KINDS: tuple[str, ...] = (
    "decisions",
    "conventions",
    "glossary",
    "lessons-learned",
)

_ENTRY_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
_ADR_ID_RE = re.compile(r"^ADR-(\d+):")


class MemoryError(ValueError):
    """Raised when an invalid memory category or file operation occurs."""


@dataclass(frozen=True)
class MemoryEntry:
    kind: str
    heading: str
    date: str
    tags: list[str]
    body: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "heading": self.heading,
            "date": self.date,
            "tags": self.tags,
            "body": self.body,
        }


def resolve_memory_file(paths: ProjectPaths, kind: str) -> tuple[str, Path]:
    """Normalize `kind` and return `(canonical_kind, file_path)`."""
    normalized = kind.strip().lower()
    if normalized not in MEMORY_FILES:
        raise MemoryError(
            f"Unsupported memory category '{kind}'. "
            f"Choose one of: {', '.join(CANONICAL_MEMORY_KINDS)}"
        )
    filename = MEMORY_FILES[normalized]
    canonical = "lessons-learned" if normalized in {"lessons", "lessons-learned"} else normalized
    return canonical, paths.memory_dir / filename


def add_memory_entry(
    paths: ProjectPaths,
    kind: str,
    title: str,
    body: str,
    tags: list[str] | None = None,
) -> MemoryEntry:
    """Append a structured Markdown entry to the corresponding `.agentic/memory/*.md` file."""
    canonical, file_path = resolve_memory_file(paths, kind)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if not file_path.is_file():
        file_path.write_text(f"# Project {canonical.replace('-', ' ').title()}\n", encoding="utf-8")

    existing_text = file_path.read_text(encoding="utf-8")
    now = datetime.now(UTC).strftime("%Y-%m-%d")
    clean_tags = [t.strip() for t in (tags or []) if t.strip()]

    heading = title.strip()
    if canonical == "decisions" and not _ADR_ID_RE.match(heading):
        next_num = _next_adr_number(existing_text)
        heading = f"ADR-{next_num:03d}: {heading}"

    lines = [
        "",
        f"## {heading}",
        "",
        f"- **Date:** {now}",
    ]
    if clean_tags:
        lines.append(f"- **Tags:** {', '.join(clean_tags)}")
    lines.extend(["", body.strip(), ""])

    separator = "" if existing_text.endswith("\n") else "\n"
    file_path.write_text(existing_text + separator + "\n".join(lines), encoding="utf-8")
    return MemoryEntry(
        kind=canonical, heading=heading, date=now, tags=clean_tags, body=body.strip()
    )


def list_memory_entries(paths: ProjectPaths, kind: str | None = None) -> list[MemoryEntry]:
    """Parse entries across one or all `.agentic/memory/*.md` files."""
    if kind is not None:
        canonical, file_path = resolve_memory_file(paths, kind)
        targets = [(canonical, file_path)]
    else:
        targets = [(k, paths.memory_dir / MEMORY_FILES[k]) for k in CANONICAL_MEMORY_KINDS]

    entries: list[MemoryEntry] = []
    for canonical, file_path in targets:
        if not file_path.is_file():
            continue
        entries.extend(_parse_entries(canonical, file_path.read_text(encoding="utf-8")))
    return entries


def _next_adr_number(text: str) -> int:
    highest = 0
    for match in _ENTRY_HEADING_RE.finditer(text):
        adr_match = _ADR_ID_RE.match(match.group(1).strip())
        if adr_match:
            highest = max(highest, int(adr_match.group(1)))
    return highest + 1


def _parse_entries(kind: str, text: str) -> list[MemoryEntry]:
    matches = list(_ENTRY_HEADING_RE.finditer(text))
    entries: list[MemoryEntry] = []
    for idx, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        section = text[start:end].strip()

        date = ""
        tags: list[str] = []
        body_lines: list[str] = []
        for line in section.splitlines():
            stripped = line.strip()
            if stripped.startswith("- **Date:**"):
                date = stripped.removeprefix("- **Date:**").strip()
            elif stripped.startswith("- **Tags:**"):
                raw_tags = stripped.removeprefix("- **Tags:**").strip()
                tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
            else:
                body_lines.append(line)

        body = "\n".join(body_lines).strip()
        entries.append(MemoryEntry(kind=kind, heading=heading, date=date, tags=tags, body=body))
    return entries
