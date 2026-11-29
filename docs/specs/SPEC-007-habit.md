---
id: SPEC-007
title: "F-01 Habit: streak freezes, welcome back, Quick 5 and the reminder — tech spec"
type: spec
status: In review
owner: Tech Lead
reviewers: [CY]
related: [F-01, US-01, AC-01.7, AC-01.8, AC-07.5, AC-10.12, S01, S14, NFR-01, NFR-02, NFR-03, NFR-04, NFR-05, NFR-06, NFR-08, ADR-008, ADR-009, ADR-010, ADR-011, ADR-015, ADR-016, SPEC-003, SPEC-005, SPEC-006]
updated: 2026-11-29
---

# SPEC-007 F-01 Habit: streak freezes, welcome back, Quick 5 and the reminder — tech spec

## Summary

Fifth and last slice of P1. It finishes the habit side of the evening session: streak freezes (BR-34),
the "Welcome back" card after missed days (T2), the Quick 5 light session (T5), and the reminder email
with a change-or-stop page that needs no sign-in (AC-01.7, T7, T8, BR-35). Freezes are derived from the
history of counted days, so there is no freeze table and no nightly job. The reminder is one CLI
command, `remind`, with a schedule contract; this spec names no infrastructure. One migration (a
`kind` column and one small table), two public routes, one email template, no AI call. No ADR: the
reminder is a command that any scheduler can run, and ADR-010 stays the place where the hosted
scheduler is chosen. The spec ends with the P1 gate: what to measure and what must be true first.

## Scope

| In scope | Out of scope |
| --- | --- |
| US-01: AC-01.8 (freezes, never-shaming copy), AC-01.7 (reminder only if no session was started; template rules of AC-07.5) | Push notifications (P4). T6 "one more" and T9 anti-gaming (P2) |
| Scenarios T2, T7 (P0); T5, T8 (P1); X6, X7, X10, X11 | The hosted scheduler and the production mail sender (ADR-010, ADR-011) |
| Today (S01): freeze count, frozen days in the strip, Welcome back card, Quick 5 card; Session done: "freeze earned" line | Buying, gifting or manually using a freeze. A freeze history screen |
| `email.reminder`, `python -m app.cli remind`, `/reminder/` page (no sign-in) | `List-Unsubscribe` one-click header (needs the production sender) |
| What counts for the habit, settled for P1 (BR-19 amended) | Weekly email summaries, teacher views |

**Source of truth:** Feature registry row F-01 · PRD US-01 (AC-01.7, AC-01.8), AC-07.5, AC-10.12 ·
Scenarios "Tonight" T2, T3, T5, T7, T8 and "Cross" X6, X7 · Canvas v50 on `main`: `Edge-Account`
(cards "T2 + T3 missed days and catch-up", "T5 short on time"), `Emails` (`email.reminder`),
`Phone-Today`, `Main` · `docs/architecture/p1-self-study-plan.md` (slice SPEC-007, G8, BR-34, BR-35,
D36) · SPEC-003 as built (`study.service.habit`, catch-up, the email outbox).

## Requirements traceability

| AC / scenario | How this spec satisfies it | Test |
| --- | --- | --- |
| AC-01.8, T2 (P0) | `habit` replays counted days: up to 2 freezes held, one earned per 5 full sessions, a missed day is covered automatically; Today says which happened without blame | `tests/study/test_rules.py` (unit and property), e2e `T2-freeze-kept`, `T2-new-streak` |
| T3 (built) | Unchanged catch-up; the Welcome back card shows the catch-up line when there is one | `tests/study/test_start.py` (exists), e2e `T2-new-streak` |
| T5 (P1) | `kind = 'quick'`: one warm-up step of up to 10 cards; counts as a light session (BR-36) | `tests/study/test_quick.py`, e2e `T5-quick-5` |
| AC-01.7, T7 (P0) | `remind` checks, in the same transaction as the claim, that no session row exists for the study day; at most one reminder per learner and study day (BR-35) | `tests/study/test_remind.py` |
| T8 (P1) | Footer links open `/reminder/` with a signed link; one button changes the time or stops reminders, no sign-in (BR-37) | `tests/account/test_reminder_link.py`, e2e `T8-reminder-link` |
| AC-07.5 | `email.reminder` goes through the existing outbox and template renderer (text and HTML, product name from settings) | `tests/emails/` (template test) |
| X6, X7 | Habit and reminder state are server state; the study day stored on each session keeps counts stable after a zone change (D37) | `test_rules.py`, `test_remind.py` (zones) |
| X10, X11 | Cards are headed regions; frozen days have a text label; the page works at 320 px and by keyboard | axe in every e2e |

