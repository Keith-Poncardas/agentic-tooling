---
artifact: batch
status: approved
version: 2
updated_at: '2026-12-15T14:51:39Z'
upstream_hashes:
  project_context: d7b2f05055cb5fda298a66b142da723c26e0b8ac136c32bb2e8be6fc81afb001
---

# Batch Change Intake: BATCH-003 — Official Bilingual Documentation Website (EN / FIL)

## 1. Verbatim Raw Request

> Create a complete, comprehensive, and beginner-friendly **official documentation website** for our tool.
>
> The documentation must cover the entire tool, including all existing features and the newly introduced **v0.4.0 update**, which adds optional support for multi-developer and team-based development.
>
> The goal is to create documentation so detailed that even users with little to no technical background can follow it successfully. Do not assume that users already understand programming concepts, command-line tools, Git, project configuration, or software development workflows.
>
> ## 1. Technology Stack and Deployment
>
> Build the documentation website using:
>
> - **React.js** – Frontend framework.
> - **Vite** – Development server and build tool.
> - **TypeScript** – Preferred for maintainable documentation components.
> - **Tailwind CSS** – Styling.
> - **Vercel** – Hosting and deployment platform.
>
> The website must be production-ready and deployable to Vercel.
>
> Keep the architecture simple, maintainable, responsive, and easy to extend as new tool versions and features are introduced.
>
> ## 2. Documentation Language Support
>
> Implement complete bilingual documentation with two available languages:
>
> - English
> - Filipino (Tagalog)
>
> Provide a visible language switcher in the documentation interface.
>
> Requirements:
>
> - Users must be able to switch between English and Filipino at any time.
> - All documentation content must be available in both languages.
> - Navigation labels, headings, instructions, descriptions, examples, warnings, and technical explanations must also support both languages.
> - Switching languages should preserve the user's current documentation page whenever possible.
> - Use natural and understandable Filipino rather than overly formal or difficult translations.
> - Technical terms such as CLI, Git, Repository, Feature, Configuration, Dependencies, and Deployment may remain in English when translating them would make the instructions harder to understand.
>
> The default language should be English.
>
> ## 3. Documentation Website Design and Navigation
>
> Create a modern, professional documentation interface inspired by well-designed developer documentation platforms.
>
> The interface should prioritize readability and ease of navigation.
>
> Recommended layout:
>
> **Header**
> - Tool logo and name.
> - Documentation version indicator.
> - Language switcher (EN / FIL).
> - GitHub repository link.
> - Search documentation functionality.
>
> **Sidebar**
> - Getting Started
> - Installation
> - Prerequisites
> - Quick Start
> - Core Concepts
> - Configuration
> - Development Workflows
> - Individual Development
> - Team Development
> - Feature Documentation
> - Commands and Usage
> - Troubleshooting
> - FAQ
> - Changelog
> - Deployment
>
> **Main Content**
> - Clear page titles and descriptions.
> - Step-by-step instructions.
> - Code examples with syntax highlighting and copy buttons.
> - Screenshots or diagrams when necessary.
> - Important notes, warnings, and tips.
> - Previous and Next navigation.
> - Breadcrumbs showing the current documentation location.
>
> **Table of Contents**
> - Automatically generated from page headings.
> - Highlight the currently viewed section.
> - Allow users to navigate directly to specific sections.
>
> Make the documentation mobile-friendly, with a responsive sidebar and accessible navigation.
>
> ## 4. Complete Documentation Coverage
>
> Do not limit the documentation to a basic installation guide.
>
> Document the entire tool, explaining what every feature does, why it exists, when to use it, and how to use it.
>
> Cover the following sections:
>
> ### A. Introduction
>
> Explain:
>
> - What the tool is.
> - What problems it solves.
> - Why it was created.
> - Its main capabilities.
> - Who should use it.
> - How it differs from traditional software development workflows.
> - How it works with AI coding agents.
> - Supported development modes.
> - Supported technologies and environments, based on the actual implementation.
>
> Include a simple overview of the complete development workflow.
>
> ### B. Prerequisites
>
> Provide a detailed list of everything users need before installing the tool.
>
> For each prerequisite, explain:
>
> - What it is.
> - Why it is needed.
> - How to check whether it is already installed.
> - How to install it if it is missing.
> - How to verify that the installation was successful.
>
> Include all actual runtime, package manager, operating system, Git, AI coding agent, and other environment requirements based on the tool's implementation.
>
> Do not invent unsupported requirements.
>
> ### C. Installation Guide
>
> Create a complete installation tutorial.
>
> Cover:
>
> 1. Preparing the development environment.
> 2. Installing the required dependencies.
> 3. Cloning or obtaining the repository.
> 4. Installing the tool.
> 5. Configuring environment variables if required.
> 6. Initializing the tool.
> 7. Verifying that everything works.
> 8. Common installation errors and their solutions.
>
> Provide commands for Windows PowerShell and other supported operating systems where applicable.
>
> Explain exactly where users should execute each command.
>
> ### D. Quick Start Guide
>
> Create a beginner-friendly tutorial showing how to use the tool to start a new project from scratch.
>
> Explain the complete workflow, including:
>
> - Initializing a project.
> - Setting up the project context.
> - Providing raw project requirements.
> - Generating the initial project documentation.
> - Clarifying requirements.
> - Reviewing and refining specifications.
> - Generating the database design or ERD when supported.
> - Creating the development roadmap.
> - Implementing features.
> - Updating implementation status.
> - Maintaining project documentation and context.
>
> Use a practical example project throughout the tutorial so users can understand how each stage connects to the next.
>
> ### E. Core Concepts and Architecture
>
> Explain the internal concepts and architecture of the tool.
>
> Document every actual module, directory, configuration file, generated artifact, workflow, command, and supported capability.
>
> Explain the purpose of each important file and directory.
>
> Include examples of how the tool organizes project context, specifications, skills, workflows, and development progress.
>
> ### F. Feature-by-Feature Documentation
>
> Create a dedicated documentation page for every major feature.
>
> For each feature, explain:
>
> 1. What it does.
> 2. Why it exists.
> 3. When to use it.
> 4. How to use it step by step.
> 5. Required inputs.
> 6. Expected outputs.
> 7. Example usage.
> 8. Common mistakes.
> 9. Troubleshooting.
>
> Ensure that no existing feature is omitted.
>
> ## 5. Version 0.4.0 – Individual and Team Development
>
> This is a particularly important section.
>
> Document the new v0.4.0 functionality in detail.
>
> The tool supports two development modes:
>
> **Individual Mode**
>
> For developers working alone on a project.
>
> Explain how a solo developer can initialize and manage a project without unnecessary team configuration.
>
> **Team Mode**
>
> For projects involving multiple developers or development teams.
>
> Explain how the tool supports collaborative development while minimizing overlapping implementations, integration issues, missing dependencies, and architectural inconsistencies.
>
> Cover the following areas based on the actual implementation:
>
> - Choosing Individual Mode or Team Mode.
> - Initializing a team project.
> - Defining team members and responsibilities.
> - Dividing project requirements into features.
> - Assigning features to developers.
> - Establishing feature ownership and implementation boundaries.
> - Defining shared components and resources.
> - Managing API contracts and integration points.
> - Managing database schema dependencies.
> - Identifying feature dependencies before implementation.
> - Establishing implementation order.
> - Preventing overlapping implementations.
> - Managing shared files and components.
> - Coordinating independent development.
> - Tracking implementation progress.
> - Integrating completed features.
> - Identifying and resolving conflicts.
> - Validating the complete application after integration.
>
> Use a realistic example:
>
> A team of three developers is building an application.
>
> - Developer A: Authentication.
> - Developer B: User Management.
> - Developer C: Dashboard.
>
> Show how the tool should organize their responsibilities, specifications, dependencies, implementation boundaries, and integration requirements.
>
> Explain how Developer B can work independently without accidentally breaking Developer A's authentication implementation.
>
> Also explain what happens when two features need to modify the same shared resource.
>
> **Important:** Clearly distinguish between capabilities that are already implemented in v0.4.0 and recommended workflows or future capabilities. Do not document planned functionality as if it already exists.
>
> ## 6. Commands and CLI Reference
>
> Create a complete command reference.
>
> For every supported command, document:
>
> - Command syntax.
> - Description.
> - Available arguments and options.
> - Required and optional parameters.
> - Expected behavior.
> - Example commands.
> - Expected output.
> - Common errors.
>
> Group commands according to their purpose.
>
> Do not invent commands or parameters. Inspect the actual source code and CLI implementation to establish the correct reference.
>
> ## 7. Troubleshooting and FAQ
>
> Create an extensive troubleshooting section.
>
> Cover common problems such as:
>
> - Installation failures.
> - Missing dependencies.
> - Incorrect environment configuration.
> - Command not recognized.
> - Initialization errors.
> - Incorrect project structure.
> - AI agent integration issues.
> - Specification generation problems.
> - Missing project context.
> - Feature dependency conflicts.
> - Team assignment issues.
> - Git and merge conflicts.
> - Integration failures.
>
> For each problem, provide:
>
> - Symptoms.
> - Possible causes.
> - Step-by-step solutions.
> - Verification steps to confirm that the problem is resolved.
>
> Include an FAQ section for beginners.
>
> ## 8. Changelog and Version History
>
> Document the available versions and their changes.
>
> At minimum, include v0.4.0.
>
> Explain what changed, what was added, what was improved, and whether existing users need to update their configurations or workflows.
>
> Only include version history supported by the repository or existing project documentation.
>
> ## 9. Deployment to Vercel
>
> Prepare the documentation website for production deployment.
>
> Include:
>
> - Production build configuration.
> - Vite configuration.
> - Vercel configuration if necessary.
> - Environment variables if required.
> - SPA routing configuration.
> - GitHub repository integration.
> - Vercel deployment instructions.
> - Custom domain configuration.
> - Post-deployment verification.
>
> The website should be easy to update whenever new documentation is added.
>
> ## 10. Documentation Quality Standards
>
> Follow these requirements throughout the entire website:
>
> - Write for beginners first.
> - Never skip important steps.
> - Never assume users know what a command does.
> - Explain unfamiliar technical terms.
> - Include complete, copyable code examples.
> - Explain expected results after executing commands.
> - Provide Windows instructions because many users may be using Windows.
> - Include practical examples instead of relying only on abstract explanations.
> - Use diagrams when they genuinely improve understanding.
> - Keep navigation consistent across all pages.
> - Avoid unnecessarily complicated technical language.
> - Keep English and Filipino documentation equally complete.
>
> The documentation must be based on the actual source code, existing README files, project specifications, configuration files, CLI commands, and implemented functionality.
>
> **Do not guess how the tool works.** Inspect the repository thoroughly before writing the documentation. If a feature is unclear or its implementation cannot be verified, identify it instead of inventing behavior.
>
> ## 11. Expected Deliverables
>
> The completed task should include:
>
> 1. A fully functional React + Vite documentation website.
> 2. Complete English documentation.
> 3. Complete Filipino documentation.
> 4. Functional language switching.
> 5. Responsive navigation and sidebar.
> 6. Documentation search.
> 7. Code examples with copy functionality.
> 8. Table of contents and page navigation.
> 9. Complete v0.4.0 documentation.
> 10. Installation and deployment guides.
> 11. A production-ready Vercel configuration.
> 12. A maintainable documentation structure for future updates.
>
> ### Final Objective
>
> I want this to become the official documentation website of our tool, not just a landing page or a collection of basic instructions.
>
> A first-time user should be able to discover the tool, understand its purpose, install it, configure it, initialize a project, use every supported feature, choose between Individual Mode and Team Mode, and successfully follow the complete development workflow without needing someone to guide them personally.
>
> Make the documentation comprehensive, accurate, beginner-friendly, and easy to maintain as the tool evolves.

