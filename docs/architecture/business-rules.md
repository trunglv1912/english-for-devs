---
title: Business rules
type: architecture
status: In progress
owner: Tech Lead
related: [US-01, US-04, US-05, US-10, AC-01.8, AC-04.3, AC-04.5, AC-10.1, AC-10.2, AC-10.4, AC-10.9, AC-10.10, AC-10.13, AC-11.2, AC-11.3, AC-11.4, AC-11.5, NFR-05, NFR-06, SPEC-002, SPEC-003, SPEC-004, SPEC-005]
updated: 2026-11-29
---

# Business rules

Where each product rule is enforced. The PRD and Scenarios own the rule; this page only maps it to code and
tests, so a change starts there (change request), never here. A rule without a test is not enforced.

## Built (P0)

| # | Rule | Value | Source | Enforced in | Test |
| --- | --- | --- | --- | --- | --- |
| BR-01 | Sign-in link lifetime | 15 minutes, single use | AC-10.1 | `auth.service` | `tests/auth` |
| BR-02 | Only the confirm button signs in | GET never consumes | AC-10.12, A1 | `auth.router` | `tests/auth`, e2e A1 |
| BR-03 | Link requests | ≤ 5 per hour per email and per IP; same response | A4 | `auth.service` | `tests/auth` |
| BR-04 | Invite only, no enumeration | Same screen and status for every email; waitlist email if not invited | AC-10.9, A7 | `auth.service` | `tests/auth`, e2e A7 |
| BR-05 | One flow for sign up and sign in | New email → onboarding; known → Today; consent recorded at first confirm | AC-10.8 | `auth.service` | `tests/auth` |
| BR-06 | Session lifetime | 30 days without use; sign out here or everywhere | AC-10.10 | `auth.service` | `tests/auth` |
| BR-07 | Onboarding | 3 steps, each skippable; progress saved per step | AC-10.2, A8 | `account.service` | `tests/account`, e2e A8 |
| BR-08 | Onboarding defaults | Tiếng Việt, Software engineer, "Sound professional with clients", 10 min, 21:00 | A9 | `meta.service` `DEFAULTS`, `account.service` | `tests/account` |
| BR-09 | Explanation languages | Tiếng Việt, English; list is data | AC-10.6 | `meta.options` | `tests/meta` |
| BR-10 | Changing work settings keeps history | Industry, role, goal editable any time | AC-10.3 | `account.service` | `tests/account` |
| BR-11 | Keep original text | Off by default | AC-10.4 | `user_settings` default | `tests/account` |
| BR-12 | Account deletion | Confirm by email → 30-day grace → purge; reminder within 7 days before, stating the days left; cancel any time before purge; a second confirmation keeps the due date; same email later is a new account (the invitation is kept) | AC-10.11, AC-10.13, A12 | `account.service`, `cli purge` | `tests/account` |
| BR-13 | Appearance | System (default), Light, Dark; per account | AC-10.7 | `account.service`, web theme | `tests/account`, web unit |
| BR-14 | Content visibility | Only `approved` items in production; drafts allowed in dev and staging; `retired` hidden | Content pack README | `content.service` | `tests/content` |
| BR-15 | Built-in behaviour has no settings | Masking, security, retention | AC-10.3, NFR-05 | No such column or route exists | Review |

## Built (P1)

