# FastAPI Boilerplate

A modular, multi-tenant FastAPI starter for SaaS products that will grow: many
business modules, separate auth and payment services, background jobs, real-time
updates and an AI/ML layer.

**Python 3.12+ · FastAPI · SQLAlchemy 2 (async) · PostgreSQL + pgvector · Alembic · Redis · Celery · Socket.IO · uv · ruff · mypy · import-linter · pytest**

```text
.
├── core/                       # Any project needs these. Knows no business module.
│   ├── base/
│   │   ├── model.py            # Base, BaseEntity: id (UUIDv7), tenant_id, created/updated_at, extra (JSONB)
│   │   ├── repository.py       # BaseRepository[T]: get, list_page, add, delete
│   │   ├── service.py          # CrudService: create / get / list / update ready-made
│   │   └── helpers/            # Shared helpers of THIS project (change per project)
│   │       ├── money.py        #   Money in whole poisha, MoneyType column, Poisha schema type
│   │       └── ledger.py       #   LedgerEntry: append-only rows, balance(), reversal()
│   ├── documents/              # Shared base of business documents (orders, sales, purchases ...)
│   │   ├── models.py           #   DocumentMixin, DocumentLineMixin
│   │   ├── numbering.py        #   ORD-2026-00001 numbers, row-locked, per tenant
│   │   └── repository.py       #   with_lines, get_by_number, by_status
│   ├── security/               # Tokens come from a separate auth service
│   │   ├── jwt.py              #   verify with its public key (no call per request)
│   │   ├── dependencies.py     #   get_current_user, require_permission("Order", "cancel")
│   │   └── permission_cache.py #   role -> permission matrix in Redis, from the auth service
│   ├── tenancy/                # One database; tenant_id keeps tenants apart
│   │   ├── context.py          #   current tenant (contextvar), tenant_scope() for jobs
│   │   ├── middleware.py       #   reset per request, read the subdomain
│   │   └── filters.py          #   every SELECT gets WHERE tenant_id = current, automatically
│   ├── middleware/
│   │   ├── request_context.py  #   X-Request-ID, timing, JSON logs
│   │   ├── idempotency.py      #   Idempotency-Key: a repeated POST does the work once
│   │   └── rate_limit.py       #   per-client limit, counted in Redis
│   ├── realtime/               # One Socket.IO endpoint for all modules
│   │   ├── server.py           #   Redis manager so all workers can broadcast
│   │   ├── auth.py             #   same token as the API
│   │   └── channels.py         #   tenant-scoped rooms, forward(event -> channel)
│   ├── integrations/           # Outside services behind a Protocol
│   │   ├── mailer.py  sms.py  storage.py
│   ├── config.py               # pydantic-settings, from the environment / .env
│   ├── db.py                   # one engine per process, one session per request
│   ├── redis.py                # one Redis client
│   ├── celery_app.py           # Celery: "default" and "ai" queues, beat schedule
│   ├── event_bus.py            # in-process events, published after the DB commit
│   ├── modules.py              # loads INSTALLED_MODULES; provide()/resolve() contracts
│   ├── exceptions.py           # AppError -> JSON error, translated
│   ├── i18n.py                 # messages per language (en, bn) from each module
│   ├── pagination.py           # cursor (keyset) pages by default; offset for small lists
│   ├── logging_config.py  health.py  observability.py (Sentry)
│
├── modules/
│   ├── orders/                 # Reference module: copy its shape for new ones
│   │   ├── routes/orders.py    #   HTTP only: one service call per endpoint
│   │   ├── services/           #   use cases; start/end the transaction; record events
│   │   ├── domain/             #   models.py (tables + rules), rules.py, value_objects.py, exceptions.py
│   │   ├── infrastructure/     #   repository.py: the only place with queries
│   │   ├── contracts/          #   the module's public door
│   │   │   ├── schemas.py      #     Pydantic: OrderCreate, OrderPublic, OrderSummary ...
│   │   │   ├── api.py          #     OrdersAPI Protocol other modules may call
│   │   │   └── integration_events.py  # OrderPlacedV1 for other services (versioned)
│   │   ├── events/             #   OrderCreated ... and their handlers
│   │   ├── permissions/        #   definitions.py (resource + actions), record_filters.py (own rows only)
│   │   ├── localizations/      #   en.json, bn.json
│   │   ├── extensions.py       #   per-client hooks (PricingStrategy) without if tenant == ...
│   │   ├── realtime.py         #   which events reach the browser
│   │   ├── tasks.py            #   Celery tasks + beat schedule
│   │   └── module.py           #   router + setup(): wires all of the above
│   └── ai/                     # AI / ML layer
│       ├── llm/                #   one client interface (OpenAI-compatible), Langfuse tracing
│       ├── prompts/            #   versioned prompt files
│       ├── agents/             #   tool-calling loop; tools call other modules' contracts with the user's permissions
│       ├── rag/                #   chunking, pgvector store (tenant-filtered), retriever
│       ├── ml/                 #   forecasting (train / predict), model registry
│       ├── evals/              #   fixed questions to score prompts and models
│       ├── routes/  contracts/  tasks.py ("ai" queue)  module.py
│
├── templates/                  # Blueprints for `manage.py new-module`
│   ├── module_full/            #   the shape of orders/
│   └── module_minimal/         #   routes, schemas, service, repository, model
├── migrations/                 # Alembic (async); MoneyType written as BIGINT
├── tests/                      # unit/ (no DB) and integration/ (real PostgreSQL)
├── deploy/nginx/nginx.conf     # routing, TLS, rate limit, WebSocket upgrade, *.example.com
├── scripts/generate_client.sh  # OpenAPI -> TypeScript types for the frontend
├── .github/workflows/ci.yml    # ruff, mypy, import-linter, migrations up/down, pytest
├── .importlinter               # the architecture rules, checked in CI
├── .pre-commit-config.yaml     # same checks before each commit
├── main.py                     # FastAPI app (+ Socket.IO as asgi_app)
├── manage.py                   # new-module, gen-schemas
├── Dockerfile  docker-compose.yml  pyproject.toml  uv.lock  .env.example
```

