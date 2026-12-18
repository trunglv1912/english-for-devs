---
title: System design (as built)
type: architecture
status: In progress
owner: Tech Lead
related: [SPEC-001, SPEC-002, SPEC-003, SPEC-004, SPEC-005, SPEC-006, ADR-008, ADR-009, ADR-012, ADR-015, ADR-016]
updated: 2026-11-29
---

# System design (as built)

How the built parts work. Updated with every merged spec. The parked Phase 2 draft
([system-design.md](system-design.md)) is reference only. Tables: [database-design.md](database-design.md).
Rules: [business-rules.md](business-rules.md). Full API contract: `apps/api/openapi.json`.

## Requirements that shape the design

| Kind | Requirement |
| --- | --- |
| Functional (P0) | Sign up and sign in by email link, onboarding, settings, seed content (US-10, SPEC-002) |
| Functional (P1) | Evening session with resume, spaced review of words (US-01, US-04, SPEC-003); tense path, unit steps, guided practice graded without AI, unlock, the session's tense step (US-05, SPEC-004); practice sets by level, "Missed in practice" and the session's practice step (US-11, SPEC-005); Learn › Phrases: the library, Review outside the session and the leech pause (US-04, SPEC-006) |
| Load | One learner now, a few hundred at most; reads dominate |
| Latency | Non-AI pages p95 < 300 ms (NFR-01) |
| Cost | Free tiers; ≤ USD 5 a month (NFR-06) |
| Team | One developer plus agents: boring tech, disjoint lanes, checks over conventions |

## Request path

```mermaid
sequenceDiagram
  participant B as Browser (static app)
  participant A as API
  participant D as Postgres
  participant M as Mail
  B->>A: POST /api/auth/link {email}
  A->>D: attempt + token hash + outbox row (one transaction)
  A-->>B: 202 (same for every email)
  A->>M: drain outbox after commit
  B->>A: POST /api/auth/confirm/preview {token}
  A-->>B: email (nothing consumed)
  B->>A: POST /api/auth/confirm {token}
  A->>D: consume token atomically, upsert user, new session
  A-->>B: Set-Cookie + next step
  B->>A: GET /api/me (cookie)
  A->>D: session by hash → user, settings
```

The evening session (SPEC-003, ADR-016):

```mermaid
sequenceDiagram
  participant B as Browser (static app)
  participant A as API
  participant D as Postgres
  B->>A: GET /api/study/today
  A->>D: settings, sessions of today, counted days, due cards, new words (read only)
  B->>A: POST /api/study/sessions {restart}
  A->>D: expire stale, build the queue (new cards), insert the session with its steps
  B->>A: GET /api/study/sessions/{id}/warm-up
  A->>D: remaining cards and reviews of the session
  B->>A: POST /api/study/sessions/{id}/warm-up/reviews {id, card_id, rating}
  A->>D: lock session, insert review once, lock card, FSRS, update card
  B->>A: POST /api/study/sessions/{id}/steps/1/complete
  A->>D: step done; last step finishes the session
```

The tense path and guided practice (SPEC-004). The session's second step is tonight's unit step; its
completion asks `tenses` whether that unit step is done (for practice: a run finished tonight).

```mermaid
sequenceDiagram
  participant B as Browser (static app)
  participant A as API
  participant D as Postgres
  B->>A: GET /api/tenses/path · GET /api/tenses/units/{id}
  A->>D: tense units, unit_progress, finished runs grouped by unit; items and the active run
  B->>A: POST /api/tenses/units/{id}/steps/{1|2|4}/complete
  A->>D: steps in order; upsert unit_progress
  B->>A: POST /api/tenses/units/{id}/practice
  A->>D: advisory lock (space 4), active run or a new one with the item ids
  B->>A: POST /api/practice/runs/{run}/answers {id, item_id, answer}
  A->>D: lock run, replay by id or grade by rule, insert attempt, last item → passed | failed
  B->>A: POST /api/practice/runs/{run}/answers/{id}/self-check {right}
  A->>D: rewrite only: outcome right | wrong, graded_by self
```

Practice sets (SPEC-005). A set is a `practice_runs` row of kind `set` answered through the same run
routes; the API derives `attempt_no` from the queue, so a wrong first try comes back once after the last
new question. The session's third step stores the id of the run it started.

```mermaid
sequenceDiagram
  participant B as Browser (static app)
  participant A as API
  participant D as Postgres
  B->>A: GET /api/practice/sets
  A->>D: practice index, latest first tries (60 days), active set runs and their attempts
  B->>A: POST /api/practice/sets/{set_id}/runs
  A->>D: advisory lock (space 4), active run or a new one with the picked item ids
  B->>A: POST /api/study/sessions/{id}/practice
  A->>D: lock session, start or resume the set run, store its id in the step
  B->>A: POST /api/practice/runs/{run}/answers {id, item_id, answer}
  A->>D: lock run, attempt_no from the queue, insert, empty queue → done
```

