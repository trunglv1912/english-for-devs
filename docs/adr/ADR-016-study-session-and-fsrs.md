---
id: ADR-016
title: Study session state on the server and FSRS scheduling in the API
type: adr
status: Accepted
date: 2026-11-28
deciders: [CY]
supersedes: ADR-005 (draft)
related: [ADR-008, ADR-009, ADR-015, F-01, F-04, AC-01.8, AC-04.3, AC-04.5, NFR-01, NFR-06, SPEC-003]
updated: 2026-11-28
---

# ADR-016 Study session state on the server and FSRS scheduling in the API

## Context

- P1 builds the evening session (F-01) and spaced review (F-04). AC-04.3 names FSRS with the ratings Again,
  Hard, Good, Easy. AC-01.8 lets a session resume until 04:00 local. Scenario X6 says "sessions are server
  state"; T7 needs the server to know whether a session was started before it sends a reminder.
- The parked draft ADR-005 chose `ts-fsrs` inside a Next.js server. ADR-008 replaced that stack with a
  static web export and a FastAPI app, so the draft cannot be accepted as written.
- Limits that matter: one database connection per Lambda (ADR-009), p95 < 300 ms (NFR-01), free tiers
  (NFR-06), one developer.

## Decisions

### D1. Scheduler: FSRS through the `fsrs` package, in the API

| Option | Complexity | Cost | Familiarity | Verdict |
| --- | --- | --- | --- | --- |
| (a) `fsrs` (py-fsrs 6.x, MIT, depends only on `typing-extensions`) in `phrases.scheduler` | Low: a pure function `review(card, rating, now)` | None | The algorithm the PRD names; same family as Anki | **Chosen** |
| (b) `ts-fsrs` in the browser, the API stores what the client computed | Medium: the client becomes the authority over due dates | None | Same algorithm | Rejected: two devices can disagree; the reminder and caps need server truth |
| (c) Own SM-2 or Leitner boxes | Low to write, high to tune | None | Simple | Rejected: AC-04.3 names FSRS; own scheduling maths is a liability |

Settings: default parameters, `desired_retention = 0.9`, `learning_steps = ()`, `relearning_steps = ()`,
`enable_fuzzing = False`, `maximum_interval = 365`. Without learning steps every interval is whole days, so
the interval shown on each rating button is exactly what the rating schedules, and "Again" is handled by the
session (the card returns once in the same warm-up) instead of minute-level due times a nightly habit would
never meet. Tried with `fsrs` 6.3.3 on Python 3.13: a new card is scheduled 1, 1, 2 and 8 days ahead for
Again, Hard, Good and Easy. The library works in UTC only; so does the API.

Card state is stored as columns (`due_at`, `state`, `step`, `stability`, `difficulty`, `last_review_at`), not
as the library's JSON, because the nightly queue orders and caps by `due_at` and `stability`. The review log
keeps what the optimiser needs (`card_id`, `rating`, `reviewed_at`).

### D2. A study session is a server row; its plan is a snapshot

| Option | Pros | Cons |
| --- | --- | --- |
| (a) `study_sessions` row with `steps` JSONB, written at start, updated under a row lock | Resume on any device; one read for Today; reminder and habit counts are queries; retries are idempotent | A write per step and per rating |
| (b) Session state in browser storage | No writes | Lost on another device (T1), invisible to the reminder (T7), easy to fake |
| (c) No session row: derive "a session" from reviews and attempts by time | No new table | "Finished", "step 2 of 3" and resume have no home; rules drift per feature |

Chosen: (a). At most one active session per learner (partial unique index). The plan is fixed when the
session starts: each step holds what it will ask (for the warm-up, the card ids), so progress such as
"2 / 6" does not move under the learner. Step order is fixed (warm-up, tense, then messages or journal;
deep-dive F-01 Decision 1); a module that has nothing to do tonight contributes no step (AC-01.3). The
`study` module plans and tracks; `phrases`, `tenses` and `practice` own their content and are called only
through their `service` (import direction `study → phrases | tenses | practice → content`).

Steps are JSONB rather than a child table: they are read and written with the session, there are at most
four, and no query filters on a step.

### D3. The study day

`study_day = (now at settings.timezone − 4 hours).date()`. It is computed on the server from the injected
clock and stored on the session at creation, so a zone change or a late night never moves a finished
session to another day. Streak, weekly count, the daily new-card cap and "resume until 04:00" all use it.

## Consequences

- **Good:** one source of truth for due dates and sessions; the reminder (SPEC-007), progress (P2) and the
  teacher report (P3) read the same rows; scheduling is unit-testable without a browser.
- **Bad:** every rating is a request (about three statements); offline review is not possible until a
  service worker exists (ADR-015 D5 defers it to P2).
- **Follow-ups:** SPEC-003; parameter optimisation needs `fsrs[optimizer]` (torch) and must run offline,
  never in Lambda.

## Revisit when

A learner passes about 1,000 reviews (optimise parameters); reviews must work offline; a second content
pack can be loaded (card identity needs the pack); steps need their own queries.

## Sources

- https://pypi.org/project/fsrs/ (version 6.3.3, MIT, Python ≥ 3.10; scheduler arguments, UTC only, empty
  `learning_steps` allowed; read 2026-11-28)
- https://open-spaced-repetition.github.io/py-fsrs/fsrs.html
- https://www.postgresql.org/docs/17/indexes-partial.html (unique partial index)

## Change log

| Date | Change |
| --- | --- |
| 2026-11-28 | Draft with SPEC-003 |