## Quick start

With Docker (API, Celery worker and beat, PostgreSQL with pgvector, Redis, Nginx):

```bash
cp .env.example .env
docker compose up --build
# http://localhost/docs
```

Without Docker (needs PostgreSQL and Redis running):

```bash
uv sync --all-extras
cp .env.example .env               # set DATABASE_URL, REDIS_URL, AUTH_PUBLIC_KEY
uv run alembic upgrade head
uv run uvicorn main:asgi_app --reload
uv run celery -A core.celery_app worker -l info -Q default,ai   # another terminal
```

## Checks

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy .
uv run lint-imports
TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/app_test uv run pytest
uv run pre-commit install          # run them before every commit
```

CI runs the same checks on every push and pull request.

## The rules

These keep the code from tangling as modules are added. `lint-imports` checks the first three.

1. **`core` knows no module.** It can be copied into another project as it is.
2. **Modules talk only through `contracts/`.** Another module imports the Protocol
   (`OrdersAPI`) and gets the implementation with `core.modules.resolve(OrdersAPI)`.
3. **Layers inside a module:** `routes → services → infrastructure → domain`, never upward.
4. **Only repositories query.** Routes do HTTP only; services hold the use cases.
5. **Every table of a tenant inherits `BaseEntity`.** The tenant filter is added to
   every query automatically; nobody writes `WHERE tenant_id = ...` by hand.
6. **Money is whole poisha** (`Money`, `MoneyType`), never a float.
7. **Balances are summed, not typed.** Stock and dues come from append-only `LedgerEntry`
   rows; a mistake is fixed with a reversal row.
8. **Events are published after the commit** (`event_bus.record` + `commit_and_publish`),
   so a rolled-back change never notifies anyone.
9. **Permissions are checked on the server.** Roles and the permission matrix live in the
   auth service (and its admin screen); this service checks them from a cache, and checks
   row-level rules (`record_filters.py`) itself, because only it has the rows.

## Auth

A separate auth service signs tokens with its private key. This service verifies them with
the public key (`AUTH_PUBLIC_KEY`), so there is no network call per request. A token carries
`sub` (user id), `tid` (tenant id), `roles`, `exp`, and optionally `tenant_slug`.

Each module declares its resources and actions (`permissions/definitions.py`). The auth
service lists them in its admin screen, and admins tick which role may do what. The matrix
is read from `GET {AUTH_SERVICE_URL}/internal/permissions/matrix?tenant=...` and cached in
Redis.

## A new module

```bash
uv run python manage.py new-module invoices          # or --minimal
# then: add "invoices" to INSTALLED_MODULES and to .importlinter
uv run alembic revision --autogenerate -m "add invoices"
uv run alembic upgrade head
```

Generate Pydantic schemas from a module's SQLAlchemy models (a starting point to edit):

```bash
uv run python manage.py gen-schemas invoices          # print
uv run python manage.py gen-schemas invoices --write  # write contracts/schemas.py
```

## AI layer

- **LLM client:** any OpenAI-compatible API (OpenAI, Azure, Groq, vLLM, Ollama ...).
  Set `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.
- **Agents:** a tool-calling loop. Tools reach other modules only through their contracts,
  and only the tools the user is allowed to use are offered to the model.
- **RAG:** chunks and embeddings in PostgreSQL (pgvector), filtered by tenant.
- **ML:** a small demand-forecasting model and a versioned model registry on file storage.
- **Evals:** fixed questions to score a prompt or model before it goes live.
- **Tracing:** Langfuse, when `LANGFUSE_*` keys are set (`uv sync --extra ai`).
- Heavy work (embeddings, training) runs on the Celery `ai` queue.

## Frontend types

```bash
./scripts/generate_client.sh ../web/src/api/schema.d.ts
```

## Decisions

| Choice | Why |
|---|---|
| UUIDv7 ids | Unique everywhere (offline POS can create ids), ordered by time (compact index, easy cursors), not guessable |
| One database, `tenant_id` | Simplest and cheapest; a large client can move to its own database later |
| Cursor pagination | Same speed on page 1 and page 10,000 |
| Idempotency keys | Retries, double clicks and offline sync do the work once |
| In-process event bus | Enough inside one service; swap `publish` for a broker (RabbitMQ + outbox) when events cross services |
| Sentry now, OpenTelemetry later | Errors first; traces across services when there are several |
