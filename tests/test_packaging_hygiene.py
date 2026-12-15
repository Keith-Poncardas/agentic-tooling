"""Packaging hygiene and Vercel docs website integration checks (FEAT-016)."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_pyproject_excludes_website_from_wheel_and_sdist() -> None:
    pyproject_path = REPO_ROOT / "pyproject.toml"
    data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))

    hatch_targets = data["tool"]["hatch"]["build"]["targets"]
    wheel_packages = hatch_targets["wheel"]["packages"]
    sdist_includes = hatch_targets["sdist"]["include"]

    assert wheel_packages == ["src/agentic_tooling"]
    assert all("website" not in entry for entry in wheel_packages)
    assert all("website" not in entry for entry in sdist_includes)
    assert "/src" in sdist_includes


def test_gitignore_ignores_website_build_artifacts() -> None:
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    for expected in ("website/node_modules/", "website/dist/", "website/.vite/"):
        assert expected in gitignore


def test_vercel_json_spa_routing_and_build_config() -> None:
    vercel_path = REPO_ROOT / "website" / "vercel.json"
    assert vercel_path.is_file(), "website/vercel.json must exist"

    cfg = json.loads(vercel_path.read_text(encoding="utf-8"))
    assert cfg.get("framework") == "vite"
    assert cfg.get("buildCommand") == "npm run build"
    assert cfg.get("outputDirectory") == "dist"

    rewrites = cfg.get("rewrites", [])
    assert {"source": "/(.*)", "destination": "/index.html"} in rewrites

    headers = cfg.get("headers", [])
    assert any(
        rule.get("source") == "/assets/(.*)"
        and any(
            h.get("key") == "Cache-Control" and "immutable" in h.get("value", "")
            for h in rule.get("headers", [])
        )
        for rule in headers
    )


def test_readme_links_official_docs_website() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Official Bilingual Documentation Website" in readme
    assert "website/public/favicon.svg" in readme
    assert "website/vercel.json" in readme
    assert "website/src/content/en/deployment.md" in readme
    assert "website/src/content/fil/deployment.md" in readme
    assert "Individual vs. Team Mode" in readme
    assert "Optional Git Workflow" in readme

    # Verify every relative local file link in README.md resolves to an existing path
    link_targets = re.findall(r'\]\(([^)#]+)\)|src="([^"]+)"', readme)
    for md_target, img_target in link_targets:
        target = (md_target or img_target).strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        resolved = REPO_ROOT / target
        assert resolved.exists(), f"Broken relative link in README.md: {target}"
