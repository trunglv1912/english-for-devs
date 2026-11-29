---
id: SPEC-003
title: F-01 Today session and F-04 warm-up review — tech spec
type: spec
status: In review
owner: Tech Lead
reviewers: [CY]
related: [F-01, F-04, US-01, US-04, AC-01.1, AC-01.3, AC-01.4, AC-01.5, AC-01.8, AC-04.2, AC-04.3, AC-04.4, AC-04.5, S01, S06, NFR-01, NFR-03, NFR-04, NFR-05, NFR-06, NFR-08, ADR-008, ADR-009, ADR-015, ADR-016, SPEC-002]
updated: 2026-11-28
---

# SPEC-003 F-01 Today session and F-04 warm-up review — tech spec

## Summary

First slice of roadmap phase P1. Today (S01) gets a real evening session: the server plans it, the learner
starts it, leaves and resumes it until 04:00 local, and finishes on a "Session done" screen. The session has
one step in this slice, the warm-up: spaced review of the seed pack's words with FSRS and the ratings Again,
Hard, Good, Easy. Session state and scheduling live in the API (ADR-016). Later slices add the tense step
(SPEC-004) and the practice step (SPEC-005) to the same session without changing this design. No AI call.

## Scope

| In scope | Out of scope |
| --- | --- |
| US-01: AC-01.1, AC-01.3, AC-01.4 (phrases reviewed), AC-01.5, AC-01.8 (resume until 04:00, weekly count, streak without freezes) | AC-01.2 steps 2 and 3, AC-01.6: SPEC-004, SPEC-005, P2. AC-01.7 reminder, streak freezes: SPEC-007 |
| US-04: AC-04.3, AC-04.5, AC-04.4 (single words as cards), AC-04.2 (source shown, always "Starter") | AC-04.1 pairs: the pack has none (D24). Library, topic filter, review outside a session, L7, L8: SPEC-006 |
| Scenarios T1, T3 (P0); T4 (new words when nothing is due), X6, X7, X9, X11 (P1); X10, X12 (P0) | T2 freezes and "Welcome back", T5 Quick 5, T7, T8: SPEC-007. T6, T9 (P2) |
| Screens S01 (`/today/`, `/session/done/`), S06 review card inside a session (`/session/`), phone then desktop | Today cards "Tonight's pattern" (`Lesson`, SPEC-004), "This week" (F-06, P2), "From your teacher" (F-09, P3). Learn, Write and Progress tabs |
| Export of the new user-owned tables (AC-10.4); purge by cascade (AC-10.13) | Reminder email, scheduler |

**Source of truth:** Feature registry rows F-01, F-04 · PRD US-01, US-04 · Scenarios "Evening session and
Today" (T1…T9) and "Cross-cutting" · Deep-dive F-01, F-04 · Canvas (all on `main`, v49): `Phone-Today`,
`Main`, `Phone-Phrases`, `Phrases` (review card), `SessionBar`, `SessionDone`, `TabBar`, `Edge-Account`
(T1, T3) · Content pack `words.json`.

## Requirements traceability

