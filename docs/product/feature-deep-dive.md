---
title: "English for Devs — Feature deep-dive & decision options"
type: product
phase: 1
source: https://claude.ai/artifact/YLUsRoCxGWo7TRQK9MJkdJ
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — Feature deep-dive & decision options

Oct 31, 2026 · @CY

Every MVP feature was re-examined against its job to be done: 26 decisions, each with 2–3 options. The current design holds in 22; **4 gaps** need changes before Phase 2, and **5 improvements** are recommended for after MVP. All recommendations are *Proposed* until the Product Owner signs off.

## Decision summary

| Feature | Decision | Recommended | Change from current design |
| --- | --- | --- | --- |
| F-01 Session | Plan building | Fixed order, adaptive content inside | Small: content adapts |
| F-01 Session | Habit mechanic | Weekly goal (5 of 7), no streak | None |
| F-02 Messages | Input | Paste now, quick capture later (F-10) | None |
| F-02 Messages | Masking | Rules + private list + local name suggestions | **Add name suggestions in preview** |
| F-02 Messages | Audience | Three fixed audiences | None |
| F-03 Feedback | Amount | Top 3 + collapsed minor | None |
| F-03 Feedback | Rewrite check | AI re-check (cheaper model), accept equivalents | None |
| F-03 Feedback | Natural version | After fixes, "Show anyway" after 2 tries | Small: escape hatch |
| F-04 Words & phrases | Unit | Both, phrases first | None |
| F-04 Words & phrases | Direction | Recognition first, then production | Small |
| F-04 Words & phrases | Source | Starter + own, own first | None |
| F-05 Tense path | Structure | Sequence + Test out | **Post-MVP: add Test out** |
| F-05 Tense path | Unlock | Real use, guided-prompt fallback after 7 days | Small |
| F-13 Practice | Source | Authored bank + own mistakes; AI drafts reviewed | None |
| F-13 Practice | Mix | Rotate, ≥ 50% production | None |
| F-06 Progress | Headline | Outcome metrics first | None |
| F-06 Progress | Taxonomy | Fixed list of \~30 patterns, AI maps | Small |
| F-07 Journal | Format | Three prompts + free-write toggle | Small |
| F-07 Journal | Length | 3–5 sentences (\~80 words) | **Change target from 150** |
| F-07 Journal | Privacy | Same masking as messages | **Gap: add rule** |
| F-08 Role-play | Source / timing | Curated; feedback at end | None |
| F-09 Teacher | Access / conflicts | Expiring link; teacher wins | None |
| F-12 Account | Sign-in | Email link; GitHub later | Post-MVP |
| F-12 Account | Onboarding | 3 steps, 1–2 skippable | Small |
| Cross-cutting | Measurement | Privacy-safe event list | **Gap: add events** |
| Cross-cutting | Platform / notifications | Web now; installable app + push in P4 | Post-MVP |

**Gaps to fix before Phase 2:** product events list, journal length target (journal masking and name detection are now covered by the masking NFR). **Post-MVP improvements:** Test out quiz, GitHub sign-in, installable app with push, quick capture (F-10), replay a real thread in role-play.

## F-01 Evening session

**Job to be done:** "Tell me what to do tonight so I improve without planning." The session is the habit engine; if it feels long or repetitive, every other feature loses its audience.

**Decision 1 — How tonight's plan is built**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Fixed order: warm-up → tense step → writing (current) | Predictable, easy to learn, simple to build | Same shape every night; can feel mechanical |
| B. Fully adaptive: the plan picks whatever is weakest or due | Most efficient use of 10 minutes | Opaque ("why this?"), needs weeks of data, hard to test |
| C. Learner chooses from a menu each night | Autonomy | Decision fatigue; hard parts get skipped |

**Recommend A with adaptive content inside each step.** The order stays fixed; what fills each step (which phrases, which tense step, messages or journal) adapts to due items and the top error pattern.

**Decision 2 — Habit mechanic**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Daily streak | Strong pull, familiar | Punishes one missed night; the learner said a broken habit made them quit before |
| B. Weekly goal: 5 of 7 evenings (current progress copy) | Forgiving, matches the habit metric (≥ 5 sessions / week) | Weaker daily pull |
| C. No mechanic | Calm | Nothing brings the learner back |

