# 0003: UUIDv7 primary keys

- **Status:** accepted
- **Date:** 2026-01-01

## Context

Integer ids are compact but guessable (`/orders/105`), and a point-of-sale working offline
cannot ask the server for the next one. Random UUIDs (v4) fix that but scatter inserts across
the index.

## Decision

All ids are UUIDv7 (`core.base.model.new_id`): unique everywhere and ordered by creation time.

## Consequences

- Clients can create ids offline; sync cannot collide.
- Ids reveal nothing about how many rows exist.
- Inserts stay at the end of the index, close to integer performance.
- "Newest first" is `ORDER BY id DESC`, which makes cursor pagination simple (see 0006).
- 16 bytes per id instead of 8.

## Alternatives considered

- **BIGINT identity:** guessable, no offline creation.
- **UUIDv4:** random index writes, no time order.