| AC / scenario | How this spec satisfies it | Test |
| --- | --- | --- |
| AC-01.1 | The 10 / 20 control on Today saves `session_minutes` through the existing `PATCH /api/me/settings`; a new session copies it to `study_sessions.minutes` | API: session takes the setting. Web unit: control saves. e2e AC-01.1 |
| AC-01.3, T4 | `study.service.today` asks each step provider for tonight's work and leaves out a step with none; the estimate is the sum of step minutes. With nothing due, new words of the learner's level fill the warm-up (BR-21, BR-25); with nothing at all the plan is empty and Today shows "Nothing due tonight" | API: plan with due only, new only, none. e2e T4 |
| AC-01.4 | A finished session carries `summary` (right of total, by topic, misses, tomorrow); Today shows the one-line "{reviewed} phrases reviewed" after it | API: summary values. e2e AC-01.4 |
| AC-01.5 | In-session chrome on `/session/`: phone header (leave, progress, "2 / 6"), session bar from 761 px ("Session · 1 of 1", Exit, Finish) | Web unit. e2e AC-01.5 at both widths |
| AC-01.8 (resume), T1 | The session is a server row; Today returns `active` while `study_day` is today's; Continue reopens the step with the remaining cards; Start over discards and plans again; after 04:00 local the session expires | API: resume before 04:00, expired after, start over. e2e T1 |
| AC-01.8 (streak, weekly count) | `habit` on Today: streak of consecutive counted study days, `week_done` Monday to Sunday, 14-day strip (BR-19, BR-26). No freezes yet | API + hypothesis: streak properties. Web unit |
| AC-04.3 | `phrases.scheduler` wraps `fsrs` (ADR-016 D1); four ratings; new cards a study day ≤ `new_phrases_per_day` | API: each rating moves `due_at` as previewed; cap at 5, 10, 20 |
| AC-04.5, T3 | Queue = cards due tonight, oldest due first then lowest stability, limit 40; no new cards while more than 40 are due; Today shows "40 tonight. The rest are spread over {days} days" | API: 200 due gives 40, ordered; next night the next 40. e2e T3 |
| AC-04.4 (words) | A card shows word, part of speech, meaning, example, collocations and its topic | Web unit. e2e |
| AC-04.2 | `source: "starter"` on every card, shown as "Starter" | Web unit |
| X6 | Reviews are idempotent by client `id`; writes lock the session row; a stale tab gets `409` and the web refetches and says "Updated on another device" | API: double post, two rating orders. Web unit: 409 path |
| X7 | `study_day` from `settings.timezone` with the 04:00 cut, fixed at creation (BR-16) | API + hypothesis: day boundaries across zones and DST |
| X9 | Skeleton rows while Today or the queue loads; no spinner | Web unit |
| X10, X11 | Real buttons and labels, focus to the answer after Reveal and to the next prompt after a rating, `role="status"` on the answer, `lang="vi"` on meanings; layout wraps at 320 px and 200% zoom | e2e axe on every screen and state; e2e X11 at 320 px |
| X12 | Existing `401` handling; `/session/` is added to the return routes | Web unit |
| AC-10.4, AC-10.13 | Export gains `study_sessions`, `srs_cards`, `srs_reviews`; purge removes them by cascade | API: export completeness test extended; purge leaves no row |
| BR-14 | Cards are built only from words with a visible status; a card whose word is retired leaves the queue | API: production serves approved only |

## Design

### Flow

```
Browser (static export)                    API                                       Postgres
  /today/ ── GET /api/study/today ───────▶ study_day, habit, plan preview,
          ◀─ {habit, plan, active, …}      active or finished session ─────────────▶ study_sessions, srs_cards
  [Start] ── POST /api/study/sessions ───▶ expire stale, build queue (due ≤ 40,
                                           new ≤ cap), insert session with steps ──▶ srs_cards (new), study_sessions
          ◀─ 201 SessionOut
  /session/ ─ GET …/sessions/{id}/warm-up ▶ remaining cards + interval previews ───▶ srs_cards, srs_reviews, content_words
  [Reveal] (browser only)
  [Good] ─── POST …/warm-up/reviews ─────▶ lock session, check queue, insert review
             {id, card_id, rating}          once, lock card, FSRS, update card ────▶ srs_reviews, srs_cards
          ◀─ 200 WarmUpOut (remaining)
  [Finish] ─ POST …/steps/1/complete ────▶ step done; last step → finished ────────▶ study_sessions
          ◀─ 200 SessionOut + summary
  /session/done/ → /today/
```

### Modules touched

| Module | Change |
| --- | --- |
| `study` (new) | `models`, `repo`, `schemas`, `service`, `router`. Study day, plan, session lifecycle, habit numbers, summary. Imports `phrases.service`, `account.service` (settings), nothing else |
| `phrases` (new) | `models`, `repo`, `schemas`, `service`, `scheduler` (the only file that imports `fsrs`). Cards, queue, review, interval preview, export rows. Imports `content.service` |
| `content` | `service.catalog(db, is_production)` (pack and visible statuses, read once per request), `service.words(db, catalog, ids)` in level order then pack order, `service.word_ids`, `service.new_words(db, catalog, exclude_ids, limit)` from `START_LEVEL` up; repo reads for words. No route |
| `account` | `ExportOut` gains three lists; the router passes rows from `study.service` and `phrases.service` (same pattern as auth sessions). `service.settings_of(db, user_id)` if not already public |
| `core` | `ErrorCode` gains the codes below |
| `app.models`, `app.main` | Register the two modules |
| `pyproject.toml` | `fsrs>=6.3,<7`; two import-linter contracts ("study is reached only through its service", "phrases is reached only through its service") |