## 2. Context Impact Scan

- **Project Context Alignment:**
  - `docs/context/project-context.md` (v3, approved) defines `agentic-tooling` (`atool` v0.4.0) as a pure-Python CLI tool (`src/agentic_tooling`) with clean wheel packaging (`packages = ["src/agentic_tooling"]`) and currently marks the project as UI-free (`workflow.design.enabled: false`).
  - Adding an official **companion React + Vite + TypeScript + Tailwind CSS documentation website** (isolated outside `src/agentic_tooling` and `docs/`, e.g., in `website/`) aligns with the repository's distribution and onboarding goals while preserving **100% pure-Python wheel cleanliness** and zero interference with `atool`'s canonical Markdown SDD files under `docs/`.
  - Local workstation already has Node.js `v22.23.4`, `npm 10.9.9`, and `pnpm 12.25.1` available for local building, typechecking, and testing.
- **Database Impact:** None (`workflow.database.enabled: false`; the documentation website is a static/client-rendered React SPA deployed on Vercel with zero backend database).
- **Design / UI Impact:** Significant UI surface inside the new companion documentation website (responsive 3-column docs layout: Header + Sidebar + Main Content + Sticky TOC, bilingual EN/FIL switcher, search modal, syntax-highlighted code blocks with copy button, callouts, diagrams, mobile drawer). Does **not** alter the Python `atool` CLI or require enabling `workflow.design` for the Python package unless desired.
- **Related Specs & Code (Ground-Truth Source Inventory to Document):**
  - **Python CLI Entry & Core Modules (`src/agentic_tooling/`):** `cli.py`, `config.py`, `paths.py`, `manifest.py`, `frontmatter.py`, `roadmap.py`, `brief.py`, `memory.py`, `migrate.py`, `git_utils.py`, `git_release.py`, `team.py`, `team_boundaries.py`, `team_guards.py`, `team_board.py`.
  - **All 12 CLI Command Modules (`src/agentic_tooling/commands/`):** `init_cmd.py`, `migrate_cmd.py`, `sync_cmd.py`, `check_cmd.py`, `brief_cmd.py`, `config_cmd.py`, `roadmap_cmd.py`, `verify_cmd.py`, `memory_cmd.py`, `skill_cmd.py`, `git_cmd.py`, `team_cmd.py`.
  - **All 6 Multi-Agent Adapters (`src/agentic_tooling/adapters/`):** `antigravity.py`, `claude.py`, `cursor.py`, `copilot.py`, `gemini.py`, `generic.py`.
  - **All 14 Bundled Slash Skills (`src/agentic_tooling/assets/core/skills/`):** `agentic-migrate`, `agentic-context`, `agentic-grill`, `agentic-db`, `agentic-design`, `agentic-roadmap`, `agentic-spec`, `agentic-plan`, `agentic-implement`, `agentic-verify`, `agentic-feature`, `agentic-fix`, `agentic-git`, `agentic-team` + 6 agent roles + 16 templates + 2 core rules + dynamic rules (`design-preferences`, `git-workflow`, `team-workflow`).
  - **Existing Docs & Packaging to Audit & Keep Isolated:** `README.md`, `CHANGELOG.md`, `install.ps1`, `install.sh`, `pyproject.toml` (ensure `sdist`/`wheel` exclude `website/node_modules` and `website/dist`), `.gitignore`, `docs/*.md`, `docs/architecture/overview.md`, `docs/roadmap/roadmap.yaml` (`PHASE-1`–`PHASE-4`, `GIT-WORKFLOW`, `FIXES`, `TEAM-MODE` implemented vs `PHASE-5` planned).

