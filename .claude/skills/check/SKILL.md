---
name: check
description: Run every check CI runs (ruff, format, mypy, import rules, tests) and fix what fails. Use before saying a change is done or before a commit.
allowed-tools: Bash(uv run ruff *) Bash(uv run mypy *) Bash(uv run lint-imports *) Bash(uv run pytest *)
---

Run these in order and fix every failure before moving to the next:

1. `uv run ruff check --fix .`
2. `uv run ruff format .`
3. `uv run mypy .`
4. `uv run lint-imports` — a broken contract means a module reached into another one or a
   layer called upward. Fix the design (use the other module's `contracts/`, move the code
   to the right layer); never add an `ignore_imports` entry to silence it.
5. `uv run pytest` — needs PostgreSQL at `TEST_DATABASE_URL`.

Report what failed and what you changed. Do not weaken a check (no blanket `# type: ignore`,
`noqa`, or skipped tests) to make it pass.
