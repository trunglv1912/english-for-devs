---
id: SPEC-006
title: F-04 Phrases library, review outside the session and leeches — tech spec
type: spec
status: In review
owner: Tech Lead
reviewers: [CY]
related: [F-04, US-04, AC-04.2, AC-04.3, AC-04.4, AC-04.5, S06, NFR-01, NFR-03, NFR-04, NFR-05, NFR-06, NFR-08, ADR-008, ADR-009, ADR-015, ADR-016, SPEC-003, SPEC-004, SPEC-005]
updated: 2026-11-29
---

# SPEC-006 F-04 Phrases library, review outside the session and leeches — tech spec

## Summary

Fourth slice of P1. Learn › Phrases (S06) gets its own page with two modes: Review, which lets the
learner rate due cards outside the evening session, and Library, which lists every word of the pack by
topic with the learner's state for each. A card the learner keeps forgetting is paused after 6 lapses
(L7, BR-33) and can be brought back from the library. Everything reuses the `phrases` module of
SPEC-003: `srs_cards`, `srs_reviews`, the FSRS scheduler of ADR-016, `ReviewCard` and `RatingButtons`.
One nullable column, four routes, no new table, no new module, no AI call. No ADR: nothing here changes
ADR-016.

## Scope

| In scope | Out of scope |
| --- | --- |
| US-04: AC-04.4 (words, topic filter), AC-04.2 (source shown; only "Starter" exists), AC-04.3 (same ratings and scheduler outside the session) | AC-04.1 pairs, own corrections and teacher phrases as sources: pack v0.2 and P2 (D24) |
| Scenarios L7 (P1), L8 (P1), X6, X9, X10, X11, X12 | L9 "Updated" tag (P2). Card retirement, manual pause, editing a card |
| Screen S06 as a page: `/learn/phrases/` with Review and Library, the Phrases chip | Starting new words from the library (new cards still come only from the session, BR-21) |
| Leech pause in the warm-up and outside it; "Bring it back" | The notebook note that L7 suggests: F-16 is in no roadmap row (D23, D78) |
| Export of the new column; purge by the existing cascade | Counting a review outside the session toward the streak (SPEC-007 owns the habit rules) |

**Source of truth:** Feature registry row F-04 · PRD US-04 · Scenarios "Learning" L7, L8 and "Cross" X6
to X12 · Deep-dive F-04 · Content pack v0.1.0 (`words.json`) · Canvas v50 on `main`: `Phrases` (Review
and Library modes, topic chips, library cards), `Phone-Phrases` (review card), `SubNav` ·
`docs/architecture/p1-self-study-plan.md` (slice SPEC-006, gaps G1 and G7, BR-33) · SPEC-003 as built.

**What the pack can and cannot support (v0.1.0).** 96 single words, 8 in each of 12 topics; levels A1
16, A2 16, B1 32, B2 16, C1 16; register neutral 79, formal 14, casual 3. Each word has a term, part of
speech, Vietnamese meaning, one example and collocations. There are no phrase pairs, no English
meanings, no source other than the pack, and every row is `draft`, so production shows an empty library
until rows are approved (BR-14). The 12 topic names are the pack's, not the six of AC-04.4, and two
pairs of them are near duplicates at different levels ("Bugs and testing" and "Testing and bugs";
"Meetings" and "Meetings and planning") (D77).

## Requirements traceability