**Recommend B.** Show "3 of 5 this week"; never show a broken streak.

**Business rules:** 10 or 20 minutes; steps with nothing due are skipped; step 3 offers messages or journal; a session counts when step 1 and one more step are done; summary on finish.

**Risks and open questions:** sessions overrun on hard nights → each step is time-boxed and can be skipped. Open: should weekends offer a longer 30-minute session?

## F-02 Today's messages

**Job to be done:** "Learn from what I actually sent, without leaking work data." This is the core differentiator (KSP 1) and the main trust risk (KSP 4).

**Decision 1 — How messages get in**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Paste in the evening (current) | Works with any tool; the learner controls what is shared; no integrations | Manual; relies on remembering |
| B. Slack / Teams integration | Automatic, complete | Company policy and admin approval; reads far more data than needed; high build and security cost |
| C. Quick capture: browser extension or share shortcut during the day | Captures at the moment of writing | Extra surface to build and secure |

**Recommend A for MVP, C as F-10 later.** B conflicts with the privacy promise and with most employers' policies.

**Decision 2 — How sensitive data is masked**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Rules + private-name list (current) | Deterministic, testable, runs before any AI call | Misses names the learner forgot to add |
| B. AI entity detection | Catches more names | Needs the raw text to reach a model, which is what masking is meant to prevent |
| C. Manual highlight only | Full control | Tedious; mistakes slip through |

**Decided (Oct 31): masking is an NFR built into code.** Business-defined rule sets (Core → Industry pack → Organisation dictionary, later → learned misses) run before every AI call, fail closed and versioned. No user list, no onboarding step, no setting. In the preview the learner can only unmask one item for one check or mark a miss with Mask. Spec: canvas board NFR · Masking rule sets.

**Decision 3 — Audience model**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Three fixed audiences: Teammate / Manager / Client (current) | Simple, maps to clear tone rules, comparable over time | Coarse (a friendly client, a formal teammate) |
| B. Free-text recipient description | Precise | Inconsistent feedback; no trend data |
| C. Auto-detect from wording | Zero effort | Often wrong; hides a learning moment |

**Recommend A.** Revisit a fourth audience ("Executive") only if the learner asks for it.

**Business rules:** masking before every AI call; original text not stored unless opted in; code blocks and stack traces excluded; one message up to 1,500 characters; 2–3 messages a night is the target, not a limit.

## F-03 Feedback & rewrite

**Job to be done:** "Show me the few fixes that matter, and make them stick." This is where learning happens (KSP 2); it also carries most AI cost and most trust risk.

**Decision 1 — How much feedback to show**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Top 3 priority issues + collapsed minor notes (current) | Focus, low overwhelm, matches the learner's stated wish | Some real errors wait for another day |
| B. Every issue | Complete | Overwhelming; the learner said too many fixes demotivate |
| C. Only a rewritten version, no issue list | Fast, natural model | No noticing, little learning; feels like a translator |

**Recommend A.** Priority order: meaning-changing errors → tone wrong for the audience → recurring patterns → everything else.

**Decision 2 — How a rewrite is judged**

| Option | Pros | Cons |
| --- | --- | --- |
| A. AI re-check of the rewrite (current) | Accepts any correct phrasing | Cost and a few seconds of wait per check |
| B. Match against one model answer | Instant, free | Rejects correct alternatives; frustrating |
| C. Self-assessment ("I got it") | No cost | No verification; the habit becomes clicking |

**Recommend A with a cheaper model for re-checks**, and accept equivalents; after 2 failed tries show the answer and log the pattern.

**Decision 3 — When the natural full version appears**

| Option | Pros | Cons |
| --- | --- | --- |
| A. After all priority fixes (current) | Desirable difficulty; the learner produces first | Can block a tired learner |
| B. Immediately | Quick reference | Learner copies instead of thinking |
| C. On request | Flexible | Most people request it at once |

**Recommend A plus "Show anyway"** after the 2-try fallback, so nobody gets stuck.

**Business rules:** each issue quotes text that exists in the message; one tone-fit verdict per check; Disagree removes an issue from stats and flags the prompt; explanations in the learner's chosen language, max 2 sentences.

**Risks:** wrong AI corrections erode trust → Disagree, prompt evals, teacher review. Cost spikes from repeated checks → content-hash cache and monthly budget.

