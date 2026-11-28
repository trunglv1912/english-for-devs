---
title: "English for Devs — Scenarios: happy paths & edge cases"
type: product
phase: 1
source: https://claude.ai/artifact/763yBQSw9KqLNwLPDDUnnx
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — Scenarios: happy paths & edge cases

Oct 31, 2026 · @CY

## How to read this doc

Each feature has one **happy path** (numbered steps) and a table of **edge cases**. Every edge case says who raised it, what the product does, what the learner sees, and which screen or state board shows it.

| Tag | Lens | Typical question |
| --- | --- | --- |
| **U** | User | "What do I see, and is it fair to me?" |
| **P** | Product | "Does this keep the habit, the trust and our principles?" |
| **E** | Engineering | "What breaks: data, time, AI, network, security?" |

| Priority | Meaning |
| --- | --- |
| **P0** | Must be designed and built for MVP; breaks trust, privacy or the core loop |
| **P1** | Design now, build in MVP if time allows; a copy line or fallback is enough |
| **P2** | Log as known; handle later |

**Rules every edge case follows**

1. Never lose the learner's text. Draft first, AI second.
2. Fail closed on privacy; fail open on learning (offer the non-AI path).
3. No guilt. Missed days, pile-ups and level drops are framed as normal.
4. One clear next action per state, in plain words.
5. Teachers see only what the learner chose to share, already masked.

**Top changes this analysis led to** (details in the last section): a sign-in confirm step against email scanners, a cap and "catch-up" mode for overdue reviews, a "Vietnamese text detected" hint on paste, a short-message and no-error state, a session that survives leaving mid-way, a report link that dies at once on stop-sharing, and an empty report for a new learner.

## Cross-cutting edge cases

These apply to every screen. Feature tables below do not repeat them.

| # | Lens | Case | Product behaviour | What the learner sees | Pri |
| --- | --- | --- | --- | --- | --- |
| X1 | E | Network drops while typing | Drafts autosave locally every 2 s and on blur; sync when back | Quiet "Offline · saved on this device" line; nothing lost | P0 |
| X2 | E | AI call slow (> 20 s) | Job keeps running server-side; result stored | "Still checking… you can leave; it'll be in Today's messages" | P0 |
| X3 | E | AI fails after 3 retries | Keep text and masked copy; no charge to budget | "We couldn't check this. Your text is saved. Try again" | P0 |
| X4 | P | Monthly AI budget reached | AI features pause; non-AI learning keeps working | Banner with reset date + what still works | P0 |
| X5 | E | AI returns unsafe or off-format output | Schema check; one retry; else treat as X3 | Same as X3, never raw model text | P0 |
| X6 | U/E | Two devices or tabs at once | Last write wins per field; sessions are server state | "Updated on another device" toast, then refresh | P1 |
| X7 | E | Time zone change or travel | "Today" uses the learner's home time zone from Settings; day ends at 04:00 local | Session counts stay correct after late nights | P1 |
| X8 | U | Learner writes partly in Vietnamese | Detect language; explain in Vietnamese, ask for English version | See message review M6 | P0 |
| X9 | U | Very slow device or 3G | Pages under 200 KB JS on first load; skeletons, no spinners over 1 s | Skeleton rows | P1 |
| X10 | U | Screen reader, keyboard only | Every control reachable; live regions for AI results; no colour-only meaning | Focus moves to the result heading | P0 |
| X11 | U | Text zoom 200%, phone 320 px | Layouts wrap; bottom tab bar stays; no horizontal scroll | — | P1 |
| X12 | E | Session expires mid-task | Silent refresh; if impossible, keep draft and ask to sign in again | Sign-in sheet; draft restored after | P0 |
| X13 | P | Learner pastes someone else's private data at scale (e.g. a customer list) | Masking still runs; size cap 1,500 chars; flag > 5 masks | "Lots of private details here. Only masked text is sent." | P1 |
| X14 | E | Prompt injection inside pasted text ("ignore your rules…") | Pasted text is data inside a fixed template; output schema enforced | Normal feedback; injection treated as text | P0 |
| X15 | P | Product name or pack changes later | All copy uses tokens; no hard-coded names | — | P1 |

