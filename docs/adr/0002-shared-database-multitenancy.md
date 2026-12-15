# 0002: One database, tenants separated by tenant_id

- **Status:** accepted
- **Date:** 2026-01-01

## Context

Every client (tenant) must only ever see its own data. Options: one shared database with a
`tenant_id` column, a schema per tenant, or a database per tenant.

## Decision

One shared database. Every tenant-owned table inherits `BaseEntity`, which has `tenant_id`.
`core/tenancy/filters.py` adds `WHERE tenant_id = <current tenant>` to every ORM SELECT and
fills `tenant_id` on new rows. The current tenant comes from the signed token.

## Consequences

- Cheapest to run and simplest to migrate (one set of migrations).
- A forgotten filter would leak data, so the filter is automatic, and tests check that one
  tenant cannot read another's rows.
- Unique keys and indexes start with `tenant_id` (`(tenant_id, number)`).
- Raw SQL and bulk statements bypass the ORM filter: add the tenant condition by hand there.
- A very large or regulated client can later be moved to its own database.

## Alternatives considered

- **Schema or database per tenant:** stronger isolation, but migrations, connections and
  reporting multiply with every tenant.
