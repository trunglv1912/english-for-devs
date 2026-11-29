---
title: "Import notes"
type: meta
status: Open
updated: 2026-11-01
mirror: false   # repo-only log, not a source doc
---

# Import notes (Nov 1, 2026)

Written during the import from claude.ai artifacts. Not a source doc: it records export losses and doc/canvas conflicts. Nothing below was resolved; each item needs a decision in the source doc or canvas.

## Export losses

| Doc | Lost in Markdown export | What was done |
| --- | --- | --- |
| `product/prd.md` › Roadmap | Embedded diagram "MVP roadmap · 5 phases, 4 gates" | Text kept as a table with an export note |
| `architecture/architecture-overview.md` | Embedded diagram "System context · 2 clients, 9 modules, 4 managed services" | Text kept as a table with an export note |
| `research/multi-industry-expansion.md` › Content architecture | Embedded diagram "content model · profile, industry pack, shared core" | Text kept as a table with an export note |
| All docs | Date and @mention chips | Kept as plain text ("Oct 31, 2026 · @CY") |
| `design/*.dc.html` | `support.js` (canvas runtime loaded by every board as `./support.js`) | Not recoverable from the export; boards are viewed on the claude.ai canvas. Noted in `design/README.md` |
| `README.md` | 10 links to sibling docs (ref chips) | Kept as plain doc titles; only the Design canvas link survived. TODO: relink to `docs/*.md` in the source if wanted |

## Doc ↔ canvas conflicts

| # | Topic | Docs say | Canvas shows |
| --- | --- | --- | --- |
| C1 | Number of email templates | README: "5 email templates"; registry intro: "5 email templates", layers table: "Emails · 4 templates"; PRD F-09 and roadmap P3: "4 email templates" | `Emails.dc.html` titled "Emails · 6 templates": signIn, reviewRequest, reviewReady, reminder, reportShared, deletionReminder |
| C2 | Feature count on IA board | Registry lists F-01…F-17 | `IA.dc.html` header: "5 sections, 18 screens, 15 features" (README also says 15) |
| C3 | Journal length target | Deep-dive F-07 Decision 2: change mockup from 150 to ~80 words; Scenarios: "write ~80 words" | `Journal.dc.html`: "96 / 150 words" |
| C4 | Explanation languages in MVP | AC-10.6 and deep-dive F-12: MVP ships Tiếng Việt and English only | `Settings.dc.html` and `Onboarding.dc.html` also offer 日本語, 한국어, 中文 (简体), Español |
| C5 | Tense path size and levels | PRD content strategy and deep-dive F-05: 8 tense units | `Tenses.dc.html` shows 8 units with Present Perfect as "Unit 3 · B1"; content pack has 26 tense units across A1–C1 and puts Present Perfect basics at A2 |
| C6 | Units per level | Content pack: 52 units over 5 levels | `Levels.dc.html` sample: B1 "9 of 20 units", B2 "0 of 22 units" |
| C7 | Word topics | AC-04.4 and `Phrases.dc.html`: code review, incidents, deployment & cloud, testing, meetings, daily life | Content pack: 96 words in 12 different topics (e.g. Daily work, Team and roles, Bugs and testing) |
| C8 | Artboard naming | Registry: artboards titled `S-xx · Name` | Boards for S01–S11 are titled `01 · …` to `11 · …`; S12–S18 use `S12 · …` |
| C9 | Journal length setting | Deep-dive F-07: length "adjustable in Settings" | `Settings.dc.html` has no journal length setting |
| C10 | Screen IDs on board titles | `IA.dc.html` text: "Screen IDs (S-xx) match artboard titles" | S01–S11 titles have no `S` prefix (same root as C8) |
| C11 | Section of S15 Practice | IA board and registry: S15 is a Learn tab, next to S16 and S17 | `canvas.json` places S15 in the "Teacher flow" row (y 3200); the Learn row holds S07 Role-play (a Write tab) and S08 Progress |
| C12 | Change order | Feature registry: registry row → PRD → canvas → copy | Canvas note "How to change the product": registry → IA board → screens (PRD and copy steps missing) |

## Canvas layout issues (for reference, not doc conflicts)

