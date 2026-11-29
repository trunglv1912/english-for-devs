---
id: SPEC-004
title: F-05 Tense path, lesson, guided practice and unlock — tech spec
type: spec
status: In review
owner: Tech Lead
reviewers: [CY]
related: [F-05, F-01, US-05, US-01, AC-05.1, AC-05.2, AC-05.3, AC-01.2, AC-01.3, AC-01.5, AC-10.6, S05, S01, NFR-01, NFR-03, NFR-04, NFR-05, NFR-06, NFR-08, ADR-008, ADR-009, ADR-015, ADR-016, SPEC-002, SPEC-003]
updated: 2026-11-29
---

# SPEC-004 F-05 Tense path, lesson, guided practice and unlock — tech spec

## Summary

Second slice of P1. Learn › Tenses (S05) shows the ordered tense path and one unit in four steps: Concept,
Dev examples, Guided practice, Use it for real. The unit page is built on one shared `Lesson` component.
Guided practice is graded in the API without AI (BR-29); a score of 80% or more opens the next unit
(BR-28). The evening session gains its second step, tonight's tense step, by extending the SPEC-003 session
plan with a second step kind. Two new API modules, `tenses` and `practice`; no AI call.

## Scope

| In scope | Out of scope |
| --- | --- |
| US-05: AC-05.1, AC-05.2 (practice half), AC-05.3 | AC-05.2 real-use half and the 7-day fallback prompt: P2 (D35). L6 test-out (P2). Mastery % |
| US-01: AC-01.2 (step 2), AC-01.3 and AC-01.5 for a two-step session | Step 3 (SPEC-005, then P2). Skipping a step |
| Scenarios L4 (P0, as the "what is missing" line), L5 (P1, without the teacher link), L10 (P0, listed variants as "Also correct"), X6, X9, X10, X11, X12 | L9 "Updated" tag (P2). L1 to L3, L11 (F-15, not placed: D23) |
| Screens S05 (`/learn/tenses/`), the tense step inside `/session/`, "Tonight's pattern" on Today, Learn tab and section chips | Levels, Phrases, Practice and Notebook tabs. Practice sets (SPEC-005). "Save to notebook" (F-16) |
| Grading for `choose`, `fill`, `rewrite` with a self-check path for `rewrite` (D27) | AI grading, "say it to a client" with masking, "Vietnamese → English" word order (no items in the pack) |
| Export and purge of the new user-owned tables | Pattern units (kind `pattern`): they belong to Phrases and Practice |

**Source of truth:** Feature registry row F-05 · PRD US-05, US-01 · Scenarios "Learning" (L1…L11) ·
Deep-dive F-05 · Content pack (`units.json`, `practice.json`, grading rules) · Canvas v50 on PR #16
(`docs/design-v50-p1-phone`, open on 2026-11-29): `Phone-Tenses`, `Tenses`, `Lesson`, `Exercises`,
`SubNav`, `TabBar`, `SessionBar` · `docs/architecture/p1-self-study-plan.md` (D25, D26, D27, D35).

## Requirements traceability

| AC / scenario | How this spec satisfies it | Test |
| --- | --- | --- |
| AC-05.1 (order) | The path is the visible tense units from the start level (A2) upward, by level order then unit order (BR-27). A unit is open when it is first or the unit before it has a passed practice run; a locked unit answers `409 unit_locked` | API: path states; locked unit. e2e AC-05.1 |
| AC-05.1 (four steps) | `unit_progress` holds the three acknowledged steps; step 3 is done when a practice run of the unit is `passed`. Steps complete in order | API: order enforced, idempotent. e2e AC-05.1 |
| AC-05.2 (practice half), D26 | A run asks every visible item of the unit once; `score = right / total`; `passed` when `score ≥ 0.8`. With 1 or 2 items every answer must be right; with 3, all 3 | API + hypothesis: pass threshold for 1 to 10 items |
| AC-05.2 (real-use half), L4, D35 | `unlock.real_use_ok` is always `false` in P1 and never blocks; the unit page says what is still missing in one line | API: field. Web unit: line shown |
| AC-05.3 | A done unit stays open: every step can be reread and practice can be run again; a later failed run never locks a unit that was passed | API: rerun after pass keeps the next unit open |
| AC-01.2, AC-01.3 | `study.service` plans `warm_up` then `tense`; the tense step is tonight's unit and its next step; no open unit gives no tense step; a session can have the tense step alone | API: plans with both, either, none. e2e AC-01.2 |
| AC-01.5 | Session bar and header show "1 of 2", "2 of 2"; Next after the warm-up, Finish after the tense step | Web unit. e2e AC-01.5 (extended) |
| L5 | After 3 failed runs of a unit the result shows "Let's look at it another way": the rule again with 2 worked examples. The next unit stays locked. No teacher link (D49) | API: `fails` count. Web unit. e2e L5 |
| L10 | Normalised match with `answer` is "Right"; with an `accept` entry it is "Also correct" and counts as right (BR-29) | API + hypothesis: normalisation. Web unit |
| D27 | A `rewrite` answer that matches no listed answer comes back as `check` with the sample; the learner marks it; stored with `graded_by = 'self'` | API: both paths. e2e D27 |
| AC-10.6 | The Vietnamese gloss (`rule_vi`) shows only when `explanation_lang = vi`; `rule_en` is always shown. Item explanations exist only in Vietnamese (D29) | Web unit |
| X6 | Answers are idempotent by client `id` and unique per run and item; writes lock the run row; a stale tab gets `409` and refetches | API: double post, conflict |
| X9, X10, X11 | Skeletons; real controls; focus to the feedback after Check and to the next question after Next; `role="status"` feedback; `lang="vi"`; wraps at 320 px | e2e axe on every state; X11 at 320 px |
| AC-10.4, AC-10.13 | Export gains `unit_progress`, `practice_runs`, `practice_attempts`; purge by cascade | API: export map extended; purge leaves no row |
| BR-14 | Path, units and items come only from visible statuses through `content.catalog` | API: production serves approved only |
| NFR-01 | Query budgets as tests (below) | API: `tests/study/test_queries.py`, `tests/tenses/test_queries.py` |