## F-04 Words & phrases

**Job to be done:** "Give me ready-made ways to say things at work, and keep them in my head."

**Decision 1 — Unit of learning**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Phrases only (chunks) | Biggest effect on naturalness | Gaps in technical vocabulary |
| B. Single words only | Classic, easy to build | Words without context rarely transfer to writing |
| C. Both, phrases first (current) | Covers naturalness and topic vocabulary | Two card layouts to design and maintain |

**Recommend C.**

**Decision 2 — Card direction**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Production: Vietnamese meaning → say it in English (current) | Trains what the learner needs: writing | Harder; slower early on |
| B. Recognition: English → meaning | Easy, fast | Weak transfer to real writing |
| C. Recognition for new cards, production after | Gentle start, strong finish | Slightly more logic |

**Recommend C.**

**Decision 3 — Where cards come from**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Starter decks only | Quality controlled | Generic, the reason past apps failed |
| B. Own corrections only | Maximum relevance | Empty for the first weeks |
| C. Both, own cards shown first (current) | Relevant and never empty | Needs dedupe between sources |

**Recommend C.**

**Business rules:** 10 new cards a day by default; reviews capped at 40; a card retires after 4 consecutive Good/Easy answers over ≥ 30 days; every client-safe phrase has a casual twin; each card shows its source.

**Open question:** should a phrase learned in Phrases count as "used" only when it appears in a real message (stronger signal) or also in Practice?

## F-05 Tense path

**Job to be done:** "Give me a clear order to master tenses, and prove I can use them at work." The learner explicitly chose a sequential path.

**Decision 1 — Path structure**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Strict sequence, units locked (current) | Clear progress, matches the learner's choice | An intermediate learner is forced through units they already know |
| B. Open library | Total freedom | No guidance; the reason the learner asked for a path |
| C. Sequence + "Test out" quiz to unlock a unit early | Structure without wasted time | One more flow to design |

**Recommend C.** A 6-question check at ≥ 85% marks the unit done and unlocks the next.

**Decision 2 — Unlock rule**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Guided practice ≥ 80% only | Simple | Knowing ≠ using |
| B. Practice ≥ 80% + one correct use in real writing (current) | Proves transfer, the product's promise | Can stall: Past Continuous is rare in daily Slack |
| C. B with a fallback: a guided writing prompt counts as real use after 7 days | Keeps the promise without dead ends | Slightly weaker signal |

**Recommend C.**

**Business rules:** 8 units, 4 steps each; completed units stay open; mastery % per tense comes from practice and real writing, weighted toward real writing.

## F-13 Practice

**Job to be done:** "Let me drill the things I get wrong, in work situations, without boredom."

**Decision 1 — Where questions come from**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Authored bank, reviewed by the Content Specialist | Quality, consistent levels | Up-front effort (\~200 items) |
| B. AI-generated on demand | Endless variety | Quality varies; hard to verify answers; cost |
| C. Built from the learner's own mistakes | Most relevant | Sparse in the first weeks |

**Recommend A + C, with B only as drafts** that the Content Specialist approves into the bank.

**Decision 2 — Question mix**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Mostly multiple choice | Fast, cheap to grade | Recognition, not production; feels like a quiz app |
| B. Mostly free production (fix, translate, rewrite) | Closest to real writing | Needs AI grading, slower |
| C. Rotate types, at least half production (current types) | Variety against boredom, real transfer | More item formats to author |

**Recommend C.**

**Business rules:** one shared item bank tagged by tense, topic and skill (used by Tense path steps and Practice); "From your mistakes" always first; a missed item returns later in the set; sets of 7–10.

## F-06 Progress

**Job to be done:** "Show me I'm getting better." The learner quit past apps because progress was invisible.

**Decision 1 — Headline measure**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Outcome: messages sent without major fixes + recurring errors (current) | Measures the real goal | Moves slowly in week 1 |
| B. Activity: minutes, streak, cards reviewed | Rises fast, feels good | Vanity; does not prove improvement |
| C. Self-rated confidence only | Captures feelings | Subjective |

**Recommend A, with activity and confidence as supporting tiles.**

**Decision 2 — Error taxonomy**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Fixed list of \~30 patterns | Stable trends, comparable weeks | Some errors fit badly |
| B. Free-form AI labels | Precise wording | Labels drift; trends become noise |
| C. AI maps each issue to the fixed list, "other" allowed | Stable and flexible | Needs a mapping step in the prompt |