`high-level-architecture.md` planned a module named `session`; it is built as `study` because `sessions`
already means sign-in sessions in `auth` and in `features/session` on the web.

### Data model

All tables: `id UUID PRIMARY KEY DEFAULT gen_random_uuid()`, `created_at timestamptz DEFAULT now()`, RLS
enabled with no policies (M9), names from the naming convention (M6). Two revisions (M8): `study_sessions`,
then `srs_cards` + `srs_reviews`. Each has a working downgrade (drop tables). No backfill.

| Table | Columns | Constraints and indexes |
| --- | --- | --- |
| `study_sessions` | `user_id uuid NOT NULL → users ON DELETE CASCADE` · `study_day date NOT NULL` · `minutes smallint NOT NULL` · `status varchar(12) NOT NULL DEFAULT 'active'` · `steps jsonb NOT NULL` · `started_at timestamptz NOT NULL` · `finished_at timestamptz` | `CHECK status IN ('active','finished','expired','discarded')` · `CHECK minutes IN (10, 20)` (from `meta.SESSION_MINUTES`) · unique partial index on `(user_id) WHERE status = 'active'` · index `(user_id, study_day)` |
| `srs_cards` | `user_id uuid NOT NULL → users CASCADE` · `item_kind varchar(16) NOT NULL` · `item_id text NOT NULL` · `introduced_on date NOT NULL` · `due_at timestamptz NOT NULL` · `state smallint NOT NULL DEFAULT 1` · `step smallint` · `stability double precision` · `difficulty double precision` · `last_review_at timestamptz` · `reps integer NOT NULL DEFAULT 0` · `lapses integer NOT NULL DEFAULT 0` | `CHECK item_kind IN ('word')` · `CHECK state BETWEEN 1 AND 3` · `UNIQUE (user_id, item_kind, item_id)` · index `(user_id, due_at)` · index `(user_id, introduced_on)` |
| `srs_reviews` | `user_id uuid NOT NULL → users CASCADE` · `card_id uuid NOT NULL → srs_cards CASCADE` · `session_id uuid → study_sessions ON DELETE SET NULL` · `rating smallint NOT NULL` · `reviewed_at timestamptz NOT NULL` · `state_before smallint NOT NULL` · `due_before timestamptz NOT NULL` · `due_after timestamptz NOT NULL` | `CHECK rating BETWEEN 1 AND 4` · index `(card_id)` · index `(session_id)` · index `(user_id, reviewed_at)`. `id` is supplied by the client |

`steps` is a list validated by a Pydantic model on every read and write:

```json
[{"kind": "warm_up", "status": "pending", "minutes": 2, "card_ids": ["…uuid…"]}]
```

`kind`: `warm_up` (later `tense`, `practice`). `status`: `pending` | `done`. `srs_cards.item_id` has no
foreign key because later kinds point at other content tables; content ids never change or disappear (the
loader refuses drops), and a card whose item is not visible is skipped at read time. `state` uses the
library's values (1 learning, 2 review, 3 relearning).

### API

JSON; errors `{"error": {"code", "message"}}`; session cookie; unsafe methods pass the CSRF check (ADR-015
D3); a resource that is not the caller's is `404`. All routes need a signed-in, onboarded user: before onboarding is finished they answer `403 onboarding_required`. `phrases.schemas` is public (the study router returns `WarmUpOut` and takes `ReviewIn`); `phrases` models, repo and scheduler are reached only through `phrases.service`.

| Method | Path | Purpose | Success | Errors |
| --- | --- | --- | --- | --- |
| GET | `/api/study/today` | Everything Today needs | `200 TodayOut` | `401` |
| POST | `/api/study/sessions` | Start tonight's session, or return the active one. Body `{"restart": false}` | `201 SessionOut` (new) · `200 SessionOut` (existing active) | `409 nothing_to_study` |
| GET | `/api/study/sessions/{id}/warm-up` | Remaining cards of the warm-up step | `200 WarmUpOut` | `404` · `409 session_not_active` |
| POST | `/api/study/sessions/{id}/warm-up/reviews` | Rate one card. Body `ReviewIn` | `200 WarmUpOut` | `404` · `409 session_not_active` · `409 card_not_in_queue` · `409 review_conflict` · `422 invalid_request` |
| POST | `/api/study/sessions/{id}/steps/{position}/complete` | Mark the current step done; the last one finishes the session | `200 SessionOut` | `404` · `409 session_not_active` · `409 step_not_finished` · `409 step_out_of_order` |