## Design

### Flow

```
Browser                                     API                                         Postgres
  /learn/tenses/ ─ GET /api/tenses/path ──▶ path units + learner state ───────────────▶ content_units, unit_progress, practice_runs
                 ─ GET /api/tenses/units/{id} ▶ lesson, steps, practice, unlock
  [Continue] ──── POST …/units/{id}/steps/1/complete ▶ upsert unit_progress ──────────▶ unit_progress
  [Practise this · 3 questions]
             ──── POST …/units/{id}/practice ▶ lock learner, active run or new run ───▶ practice_runs
  [Check] ─────── POST /api/practice/runs/{run}/answers {id, item_id, answer}
                                             lock run, grade (rule), insert attempt,
                                             last item → passed | failed ─────────────▶ practice_attempts, practice_runs
              ◀── AnswerOut {outcome, sentence, why, run}
  [Mine matches] POST …/answers/{id}/self-check {right}      (rewrite only)
  /session/ (step 2) ─ same unit calls, then
             ──── POST /api/study/sessions/{id}/steps/2/complete ▶ tenses says the unit step is done ▶ study_sessions
```

### Modules touched

| Module | Change |
| --- | --- |
| `practice` (new) | `models`, `repo`, `schemas` (public), `service`, `grading` (pure), `router`. Runs, attempts, grading, export rows. Imports `content.service` |
| `tenses` (new) | `models`, `repo`, `schemas` (public), `service`, `router`. Path, unit view, step progress, unlock, tonight's step. Imports `practice.service`, `content.service`, `account.service` (explanation language is read by the web from `me`; the API needs only the catalog) |
| `study` | `StoredStep`, `PlanStep`, `StudyStep` become unions on `kind` (`warm_up` \| `tense`); `plan`, `_out`, `complete_step`, `minutes_left` and `Summary` dispatch by kind. Import direction `study → phrases \| tenses → practice → content` |
| `content` | `Unit` and `Item` dataclasses; `tense_units(db, catalog)` (from `START_LEVEL`, ordered), `unit_of(db, catalog, id)` (`unit` already serves the content route), `items(db, catalog, ids)`. All through the existing `Catalog` (one pack lookup per request) |
| `auth` | The `require_onboarded` dependency moves from `study.router` to `auth.service` as `OnboardedPrincipal`, so the three routers share it (`403 onboarding_required`) |
| `account` | `OwnedRows` and `ExportOut` gain the three tables |
| `core` | `ErrorCode`: `unit_locked`, `run_not_active`, `item_not_in_run`, `answer_conflict` |
| `pyproject.toml`, `app.models`, `app.main` | Two import-linter contracts (copy the `phrases` one: `schemas` public, `grading` protected); register modules |

### Data model

All tables: `id UUID PRIMARY KEY DEFAULT gen_random_uuid()`, `created_at timestamptz`, RLS enabled with no
policies, conventional names. Two revisions (M8): `practice_runs` + `practice_attempts`, then
`unit_progress`. Additive; real downgrades; no backfill. `study_sessions.steps` needs no migration: stored
warm-up steps already validate as the `warm_up` variant.

