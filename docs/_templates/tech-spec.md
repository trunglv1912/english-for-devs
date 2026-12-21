---
id: SPEC-0xx
title: <Feature or module> — tech spec
type: spec
status: Planned             # Planned | In progress | In review | Signed off | Done
owner: <name>
reviewers: [<Tech Lead>, <Product Owner>]
related: [F-xx, US-xx, AC-xx.y, S-xx, NFR-xx, ADR-0xx]
updated: YYYY-MM-DD
---

# SPEC-0xx <Feature or module> — tech spec

> A build plan, written before code. Scope comes from the PRD and the Feature registry row; this spec says *how*, never *what*. If the spec needs a scope change, raise a change request (`docs/changes/`) first.

## Summary

<Two or three sentences: what gets built, for which user stories, and the main technical approach.>

## Scope

| In scope | Out of scope |
| --- | --- |
| US-xx: AC-xx.1, AC-xx.2 | <deferred item and why> |

**Source of truth:** Feature registry row F-xx · PRD US-xx · Scenarios <section> · Canvas S-xx.

## Requirements traceability

| AC / scenario | How this spec satisfies it | Test (see test plan) |
| --- | --- | --- |
| AC-xx.1 | | |
| Edge case <A1> (P0) | | |

## Design

### Modules touched

> Domain modules from `docs/architecture/architecture-overview.md`. Modules talk only through service functions (ADR-001).

| Module | Change |
| --- | --- |
| `<module>` | |

### Data model

> New or changed tables, columns, indexes, status values. Migrations are never edited after merge.

| Table | Change | Migration notes |
| --- | --- | --- |
| | | |

### API

> Summarise here; full contract in `docs/api/<module>.md` (use `api.md`).

| Method | Path | Purpose |
| --- | --- | --- |
| | | |

### AI and prompts (if any)

- Prompt file and version: `prompts/<name>.md` v<x>
- Model and reason:
- Masking: runs before the call (NFR-05); rule-set version stored
- Cost per call and budget impact (NFR-06):
- Evals added or changed:

### UI

- Screens S-xx and states (default, empty, loading, error, success) from the canvas
- Copy keys `<prefix>.*` from UX writing; no hard-coded strings or product name

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | |
| NFR-04 accessibility | |
| NFR-05 privacy | |
| NFR-06 cost | |
| NFR-08 security | |

## Alternatives considered

> Short. A choice with lasting effect becomes an ADR.

## Rollout

- Feature flag / migration order / backfill:
- Rollback:
- Monitoring and alerts (link runbook):

## Risks and open questions

| # | Question | Owner | Due |
| --- | --- | --- | --- |
| Q1 | | | |

## Change log

| Date | Change |
| --- | --- |
| YYYY-MM-DD | Draft |