## Design

### Flow

```mermaid
sequenceDiagram
  participant S as Scheduler (any)
  participant C as cli remind
  participant St as study
  participant A as account
  participant E as emails
  S->>C: every 15 minutes
  C->>A: learners with a reminder time (batches)
  loop each learner inside the window
    C->>St: session row today? plan not empty?
    St->>St: claim (user, study day), once
    St->>A: signed reminder link
    St->>E: queue email.reminder
  end
  C->>E: drain outbox
```

Today and the session need no new flow: `getToday` returns the richer habit, the welcome card and the
Quick 5 offer; `startStudySession` takes a `kind`.

### Modules touched

| Module | Change |
| --- | --- |
| `study` | `habit` becomes a replay with freezes; `today` adds `welcome` and `quick`; `start` plans a quick session; `remind(db, now, origin)`; `models` (`kind`, `study_reminders`), `repo`, `schemas` |
| `account` | `reminder_candidates` (keyset batches), `reminder_link`, `read_reminder_link`, `change_by_link`; two public routes; export of the new table through the existing composition |
| `emails` | Template `email.reminder` |
| `cli` | Command `remind` |
| `core` | Setting `reminder_link_key` (a secret of its own, never the session secret) |

Direction stays `study → account, phrases, tenses, practice`; `account` does not import `study` (the
account router already composes export rows from other services).

### Data model

Two migrations (M8, one concern each): `20261129_0045_habit_kind_and_reminders.py` and
`20261129_0046_auth_attempts_address_only.py`.

| Table | Change | Why |
| --- | --- | --- |
| `study_sessions` | `kind VARCHAR(8) NOT NULL DEFAULT 'full'`, check `kind IN ('full','quick')` | Light sessions (T5) |
| `study_reminders` (new) | `user_id UUID PK REFERENCES users ON DELETE CASCADE`, `study_day DATE NOT NULL`, `sent_at TIMESTAMPTZ NOT NULL`; RLS as every user-owned table | "At most one a day" must survive concurrent and repeated runs |
| `auth_attempts` | `email_hash` becomes nullable; downgrade deletes the rows without one | A failed reminder link counts against its address only (BR-37) |

