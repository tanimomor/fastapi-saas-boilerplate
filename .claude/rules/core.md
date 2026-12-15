---
paths:
  - "core/**/*.py"
---

# Working in core/

- `core/` must work in any project: never import from `modules`, never use business words
  (order, invoice, stock ...). Project-specific shared code goes in `core/base/helpers/`.
- A change here affects every module: keep public names stable, and add or update tests
  in `tests/unit/core` or `tests/integration/core`.
- New table in core: inherit `BaseEntity`, and import its module in `migrations/env.py`
  (the loop that loads core's own tables) so Alembic sees it.
- Outside services: a Protocol + implementations in `core/integrations/`, wrapped with
  `core/resilience` (retry, timeout, circuit breaker).