| Table | Columns | Constraints and indexes |
| --- | --- | --- |
| `practice_runs` | `user_id uuid NOT NULL → users ON DELETE CASCADE` · `kind varchar(8) NOT NULL` · `ref text NOT NULL` (the unit id) · `item_ids jsonb NOT NULL` (ordered snapshot) · `status varchar(8) NOT NULL DEFAULT 'active'` · `right_count smallint NOT NULL DEFAULT 0` · `started_at timestamptz NOT NULL` · `finished_at timestamptz` | `CHECK kind IN ('unit')` · `CHECK status IN ('active','passed','failed')` · unique partial index `(user_id, kind, ref) WHERE status = 'active'` · index `(user_id, kind, ref, status)` |
| `practice_attempts` | `user_id uuid NOT NULL → users CASCADE` · `run_id uuid NOT NULL → practice_runs CASCADE` · `item_id text NOT NULL` · `item_version integer NOT NULL` · `answer varchar(300) NOT NULL` · `outcome varchar(8) NOT NULL` · `graded_by varchar(4) NOT NULL` · `answered_at timestamptz NOT NULL` | `CHECK outcome IN ('right','also','wrong','check')` · `CHECK graded_by IN ('rule','self')` · `UNIQUE (run_id, item_id)` · index `(user_id, answered_at)`. `id` is supplied by the client |
| `unit_progress` | `user_id uuid NOT NULL → users CASCADE` · `unit_id text NOT NULL` · `concept_at timestamptz` · `examples_at timestamptz` · `use_seen_at timestamptz` · `updated_at timestamptz NOT NULL` | `UNIQUE (user_id, unit_id)` |

`ref`, `item_id` and `unit_id` carry no foreign key, for the reason given for `srs_cards.item_id`
(content ids never change or disappear). Whether practice is passed is not copied into `unit_progress`: it
is read from `practice_runs`, so there is one fact in one place. `practice_attempts.answer` is learner text
written against an authored prompt: it is exported, purged, capped at 300 characters and never logged.

### API

JSON; errors `{"error": {"code", "message"}}`; session cookie; CSRF on unsafe methods; another learner's
resource is `404`; every route needs an onboarded learner (`403 onboarding_required`).

| Method | Path | Purpose | Success | Errors |
| --- | --- | --- | --- | --- |
| GET | `/api/tenses/path` | The path with the learner's state | `200 PathOut` | |
| GET | `/api/tenses/units/{unit_id}` | One unit: lesson, steps, practice, unlock | `200 UnitOut` | `404` · `409 unit_locked` |
| POST | `/api/tenses/units/{unit_id}/steps/{n}/complete` | Acknowledge step 1, 2 or 4 | `200 UnitOut` | `404` · `409 unit_locked` · `409 step_out_of_order` · `422` for `n = 3` |
| POST | `/api/tenses/units/{unit_id}/practice` | Start guided practice or return the active run | `201 RunOut` · `200 RunOut` | `404` · `409 unit_locked` · `409 step_out_of_order` · `409 nothing_to_study` (unit without visible items) |
| GET | `/api/practice/runs/{run_id}` | Resume a run | `200 RunOut` | `404` |
| POST | `/api/practice/runs/{run_id}/answers` | Answer the current item. Body `AnswerIn` | `200 AnswerOut` | `404` · `409 run_not_active` · `409 item_not_in_run` · `409 answer_conflict` · `422` |
| POST | `/api/practice/runs/{run_id}/answers/{answer_id}/self-check` | Mark a `check` answer. Body `{"right": bool}` | `200 AnswerOut` | `404` · `409 run_not_active` · `409 answer_conflict` (not a `check` answer) |

Changed: `GET /api/study/today`, `POST /api/study/sessions`, `POST …/steps/{position}/complete` return the
widened step shapes below. The warm-up variant is unchanged, so the SPEC-003 web keeps working.

