---
id: SPEC-005
title: F-13 Practice sets and the session practice step — tech spec
type: spec
status: In review
owner: Tech Lead
reviewers: [CY]
related: [F-13, F-01, US-11, US-01, AC-11.1, AC-11.2, AC-11.3, AC-11.4, AC-11.5, AC-01.2, AC-01.3, AC-01.5, S15, S01, NFR-01, NFR-03, NFR-04, NFR-05, NFR-06, NFR-08, ADR-008, ADR-009, ADR-015, ADR-016, SPEC-003, SPEC-004]
updated: 2026-11-29
---

# SPEC-005 F-13 Practice sets and the session practice step — tech spec

## Summary

Third slice of P1. Learn › Practice (S15) lists short practice sets and runs one of them. A set is a
`practice_runs` row of a new kind `set`, answered and graded through the routes SPEC-004 built (BR-29).
Two things are new in a set run: a question the learner misses comes back once before the set ends
(AC-11.4), and a set never passes or fails, it is simply done. "Missed in practice" is the P1 form of
"From your mistakes" and is always first. The evening session gains its third step, a 7-question set, by
adding a third step kind to the SPEC-003 plan. One migration, three new routes, no new module, no new
table, no AI call. No ADR: the choices here stay inside ADR-016 and the `practice` module of SPEC-004.

## Scope

| In scope | Out of scope |
| --- | --- |
| US-11: AC-11.2 (as "Missed in practice", D68), AC-11.3 (types the pack has, D69), AC-11.4, AC-11.5 | AC-11.1 sets by work topic and the tone, phrase and speaking skills: pack v0.2 (D67) |
| US-01: AC-01.2 (step 3 as a stand-in, D31), AC-01.3 and AC-01.5 for a three-step session | Mistakes taken from messages and the journal, "From your message on …": P2 |
| Scenarios L10 (P0), X6, X9, X10, X11, X12 | The two missing question types ("say it to a client", "Vietnamese to English"), AI grading: P2 |
| Screen S15 (`/learn/practice/`), the practice step inside `/session/`, the practice line on Today, the Practice chip, "Practise the misses now" on Session done | Levels, Phrases and Notebook chips. "Save to notebook" (F-16). Leeches (SPEC-006) |
| Export of the new column; purge by the existing cascade | A return of missed questions inside guided practice (unit runs keep BR-28) |

**Source of truth:** Feature registry row F-13 · PRD US-11, US-01 · Scenarios "Learning" L10 and "Cross"
X6 to X12 · Deep-dive F-13 · Content pack v0.1.0 (`practice.json`, `units.json`) · Canvas v50 on `main`:
`Phone-Practice`, `Practice`, `Exercises`, `SessionDone`, `SubNav`, `SessionBar` ·
`docs/architecture/p1-self-study-plan.md` (D28, D31) · SPEC-004 as built in PR #21 and PR #22.

**What the pack can and cannot support (v0.1.0).** 79 practice items in three types (24 `choose`,
27 `fill`, 28 `rewrite`). Items carry a level and a unit; they carry no topic. 96 words exist but no
practice item uses them, and there are no phrase pairs. Every row is `draft`, so production serves no set
at all until rows are approved (BR-14); preview and tests see everything.

| Level | Items | Tense / pattern | choose / fill / rewrite | Set in P1 |
| --- | --- | --- | --- | --- |
| A1 | 17 | 12 / 5 | 6 / 7 / 4 | yes, 10 questions |
| A2 | 16 | 11 / 5 | 6 / 6 / 4 | yes, 10 questions |
| B1 | 21 | 13 / 8 | 7 / 6 / 8 | yes, 10 questions |
| B2 | 18 | 11 / 7 | 4 / 7 / 7 | yes, 10 questions |
| C1 | 7 | 3 / 4 | 1 / 1 / 5 | yes, 7 questions, always the same 7 |

Split by level and unit kind (the D28 sketch), only 6 of the 10 pools reach 7 items and 17 items could
never be asked. One set per level reaches 7 everywhere and uses every item, so P1 ships that (D67).

## Requirements traceability