Phrases outside the session (SPEC-006). `phrases.router` reads the learner zone through
`account.service.settings_of` and the 4 am day from `app/core/studyday.py`, so "due tonight" is the same
for Phrases and Today. The queue is stateless: every response carries the next batch of 10 due cards, and
a rating outside the session is the warm-up's rating core with `session_id` null. An open session counts
such ratings in its warm-up (D85). A 6th lapse pauses the card (BR-33).

```mermaid
sequenceDiagram
  participant B as Browser (static app)
  participant A as API
  participant D as Postgres
  B->>A: GET /api/phrases/library
  A->>D: settings, visible words in pack order (≤ 300), the learner's cards
  B->>A: GET /api/phrases/review?topic=
  A->>D: settings, visible word ids, due cards (not paused), their words, next due when none
  B->>A: POST /api/phrases/review/ratings?topic= {id, card_id, rating}
  A->>D: replay by id, lock card, due check, FSRS and leech step, insert review, the next batch
  B->>A: POST /api/phrases/cards/{id}/resume
  A->>D: lock card, clear suspended_at, due now
```

## API conventions

| Topic | Rule |
| --- | --- |
| Shape | JSON; errors `{"error": {"code", "message"}}` with stable codes the web app maps to copy keys |
| Auth | Session cookie; `401 not_authenticated` routes the web app to Sign in |
| Unsafe methods | Rejected unless same-origin (ADR-015 D3) |
| Ownership | A resource that is not the caller's is `404`, never `403` |
| Public token routes | Tokens go in the body, never the URL the API sees; one uniform error for every bad token; never set a cookie; a GET never changes state (AC-10.12) |
| Caching | `Cache-Control: no-store` on `/api/*` |
| Idempotency | A write that schedules something takes a client-generated `id`; a repeat returns the first result. State conflicts are `409` with a stable code; the web refetches |

## Web conventions

| Topic | Rule |
| --- | --- |
| Layers | `app` (routes) → `features` → `components` → `platform`; imports only point down (ESLint) |
| Data | TanStack Query over the generated client; no `useEffect` outside `platform` (ESLint) |
| Style | Tokens in `tokens.css`; CSS Modules; no colour literals elsewhere (stylelint) |
| Copy | Keys in `copy/en.json`; no string literals in JSX (ESLint); plurals as `.one` / `.other` keys read through `tPlural` |
| Writes | Mutations replace the cache from their response; a `409` refetches the affected queries; ids for idempotent writes come from `crypto.randomUUID()`; writes in one area (`study`, `tenses`, `practice`, `phrases`) share a mutation scope and run in order |
| Shared lesson | One `Lesson` renders a unit's rule on Learn › Tenses, in the session's tense step and, compact, as Today's pattern |
| Shared run | One `RunView` runs guided practice on Learn › Tenses, a set on Learn › Practice and the session's tense and practice steps; on a set run it sends `attempt_no` (2 while `run.returned` is set) and shows the returned line and count |
| Start on entry | Opening `/learn/practice/?set=<id>` or the session's practice step starts the run once through a mutation (`useStartOnce` in `platform/effects`, scope `started`), never a query, so no invalidation, refetch or page restore starts another run; a start 409 reloads Today; the run view is keyed by run id; a finished Learn set replaces the address with the list and keeps its result on screen, so a reload lands on the list; start is idempotent on the API, so a retry returns the same run |
| Public pages | `/reminder/` (T8) sits outside the app shell and the sign-in guard like `/auth/confirm/`: it reads `t` and `stop` from the address once, keeps the token in memory only, reads the link with one POST on open (never retried or refetched, so a dead link does not spend the failed-link budget), then removes `t` from the address with `history.replaceState` (`useForgetParam`, `stop` kept) and changes the reminder only when a button is pressed. A 400 or 422 on the read, or a 400 on Save or Stop, shows the dead-link card |
| Layout | Phone-first from 360 px; breakpoints 761 and 1024 |
| Navigation | After a `401` the app returns to the page it was on (a known route; Learn keeps a valid `?unit=`); Learn resolves the shown unit once per address, so refetches never move the learner, falls back to the current unit when the shown one is missing or locked, and on Done replaces the address with the unit id so Back returns to it |
| Shared review card | One `ReviewCard` with `RatingButtons` rates a card in the session's warm-up and on Learn › Phrases › Review; outside the session it shows "N left · topic" instead of the progress bar, docks above the tab bar, and labels Again with its real interval (D81). A rating response that carries `paused` shows `LeechNotice` in place of the next card, in both places; in the warm-up its library button opens the session's leave dialog (`SessionFrame` passes `leaveTo` to its children) |
| Learn › Phrases | `/learn/phrases/?mode=review|library&topic=`; the mode switch is the shared `Tabs` tab list and the topics the shared `Chips`, pinned under the header on a phone; with no `mode` it opens on Review when something is due (decided once per page open, so finishing the queue does not flip the mode). The library is one response filtered by topic in the browser; the review queue comes only from the API, per topic, with no client-side queue. A rating replaces that topic's queue from its response and refreshes the library, the other topics' queues and Today; a resume replaces the word and refreshes the same; a `409` refetches every `phrases` query. Focus moves to the next card, notice or empty line only after the first loaded state (`useFocusOnLaterChange`), so switching tab or topic keeps focus where it was |