**Recommend C.** The Content Specialist owns the list; "other" items are reviewed monthly.

**Business rules:** trends need ≥ 2 weeks of data before showing ↑ / ↓; "Then vs now" only uses the learner's own sentences; weekly confidence check is skippable.

## F-07 Journal

**Job to be done:** "Practise writing about my own day, using what I learned." Part of the original brief; now competes with messages for step 3.

**Decision 1 — Format**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Three prompts: done today / what happened / plan tomorrow (current) | Trains three tense groups naturally; never a blank page | Can feel like a form |
| B. Free writing | Personal, flexible | Blank-page problem; uneven tense practice |
| C. One rotating prompt a night | Fresh and short | Less coverage per entry |

**Recommend A, with a "free write" toggle.**

**Decision 2 — Length target**

| Option | Pros | Cons |
| --- | --- | --- |
| A. 150 words (current mockup) | Real writing volume | Too long for a 10-minute session; drives skipping |
| B. 3–5 sentences (\~60–100 words) | Fits the session | Less output |
| C. Learner-set target | Personal | One more setting |

**Recommend B as default, adjustable in Settings.** Update the mockup from 150 to 80 words.

**Gap found:** journal text can mention work too, but masking is only specified for messages. **Rule to add:** the same masking and preview apply to journal entries before any AI check.

## F-08 Role-play

**Job to be done:** "Rehearse the conversations I dread, like a client asking for an ETA."

**Decision 1 — Scenario source**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Curated scenario library (current) | Quality, clear goals, predictable cost | Finite; may feel generic |
| B. Built from the learner's real threads | Very relevant | Privacy and masking complexity |
| C. Open chat with a persona | Free | No goal, weak learning, unbounded cost |

**Recommend A now, B later** as "replay a real thread" once masking is proven.

**Decision 2 — Feedback timing**

| Option | Pros | Cons |
| --- | --- | --- |
| A. After the chat, max 3 points + hint on request (current) | Realistic pressure, builds fluency | Mistakes repeat during the chat |
| B. After every turn | Immediate correction | Breaks flow; not like real chat |

**Recommend A.**

**Business rules:** 6 turns max; personas Teammate, Lead/PM, Client; difficulty levels (easy, realistic, demanding) are a later addition; transcript feeds the mistake log like messages.

## F-09 Teacher loop

**Job to be done:** "Get a human expert's eyes on my writing now and then, without friction for them."

**Decision 1 — Teacher access**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Private expiring link, no account (current) | Zero friction for the teacher | Anyone with the link can read it until expiry |
| B. Teacher account | History, multiple students | Sign-up friction; out of scope |
| C. Export PDF by email, reply by email | No build | Feedback never returns into the app; no learning loop |

**Recommend A**, with revoke, short expiry and read-only after submit.

**Decision 2 — Teacher vs AI conflict**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Teacher verdict wins (current) | Human expertise trusted; also trains prompt quality | None significant |
| B. Show both, learner decides | Transparent | Confusing |

**Recommend A**; each teacher disagreement is logged as a prompt-quality signal.

**Business rules:** expiry 3 / 7 / 14 days; one submission per link; learner acknowledges each comment or asks a question; emails follow the four templates. Payment to teachers is out of scope.

## F-12 Account & settings

**Job to be done:** "Get me in fast, keep my data mine, let me leave cleanly."

**Decision 1 — Sign-in method**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Email link only (current) | No password; one flow for sign up and sign in | Email delays; link must be opened on the same device |
| B. Email link + "Continue with GitHub" / Google | One click for developers, who all have GitHub | Third-party dependency; more scopes to review (AppSec) |
| C. Email + password | Familiar | Password resets, breaches, more support; against the simplicity goal |

**Recommend A for MVP, B as the first post-MVP improvement** (GitHub first: it matches the audience).

**Decision 2 — Onboarding depth**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Three short steps, all with defaults (current) | Personalises tone, session and privacy from day one | \~1 minute before value |
| B. Zero steps; ask later in context | Fastest to value | First feedback is less tuned |
| C. Placement test | Accurate level | 10+ minutes; high drop-off |