| AC / scenario | How this spec satisfies it | Test |
| --- | --- | --- |
| AC-11.1 | Partly: one set per level, each with its skills line and question count. Topic sets wait for the pack (D67) | `tests/practice/test_sets.py`, e2e `AC-11.2-missed-first` (list) |
| AC-11.2 | "Missed in practice" is the first card and the default action whenever it has a question (BR-31) | `test_missed.py`, e2e `AC-11.2-missed-first` |
| AC-11.3 | `sets.arrange` deals the question types in turn; no type repeats while another has questions left (BR-30) | property test, `test_sets.py` |
| AC-11.4 | Feedback is the SPEC-004 `Feedback` (why line, key rule); a first-try miss comes back once after the last new question (BR-30) | property test, `test_set_runs.py`, e2e `AC-11.4-miss-returns` |
| AC-11.5 | A level set has 7 to 10 questions; one active run per learner and set; start returns the active run at its current question | `test_set_runs.py`, e2e `AC-11.5-resume-set` |
| AC-01.2, AC-01.3, AC-01.5 | Step kind `practice` in the plan, the stored steps and the session; the session bar counts three steps (BR-32) | `tests/study/test_practice_step.py`, e2e `AC-01.2-three-step-session` |
| L10 (P0) | Unchanged grading: an `accept` entry is "Also correct" and counts as right; `rewrite` falls back to the self-check | `test_grading.py` (exists), e2e `L10-close-variant-set` |
| X6 | Runs are server state: a second tab gets `409`, shows "Updated on another device" and refetches the run | `test_set_runs.py` (conflict), e2e `AC-11.5-resume-set` (second context) |
| X9, X10, X11, X12 | Skeletons, focus and live regions, wrap at 320 px and draft keeping come from `RunView`, reused unchanged | axe in every e2e, one run at 320 px |

## Design

### Flow

```mermaid
sequenceDiagram
  participant W as Web
  participant P as practice
  participant C as content
  W->>P: GET /api/practice/sets
  P->>C: practice_index(catalog)
  P-->>W: missed first, then level sets
  W->>P: POST /api/practice/sets/{set_id}/runs
  P-->>W: 201 new run, or 200 the active run
  loop each question
    W->>P: POST /api/practice/runs/{id}/answers
    P-->>W: answer + run (next question, or a returned one)
  end
  P-->>W: run.status = done
```

In a session the web calls `POST /api/study/sessions/{id}/practice` instead of the set route; the study
service starts (or resumes) the run and keeps its id in the stored step. Everything after that is the
same `RunView` talking to the same run routes.

### Modules touched

| Module | Change |
| --- | --- |
| `content` | `service.practice_index(db, catalog)`: id, level, unit kind and type of every visible item whose unit is visible too, one query; `service.items` also requires a visible unit |
| `practice` | New pure module `sets.py` (`pools`, `pick`, `arrange`, `missed`, `queue`); `service` gains `Shelf` (the index and first tries, read once per request, with `tonight` and `available`), `list_sets`, `start_set`, `open_set` (no commit, for the session) and `set_tally`; `_Run` reads the queue from `sets.queue`; `router` gains two routes; `models`, `repo`, `schemas` widened |
| `study` | Third variant in `StoredStep`, `PlanStep`, `StudyStep`; `_plan`, `_planned_steps`, `_step_finished`, `_out`, `_summary`; one new route |
| `account` | Export of `practice_attempts` gains `attempt_no` |
| `tenses` | None. Direction stays `study → phrases, tenses, practice → content`; `practice` never imports `tenses` |

`sets.py` joins `models`, `repo`, `grading` and `router` in the import-linter list of protected `practice`
modules.

### Data model

One migration, `20261129_0043_practice_set_runs.py`, on the two SPEC-004 tables. No new table, so RLS, the
`user_id` cascade, export and purge already apply.

