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

---

## Team Mode Authorization & Identity Errors (`exit 1`)

### Active Developer Identity Unresolved (`identity_unresolved`)
**Cause:** In Team Mode (`workflow.mode: team`), all mutating commands fail closed when `ATOOL_DEVELOPER` and `git config user.email` do not match a registered member in `docs/team/roster.yaml`. (`--dev <id>` is restricted to read-only views.)

**Fix:** Configure your Git email to match your roster entry or set `ATOOL_DEVELOPER`:
```bash
git config user.email "you@company.dev"
# or in the current shell:
# PowerShell: $env:ATOOL_DEVELOPER = "your-id"
# Bash/Zsh:   export ATOOL_DEVELOPER="your-id"
atool team whoami
```

### Unauthorized Action (`spec_unassigned`, `spec_owned_by_other`, `lead_only_action`, `force_requires_lead`)
**Cause:** Having repository access does not grant permission to create features, claim unassigned tasks, modify another developer's assigned spec, approve project artifacts, or bypass gates with `--force`.

**Fix:**
- Inspect your authorized actionable queue with `atool roadmap next` or `atool team my-work`.
- Ask a Lead Developer to assign or reassign the feature via `atool team assign <SPEC-ID> --owner <your-id>`.
- If `workflow.team.lead_only_completion: true` (e.g., `strict` preset), complete `verification.md` and ask a Lead Developer to run `atool roadmap complete <SPEC-ID>`.
- Run `atool team validate-roster` if `missing_lead` is reported (register at least one Lead Developer via `/agentic-assign-team`).