| AC / scenario | How this spec satisfies it | Test |
| --- | --- | --- |
| AC-04.4 | The library lists every visible word with term, meaning and example; topic chips filter both modes | `tests/phrases/test_library.py`, e2e `AC-04.4-topic-filter` |
| AC-04.2 | Each library card and review card shows its source; the only value is `starter` | `test_library.py` |
| AC-04.3 | Review mode uses the same four ratings, scheduler and interval preview as the warm-up; it adds no new cards, so the daily cap is untouched | `tests/phrases/test_review_outside.py`, e2e `AC-04.3-review-outside-session` |
| AC-04.5 | Review mode serves the oldest and weakest due cards first, in batches; a card rated outside leaves tonight's warm-up | `test_review_outside.py`, `tests/study/test_review.py` |
| L7 (P1) | BR-33: every 6th lapse pauses the card; the learner sees the notice and can bring the card back. No note prompt (D78) | `tests/phrases/test_leech.py`, property test, e2e `L7-leech-paused` |
| L8 (P1) | A topic with nothing to show gives an empty state that names another topic ("L8 empty states" under Rules) | `test_review_outside.py`, e2e `L8-empty-topic` |
| X6 | A card rated in another tab is no longer due: `409 card_not_due`, notice, refetch | `test_review_outside.py`, e2e `AC-04.3-review-outside-session` (second context) |
| X9, X10, X11, X12 | Skeletons; chips are toggle buttons with state in text; focus moves to the next card; wraps at 320 px; ratings already saved survive a new sign-in (D54) | axe in every e2e, one case at 320 px |

## Design

### Flow

```mermaid
sequenceDiagram
  participant W as Web
  participant P as phrases
  participant C as content
  W->>P: GET /api/phrases/library
  P->>C: words(catalog)
  P-->>W: counts, topics, words with state
  W->>P: GET /api/phrases/review?topic=
  P-->>W: due count, first cards with intervals
  loop each card
    W->>P: POST /api/phrases/review/ratings?topic=
    P-->>W: updated queue (+ paused notice on a 6th lapse)
  end
  W->>P: POST /api/phrases/cards/{id}/resume
  P-->>W: the word, active again and due today
```

### Modules touched

| Module | Change |
| --- | --- |
| `phrases` | New `router.py` (the module had none; its two session routes stay in `study`). `service`: `library`, `review_queue`, `rate`, `resume`; the rating core (`apply_rating`, with `leech_step`) is shared with the warm-up; `unpause` for resume. `repo`: due queries skip paused cards, `next_due`, `session_reviews(…, card_ids, since)`, `lock_card` returns nothing for another learner's card. `models`, `schemas` widened |
| `content` | `Word` gains `level`; `all_words(db, catalog, limit)` in pack order (level order, then pack order). `word_ids` is unchanged: the queue filters the due cards by their word's topic in `phrases.service` |
| `study` | `load_warm_up` is called with the session start so outside ratings count; `study_day` and `day_end` move to `app/core/studyday.py` (pure) so `phrases.router` can use them. No shape change |
| `account` | Export of `srs_cards` gains `suspended_at` |

Direction stays `study → phrases → content`. `phrases.router` reads the learner's zone through
`account.service.settings_of`, as `study` does; `phrases.service` keeps taking `day` and `until` as
arguments. `phrases.router` joins the protected list in import-linter.

### Data model

