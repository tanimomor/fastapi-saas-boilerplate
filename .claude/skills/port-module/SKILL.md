---
name: port-module
description: Move a feature from an existing codebase (Express, NestJS, Django, Frappe ...) into this project as a module, keeping its behaviour identical and the new code easy to read. Use when porting or rewriting an existing feature here.
argument-hint: "<path to the old module> [new_module_name]"
---

Port `$ARGUMENTS` into this project. Behaviour first, then readability. Work in this order
and do not skip steps.

## 1. Understand the old code (no writing yet)

Read every part of the old feature: routes/controllers, services, queries/repositories,
table definitions, DTOs/validation, mappers, background jobs, and its tests. Then write a
short list in the chat:

- every endpoint (method, path, permission, input, output, status codes);
- every business rule ("a sale may not take a customer past the credit limit");
- every side effect (stock moves, ledger rows, numbering, emails, events);
- error codes and messages;
- anything that looks like a bug. **Do not fix bugs silently**: list them and ask.

## 2. Pin the behaviour with tests first

Before the new code exists, write integration tests in `tests/integration/<module>/` that
describe the old behaviour (characterization tests): the happy path, each rule, each
error code, 403 without permission, 404 for another tenant. They will fail until the port
is done; that is the point.

## 3. Build the skeleton

`uv run python manage.py new-module <name>` (or `--minimal`), then wire it in:
`installed_modules` and `.importlinter`.

## 4. Move each piece to its place

| Old piece | Goes to |
|---|---|
| route + controller | `routes/` (HTTP only) |
| service | `services/` (one method per use case; commit once at the end) |
| repository / queries | `infrastructure/repository.py` |
| table definition (Drizzle, Prisma, Django model ...) | `domain/models.py` on `BaseEntity` |
| business rules inside services or controllers | `domain/rules.py` or model methods |
| DTO / zod / serializer | `contracts/schemas.py` (Pydantic; `uv run python manage.py gen-schemas <name>` to start) |
| mapper (row → DTO) | `Model.model_validate(row)`; delete the mapper |
| permission checks | `permissions/definitions.py` + `require_permission` |
| cron / queue job | `tasks.py` with `UnitOfWork` |
| calls into another feature | that module's `contracts` via `resolve(...)` |

Keep exactly: error codes, number formats, money in whole poisha, rounding, ordering of
lists, and status names. A migration for the new tables:
`uv run alembic revision --autogenerate -m "add <name>"`.

## 5. Make it readable

Follow `.claude/rules/readable-code.md`. Name every business rule from step 1 in a comment,
docstring or test name, so the list from step 1 can be found in the new code.

## 6. Check

1. Run the `check` skill until everything passes, including the tests from step 2.
2. Run the `readability-reviewer` and `architecture-reviewer` agents; fix what they find.
3. Report: what was ported, the rule list with where each rule now lives, the bugs you
   found (unfixed unless the user said so), and anything left to decide.