| Table | Change | Why |
| --- | --- | --- |
| `practice_runs` | `ck_practice_runs_kind` becomes `IN ('unit','set')`; `ck_practice_runs_status` becomes `IN ('active','passed','failed','done')`; new `ck_practice_runs_kind_status` `(kind = 'unit' AND status <> 'done') OR (kind = 'set' AND status IN ('active','done'))` | A set has no pass mark |
| `practice_attempts` | New `attempt_no SMALLINT NOT NULL DEFAULT 1`, `ck_practice_attempts_attempt_no` `attempt_no IN (1, 2)`; `uq_practice_attempts_run_id_item_id` is replaced by `uq_practice_attempts_run_id_item_id_attempt_no` | The second try of a missed question (AC-11.4) |

`RUN_KINDS`, `RUN_STATUSES` and the model constraints change with it. For a set run `ref` is the set id
(`missed`, or a level code such as `B1`), `item_ids` is the snapshot of the questions, `right_count` is
the number of first tries that were right. The existing partial unique index on
`(user_id, kind, ref) WHERE status = 'active'` gives "one active run per learner and set" for free. No
new index: the two new reads use `ix_practice_attempts_user_id_answered_at` with a 60-day window.

Migration rules M1 to M9 apply: the column has a constant default (no rewrite), the checks and the
unique key are swapped in one transaction on tables that are small in P1, and the downgrade is real: it
deletes `set` runs (their attempts go by cascade) before it restores the old checks, and says so in its
docstring.

### API

All routes need `OnboardedPrincipal`, resolve `content.catalog` once, and answer other learners' rows
with `404`. Schema names are new to `openapi.json`; none repeats a SPEC-003 or SPEC-004 name.

| Route | Operation id | Result |
| --- | --- | --- |
| `GET /api/practice/sets` | `listPracticeSets` | `200 PracticeSetsOut` |
| `POST /api/practice/sets/{set_id}/runs` | `startPracticeSet` | `201 RunOut` new run · `200 RunOut` the active run · `404 not_found` unknown set or a pool under 7 · `409 nothing_to_practise` for `missed` with no question |
| `POST /api/study/sessions/{session_id}/practice` | `startSessionPractice` | `201` or `200 RunOut` · `404` · `409` with the codes `completeStudyStep` already uses when the session is not open or the practice step is not the current one · `409 nothing_to_practise` |
| `GET /api/practice/runs/{run_id}`, `POST …/answers`, `POST …/answers/{answer_id}/self-check` | `AnswerIn` gains optional `attempt_no` | Unchanged codes: `item_not_in_run`, `answer_conflict` (also a shown try that is not the current one), `run_not_active` |

New and changed shapes:

```text
PracticeSetId      str, 1 to 8 chars of [A-Za-z0-9]            ("missed", "A1" … "C1")
PracticeSetKind    "missed" | "level"
PracticeSkill      "tense" | "pattern"
ActiveSetRun       { id: uuid, position: int, total: int }
PracticeSetOut     { id: PracticeSetId, kind: PracticeSetKind, level: str | null,
                     skills: PracticeSkill[], questions: int, minutes: int, run: ActiveSetRun | null }
PracticeSetsOut    { missed: PracticeSetOut, sets: PracticeSetOut[] }
ReturnedProgress   { position: int, total: int }

RunOut (changed)   kind: "unit" | "set" · status adds "done" · new optional field returned: ReturnedProgress | null
                   total, done, right and position keep their meaning and count first tries only

study (new variants of the three unions, discriminator "kind" = "practice")
StoredPractice     { kind, status, minutes, set_id, questions, run_id: uuid | null }
PracticePlanStep   { kind, minutes, set_id, set_kind, level: str | null, questions }
PracticeStudyStep  { position, kind, status, minutes, set_id, set_kind, level: str | null,
                     total, done, run_id: uuid | null, available: bool }
PracticeSummary    { set_id, set_kind, right, total, returned }
Summary (changed)  new optional field practice: PracticeSummary | null
```

`missed` is always present in `PracticeSetsOut`; with no question it has `questions = 0` and the web
shows the empty line. `sets` is in level order and holds the levels whose pool has 7 or more visible
items, and any level with an active run. A card with an active run counts that run: `questions` is the
run's visible questions (`run.total`), so the count never disagrees with "Resume · {position} / {total}";
a card without one counts a fresh pick. `minutes` is `ceil(questions / 2)`, at least 2. `returned` in `RunOut` is set only while the
current question is a returned one. The correct answer still never leaves the API before an attempt.