## Account, sign in and onboarding (F-12)

**Happy path**

1. S12: enter email → Continue → "Check your inbox".
2. Open the email on the same device → tap Sign in → a confirm page with one button "Continue to {product.name}" → signed in.
3. New account: S13 three steps (language + role, goal, session), each with Skip → "Your first session is ready" → Start → S01.
4. Returning account: straight to S01.

**Edge cases**

| # | Lens | Case | Product behaviour | What the learner sees | Pri |
| --- | --- | --- | --- | --- | --- |
| A1 | E | Corporate email scanner (e.g. Outlook Safe Links) opens the link first and burns the one-time token \[1\]\[2\] | The emailed link opens a **confirm page**; only its POST button consumes the token; HEAD/GET never sign in | Extra tap: "Continue to {product.name}" | P0 |
| A2 | U | Link opened on another device (laptop email, phone tap) | Allowed; the session starts on the device that confirms | — | P1 |
| A3 | U | Link expired (> 15 min) or already used | Clear page, one button to send a new link with the email prefilled | "This link has expired. Send a new one" | P0 |
| A4 | E | Many requests for one email | Max 5 links / hour per email and per IP; same response either way | "Check your inbox" (no hint of limits or of whether the account exists) | P0 |
| A5 | U | Typo in email (gmial.com) | Suggest common domain fix before sending | "Did you mean minh@gmail.com?" | P1 |
| A6 | U | Email never arrives | Resend after 30 s; tips: spam, company filters | "Nothing yet? Check spam, or resend" (already designed) | P1 |
| A7 | P | Invite-only: email not on the allowlist | Same "Check your inbox" screen; email says "not open yet, join the list" | No enumeration in UI | P0 |
| A8 | U | Learner quits onboarding at step 2 | Answers so far are saved; next sign-in resumes at step 2; Skip fills defaults | "Pick up where you left off" | P1 |
| A9 | U | Skips every step | Defaults: Tiếng Việt, Software engineer, "Sound professional with clients", 10 min, 21:00 | Ready screen still shows a real first session | P1 |
| A10 | U | Picks "Something else" as role | General workplace pack; ask for the role in free text (optional) | — | P2 |
| A11 | E | Signs in on a shared computer, forgets to sign out | 30-day session; "Sign out everywhere" in Settings | — | P1 |
| A12 | P | Deletes account, then signs up again with same email | Treated as new; nothing restored (deletion is final after the 30-day grace) | Fresh onboarding | P1 |

## Evening session and Today (F-01)

**Happy path**

1. 21:00 reminder (only if no session today) → S01 Today shows tonight's 3 steps and the time.
2. Step 1 Phrases review → Step 2 Tense step → Step 3 Messages or Journal. The session bar shows where I am.
3. Finish → "Session done" with what moved (phrases learned, one mistake fixed) → counts toward sessions this week.

**Edge cases**

| # | Lens | Case | Product behaviour | What the learner sees | Pri |
| --- | --- | --- | --- | --- | --- |
| T1 | U | Leaves mid-session, returns later or next morning | Session state is saved per step; resumable until 04:00 local | Today: "Continue tonight's session · step 2 of 3" | P0 |
| T2 | U | Missed several days | Daily streak (decided Nov 1) with up to 2 streak freezes earned by practice; a freeze covers a missed day automatically. Copy never shames; weekly count (5 of 7) shown beside it | "A freeze kept your 12-day streak" or, after a break, "Welcome back. Start a new streak tonight" | P0 |
| T3 | U | Returns after 2+ weeks with 200 phrases overdue | Catch-up mode: cap 40 reviews/day, oldest-first by priority, rest spread over the next days \[3\]\[4\] | "40 tonight. The rest are spread over 5 days" | P0 |
| T4 | U | Nothing due and no messages | Session still has 3 steps: new phrases from my level, next tense step, a journal prompt | — | P1 |
| T5 | U | Has only 5 minutes | "Quick 5": phrases only; counts as a light session | Secondary button on Today | P1 |
| T6 | U | Wants more after finishing | Offer one extra (practice set or role-play); never auto-chain | "Done for tonight. One more?" | P2 |
| T7 | E | Reminder fires but session already done on another device | Server checks before sending | No email | P0 |
| T8 | U | Reminder at a bad time or annoying | One-click change or stop from the email footer (no sign-in) | — | P1 |
| T9 | P | Learner games the count (opens and closes) | A session counts only when step 3 is submitted or 8+ minutes of activity | — | P2 |