```
TodayOut   { study_day: date,
             habit: { streak_days: int, week_done: int, strip: bool[14] },      // strip is oldest first, last = today
             plan: { minutes: int, steps: PlanStep[] },                         // steps empty = nothing tonight or tonight's session finished
             catch_up: { due_total: int, tonight: 40, days: int } | null,       // only when due_total > 40 and no session finished today
             active: SessionOut | null,                                         // status active and study_day is today
             finished: SessionOut | null }                                      // latest finished session of today
PlanStep   { kind: "warm_up", minutes: int, count: int, due: int, fresh: int, topics: string[] }   // topics: up to 2, most cards first
SessionOut { id, study_day, minutes: 10 | 20, status, started_at, finished_at | null,
             current: int | null,                                               // position (from 1) of the first pending step
             minutes_left: int,
             steps: { position: int, kind, status: "pending" | "done", minutes: int, total: int, done: int }[],
             summary: Summary | null }                                          // only when finished
Summary    { minutes_spent: int | null, right: int, total: int,
             topics: { name, right, total, next_review_days: int, strength: 1..5 }[],
             misses: { term, meaning_vi, example }[],
             tomorrow_due: int }
WarmUpOut  { total: int, done: int, cards: Card[] }                             // cards = remaining, in order
Card       { id, item_id, topic, direction: "recognise" | "produce",
             term, pos, meaning_vi, example, collocations: string[], register,
             source: "starter", seen: int,
             intervals: { again: int, hard: int, good: int, easy: int },        // days each rating schedules
             returns: bool }                                                    // true = second showing after Again
ReviewIn   { id: uuid, card_id: uuid, rating: "again" | "hard" | "good" | "easy" }
```

New `ErrorCode` values: `nothing_to_study`, `session_not_active`, `step_not_finished`, `step_out_of_order`,
`card_not_in_queue`, `review_conflict`.

### Rules

- **Study day (BR-16).** `study_day(now, zone) = (now.astimezone(zone) − 4 h).date()`. "Due tonight" means
  `due_at <` the end of the study day (next 04:00 local, as a UTC instant), so a card reviewed at 21:30 is
  due the next evening at 21:00 as well.
- **Plan (BR-18).** `study.service.today` calls each step provider in the fixed order; in this slice only
  `phrases.service.preview_queue`. `GET /today` never writes. Step minutes for the warm-up =
  `ceil(count × 20 s / 60)`.
- **Start (BR-17).** In one transaction, under a per-learner `pg_advisory_xact_lock`: mark the
  learner's active sessions of any other study day `expired` (a zone change can put one after today, X7); if
  an active session of today exists return it (`200`); when a session of today's study day is `finished`,
  answer `409 nothing_to_study` (one planned session per study day; `expired` and `discarded` sessions do not
  count, D56); build the queue; with `restart: true` mark the active session `discarded` and insert the new
  one, except when the re-plan adds no cards and has the same tense step (SPEC-004): then the active
  session is returned unchanged (`200`) and the learner finishes it. With no active session an empty plan is
  `409 nothing_to_study`. After a finish `GET /today` returns an empty plan and no `catch_up`. Concurrent starts wait on the lock, so the later ones return the first one's
  session (`200`); the unique partial index stays as the backstop.
- **Queue (BR-21, BR-22, BR-25).** `due` = the learner's rated cards (`reps > 0`) due tonight whose
  word is visible (BR-14), ordered `due_at ASC, stability ASC NULLS FIRST, id`, limit 40. `room = 0` when
  more than 40 are due, else `40 − due_total`. Carried-over cards: never-rated cards (`reps = 0`, left from
  an expired or restarted session) with a visible word, in level order then pack `order`; they are new,
  not due, and take the room first. `new_allowed = min(room − carried, new_phrases_per_day − cards
  introduced on or after this study day)` (on or after, so a zone change cannot give a second batch the
  same evening). New words: visible words without a card, levels from the start level
  (`content.service.START_LEVEL = "A2"`, AC-12.3) upward in level order, then `order`; lower levels are
  never introduced. Each becomes a card with `introduced_on = study_day`, `due_at = now`, `state = 1`
  (`ON CONFLICT DO NOTHING`). Queue = due, then carried-over, then new; `fresh` counts carried-over and new.
  `catch_up.days = ceil((due_total − 40) / 40)` over rated cards only.