```
PathOut   { done: int, total: int, current: string | null,                 // unit id of tonight's unit
            units: { id, level, number: int, title, state: "done" | "current" | "open" | "locked",
                     step: 1..4 | null }[] }                                // step = next step of a unit in progress
UnitOut   { id, level, number: int, title, goal, state, step: 1..4 | null,
            steps: { n: 1..4, key: "concept" | "examples" | "practice" | "use", done: bool }[],
            lesson: { rule_en, rule_vi, form: string[], examples: string[],
                      mistakes: { wrong, right, why_vi }[], pairs: { teammate, client }[] },   // pairs is [] with pack v0.1
            practice: { count: int, passed: bool, fails: int, best: { right: int, total: int } | null,
                        run: RunOut | null },                               // run = the active one
            use: { prompt, seen: bool },
            unlock: { practice_ok: bool, real_use_ok: false, next: { id, title } | null } }
RunOut    { id, kind: "unit", ref, status: "active" | "passed" | "failed",
            total: int, done: int, right: int, position: int,               // position of the current item, from 1
            item: Item | null,                                              // the first unresolved item (also while its answer is pending); null when all are resolved
            pending: Answer | null }                                        // a `check` answer waiting for self-check
Item      { id, type: "choose" | "fill" | "rewrite", prompt, source: string | null,
            options: string[], audience: "teammate" | "manager" | "client" | null }   // never the answer
AnswerIn  { id: uuid, item_id: string, answer: string }                     // answer: 1 to 300 characters, trimmed
Answer    { id, item_id, outcome: "right" | "also" | "wrong" | "check", yours, sentence,   // sentence = the full correct sentence
            why_vi, rule_en: string | null }                                // rule_en only when wrong
AnswerOut { answer: Answer, run: RunOut }

PlanStep  = { kind: "warm_up", minutes, count, due, fresh, topics }
          | { kind: "tense", minutes, unit_id, title, level, number, unit_step: 1..4, step_key }
StudyStep = { position, kind: "warm_up", status, minutes, total, done }
          | { position, kind: "tense", status, minutes, total, done, unit_id, title, unit_step, step_key }
Summary   { …SPEC-003 fields…, tense: { unit_id, title, unit_step, step_key,
                                         practice: { right, total, passed } | null,
                                         unit_done: bool, opened: { id, title } | null } | null }
```

A session without a warm-up has `right = 0`, `total = 0`, `topics = []`, `misses = []`.

### Rules

- **Path (BR-27).** Visible tense units with a level at or above `content.START_LEVEL`, ordered by level
  order, then `order`. `number` is the 1-based position in that list. Units below the start level are not
  listed in P1 (D44).
- **Unit state.** `done`: concept, examples and use acknowledged and a passed run exists. `open`: the
  first unit, or the unit before it has a passed run. `current`: the first unit in path order that is open
  and not done (at most one). `locked`: everything else. A unit never goes back to locked.
- **Steps (BR-27).** Step `n` can be acknowledged when every earlier step is done; acknowledging a done step
  returns `200` unchanged. Step 3 has no acknowledge route: it is done when a run of the unit is `passed`.
  Practice can start once steps 1 and 2 are done, and again at any time after that (AC-05.3).
- **Run.** Start takes `pg_advisory_xact_lock(4, user)` (the SPEC-003 start uses space 3), returns the
  active run of the unit if there is one, else snapshots the unit's visible item ids in `practice_ids`
  order. Items are asked once each, in order; there is no "returns later" in guided practice (that is
  AC-11.4, SPEC-005). A run has no day limit and resumes where it stopped.
- **Retired content.** A run works over its snapshot items that are still visible. When none of them is
  left unresolved, loading or starting the run finishes it (`item_ids` becomes the visible ids, then
  `right_count`, `finished_at`, `status`); a start then opens a new run. A run never finishes with zero
  items: when none of its items is visible, a start reuses it with the unit's current snapshot and
  `started_at = now`. `pending` is built only for a visible item. `best` skips a run without items
  (`NULLIF` on the share). The table checks `right_count >= 0` and `status = 'active'` exactly when
  `finished_at IS NULL`.
- **Answer.** In one transaction: lock the run (`FOR UPDATE`); it must be the caller's (`404`); an
  attempt with this `id`, item and answer returns the stored result (idempotent, also after the run
  finished, so a retried last answer is `200`); the same `id` with other values is `409 answer_conflict`;
  the run must be `active` (`409 run_not_active`); another `id` for an answered item, or an `id` already
  used anywhere else, is `409 answer_conflict`; `item_id` must be the current item (`409 item_not_in_run`); an answer
  with a NUL character is `422`; a pending `check`
  answer must be resolved first (`409 answer_conflict`); grade; insert the attempt; when the last item is
  resolved set `right_count`, `finished_at` and `status`.
- **Grading without AI (BR-29).** `normalise(text)`: Unicode NFKC, curly to straight quotes and
  apostrophes, collapse whitespace, trim, lower-case, drop final `.`, `!`, `?` (the `Exercises` board; the
  pack README does not list punctuation: D47). `right` when the normalised answer equals `answer`; `also`
  when it equals an `accept` entry; for `choose` and `fill` anything else is `wrong`; for `rewrite` anything
  else is `check` (the item's `grading` is `ai_rubric`), and the self-check turns it into `right` or `wrong`
  with `graded_by = 'self'`; repeating the same self-check returns it, changing it is `409 answer_conflict`.
  `right` and `also` count as right. `sentence` is the `answer` for `choose` with
  no blank and for `rewrite`; for a prompt with `___` it is the prompt with the blank, and a hint in
  brackets right after it, replaced by the answer.
- **Pass (BR-28, D26).** `passed` when `right_count / total ≥ 0.8`, else `failed`. `fails` = failed runs of
  the unit; `best` = the run with the highest share. A pass opens the next unit; the real-use half is
  reported as missing and never blocks in P1 (D35).
- **L5.** `fails ≥ 3` and no pass: the result view shows the rule again with the first two `mistakes`
  (`right` forms) as worked examples, then "Try again".
- **Tonight's tense step.** `tenses.service.tonight(db, catalog, path)` (the learner's path is loaded once
  per request by `tenses.service.learner_path(db, catalog, user_id)`) returns the `current` unit and
  its next step, or nothing when every open unit is done or the next step is practice and the unit has no
  visible items. Step minutes: concept 2, examples 2, use 1,
  practice `max(2, items)`. The stored step is `{kind: "tense", status, minutes, unit_id, unit_step}`; the
  plan is still a snapshot (ADR-016 D2).