| # | Issue |
| --- | --- |
| L1 | Boards overlap: `Phone-Review` (y 0–1900) covers `Levels` (S16, from y 1600); `Phone-Settings` (y 0–1900) covers `Notebook` (S17) |
| L2 | Section notes overlap boards: "Learn, practice & progress" (y 1300) runs across the phone boards; "Design system v0.1" (y 4440) runs across `LearnerReport` (S18, y 3200–4600) |
| L3 | `canvas.json` › `order` follows creation order, not the IA (e.g. `Phone-Messages` after `Brand`, S15 after `Emails`); `design/README.md` lists boards in IA order instead |

## Doc ↔ doc inconsistencies (for reference)

| # | Topic | Conflict |
| --- | --- | --- |
| D1 | Habit mechanic | Deep-dive F-01 Decision 2 recommends a weekly goal and "never show a broken streak"; PRD AC-01.8 and Scenarios (PO decision Nov 1) use a daily streak with up to 2 freezes. Canvas follows the PRD |
| D2 | Requirements range | README handoff table: "US-01…US-11"; PRD has US-01…US-14 |
| D3 | Seed content size | PRD content strategy: "8 tense units, ~300 phrase pairs, ~200 exercises"; PRD seed pack line and content pack: 52 units, 79 practice items, 96 words, 15 placement items |
| D4 | Test-out quiz | Deep-dive F-05: 6 questions at ≥ 85%; Scenarios L6: 5 questions, pass ≥ 4 |
| D5 | Role-play length | AC-09.2: at most 6 turns; Scenarios happy path: 5–8 turns |
| D6 | Duplicate AC IDs | PRD has two AC-02.5 entries (code blocks excluded; Vietnamese-majority text) |
| D7 | Masking model in Phase 2 drafts | ADR-006 and architecture: private name list, learner confirms preview; PRD NFR-05: business rule sets, no user list (README already flags Phase 2 gaps) |
| D8 | Phase 2 drafts vs Phase 1 (other) | Drafts miss F-12…F-17 data and modules, AC-02.6 pre-checks, AC-10.12 confirm page, AC-10.13 lifecycle, explanation language (`explanation_vi`). Listed with IDs in `docs/architecture/reviews/2026-11-01-phase2-drafts-review.md` §4; Phase 1 wins |
| D9 | P0 roadmap row vs accepted ADRs | PRD roadmap P0: "Supabase auth and schema, Drizzle migrations"; ADR-009 (SQLAlchemy + Alembic) and ADR-012 (own email-link sign-in) were accepted on 2026-11-02. The build follows the ADRs; fix the PRD row at the claude.ai source |
| D10 | Explanation languages on the boards | S13 and S14 boards list six languages; AC-10.6 ships Tiếng Việt and English only (list is data-driven). The build shows the two MVP languages |
| D11 | Data download format | S14 board: "as a ZIP"; AC-10.4 only says "download all my data". P0 ships one JSON file (SPEC-002); decide ZIP when messages and journal exist (P2) |
| D12 | "Keep my account" in the reminder email | AC-10.13 says the learner "can cancel until then"; confirming deletion ends every session, so the email button leads to Sign in first. P0 ships sign in, then a banner on Settings. Decide whether the email should cancel in one tap (BA review, 2026-11-28) |
| D13 | Waitlist | A7 says "join the list", but no list is stored (NFR-05). P0 email makes no promise of a follow-up. Decide whether to store not-invited emails, with consent and retention wording |
| D14 | Invitation after deletion | AC-10.13 "everything else is removed" vs A12 "same email later is a new account". P0 keeps the `allowlist` row so A12 works |
| D15 | Time zone | The API stores `timezone` (default `Asia/Ho_Chi_Minh`); no AC or board shows it. P0 web sets it from the device without a visible setting |
| D16 | S12 copy "Open it on this device" | A2 allows another device and the API supports it. P0 web does not say "this device" |
| D17 | Onboarding "Work in another industry? Tell us" | The API stores only `role_other`. Industry free text is treated as P4 (Onboarding-Packs) |
| D18 | Industry in Settings | AC-10.3 "lets me change industry"; the Settings board shows a read-only pill and only one industry exists. P0 follows the board |
| D19 | X12 draft restore, X6 notice | X12 "draft restored after" and X6 "Updated on another device" are not in SPEC-002. P0 returns to the same screen after sign-in; drafts and the notice are not built |
| D20 | Board vs DS values | Input radius 12 px on screen boards vs `--radius-md` 8 px; phone gutter 16 px (DS, Phone-Today) vs 20 px (Settings board); card radius 20 px on SignIn/Onboarding vs 16 px in DS; body line-height 1.5 on boards vs token 1.6; 14 px text has no token. The web follows the tokens, and the screen board for gutter and card radius |
| D21 | Copy without a board | "Keep original" on-state hint, session-expired body (board X12 mentions a draft), waitlist and delete-confirm emails, not-found and error pages. Plain wording by the UX writing rules, for the designer to confirm |
| D22 | Ready screen and Today list | Always "6 phrases for clients" whatever the goal (A9 expects a real first session). P0 placeholder until sessions exist (P1) |
| D23 | F-15 Levels and F-16 Notebook have no roadmap phase | PRD scope lists both (Must, Should); the roadmap rows P0 to P4 name neither. P1 ships: P1 uses level A2 as a constant (AC-12.3); S16, S17, level check and "Save to notebook" are not built. Place them in a phase |
| D24 | Phrase pairs | AC-04.1 and the `Phone-Phrases` board need casual ↔ client-safe pairs; pack v0.1 has 96 single words and no pairs. P1 ships: Word cards only; pairs with pack v0.2 |
| D25 | Tense unit shape | AC-05.1 and the `Lesson` board (watch-out, pattern segments with notes, teammate and client pairs) vs unit fields in pack v0.1. P1 ships: Mapping in the plan §2; pairs block hidden when a unit has none |
| D26 | Guided practice size | `Phone-Tenses`: "Practise this · 7 questions"; AC-05.2: ≥ 80%; pack: 1 to 3 items per unit. P1 ships: Uses the unit's items; with 1 item the step is pass or fail |
| D27 | `rewrite` grading without AI | Pack: `ai_rubric`; P1 has no AI. P1 ships: Listed answers match; otherwise self-check against the sample, stored as self-graded, to be re-graded or ignored from P2 |
| D28 | Practice topics and types | AC-11.1 names six work topics, AC-11.3 five types; pack items have no topic and three types. P1 ships: Sets per level and kind; three types |
| D29 | English-only learners | AC-10.6 lets a learner choose English; `meaning_vi` and `explain_vi` have no English twin. P1 ships: Vietnamese shown for everyone on words and item explanations |
| D30 | Draft content and the P1 gate | BR-14: only `approved` items in production; every item is `draft`. P1 ships: Gate measured on staging (drafts allowed) or after expert approval; decide which |
| D31 | Session step 3 in P1 | AC-01.2: step 3 is "review messages" (AI, P2). P1 ships: A practice set stands in from SPEC-005; before that the session is shorter |
| D32 | Leave dialog copy | `SessionDone`: "Answers from this session are not saved yet"; T1: state is saved per step. P1 ships: Each rating is saved; dialog says progress is saved until 04:00 |
| D33 | When a session counts | Deep-dive F-01: step 1 and one more step; T9 (P2): step 3 submitted or 8+ minutes; AC-01.8: "finished sessions". P1 ships: Finished with at least one step done |
| D34 | "5 of 7 this week" | Calendar week or rolling 7 days is not stated; the board also shows a 14-day strip. P1 ships: Monday to Sunday in the learner's zone; the strip is the last 14 study days |
| D35 | Unlock rule before P2 | AC-05.2 needs one correct real use; real writing is checked only from P2 (deep-dive adds a 7-day fallback prompt, also AI-checked). P1 ships: Practice ≥ 80% opens the next unit in P1; the missing real use is shown (L4) and enforced from P2 for units opened after that |
| D36 | Earning a streak freeze | AC-01.8: "earned by practice", no number. P1 ships: 1 freeze per 5 counted sessions, at most 2 held (SPEC-007) |
| D37 | Time zone after travel | X7: "home time zone from Settings"; P0 silently saves the device zone (D15). P1 ships: The saved zone follows the device; a session keeps the study day it was created with |
| D38 | Word-card design | `Phone-Phrases` draws a pair card only; no layout for a single word, the strength pips rule, or Today's "nothing due" and "done" states. P1 ships: Stated rules in SPEC-003 (G1 to G4), for the designer to confirm |
| D39 | Session length in P1 | AC-01.2: 20 minutes adds a role-play (P4). P1 ships: The 10 / 20 choice is stored and shown; both give the same plan until role-play exists |
| D40 | Catch-up days for 200 overdue | T3: "spread over 5 days"; SPEC-003 and the build: ceil((200 − 40) / 40) = 4. P1 ships: 4 |
| D41 | Direction of a card that returns after Again | BR-24: first sight is English → meaning; a new card rated Again returns in the same warm-up with `reps = 1`. P1 ships: The returning card is already "produce" (meaning → English) |
| D42 | 10 / 20 minutes and the warm-up | AC-01.1: the length choice; the warm-up is bounded by the 40-card cap, not by the minutes. P1 ships: 40 due cards give a 14-minute estimate at either setting |
| D43 | Start over and rated cards | T1: "Start over" plans again; cards already rated keep their new schedule. P1 ships: Rated cards leave tonight's queue; only unrated ones are carried into the new session |
| D44 | Units below the start level | AC-05.3 and AC-12.5: lower levels stay open for review; F-15 is not placed (D23). P1 ships: The path lists A2 to C1; A1 tense units are not shown |
| D45 | Path size and numbers | `Tenses` boards: 8 units, "Unit 3 · B1" (C5); pack: 21 tense units from A2. P1 ships: Numbers run over the whole path: "Unit 8 · B1", "2 / 21 done" |
| D46 | Unlock line | The boards print it in Vietnamese and include the real-use half. P1 ships: English UI copy, practice half only; the missing real use is one line after a pass |
| D47 | Final punctuation | `Exercises` board: final punctuation ignored; pack README: case, spaces, apostrophes. P1 ships: Final `.`, `!`, `?` ignored for all three types |
| D48 | "Use it for real" in P1 | AC-05.1 names the step; nothing can check it before P2. P1 ships: The prompt is shown; "Done" marks it seen |
| D49 | L5 "Ask your teacher" | L5: link if a teacher exists; no teacher flow before P3. P1 ships: No link |
| D50 | Section chips with one tab | `Phone-Tenses` shows five Learn tabs. P1 ships: Only "Tenses" until SPEC-005 and SPEC-006 add theirs |
| D51 | `Lesson` vs pack fields | Board: coloured pattern segments with notes, teammate and client pairs; pack: `form` lines, no pairs. P1 ships: One segment per `form` line; watch-out from the first common mistake; pairs hidden |
| D52 | Rating buttons | `Phrases` (desktop) draws pills without intervals and Easy in the success colour; `Phone-Phrases` shows the interval under each label and Good in the accent colour. P1 ships: The phone style (intervals, Good in accent) at both widths |
| D53 | Session inside the app shell | `Phrases` and `SessionBar` put the session inside the app shell with the side navigation; SPEC-003 renders `/session/` and `/session/done/` without it. P1 ships: No app shell in a session |
| D54 | Draft kept across sign-in | X12 says a draft is restored after signing in again; the optional "Type it first" text stays in the browser only. P1 ships: The typed text is not kept across sign-in; ratings already saved are |
| D55 | Small session rules | A card that returns after Again shows three identical "1 day" intervals; Start over asks no confirmation; Today's "done" line counts only the finished session. P1 ships: As described, for the designer and Product Owner to confirm |
| D56 | One session per study day | T6 offers "one more" after a finish; BR-17 allowed a new start once the plan had work. P1 ships: One planned session per study day; "one more" is P2; raising the new-card cap after finishing no longer gives a second session that night |
| D57 | When a unit is `done` | AC-05.2: a pass opens the next unit. P1 ships: A unit is `done` only after the step 4 tap, but the next unit opens on the pass, so `current` and tonight's step can stay on an earlier unit's step 4 |
| D58 | Pack edits and unlocks | Unlocks follow pack order. P1 ships: Inserting or approving an earlier unit can re-lock later units; accepted for pack v0.1 |
| D59 | Path column with 21 units | `Tenses` boards draw 8 units in a full-height column. P1 ships: On wide the path is a sticky aside capped at the viewport height with its own scroll, scrolled to the viewed unit; on the phone it stays a collapsed "Your path" panel |
| D60 | Exercise options and Check | `Exercises` board: A/B/C keys on the options and Check enabled before a choice, drawn in the muted style. P1 ships: Radio circles and Check disabled until there is an answer; the board's muted disabled style failed axe colour contrast in e2e and was reverted to the shared disabled button |
| D61 | Rewrite without AI | `Exercises` note: when AI is unavailable the app "compares with a sample answer and continues". P1 ships: The learner compares and grades it ("Mine matches" / "Not yet", D27) |
| D62 | Today with a tense step | `Main` board: step title and detail differ from the SPEC-004 copy; Tonight's pattern is drawn on the phone only; the board's compact lesson shows the Vietnamese gloss. P1 ships: SPEC-004 copy ("{title}", "Step {step} of 4 · {name}"); Tonight's pattern at both widths; the compact Lesson keeps the gloss for Vietnamese learners |
| D63 | Fill card prompt and label | `Exercises` board fill card. P1 ships: The sentence with the gap is the prompt (18 px, weight 600) and "Type the missing words" is the input's label. Accepted in the PR #22 design review |
| D64 | Wide unlock line | `Tenses` board: the unlock line sits beside Continue. P1 ships: On wide the unlock line is on its own row above Continue. Accepted in the PR #22 design review |
| D65 | Phone path rows | `Phone-Tenses` board path rows. P1 ships: 24 px state circles with a state line under the title, each row a 44 px target. Accepted in the PR #22 design review |
| D66 | Goal line and L5 line | `Tenses` and `Phone-Tenses` boards show no goal line. P1 ships: The English goal line under the unit title at both widths, and the L5 "another way" line shown as an overline. Accepted in the PR #22 design review |
| D67 | Sets by topic | AC-11.1 and the boards: six work-topic sets; pack items have a level and a unit, no topic. D28 planned sets per level and unit kind, but only 6 of those 10 pools reach 7 items. P1 ships: One set per level, A1 to C1, tense and pattern items together, shown when the pool has 7 or more visible items. Topic sets wait for pack v0.2 |
| D68 | "From your mistakes" | AC-11.2 and the boards build it from messages and the journal ("Built from your messages on …", "From your message on …"); those are P2. P1 ships: "Missed in practice": questions whose latest first try in the last 60 days was wrong. The two message lines are not shown |
| D69 | Five question types | AC-11.3 and the board note say five; the pack has `choose`, `fill`, `rewrite`. P1 ships: The types present rotate; the note says "Question types rotate" with no number |
| D70 | Size of the missed set | AC-11.5: 7 to 10 questions. P1 ships: The missed set has 1 to 10 and is not padded; level sets have 7 to 10 |
| D71 | "Returns later in the set" | AC-11.4 does not say when or how often. P1 ships: Once, after the last new question; the score counts first tries; guided practice (BR-28) is unchanged |
| D72 | Explanation language | AC-11.4: in the chosen language; the pack has only Vietnamese item explanations and an English unit rule. P1 ships: The same feedback as guided practice (SPEC-004): the Vietnamese line when the gloss is on, and the English key rule |
| D73 | Session step 3 | D31: a practice set stands in until P2. Size and choice were open. P1 ships: 7 questions; the missed set when it has 3 or more, else the level set of the current tense unit. The step can take the plan past the session length |
| D74 | Skills and counts on a set | Boards: "Tense · Tone · Phrases", "10 Qs" for every set. P1 ships: Skills come from the unit kinds in the pool ("Tenses · Patterns"); the count is the real one (C1 has 7) |
| D75 | Which levels are open | AC-12.5 and D44: the tense path hides A1 and locks later units. P1 ships: Every level set is open to every learner, A1 included; nothing is locked in Practice |
| D76 | Library content | `Phrases` board: "186 phrases and words · 41 from your fixes", pair cards, sources "Your correction", "Teacher", "Levels · B1". P1 ships: 96 single words, source "Starter" only; the count line is "{total} words · {started} started" |
| D77 | Topic names | AC-04.4 lists six topics; the board lists situations; the pack has 12 other topic names, two pairs of them near duplicates. P1 ships: The pack's 12 topics as chips, in pack order |
| D78 | L7 note suggestion | L7: suggest rewriting the card as a notebook note; F-16 Notebook is in no roadmap row (D23). P1 ships: The card is paused and can be brought back; no note prompt |
| D79 | Leech count | L7: "after 6 lapses"; nothing on what happens next or on an Again inside one warm-up. P1 ships: Every 6th lapse pauses; an Again on a card that returns in the same warm-up counts as a lapse |
| D80 | Review outside the session | AC-04.5 caps reviews at 40 a night; AC-01.8 counts sessions. P1 ships: Due cards only, no new cards, batches of 10 with no nightly cap; it does not count for the streak |
| D81 | Again outside the session | BR-23: an Again returns once in the same warm-up. P1 ships: Outside the session the card is due the next day and does not return |
| D82 | L8 "nearest topic" | L8 does not define it. P1 ships: The topic with the most due cards; if nothing is due anywhere, the day of the next review |
| D83 | Library on a phone | Only the desktop `Phrases` board has the library; `Phone-Phrases` is the review card (G7). P1 ships: One column of the desktop cards, chips in a scrolling row, a full-width switch |
| D84 | Words below the start level | BR-25: levels below A2 are never introduced; D44 hides A1 tense units. P1 ships: A1 words are listed in the library and stay "Not started" |
| D85 | Outside ratings and tonight's warm-up | D43 covers cards rated before a restart. P1 ships: A session card rated outside after the session started counts as rated in the warm-up |
| D86 | Freeze storage and earning | The plan sketched a `streak_freezes` table; D36 says 1 per 5 counted sessions. P1 ships: Freezes are derived from counted days; 1 per 5 full sessions, the counter restarts at 5 even when 2 are held; light days do not earn |
| D87 | What counts for the habit | T5: Quick 5 "counts as a light session"; SPEC-006 left the outside review open. P1 ships: Full and quick sessions count the day; a review outside the session, a practice set or a unit from Learn do not |
| D88 | Quick 5 and one session a day | T5 does not say what happens later that evening; D56: one planned session per study day. P1 ships: A finished quick session is the day's session; the board's "Review 10 phrases" becomes the real count, at most 10 |
| D89 | Welcome back | `Edge-Account` shows the freeze line and the catch-up in one card and "after a long break" without a number. P1 ships: One card: "freeze kept" when every missed day was frozen, else "new streak"; the catch-up line when there is one; no missed-day count |
| D90 | One-click change or stop | T8: one click from the footer; AC-10.12: scanners follow links. P1 ships: The link opens a page; one button acts. The page has no board (G8) |
| D91 | Reminder email text | `Emails` board: third line "Your messages from today" (P2); footer "Change or turn off reminders in Settings". P1 ships: Lines from tonight's real plan; the footer links to the no-sign-in page |
| D92 | When the reminder is sent | AC-01.7: "at my chosen time" and "no session was started". P1 ships: Within 90 minutes after the chosen time, with a 15-minute schedule; any session row of the study day blocks it; no email when the plan is empty |
| D93 | Reminder link lifetime | Not specified. P1 ships: 30 days; it only reads and sets the reminder time |
| D94 | Freeze count on Today | Boards show "12-day streak · 5 of 7 this week" with no freeze count. P1 ships: The count is added to the habit line; frozen days are marked in the 14-day strip |
| D95 | Nothing due tonight | T4 "nothing due" and the `Main` empty state assume a night can be empty; BR-32 plans a practice step whenever a set is available, and level sets always are in preview. P1 ships: With every phrase scheduled later and the path done, tonight is one practice set; "Nothing due tonight" shows only when no set is available (production until pack rows are approved). Product Owner to confirm |
| D96 | Practice list layout | `Practice` board: one "Sets" list with "From your mistakes" as its first, violet row and a question panel always open. `Phone-Practice`: kicker "From your mistakes · 7 due" over the skills. P1 ships: At both widths the missed card (title with the count on the right, skills, note) above a "Level sets" list; on wide the panel shows the default set's start card until a set is picked, and picking a row starts that set |
| D97 | Practice question panel | `Practice` board: the set name and count left of a short bar, a question-type kicker over the prompt, and Check inline with a "From your message" footer. P1 ships: The shared `RunView` (D60, D63): full-width bar with "{set} · n / N" on the right, no type kicker, Check below the options; a returned question adds the "You missed this one earlier" line and "Again n / N" (no board, SPEC-005 Q8) |
| D98 | Phrases topic control | `Phrases` board: a "Topic" select in the header and a separate row of situation chips with "All due" first. P1 ships: One row of pack-topic chips (toggle buttons) with "All topics" first, no select; on a phone the row scrolls sideways, on wide it wraps |
| D99 | Review header outside the session | `Phrases` board imports `SessionBar` above the header and shows "2 / 6 · Delay & apology" on the card. P1 ships: No session bar on Learn › Phrases; the card line reads "{count} left · {topic}" (there is no fixed total outside the session) |
| D100 | Library card body | `Phrases` board: pair cards with Teammate and Client rows. P1 ships: A word card: topic and "Starter" on the top line, term with part of speech, the Vietnamese meaning, the example on a tinted row, and a state line (strength pips whose "Strength N of 5" label is for assistive tech only, "Due today", "Next review in N days", "Not started", or "Paused" with "Bring it back") |
| D101 | Again label outside the session | `Phone-Phrases` board: "Again · today". P1 ships: In the warm-up "Again · today" (BR-23); on Learn › Phrases the real interval, "Again · 1 day" (D81) |
| D102 | Leech notice and Phrases empty states | No board (SPEC-006 Q8). P1 ships: The notice replaces the next card (heading, body, "Continue" and "See it in the library", docked on a phone; in the warm-up the library button asks through the leave dialog first); empty states are a line plus one docked action (the suggested topic, or "Browse the library"); built from tokens and existing components, screenshots `s06-leech*`, `s06-empty-*`, `s06-review-no-cards`, `s06-phrases-done` for the designer |
| D103 | Phrases review details | `Phrases` and `Phone-Phrases` boards: a pill Reveal button, a one-line "Type it first" input, the prompt label "Say it to a client", the meta line "From your correction on Oct 31 · seen 3 times", two separate mode pills, "Review 6" fixed. P1 ships: A full-width Reveal button, a two-line textarea, the label "Say it in English" (or "What does it mean?" for a first sight), the meta "Starter · seen N times", one segmented tab list for the mode, and a Review count that follows the selected topic. On a phone the mode switch and topic chips stay pinned under the header while the page scrolls (no board, D83) |
| D104 | Habit copy keys | SPEC-007 lists `session.done.freezeEarned` and `reminder.*`; the Feature registry gives F-01 the `today.*` prefix and the copy test allows only registry prefixes. P1 ships: `today.sessionDone.freezeEarned` and `today.reminder.*`, plus `today.habit.withFreezes` to join the freeze count to the habit line |
| D105 | Welcome back card actions | `Edge-Account` T2 + T3 card: the catch-up numbers as bullets and a "Start catch-up" button inside the card. P1 ships: The card holds the title, the variant line and "Tonight is a short catch-up."; the numbers stay in the plan card and the plan's docked Start reads "Start catch-up", so Today has one Start. The board's "After a long break" bullet became the new-streak variant line |
| D106 | Reminder email footer | `Emails` board: footer "Sent at 21:00.". P1 ships: "You asked for a reminder at {time}." with the learner's chosen time, because the email can go out up to 90 minutes after it (D92) |
| D107 | Quick 5 after a raised daily cap (known issue) | BR-36: the quick queue reads the same new-card allowance as the full plan. P1 ships: after a full session was started that day, a Quick 5 restart the same day ignores a daily cap raised that day; the fix needs a `size` argument on `phrases.build_queue` and is not done in P1 |
| D108 | Habit copy and flow notes from browser QA (no change in P1) | P1 ships as is: the welcome card says "Tonight is a short catch-up." even when the catch-up plan takes about 20 minutes, and "Start catch-up" drops the "about N min" hint; the reminder email footer repeats "Change the time or stop reminders." before the two links (API template, see D106); Start over on a Quick 5 rebuilds from the cards still due, so it can be shorter than the first run |

