---
name: adr
description: Write an Architecture Decision Record in docs/adr/ for a design decision (choosing a library, changing a rule, splitting a module into a service). Use when a change reverses or adds an architectural decision.
argument-hint: "<decision in a few words>"
disable-model-invocation: true
---

Write an ADR for: $ARGUMENTS

1. Find the next number in `docs/adr/` and copy `docs/adr/0000-template.md` to
   `docs/adr/NNNN-<short-slug>.md`.
2. Fill in Context (the problem now), Decision (what we chose), Consequences (good and bad),
   Alternatives considered (and why not). Keep it to about one page, plain words.
3. If it replaces an earlier ADR, set that one's status to `replaced by NNNN`.
4. Update `docs/architecture.md`, the README "Decisions" table, and `CLAUDE.md` if a rule changed.
