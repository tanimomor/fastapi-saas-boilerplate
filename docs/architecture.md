# Architecture

A modular monolith: one FastAPI app made of modules that talk to each other only through
their contracts. Why: [ADR 0001](adr/0001-modular-monolith.md).

## A request, end to end

```text
Nginx ─► RequestContext (request id, log) ─► CORS ─► Tenant (subdomain) ─► RateLimit ─► Idempotency
      ─► route ─► Depends: get_db (session), require_permission / require_feature (token → user)
      ─► service ─► repository ─► PostgreSQL   (every SELECT filtered by tenant_id)
      ─► commit ─► publish events ─► handlers (Celery jobs, Socket.IO, other modules)
```

## Folders

| Folder | Holds | May import |
|---|---|---|
| `core/` | what any project needs: db, security, tenancy, events, base classes | nothing in `modules/` |
| `modules/<name>/` | one business area | `core`, and other modules' `contracts` only |
| `templates/` | blueprints for `manage.py new-module` | (not imported) |

## Inside a module

| Part | Job |
|---|---|
| `routes/` | HTTP only: read the request, call one service method, return its result |
| `services/` | use cases; one method per action; ends the transaction |
| `infrastructure/repository.py` | the only place with queries |
| `domain/` | tables with their rules (`models.py`), pure rules (`rules.py`), statuses, errors |
| `contracts/` | the public door: Pydantic schemas, a Protocol, versioned integration events |
| `events/` | what happened, and the handlers that react |
| `permissions/` | resource + actions; row-level filters |
| `localizations/` | messages in en / bn |
| `extensions.py` | per-client hooks (a Protocol + a default + a per-tenant registry) |
| `realtime.py`, `tasks.py` | events to the browser; Celery jobs |
| `module.py` | `router` and `setup()`, which wires all of the above at start |

Layers only call downward: `routes → services → infrastructure → domain` (checked by
`lint-imports`).

## Modules talking to each other

- **Ask now, need the answer:** the other module's Protocol.
  `orders = resolve(OrdersAPI)(session, user)`; the provider registered it in `setup()`.
- **Tell what happened:** an event. `event_bus.record(session, OrderCreated(...))` in the
  service; `commit_and_publish(session)` publishes it only after the commit succeeds.
- **To another service later:** integration events in `contracts/integration_events.py`,
  sent through a broker (RabbitMQ) with an outbox table.

## Unit of work

One request = one session = one transaction. Every repository in the request, and every
module called through a contract, uses the same session, so their changes are saved together
or not at all (SQLAlchemy's `Session` is the unit of work).

Only the outermost use case commits. A method that other modules call through a contract
must not commit; otherwise part of the work would be saved before the rest could fail.

Outside a request (Celery tasks, scripts) use `core.unit_of_work.UnitOfWork`:

```python
async with UnitOfWork(tenant_id) as uow:  # no tenant_id: sees every tenant
    order = await uow.session.get(Order, order_id)
    order.cancel()
    uow.record(OrderCancelled(order.tenant_id, order.id))
# committed and published here; on an exception: rolled back, nothing published
```

## Tenancy

One database; `tenant_id` on every tenant table; the filter is automatic
([ADR 0002](adr/0002-shared-database-multitenancy.md)). The tenant is set from the token in
`get_current_user`; jobs use `tenant_scope(tenant_id)`.

## Security

Tokens are verified locally with the auth component's public key; permissions come from a
cached role → permission matrix; row-level rules are checked here
([ADR 0005](adr/0005-auth-tokens-verified-locally.md)).

## Feature flags

`core/features`: modules register features with the plans that include them
(`register_feature("ai_assistant", ..., {"pro", "enterprise"})`). A tenant may have its own
override (a trial, an extra it paid for), stored in `feature_overrides` and cached in Redis.
Routes use `require_feature("ai_assistant")`; the plan comes from the token's `plan` claim.

## Outside services

`core/resilience.py`: `retry` (backoff + jitter), `with_timeout`, `CircuitBreaker`. Used by the
auth matrix fetch, the SMS gateway and the LLM client. `core/integrations` keeps each outside
service behind a Protocol (mailer, SMS, file storage).

## Background work and real time

- Celery with Redis as broker; queues `default` and `ai`; Beat for schedules. Tasks take ids,
  not objects, and must be safe to run twice.
- One Socket.IO endpoint; rooms are prefixed with the tenant id; modules choose which events
  reach the browser (`forward(...)`).

## Data rules

- Ids: UUIDv7 ([ADR 0003](adr/0003-uuidv7-ids.md)).
- Money: whole poisha; balances from append-only ledgers ([ADR 0004](adr/0004-money-in-poisha-and-ledgers.md)).
- Lists: cursor pagination ([ADR 0006](adr/0006-cursor-pagination.md)).
- Document numbers: per tenant and year, row-locked (`core/documents/numbering.py`).