**Design note.** Duolingo found that some slack keeps people going: letting learners hold two Streak Freezes raised daily active learners and did not make them skip more \[5\]. We keep a daily streak (PO decision) and add the same slack: freezes, plus a weekly count so one missed day never feels like failure.

## Message review, masking and rewrite (F-02, F-03, NFR)

**Happy path**

1. S02: pick audience (Teammate / Manager / Client) and channel → paste a message.
2. "What AI sees" preview shows masked items → Check.
3. S03: up to 3 priority issues, tone fit, a rewrite box per issue → rewrite each → "Ready to send" version to copy.
4. Phrases from fixes go to S06; errors go to the mistake log (S08).

**Edge cases**

| # | Lens | Case | Product behaviour | What the learner sees | Pri |
| --- | --- | --- | --- | --- | --- |
| M1 | U | Message is already good | 0 priority issues; still one "sound even more natural" idea, optional | "✓ Ready to send as is" (designed) | P0 |
| M2 | U | Very short ("ok", "thanks!") | Under 4 words: no AI call; tip to paste a longer one | "Too short to review. Try a full sentence or two" | P1 |
| M3 | U | Too long (> 1,500 chars, e.g. a whole email thread) | Hard cap with live counter; suggest the part I wrote | "1,620 / 1,500. Paste only the part you wrote" | P0 |
| M4 | U/E | Contains code, stack trace, logs | Code blocks and traces are excluded from review and masked as \[CODE\] | Chip "Code skipped" in preview | P1 |
| M5 | U | More than 3 issues | Show the 3 that matter most for the audience; the rest go to the log silently | "3 priorities. 2 smaller notes saved to your log" | P0 |
| M6 | U | Pasted text is mostly Vietnamese | No grammar review; offer to write it in English first, with hints | "This looks like Vietnamese. Write it in English and we'll check it" | P0 |
| M7 | U | Disagrees with feedback | "Not right?" on each issue → reason (wrong, too formal, our team says it) → issue removed from log | Issue marked "You disagreed" | P1 |
| M8 | U | Rewrite still wrong | Re-check that one sentence; after 2 tries show the model sentence | "Close. Here's one way to say it" | P0 |
| M9 | U | Skips rewrite and leaves | Issue stays "rewrite pending"; shows in Today; never blocks the next message | "3 issues · rewrite pending" (designed) | P1 |
| M10 | E | Masking misses a name | "Mask" on selected text in preview; app remembers it (NFR) | Chip appears in preview | P0 |
| M11 | E | Masking fails or times out | Fail closed: nothing sent | "Couldn't mask this text. Nothing was sent to AI" | P0 |
| M12 | U | Over-masking breaks meaning ("Apple" the fruit) | Unmask for this check only | Toggle chip off | P1 |
| M13 | P | Same message pasted twice | Detect duplicate within 24 h; reuse result, no new AI cost | "You checked this at 20:41. Open result" | P1 |
| M14 | U | Audience picked wrong | Change audience on S03 → re-check tone only | — | P2 |
| M15 | E | Original-text storage opt-in is off | Server keeps only masked text. The browser holds the label→name map for this page and swaps names back on Copy; the map is never sent or stored | "Copy with real names" on this device; after a reload: "Copy (labels kept)" | P0 |

M15 is a real friction point: without stored originals, the final version would contain labels. Swapping names back in the browser keeps the privacy promise and the convenience; after a reload the copy keeps labels and says so.

## Learning: Levels, Tenses, Phrases, Practice (F-15, F-05, F-04, F-13)

**Happy path**

1. S16 Levels shows "You are here: B1" with Tenses, Sentence patterns and Words.
2. Open the in-progress unit → S05 four steps (notice, rule, practice, use in real writing) or a pattern in S06.
3. Practice sets (S15) mix my own mistakes first, then new items.
4. Core units done + ≥ 80% practice + patterns used ≥ 5× in real writing → "B1 complete" → B2 opens as current.

