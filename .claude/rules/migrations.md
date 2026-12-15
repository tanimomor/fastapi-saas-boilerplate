---
paths:
  - "migrations/**"
  - "**/domain/models.py"
---

# Database changes

- Every model change needs a migration:
  `uv run alembic revision --autogenerate -m "<what changed>"`. Read the generated file:
  remove changes that are not yours, and check renames (autogenerate sees a drop + add).
- Never edit a migration that may already have run anywhere; add a new one.
- Name files like the others: `YYYYMMDD_<rev>_<slug>.py` (alembic.ini does this).
- `MoneyType` is written as `sa.BigInteger()`; vector columns need the `vector` extension (0001).
- Unique constraints and indexes on tenant tables start with `tenant_id`.
- Write `downgrade()` too; CI runs upgrade then downgrade.
