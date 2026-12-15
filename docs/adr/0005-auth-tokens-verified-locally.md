# 0005: Tokens verified locally; permissions from a cached matrix

- **Status:** accepted
- **Date:** 2026-01-01

## Context

Sign-in, roles and the permission screen live in an auth component (a module now, possibly a
separate service later). Asking it on every request would add latency and make it a single
point of failure.

## Decision

- The auth component signs tokens (RS256). This app verifies them with its public key
  (`core/security/jwt.py`), with a fixed list of algorithms. Claims: `sub`, `tid`, `roles`,
  `plan`, `exp`, optional `tenant_slug`.
- Each module declares its resources and actions (`permissions/definitions.py`); the auth
  component lists them in its admin screen, where roles get permissions.
- This app reads the role → permission matrix once per tenant, keeps it in Redis, and drops
  it when the permissions change. Routes use `require_permission("Order", "cancel")`.
- Row-level rules ("only your own orders") are checked here, in `record_filters.py`,
  because only this app has the rows.
- Calls to the auth component use retry and a circuit breaker (`core/resilience.py`).

## Consequences

- No network call per request; the API keeps working briefly if the auth component is down.
- Access tokens must be short-lived (5–15 minutes), since a signed token cannot be recalled
  before it expires; use refresh tokens and, if needed, a deny list in Redis.

## Alternatives considered

- **Ask the auth service on every request (gateway "forward auth"):** simplest for the app,
  but slower and a single point of failure.