There is no `streak_freezes` table (the plan's sketch): freezes are a pure function of the counted days
(see Alternatives). Stopping reminders sets the existing `user_settings.reminder_time` to `NULL`; no
unsubscribe column. `study_reminders` holds one row per learner, is exported and is purged by cascade.
M1 to M9: additive column with a constant default, a new small table, real downgrade.

### API

| Route | Auth | Operation id | Result |
| --- | --- | --- | --- |
| `GET /api/study/today` | learner | `getToday` | `TodayOut` gains `welcome`, `quick`; `Habit` gains fields |
| `POST /api/study/sessions` | learner | `startStudySession` | `StartIn` gains `kind`; `SessionOut` gains `kind`; codes unchanged (`409 nothing_to_study`) |
| `POST /api/account/reminder-link/read` | none (token) | `readReminderLink` | `200 ReminderLinkOut` · `400 reminder_link_invalid` |
| `POST /api/account/reminder-link/change` | none (token) | `changeReminderByLink` | `200 ReminderLinkOut` · `400 reminder_link_invalid` · `422` for a time not offered |

```text
SessionKind        "full" | "quick"
StartIn (changed)  kind: SessionKind = "full"
SessionOut (changed)   kind: SessionKind · summary gains freeze_earned: bool
Habit (changed)    freezes: int (0 to 2) · next_freeze_in: int (1 to 5 full sessions)
                   frozen: bool[14] (parallel to strip)
WelcomeBack        { kind: "freeze_kept" | "new_streak", streak_days: int, missed_days: int }
QuickOffer         { cards: int, minutes: int }
TodayOut (changed) welcome: WelcomeBack | null · quick: QuickOffer | null
ReminderLinkIn     { token: str (at most 200 chars) }
ReminderChangeIn   { token: str, reminder_time: ReminderTime }      (null stops reminders)
ReminderLinkOut    { reminder_time: ReminderTime, options: ReminderTime[] }
```

`ReminderTime` is the existing settings type ("20:30", "21:00", "21:30" or null); `options` lists the three
times (null is the Stop button). The two public routes take the token in the body so it stays out of
access logs, have a per-address rate limit of their own (5 failed links an hour, counted apart from
sign-in requests), and answer every bad, expired, unknown or deletion-pending token with the same `400`.

As built, the new response fields (`Habit.freezes`, `next_freeze_in`, `frozen`, `SessionOut.kind`,
`Summary.freeze_earned`, `TodayOut.welcome`, `quick`) are optional in the contract so the merged web keeps
compiling; the API always sets them. `StartIn.kind` is optional too and null means `full`.
`ExportOut` gains `study_reminders` and `ExportedStudySession.kind`.

### Rules

**BR-19 A session counts (amended).** A study day is counted when a session of that study day is
finished with at least one step done. A quick session counts the day as *light*; a full session counts
it as *full*. Nothing else counts: a review outside the session (SPEC-006), a practice set or a tense
unit done from Learn do not. This settles SPEC-006 Q1.

**BR-34 Streak freeze.** `habit(days, today)` replays the learner's counted days from the first one,
day by day, up to yesterday, then looks at today:

- Each *full* day adds 1 to a counter; at 5 the counter restarts and one freeze is earned if fewer than
  `MAX_FREEZES = 2` are held (D86). Light days keep the streak but do not move the counter.
- A day with no counted session, while the streak is above 0: if a freeze is held it is used, the day
  is *frozen* and the streak keeps its number; otherwise the streak becomes 0.
- A counted day adds 1 to the streak. Today counts once it has a counted session; before that it is
  neither a miss nor a day (BR-26 unchanged).
- The replay reads at most `HISTORY_DAYS = 730` days of history; older days cannot change a streak that
  short in practice and the bound is stated in the code.
- Two consequences of the replay: a freeze is spent on the first missed day even when a later missed
  day still ends the streak, and the freeze counter (`next_freeze_in`) is not reset when the streak
  breaks, so progress toward the next freeze survives a broken streak.
- Nothing is stored, so there is nothing to make idempotent; a late session, a zone change or a rule
  change always gives one consistent answer.

**Welcome back (part of BR-34).** `welcome` is set when today is not yet counted and yesterday was not
a counted day. `freeze_kept`: the missed days since the last counted day were all frozen
(`streak_days` is the kept streak). `new_streak`: the streak is 0 and the learner has at least one
counted day in the past. A learner with no history gets no card. The card disappears when tonight's
session is finished. The existing `catch_up` (BR-22) is shown inside the same card when present.

**BR-36 Quick 5.** `start` with `kind = 'quick'` plans one warm-up step of up to `QUICK_CARDS = 10`
cards from the same queue as the full plan (due first, then new ones inside the daily cap, BR-21 and
BR-22), with no tense or practice step. `quick` is offered on Today only when there is no active and no
finished session today, the queue has at least one card, and the full plan has more than the quick one
(another step, or more than 10 cards). It is the day's session: D56 (one planned session per study day)
holds for both kinds, so no full session starts after a finished quick one; the rest stays reachable
from Learn. `restart: true` may replace an active session with one of the other kind (D43 applies).

**BR-35 Reminder.** For a learner who is onboarded, not in the deletion grace period and has a
`reminder_time`: `remind` queues `email.reminder` when the learner's local time is inside
`[reminder_time, reminder_time + REMIND_WINDOW)` with `REMIND_WINDOW = 90 minutes`, no `study_sessions`
row of any kind or status exists for the study day (T7), tonight's plan is not empty, and the claim for
(learner, study day) succeeds. The claim is one statement:
`INSERT … ON CONFLICT (user_id) DO UPDATE SET study_day, sent_at WHERE study_reminders.study_day < EXCLUDED.study_day RETURNING`;
no row returned means another run already took it. The session check, the claim and the outbox insert
commit together. A run that comes after the window sends nothing for that night.

**BR-37 Reminder link.** The email carries a link to `/reminder/?t=<token>`. The token is
`v1.<user id>.<expiry>.<HMAC-SHA256>` over a key of its own, valid 30 days, bound to the purpose
"reminder". It can do one thing: read and set that learner's `reminder_time` (a listed time or off). It
shows no email address or name. Opening the link changes nothing; only the button on the page does
(the AC-10.12 rule for email scanners, D90). A link of a learner who has requested deletion is refused
with the same `400`. Changing the time in Settings or by link does not invalidate older links; they
expire.

**Schedule contract for `python -m app.cli remind`.**

- Run every 15 minutes, every day. Reminder times are on the half hour in the learner's zone and some
  zones are offset by 45 minutes, so 15 minutes is the largest step that is on time everywhere.
- Safe to run more often, twice at once, or late: the claim makes each learner and study day send once;
  a run later than 90 minutes after the chosen time skips that night.
- It needs the database, the mail sender and `reminder_link_key`; locally the sender is Mailpit. It
  prints one JSON line, `{"reminded": n, "skipped": m, "failed": f, "outbox_sent": k}`. A learner whose
  reminder raises is rolled back, logged by user id and counted as skipped and failed; the run goes on to
  the next learner and exits non-zero at the end when `failed` is above 0.
- Cost of a run: one keyset query per 200 learners with a reminder time, then for each learner inside
  the window a session check, the plan (the Today budget) and two writes.
- Who runs it (cron, a CI schedule, EventBridge) is decided at deploy time under ADR-010; until then
  the developer runs it by hand or with a local loop for the gate.

**Settled in the API build.**

- Rate limit: the link routes reuse the sign-in limiter's table and lock (`auth_attempts`,
  `auth.service.by_address`) with a budget of their own: a failed link adds an address-only row
  (`email_hash` null), a valid link adds none, and an address with 5 such rows in the last hour gets the
  uniform `400` even for a valid link. Sign-in (`is_limited`) counts only rows with an email hash, so 5
  bad links do not block sign-in and 5 sign-in requests do not block a valid link.