| # | Rule | Value | Source | Enforced in | Test |
| --- | --- | --- | --- | --- | --- |
| BR-16 | Study day | Learner zone, day ends at 04:00 local; fixed on the session at creation | AC-01.8, X7 | `study.service.study_day` | `tests/study/test_rules.py` |
| BR-17 | One active session | At most one per learner; resumable while its study day is today; sessions of any other study day expire; starts are serialised per learner; Start over keeps the active session when the re-plan adds no cards and has the same tense step; one planned session per study day: once a session of today's study day is finished, Today's plan is empty and a start is `409 nothing_to_study` (expired and discarded sessions do not count, D56) | AC-01.8, T1 | `study.service`, partial unique index | `tests/study/test_session.py` |
| BR-18 | Session plan | Fixed order warm-up → tense → practice set (BR-32; P2: messages or journal); a step with nothing to do is left out (a tense practice step without visible items too); the estimate is the sum of the steps; the session's tense practice step is done by a run of the unit finished since the session started, or by an earlier pass | AC-01.2, AC-01.3, deep-dive F-01 | `study.service.plan` | `tests/study/test_session.py` |
| BR-19 | A session counts | A study day counts when a session of that day is finished with at least one step done; a full session counts it *full*, a quick one *light* (full wins on a day with both); one count per study day; a review outside the session, a practice set or a unit from Learn do not count (D87) | AC-01.8, T5, deep-dive F-01 (differs: D33) | `study.service`, `study.repo.counted_days` | `tests/study/test_session.py`, `tests/study/test_quick.py` |
| BR-20 | Spaced review | FSRS, ratings Again, Hard, Good, Easy; desired retention 0.9; whole-day intervals; no fuzz | AC-04.3 | `phrases.scheduler` | `tests/phrases/test_scheduler.py` |
| BR-21 | New cards a day | `user_settings.new_phrases_per_day` (default 10) per study day, counting cards introduced on or after it; none while more than 40 are due; never-rated cards from an earlier session are carried over as new and fill the room first | AC-04.3, T3 | `phrases.service.build_queue` | `tests/study/test_session.py` |
| BR-22 | Overdue cap | 40 reviews of rated cards a night, oldest due first, then weakest (lowest stability); the rest stay due | AC-04.5, T3 | `phrases.service.build_queue` | `tests/study/test_review.py` |
| BR-23 | Again in a warm-up | The card comes back once at the end of the same warm-up; its second rating ends it for tonight | `Phone-Phrases` ("Again · today") | `phrases.service.remaining` | `tests/study/test_review.py` |
| BR-24 | Card direction | First sight: English → meaning; after that: meaning → English | Deep-dive F-04 Decision 2 | `phrases.service` | `tests/study/test_review.py` |
| BR-25 | New-card order | Start level (A2) first, then higher levels; levels below are not introduced; carried-over and new cards in level order, then pack order | AC-12.3, L11 | `phrases.service.build_queue` | `tests/content/test_words.py`, `tests/study/test_start.py` |
| BR-26 | Streak and weekly count | Streak = counted study days in a row ending today or yesterday, a frozen day keeping the streak (BR-34); today is pending until counted; week = Monday to Sunday in the learner zone, full and light days | AC-01.8 (week shape: D34) | `study.service.habit` | `tests/study/test_rules.py` |
| BR-27 | Tense path and unit steps | Visible tense units from the start level (A2) up, by level order then unit order; the first unit is open, a unit opens when the one before has a passed run and never locks again; steps Concept → Dev examples → Guided practice → Use it for real in order, step 3 done by a passed run | AC-05.1, AC-05.3, D44 | `content.service.tense_units`, `tenses.service` | `tests/tenses/test_path.py`, `tests/content/test_units.py` |
| BR-28 | Practice pass (practice half of the unlock) | A run asks each visible item of the unit once; passed when right / total ≥ 0.8 (1 to 3 items: all right); a pass opens the next unit; real use is reported missing and never blocks in P1 | AC-05.2, D26, D35 | `practice.grading.passed`, `practice.service` | `tests/practice/test_grading.py`, `tests/tenses/test_path.py` |
| BR-29 | Grading without AI | Normalise (NFKC, case, spaces, quote style, final `.` `!` `?`); equal to `answer` is right, to an `accept` entry also correct (counts as right); other `choose` / `fill` wrong; other `rewrite` is checked by the learner against the sample (`graded_by = 'self'`) | L10, D27, D47 | `practice.grading` | `tests/practice/test_grading.py`, `tests/practice/test_runs.py` |
| BR-30 | Practice set | One set per level whose visible items (tense and pattern units together) number at least 7; 10 questions from Learn, 7 in a session; untried items in the last 60 days first, then the longest unseen, ties by id; question types dealt in turn (`choose`, `fill`, `rewrite`, then by name); every question once, then each wrong first try once more after the last new one; done when the queue is empty, score = right first tries, no pass mark; one active run per learner and set, a start returns it even when its pool has since emptied or dropped under 7, and its card counts that run; a retired item's attempts drop out of the score; a run with no visible item left gets a fresh pick and loses its old attempts; the client may send the try it was shown (`attempt_no`), a mismatch is `409 answer_conflict`; unit runs keep BR-28 | AC-11.1, AC-11.3, AC-11.4, AC-11.5, D67, D69, D71 | `practice.sets`, `practice.service` | `tests/practice/test_sets.py`, `tests/practice/test_set_runs.py` |
| BR-31 | Missed in practice | A question is missed while the latest first try on it (any run kind, not `check`) in the last 60 days is `wrong`; a right second try keeps it, a right first try later clears it; up to 10 visible misses, oldest first, arranged by BR-30; listed first, never padded | AC-11.2, D68, D70 | `practice.sets.missed`, `practice.repo.first_tries` | `tests/practice/test_missed.py` |
| BR-32 | Session practice step | After the warm-up and the tense step: the missed set when it has at least 3 questions (up to 7), else the level set of the current tense unit (the last unit when the path is done, A2 when it is empty), 7 questions; planned even past the session length; the session starts or resumes the run and stores its id (an active Learn run of the same set is resumed, so the step can have 10 questions); a session run with no visible item left gets a fresh pick when a set is available; start over carries a practice step that has a run; done when that run is done, or when no run was started and none can be (`available = false`) | AC-01.2, AC-01.5, D73 | `study.service`, `practice.service.Shelf` | `tests/study/test_practice_step.py` |
| BR-34 | Streak freeze | Replay of the counted days of the last 730 days, up to yesterday: each full day moves a counter, at 5 it restarts and earns a freeze when fewer than 2 are held; light days do not move it; a missed day while the streak is above 0 uses a freeze (the day is *frozen*, the streak keeps its number) or ends the streak; nothing is stored. Welcome back when today and yesterday are not counted and there is history: `freeze_kept` if the streak survived, else `new_streak`; gone once tonight counts. `freeze_earned` on the summary when the session's day earned one | AC-01.8, T2, D36, D86, D89, D94 | `study.service.replay`, `habit`, `welcome` | `tests/study/test_rules.py` (unit and property), `tests/study/test_quick.py` |
| BR-35 | Reminder | `cli remind`, every 15 minutes: for an onboarded learner with a `reminder_time`, not in the deletion grace period, inside `[time, time + 90 min)` in the learner zone, with no `study_sessions` row of any kind or status for the study day and a non-empty plan: claim (learner, study day) with one upsert on `study_reminders` and queue `email.reminder` in the same transaction, under the learner's start lock; a later or repeated run sends nothing; up to three lines from tonight's plan | AC-01.7, AC-07.5, T7, D91, D92 | `study.service.remind`, `account.service.reminder_candidates`, `cli remind` | `tests/study/test_remind.py`, `tests/emails/test_templates.py`, `tests/test_cli.py` |
| BR-36 | Quick 5 | `kind = 'quick'`: one warm-up step of up to 10 cards, due first, then carried and new ones inside the daily cap (no extra card is introduced); offered on Today when no session of today exists, the queue has a card and the full plan has more (another step or more than 10 cards); one finished session per study day for both kinds; restart may switch the kind | T5, D88 | `study.service.start`, `_quick_offer` | `tests/study/test_quick.py` |
| BR-37 | Reminder link | `v1.<user id>.<expiry>.<HMAC-SHA256>` over `REMINDER_LINK_KEY` (its own key, never `AUTH_HASH_KEY`), purpose `reminder`, 30 days; `POST /api/account/reminder-link/read` and `/change` take it in the body, need no session, set no cookie and show no email or name; reading changes nothing (AC-10.12); every bad, expired, foreign or unconfigured link is the same `400 reminder_link_invalid`; a failed link is an address-only `auth_attempts` row, so it shares the 5-an-hour address limit of the sign-in link; older links stay valid until they expire | T8, AC-10.12, D90, D93 | `core.security.sign_link`, `account.service`, `auth.service.by_address` | `tests/account/test_reminder_link.py` |

## Planned (rule decided in Phase 1, built later)

| Rule | Value | Source | Phase |
| --- | --- | --- | --- |
| Unit unlock (real-use half) | ≥ 1 correct real use besides the practice pass (BR-28) | AC-05.2, D35 | P2 |
| Level up | Core units done, practice accuracy ≥ 0.8, ≥ 5 real uses | `content/levels.json` | P1 |
| Masking before every AI call | Rule sets in order, fail closed, versioned | NFR-05 | P2 |
| AI budget | Hard monthly cap per user; ≤ USD 5 a month in total | NFR-06 | P2 |
| Natural full version | Unlocks after all priority issues are fixed | AC-03.4 | P2 |
| Teacher links | ≥ 128-bit tokens, hashed, expiring; masked snapshots only | NFR-08, NFR-05 | P3 |
| Report signals | Only with ≥ 3 data points in 2+ weeks | G6 | P3 |