## 3. Proposed Breakdown & Ordering

- **Target Phase:** `--phase DOCS-SITE --phase-title "Official Bilingual Documentation Website (EN / FIL)"`

| Order | Kind | Proposed Title | Depends On | Objective & Key Criteria |
|---:|---|---|---|---|
| 1 | `feature` | Documentation Website Foundation, Bilingual Routing & Layout Shell | None | Scaffold React + Vite + TypeScript + Tailwind CSS app in isolated web directory, update `.gitignore` and verify zero Python packaging leakage, implement EN/FIL i18n context & URL-preserving language switcher, responsive 3-column docs shell (Header with logo/name/version badge/EN-FIL switcher/GitHub link/search button, collapsible Sidebar + mobile drawer, Breadcrumbs, Prev/Next navigation, auto-generated scrollspy Table of Contents), and reusable documentation primitives (syntax-highlighted code blocks with copy button, terminal command + expected output blocks, Note/Tip/Warning/Important callouts, Mermaid/SVG diagram blocks). |
| 2 | `feature` | Client-Side Bilingual Search Engine & Maintainable Content Architecture | `#1` | Implement structured, version-extensible bilingual content registry (EN + FIL paired docs), instant `Ctrl+K`/`Cmd+K` full-text search modal indexing titles, headings, CLI commands, and snippets (with cross-language technical term matching in FIL mode), and automated build/test validators checking 100% EN ↔ FIL route/page/heading parity and zero broken internal links. |
| 3 | `feature` | Beginner-Friendly Onboarding, Architecture & Configuration Docs (EN + FIL) | `#1`, `#2` | Author complete, source-verified English and natural Filipino pages for **Introduction**, **Prerequisites** (what/why/check/install/verify for every actual requirement), **Installation Guide** (Windows PowerShell, macOS, Linux, `install.ps1`/`install.sh`/`uvx`/source, verification, common errors), **Quick Start Guide** (end-to-end sample project tutorial from `atool init` to `atool roadmap complete`), **Core Concepts & Architecture** (all real modules, directories, `.agentic/core` vs `custom`, manifest, drift, adapters, artifacts), and **Configuration Guide** (every `.agentic/config.yaml` key & `atool config`). |
| 4 | `feature` | Feature-by-Feature Guides & v0.4.0 Individual vs Team Mode Deep-Dive (EN + FIL) | `#1`, `#2`, `#3` | Author complete EN + FIL feature-by-feature pages (9-part structure: what/why/when/steps/inputs/outputs/examples/mistakes/troubleshooting) for every implemented capability (Day-1 6-Phase SDD, Brownfield Migration, Day-2 Feature/Fix & `BATCH-NNN`, Multi-Agent Adapter Sync, Database & Pluggable Design Skills, Custom Skills & Memory, Optional Git Workflow & Release Management) plus dedicated **Individual Mode** and **Team Mode (v0.4.0)** pages with the realistic 3-developer walkthrough (Dev A: Auth, Dev B: User Management, Dev C: Dashboard), shared-resource conflict resolution, contract-first parallelism, 6-state integration gate, and explicit implemented-in-v0.4.0 vs planned/recommended distinction. |
| 5 | `feature` | Complete CLI & Skills Reference, Troubleshooting, FAQ & Changelog (EN + FIL) | `#1`, `#2`, `#3` | Inspect all 12 CLI command modules and 14 bundled skills to author exhaustive EN + FIL **Commands & CLI Reference** (grouped by purpose with syntax, required/optional flags, behavior, copyable examples, expected outputs, exit codes, common errors), **Slash Skills Reference**, **Troubleshooting Guide** (symptoms, causes, step-by-step fixes, verification steps across all listed failure modes including Windows quirks), **Beginner FAQ**, and **Changelog & Version History** (`v0.1.0`–`v0.4.0` + upgrade guidance). |
| 6 | `feature` | Vercel Production Config, Deployment Guide, README Integration & E2E Quality Verification | `#1`, `#2`, `#3`, `#4`, `#5` | Add production-ready Vercel SPA routing & build configuration (`vercel.json` + Vite config), author complete EN + FIL **Deployment to Vercel** guide (Vite/Vercel config, GitHub integration, env vars if any, custom domain, post-deployment verification), link the docs website from root `README.md`, and run complete automated verification (EN/FIL parity, link check, TypeScript typecheck, Vite production build, UI smoke tests, Python `pytest`/`ruff`, and wheel/sdist cleanliness). |

