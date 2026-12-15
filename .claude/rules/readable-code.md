---
paths:
  - "**/*.py"
---

# Write code a new teammate understands on first read

The reader is a developer who joined this week. Optimise for their reading time, not for
fewer lines.

## Names

- A name says what the thing is or does: `order_total()`, not `calc()`; `unpaid_orders`,
  not `data2`. No one-letter names except `i` in a short loop.
- Use the business's words, the ones the shop owner would use (`invoice`, `due`, `stock`),
  the same word everywhere for the same idea.
- Booleans read as yes/no questions: `is_paid`, `has_lines`, `can_cancel`.

## Functions

- One job per function. If you need "and" to describe it, split it.
- About 40 lines at most; no more than 3 levels of indentation. Return early instead of
  nesting `if`s.
- No bare `True`/`False` arguments at call sites: make such parameters keyword-only
  (`*, enabled: bool`).
- Plain code over clever code: no long one-liners, no metaprogramming, no abstraction
  "for later". Three similar lines are better than a helper only one place uses.

## Comments and docstrings

- Every public class and function gets a one- or two-line docstring: what it does and,
  if not obvious, why it exists.
- Comments explain *why* (a business rule, a trade-off, a gotcha), never restate *what*
  the next line does.
- Business rules get a comment naming the rule in plain words:
  `# A delivered order cannot be cancelled: the goods have left the shop.`
- No commented-out code; git keeps history.

## Files and structure

- One topic per file; split a file that grows past ~300 lines.
- Follow the module shape (`routes → services → infrastructure → domain`); don't invent
  new layers or folders without an ADR.
- Types on everything; `Any` only at true edges (JSON from outside), and narrow it quickly.

## Tests are documentation

- Test names state the behaviour: `test_delivered_order_cannot_be_cancelled`.
- Arrange, act, assert, in that order, with blank lines between; one behaviour per test.

## When in doubt

Read the code you wrote as if you had never seen it. If you had to pause to understand a
line, rewrite that line.