**Recommend A** (applied): 3 steps — language and role, goal, session — each with Skip, then a “Your first session is ready” screen. No privacy step: masking is built in.

**Decision 3 — Access in MVP**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Invite-only allowlist (current) | Controls AI cost and support load | Growth must be manual |
| B. Open sign-up | Growth | Cost and abuse risk without billing |

**Recommend A** until cost per active learner is known.

**Business rules:** consent at first sign-up; sessions expire after 30 days unused; Sign out / Sign out everywhere; delete confirmed by email; explanation language MVP: Tiếng Việt and English only; appearance System / Light / Dark.

## F-10 and F-11 (ideas, not scheduled)

| Idea | Options | Recommendation |
| --- | --- | --- |
| F-10 Quick check during work | Browser extension (works in Slack web) · desktop shortcut · installable web app with share target | Start with the installable web app (no store review); extension only if the learner uses Slack in the browser |
| F-11 Speaking for standups | Record-and-transcribe with feedback · live voice role-play | Record-and-transcribe first: reuses the writing feedback pipeline; live voice later |

## Cross-cutting decisions

**Notifications**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Email reminder only if no session that day (current) | Simple, respectful | Email is easy to ignore |
| B. Web push from an installable web app | Timely, one tap to start | Permission prompt; uneven browser support |
| C. None | Calm | No pull back |

**Recommend A for MVP, B in P4.** Never more than one reminder a day.

**Platform**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Responsive web (current) | One codebase; laptop-first fits evening use | No home-screen presence |
| B. Installable web app (PWA) | Home-screen icon, push, share target, same codebase | Small extra work |
| C. Native iOS / Android | Best mobile feel | Two more codebases; overkill for one learner |

**Recommend A now, B in P4.**

**Measurement (gap found)**

The North Star and habit metrics need product events, and none are specified yet. **Rule to add:** a minimal, privacy-safe event list — `session_started`, `session_completed`, `message_checked` (no text), `issue_fixed`, `issue_disputed`, `card_reviewed`, `practice_answered`, `review_requested`, `review_submitted`, `weekly_confidence`. Events carry IDs and counts only, never learner text.

**Monetisation (future, if opened beyond personal use)**

| Option | Pros | Cons |
| --- | --- | --- |
| A. Free, invite-only (current) | No billing work | No path to cover AI cost at scale |
| B. Freemium: N checks a month free, paid unlimited + teacher loop | Cost scales with revenue | Paywall design and billing |
| C. Paid only | Simple revenue | High barrier for a habit product |

**Recommend A now; design for B** by keeping the monthly AI budget per user as a first-class rule.

**Gamification:** keep it light (weekly goal, "then vs now"). Leaderboards and XP are out: the product is about calm, private progress.

## Personal learning and teacher insight (decided Oct 31)

Principle: personal first, and *we connect, the teacher teaches*. The app shows evidence; teachers write their own lesson plans.

**F-15 Levels — how to show basic → advanced**

| Option | Pros | Cons |
| --- | --- | --- |
| **CEFR codes A1–C1** ✅ chosen | Standard teachers and tests share; maps to content metadata (`cefr_level`) | Feels dry to learners → add a can-do line per level |
| CEFR + friendly names | Warmer | Two names for one thing; teachers translate back |
| Basic / Intermediate / Advanced | Simplest | Too coarse; does not match external tests |

**F-16 Notebook — where personal notes live**

| Option | Pros | Cons |
| --- | --- | --- |
| **Separate Notebook tab** ✅ chosen | Clear purpose; "Save to notebook" from anywhere; searchable | One more tab in Learn |
| Merge into Journal | Fewer screens | Mixes writing practice with reference notes; journal is AI-checked, notes are not |

**F-17 Teacher connection — how much the teacher can do**

| Option | Pros | Cons |
| --- | --- | --- |
| **Shared report link now, workspace later** ✅ chosen | No account; learner controls sharing; small MVP scope | One learner per link; no cross-learner view yet |
| Teacher workspace in MVP | Fits teachers with many learners | Accounts, roles, invites: large scope |
| Item review links only | Already built | Teacher never sees the trend, only single pieces |

Teacher rights: **read + feedback only** (chosen). Private teacher notes and suggesting practice sets stay as later ideas. Signals are observations from data and never lesson or exercise proposals, so the product never competes with the teacher's own plan.
