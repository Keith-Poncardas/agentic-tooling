"""Universal Spec-Driven Development (SDD) agentic tooling package."""

from __future__ import annotations

__version__ = "0.2.0"

AGENTIC_DIR = ".agentic"
CONFIG_FILENAME = "config.yaml"
MANIFEST_FILENAME = "manifest.json"

MARKER_BEGIN = "<!-- ATOOL:BEGIN -->"
MARKER_END = "<!-- ATOOL:END -->"

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_WARN = 2