## 4. Surgical Upstream Doc Deltas

- `docs/context/project-context.md` (Section 4 Core Features & Section 5 Technology Stack & Architectural Constraints): Add a brief note documenting the companion React + Vite + TypeScript + Tailwind CSS official documentation website under `website/` (deployed to Vercel) while preserving the constraint that the packaged Python `atool` CLI wheel remains 100% pure-Python and UI-free. Apply after approval and run `atool approve project-context` + `atool roadmap sync-hashes`.

## 5. Resolved Design Decisions (Grilling Log)

1. **Directory Location (`website/`):** Top-level `website/` directory inside this repository, completely isolated from canonical SDD Markdown files under `docs/` and excluded from Python wheel/sdist distributions.
2. **Package Manager & CSS Stack:** `npm` + **Tailwind CSS v4** (`@tailwindcss/vite`) with React, Vite, and TypeScript for zero extra package-manager friction on Windows and Vercel.
3. **Content Architecture:** Per-locale Markdown files (`website/src/content/en/*.md` + `website/src/content/fil/*.md`) with typed metadata/nav registry, custom callouts (`note`/`tip`/`warning`/`important`), terminal blocks, and Mermaid diagrams so adding `v0.5.0+` content stays fast and maintainable.
4. **URL Routing & Language Persistence:** Locale-prefixed routes (`/en/<slug>` and `/fil/<slug>`, with `/` redirecting to `/en/introduction` or saved locale) plus `localStorage` persistence, preserving the exact page and heading anchor on EN ↔ FIL toggle.
5. **Visual Theme, Color Mode & Logo:** Clean developer-docs aesthetic (indigo/slate palette) with Light/Dark mode toggle (defaulting to Light, persisted in `localStorage`) and a custom SVG logo mark for `atool`.
6. **Diagrams & Visuals Format:** Live themed Mermaid/SVG diagrams + rich styled terminal command & expected-output blocks (theme-aware in Light/Dark mode and maintainable without stale PNG screenshots).
7. **Version Indicator & Repository Links:** `v0.4.0` version badge in the header linking to the Changelog (architected to extend cleanly into a version dropdown for future releases) + GitHub link `https://github.com/Keith-Poncardas/agentic-tooling`.
8. **Vercel Deployment & Verification Scope:** Production-ready `vercel.json` + complete EN/FIL Vercel deployment guide with zero auto-deploy (`auto_deploy: false`); `atool verify` remains scoped to Python (`uv run pytest` + `ruff`), while website specs additionally run `npm run typecheck`, `npm run build`, and `npm test` (plus parity & link validation).

## 6. Open Questions & Ambiguities

None — all ambiguities resolved.