- **Card direction (BR-24).** `recognise` while `reps = 0` (prompt: the word and part of speech; answer:
  meaning, example, collocations). `produce` after that (prompt: the meaning; answer: the word, example,
  collocations). The meaning is Vietnamese for every learner in P1 (D29).
- **Review.** In one transaction: `SELECT … FOR UPDATE` the session (must be the caller's, `active`, and
  of today's study day; an older one is set `expired` and answers `409 session_not_active`); compute the
  remaining cards; if a review with this `id` exists for this user, card and rating, return the current
  `WarmUpOut` without scheduling (idempotent); same `id` with other values is `409 review_conflict`; a card
  that is not next-eligible is `409 card_not_in_queue`; else lock the card, run the scheduler, insert the
  review, update the card (`due_at`, `state`, `step`, `stability`, `difficulty`, `last_review_at`,
  `reps + 1`, `lapses + 1` when a card with `reps > 0` is rated Again).
- **Again (BR-23).** Remaining cards = cards of the step with no review in this session, in step order,
  followed by cards whose only review in this session is Again (`returns: true`). A second rating ends the
  card for tonight whatever it is. `done` = cards of the step that are no longer remaining.
- **Scheduler (BR-20).** One module-level `Scheduler(desired_retention=0.9, learning_steps=(),
  relearning_steps=(), maximum_interval=365, enable_fuzzing=False)`. `preview(card, now)` returns the days
  each rating would schedule by reviewing a copy; because there is no fuzz and no minute step, the preview
  equals the result of the real review (property test). All datetimes are UTC.
- **Complete.** `position` must be the first pending step (`409 step_out_of_order`); a step already done
  returns `200` (idempotent). The warm-up is finished when nothing remains (`409 step_not_finished`
  otherwise). When no pending step is left: `status = 'finished'`, `finished_at = now`.
- **A session counts (BR-19)** when it is `finished`. Every finished session has at least one done step in
  this slice. Habit numbers use distinct `study_day` values of finished sessions.
- **Habit (BR-26).** `streak_days`: length of the run of consecutive counted study days that ends today
  or, when today has none yet, yesterday; otherwise 0. `week_done`: counted days from Monday to today.
  `strip`: the last 14 study days.
- **Summary.** A card is right when its first rating in the session is not Again. `topics` group by word
  topic; `next_review_days` is the smallest interval in the topic; `strength` is that interval mapped
  ≤ 1 → 1, ≤ 3 → 2, ≤ 7 → 3, ≤ 21 → 4, else 5 (gap G4). `misses` = cards first rated Again.
  `minutes_spent = ceil((finished_at − started_at) / 60 s)`, `null` above 60. `tomorrow_due` = cards due by
  the end of the next study day, capped at 40.
- **Export.** `study_sessions` (all columns but `user_id`), `srs_cards`, `srs_reviews`.
- **Logging.** Request id, route, status, duration, user id, session id, counts. The optional "Type it
  first" text never leaves the browser, so no learner text reaches the API in this slice.

### AI and prompts

None in this spec.

### UI

Static export routes (client components, `trailingSlash: true`). Phone layout first (390 px), then the wide
layout from 761 px (checked at 1280 px).

| Route | Screen | States |
| --- | --- | --- |
| `/today/` | S01 | loading (skeleton: title, three rows) · ready to start · in progress (T1) · done for tonight · nothing due · catch-up line (T3) · load error with Retry · existing deletion banner |
| `/session/` | S01 session, step warm-up (S06 card) | loading (skeleton card) · prompt · revealed · saving a rating · save error (inline, rating buttons stay) · stale (`409` → refetch, "Updated on another device") · warm-up done · leave dialog · no active session → `/today/` |
| `/session/done/` | S01 end | summary · no finished session today → `/today/` |

**Today, 390 px** (`Phone-Today`): top bar with the brand and the date; `h1` greeting; habit line
("12-day streak · 5 of 7 this week"; without a streak only "0 of 7 this week"); 14-day strip as one
`role="img"` with the label "Practised on {days} of the last 14 days"; section "Tonight's session" with the
10 / 20 segmented control (radio group) and the ordered step list (number, title "Warm-up · 6 phrases",
detail = topic names, minutes); primary action docked above the tab bar: "Start · about 2 min". In
progress (`Edge-Account` T1): the section becomes a card "Continue tonight's session", "Step 1 of 1 ·
Warm-up · 2 min left", buttons Continue and Start over, line "Saved until 04:00."; no docked Start. Done:
card "Done for tonight" with "6 phrases reviewed." and a link "See summary". Nothing due: "Nothing due
tonight" and "You’re all caught up." Catch-up: one line under the step list, "40 tonight. The rest
are spread over 4 days".

**Today, 1280 px** (`Main`): side navigation; header line "Sat, Nov 28 · 12-day streak · 5 of 7 this week"
above the greeting, the segmented control on the right; the session card holds the summary "1 step ·
~2 min", the step list and the Start button inside the card. The strip sits under the header.

**Session, 390 px** (`Phone-Phrases`): no tab bar. Header: leave button (✕, label "Leave session"), progress
bar, "2 / 6" as `role="progressbar"` labelled "Warm-up". Main: kicker "Warm-up · {topic}"; prompt label
("What does it mean?" or "Say it in English"); the prompt (the word with its part of speech, or the meaning
with `lang="vi"`); "Type it first (optional)" textarea, shown only for `produce`, kept in component state
and cleared on the next card. After Reveal a `role="status"` answer block: word, meaning, example,
collocations, then "Starter · seen {seen} times". Docked bottom: Reveal, or the rating group "How well did
you know it? Next review:" with four buttons of at least 56 px, each with its label and interval ("Again ·
today", "Hard · 1 day", "Good · 2 days", "Easy · 8 days"; values come from `intervals`, and Again always
reads "today" because the card returns in this warm-up). When nothing remains:
"Warm-up done" and the docked primary button Finish.

