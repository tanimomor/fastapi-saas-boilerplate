---
paths:
  - "modules/**/*.py"
---

# Working in a module

- Keep the module's shape (see `modules/orders/`): `routes/`, `services/`, `domain/`,
  `infrastructure/`, `contracts/`, `events/`, `permissions/`, `localizations/`, `module.py`.
- `routes/`: parse input, call ONE service method, return its result. No queries, no rules.
  Every endpoint has `require_permission(...)`; plan-gated ones also `require_feature(...)`.
- `services/`: one method per use case. Load through the repository, call domain methods,
  `record(...)` events, then `commit_and_publish(session)` once at the end.
- `domain/models.py`: tables inherit `BaseEntity` (and `DocumentMixin`/`LedgerEntry` where they fit).
  Business rules are methods here or pure functions in `rules.py`, with no FastAPI or DB imports.
- `contracts/`: the only thing other modules import. Schemas are Pydantic (`<Entity>Create`,
  `<Entity>Update`, `<Entity>Public`); amounts are `Poisha`. A Protocol in `api.py`, provided
  in `module.py` with `provide(...)`. Contract methods never commit.
- Need another module? Import its `contracts`, call `resolve(TheirAPI)(session, user)`, pass
  the same session (one unit of work). To react to it, subscribe to its events.
- New error: subclass `NotFoundError`/`ConflictError`/... with `default_code = "<module>.<what>"`
  and add the text to `localizations/en.json` and `bn.json`.
- New permission action: add it in `permissions/definitions.py`.
- New module: add it to `INSTALLED_MODULES` and to the independence contract in `.importlinter`.
