# Contributing

Thanks for helping. Issues and pull requests are welcome.

## Set up

```bash
uv sync --all-extras
uv run pre-commit install
cp .env.example .env
docker compose up -d db redis
```

Tests need a PostgreSQL database: set `TEST_DATABASE_URL`
(default `postgresql+asyncpg://postgres:postgres@localhost:5432/app_test`).

## Before you open a pull request

All of these must pass (CI runs the same):

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy .
uv run lint-imports
uv run pytest
```

- Keep to [the rules in the README](README.md#the-rules) and [docs/architecture.md](docs/architecture.md).
  `lint-imports` checks the import rules for you.
- Add or change tests with every change in behaviour.
- A change to the database needs a migration: `uv run alembic revision --autogenerate -m "..."`.
- A new architectural decision gets a short ADR in `docs/adr/` (copy `0000-template.md`).

## Commits and pull requests

- One change per pull request; explain why, not only what.
- Commit subject in the imperative, up to 72 characters: `Add invoice archiving`.

By contributing you agree that your work is released under the [MIT License](LICENSE).