### Rules

New business rules BR-30 to BR-32 (the plan's leech, freeze and reminder rules are BR-33 to BR-35).

**BR-30 Practice set.**

- Pool of a level set: the visible practice items of that level, tense and pattern units together. A
  set exists when its pool has at least `SET_MIN = 7` items.
- Size: `min(SET_SIZE = 10, pool)` for a set started from Learn; `SESSION_SET_SIZE = 7` in a session.
- Pick: items the learner has not tried in the last `WINDOW = 60` days first, then the longest unseen,
  ties by item id. The pick is deterministic for a given history.
- Order (`sets.arrange`): deal the picked items by type in turn, in the order `choose`, `fill`,
  `rewrite` and any later type by name, skipping a type that has run out. With two production types
  this keeps at least half of every set as typing, which is the deep-dive's 50% rule.
- Queue (`sets.queue`): first every question once in order; then every question whose first try ended
  `wrong`, once more, in the same order. A returned question is asked once whatever its outcome. A
  `check` answer waiting for the self-check is the current question until it is marked.
- Finish: when the queue is empty the run is `done`; `right_count` is the number of right first tries
  (`right` or `also`, as in BR-23 for cards). There is no pass mark.
- Resume: one active run per learner and set; starting a set with an active run returns that run,
  even when its misses were cleared elsewhere or its level pool dropped under 7. Only a new run or a
  fresh pick needs a non-empty pool (`404` for an unknown set, `409 nothing_to_practise` for an empty
  one). Several sets may be active at once (at most six). An item that is no longer visible is skipped by
  the SPEC-004 rule, and its attempts drop out of the score. A run left with no item gets a fresh pick,
  and its old attempts are deleted.
- Unit runs (`kind = 'unit'`) are unchanged: one try per item, BR-28.

**BR-31 Missed in practice.** A question is missed while the learner's latest first try on it
(`attempt_no = 1`, any run kind, outcome not `check`) in the last 60 days is `wrong`. A right second
try in the same set does not clear it; a right first try in a later run does. The missed set holds up
to 10 missed questions that are still visible, the oldest miss first, arranged by BR-30; it has 1 to 10
questions and is never padded (D70). It is listed first and is the default action when it has a
question.

**BR-32 Session practice step.** After the warm-up and the tense step the plan adds one practice step
when a set is available: the missed set when it has at least `SESSION_MISSED_MIN = 3` questions (up to
7 of them), else the level set of the learner's current tense unit (the last path unit when the path is
finished, `content.START_LEVEL` when the path is empty). The step is planned even when it takes the
plan past the session length; Today shows the real total (D73). The step is finished when its run is
no longer active, or when no run was started and none can be (`available = false`), so a session can
never dead-end. An active session keeps its stored steps; the step is not re-planned. The step starts
the set through the set route, so an active Learn run of the same set is resumed and the step can have
up to 10 questions. A session run left with no visible question gets a fresh pick of 7 when a set is
still available. Start over carries a practice step that already has a run, started or done, into the
new plan, so the learner never gets a second set the same night.

State of a set run:

```mermaid
stateDiagram-v2
  [*] --> first_pass: start (201)
  first_pass --> first_pass: answer, more new questions
  first_pass --> return_pass: last new question answered, some first tries wrong
  first_pass --> done: last new question answered, none wrong
  return_pass --> return_pass: answer, more returned questions
  return_pass --> done: last returned question answered
  done --> [*]
```

`first_pass` and `return_pass` are both `status = 'active'`; the phase is derived from the attempts,
never stored.

Idempotency and concurrency:

- Start: `pg_advisory_xact_lock(4, user)` as today, then the active run or a new one; the partial
  unique index is the backstop. A repeated or doubled start returns the same run with `200`.
- Session start: the session row is read `FOR UPDATE`; if the step already has a `run_id` that run is
  returned, else `practice.start_set` runs and the id is stored in the same transaction.
