---
title: P1 Self-study loop — slicing plan
type: architecture
status: Draft
owner: Tech Lead
related: [F-01, F-04, F-05, F-13, US-01, US-04, US-05, US-11, S01, S05, S06, S15, NFR-01, NFR-03, NFR-04, NFR-05, ADR-008, ADR-009, ADR-010, ADR-015, ADR-016, SPEC-002, SPEC-003]
updated: 2026-11-29
---

# P1 Self-study loop — slicing plan

Roadmap row: "Today session with the session bar, Tense path with the unlock rule · Words and phrases by
topic with spaced review; Practice sets by topic. Gate: 5 sessions a week for 2 weeks." No AI call in P1.

Repo state read for this plan: `main` at `8f498c0` (P0 merged, canvas v49 merged in #11). Canvas v50
(PR #16, branch `docs/design-v50-p1-phone`, open) adds `Phone-Tenses`, `Phone-Practice`, `Phone-Progress`,
`Phone-Journal`, moves Tenses onto the shared `Lesson` component and retargets the TabBar (Learn opens
Tenses, Progress opens the Progress overview). Checked on the branch, not assumed.

## 1. Requirements in scope

| Feature | Story and AC | Scenarios (priority) | Screens |
| --- | --- | --- | --- |
| F-01 Evening session | US-01: AC-01.1, 01.2 (steps 1 and 2; step 3 is P2), 01.3, 01.4, 01.5, 01.7, 01.8 | T1, T2, T3, T7 (P0); T4, T5, T8 (P1); T6, T9 (P2, deferred) | S01 |
| F-04 Words and phrases | US-04: AC-04.2 (source), 04.3, 04.4, 04.5; AC-04.1 only when the pack has pairs | L7, L8 (P1); L9 (P2, deferred) | S06 |
| F-05 Tense path | US-05: AC-05.1, 05.2 (practice half; real-use half needs P2), 05.3 | L5 (P1); L4 (P0, shown as "what is missing"); L6 (P2, deferred) | S05 |
| F-13 Practice sets | US-11: AC-11.1, 11.3 (three of five types), 11.4, 11.5; AC-11.2 from practice misses only | L10 (P0, rule check half) | S15 |
| Cross-cutting | NFR-01, 03, 04, 05 | X6, X7, X9, X11 (P1); X10, X12 (P0) | all |

Out of P1 by the roadmap: F-02, F-03, F-06, F-07 (P2), F-08 (P4), F-09, F-17 (P3). **F-15 Levels (S16) and
F-16 Notebook (S17) are in no roadmap row** (open question D23); P1 uses the start level A2 (AC-12.3) as a
constant.

## 2. What the seed pack really contains (and what that blocks)

| Need | Pack v0.1.0 | Effect on P1 | Decision |
| --- | --- | --- | --- |
| Phrase pairs casual ↔ client-safe (AC-04.1, `Phone-Phrases` board) | None. 96 single words (`term`, `meaning_vi`, `example`, `collocations`, `register`), 12 topics | Cards are words only | Card table is generic (`item_kind`, `item_id`); pairs arrive with pack v0.2 without a schema change. D24 |
| Six word topics of AC-04.4 | 12 other topics (conflict C7) | Topic filter | Show the pack's topics; C7 stays open |
| Tense unit in 4 steps (AC-05.1) | `goal`, `rule_en`, `rule_vi`, `form`, `examples`, `common_mistakes`, `practice_ids`, `use_in_real_writing` | Steps are mapped: 1 Concept = goal + rule + form; 2 Dev examples = examples + common mistakes; 3 Guided practice = the unit's items; 4 Use it for real = the prompt | D25 |
| Teammate vs client pairs for `Lesson` | None on units | `Lesson` shows the pairs block only when a unit carries pairs; examples list otherwise | D25 |
| Guided practice of ~7 items (`Phone-Tenses`: "Practise this · 7 questions") | 1 to 3 items per unit (31 units have 1) | "80%" on 1 item is pass or fail | The step uses what exists; the count on the button is real. D26 |
| `rewrite` items graded by AI (`ai_rubric`, 28 of 79) | Reference answers only | No AI in P1 | Normalised match against `answer` + `accept`; otherwise the learner compares with the sample and marks it (the `Exercises` board's "AI unavailable" path). D27 |
| Practice sets by work topic (AC-11.1) | Items carry `unit_id`, `level`, `type`; no topic tag | Six named sets cannot be built | P1 sets are one per level ("B1"), plus "Missed in practice". D28, refined by D67 |
| Five question types (AC-11.3) | `choose`, `fill`, `rewrite` | "Say it to a client" needs AI; "Vietnamese → English" has no items | Three types in P1. D28 |
| English definitions for learners with `explanation_lang = en` | `meaning_vi`, `explain_vi`, `rule_vi` only; `rule_en` exists | Word cards and item explanations are Vietnamese only | Show Vietnamese with `lang="vi"`; units use `rule_en`. D29 |
| Approved content (BR-14) | Every item is `draft` | Production would serve nothing | The gate runs where drafts are allowed (local or staging) until expert review. D30 |

## 3. Slices

Each slice is one SPEC, one API PR and one web PR, shippable alone. Order puts a usable Today session first
and then adds one step per slice. The session plan lists only the steps whose module exists and has work
(AC-01.3), so the session grows without a rewrite.

| | SPEC-003 | SPEC-004 | SPEC-005 | SPEC-006 | SPEC-007 |
| --- | --- | --- | --- | --- | --- |
| **Name** | Today session and warm-up review | Tense path, lesson, guided practice, unlock | Practice sets | Phrases library and review outside the session | Habit: freezes, catch-up welcome, Quick 5, reminder |
| **Features, screens** | F-01, F-04 (review) · S01, S06 review card | F-05 · S05 (+ session step 2) | F-13 · S15 (+ session step 3, P1 stand-in) | F-04 (rest) · S06 library | F-01 (rest) · S01, `email.reminder` |
| **AC** | AC-01.1, 01.3, 01.4, 01.5, 01.8 (resume, weekly count, plain streak), AC-04.3, 04.5, 04.4 (words), 04.2 (source) | AC-05.1, 05.2 (practice half), 05.3, AC-01.2 (step 2) | AC-11.1 (P1 sets), 11.3 (3 types), 11.4, 11.5, 11.2 (practice misses) | AC-04.4 (topic filter), 04.2, 04.3 (setting used) | AC-01.7, 01.8 (freezes) |
| **Scenarios** | T1, T3 (P0); T4, X6, X7, X9, X11 (P1); X10, X12 | L4 (P0, missing-part line), L5 (P1), X10 | L10 (P0, listed variants), X6 | L7, L8 (P1) | T2, T7 (P0); T5, T8 (P1) |
| **API modules** | new `study`, new `phrases`; `account` (export), `content` (word reads) | new `tenses`, new `practice` (grading, attempts); `study` (step kind `tense`) | `practice` (sets, set runs); `study` (step kind `practice`) | `phrases` (library, standalone review, leech) | `study` (freezes, quick session); `emails` (template); `cli remind` |
| **Tables** | `study_sessions`, `srs_cards`, `srs_reviews` | `unit_progress`, `practice_attempts` | `practice_set_runs` | `srs_cards.suspended_at` | `study_reminders`; `study_sessions.kind` (freezes are derived, D86); stop by setting `reminder_time` to null through a signed link (SPEC-007) |
| **Web routes** | `/today/`, `/session/`, `/session/done/` | `/learn/tenses/`, session step 2; Learn tab and section chips appear | `/learn/practice/`, session step 3 | `/learn/phrases/` | `/today/` states, `/reminder/` (change or stop, no sign-in) |
| **Boards** | `Phone-Today`, `Main`, `Phone-Phrases`, `Phrases` (review card), `SessionBar`, `SessionDone`, `TabBar`, `Edge-Account` T1, T3 (all on `main`, v49) | `Phone-Tenses`, `Tenses`, `Lesson`, `Exercises`, `SubNav` (v50, PR #16) | `Phone-Practice`, `Practice`, `Exercises` (v50, PR #16) | `Phrases` (library), `Phone-Phrases` | `Edge-Account` T2, T3, T5; `Emails` (reminder) |
| **Depends on** | P0 only | SPEC-003; **web: PR #16 merged** | SPEC-004 (grading); **web: PR #16 merged** | SPEC-003; web: section chips from SPEC-004 | SPEC-003; ADR-010 or a manual schedule for the reminder |
| **Main risks** | Content is words only; FSRS preview must equal the real schedule; time zone and 04:00 day | 1 to 3 items per unit; real-use half of the unlock rule has no source until P2 | No topic tags; three of five types | No phone library board | No schedule exists before deploy; freeze earning rule is undefined |
| **Deferred to P2+** | Step 3 messages or journal, "errors fixed" in the summary, "This week" and "From your teacher" cards, role-play step, T6, T9 | Real-use detection, 7-day fallback prompt check, L6 test-out, mastery % | "From your mistakes" from AI issues and teacher comments, types 4 and 5, AI grading of `rewrite` | Pairs, own corrections, teacher phrases, L9, card retirement | Push notifications (P4) |

Session composition by slice (always the same order, ADR-016 D2):

| After | Steps in tonight's plan |
| --- | --- |
| SPEC-003 | 1 Warm-up |
| SPEC-004 | 1 Warm-up · 2 Tense step |
| SPEC-005 | 1 Warm-up · 2 Tense step · 3 Practice (stand-in for "Today's messages or journal" until P2; D31) |
| P2 | Step 3 becomes messages or journal (AC-01.6); practice stays in Learn |

The 2-week gate can start after SPEC-003 but is fair only after SPEC-005 (three steps) and SPEC-007
(reminder). Recommended gate start: SPEC-005 merged.

## 4. Design coverage

| Screen or state | Board | Where | Verdict |
| --- | --- | --- | --- |
| S01 Today phone and desktop | `Phone-Today`, `Main` | main (v49) | Covered |
| S01 Session done, leave dialog | `SessionDone` | main | Covered. Copy conflict: "Answers from this session are not saved yet" vs T1 "saved per step" (D32) |
| Session bar (desktop), in-session header (phone) | `SessionBar`, `Phone-Phrases` header | main | Covered. Bar is fixed at "of 3"; P1 shows the real count |
| S06 review card | `Phone-Phrases`, `Phrases` | main | Covered for pairs. **Gap G1:** no card layout for a single word (term, part of speech, meaning, example, collocations) |
| Tab bar | `TabBar` | main (v50 retargets Learn and Progress) | Covered. P1 renders only sections that exist (P0 precedent) |
| T1 continue, T3 catch-up, T5 Quick 5 | `Edge-Account` | main | Covered as cards |
| S01 "nothing due" and "done for tonight" states on Today | none | none | **Gap G2:** not drawn. Wording by the UX writing rules |
| Session done for a warm-up-only session (second tile "Messages fixed", "Practise the 2 misses now") | `SessionDone` | main | **Gap G3:** tile and button belong to P2 and SPEC-005; P1 shows "This week" in the tile and no button |
| Strength pips (1 to 5) on Session done | `SessionDone` | main | **Gap G4:** no rule in the docs; SPEC-003 defines one from the next interval |
| S05 Tenses phone and desktop, Lesson | `Phone-Tenses`, `Tenses`, `Lesson` | PR #16 | Covered once merged. **Gap G5:** guided practice and "Use it for real" steps are not drawn inside S05 (reuse `Exercises` cards); L5 "Let's look at it another way" has no board |
| S15 Practice phone and desktop, exercise cards | `Phone-Practice`, `Practice`, `Exercises` | PR #16 | Covered once merged. **Gap G6:** set finished and resume states not drawn |
| S06 library on a phone | none | none | **Gap G7:** only the desktop `Phrases` board has the library; L7 leech and L8 empty topic have no board |
| `email.reminder`, change or stop page (T8) | `Emails` (reminder) | main | Email covered. **Gap G8:** the no-sign-in page is not drawn |
| Loading and error states for S01, S05, S06, S15 | `States` covers S02 and S03 only | main | **Gap G9:** reuse the P0 skeleton and `Status` patterns |

Blocking: none for SPEC-003 (every board it needs is on `main`; G1 to G4 and G9 are handled by a stated
rule and flagged for the designer). SPEC-004 and SPEC-005 web PRs are blocked until PR #16 is merged; their
API PRs are not.

Shared web components to plan once: `Lesson` (SPEC-004; full on Tenses, compact on Today as "Tonight's
pattern"; one component with a `compact` prop, as on the board), `SubNav` section chips (SPEC-004),
`SessionHeader` and `SessionBar`, `ProgressBar`, `Segmented`, `DockedAction` (SPEC-003), exercise cards
(SPEC-004, reused by SPEC-005).

## 5. Decisions and ADRs

| Decision | Options | Chosen | Why | Where |
| --- | --- | --- | --- | --- |
| Scheduler | FSRS via `fsrs` (py-fsrs 6.x, MIT, one small dependency) · hand-written SM-2 · Leitner boxes | FSRS in the API | AC-04.3 names FSRS and its four ratings; a maintained library beats own maths; runs in the request (microseconds) | ADR-016 D1 (supersedes parked ADR-005, which chose `ts-fsrs` for a stack ADR-008 replaced) |
| Where session state lives | Server rows · browser storage · derived from activity | Server row per session, steps as JSONB | T1 resume on any device, X6 "sessions are server state", T7 reminder check, habit metric | ADR-016 D2 |
| "Today" | UTC day · device day · learner zone with a 04:00 cut | `study_day = (now in settings.timezone − 4 h).date()`, fixed on the session at creation | AC-01.8, X7 | ADR-016 D3 |
| Step content of a session | Snapshot at start · recompute on every read | Snapshot (card ids in the step) | Stable "2 / 6", safe resume, idempotent retries | ADR-016 D2 |
| Review write | Server-generated id · client-generated `id` | Client UUID, insert once | Retry and double tap cannot schedule twice | SPEC-003 |
| Modules | One `learning` module · one module per feature | `study`, `phrases`, then `tenses`, `practice` | Matches the planned list; one direction `study → phrases, tenses, practice → content` | SPEC-003; `high-level-architecture.md` row renamed `session` → `study` (the name `sessions` is taken by auth) |

**ADR needed: one.** ADR-016 "Study session state on the server and FSRS scheduling in the API" ([ADR-016](../adr/ADR-016-study-session-and-fsrs.md)). Nothing else in P1 is architectural: the unlock rule
and the practice engine are spec-level; the reminder schedule waits for ADR-010.

## 6. New business rules (BR-16 onward)

| # | Rule | Value | Source | Enforced in | Slice |
| --- | --- | --- | --- | --- | --- |
| BR-16 | Study day | Learner zone, day ends at 04:00 local; fixed on the session at creation | AC-01.8, X7 | `study.service.study_day` | 003 |
| BR-17 | One active session | At most one per learner; resumable while its study day is today; older ones expire | AC-01.8, T1 | `study.service`, partial unique index | 003 |
| BR-18 | Session plan | Fixed order warm-up → tense → practice (P2: messages or journal); a step with nothing to do is left out; the estimate is the sum of the steps | AC-01.2, AC-01.3, deep-dive F-01 | `study.service.plan` | 003 to 005 |
| BR-19 | A session counts | Finished with at least one step done; all steps skipped does not count; one count per study day | AC-01.8, deep-dive F-01 (differs: D33) | `study.service` | 003 |
| BR-20 | Spaced review | FSRS, ratings Again, Hard, Good, Easy; desired retention 0.9; whole-day intervals; no fuzz | AC-04.3 | `phrases.scheduler` | 003 |
| BR-21 | New cards a day | `user_settings.new_phrases_per_day` (default 10) per study day; none while more than 40 are due | AC-04.3, T3 | `phrases.service.build_queue` | 003 |
| BR-22 | Overdue cap | 40 reviews a night, oldest due first, then weakest (lowest stability); the rest stay due | AC-04.5, T3 | `phrases.service.build_queue` | 003 |
| BR-23 | Again in a warm-up | The card comes back once at the end of the same warm-up; its second rating ends it for tonight | `Phone-Phrases` ("Again · today") | `phrases.service.remaining` | 003 |
| BR-24 | Card direction | First sight: English → meaning; after that: meaning → English | Deep-dive F-04 Decision 2 | `phrases.service` | 003 |
| BR-25 | New-card order | Start level (A2) first, then higher levels; levels below are not introduced | AC-12.3, L11 | `phrases.service.build_queue` | 003 |
| BR-26 | Streak and weekly count | Streak = consecutive counted study days ending today or yesterday; week = Monday to Sunday in the learner zone | AC-01.8 (week shape: D34) | `study.service.habit` | 003 |
| BR-27 | Tense steps | Concept, Dev examples, Guided practice, Use it for real, in order; done units stay open | AC-05.1, AC-05.3 | `tenses.service` | 004 |
| BR-28 | Unit unlock in P1 | Guided practice ≥ 80% opens the next unit; the real-use half is recorded as missing and enforced from P2 | AC-05.2 (D35) | `tenses.service` | 004 |
| BR-29 | Grading without AI | `choose`, `fill`: `exact_normalised` over `answer` + `accept`. `rewrite`: the same match is right; otherwise the learner compares with the sample and marks it, stored as `graded_by = self` | Content pack, `Exercises` board | `practice.grading` | 004 |
| BR-30 | Practice set | One set per level when its pool has 7 or more items; 7 to 10 questions, types rotate, resumes where it stopped; a set is done, never passed or failed | AC-11.1 (D67), AC-11.3, AC-11.5 | `practice.service` | 005 |
| BR-31 | Missed in practice | A wrong first try returns once before the set ends; questions whose latest first try was wrong form the first set | AC-11.2 (D68), AC-11.4 (D71) | `practice.service` | 005 |
| BR-32 | Session practice step | Step 3 is a 7-question set: the missed set when it has 3 or more, else the level set of the current tense unit | AC-01.2 (D31, D73) | `study.service`, `practice.service` | 005 |
| BR-33 | Leech | Every 6th lapse pauses the card; "Bring it back" makes it due today and keeps its history; no note prompt in P1 (D78) | L7 | `phrases.service` | 006 |
| BR-34 | Streak freeze | Up to 2 held; a freeze covers one missed day automatically; earned 1 per 5 full sessions; derived by replaying counted days, not stored (D86) | AC-01.8, T2 (earning rule: D36) | `study.service` | 007 |
| BR-35 | Reminder | Sent at the chosen time only if no session was started that study day; never more than one a day | AC-01.7, T7 | `study.service`, `cli remind` | 007 |
| BR-36 | Quick 5 | One warm-up step of up to 10 cards; a light day keeps the streak and the weekly count, earns no freeze progress | T5 (D87, D88) | `study.service` | 007 |
| BR-37 | Reminder link | A signed 30-day link opens a page where one button changes the time or stops reminders, no sign-in | T8 (D90, D93) | `account.service` | 007 |

The "Planned" rows of `business-rules.md` for session resume, new phrases per day and overdue reviews move
to "Built" with SPEC-003; streak (freezes), unit unlock and level up stay planned.

## 7. Rows for the architecture docs (added in the PR that builds them)

`docs/architecture/database-design.md` › Entities (SPEC-003):

| Table | Purpose | Key columns | Indexes and constraints |
| --- | --- | --- | --- |
| `study_sessions` | One evening session (AC-01.8) | `user_id`, `study_day`, `minutes`, `status`, `steps JSONB`, `started_at`, `finished_at` | Unique partial index on `user_id` where `status = 'active'`; `(user_id, study_day)`; `CHECK` on `status`, `minutes` |
| `srs_cards` | A learner's card for one content item, with FSRS state | `user_id`, `item_kind`, `item_id`, `introduced_on`, `due_at`, `state`, `step`, `stability`, `difficulty`, `last_review_at`, `reps`, `lapses` | `UNIQUE(user_id, item_kind, item_id)`; `(user_id, due_at)`; `(user_id, introduced_on)` |
| `srs_reviews` | Review log, one row per rating | `user_id`, `card_id`, `session_id`, `rating`, `reviewed_at`, `due_before`, `due_after`, `state_before` | `(card_id)`, `(session_id)`, `(user_id, reviewed_at)`; `CHECK rating BETWEEN 1 AND 4` |

ER lines: `users ||--o{ study_sessions`, `users ||--o{ srs_cards`, `srs_cards ||--o{ srs_reviews`,
`study_sessions ||--o{ srs_reviews`. Retention: all three live until account purge (cascade). Trade-off rows:
"Session steps as JSONB on the session, instead of a steps table: read and written together, at most four;
revisit when a step needs its own query" and "`srs_cards.item_id` without a foreign key, instead of one
table per item kind: content ids never change or disappear (loader refuses drops); revisit if a second pack
can be loaded".

`docs/architecture/system-design-build.md`:

| Section | Row |
| --- | --- |
| Requirements | Functional (P1): evening session with resume, spaced review of words (US-01, US-04, SPEC-003) |
| Request path | Second diagram: `GET /api/study/today` → `POST /api/study/sessions` → `GET …/warm-up` → `POST …/warm-up/reviews` (lock card, FSRS, insert review) → `POST …/steps/1/complete` |
| API conventions | Idempotency: a write that schedules something takes a client-generated `id`; a repeat returns the first result. State conflicts are `409` with a stable code; the web refetches |
| Web conventions | In-session routes have no tab bar; the session header (phone) or session bar (from 761 px) replaces it |
| Reliability and scale | "Two tabs or devices in one session: row lock on the session and the card; stale writes get `409`" · "10x users: the queue is one indexed range scan per learner; revisit FSRS parameter optimisation at 1,000 reviews per learner" |
| Background work | SPEC-007 adds `cli remind` |

`docs/architecture/high-level-architecture.md` › Domain modules: `study` (session plan, habit) and `phrases`
(cards, FSRS) become Built with SPEC-003; `session` is renamed `study`.

## 8. Open product questions

Rows D23 to D39 in [`../_meta/import-notes.md`](../_meta/import-notes.md); the build follows their "P1 ships" text.

## 9. Scale, reliability and what to revisit

- Load: one learner now, a few hundred later. A warm-up is at most 40 reviews; each is one short
  transaction on one connection (ADR-009). Today is five indexed reads.
- Free-tier limits: a learner with all 96 words adds 96 card rows and about 15 review rows a night; 300
  learners for a year stay under 2 million small rows, far below 400 MB (ADR-009 revisit point).
- Cold start (NFR-01): `fsrs` is pure Python with one dependency; import cost is measured in the API PR.
- Revisit at 10x: per-learner FSRS parameter optimisation (needs the `fsrs[optimizer]` extra with torch,
  too heavy for Lambda: run offline), interval fuzz to spread load, a steps table if steps need queries,
  a second content pack (card ids would need the pack in the key).

## 10. Build status and the P1 gate

All five slices are merged to `main` as of 2026-11-29. Every spec is "In review" until the owner signs it off.

| Slice | Spec | API | Web |
| --- | --- | --- | --- |
| Today session and warm-up | SPEC-003 | #18 | #20 |
| Tense path | SPEC-004 | #21 | #24 |
| Practice sets | SPEC-005 | #28 | #31 |
| Phrases library | SPEC-006 | #30 | #33 |
| Habit | SPEC-007 | #32 | #35 |

The gate (5 full sessions a week for 2 weeks) has not started. It needs, in order:

1. A deployed environment where drafts are allowed (staging), because every pack item is still `draft` (D30). Production serves an empty library and no sets until content is approved (BR-14).
2. A scheduler that runs `python -m app.cli remind` every 15 minutes, and `REMINDER_LINK_KEY` set there (see [`../runbooks/reminders.md`](../runbooks/reminders.md)).
3. Owner sign-off of SPEC-003 to SPEC-007 and of the open product rows in [`../_meta/import-notes.md`](../_meta/import-notes.md), first D95 (no "Nothing due tonight" night while a set is available) and D107 (Quick 5 restart after the daily cap is raised).

Deploying is an owner step and is out of scope for the build agents.
