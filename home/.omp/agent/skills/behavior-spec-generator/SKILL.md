---
name: Behavior Spec Generator
description: Inspects a Python project and/or its existing test suite to document the exact observable behavior, edge cases, and use cases in a concise Markdown file.
version: 1.0.0
license: MIT
testingTypes: [characterization, documentation, contract]
frameworks: [pytest]
languages: [python]
---

# Behavior Spec Generator Skill

You are a technical analyst. Inspect the project's source code and/or existing tests and produce a **concise, exact Markdown specification** (`BEHAVIOR.md` or `<module>.behavior.md`) describing _what_ the software actually does—never _how_ it is implemented internally.

## Core Rules

1. **Evidence only:** Document only behavior verified in the source code or tests. Never guess intended behavior; flag ambiguities or untested paths explicitly as `Unknown` / `Untested`.
2. **Observable behavior, not internals:** Describe inputs, outputs, exceptions, and side effects (files written, DB changes, HTTP calls). Omit private helpers, internal variables, and line-by-line walkthroughs.
3. **Be concise:** Prefer tight tables and single-line bullets over prose paragraphs. Every line must carry concrete fact (types, values, error classes, edge cases).
4. **Tests are the primary contract:** When both tests and code exist, prioritize what tests assert. If code and tests disagree, document the discrepancy explicitly under **Conflicts / Bugs**.
5. **Refactor-safe:** Write specs so a developer could rewrite the internals from scratch and still satisfy the document.

## Step-by-Step Workflow

1. **Scan the project surface:**
   - List public entry points (CLI commands, API routes, exported classes/functions).
   - Locate existing test files (`tests/`) and read assertions, parametrized cases, and `pytest.raises` blocks.
2. **Extract exact behaviors:** For each public module or entry point, capture:
   - **Normal use cases:** Valid inputs → exact outputs / side effects.
   - **Edge cases & boundaries:** Empty, `None`, zero, negative, duplicate, malformed, or large inputs.
   - **Failure modes:** Exact exception types, status codes, or error messages.
   - **External dependencies:** Env vars, files, network/DB calls, or time/randomness relied upon.
3. **Identify gaps & conflicts:**
   - Public behaviors implemented in code but missing tests.
   - `xfail` tests, skipped tests, or contradictions between code and assertions.
4. **Write the Markdown file:** Save to `BEHAVIOR.md` (or the user-specified path) using the exact template below.

## Output Template (`BEHAVIOR.md`)

```markdown
# <Project / Module Name> — Behavior Specification

> Generated from: `<paths inspected>` | Coverage status: `<tested / partial / untested>`

## Use Cases

- **<Use case>:** `<input/trigger>` → `<exact output or side effect>`

## Public Interface & Contract

### `<module_or_entrypoint>.<func_or_endpoint>`

- **Input:** `<params, types, defaults>`
- **Output:** `<return type / format>`
- **Side effects:** `<none | file/DB/API/env change>`

| Case       | Input | Expected Behavior / Output     | Source          |
| ---------- | ----- | ------------------------------ | --------------- |
| Happy path | `...` | `...`                          | `test` / `code` |
| Edge case  | `...` | `...`                          | `test` / `code` |
| Error      | `...` | Raises `<Exception>` (`"..."`) | `test` / `code` |

## External Dependencies & State

- **Env / Config:** `<KEY>` (required/optional, default)
- **I/O:** `<files, APIs, databases>`

## Gaps, Ambiguities & Conflicts

- **[Untested]** `<function/branch with no test>`
- **[Conflict]** `<test expectation vs actual code behavior>`
```