- Signing: there was no signing helper (sign-in tokens are random and stored hashed), so
  `core.security.sign_link` and `verify_link` are new: HMAC-SHA256, base64url, `hmac.compare_digest`, over
  `<purpose>.v1.<user id>.<expiry>`. The key is `REMINDER_LINK_KEY`; staging and production refuse a key
  under 32 characters or equal to `AUTH_HASH_KEY`. Without a key the API starts, every link is the uniform
  `400` (with a warning in the log) and `remind` exits non-zero. The token is never logged or put in a
  URL the API serves; the outbox payload that carries it is scrubbed once sent, and a pending
  `email.reminder` older than the 90-minute window is failed and scrubbed by the drain and by `cleanup`,
  so a late drain never sends tonight's email hours late.
- Scanner safety: both routes are `POST`; a `GET` is `405`; reading changes nothing (AC-10.12).
- Claim: `remind` takes the learner's session-start advisory lock, checks for any session row of the study
  day, builds the plan, runs the claim upsert and queues the email in one transaction; two runs at once
  send one email (tested with two threads).
- Deletion grace: candidates exclude `deletion_requested_at IS NOT NULL`, and learners not onboarded; a
  link of a learner in the grace period is the uniform `400`.
- Quick 5: the quick queue never introduces a card that it does not show: the new-card allowance is
  `QUICK_CARDS` minus the due and carried cards, read with a zero-cap preview first.
- Statements: `remind` runs 16 statements per learner inside the window plus 2 per run; `getToday` does
  not rise (the counted-days read now returns the kind).