- Answer: the client-generated attempt id is still the primary key. The API derives `attempt_no` from
  the queue, locks the run row, and inserts with `ON CONFLICT DO NOTHING`. A replay of the same id
  returns the stored answer; a different answer for the same try is `409 answer_conflict`; an item that
  is not the current one is `409 item_not_in_run`. `AnswerIn` takes an optional `attempt_no` (1 or 2),
  the try the client was shown (`2` while `run.returned` is set): when it differs from the derived try
  the answer is `409 answer_conflict`, so a stale first try from a second tab is never stored as the
  second. The server still decides the stored value.
- Bounds: a run stores at most 10 items and 20 attempts; the index read is bounded by the pack; the
  attempts read is bounded by 60 days and returns at most one row per item.

### AI and prompts

None. Grading is BR-29. Nothing is sent to an AI provider.

### UI

Routes: `/learn/practice/` (new, static page; `?set=<id>` selects a set, the pattern `/learn/tenses/`
uses for `?unit=`), `/session/` (practice step), `/session/done/`, `/today/`. `SubNav` gains the
Practice chip after Tenses (D50 still hides the other three).

390 px (`Phone-Practice`): brand, chips, title and lead, the missed card (highlighted, count, skills,
note), "Level sets" list (name, skills, question count, or "Resume" with the position), the note about
question types, and a docked action above the TabBar: "Start · N from your misses" when there are
misses, else the first set with an active run, else the first set. With `?set=` the list is replaced by
the run: `RunView` from `features/practice` with `aboveTabs`, then the result view.

1280 px (`Practice`): the sets column on the left and the question panel on the right, both visible.
With no `?set=` the panel shows the default set's start card. The panel header is "{set} · 2 / 7" with
the progress bar; feedback is the shared `Feedback`; the board footer "From your message on …" is not
shown (D68).

States: loading (skeleton rows and a skeleton card), error with retry, no sets at all (production
today), no misses (missed card shows the empty line and is not the default), run active, returned
question (a line above the prompt and the count "Again 1 / 2", progress bar full), self-check pending,
`409` from another tab (notice, refetch), finished (result view: score of first tries, how many came
back, "Back to sets", and "Practise the N misses now" when the missed set has a question and is not the
set just finished).

Session: `SessionView` renders `PracticeSession` for a `practice` step: it calls
`startSessionPractice` on entry, shows `RunView` inside `SessionFrame`, and enables Finish when the run
is done or the step is not `available`. Session done shows the practice line of the summary and
"Practise the N misses now", which opens `/learn/practice/?set=missed`; N comes from
`listPracticeSets`. Today shows the practice line in the plan.

Existing keys reused unchanged: `practice.card.*`, `practice.feedback.*`. New keys:

| Key | English |
| --- | --- |
| `practice.title` | Practice |
| `practice.lead` | Short sets by level. Your own misses come first. |
| `practice.missed.title` | Missed in practice |
| `practice.missed.due.one` / `.other` | {count} due |
| `practice.missed.note` | Questions you missed in the last 60 days. About {minutes} min. |
| `practice.missed.empty` | No misses to practise. A question you get wrong shows up here. |
| `practice.sets.heading` | Level sets |
| `practice.sets.note` | Question types rotate in every set. A question you miss comes back before the set ends. |
| `practice.sets.empty` | No practice sets yet. |
| `practice.set.level` | {level} set |
| `practice.set.count.one` / `.other` | {count} Q / {count} Qs |
| `practice.set.resume` | Resume · {position} / {total} |
| `practice.set.header` | {set} · {position} / {total} |
| `practice.skill.tense` | Tenses |
| `practice.skill.pattern` | Patterns |
| `practice.start.missed.one` / `.other` | Start · {count} from your misses |
| `practice.start.set` | Start · {level} set |
| `practice.start.error` | We couldn’t start that set. Try again. |
| `practice.start.unknown` | That set isn’t available. Pick another one. |
| `practice.start.resume` | Resume · {set} |
| `practice.card.again` | You missed this one earlier. Try it again. |
| `practice.card.againCount` | Again {position} / {total} |
| `practice.result.title` | Set done |
| `practice.result.score` | {right} of {total} right first time |
| `practice.result.returned.one` / `.other` | {count} came back |
| `practice.result.back` | Back to sets |
| `practice.result.misses.one` / `.other` | Practise the {count} miss now / Practise the {count} misses now |
| `practice.session.none` | Nothing left to practise tonight. |
| `common.nav.practice` | Practice |
| `common.title.practice` | Practice · {product.name} |
| `today.bar.next.practice` | Next: Practice set |
| `today.step.practice.title.one` / `.other` | Practice · {count} question / Practice · {count} questions |
| `today.sessionDone.practice` | Practice: {right} of {total} right first time |