**Edge cases**

| # | Lens | Case | Product behaviour | What the learner sees | Pri |
| --- | --- | --- | --- | --- | --- |
| L1 | U | Never takes the level check | Start at A2; after 3 reviewed messages, suggest a level from evidence | "Your writing looks like B1. Move there?" | P1 |
| L2 | U | Level check says A2 but learner feels B1 | Can pick any level; lower levels stay open; no gate on content | Level cards are all tappable (designed) | P1 |
| L3 | U | Rushes the check, scores much lower than real writing shows | Use the higher of check vs evidence after 2 weeks; never auto-demote | — | P1 |
| L4 | P | Practice ≥ 80% but never uses the pattern in real writing | Level stays open; show what's missing in one line | "2 of 5 real uses. Try it in tonight's message" | P0 |
| L5 | U | Fails a tense step 3 times | Show the rule again with 2 worked examples; next step stays locked; "Ask your teacher" link if a teacher exists | "Let's look at it another way" | P1 |
| L6 | U | Wants to skip a unit already known | "Test out": 5 questions; pass ≥ 4 → unit done | Post-MVP (deep-dive) | P2 |
| L7 | U | Phrase marked "Again" many times (leech) | After 6 lapses: pause the card, suggest rewriting it as a notebook note | "This one keeps slipping. Save a note in your words?" | P1 |
| L8 | U | Topic filter has no items | Empty state with nearest topic | "No phrases in Meetings yet. Try Status update" | P1 |
| L9 | E | Content updated (phrase corrected) after learner studied it | Content items are versioned; learner progress stays; changed text marked | Small "Updated" tag | P2 |
| L10 | U | Practice answer is right but phrased differently | AI or rule check accepts close variants; show the model answer as "another way" | "Correct · another way: …" | P0 |
| L11 | P | C1 learner finds A1–B1 content useless | Levels below the current one fold to one line; never shown in sessions | — | P1 |

## Journal, Role-play and Notebook (F-07, F-08, F-16)

**Happy path**

- **Journal:** prompt + 4 target phrases → write \~80 words → Check (masked) → feedback → optional Send to teacher.
- **Role-play:** pick persona and goal → 5–8 turns → debrief with 2–3 fixes → phrases saved.
- **Notebook:** "Save to notebook" on any feedback, phrase or unit, or write a free note → find it later by type or search.

**Edge cases**

| # | Lens | Case | Product behaviour | What the learner sees | Pri |
| --- | --- | --- | --- | --- | --- |
| J1 | U | Blank page, no idea what to write | Three starter lines from today ("Today I fixed…") | Chips above the editor | P1 |
| J2 | U | Writes 400 words | Accept; review the first 250 words; say so | "We checked the first 250 words" | P1 |
| J3 | U | Writes about personal or sensitive life events | Same masking; never sent to a teacher unless chosen per entry | — | P0 |
| J4 | U | Edits an entry after feedback | Keep both versions; feedback marked "for the earlier version" | Version note | P2 |
| J5 | U | Journal entry already sent to teacher, then deleted | Teacher's copy is removed from the link; review in progress ends | "Removed. Lan can no longer see it" | P0 |
| R1 | U | Stuck mid role-play | "Hint" gives one phrase; "End and review" anytime | — | P1 |
| R2 | U | Replies in Vietnamese | Persona stays in English; one-line nudge | "Try it in English — a hint is below" | P1 |
| R3 | E | Persona drifts or says something inappropriate | Fixed persona prompts + output filter; end and apologise if filtered | "Let's restart this scene" | P0 |
| N1 | U | Saves the same item twice | Merge: one note, both sources listed | "Already in your notebook. Opened it" | P1 |
| N2 | U | Notebook grows to 500 notes | Search + type filter + level filter; newest first; virtualised list | — | P1 |
| N3 | U | Wants to study notes | "Review these" turns selected notes into phrase cards (opt-in) | Button on filter view | P2 |
| N4 | P | Teacher asks to see the notebook | Never shared by design; learner can copy a note into a review request instead | — | P0 |
| N5 | U | Deletes a note by mistake | Undo toast for 10 s; then permanent | "Note deleted · Undo" | P1 |
| N6 | E | Notes may contain private names | Notes are not sent to AI, so no masking needed; stored encrypted like all user content | — | P1 |

