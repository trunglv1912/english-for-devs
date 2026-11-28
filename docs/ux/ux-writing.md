---
title: "English for Devs — UX writing & content standards"
type: ux
phase: 1
status: In review
owner: Product Designer
source: https://claude.ai/artifact/HVYBxRCf3iCRAUjLSQqopp
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — UX writing & content standards

Oct 31, 2026 · @CY

Designs never show real people, companies or work data: every name, count and date in a mockup comes from one fictional sample dataset, and every value that changes at runtime is named as a token in the spec — so "Cô Lan" becomes `{teacher.displayName}` (sample: *Lan Pham*) and "CY" becomes `{user.displayName}` (sample: *Minh*). This doc is the contract between Design, Content and Engineering for every word on screen.

## Messaging

**Positioning.** For developers who work in English every day, `{product.name}` turns the messages you already send into ten-minute lessons, so you sound natural with teammates, leads and clients.

**Tagline:** Sound natural at work.

**Hero:** Sound natural at work. / Ten minutes a night. Built on your real messages.

| # | Key selling point | Line | Proof in the product |
| --- | --- | --- | --- |
| 1 | Your work is the lesson | Learn from what you actually send. | Today's messages (F-02); phrases come from your own fixes |
| 2 | Fixes that stick | Three fixes. Your rewrite. It sticks. | Max 3 priority issues; rewrite required (F-03); mistake log (F-06) |
| 3 | Right tone, every reader | Teammate, lead or client. Always the right tone. | Audience on every check; tone fit; casual ↔ client-safe phrases (F-04) |
| 4 | Private by default | Names are masked before AI sees a word. | Built-in masking (NFR, no setup), “What AI sees” preview, originals not stored (F-02) |
| 5 | Ten minutes a night | Short. Daily. Done. | One-button evening session, 10 or 20 minutes (F-01) |

Lead with 1–3; use 4 wherever trust matters (sign-in, onboarding, first message); 5 is the habit promise.

## Simplicity rules

- **Say one thing.** One idea per screen, one primary button per screen.
- **Buttons: one or two words, a verb.** Start, Check, Continue, Reveal, Finish, Send to teacher. Never "Click here", "Submit", or the word "AI" when the verb is enough.
- **Headlines: under 6 words**, no exclamation marks, a full stop when it is a statement.
- **Supporting lines: one sentence, under 12 words.** If it needs two sentences, the design is doing too little.
- **Cut, then cut again:** "Review today's messages" → "Today's messages"; "Get AI feedback" → "Check"; "End & get feedback" → "Finish".
- **Destructive actions stay explicit:** "Delete account", never just "Delete".
- **Numbers do the talking:** "18 due", "Three fixes", "Ten minutes".

## Three kinds of text in a design

| Kind | Example | Rule |
| --- | --- | --- |
| Static UI copy | "Check with AI", "Tonight's session" | Final wording that follows the voice rules below; has a copy key |
| Dynamic data | learner name, teacher name, counts, dates, message text | Mockup shows a value from the sample dataset; the spec annotates it as a token, e.g. `{teacher.displayName}` |
| Teaching content | phrases, tense examples, Vietnamese explanations | Comes from `content/` files; mockups use real seed items, marked "sample" in handoff |

## Placeholder and sample-data rules

1. **No real people or organisations.** Not the learner, not colleagues, not the real teacher, not real clients, products, URLs or emails. Designs get shared, screenshotted and pasted into tickets.
2. **Realistic, never lorem ipsum.** Copy length and tone in a mockup must match production, or layouts break later.
3. **One dataset across all screens.** The same learner, teacher and personas appear everywhere, so a flow reads as one story.
4. **Reserved domains only:** `example.com`, `example.org` for URLs and emails.
5. **Numbers are sample data.** Counts, percentages and trends in mockups are labelled as sample in handoff notes; they are never targets.
6. **Design the edge cases too:** longest name, empty state, zero, one vs many, maximum length, error. Each screen has a frame or note per state.

## Sample dataset (fixtures)

Engineering uses the same values in `db/seed/fixtures.ts`, Storybook stories and Playwright tests.

| Token | Sample value | Edge-case value | Where it appears |
| --- | --- | --- | --- |
| `{user.displayName}` | Minh | Nguyễn Thị Minh Khai Phương (long, diacritics) | Today greeting, teacher page header |
| `{user.email}` | minh.tran@example.com | — | Sign-in, emails |
| `{teacher.displayName}` | Lan Pham | (name the learner typed, any language) | Send to teacher, Feedback inbox, Today |
| `{teacher.email}` | lan.pham@example.com | — | Send to teacher |
| `{persona.teammate}` | Linh · Teammate | — | Role-play |
| `{persona.lead}` | David · Lead / PM | — | Role-play |
| `{persona.client}` | Sarah · Client PM | — | Role-play |
| Masked client / project | `[CLIENT]` from "Acme Corp", `[PROJECT]` from "Phoenix" | 5 masks in one message | Today's messages, Feedback |
| URL | https://staging.example.com | 200-character URL | Message samples |
| `{count}` values | 18 phrases due, 3 issues, 5 sessions | 0 and 1 | Today, Progress |
| Dates and times | Oct 31 · 21:12 · 2 min ago | Dec 31 → Jan 1 boundary | Everywhere |