## Repo reorganisation (Nov 1, 2026)

Files were moved into topic folders and given YAML front matter (title, type, phase, status, owner, source URL). Body text was not changed. Path map: `prd.md`, `feature-registry.md`, `feature-deep-dive.md`, `scenarios.md` → `product/`; `ux-writing.md` → `ux/`; `content-pack.md` → `content/`; `multi-industry-expansion.md` → `research/`; `phase2/architecture.md` → `architecture/architecture-overview.md`; `phase2/system-design.md` → `architecture/system-design.md`; `phase2/adrs.md` → `adr/adrs.md`; `IMPORT-NOTES.md` → `_meta/import-notes.md`. Front matter `status` and `owner` are filled only where `README.md` › Docs states them.

## Design folder index (Nov 1, 2026)

Added `design/README.md` (repo-only index: board → S-xx → F-xx, phone views, DS, shared components, spec boards) and logged C10–C12, L1–L3 and the `support.js` export loss. No board or `canvas.json` was changed.

## Docs index merged into README (Nov 1, 2026)

`docs/index.md` was merged into `docs/README.md` as the repo-only section **Repo map (local)**, below a `BEGIN repo-local` marker, to follow the workspace convention `README.md` = folder index. The mirrored body above the marker is byte-identical to the export; front matter gained `local_sections`. On re-export, replace only the text above the marker.