The chip label and the two `session.*` and `today.*` keys take the prefix and style their neighbours
already use in `en.json`; the names above are the intent, the existing naming wins.

## Test plan

| Level | File | Covers |
| --- | --- | --- |
| Unit (pure) | `tests/practice/test_sets.py` | Pools and `SET_MIN`; pick order; `arrange`; `queue` phases; `minutes` |
| Property (Hypothesis) | same file | For any pool and history: size is `min(n, pool)`; no item twice; no type twice in a row while another type has items left. For any answer sequence: every item is asked once or twice, twice only after a wrong first try, a returned item always comes after the last new one; the run ends; `right ≤ total`; attempts ≤ 2 × total |
| API | `tests/practice/test_set_runs.py` | Start 201 then 200; resume position; return pass; `done`; replay of an attempt id; `answer_conflict`; `item_not_in_run`; self-check on a first and a second try; other learner 404; unknown set 404; unit runs unchanged |
| API | `tests/practice/test_missed.py` | A miss appears; a right second try keeps it; a right first try later clears it; 60-day window; hidden items; `nothing_to_practise` |
| API | `tests/study/test_practice_step.py` | Plan choice (missed at 3, else level set, else none); stored step; `startSessionPractice` 201 then 200; finish rule; `available = false`; summary |
| API | `tests/practice/test_queries.py`, `tests/study/test_queries.py` | Statement budgets below |
| API | `tests/account/test_export.py`, `test_deletion.py` | `attempt_no` in the export; cascade still removes everything |
| Migration | existing upgrade and downgrade check | Downgrade with set runs present |
| e2e, 390 and 1280, axe, screenshots | `AC-11.2-missed-first`, `AC-11.4-miss-returns`, `AC-11.5-resume-set`, `L10-close-variant-set`, `AC-01.2-three-step-session` (replaces the two-step file) | One file per ID in `tests/e2e/`; `AC-11.5-resume-set` also opens a second context for X6; one case at 320 px for X11 |

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Fixed statement counts, as tests: `SETS_STATEMENTS ≤ 10` (measured 7), `START_SET_STATEMENTS ≤ 13` (measured 10), `SET_ANSWER_STATEMENTS ≤ 10` (measured 9 for a returned question), `ANSWER_STATEMENTS` stays 10 (the key rule now reads the unit of the item, not of `ref`), starting the session's practice ≤ 16 (measured 15), `TODAY_STATEMENTS` stays 27 (measured 21, 22 with a running practice step; the run and its attempts load in one statement), which keeps SPEC-004 Q6 under its limit of 30. None grows with sets, runs or attempts |
| NFR-03 responsive | Phone-first from 360 px; set rows and the docked action are at least 52 px high; two columns from the desktop breakpoint; e2e at 390 and 1280, one case at 320 |
| NFR-04 accessibility | The set list is a list of links with the count in text; the returned-question line is text, not colour; the result heading takes focus; `RunView` behaviour is unchanged |
| NFR-05 privacy | No new stored text. `attempt_no` is added to the export. Nothing leaves the API |
| NFR-06 cost | No dependency, no paid service |
| NFR-08 security | Every new repo function takes `user_id`; cross-user tests on the three new routes; the stored `attempt_no` and the set size are never taken from the client (a client `attempt_no` is only compared) |

Revisit with pack v0.2: topic tags turn level sets into topic sets with no schema change (`ref` becomes
the topic id); if a pool passes about 200 items, pick in SQL instead of in memory.

## Alternatives considered