**Honorifics.** The UI is in English, so the app shows the teacher's name exactly as the learner saved it. If the learner types "Cô Lan", that is what appears; designs use the neutral sample *Lan Pham*.

**Product name.** The name is not final. Designs show the working name *Clearline*, and specs always write `{product.name}`. The name lives in one place on the canvas (Component · Brand, Tweaks › productName); changing it there updates every screen. Never hard-code the name in copy keys or strings.

## Annotation conventions in design files

- **Tokens** in curly braces with the data path: `{teacher.displayName}`, `{submission.itemCount}`.
- **Plurals** with both forms: `{count} issue|issues`; never "issue(s)".
- **Copy keys** `screen.section.element`, e.g. `review.issue.checkButton`, `today.session.startButton`; engineers use the same keys in the strings file.
- **States** per screen: default, empty, loading, error, success — each has written copy, not "TBD".
- **Sample marker:** any number or content item that is illustrative gets the note "sample" in the handoff panel.

## Voice and tone

The voice is a calm senior colleague: direct, specific, encouraging, never blaming. Tone shifts by moment:

| Moment | Tone | Example |
| --- | --- | --- |
| Feedback on a mistake | Point at the fix, not the person | "Use Past Simple with 'yesterday'." |
| Success | Brief, factual | "Fixed. 3 errors logged." |
| Error | What happened + what to do | "We couldn't check this message. Try again in a minute." |
| Empty state | What will appear + one action | "No messages checked today. Paste one you sent to start." |
| Privacy | Plain and exact | "3 items masked. The original isn't stored." |

**Language split.** UI labels and examples are English (immersion). Explanations of a mistake use the learner's chosen language (default Tiếng Việt; "English only" is an option), at most 2 sentences, reviewed by the Content lead. Specs write \`{explanation}\`, never a fixed language.

## Writing rules

| Rule | Do | Don't |
| --- | --- | --- |
| Sentence case for headings and buttons | Send to teacher | Send To Teacher |
| Buttons start with a verb and name the outcome | Check · Start · Send 2 items | Submit · OK |
| Numerals for numbers | 3 issues | three issues |
| Specific over clever | 18 phrases due | Let's crush it! |
| No filler words or hype | Check with AI | Simply click to get AI-powered magic |
| No emoji in UI copy | Fixed | Fixed 🎉 |
| Dates | Oct 31 (this year) · Oct 31, 2025 (other years) · 21:12 · 2 min ago (< 24 h) | 31/10, 9:12 PM mixed formats |
| Links describe the destination | Open feedback inbox | Click here |
| Colour never carries meaning alone | Tone fit · too casual for a client | A red dot only |

## Glossary (canonical terms)

| Term | Meaning | Avoid |
| --- | --- | --- |
| Session | Tonight's 10 or 20-minute practice | Lesson, workout |
| Today's messages | Real messages pasted for review | Uploads |
| Check | Run AI feedback on a text | Analyse, scan |
| Priority issue | One of max 3 must-fix points | Error, mistake (in UI) |
| Minor note | Optional suggestion | Warning |
| Rewrite | The learner's own corrected version | Retry |
| Tone fit | Whether wording suits the audience | Politeness score |
| Audience | Teammate, Manager, or Client | Recipient type |
| Natural version | The full model rewrite, shown after all fixes | Correct answer |
| Phrase | A reusable casual ↔ client-safe pair, or a single word with meaning and example | Flashcard |
| Tense path / Unit / Step | Ordered tense course, one tense, one part | Level, chapter |
| Mistake log | Recurring patterns over time | Error history |
| Submission / Review link | Items sent to a teacher / the private link | Share, invite |
| Got it | Acknowledge a teacher comment | Dismiss |
| Practice set | 7–10 questions on one topic; "From your mistakes" comes first | Quiz, test, exam |
| Session bar | The strip that shows the session step with Next and Exit | Wizard, progress tracker |
| Masking | Built-in privacy (NFR): business-defined rule sets replace sensitive data with labels like \[CLIENT\] before AI sees text. Never a setting; say “masked automatically”, not “your list” | Blacklist, PII list |
| Level (A1 … C1) | A CEFR level. Always the code (“B1”), never a nickname; pair it with a can-do line for work | Beginner, Pro, Rank |
| Sentence pattern | A reusable frame with a slot, e.g. “I’ve been + V-ing + for / since”. Short form in UI: Pattern | Template, formula |
| Notebook | The learner’s private notes. Action: “Save to notebook”. Never shared | Notes app, Bookmarks |
| Progress report / Signals | What a teacher sees when the learner shares. Signals are observations (Improving, Stuck, Not yet practised), never advice on what to teach | Lesson plan, Recommendations, Curriculum |

## Handoff checklist per screen

- [ ] Every dynamic value is a token in the spec
- [ ] Sample data comes only from the fixtures table
- [ ] Default, empty, loading, error and success copy written
- [ ] Copy keys assigned
- [ ] Vietnamese explanations reviewed by the Content lead
- [ ] Contrast, focus order and labels checked (WCAG 2.2 AA)