**Session, 1280 px** (`Phrases` review card + `SessionBar`): the session bar on top ("Session · 1 of 1",
step dots, Exit, Finish; Finish is disabled until the step is finished), the card centred at the reading
width, Reveal and the rating buttons inside the card.

**Session done** (`SessionDone`): kicker "Session done · 3 min"; `h1` "5 of 6 correct"; cheer line; tiles
"Streak · 13 days" and "This week · 5 of 7" (the board's "Messages fixed" tile is P2, gap G3); "By topic"
rows with name, strength pips (`role="img"`, "Strength 3 of 5") and "5 of 6 right · next review in 7 days";
"Look at these again" with the word and its meaning (`lang="vi"`), only when there are misses; "Tomorrow:
4 phrases due. Your progress is saved."; primary "Back to Today". The board's "Practise the 2 misses now"
arrives with SPEC-005. Focus lands on the `h1`.

**Leave dialog** (`SessionDone`, right frame; existing `Dialog`): "Leave this session?", "Your progress is
saved. You can continue until 04:00.", buttons "Keep going" (primary) and "Leave". The board's body text
contradicts T1 (D32).

- Data: TanStack Query keys `["study","today"]` and `["study","warmUp", id]`; mutations replace the cache
  from their response; start, review and complete each run single-flight. A `409` on review or complete
  invalidates both keys. `refetchOnWindowFocus` on Today (X6).
- Review ids: `crypto.randomUUID()` per rating press, reused on retry of the same press.
- Effects only in `src/platform` (redirect and focus hooks exist). No new effect hook is expected.
- New components (tokens only): `Segmented`, `ProgressBar`, `SessionHeader`, `SessionBar`, `DockedAction`,
  `Skeleton`, `StatTile`. `AppShell` keeps its two tabs (Today, Settings) until a section has a page;
  `/session/` and `/session/done/` render without it. New feature folders: `features/study`,
  `features/phrases`; `features/today` is extended; the P0 placeholder card and keys `today.ready.*` are
  removed.
- `/session/` joins the return routes in `platform/navigation` (X12).
- Copy keys (wording from the boards; plural pairs as two keys `.one` / `.other`):

| Prefix | Keys |
| --- | --- |
| `today.habit.*` | `streak` "{days}-day streak · {done} of 7 this week" · `week` "{done} of 7 this week" · `strip` "Practised on {days} of the last 14 days" |
| `today.session.*` | `title` "Tonight’s session" · `length` "Session length" · `minutes` "{minutes} min" · `summary.one/.other` "{steps} step(s) · ~{minutes} min" · `start` "Start · about {minutes} min" |
| `today.step.warmUp.*` | `title.one/.other` "Warm-up · {count} phrase(s)" (minutes use `today.session.minutes`) |
| `today.resume.*` | `title` "Continue tonight’s session" · `detail` "Step {step} of {total} · {name} · {minutes} min left" · `continue` "Continue" · `startOver` "Start over" · `saved` "Saved until 04:00." |
| `today.catchUp.*` | `line.one/.other` "{tonight} tonight. The rest are spread over {days} day(s)" |
| `today.done.*` | `title` "Done for tonight" · `line.one/.other` "{reviewed} phrase(s) reviewed." · `summary` "See summary" |
| `today.empty.*` | `title` "Nothing due tonight" · `body` "You’re all caught up." |
| `today.bar.*` | `label` "Tonight's session" · `step` "Session · {step} of {total}" · `exit` "Exit" · `finish` "Finish" · `leave` "Leave session" |
| `today.leave.*` | `title` "Leave this session?" · `body` "Your progress is saved. You can continue until 04:00." · `keep` "Keep going" · `leave` "Leave" |
| `today.sessionDone.*` | `kicker` "Session done · {minutes} min" · `kickerPlain` "Session done" · `score` "{right} of {total} correct" · `cheer.clean` "Clean set. See you tomorrow." · `cheer.misses` "Strong set. One more look at the items below will fix the rest." · `streak` "Streak" · `days.one/.other` · `week` "This week" · `weekValue` "{done} of 7" · `byTopic` "By topic" · `topicLine.one/.other` "{right} of {total} right · next review in {days} day(s)" · `strength` "Strength {strength} of 5" · `misses` "Look at these again" · `tomorrow.one/.other` "Tomorrow: {due} phrase(s) due. Your progress is saved." · `back` "Back to Today" |
| `phrases.review.*` | `kicker` "Warm-up · {topic}" · `progress` "Warm-up" · `recognise` "What does it mean?" · `produce` "Say it in English" · `typeFirst` "Type it first (optional)" · `typePlaceholder` "Your English version" · `reveal` "Reveal" · `answer` "Answer" · `source.starter.one/.other` "Starter · seen {seen} time(s)" · `rate` "How well did you know it? Next review:" · `again` `hard` `good` `easy` · `today` "today" · `days.one/.other` "{days} day(s)" · `done` "Warm-up done" · `saveError` "We couldn’t save that. Try again." · `stale` "Updated on another device." |
| `common.title.*` | `session`, `sessionDone` |

Sample data in tests: only the UX writing fixtures (Minh, `minh.tran@example.com`) and real seed words.

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Indexed reads only; the pack is resolved once per request and a session's cards, words and ratings load once. Statement bounds asserted in `tests/study/test_queries.py`, auth included: `GET /today` ≤ 21 (with an active and a finished session), one review ≤ 12 (session lock, reviews, card lock, insert, update). No network call in the request path. `fsrs` imports in about 15 ms warm, 24 ms cold (measured locally), paid once per cold start |
| NFR-03 responsive | Phone-first CSS from 360 px, breakpoints 761 and 1024; rating buttons 56 px, every target ≥ 44 px; docked action respects the safe area; e2e at 390 and 1280, X11 check at 320 |
| NFR-04 accessibility | Radio group for the length control, `role="progressbar"`, `role="status"` for the answer and for save errors, focus moves on Reveal and on the next card, strip and pips have text alternatives, meaning never by colour alone (rating buttons carry text), axe in e2e |
| NFR-05 privacy | No free learner text is sent or stored; logs hold ids and counts; the new tables are in the export and are purged by cascade |
| NFR-06 cost | One MIT dependency, no paid service, no AI |
| NFR-08 security | Every repo function takes `user_id`; cross-user tests for each route (`404`); the client-supplied review id cannot touch another learner's row; CSRF unchanged |

Scale and what to revisit: about 15 to 50 review rows per learner per night; 300 learners for a year stay
well under the 400 MB limit (ADR-009). Revisit at 10x: FSRS parameter optimisation per learner (offline
job), interval fuzz, a steps table, offline review with a service worker (ADR-015 D5).

## Alternatives considered

| Decision | Chosen | Alternative | Complexity | Risk | Why not the alternative |
| --- | --- | --- | --- | --- | --- |
| First slice | Session + warm-up | Tense path first | Same | Lower: every board is on `main` | Tenses boards arrive with PR #16; the warm-up alone already gives a daily session |
| Session state | Server row (ADR-016 D2) | Browser storage | Medium vs low | Low vs high | T1 across devices, T7, habit metric |
| Steps storage | JSONB on the session | `study_session_steps` table | Low vs medium | Low | At most four steps, always read with the session |
| Queue | Snapshot of card ids at start | Recompute on each read | Low | Low | Progress would move under the learner; retries would not be idempotent |
| Learning steps | None: whole-day intervals, Again returns once in the warm-up | Library default (1 min, 10 min) | Low vs medium | Slightly weaker same-day repetition | Minute-level due times do not fit one session a night and would make the button labels wrong |
| Interval fuzz | Off | On | Low | Reviews can cluster | The preview on the buttons must equal the result; the cap of 40 already bounds a night |
| Review idempotency | Client-generated id | Unique `(session_id, card_id)` | Low | Low | Again needs two reviews of one card in a session |
| Rating endpoint | Under `study` (session checked there) | `POST /api/phrases/reviews` with a session id | Low | Low | `phrases` would have to import `study`; one import direction is kept. The plain route arrives in SPEC-006 for review outside a session |
| Typed answer | Stays in the browser | Store it | Low | None | It is not graded; storing it adds learner text for no use |
| Word vs level | Constant start level A2 | `user_settings.level` column now | Low | Learners above A2 see easy words first | F-15 is not placed in the roadmap (D23); a column with default A2 is a compatible later change |

## Rollout

- Order: merge the API PR (two migrations, new routes, regenerated `openapi.json`), then the web PR. The
  API change is additive, so the P0 web keeps working between the two merges.
- Migration: two new tables sets; safe with the previous release running; downgrade drops them.
- Feature flag: none. No deployment exists yet.
- Rollback: revert the web PR; the API routes are unused without it.
- Docs in the same PRs: rows in `database-design.md`, `business-rules.md` (BR-16 to BR-26),
  `system-design-build.md`, `high-level-architecture.md` (listed in `p1-plan.md` §6 and §7).
- Monitoring: request logs only.

## Risks and open questions

| # | Question | Owner | Due |
| --- | --- | --- | --- |
| Q1 | The pack has 96 words and no pairs (D24); at 10 new a day a learner at A2 runs out of new cards in 8 days, inside the 2-week gate | Content lead | Pack v0.2, before the gate |
| Q2 | Every item is `draft`, so production would show "Nothing due tonight" (BR-14, D30) | Product Owner | Before the gate |
| Q3 | No board for a single-word card, the strength pips rule, or the "nothing due" and "done" states of Today (G1 to G4, D38) | Product Designer | Design review of the web PR |
| Q4 | English-only learners see Vietnamese meanings (D29) | Content lead | Pack v0.2 |
| Q5 | `fsrs` 6.3.3 was tried with these settings on Python 3.13 (2026-11-28): a new card goes to 1, 1, 2 and 8 days for Again, Hard, Good, Easy, always in state 2, and the import takes about 40 ms. The board's sample labels (1, 3, 7 days) are illustrations; the buttons show the real values. Keep the property test so an upgrade cannot change this silently | Tech Lead | API PR |
| Q6 | "5 of 7 this week" as Monday to Sunday (D34); a session counts when finished (D33) | Product Owner | Before SPEC-007 |
| Q7 | The device zone overwrites the saved zone on travel (D37) | Product Owner | Before SPEC-007 |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-28 | Draft for the P1 build |
| 2026-11-29 | As built: drifted names fixed, `403 onboarding_required`, public `phrases.schemas`, start lock and restart rule, carried-over cards, query bounds (D40 to D43) |
| 2026-11-29 | Web as built: extra copy keys `today.habit.date`, `today.step.next`, `phrases.review.count`, `phrases.review.countTopic`, `phrases.review.rateSeparator`; a step kind the web does not know is skipped on Today and sends `/session/` back to Today; the leave dialog is a bottom sheet on phones; from 761 px the card shows "2 / 6 · topic" as its progress |
| 2026-11-29 | One planned session per study day: after a finish Today's plan is empty and a start is `409 nothing_to_study` (BR-17, D56); Start over keeps the active session when the re-plan adds no cards and has the same tense step |