## Teacher review and Learner report (F-09, F-17)

**Happy path**

- **Item review:** learner picks 1–3 items → S09 Send to teacher → email.reviewRequest → teacher opens S10 (no account), agrees/disagrees with AI notes, comments, rates → Submit → email.reviewReady → learner reads in S11 and acknowledges.
- **Learner report:** learner turns on "Share progress report" for Lan → email.reportShared → teacher opens S18 any time; data refreshes Sundays → teacher plans their own lesson → optional "Note for Minh" → arrives in S11.

**Edge cases**

| # | Lens | Case | Product behaviour | What the learner or teacher sees | Pri |
| --- | --- | --- | --- | --- | --- |
| K1 | U | Teacher's email typed wrong | Show the address back before sending; bounce → notify learner | "Email to lan.phan@… bounced. Fix it?" | P0 |
| K2 | U | Teacher never responds | Link valid 7 days; learner may remind once after 3 days; then expires | "No reply yet · Remind once" | P1 |
| K3 | U | Teacher opens an expired link | Polite page; ask the learner for a new link (no data shown) | "This link has expired. Ask Minh to send it again" | P0 |
| K4 | E | Link forwarded to someone else | Link is a secret; we show learner first name only, masked text only; learner can revoke | Footer "Not you? Tell Minh" | P1 |
| K5 | U | Teacher submits half the review | Autosave draft on the teacher's browser; Submit stays enabled with "2 of 3 answered" | — | P1 |
| K6 | U | Learner already rewrote the item before teacher replied | Teacher sees the version sent; learner sees feedback against that version | Tag "Your earlier version" | P2 |
| K7 | P | Teacher disagrees with AI | Teacher verdict wins in the learner view; AI item hidden; counts in quality metrics | "Your teacher changed this" | P0 |
| G1 | U | New learner shares the report on day 1 | Report shows an empty state with what appears when | "Minh just started. The first weekly report arrives Sunday" | P0 |
| G2 | U | Learner stops sharing | Link stops working at once; teacher sees an ended page | "Minh stopped sharing this report" | P0 |
| G3 | U | Learner has two teachers | One switch per teacher; separate links; each can be stopped alone | — | P1 |
| G4 | U | Inactive week (0 sessions) | Report still updates and says so plainly; no blame language | "No practice this week" | P1 |
| G5 | P | Teacher wants recommendations or a lesson plan | Out of scope by principle; signals only describe data | Copy never says "teach", "assign", "plan" | P0 |
| G6 | P | Signals mislead because data is thin | No signal unless ≥ 3 data points in 2+ weeks; else "Not enough data yet" | — | P0 |
| G7 | E | Report scraped or cached by a link previewer (Slack unfurl) | Link page sends no-index headers and an empty preview; data only after load | Generic preview card | P1 |
| G8 | U | Teacher note arrives while learner is mid-session | Badge on Feedback only; no interruption | Badge "1" | P2 |

## Progress, Settings and data rights (F-06, F-12)

**Happy path**

- **Progress:** weekly numbers, mistake log with 4-week trend, tone by audience, then vs now, weekly confidence check.
- **Settings:** change Your work, language, appearance, session, teachers and sharing; download data; sign out; delete account.

**Edge cases**

