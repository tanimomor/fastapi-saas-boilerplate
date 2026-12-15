# 0001: A modular monolith, organised by module

- **Status:** accepted
- **Date:** 2026-01-01

## Context

The product will have many business areas (orders, sales, stock, billing, AI ...), built by
a small team, and is not launched yet. Separate services from day one would mean several
deployments, databases and pipelines, a message broker, and failures between services to
handle everywhere.

## Decision

One deployable app, split into modules under `modules/`. Each module keeps its own layers
(`routes → services → infrastructure → domain`) and exposes only `contracts/`
(schemas, a Protocol, integration events). Other modules use it through
`core.modules.resolve(Protocol)` and through events. `import-linter` enforces this in CI.

Auth and payments may start as modules too. A module is split into its own service only
when there is a real reason: several products sharing one login, independent scaling,
or a separate team.

## Consequences

- One deploy, one database, transactions across modules are simple.
- A module can later become a service: put an HTTP client behind the same Protocol, and
  send its events through a broker instead of the in-process bus.
- Discipline is needed: the import rules must stay green.

## Alternatives considered

- **Layer-first folders** (one `domain/`, one `application/` for the whole app): fine for a
  single small service, but with dozens of modules one feature's code is spread over four
  folders and nothing stops modules from reaching into each other.
- **Microservices now:** the costs come at once, the benefits only at a scale we do not have.
