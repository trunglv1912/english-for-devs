---
name: adr-authoring
description: Author or update Architecture Decision Records in docs/adr/. Use when asked to record an architecture decision, write a new ADR, turn a spec or discussion into an ADR, or supersede an existing ADR.
---

# ADR authoring

An ADR records a **decision** and its why, fixed at the moment of choice. It is not a build plan (that is
a spec in `docs/specs/`) and not a description of the current system (that is `docs/architecture/`).

## New ADR

1. **ID**: the "Next free ID" in `docs/adr/README.md`. IDs are never reused or renumbered.
2. **File**: `docs/adr/ADR-0xx-<short-slug>.md`, from `docs/_templates/adr.md`. Read two accepted ADRs
   first and match their style (ADR-009 for one decision, ADR-015 for several sub-decisions).
3. **Front matter**: `status` is `Proposed` until the owner confirms, then `Accepted`; `date` is the day
   the decision was made; `supersedes` is `—` unless it replaces an ADR; `related` lists the IDs it affects.
4. **Index**: add the row to `docs/adr/README.md` and bump "Next free ID".

## Content rules

- **Context**: facts and constraints that force a decision (budget, limits, AC and NFR IDs). No opinions,
  no solution.
- **Options**: at least two real ones in one table with the same criteria. Check vendor limits, prices and
  defaults in official docs and list the URLs under Sources; never from memory.
- **Decision**: a completed choice, not a recommendation. Several forks get numbered sub-decisions
  (D1, D2…), each with its own options table.
- **Consequences**: real costs and risks under **Bad**. A decision with no downside is not written yet.
- **Revisit when**: the trigger that reopens it.
- Tables, endpoints, file lists and task status go in the spec; the ADR links to it. Keep the ADR short.

## Superseding

An accepted ADR is never edited to change its decision.

1. Write the new ADR with `supersedes: ADR-0xx`.
2. In the old ADR change only `status: Superseded by ADR-0yy` and add a change-log line.
3. Update both rows in `docs/adr/README.md`.
4. Update `docs/architecture/tech-stack.md` and any doc that cites the old decision.

Typos and broken links may be fixed in place; a changed decision always gets a new ADR.

## From a spec or discussion

Move only the decision into the ADR: context, the choice, sub-decisions, trade-offs, rejected options.
Leave the how and when in the spec, and link each to the other through `related`.
