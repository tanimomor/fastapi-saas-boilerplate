---
name: new-module
description: Create a new business module (e.g. invoices, products) with the project's full structure, wire it in, and give it a migration and tests. Use when adding a new feature area or resource.
argument-hint: "<module_name> [--minimal] [what it is for]"
---

Create the module `$ARGUMENTS` following the project rules.

1. Pick the name: snake_case, plural (`invoices`, `stock_items`). Use `--minimal` only for
   simple lookup data (no events, rules, or permissions of its own).
2. Run `uv run python manage.py new-module <name>` (add `--entity <ClassName>` if the singular
   is irregular).
3. Model the data in `modules/<name>/domain/models.py`: real fields, `BaseEntity`, mixins
   (`DocumentMixin`, `LedgerEntry`) where they fit, rules as methods or in `rules.py`.
4. Schemas: `uv run python manage.py gen-schemas <name>` prints a starting point; edit
   `contracts/schemas.py` so clients cannot send `id`, `tenant_id`, status or totals.
5. Fill in the service use cases, routes (with permissions), permission actions,
   error codes and their en/bn messages, events, and the contract Protocol.
6. Wire it: add the name to `installed_modules` in `core/config.py` (and `.env.example`),
   and to the independence contract in `.importlinter`.
7. Migration: `uv run alembic revision --autogenerate -m "add <name>"`; review it.
8. Tests in `tests/unit/<name>/` and `tests/integration/<name>/`: happy path, rules,
   403 without permission, 404 for another tenant.
9. Run the `check` skill and fix everything until it passes.