## Background work

Email goes through `email_outbox` (ADR-015 D4): written in the request's transaction, sent after commit.
`python -m app.cli` exposes `seed`, `export-openapi`, `drain-outbox`, `cleanup`, `purge`, `remind`, `allowlist`. A scheduler
calls the same commands later (ADR-010). The job functions live in `app/jobs.py`; the CLI and the worker's `POST /events` (mounted only with `JOBS_ENDPOINT=true`, fed by SQS or EventBridge Scheduler through the Lambda Web Adapter) both run them, with a 60 s statement timeout. After a commit that queued email the API calls `JobQueue.enqueue("drain-outbox", ...)`: a thread locally, an SQS message `{"job": "drain-outbox"}` on Lambda (SPEC-009). `remind` runs every 15 minutes (BR-35, `docs/runbooks/reminders.md`): it reads
learners with a reminder time in keyset batches of 200, and for each one inside the window takes the learner's start lock,
checks for a session row, builds tonight's plan (16 statements a learner), claims the day in `study_reminders` and queues
`email.reminder` in one transaction, then drains the outbox. A learner whose reminder raises is rolled back and
logged by user id; the run goes on and exits non-zero at the end. It refuses to run without `REMINDER_LINK_KEY`.

## Reliability and scale

| Risk | Handling now | Revisit at |
| --- | --- | --- |
| Lambda cold start vs NFR-01 | No work at import time (`boto3` loads only when a job is sent); `/api/health` without a database call for a warm-up ping | First deploy: measure |
| Slow query or lock wait holding the only connection | `SET LOCAL` statement (5 s) and lock (3 s) timeouts per transaction, 5 s connect timeout; `503 service_unavailable`; web requests abort after 15 s (SPEC-009) | — |
| One database connection per Lambda (ADR-009) | Sync sessions, short transactions | Streaming AI responses (P2) |
| Supabase pause after 7 idle days | Daily keep-alive (planned with ADR-010) | Deploy |
| Email delivery failure | Outbox retries with backoff at each drain (a request, `drain-outbox`, `cleanup` or `purge`); token mail is dropped after 15 minutes and a reminder after 90; a drain runs until nothing is due and a bad row fails alone; "Resend" in the UI after 30 s | SES bounce handling (P3) |
| Growth to 10x users | Stateless API scales out; rate-limit and session tables are indexed by hash | 400 MB database (ADR-009) |
| Two tabs or devices in one session | Row lock on the session and the card; stale writes get `409` | — |
| Warm-up in one tab, Review outside in another | Both take the card lock; the warm-up re-checks the card after it and answers `409 card_not_in_queue` when Review rated it meanwhile | — |
| Two tabs in Review outside the session | Row lock on the card; the review id is looked up after the lock, so a repeat of one id is idempotent; a card already rated with another id is `409 card_not_due` | — |
| Two tabs in one practice run | Advisory lock on start, row lock on the run, answers idempotent by client id; stale writes get `409` | — |
| Two `remind` runs at once, or late | The learner's start lock, the session check and the claim upsert commit together with the email; a run after the 90-minute window skips that night; a failed send never un-claims the day | ADR-010 scheduler: one message per learner |
| Guessing reminder links | HMAC-SHA256 with a key of its own, constant-time compare; 5 failed links an hour per address, counted apart from sign-in requests | — |
| 10x users of review | The queue is one indexed range scan per learner | FSRS parameter optimisation at 1,000 reviews per learner |

## Verification

| Layer | Tool |
| --- | --- |
| Static | ruff, mypy strict, import-linter, ESLint, stylelint, tsc strict, comment and product-name checks |
| Unit | pytest (+ hypothesis for token, email, rate-limit, study-day, streak, FSRS preview, grading normalisation and pass-threshold properties), Vitest |
| Contract | OpenAPI and TS schema regenerated in CI with an empty diff |
| End to end | Playwright by scenario ID at 390 and 1280 px with axe; screenshots are the review artifact |