| Decision | Chosen | Alternative | Complexity | Risk | Why not the alternative |
| --- | --- | --- | --- | --- | --- |
| Set runs | `practice_runs` with `kind = 'set'` | A `practice_set_runs` table | Low vs medium | Low | Two run mechanisms for one item bank; SPEC-004 chose one table for this reason |
| Second try | `attempt_no` on the attempt, queue derived | Append the item again to `item_ids` · a second run for the misses | Low | Low | A repeated id breaks "one attempt per item" lookups and the score; a second run loses "later in the set" and the resume point |
| Where a miss returns | After the last new question, once | A few questions later · until right | Low vs medium | A weak learner sees the answer twice at most | "Until right" has no bound; a fixed gap needs a stored cursor for no clear gain in a 10-question set |
| Set score | First tries; status `done` | Reuse `passed` / `failed` at 80% | Low | Low | The PRD gives sets no pass mark, and a "failed" set would read as a block |
| Set catalogue | One set per level | Per level and unit kind (D28) · per topic | Low | Sets are broad | 4 of 10 pools are under 7 and 17 items become unreachable; the pack has no topics |
| Missed rule | Latest first try in 60 days is wrong | Any wrong answer not yet followed by a right one | Low | Low | The return try comes seconds after the answer was shown and proves little |
| Missed set size | 1 to 10, no padding | Pad to 7 from the level set | Low vs medium | Outside AC-11.5 for this one set | Padding hides how many misses there are and blurs "N due" |
| Session run | Started by `study`, id stored in the step | Web calls the set route; study looks for a run "since the session started" | Low | Low | The size would be client-controlled and the time window is a guess |
| Session set size | 7 | 10 · fit to the minutes left | Low | The plan can pass the goal by a few minutes | 7 is the AC minimum and the board's "about 4 min"; fitting needs a size per session length for little gain |

## Rollout

- Order: API PR (migration, three routes, widened shapes, `openapi.json`), then the web PR once the
  SPEC-004 web is merged. The SPEC-004 web already ignores step kinds it does not know (SPEC-004 Q4), so
  the API can merge first; until the web PR lands a planned practice step sends the learner back to
  Today, so do not deploy the API alone.
- Rollback: revert the web PR; revert the planner change in `study` to drop the practice step. The
  migration can stay; its downgrade removes set runs but leaves `kind: "practice"` steps in
  `study_sessions.steps`. A code rollback must keep the three-way stored step union (warm-up, tense,
  practice) so those rows still load; the downgrade does not rewrite session rows.
- Docs in the same PRs: `business-rules.md` (BR-30 to BR-32 built), `database-design.md` (the changed
  checks, `attempt_no`, the trade-off row), `system-design-build.md`, `p1-self-study-plan.md` (BR
  renumbering, D28 refined), `import-notes.md` (D67 to D75).

Import-notes rows to add (D59 to D66 are taken by the SPEC-004 web PR):

| # | Topic | Conflict or gap | P1 ships |
| --- | --- | --- | --- |
| D67 | Sets by topic | AC-11.1 and the boards: six work-topic sets; pack items have a level and a unit, no topic. D28 planned sets per level and unit kind, but only 6 of those 10 pools reach 7 items | One set per level, A1 to C1, tense and pattern items together, shown when the pool has 7 or more visible items. Topic sets wait for pack v0.2 |
| D68 | "From your mistakes" | AC-11.2 and the boards build it from messages and the journal ("Built from your messages on …", "From your message on …"); those are P2 | "Missed in practice": questions whose latest first try in the last 60 days was wrong. The two message lines are not shown |
| D69 | Five question types | AC-11.3 and the board note say five; the pack has `choose`, `fill`, `rewrite` | The types present rotate; the note says "Question types rotate" with no number |
| D70 | Size of the missed set | AC-11.5: 7 to 10 questions | The missed set has 1 to 10 and is not padded; level sets have 7 to 10 |
| D71 | "Returns later in the set" | AC-11.4 does not say when or how often | Once, after the last new question; the score counts first tries; guided practice (BR-28) is unchanged |
| D72 | Explanation language | AC-11.4: in the chosen language; the pack has only Vietnamese item explanations and an English unit rule | The same feedback as guided practice (SPEC-004): the Vietnamese line when the gloss is on, and the English key rule |
| D73 | Session step 3 | D31: a practice set stands in until P2. Size and choice were open | 7 questions; the missed set when it has 3 or more, else the level set of the current tense unit. The step can take the plan past the session length |
| D74 | Skills and counts on a set | Boards: "Tense · Tone · Phrases", "10 Qs" for every set | Skills come from the unit kinds in the pool ("Tenses · Patterns"); the count is the real one (C1 has 7) |
| D75 | Which levels are open | AC-12.5 and D44: the tense path hides A1 and locks later units | Every level set is open to every learner, A1 included; nothing is locked in Practice |

