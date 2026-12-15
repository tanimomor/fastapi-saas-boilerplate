---
paths:
  - "tests/**/*.py"
---

# Tests

- `tests/unit/`: no database, no network (domain rules, helpers, resilience).
- `tests/integration/`: real PostgreSQL (`TEST_DATABASE_URL`), fake Redis, Celery eager.
  Use the `client` fixture and `auth(roles=[...], tenant=..., user=..., plan=...)` for headers.
  Roles and their permissions are in `MATRIX` in `tests/conftest.py`.
- For every new kind of data, test that another tenant gets 404 for it, and that a role
  without the permission gets 403.
- `tests/e2e/` runs against a live stack and is skipped without `E2E_BASE_URL`.
- Test behaviour through the API where possible; test pure rules directly.
- Names say what should happen: `test_delivered_order_cannot_be_cancelled`.