One migration, `20261129_0044_srs_cards_suspended_at.py` (after SPEC-005's `0043`): `srs_cards.suspended_at TIMESTAMPTZ NULL`. A paused card
is a card with `suspended_at` set; FSRS state, `due_at` and `lapses` stay as they are. No new index:
the due reads keep `(user_id, due_at)` and add `suspended_at IS NULL` as a filter; a learner has at most
one card per pack word. `srs_reviews.session_id` is already nullable and stays `NULL` for a review
outside the session. RLS, the `user_id` cascade and purge already cover both tables. M1 to M9: additive
nullable column, real downgrade (drops the column; paused cards become active again, stated in the
docstring).

### API

All routes need `OnboardedPrincipal`, resolve `content.catalog` once and answer other learners' cards
with `404`. `topic` is an optional query string of at most 64 characters; an unknown topic is not an
error, it gives the L8 empty state.

| Route | Operation id | Result |
| --- | --- | --- |
| `GET /api/phrases/library` | `getPhraseLibrary` | `200 LibraryOut` |
| `GET /api/phrases/review?topic=` | `getPhraseReview` | `200 ReviewQueueOut` |
| `POST /api/phrases/review/ratings?topic=` | `ratePhraseCard` | `200 ReviewQueueOut` · `404 not_found` · `409 card_not_due` (not due, or paused) · `409 review_conflict` (the id was used for another rating) |
| `POST /api/phrases/cards/{card_id}/resume` | `resumePhraseCard` | `200 LibraryWord` (also when the card is already active) · `404 not_found` |
| `POST /api/study/sessions/{id}/warm-up/reviews` | unchanged id | `WarmUpOut` gains `paused` |

New and changed shapes (`LibraryWord`, `LibraryTopic`, `LibraryOut`, `PausedCard` and `ReviewQueueOut`
are new to `openapi.json`; `WordState` is an inline enum, like the other `Literal` types):

```text
WordState        "new" | "learning" | "due" | "paused"
LibraryWord      { item_id, topic, level, term, pos, meaning_vi, example, collocations: str[],
                   register, source: "starter", state: WordState, card_id: uuid | null,
                   strength: int | null (1 to 5), next_review_days: int | null, seen: int, lapses: int }
LibraryTopic     { name, words: int, due: int }
LibraryOut       { total: int, started: int, due: int, paused: int,
                   topics: LibraryTopic[], words: LibraryWord[], more: bool }
PausedCard       { card_id: uuid, term: str, lapses: int }
ReviewQueueOut   { topic: str | null, due: int, due_total: int, cards: Card[],
                   suggestion: str | null, next_due_days: int | null, paused: PausedCard | null }
WarmUpOut (changed)   new optional field paused: PausedCard | null (optional so the current web compiles)
```

`Card`, `Intervals` and `ReviewIn` are the SPEC-003 shapes, unchanged. `ReviewQueueOut.cards` holds at
most `REVIEW_BATCH = 10` cards; `due` is the count for the chosen topic, `due_total` for all topics.
`LibraryOut.words` holds every visible word in pack order up to `LIBRARY_MAX = 300`; `more` is true if
the pack has more (it has 96). The web filters the library by topic in the browser from this one
response; the review queue is filtered by the API.

### Rules

**BR-33 Leech (built here).** A lapse is an Again on a card that has been rated before (the SPEC-003
count, unchanged; an Again on a card that returns in the same warm-up counts too). When a rating brings
`lapses` to a multiple of `LEECH_LAPSES = 6`, the card is paused in the same transaction:
`suspended_at = now`. A paused card is never due: it is left out of tonight's plan, the due counts, the
review queue and the rest of the current warm-up (it does not return by BR-23). The response to that
rating carries `paused`. "Bring it back" clears `suspended_at` and sets `due_at` to now; its FSRS
state and its lapse count stay, so it is paused again 6 lapses later. A card paused in tonight's warm-up
stays out of that warm-up after "Bring it back" (its step can be done already); it is due in Review
outside the session only.

**Review outside the session** (extends BR-20 and BR-22; no new rule number).

- Queue: the learner's cards that are due by the end of the study day (the same `until` the session
  uses), not paused and still visible, oldest due first then lowest stability, optionally for one topic.
- No new cards. A card not yet introduced appears only in the library, as "Not started".
- The rating core is the warm-up's: same scheduler, same lapse and repetition counts, one `srs_reviews`
  row with `session_id NULL`. An Again gives a 1-day interval, so the card leaves the queue; there is no
  same-day return outside the warm-up (D81).
- The learner may go on past 40 cards in one night; the cap of AC-04.5 limits what the session plans,
  not what the learner chooses to do (D80).