| # | Lens | Case | Product behaviour | What the learner sees | Pri |
| --- | --- | --- | --- | --- | --- |
| P1 | U | Week 1: no history | Progress shows what will appear and when | "Check 3 messages to see your first trends" | P0 |
| P2 | U | Numbers go down (bad week) | Show the trend calmly; pick one thing to focus on | "Articles came back this week. One practice set fixes most of it" | P1 |
| P3 | U | Skips the weekly confidence check | Ask once on Sunday or Monday; never block | — | P2 |
| P4 | E | Mistake categories change in a later version | Categories are versioned; old counts mapped or shown as "older category" | — | P2 |
| S1 | U | Changes role or industry | Content re-ranks; history, notes and levels stay | "Updated. Your history stays" | P1 |
| S2 | U | Switches explanation language | Applies to the next feedback; old feedback stays as written | — | P1 |
| S3 | U | Turns on "Keep original text" | Applies from now; does not restore past originals | Line under the switch | P1 |
| S4 | U | Download my data is large | Built in the background; email when ready; link valid 24 h | "We'll email you when it's ready" | P1 |
| S5 | U | Deletes account by mistake | Confirm by email; 30-day grace to cancel; email.deletionReminder 7 days before; then permanent; shared links die at once | "Deletion scheduled for Dec 1. Cancel" | P0 |
| S6 | P | Deleting while a teacher review is open | Review link ends; teacher sees an ended page | — | P0 |
| S7 | U | Removes a teacher | Ends all their links (reviews and report) at once | "Lan can no longer see your work" | P0 |

## UI/UX changes made, and open questions

**On the canvas (version 45)**

| Change | Where | Cases |
| --- | --- | --- |
| New board "Edge cases · account & session": confirm sign-in, expired link, email typo, resumed onboarding, continue session, welcome back + catch-up, Quick 5, offline, session expired | Canvas, Edge cases row | A1, A3, A5, A8, T1–T3, T5, X1, X12 |
| New board "Edge cases · review, teacher & progress": too long, Vietnamese detected, too short, second try, disagree, duplicate, expired teacher link, report day 1, sharing stopped, thin data, first-week progress, deletion scheduled | Canvas, Edge cases row | M2, M3, M6–M8, M13, K3, G1, G2, G6, P1, S5 |
| "Copy with real names" + "Save to notebook" on the natural version; note "Names are put back on this device only" | S03 | M15, AC-13.1 |
| Live character counter "128 / 1,500" | S02 | M3 |
| Delete account copy: 7 days to change your mind, shared links stop at once | S14 | S5, S6 |

**Rules added to the PRD** (applied Nov 1)

- AC-10.12 Sign-in links open a confirm page; only its button signs in (A1).
- AC-01.8 Sessions resume until 04:00 local; daily streak with up to 2 freezes, weekly count shown beside it (T1, T2).
- AC-04.5 Overdue reviews capped at 40 a night; the rest spread over following days (T3).
- AC-02.5 Vietnamese-majority text is not reviewed; offer an English starting point (M6).
- AC-02.6 Under 4 words: no AI call (M2). Duplicate within 24 h reuses the result (M13).
- AC-14.6 No signal without ≥ 3 data points across 2 weeks (G6).
- AC-10.13 Deletion has a 30-day grace with a reminder email 7 days before; shared links end at once (S5, S6, S7).

**PO decisions (Nov 1)**

1. Streak: daily, with freezes and a weekly count beside it.
2. Deletion: 30-day grace, reminder email 7 days before.
3. Notebook notes are never shareable with a teacher (N4).
4. Level changes from evidence always ask the learner first (L1, L3).

## References

1. [Magic links don't work when Outlook "safe links" are enabled — Ghost Forum](https://forum.ghost.org/t/magic-links-don-t-work-when-outlook-safe-links-are-enabled/18033)
2. [Security scanners consuming one-time links — The Plugin People](https://thepluginpeople.atlassian.net/wiki/spaces/JEMHC/pages/3856236545/Security+Scanners+consuming+one+time+links)
3. [After the pileup: managing reviews when they all come due — WaniKani Community](https://community.wanikani.com/t/after-the-pileup-how-to-manage-reviews-when-they-all-come-due-at-once/57192/9)
4. [FSRS question after a long break — Anki Forums](https://forums.ankiweb.net/t/fsrs-question-after-a-long-break/54084)
5. [How Duolingo's streak builds habit — Duolingo Blog](https://blog.duolingo.com/how-duolingo-streak-builds-habit)
6. [Streaks are about losing: a study of 859 streak designs — Mobbin](https://mobbin.com/blog/streaks-are-about-losing-a-study-of-859-streak-designs)

Other cases come from the PRD, the masking NFR, and design review of the 18 screens.
