# 0004: Money in whole poisha; balances from append-only ledgers

- **Status:** accepted
- **Date:** 2026-01-01

## Context

Floats cannot hold money exactly (`0.1 + 0.2 != 0.3`). Stock and what a customer owes are
often kept as one number that code updates, which loses history and breaks when two updates
happen at once.

## Decision

- Amounts are whole poisha (1 taka = 100 poisha): `Money` in code, `MoneyType` (BIGINT) in
  the database, `Poisha` (int) in API schemas. Floats are refused.
- Stock, dues and account balances are the sum of `LedgerEntry` rows. Rows are only added;
  changing or deleting one raises `AppendOnlyError`. A mistake is fixed by `reversal()`,
  a new row with the opposite amount.

## Consequences

- No rounding drift; `split()` always adds up to the whole.
- Every balance can be explained line by line, and concurrent writes cannot lose an update.
- Balances are computed; when tables grow, add periodic snapshots ("total up to date X").

## Alternatives considered

- **Decimal columns:** exact, but slower and easy to mix with floats in code.
- **A stored balance column:** simple, but no history and race conditions.