- Tonight's warm-up: a session's card that was rated outside the session after the session started
  counts as rated in the warm-up (`load_warm_up` reads reviews with that session id or, for the
  session's cards, with `session_id NULL` and `reviewed_at ≥ started_at`). An Again given outside is
  therefore the card's first warm-up rating and the card returns once at the end of the warm-up (BR-23).
  Before a session starts, rated cards are simply no longer due. This extends D43.
- It does not finish a session and does not count for the streak (BR-19 unchanged).

**L8 empty states** (a screen rule; no row of its own in `business-rules.md`).
Review with a topic and nothing due there: `suggestion` is the topic with the most due cards, ties in
pack order. Nothing due anywhere: `suggestion` is null and `next_due_days` is the number of days to the
next due card (null when the learner has no cards). Library with an unknown topic in the URL: the web
shows the same empty state and suggests the first topic.

**Library state of a word.** `new`: no card. `paused`: `suspended_at` set. `due`: due by the end of
the study day. `learning`: the rest, including a card introduced by a session and not rated yet (it is
not in the review queue, which takes rated cards only). `strength` is the SPEC-003
`strength(interval days)`, with the interval taken from the kept FSRS stability (at retention 0.9 they
are equal), so "Bring it back" does not change it; null until the first rating. `next_review_days` counts study days from the
end of tonight (0 when due) and is null for `new`, `paused` and unrated cards. Words of
levels below the start level are listed and stay `new` because BR-25 never introduces them (D84).

State of a card (new parts in this spec are the two pause edges):

```mermaid
stateDiagram-v2
  [*] --> active: introduced by a session
  active --> active: rated (warm-up or outside)
  active --> paused: an Again makes lapses a multiple of 6
  paused --> active: Bring it back (due today)
```

Idempotency and concurrency:

- Rating: the client-generated review id is the primary key, as in the warm-up. A replay with the same
  card and rating returns the current queue (and `paused` again when that review is the one that paused
  the card, known by `suspended_at = reviewed_at`); the same id with other values is
  `409 review_conflict`. The card row is locked `FOR UPDATE`; a second tab that rates the same card with
  a new id finds it not due and gets `409 card_not_due`.
- Resume is idempotent: an active card is returned as it is.
- Bounds: library reads are bounded by the pack (one card per word, cap 300); the queue returns 10
  cards; every read is by `user_id`.

### AI and prompts

None.

### UI

Route: `/learn/phrases/` (new, static page) with `?mode=review|library` and `?topic=<name>`; default
mode is Review when something is due, else Library. `SubNav` gains the Phrases chip between Tenses and
Practice (the board order).

1280 px (`Phrases`): title and count line; a two-part switch "Review N" and "Library" (tabs); the topic
chips, "All topics" first; then the mode's panel. Review: one `ReviewCard` with `RatingButtons`, the
phone rating style at both widths (D52), a "N left" line. Library: a grid of word cards: topic and
source on the top line, term with part of speech, Vietnamese meaning (`lang="vi"`), example, and a
state line (strength pips with text, "Due today", "Not started", or "Paused" with "Bring it back").

390 px: the review card follows `Phone-Phrases` without the session header, with the ratings docked
above the TabBar. The library on a phone has no board (gap G7): one column of the same cards, chips in
one scrolling row, the switch full width (D83).

States: loading skeletons; error with retry; empty pack (production today); nothing due (line with the
next due day and a link to the library); L8 empty topic with the suggested topic as a button; rating
save error and `409` notice (existing `phrases.review.*` keys); leech notice in place of the next card,
in Review and in the session warm-up, with "Continue" and "See it in the library"; "Bring it back"
pending and done.

Existing keys reused unchanged: `phrases.review.*`. New keys:

| Key | English |
| --- | --- |
| `common.nav.phrases` | Phrases |
| `common.title.phrases` | Phrases · {product.name} |
| `phrases.title` | Phrases |
| `phrases.count.one` / `.other` | {total} word · {started} started / {total} words · {started} started |
| `phrases.mode.label` | Mode |
| `phrases.mode.review` | Review {count} |
| `phrases.mode.library` | Library |
| `phrases.topic.label` | Topic |
| `phrases.topic.all` | All topics |
| `phrases.queue.left.one` / `.other` | {count} left |
| `phrases.queue.done` | All caught up. |
| `phrases.queue.next.one` / `.other` | Next review in {days} day / Next review in {days} days |
| `phrases.queue.noCards` | Words show up here after your first session. |
| `phrases.queue.toLibrary` | Browse the library |
| `phrases.empty.topicDue` | Nothing due in {topic}. Try {other}. |
| `phrases.empty.topic` | No words in {topic} yet. Try {other}. |
| `phrases.empty.pack` | No words yet. |
| `phrases.word.source.starter` | Starter |
| `phrases.word.state.new` | Not started |
| `phrases.word.state.due` | Due today |
| `phrases.word.state.next.one` / `.other` | Next review in {days} day / Next review in {days} days |
| `phrases.word.state.paused` | Paused |
| `phrases.word.strength` | Strength {level} of 5 |
| `phrases.word.resume` | Bring it back |
| `phrases.word.resumed` | {term} is back. It is due today. |
| `phrases.leech.title` | This one keeps slipping. |
| `phrases.leech.body` | We paused {term} after {lapses} misses. Bring it back from the library when you are ready. |
| `phrases.leech.continue` | Continue |
| `phrases.leech.library` | See it in the library |

The chip label key follows the existing `SubNav` chip keys in `en.json` (`common.nav.phrases`); the page
title and the switch's accessible name have their own keys.

## Test plan

| Level | File | Covers |
| --- | --- | --- |
| Unit (pure) | `tests/phrases/test_leech.py` | Pause at 6, 12, 18 lapses and not between; a first-sight Again is not a lapse; word state from card fields; suggestion choice |
| Property (Hypothesis) | same file | For any rating sequence: `suspended_at` is set exactly when the last rating was a lapse that made `lapses` a multiple of 6; a paused card is in no queue; resume then 6 more lapses pauses again; `lapses` never decreases |
| API | `tests/phrases/test_library.py` | Counts, topics with due counts, states, pack order, BR-14 visibility, source, A1 words stay `new`, cap and `more` |
| API | `tests/phrases/test_review_outside.py` | Queue order and batch; topic filter; no new cards; rating updates the card and writes a review with no session; replay; `review_conflict`; `card_not_due`; other learner 404; L8 suggestion and `next_due_days`; going past 40 |
| API | `tests/phrases/test_leech.py` | Pause from a warm-up and from outside; `paused` in both responses and on replay; paused card leaves the warm-up and Today's count; resume; resume twice |
| API | `tests/study/test_review.py` | A card rated outside after the session started leaves the warm-up and is in the summary; one rated before the start is not planned |
| API | `tests/phrases/test_queries.py`, `tests/study/test_queries.py` | Statement budgets below |
| API | `tests/account/test_export.py`, `test_deletion.py` | `suspended_at` in the export; cascade unchanged |
| Migration | existing upgrade and downgrade check | Downgrade with paused cards |
| e2e, 390 and 1280, axe, screenshots | `AC-04.4-topic-filter`, `AC-04.3-review-outside-session` (also a second context for X6), `L7-leech-paused`, `L8-empty-topic` | One file per ID in `tests/e2e/`; one case at 320 px for X11 |

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Fixed statement counts, as tests: `LIBRARY_STATEMENTS ≤ 8` (visible words 1, the learner's cards 1, plus auth, settings and catalog), `QUEUE_STATEMENTS ≤ 10`, `RATE_STATEMENTS ≤ 13`, `RESUME_STATEMENTS ≤ 8`, `REVIEW_STATEMENTS` (warm-up) stays 12, `TODAY_STATEMENTS` unchanged: the due reads gain a filter, not a query. None grows with cards or reviews. Measured at the API build: library 7, queue 8 (7 when empty), rating 11, resume 7, warm-up review 12, Today 21 of 27 |
| NFR-03 responsive | Phone-first from 360 px; chips and rating buttons at least 44 px, docked ratings 52 px; grid from the desktop breakpoint; e2e at 390 and 1280, one case at 320 |
| NFR-04 accessibility | The switch is a tab list; chips are buttons with `aria-pressed`; strength has a text label; Vietnamese text has `lang="vi"`; the leech notice is a heading that takes focus; the resume result is announced in the live region |
| NFR-05 privacy | No new learner text is stored ("Type it first" stays in the browser, D54). `suspended_at` is added to the export |
| NFR-06 cost | No dependency, no paid service |
| NFR-08 security | Every repo function takes `user_id`; cross-user tests on the four routes; the card must be due and owned before a rating is accepted |

Revisit with pack v0.2: pairs add an `item_kind` value and a second card layout with no schema change;
past 300 visible items the library needs paging and a server-side topic filter.

## Alternatives considered

| Decision | Chosen | Alternative | Complexity | Risk | Why not the alternative |
| --- | --- | --- | --- | --- | --- |
| Review outside the session | Stateless queue over due cards | A second kind of `study_sessions` row | Low vs medium | No fixed "N of M" count | A session row adds resume, expiry and counting rules for something that is only "rate what is due"; SPEC-007 adds the quick session if the habit needs one |
| Pause storage | `suspended_at` on the card | A `state` value · a `leeches` table | Low | Low | `state` is the FSRS state and must stay the scheduler's; a table adds a join to every due read |
| When to pause again | Every 6th lapse | Reset `lapses` on resume · never again | Low | Low | Resetting loses history the progress screens will want; never again makes "Bring it back" a way to switch the rule off |
| Outside ratings and the warm-up | They count for tonight's warm-up | Ignore them (the card is asked again) · block the page while a session is open | Low | Low | Asking the same card twice in an hour is noise; blocking the library during a session is hostile |
| New words from the library | Not in P1 | "Start this word" under the daily cap | Low vs medium | Learners cannot choose what to learn first | It needs cap accounting shared with the planner and has no board; revisit with pairs |
| Library filter | In the browser from one response | A request per topic | Low | Payload grows with the pack | 96 rows today; the cap and `more` mark the point to change |
| Day helpers | Pure functions in `app/core` | `phrases` imports `study` · due means `due_at ≤ now` | Low | Low | The first reverses the module direction; the second makes Phrases and Today disagree on what is due tonight |

## Rollout

- Order: API PR (migration, four routes, `WarmUpOut.paused`, `openapi.json`), then the web PR. The API
  change is additive for the merged web: an unknown `paused` field is ignored, so a paused card simply
  leaves the warm-up until the web PR shows the notice.
- Rollback: revert the web PR. Reverting the API PR needs the migration downgrade, which un-pauses cards.
- Docs in the same PRs: `business-rules.md` (BR-33 built; BR-20, BR-22 and BR-23 rows mention the
  outside review), `database-design.md` (`suspended_at`, trade-off row), `system-design-build.md`,
  `p1-self-study-plan.md` (slice row), `import-notes.md` (D76 to D85).

Import-notes rows to add (next free D76):

| # | Topic | Conflict or gap | P1 ships |
| --- | --- | --- | --- |
| D76 | Library content | `Phrases` board: "186 phrases and words · 41 from your fixes", pair cards, sources "Your correction", "Teacher", "Levels · B1" | 96 single words, source "Starter" only; the count line is "{total} words · {started} started" |
| D77 | Topic names | AC-04.4 lists six topics; the board lists situations; the pack has 12 other topic names, two pairs of them near duplicates | The pack's 12 topics as chips, in pack order |
| D78 | L7 note suggestion | L7: suggest rewriting the card as a notebook note; F-16 Notebook is in no roadmap row (D23) | The card is paused and can be brought back; no note prompt |
| D79 | Leech count | L7: "after 6 lapses"; nothing on what happens next or on an Again inside one warm-up | Every 6th lapse pauses; an Again on a card that returns in the same warm-up counts as a lapse |
| D80 | Review outside the session | AC-04.5 caps reviews at 40 a night; AC-01.8 counts sessions | Due cards only, no new cards, batches of 10 with no nightly cap; it does not count for the streak |
| D81 | Again outside the session | BR-23: an Again returns once in the same warm-up | Outside the session the card is due the next day and does not return |
| D82 | L8 "nearest topic" | L8 does not define it | The topic with the most due cards; if nothing is due anywhere, the day of the next review |
| D83 | Library on a phone | Only the desktop `Phrases` board has the library; `Phone-Phrases` is the review card (G7) | One column of the desktop cards, chips in a scrolling row, a full-width switch |
| D84 | Words below the start level | BR-25: levels below A2 are never introduced; D44 hides A1 tense units | A1 words are listed in the library and stay "Not started" |
| D85 | Outside ratings and tonight's warm-up | D43 covers cards rated before a restart | A session card rated outside after the session started counts as rated in the warm-up |

## Risks and open questions

| # | Question | Recommended answer | Owner | Due |
| --- | --- | --- | --- | --- |
| Q1 | Should a review outside the session count for the streak or the weekly count (D80)? | No in P1; SPEC-007 decides it together with Quick 5 | Product Owner | SPEC-007 |
| Q2 | May the learner review more than 40 cards in a night outside the session (D80)? | Yes; the cap protects the plan, not the learner's own choice | Product Owner | Review of this spec |
| Q3 | Should the library let the learner start a word (new card) by hand? | Not in P1; revisit with pairs in pack v0.2 | Product Owner | Pack v0.2 |
| Q4 | An Again on a returning card counts as a second lapse the same night, so a card can be paused after 3 bad nights (D79) | Accept for P1 and watch the paused count in the beta; the alternative is one lapse per study day | Product Owner | P1 gate |
| Q5 | L7 without the notebook (D78): is pause plus "Bring it back" enough? | Yes; add the note prompt when F-16 gets a roadmap row | Product Owner | F-16 planning |
| Q6 | A1 words shown but never introduced (D84) | Show them; hiding them leaves 16 words invisible. Revisit when F-15 places learners | Product Owner | SPEC for F-15 |
| Q7 | Two pairs of near-duplicate topic names in the pack (D77) | Merge or rename in pack v0.2; no code change needed | Content lead | Pack v0.2 |
| Q8 | The phone library, the leech notice and the empty states have no board (G7) | Build from tokens and existing components; designer reviews the web PR screenshots | Product Designer | Web PR |
| Q9 | Production shows "No words yet" until pack rows are approved (BR-14, D30) | Approve the A2 and B1 words before the gate | Content lead | Before the gate |
| Q10 | Review outside loads every due card of the learner to count topics and pick the batch | Accept: bounded by the pack (one card per word, 96 today); page it with the library past 300 visible items | Tech Lead | Pack v0.2 |
| Q11 | On a 25-hour DST day an Again can stay due until the day ends, and "days to the next review" can be off by one near the change | Accept: whole-day intervals and the 04:00 day make it rare and harmless; revisit if a learner zone with DST joins the beta | Tech Lead | P1 gate |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-29 | Draft for the P1 build |
| 2026-11-29 | API build: real names (`all_words(db, catalog, limit)`, no topic argument on `word_ids`; migration `0044` after `0043`; `WordState` inline); `WarmUpOut.paused` optional so the current web compiles; resume sets `due_at` to now; library fields of an unrated card; an Again outside during an open session returns once in its warm-up; `RESUME_STATEMENTS` and the measured statement counts |
| 2026-11-29 | Review fixes: a warm-up rating re-checks the card after its lock (a rating outside meanwhile is `409 card_not_in_queue`); an outside rating finds its review id after the lock (two posts of one id both succeed); a card paused in tonight's warm-up stays out of it after resume; strength comes from the kept stability; Q10 and Q11 |
| 2026-11-29 | Web build: keys `common.nav.phrases`, `common.title.phrases`, `phrases.mode.label`; shared `Chips` and `Tabs` components; `ReviewCard` shows "{count} left · {topic}" outside the session and Again with its real interval (D101); the default mode is decided once per page open; an empty Review offers "Browse the library" docked on a phone; the e2e seed helper takes a lapse count; D98 to D102 |
| 2026-11-29 | Review fixes (web): the mode switch is the shared `Tabs` component; focus stays on the tab or chip when a queue first loads; "Bring it back" waits while any resume is pending; in the warm-up "See it in the library" goes through the leave dialog; on a phone the switch and chips stay pinned; the revealed answer clears the docked ratings; `/learn/phrases/` and `/learn/practice/` are return routes after sign-in; D103 |
