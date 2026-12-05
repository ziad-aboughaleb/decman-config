---
name: project-docs-architect
description: Analyze an entire codebase or project directory to generate industry-standard README.md files or comprehensive technical documentation. Use whenever the user asks to read, scan, or inspect their whole project, repository, or codebase to write, update, or improve a README, setup guide, API reference, architecture doc, or full documentation suite.
---

# Project Docs Architect

Inspect a full project codebase and generate high-craft, industry-standard `README.md` files or multi-file documentation suites tailored to the project's actual architecture, dependencies, and conventions.

## When to Use

- The user asks to generate, rewrite, or improve a `README.md` after reading their project.
- The user asks for specific documentation (architecture overview, API reference, setup/deployment guide, contributing guide) based on their codebase.
- The user says "read my whole project and document it" or "generate docs for this repo."

## Core Workflow

### 1. Full-Codebase Discovery

Before writing a single line of documentation, inspect the project systematically so every command, path, and feature is verified against real code:

- **Map the tree:** List directory structure while ignoring build artifacts, dependencies (`node_modules`, `.venv`, `dist`, `build`, `.git`), and lockfiles.
- **Inspect manifests and configs:** Read package manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`), environment templates (`.env.example`), Dockerfiles, CI workflows (`.github/workflows`), and existing docs.
- **Trace entry points and core modules:** Read main entry points, CLI definitions, API routes, database schemas, and key business logic to understand how the system actually works end-to-end.
- **Verify commands:** Confirm exact build, test, lint, and run scripts from configuration files rather than guessing standard conventions.

### 2. Determine Deliverable Mode

- **Default (`README.md`):** If the user asks for a README or does not specify a format, produce a scannable, front-door `README.md` (aim for 150-350 lines unless the project is massive). Keep deep technical details out of the README; link to `docs/` instead.
- **Targeted Docs (when specified):** If the user specifies particular docs (e.g., `ARCHITECTURE.md`, `API.md`, `CONTRIBUTING.md`, or a `docs/` folder), generate those exact files using the Diataxis framework (separating tutorials, how-to guides, technical reference, and architectural explanation).

### 3. Apply Industry-Standard README Architecture

Structure `README.md` in this exact order, omitting only sections genuinely inapplicable to the project:

1. **Title & Value Proposition:** H1 project name, concise one-sentence description of what problem it solves, and relevant status/license/version badges (only if verifiable from the repo).
2. **Overview / Key Features:** 3-6 concrete bullet points highlighting capabilities grounded in actual code, plus a quick visual or ASCII/Mermaid architecture diagram if helpful.
3. **Prerequisites & Quickstart:** Exact runtime versions, system dependencies, and copy-pasteable commands (`git clone`, install, `.env` setup, run) that get a developer running in under 5 minutes.
4. **Usage & Examples:** Real CLI invocations, API request/response snippets, or code examples pulled directly from existing tests, routes, or entry points.
5. **Configuration:** Markdown table documenting environment variables or config flags (`Variable`, `Required`, `Default`, `Description`) extracted from `.env.example` or config loaders.
6. **Project Structure:** Annotated directory tree showing top-level folders and their responsibilities.
7. **Development & Testing:** Commands for running test suites, linters, type-checkers, and local builds.
8. **Contributing & License:** Brief contribution workflow (or link to `CONTRIBUTING.md`) and explicit license reference from `LICENSE`.

### 4. Enforce Documentation Craft Standards

- **Zero Hallucinated Commands or Flags:** Every CLI flag, endpoint, env var, and script must exist in the inspected files.
- **Concrete Over Promotional:** Replace vague adjectives ("blazingly fast", "seamless") with specific facts ("processes 10k rows/sec", "zero-config SQLite fallback").
- **GitHub-Flavored Markdown (GFM) Hygiene:** Specify language tags on all fenced code blocks (`bash`, `json`, `typescript`, `python`), use tables for multi-variable reference data, keep paragraphs under 4 lines, and use descriptive link text instead of "click here."
- **Audience-First Flow:** Put installation and quickstart before deep architecture explanations so users can run the project immediately.

## Gotchas

- **Do not dump raw directory listings:** Summarize the directory tree cleanly to 2-3 levels deep, excluding generated folders.
- **Do not invent `.env` variables:** Only document environment variables confirmed in `.env.example` or source code config lookups.
- **Do not bloat the README:** If a section exceeds 40-50 lines (such as exhaustive API endpoints or deep architecture), extract it into `docs/<topic>.md` and link to it from `README.md`.