## AI and prompts

None.

### UI

Routes: `/today/` (new states), `/session/` and `/session/done/` (quick session, freeze line),
`/reminder/` (new static page outside the app shell, no session needed).

Today, 390 then 1280 (`Phone-Today`, `Main`, cards from `Edge-Account`):

- Habit line: "{days}-day streak · {done} of 7 this week · {count} freezes". The 14-day strip marks
  frozen days as an outlined square (not by colour alone), a key under it counts them ("1 freeze used"),
  and the strip's label adds the same count.
- Welcome back card (T2 + T3) above tonight's plan or the session in progress, until tonight's session
  is finished (BR-34): title "Welcome back", one line for the variant,
  the catch-up line when present, and the plan's own Start button (labelled "Start catch-up" when
  there is a catch-up). No count of missed days is shown.
- Quick 5 card (T5) under the plan: "Only 5 minutes?", "Review {count} phrases. Counts as a light
  session.", secondary button "Quick 5".
- A quick session uses the existing warm-up screens; the session bar shows one step.
- Session done: when `freeze_earned`, the line "You earned a streak freeze."

`/reminder/`: reads `t` from the URL, calls `readReminderLink`, shows the current time, the three
times as a radio group with Save, and a "Stop reminders" button; `?stop=1` (the footer's second link)
puts focus on Stop. States: loading, saved, stopped (with "Turn back on in Settings"), invalid or
expired link (one message and a link to sign in). No board exists (G8); it is built from `Page`,
`Card`, `Choice` and `Button`.

Email (`Emails` board, `email.reminder`): subject "Ten minutes tonight?"; heading "Tonight's session is
ready"; up to three lines from tonight's real plan, worded as Today's plan steps ("Warm-up · 10
phrases", "{unit} · step {n}", "7 practice questions"); button "Start" to `/today/`; footer "You asked
for a reminder at {time}. Change the time or stop reminders." with the two links (D91). The `Emails`
board says "Sent at 21:00."; the email can go out up to 90 minutes after the chosen time, so the
footer names the chosen time instead (D106).

New copy keys (all under F-01's `today.*` prefix and the shared `common.title.*`, D104; email strings live in
`emails/templates.py` as today):

| Key | English |
| --- | --- |
| `today.habit.freezes.one` / `.other` | {count} freeze / {count} freezes |
| `today.habit.withFreezes` | {habit} · {freezes} |
| `today.habit.frozenDays.one` / `.other` | {count} freeze used / {count} freezes used |
| `today.habit.stripFrozen.one` / `.other` | Practised on {days} of the last 14 days, {count} freeze used / Practised on {days} of the last 14 days, {count} freezes used |
| `today.welcome.title` | Welcome back |
| `today.welcome.freezeKept` | A freeze kept your {days}-day streak. |
| `today.welcome.newStreak` | Start a new streak tonight. |
| `today.welcome.catchUp` | Tonight is a short catch-up. |
| `today.welcome.start` | Start catch-up |
| `today.quick.title` | Only 5 minutes? |
| `today.quick.body.one` / `.other` | Review {count} phrase. Counts as a light session. / Review {count} phrases. Counts as a light session. |
| `today.quick.start` | Quick 5 |
| `today.sessionDone.freezeEarned` | You earned a streak freeze. |
| `today.reminder.title` | Your reminder |
| `today.reminder.current` | You get a reminder at {time} when you have not started a session. |
| `today.reminder.off` | Reminders are off. |
| `today.reminder.time.label` | Remind me at |
| `today.reminder.save` | Save |
| `today.reminder.saved` | Saved. Your reminder is at {time}. |
| `today.reminder.stop` | Stop reminders |
| `today.reminder.stopped` | Reminders are off. You can turn them back on in Settings. |
| `today.reminder.invalid` | This link no longer works. Sign in to change your reminder in Settings. |
| `today.reminder.signIn` | Sign in |
| `common.title.reminder` | Your reminder · {product.name} |

## Test plan

| Level | File | Covers |
| --- | --- | --- |
| Unit (pure) | `tests/study/test_rules.py` | Replay: earn at 5 full days, cap 2, light days, one and two missed days, a third breaks, today pending, frozen strip, welcome variants |
| Property (Hypothesis) | same file | For any set of days: freezes held stay in 0 to 2; a frozen day is never a counted day; the streak never exceeds the number of counted days; with no missed day the result equals the SPEC-003 streak |
| API | `tests/study/test_quick.py` | Quick plan (10 cards, due first, cap respected), offer rules, counts as light, no full session after it, restart across kinds, `kind` in export |
| API | `tests/study/test_remind.py` | Window edges, zones (including a 45-minute offset), session exists (active, finished, discarded, quick), empty plan, reminder off, deletion grace, not onboarded, second run and concurrent claim send once, late run skips, payload lines, batch paging |
| API | `tests/account/test_reminder_link.py` | Valid, expired, tampered, other purpose, deleted learner; change and stop; no personal data in the response; rate limit; no session cookie needed or set |
| API | `tests/emails/` | `email.reminder` text and HTML, product name from settings |
| API | `tests/study/test_queries.py` | `TODAY_STATEMENTS` does not rise; `remind` statements per learner are fixed |
| API | `tests/test_cli.py` (or the existing CLI test) | `remind` output and exit code |
| Migration | existing upgrade and downgrade check | Both directions with quick sessions present |
| e2e, 390 and 1280, axe, screenshots | `T2-freeze-kept`, `T2-new-streak`, `T5-quick-5`, `T8-reminder-link` (opens the link from Mailpit) | One file per ID in `tests/e2e/`; one case at 320 px |

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Today: the counted-days read returns the kind with the day, bounded by 730 days; the replay is in memory; no new statement. Public routes: one read, at most one write |
| NFR-02 reliability | `remind` is idempotent and late-tolerant; email goes through the outbox with its retries; a failed send does not un-claim the day (no double send; at worst one missed reminder) |
| NFR-03, NFR-04 | Cards at 390 and 1280; frozen days and variants in text, not colour; the reminder page is one form with a live region |
| NFR-05 privacy | The reminder email holds counts and a unit title, no learner text. The link token holds only the user id and an expiry. `study_reminders` is exported and purged |
| NFR-06 cost | No dependency, no paid service; one short command every 15 minutes |
| NFR-08 security | The link key is separate from the session secret; constant-time signature check; one capability; uniform `400`; rate limit; the page never signs the visitor in |

Revisit at 10x: select candidates by local time in SQL instead of in Python; move `remind` to the
ADR-010 scheduler with one message per learner.

## Alternatives considered

| Decision | Chosen | Alternative | Complexity | Risk | Why not the alternative |
| --- | --- | --- | --- | --- | --- |
| Freeze storage | Derived by replaying counted days | `streak_freezes` rows written by a nightly job (the plan's sketch) | Low vs medium | A rule change rewrites past streaks | A job must run per zone at 04:00, be idempotent and repair late sessions; the replay needs none of that. If the rule changes after the beta, snapshot then |
| Earning | 1 per 5 full sessions, light days excluded | Any counted day earns | Low | Low | Ten cards a night would farm freezes |
| Quick 5 and the day | One session per study day, either kind | A full session allowed after a quick one | Low vs medium | A learner who finds time later cannot "upgrade" | Two sessions a day need summary, Today and counting rules for both; everything stays reachable from Learn |
| Outside review and the habit | Does not count | Counts as light after N cards | Low | Low | Quick 5 is that path, with one clear button and one rule |
| One reminder a day | Claim row per learner | Look in `email_outbox` for a sent reminder | Low | Low | The outbox is cleaned after 7 days, is keyed by email and has no unique key to stop two runs |
| Stop without sign-in | Signed link, a page with a button | Unsubscribe on GET · a stored token table | Low | A forwarded email lets someone else change the time | Scanners follow GET links (AC-10.12); a table adds cleanup for a low-value capability |
| Scheduling | A command with a contract | A scheduler chosen now (new ADR) | Low | Nobody runs it until deploy | Nothing is deployed and hosting is free tier only; ADR-010 decides when there is a host |
| Reminder content | Lines from tonight's real plan | Fixed text | Low | About 30 statements per reminded learner | The board shows real counts, and a reminder for an empty plan is noise |

## Rollout

- Order: API PR (migration, habit replay, quick session, `remind`, link routes, template,
  `openapi.json`), then the web PR. New `TodayOut` fields are additive for the merged web.
- Config: add `reminder_link_key` to the settings and the local `.env` example; without it the API
  starts but `remind` and the link routes refuse to run (clear error).
- Rollback: revert the web PR; stop the schedule. The migration can stay.
- Docs in the same PRs: `business-rules.md` (BR-19 amended, BR-34, BR-35 built, BR-36, BR-37 new),
  `database-design.md`, `system-design-build.md` (background work: `remind`), a runbook
  `docs/runbooks/reminders.md` (the schedule contract and the gate queries), `p1-self-study-plan.md`,
  `import-notes.md` (D86 to D94).

Import-notes rows to add (next free D86):

| # | Topic | Conflict or gap | P1 ships |
| --- | --- | --- | --- |
| D86 | Freeze storage and earning | The plan sketched a `streak_freezes` table; D36 says 1 per 5 counted sessions | Freezes are derived from counted days; 1 per 5 full sessions, the counter restarts at 5 even when 2 are held; light days do not earn |
| D87 | What counts for the habit | T5: Quick 5 "counts as a light session"; SPEC-006 left the outside review open | Full and quick sessions count the day; a review outside the session, a practice set or a unit from Learn do not |
| D88 | Quick 5 and one session a day | T5 does not say what happens later that evening; D56: one planned session per study day | A finished quick session is the day's session; the board's "Review 10 phrases" becomes the real count, at most 10 |
| D89 | Welcome back | `Edge-Account` shows the freeze line and the catch-up in one card and "after a long break" without a number | One card: "freeze kept" when every missed day was frozen, else "new streak"; the catch-up line when there is one; no missed-day count |
| D90 | One-click change or stop | T8: one click from the footer; AC-10.12: scanners follow links | The link opens a page; one button acts. The page has no board (G8) |
| D91 | Reminder email text | `Emails` board: third line "Your messages from today" (P2); footer "Change or turn off reminders in Settings" | Lines from tonight's real plan; the footer links to the no-sign-in page |
| D92 | When the reminder is sent | AC-01.7: "at my chosen time" and "no session was started" | Within 90 minutes after the chosen time, with a 15-minute schedule; any session row of the study day blocks it; no email when the plan is empty |
| D93 | Reminder link lifetime | Not specified | 30 days; it only reads and sets the reminder time |
| D94 | Freeze count on Today | Boards show "12-day streak · 5 of 7 this week" with no freeze count | The count is added to the habit line; frozen days are marked in the 14-day strip |

## P1 gate

Roadmap row: "Gate: 5 sessions a week for 2 weeks."

**What the owner measures.** For each learner in the beta, the number of counted *full* study days
(BR-19) in each Monday-to-Sunday week (BR-26), for two weeks in a row. The gate passes for a learner
with 5 or more in both weeks. Light days, freezes and outside reviews are reported beside it but do not
count toward the 5. The numbers come from `study_sessions` only, with one read-only query kept in the
reminders runbook:

```sql
SELECT user_id, date_trunc('week', study_day)::date AS week,
       count(DISTINCT study_day) FILTER (WHERE kind = 'full')  AS full_days,
       count(DISTINCT study_day) FILTER (WHERE kind = 'quick') AS light_days
FROM study_sessions
WHERE status = 'finished' AND study_day >= :first_monday AND study_day < :first_monday + 14
GROUP BY 1, 2 ORDER BY 1, 2;
```

(The BR-19 "at least one step done" filter is added from the stored steps in the runbook version.)

**What must be true before the two weeks start.**

1. SPEC-003 to SPEC-007 are merged, API and web, with green e2e at 390 and 1280.
2. Learners can reach the app on their phone in the evening: one environment is deployed, or the gate
   is run by the owner alone on a local network. Nothing is deployed today.
3. Content is visible there: either the environment allows drafts (staging) or the A2 and B1 rows are
   approved (BR-14, D30). With neither, Today plans nothing.
4. `remind` runs on its schedule and mail reaches a real inbox. Mailpit only proves it locally; real
   learners need the production sender (ADR-011).
5. Each learner is on the allowlist, onboarded, with the right time zone and a reminder time.
6. No open defect on a P0 scenario of P1 (T1, T2, T3, T7, L4, L10, X10, X12).
7. The start date is a Monday in the learners' zone and is written down with the commit that was live.

**Reading the result.** Pass: go to P2 planning. Fail: look at where sessions stop (not started,
left at step 1, 2 or 3; reminder sent or not) before changing scope; those counts come from the same
table and `study_reminders`.

## Risks and open questions

| # | Question | Recommended answer | Owner | Due |
| --- | --- | --- | --- | --- |
| Q1 | Who is the gate cohort, and how many must pass? | At least 3 invited learners besides the owner; pass when at least 2 of them reach 5 full days in both weeks | Product Owner | Before the gate |
| Q2 | Where does the gate run, given nothing is deployed (gate conditions 2 to 4)? | Deploy one free-tier environment with drafts allowed and a real sender first; a local-only gate measures the owner, not the product | Product Owner, Tech Lead | Before the gate |
| Q3 | Do light days count toward the gate's 5? | No; report them beside it | Product Owner | Before the gate |
| Q4 | May a learner do the full session after a Quick 5 the same day (D88)? | No in P1; revisit with T6 "one more" in P2 | Product Owner | P2 planning |
| Q5 | Freezes derived, so a later rule change rewrites past streaks (D86) | Accept for the beta; store a snapshot if the rule changes after real use | Tech Lead | P1 gate review |
| Q6 | A forwarded reminder email lets the receiver change or stop the reminder for 30 days (D93) | Accept: low value, no data shown, reversible in Settings | AppSec | Review of the API PR |
| Q7 | 90-minute window and 15-minute schedule (D92): a host that can only run hourly | Still correct, up to 59 minutes late; do not go below hourly | Tech Lead | Deploy |
| Q8 | The `/reminder/` page, the freeze marks and the quick session bar have no board (G8) | Build from tokens and existing components; designer reviews the web PR screenshots | Product Designer | Web PR |
| Q9 | The freeze replay reads a sliding 730-day window, so a learner's oldest days drop out after two years and can change a long streak | Store a streak snapshot before any learner reaches two years of history | Tech Lead | Before 2028-11 |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-29 | Draft for the P1 build |
| 2026-11-29 | Review fixes: the link routes have their own failed-link budget; stale reminders are failed and scrubbed after 90 minutes; one failing learner no longer stops `remind`; deletion-pending links refused; footer and line wording; replay consequences and the 730-day window (Q9) stated |
| 2026-11-29 | API build: two migrations; address-only auth attempts for the shared limit; signing helper and key rules; optional response fields; quick allowance; measured statement counts |
| 2026-11-29 | Web build: copy keys under `today.*` (`today.sessionDone.freezeEarned`, `today.reminder.*`) plus `today.habit.withFreezes` and `common.title.reminder` (D104); the welcome card has no button of its own, the plan's docked Start reads "Start catch-up" and the catch-up numbers stay in the plan card (D105); frozen days carry a "Freeze used" key under the strip; Start over keeps the session's kind; `/reminder/` keeps the token in memory only and reads it with one POST on open |
| 2026-11-29 | Web review fixes: frozen days are an outlined square with a counted key ("{count} freeze used") and the count in the strip label; the welcome card also stays above a session in progress; `/reminder/` drops `t` from the address after the first read, never retries or refetches the read, treats 400 and 422 on the read as a dead link, and announces a link that dies on Save or Stop; with reminders off no time is preselected, Save waits for a pick and Stop is not offered; Save and Stop keep focus while pending and the confirmation sits under the current-time line; T3 welcome catch-up covered by e2e `T2-new-streak` |
