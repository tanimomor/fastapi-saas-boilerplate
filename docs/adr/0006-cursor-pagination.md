# 0006: Cursor pagination by default

- **Status:** accepted
- **Date:** 2026-01-01

## Context

`OFFSET 100000` makes the database read and throw away 100,000 rows; pages also shift when
rows are added while someone is paging.

## Decision

Lists use keyset (cursor) pagination: newest first by `id` (UUIDv7, see 0003), and the next
page is everything older than the last id seen. The cursor is that id, base64url-encoded.
`paginate_offset` is kept for small admin lists that need page numbers and totals.

## Consequences

- The same cost on every page; no skipped or repeated rows while new ones arrive.
- No "jump to page 7" or total count on cursor lists.