- **Completing the tense step.** `study.service.complete_step` asks `tenses.service.step_done(user, unit_id,
  unit_step, since)`; false is `409 step_not_finished`. For `unit_step = 3` only a run of the unit finished at
  or after the session's `started_at` counts, of any outcome: the session moves on after one attempt, the
  unit stays at step 3 until a pass. The step is also done when the unit already has a pass, or when it has
  no visible items left (a stored session). The step's `total` and `done` and the summary's
  `tense.practice` read only such a run, finished by the session's `finished_at`. Steps 1, 2 and 4 that
  the learner already acknowledged complete at once.
- **Session shape.** `current`, `minutes_left` (sum of the pending steps: remaining cards, then the tense
  step's minutes) and `finished` work over the list as in SPEC-003. Start keeps its lock, expiry and
  restart rules; a restart re-plans both steps, and keeps the active session when the re-plan adds no
  cards and has the same tense step (same `unit_id` and `unit_step`, or none). One planned session per study
  day (BR-17, D56): after a finish Today's plan is empty and a start is `409 nothing_to_study`. The plan can hold the tense step alone, so
  `409 nothing_to_study` now means "no step at all".
- **Lesson mapping (D25).** Key rule = `rule_en`. Watch out = the first `mistakes` entry. Pattern = one
  segment per `form` line. Gloss = `rule_vi`. "Same news, two audiences" renders only when `pairs` is not
  empty. Step 1 shows goal, key rule, watch-out, pattern and gloss; step 2 shows the examples and every
  mistake (wrong → right, with the reason).
- **Export.** `unit_progress`, `practice_runs`, `practice_attempts`, all columns but `user_id`.
- **Logging.** Ids, item type, outcome, counts. Never `answer`.

### AI and prompts

None in this spec.

### UI

Depends on PR #16 (canvas v50) being merged and on the SPEC-003 web PR (`feat/web-spec-003-today-session`).
Phone first (390 px), then from 761 px (checked at 1280 px).

| Route | Screen | States |
| --- | --- | --- |
| `/learn/` | — | redirects to `/learn/tenses/` |
| `/learn/tenses/?unit=<id>` | S05 | loading (skeleton) · step 1 · step 2 · step 3 (question, right, wrong, also correct, compare with sample, saving, save error, stale) · practice passed · practice failed · L5 view · step 4 · unit done · path with done, current, open, locked · no units ("No tense units yet") · locked unit opened by URL → the current unit · load error with Retry |
| `/session/` | S01 session, step 2 | the same unit step inside the session chrome; then "Step done" with Finish |
| `/today/` | S01 | plan list with two steps; "Tonight's pattern" (compact `Lesson`) when the plan has a tense step |
| `/session/done/` | S01 end | adds one line for the tense step |

Without `?unit=` the page shows the `current` unit, or the last unit when all are done.

**Tenses, 390 px** (`Phone-Tenses`): brand, section chips (`SubNav`; only "Tenses" exists in P1, D50), then
"Unit 3 · B1 · step 2 of 4", `h1` title, the four-part step bar (`ol`, "1 Concept" … "4 Use it for real"),
the step content, the unlock line, the path as a `details` block "Your path · 2 / 21 done", the docked
primary action above the tab bar. Docked action by step: 1 "Continue" · 2 "Practise this · 3 questions"
(real count, singular for 1) · 3 "Check", then "Next", last "Finish" · result "Continue" (passed) or
"Try again" (failed) · 4 "Done". Unlock line (English, practice half only, D46): "Unit 4 opens when you
score 80% or more in practice." Once passed: "Practice passed. Real use: not yet. Try it in a real message."
(L4).

**Tenses, 1280 px** (`Tenses`): side navigation, section tabs, the path as a left column ("Your path ·
2 / 21 done"; rows: done with a tick, current outlined with "In progress · step 2 of 4", locked dashed),
the unit on the right with the step list, the `Lesson`, the unlock line and the action inside the panel.
The board's session bar appears only on `/session/`.

**`Lesson`** (`Lesson` board; one component, props `lesson`, `compact`, `showGloss`): Key rule · Watch out
(wrong → right, reason with `lang="vi"`) · Pattern (segments) · gloss (`lang="vi"`, only when
`explanation_lang = vi`) · pairs (full only, when present). Compact = key rule, watch-out and pattern, used
on Today under "Tonight's pattern". Built once in `src/components/Lesson`.

**Exercise cards** (`Exercises`, 360 px cards): progress "2 / 3"; `choose` as a radio group of option
buttons (56 px); `fill` as the sentence with the gap and one input (`autocapitalize="off"`,
`spellcheck="false"`); `rewrite` with the source sentence and one input or, with an `audience`, a 3-row
textarea labelled "Your message to the {audience}". Feedback block (`role="status"`): head "Right",
"Also correct" or "Not quite"; the full correct sentence; "You wrote: …" when wrong or also correct; the
reason (`lang="vi"`); "Key rule: …" when wrong. Compare state for `rewrite` (the board's AI-unavailable
path): head "Compare with this answer", the sample, "You wrote: …", buttons "Mine matches" and "Not yet".
The board's AI hint lines are not shown.

**Result:** passed: "3 of 3 right" and "Unit 4 is open."; failed: "2 of 3 right" and "You need 80% to open
the next unit."; L5 after the third fail: "Let’s look at it another way", the key rule and two worked
examples.

**Session step 2:** `/session/` renders the unit step by `current` step kind. Phone: `SessionHeader` with
the progress of the step (practice: questions; other steps: one segment), no tab bar, the same docked
actions; after the unit step is done the docked action is "Finish". Wide: `SessionBar` "Session · 2 of 2".
After the warm-up the bar's action reads "Next: Tense path".

- Reuse from SPEC-003: `Segmented`, `ProgressBar`, `SessionHeader`, `SessionBar`, `DockedAction`,
  `Skeleton`, `StatTile`. New components: `Lesson`, `SubNav`, `StepBar`, `OptionButton`, `Feedback`.
  New features: `features/tenses` (path, unit view, step views), `features/practice` (exercise cards, run
  view: reused by SPEC-005). `AppShell` gains the Learn tab (`/learn/tenses/`, v50 TabBar).
- Data: query keys `["tenses","path"]`, `["tenses","unit", id]`, `["practice","run", id]`; a pass or a
  step completion invalidates the path, the unit and `["study","today"]`; a `409` invalidates the run and
  the unit and shows "Updated on another device." Answer ids from `crypto.randomUUID()` per Check press.
- The typed answer is kept in component state until Check; nothing is stored in the browser.
- `/learn/tenses/` joins the return routes (X12), with its `?unit=` when it is a valid unit id.
- Copy keys (flat keys, `.one` / `.other` for plurals):

| Prefix | Keys |
| --- | --- |
| `common.nav.*`, `common.title.*` | `nav.learn` "Learn" · `nav.learnLabel` "Learn" · `nav.tenses` "Tenses" · `title.tenses` "Tenses · {product.name}" |
| `tenses.unit.*` | `kicker` "Unit {number} · {level} · step {step} of 4" · `kickerDone` "Unit {number} · {level} · done" · `steps` "Unit steps" · `step.concept` "Concept" · `step.examples` "Dev examples" · `step.practice` "Guided practice" · `step.use` "Use it for real" · `continue` "Continue" · `practise.one/.other` "Practise this · {count} question(s)" · `done` "Done" · `examples` "Examples" · `mistakes` "Common mistakes" · `empty` "No tense units yet" · `step.practiceShort` "Practice" (phone step bar) · `stepLabel` "{n} {name}" · `stepDone` ", done" · `progress` "Tense path" · `stepFinished` "Step done" |
| `tenses.path.*` | `title` "Your path · {done} / {total} done" · `state.done` "Done" · `state.current` "In progress · step {step} of 4" · `state.open` "Open" · `state.locked` "Locked" · `unit` "{number}. {title}" |
| `tenses.unlock.*` | `rule` "Unit {number} opens when you score 80% or more in practice." · `missing` "Practice passed. Real use: not yet. Try it in a real message." · `last` "This is the last unit." |
| `tenses.use.*` | `title` "Use it for real" · `hint` "Try it in a real message today." |
| `tenses.result.*` | `score` "{right} of {total} right" · `passed` "Unit {number} is open." · `passedLast` "Practice passed." · `failed` "You need 80% to open the next unit." · `again` "Try again" · `another` "Let’s look at it another way" · `failedKept` "Your earlier pass still counts." |
| `tenses.lesson.*` | `rule` "Key rule" · `watch` "Watch out" · `pattern` "Pattern" · `pairs` "Same news, two audiences" · `teammate` "Teammate" · `client` "Client" · `label` "Lesson: {title}" · `wrong` "Not:" · `right` "Say:" (hidden labels) |
| `practice.card.*` | `progress` "Set progress" · `check` "Check" · `next` "Next" · `finish` "Finish" · `choose` "Tap the right answer." · `fill` "Type the missing words" · `rewrite` "Your sentence" · `rewritePlaceholder` "Type the whole sentence" · `message` "Your message to the {audience}" · `audience.teammate/.manager/.client` · `count` "{position} / {total}" · `seeResult` "See result" (the run's last button inside a session) |
| `practice.feedback.*` | `right` "Right" · `also` "Also correct" · `wrong` "Not quite" · `yours` "You wrote: {answer}" · `rule` "Key rule:" · `compare` "Compare with this answer" · `matches` "Mine matches" · `notYet` "Not yet" · `saveError` "We couldn’t save that. Try again." · `stale` "Updated on another device." |
| `today.step.tense.*` | `title` "{title}" · `detail` "Step {step} of 4 · {name}" |
| `today.pattern.*` | `title` "Tonight’s pattern" |
| `today.bar.*` | `next.tense` "Next: Tense path" |
| `today.sessionDone.*` | `tense` "{title} · step {step} of 4 done" · `tensePassed` "{title} · practice passed" · `tenseScore` "{title} · {right} of {total} right" · `unitOpened` "{title} is open." |

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Path: tense units (1), `unit_progress` (1), passed and failed runs grouped by unit (1), plus the catalog (1). Unit: + unit (1), items (1), active run and its attempts (2). Answer: run lock, attempts, item, insert, update. Budgets as tests: `GET /today` ≤ 27 statements (21 today + the tense provider and one tense step out), unit ≤ 10, answer ≤ 10, path ≤ 6. No network call |
| NFR-03 responsive | Phone-first from 360 px; options and docked actions ≥ 52 px, every target ≥ 44 px; inputs at 16 px or more so iOS does not zoom; e2e at 390 and 1280, X11 at 320 |
| NFR-04 accessibility | Step bar as an ordered list with text, not colour; options as a radio group; feedback in `role="status"`; `aria-invalid` on a wrong input; focus moves to the feedback, then to the next question; path states have text; `details` for the phone path; axe in e2e |
| NFR-05 privacy | `practice_attempts.answer` is the first stored learner text: capped, exported, purged by cascade, never logged or sent anywhere. Authored prompts only; no masking is needed because nothing goes to AI |
| NFR-06 cost | No new dependency, no paid service |
| NFR-08 security | Every repo function takes `user_id`; cross-user tests on all seven routes (`404`); the item answer never leaves the API before an attempt; client-supplied attempt ids are checked against the caller |

Revisit at 10x or with pack v0.2: runs of 7 or more items make "wrong returns later" worth adding to guided
practice; AI grading replaces the self-check (P2) and may re-grade `graded_by = 'self'` rows; a `level`
column replaces the constant (D23).

## Alternatives considered

| Decision | Chosen | Alternative | Complexity | Risk | Why not the alternative |
| --- | --- | --- | --- | --- | --- |
| Run storage | One `practice_runs` table with `kind` (`unit` now, `set` in SPEC-005) | `unit_progress` counters now and `practice_set_runs` later (the plan's first sketch) | Same now, lower later | Low | Two run mechanisms for one item bank; resume and scoring would be written twice |
| Practice passed | Derived from `practice_runs` | `unit_progress.practice_passed_at` | Low | Low | Two places for one fact |
| `rewrite` without AI (D27) | Listed answers match, else self-check, stored as self-graded | Leave `rewrite` out of the score · exact match only | Low | Self-marks can be generous | 3 path units have only a `rewrite` item and would pass with no work; exact match alone rejects correct sentences (L10) |
| Unlock before P2 (D35) | Practice ≥ 80% opens the next unit | Keep units locked until real use exists | Low | Weaker proof than AC-05.2 | Every learner would stop at unit 1 until P2 |
| Few items (D26) | Use the unit's items; pass is strict for 1 to 3 | Pad with items of earlier units | Low vs medium | One slip fails a 1-item run | Padding hides the content gap and practises the wrong tense |
| Session and unit | The session step points at a unit step; `tenses` owns progress | Session-only progress | Low | Low | The same step must be doable from Learn (AC-05.3) |
| Session step 3 of the unit | One finished run completes the session step | Only a pass completes it | Low | The session can end on a fail | A learner who fails would be stuck in tonight's session; the unit still needs a pass |
| Step shapes | Union on `kind` | Optional fields on one model | Low | Low | Unions are checked by the generated client; optional fields are not |
| Unit address | `?unit=<id>` on one static page | A route per unit | Low | Low | Static export has no dynamic routes without a build-time list (ADR-008) |
| Answers in the response | Never before the attempt | Send them and grade in the browser | Low | Low | The score decides the unlock; the server must be the judge |

## Rollout

- Order: API PR (two migrations, new routes, widened study shapes, `openapi.json`), then the web PR after
  PR #16 and the SPEC-003 web PR are merged. Until the web PR lands, a planned tense step would be unknown
  to the SPEC-003 web: its Today list must ignore step kinds it does not know and its session screen must
  send the learner to Today for one. This is a requirement on the SPEC-003 web PR; if it is already merged
  without it, the SPEC-004 web PR ships before the API is deployed anywhere (no deployment exists yet).
- Rollback: revert the web PR; revert the API PR's planner change to drop the tense step (tables can stay).
- Docs in the same PRs: `database-design.md` (three tables, ER lines, retention, trade-off rows),
  `business-rules.md` (BR-27 to BR-29 built; "Unit unlock" stays planned for the real-use half),
  `system-design-build.md`, `high-level-architecture.md` (`tenses`, `practice` built), `import-notes.md`
  (D44 to D51).

Import-notes rows to add (next free D44):

| # | Topic | Conflict or gap | P1 ships |
| --- | --- | --- | --- |
| D44 | Units below the start level | AC-05.3 and AC-12.5: lower levels stay open for review; F-15 is not placed (D23) | The path lists A2 to C1; A1 tense units are not shown |
| D45 | Path size and numbers | `Tenses` boards: 8 units, "Unit 3 · B1" (C5); pack: 21 tense units from A2 | Numbers run over the whole path: "Unit 8 · B1", "2 / 21 done" |
| D46 | Unlock line | The boards print it in Vietnamese and include the real-use half | English UI copy, practice half only; the missing real use is one line after a pass |
| D47 | Final punctuation | `Exercises` board: final punctuation ignored; pack README: case, spaces, apostrophes | Final `.`, `!`, `?` ignored for all three types |
| D48 | "Use it for real" in P1 | AC-05.1 names the step; nothing can check it before P2 | The prompt is shown; "Done" marks it seen |
| D49 | L5 "Ask your teacher" | L5: link if a teacher exists; no teacher flow before P3 | No link |
| D50 | Section chips with one tab | `Phone-Tenses` shows five Learn tabs | Only "Tenses" until SPEC-005 and SPEC-006 add theirs |
| D51 | `Lesson` vs pack fields | Board: coloured pattern segments with notes, teammate and client pairs; pack: `form` lines, no pairs | One segment per `form` line; watch-out from the first common mistake; pairs hidden |

## Risks and open questions

| # | Question | Owner | Due |
| --- | --- | --- | --- |
| Q1 | PR #16 is still open; the web PR cannot be reviewed against boards on `main` until it is merged | Orchestrator | Before the web PR |
| Q2 | 8 of the 21 path units have one practice item, 3 have only a self-checked `rewrite` (D26, D27): the unlock is weak until pack v0.2 | Content lead | Pack v0.2, before the gate |
| Q3 | Guided practice and "Use it for real" inside S05, the result and L5 views, the compare state and the unit-done state have no board (G5) | Product Designer | Design review of the web PR |
| Q4 | The SPEC-003 web must tolerate an unknown step kind (see Rollout) | Tech Lead | SPEC-003 web PR |
| Q5 | Self-graded rows: re-grade with AI in P2 or leave as they are | Product Owner | P2 planning |
| Q6 | Statement budget for Today rises from 21 to 27; if it passes 30 with SPEC-005, load the step providers in one query each | Tech Lead | SPEC-005 |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-29 | Draft for the P1 build |
| 2026-11-29 | API build: `content.unit_of`, `tonight` takes the loaded path, answer replay before the active check, self-check repeat and change, `item` while a check is pending, path budget ≤ 6; schema names `TenseUnitOut`, `PracticeItem`, `PracticeAnswer` |
| 2026-11-29 | Review fixes: retired content (runs finish on load, never with zero items, visible `pending`, `NULLIF`), no practice step without items, the session's practice step reads only a run since `started_at`, one session per study day, Start over keeps the session, NUL is `422`, run checks; D56 to D58 |
| 2026-11-29 | Web build: Learn › Tenses with the path, `Lesson`, guided practice with self-check, the session's tense step and Today's pattern; the session step 2 action is Continue; unit 2 shows Open while unit 1 is current at step 4 |
| 2026-11-29 | PR #22 fixes: Learn keeps the viewed unit per address; capped scrolling path column on wide (D59); the session's run ends on "See result"; copy keys added for the step bar, hidden lesson labels and results |