## Risks and open questions

| # | Question | Recommended answer | Owner | Due |
| --- | --- | --- | --- | --- |
| Q1 | One set per level instead of per topic (D67): acceptable for the P1 gate? | Yes; add `topic` to practice items in pack v0.2 and switch `ref` to the topic | Product Owner, Content lead | Pack v0.2 |
| Q2 | Should a right second try clear a miss (BR-31)? | No; the missed set is the spaced re-test | Product Owner | Review of this spec |
| Q3 | May the missed set be shorter than 7 (D70)? | Yes, 1 to 10 with an honest "N due" | Product Owner | Review of this spec |
| Q4 | May step 3 take the session past its length (D73)? | Yes for P1: 7 questions, about 4 minutes; revisit when P2 puts the daily message in step 3 | Product Owner | P2 planning |
| Q5 | Should sets above the learner's level be locked (D75)? | No until F-15 places learners (D23) | Product Owner | SPEC for F-15 |
| Q6 | The C1 set is always the same 7 questions, and each level has 1 or 2 distinct sets | Accept; it is a content gap, not a code gap | Content lead | Pack v0.2 |
| Q7 | Production shows "No practice sets yet" until pack rows are approved (BR-14) | Approve at least A2 and B1 items before the P1 gate | Content lead | Before the gate |
| Q8 | The result view, the returned-question line and the empty states have no board | Build from tokens and existing components; designer reviews the web PR screenshots | Product Designer | Web PR |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-29 | Draft for the P1 build |
| 2026-11-29 | API build: real constraint, index and migration names; `items` and the index need a visible unit; `Shelf`, `open_set`, `set_tally`; `returned` and `practice` are optional fields so the current web keeps compiling; measured statement counts |
| 2026-11-29 | Review fixes: optional `attempt_no` on `AnswerIn`; start resumes an active run before checking the pool; a card with an active run counts it; a fresh pick deletes old attempts; a session run with no visible question gets a fresh pick; start over carries the practice run; rollback note on stored steps; Learn-run resume and retired items' score recorded |
| 2026-11-29 | Web build: the copy table names the keys as built (`common.nav.practice`, `common.title.practice`, `today.bar.next.practice`, `today.step.practice.title`, `today.sessionDone.practice`; the copy test allows no `session.*` prefix). The session step uses `practice.title` as its step name and `practice.card.progress` as its progress label; the set's detail on Today is its name ("A2 set", "Missed in practice"). A set answer sends `attempt_no` from `run.returned`. Import notes D95 to D97 |
| 2026-11-29 | Web review fixes: a returned question is a new try (draft, form and focus keyed by item and try); start queries sit under `["started", …]`, outside the practice conflict prefix, and the run view is keyed by run id, so a 409 never starts a new run; an unknown `?set=` (404) reads `practice.start.unknown` with Back to sets; a session start conflict reloads Today; with no set the step counts 1 / 1; Today names the practice score after a practice-only night |
| 2026-11-29 | Web QA fixes: a start is a mutation fired once on entry (`useStartOnce`), never a query; a finished Learn set replaces the address with the list and keeps the result on screen, so a reload or Back/Forward never starts a new run; Back to sets on the result is a button; the list's action docks above the tabs on a phone; a set with an open run reads Resume on the missed card and the action (`practice.start.resume`); the list row moves at Next, with the card; the session result counts what came back (`done − right` of a finished set run); Session done with no warm-up leads with the practice score |
