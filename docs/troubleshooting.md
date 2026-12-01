# Troubleshooting Guide

## `atool` Is Not Recognized in PowerShell / IDE Terminal

**Cause:** If you installed manually with `uv tool install`, `%USERPROFILE%\.local\bin` may not yet be loaded in an already-open IDE terminal session.

**Fix:** Run the plug-and-play Windows installer once—it updates your current terminal, Windows User `PATH`, and PowerShell `$PROFILE` automatically:
```powershell
irm https://raw.githubusercontent.com/Keith-Poncardas/agentic-tooling/main/install.ps1 | iex
```
Or run without installing globally via `uvx --from git+https://github.com/Keith-Poncardas/agentic-tooling.git atool <command>`.

---

## `atool check` Exits with Code `2` (`upstream_drift`)

**Cause:** An upstream document (such as `docs/context/project-context.md`) was modified after a downstream artifact (`docs/database/architecture.md` or `docs/roadmap/roadmap.yaml`) was approved.

**Fix:**
1. Inspect the exact drift details with `atool check --json`.
2. Review whether the downstream artifact needs updates (re-run `/agentic-db` or `/agentic-roadmap` if impacted).
3. Re-approve the reconciled downstream artifact (`atool approve database` / `atool approve roadmap`) to record the new upstream SHA-256 hash.

---

## `atool upgrade` Reported Conflicts & Created `.new` Files

**Cause:** A file inside `.agentic/core/` was edited directly, so `atool upgrade` preserved your local edits and wrote the incoming core version alongside it as `<file>.new`.

**Fix:**
1. Move your custom changes into `.agentic/custom/` (matching the asset name) so they override `core` cleanly across future upgrades.
2. Run `atool upgrade --force` to restore clean core files, delete any leftover `.new` files, and re-run `atool sync`.

---

## `atool roadmap complete` Fails with Missing or Unchecked `verification.md`

**Cause:** Phase 6 prevents stamping `IMPLEMENTED` unless `specs/<id>-<slug>/verification.md` exists, contains at least one checked `- [x]` criterion, and has zero remaining unchecked `- [ ]` criteria.

**Fix:** Run `/agentic-verify <spec-id>` (or `atool verify <spec-id>`) and ensure every acceptance criterion is verified and checked off in `verification.md`.

---

## Working Without Git

If Git is not installed or you don't want Git integration:
- Initialize with `atool init my-app --no-git`.
- Keep `workflow.git.branch_per_spec: false` in `.agentic/config.yaml`.

All `atool` commands work identically without Git.

---

## Cross-Platform Notes (Windows / macOS / Linux)

- All `atool` helpers run in pure Python—no Bash or PowerShell scripts are required.
- Frontmatter and manifest hashing normalize `CRLF` → `LF`, so teams collaborating across Windows and Linux/macOS get identical SHA-256 hashes.
