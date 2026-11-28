---
title: "English for Devs — Business & PRD"
type: product
phase: 1
status: In review
owner: Product Owner + BA
source: https://claude.ai/artifact/FwLRFhWmNwA6Bpcbu1rSuh
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — Business & PRD

Oct 31, 2026 · @CY

We are building an evening-session web app that makes a Vietnamese software engineer write natural, audience-appropriate English at work; success is ≥ 70% of real messages needing no major fix by week 12. Part of the project README; IDs (US-xx, AC-xx.y, NFR-xx) are referenced by tickets and PRs.

## Vision and problem

**Vision:** a personal English workspace. A learner goes from the basics to advanced (tenses, sentence patterns, words), keeps their own notes, and sends real messages with confidence, without asking an AI to translate first. A teacher can follow along and use the evidence to plan better lessons.

**Problem.** Vietnamese engineers on international teams must use English with teammates, leads and clients every day. Generic English apps fail them for four reasons the primary user named directly:

- Content is not about real work, so it does not transfer to Slack or email.
- There is no visible progress, so motivation fades.
- Exercises repeat and get boring.
- Lessons cover grammar but not everyday workplace chat (small talk, quick replies).

**Insight.** The biggest gap is *naturalness and tone*, not grammar knowledge: sentences are often correct but read as "Vietnamese English", and too casual for clients. Learning sticks when the learner corrects their own real messages and rewrites them.

**Two principles.** (1) *Personal first:* the learner studies, practises, takes notes and tracks mistakes on their own; the app works fully without a teacher. (2) *We connect, the teacher teaches:* the app gives a teacher evidence and signals about their learner (level, recurring mistakes, practice results, masked samples). It never writes lesson plans or curricula; teachers plan their own lessons.

## Personas

| Attribute | Learner (primary) |
| --- | --- |
| Who | Software engineer, Vietnamese, works in English daily |
| Audiences | Teammates, managers/leads, clients — all in English |
| Channels | Slack/Teams chat (most frequent), email, PR descriptions, Jira |
| Weaknesses (self-reported) | Unnatural sentences (top priority), wrong tenses, limited phrases, slow and unsure when writing |
| Time available | 10–15 min on most days, 20–30 min on some; evenings on a laptop |
| Privacy need | May paste real work messages only after names, clients, URLs and keys are masked |
| Support | Has an English teacher who reviews work occasionally |
| Not in MVP scope | Speaking practice (planned later) |

The secondary persona is the **teacher**: no account in the MVP. Reviews items the learner sends through a private link, and reads a weekly progress report the learner chooses to share. Uses both to adjust their own lesson plans. Often teaches several learners, so a teacher workspace comes later.

## Goals and success metrics

The North Star is the share of real messages sent without major fixes. Targets are for the first 12 weeks; baselines are measured in week 1.

| Metric | Definition | Target (week 12) | Source |
| --- | --- | --- | --- |
| Messages sent without major fixes (North Star) | % of reviewed messages with 0 priority issues | ≥ 70% | AI review results |
| Recurring errors | Weekly count of the top-5 error patterns | ↓ 50% vs week 1 | Mistake log |
| Tone fit with clients | Rubric level on client-bound messages | "Good" or better on 80% | AI rubric |
| Confidence | Weekly self-rating, 1–5 | ≥ 4 | Weekly check |
| Habit | Sessions completed per week | ≥ 5 | Session log |
| Rewrite completion | % of priority issues rewritten correctly | ≥ 80% | Review results |

**Non-goals:** exam preparation (IELTS/TOEIC), speaking and pronunciation in MVP, generating lesson plans or curricula for teachers, teacher accounts in MVP, multi-user growth.

## Scope (MoSCoW)

| Priority | Capability | ID | Screen(s) |
| --- | --- | --- | --- |
| Must | Evening session (10 / 20 min) with a session bar: warm-up → tense step → messages or journal | F-01 | S01 |
| Must | Review today's messages with audience (Teammate / Manager / Client), masking and preview | F-02 | S02 |
| Must | Feedback with max 3 priority issues, tone fit and a required rewrite per issue | F-03 | S03 |
| Must | Words and phrases by topic, casual ↔ client-safe pairs, spaced review | F-04 | S06 |
| Must | Tenses as units inside each level (4 steps each, unlock rule) | F-05 | S05 |
| Must | Progress and mistake log | F-06 | S08 |
| Must | Practice sets by topic, own mistakes first | F-13 | S15 |
| Must | Levels CEFR A1–C1: tenses, sentence patterns and words per level; level check; level-up rule | F-15 | S16, S05, S06 |
| Should | Notebook: private notes, saved rules, patterns and words with the learner's own words | F-16 | S17 |
| Should | Learner report for a teacher: shared by the learner, read-only, weekly, signals not lesson plans | F-17 | S18, S14 |
| Must | Sign in, onboarding (role, goal, session), settings (your work, session, teachers, explanation language, appearance, data) | F-12 | S12–S14 |
| Should | Daily journal with target phrases | F-07 | S04 |
| Should | Text role-play with personas (teammate, lead, client) | F-08 | S07 |
| Should | Teacher review loop with 4 email templates | F-09 | S09–S11 |
| Could | Quick check during work hours (shortcut or browser extension) | F-10 | — |
| Could | Speaking practice for standups | F-11 | — |
| Won't (now) | Teacher accounts and multi-learner workspace (later), lesson-plan generation (never), leaderboards, multi-tenant onboarding, payments | — | — |

## User stories and acceptance criteria

**US-01 Evening session.** As a learner, I want one button that runs tonight's practice so I don't decide what to do.

- AC-01.1 Session length is 10 or 20 minutes; the last choice is remembered.
- AC-01.2 A 10-minute session has 3 steps (phrases due, current tense step, review messages); 20 minutes adds a role-play.
- AC-01.3 Steps with nothing due are skipped and the estimate updates.
- AC-01.4 Finishing shows a one-line summary: errors fixed, phrases reviewed.

* AC-01.5 During a session a bar shows the step (1 of 3) with Next and Exit, so I move between screens without thinking.
* AC-01.6 Step 3 lets me choose today's messages or my journal.

- AC-01.7 The reminder email (email.reminder) is sent at my chosen time only if no session was started that day; sign-in and reminder emails follow the template rules in AC-07.5.

* AC-01.8 A session left mid-way resumes until 04:00 local. A daily streak counts finished sessions; up to 2 streak freezes (earned by practice) cover missed days automatically; the weekly count (e.g. 5 of 7) is shown beside it. Copy never shames a missed day.

**US-02 Review today's messages.** As a learner, I want to paste messages I sent today and learn from my mistakes without exposing work data.

- AC-02.1 Audience is required; default = last used.
- AC-02.2 Before any AI call, sensitive data is masked automatically (see NFR · Privacy masking). I never set it up; it is not in onboarding or Settings.
- AC-02.3 I see exactly what the AI will receive. I can unmask an item for this check only, or select missed text and choose Mask; the app remembers that miss for later checks.
- AC-02.4 The original text is not stored unless I opt in; masked text and results are stored. If masking fails, nothing is sent to AI and I see "Couldn't mask this text. Nothing was sent to AI."
- AC-02.5 Code blocks and stack traces are excluded from grading.

* AC-02.5 Text that is mostly Vietnamese is not reviewed; I get an English starting point instead.
* AC-02.6 Under 4 words: no AI call and a tip. Over 1,500 characters: blocked with a live counter. The same message within 24 h reuses the earlier result.

**US-03 Feedback and rewrite.** As a learner, I want the few most important fixes and to rewrite them myself.

- AC-03.1 At most 3 priority issues; each quotes text that exists in my message.
- AC-03.2 Exactly one tone-fit verdict for the chosen audience.
- AC-03.3 An issue is "fixed" only when my rewrite passes a re-check; after 2 failed tries the model answer is shown.
- AC-03.4 The natural full version unlocks after all priority issues are fixed.
- AC-03.5 "Disagree" removes an issue from stats and flags it for prompt review.
- AC-03.6 Every fixed issue is written to the mistake log with its pattern.

**US-04 Phrase bank.** As a learner, I want phrases I can reuse, in both casual and client-safe forms.

- AC-04.1 Every client-safe phrase has a casual counterpart, and vice versa.
- AC-04.2 Phrases come from starter content, my corrections, or my teacher; the source is shown.
- AC-04.3 Review uses FSRS ratings Again / Hard / Good / Easy; daily new cards are capped (default 10).

* AC-04.4 The bank holds single words as well as phrases (word, meaning, example), filterable by topic: code review, incidents, deployment & cloud, testing, meetings, daily life.

- AC-04.5 Overdue reviews are capped at 40 a night; the rest are spread over the following days, oldest and weakest first.

**US-05 Tense path.** As a learner, I want to learn tenses in order and prove I can use them in real writing.

- AC-05.1 Units unlock in order; a unit has Concept, Dev examples, Guided practice, Use it for real.
- AC-05.2 The next unit unlocks at ≥ 80% on guided practice and ≥ 1 correct use in a real message or journal.
- AC-05.3 Completed units stay open for review.

**US-06 Progress.** As a learner, I want to see that I am improving.

- AC-06.1 Shows recurring top-5 errors with 4-week trend, sessions this week, North Star %, tone fit by audience.
- AC-06.2 A weekly 1–5 confidence check appears once per week and is skippable.
- AC-06.3 "Then vs now" shows one real before/after pair from my own history.

**US-07 Teacher review.** As a learner, I want to send selected work to my teacher without making them create an account.

- AC-07.1 I pick items, optional note, link expiry (3/7/14 days); only snapshots of those items are shared.
- AC-07.2 The teacher can agree/disagree with AI issues, comment on selected text, score 3 rubric criteria, and submit once.
- AC-07.3 I am notified in-app and by email; I acknowledge each comment or reply with a question.
- AC-07.4 I can revoke a link at any time; an expired or revoked link shows a neutral message.

* AC-07.5 Emails use the approved templates: review request (teacher), review ready (learner); each has one button, a visible expiry and a plain-text version.

**US-08 Daily journal (F-07).** As a learner, I want to write a short end-of-day journal so I practise the tenses and phrases I'm learning in my own words.

- AC-08.1 Three sections: what I did today, what happened, plan for tomorrow; each shows the tenses it practises.
- AC-08.2 Target phrases for the day are listed and ticked automatically when used.
- AC-08.3 Drafts save automatically; previous days open with the date arrows.
- AC-08.4 "Check" follows US-03; "Send to teacher" follows US-07.

**US-09 Role-play chat (F-08).** As a learner, I want to practise a realistic Slack conversation with a teammate, lead or client so I build quick, natural replies.

- AC-09.1 I choose a persona (Teammate, Lead / PM, Client) and a scenario with a stated goal.
- AC-09.2 A conversation has at most 6 turns; a phrase hint is available on request.
- AC-09.3 Feedback (max 3 points, tone fit for the persona) appears only after the conversation ends.

**US-10 Account, first run and privacy settings (F-12).** As a learner, I want a quick sign-in and setup, and control over what is private, so I can trust the app with real work messages.

- AC-10.1 Sign-in by one-time email link (no password); the link expires in 15 minutes and works once.
- AC-10.2 First run has 3 steps, each with Skip: (1) explanation language and role, (2) main goal, (3) session length and reminder; then a "Your first session is ready" screen. Masking is not a step. Everything can be changed later in Settings.
- AC-10.3 Settings › Your work lets me change industry, role and goal without losing history. Built-in behaviour (masking, security, retention) has no settings.
- AC-10.4 "Keep original text" is off by default; I can download all my data and delete my account (confirmed by email).
- AC-10.5 Teachers are saved as contacts (name, email) and can be edited or removed.

* AC-10.6 I choose the language mistakes are explained in (onboarding and Settings). MVP ships Tiếng Việt and English only; the list is data-driven so new languages need no design change. Lessons, examples and UI stay in English.
* AC-10.7 Appearance: System (default), Light or Dark; the choice applies instantly and is remembered per account.

- AC-10.8 Sign up and sign in are one flow ("Continue with email"). Opening the link with a new email creates the account and starts onboarding; a known email goes to Today. The first sign-up records consent to the Terms and Privacy Policy.
- AC-10.9 MVP is invite-only: emails not on the allowlist see the same "Link sent" screen (no account enumeration) and receive a waitlist email instead of a link.
- AC-10.10 Sign out lives in Settings › Account: "Sign out" ends this device's session; "Sign out everywhere" ends all sessions. Both land on Sign in. Sessions expire after 30 days without use.
- AC-10.11 Delete account is separate from sign out and is confirmed by email (AC-10.4).

* AC-10.12 The emailed sign-in link opens a confirm page; only its "Continue" button signs in, so email scanners cannot use up the link.
* AC-10.13 Deleting my account starts a 30-day grace period. I get email.deletionReminder 7 days before deletion and can cancel until then. Teacher links stop at once; everything else is removed on day 30 and cannot be restored.

**US-11 Practice by topic (F-13).** As a learner, I want short exercise sets by work topic, starting with my own mistakes, so practice feels relevant and never repeats the same drill.

- AC-11.1 Sets by topic: standup, code review, incidents, client email, estimates, small talk; each shows which skills it trains.
- AC-11.2 "From your mistakes" is always first and is built from fixed issues and teacher comments.
- AC-11.3 Question types rotate: pick the natural reply, fix the sentence, fill the tense, say it to a client, Vietnamese → English.
- AC-11.4 Each answer shows a one-line explanation in my chosen language; a wrong answer returns later in the set.
- AC-11.5 A set has 7–10 questions and resumes where I stopped.

**US-12 Levels.** As a learner, I want a clear path from the basics to advanced, so I always know what to learn next.

- AC-12.1 Levels follow CEFR A1, A2, B1, B2, C1, shown as CEFR codes with a one-line can-do statement for work.
- AC-12.2 Each level groups units into Tenses, Sentence patterns and Words; units link to S05, S06 and S15.
- AC-12.3 A 10-minute level check places me; I can retake it any time. Without it I start at A2.
- AC-12.4 I level up when the level's core units are done, practice accuracy is ≥ 80% and the level's patterns were used ≥ 5 times in real writing.
- AC-12.5 Lower levels stay open for review; higher levels are visible but not required.

* AC-12.6 When my real writing suggests a different level, the app asks me first ("Your writing looks like B1. Move there?"); it never changes my level on its own and never demotes me.

**US-13 Notebook.** As a learner, I want my own notes next to what I learn, so I can find and reread them.

- AC-13.1 I can write a free note, or save a rule, pattern, word or feedback item with "Save to notebook" from S03, S05, S06 and S16; the source and level are kept.
- AC-13.2 Notes have a type (Grammar, Pattern, Word, Free note), can be filtered and searched.
- AC-13.3 The notebook is private: never in the learner report and never sent to a teacher.
- AC-13.4 Notes are included in Download my data and deleted with the account.

**US-14 Learner report for a teacher.** As a learner, I want to share my progress with my teacher, so they understand me and plan better lessons. As a teacher, I want evidence about my learner, not a lesson plan.

- AC-14.1 Sharing is off by default. I turn it on per teacher in Settings › Teachers; the teacher gets email.reportShared.
- AC-14.2 The report (S18) is read-only, needs no account and updates weekly: level and units, recurring mistakes with a 4-week trend, practice accuracy by topic, sessions, confidence, masked writing samples.
- AC-14.3 "Signals worth a look" states observations from data (improving, stuck, not yet practised). It never proposes lessons, exercises or plans.
- AC-14.4 The teacher can send a note; it arrives in my Feedback inbox (S11).
- AC-14.5 I can stop sharing at any time; the link stops working at once. Only masked text is shown; journal entries appear only when I send them for review.

* AC-14.6 No signal is shown without at least 3 data points across 2 weeks; otherwise "Not enough data yet". A new learner's report shows an empty state with the first report date.

*Feature IDs (F-xx) and the screens for each story are tracked in the Feature registry doc.*

## Non-functional requirements

| ID | Requirement | Target |
| --- | --- | --- |
| NFR-01 | Page response for non-AI screens | p95 < 300 ms |
| NFR-02 | AI feedback time | p95 < 20 s, progress shown, survives closing the tab |
| NFR-03 | Responsive layout | Usable from 360 px to 1440 px; touch targets ≥ 44 px |
| NFR-04 | Accessibility | WCAG 2.2 AA: contrast, keyboard, labels, focus visible |
| NFR-05 | Privacy | **Privacy masking (built in, no settings):** runs in code before every AI call using business-defined rule sets in order: Core (names, companies, emails, phones, URLs, IPs, secrets, card numbers) → Industry pack (Software: projects, tickets, repos, hosts, branches) → Organisation dictionary (B2B, later) → learned misses. Fail closed; deterministic and versioned (each check stores the rule-set version); numbered labels (\[PERSON-1\]); over-mask when unsure; applies to messages, journal and role-play; no learner text in logs; teacher sees masked snapshots only. Spec: canvas board NFR · Masking rule sets. |
| NFR-06 | Cost | ≤ USD 5 / month for one user incl. AI; hard monthly AI budget per user |
| NFR-07 | Availability and backup | Best effort; nightly encrypted backup, restore tested quarterly |
| NFR-08 | Security | API keys server-side only; review tokens ≥ 128-bit, hashed, expiring |

## Content strategy and knowledge sources

Teaching content has three layers; the learner's own corrections are the most valuable and grow fastest. External sources set levels and supply open data; nothing copyrighted is copied verbatim.

| Layer | Source | Used for | Licence / rule |
| --- | --- | --- | --- |
| 1. Reference frameworks | CEFR; [English Profile](https://en.wikipedia.org/wiki/English_Profile) | Ordering the tense path, levelling phrases | Reference only, no copying |
| 1. Reference frameworks | Google developer documentation style guide ([site policies](https://developers.google.com/site-policies)) | Clarity and tone rubric criteria | CC BY 4.0 per site policy — verify |
| 2. Open data | [NGSL + Business Service List](https://www.newgeneralservicelist.com/business-service-list) | High-frequency workplace words | CC BY-SA — verify, attribute |
| 2. Open data | [Tatoeba](https://tatoeba.org/oc/downloads) EN–VI sentence pairs | Example sentences, VN→EN drills | CC BY 2.0 FR, attribute; filter quality |
| 3. Authored seed | Claude-drafted, PO-reviewed: 8 tense units, \~300 phrase pairs, \~200 exercises | Starter content | Owned; reviewed before publish |
| 3. Personal | Learner's corrected messages, rewrites, teacher comments | Personal phrases, drills, mistake log | Private to the learner |

**Where it lives.** Lessons, scenario templates, rubrics and prompts are versioned files in the repo (`content/tenses/*.mdx`, `content/phrases/*.json`, `prompts/*.md`), seeded into the database on deploy. Personal content lives only in the database. Every item carries `source`, `license`, `cefr_level`, `reviewed_by`.

**Workflow.** Draft (AI or author) → Content lead review (correctness, tone, level) → PR merged → seeded. A learner's "Disagree" on an AI issue opens a prompt-quality ticket.

**Seed pack.** The MVP runs on English for Devs — Content pack v0.1 (seed curriculum): 5 CEFR levels, 52 units, 79 practice items, 96 words and a 15-item level check, as JSON under `content/`. Status: draft until expert review.

## Roles and responsibilities (RACI)

For personal use one person may hold several roles; the split keeps decisions explicit when the team grows. R = responsible, A = accountable, C = consulted, I = informed.

### Team

Ten roles, staffed as five core seats plus three part-time specialists. A seat may hold two roles; a role never has two owners.

| Role | Owns | Key deliverables | Seat (MVP) |
| --- | --- | --- | --- |
| Product Owner | Vision, priorities, scope, acceptance, metrics | PRD, roadmap, go/no-go | Seat 1 (full) |
| Business Analyst | Requirements and traceability (US ↔ F ↔ S ↔ tests), change requests | User stories, AC, Feature registry | Seat 1 (with PO) |
| Product Designer | Research, IA, flows, UI, design system, UX writing, visual QA | Canvas, DS, copy standards | Seat 2 (full) |
| Learning Content Specialist | Curriculum, words and phrases, exercises, rubric, quality of explanations | Content files, rubric, AI-output review | Part-time (ELT teacher) |
| Tech Lead / Architect | Architecture, ADRs, code standards, estimates, technical risk | Architecture docs, ADRs, code review | Seat 3 (full) |
| DevOps / Platform Engineer | CI/CD, IaC, environments, observability, backups, cloud cost | Pipelines, runbooks, dashboards | Seat 3 (with Tech Lead) |
| Full-stack Engineer | Frontend and backend features, unit and integration tests | Shipped stories | Seat 4 (full) |
| AI Engineer | LLM integration, prompts, structured output, evals, cost and latency, LLM guardrails | Prompt files, eval suite, AI metrics | Seat 4 (with Engineer) or own seat if AI scope grows |
| QA Engineer | Test strategy from AC, automation, regression, accessibility testing, release sign-off | Test plan, E2E suite, test reports | Seat 5 (full) |
| Application Security Engineer | Security of the app and system: threat model, authentication and authorization, OWASP Top 10 and LLM Top 10, secrets, dependency and code scanning, security headers, pen test, incident response | Threat model, security reviews, scan reports, release security sign-off | Part-time, at gates |

Also part-time: a **privacy / legal advisor** for data-protection rules, retention and terms. Privacy *features* (masking, original-text storage, export, delete) are product scope owned by the PO, built by Engineering and verified by AppSec.

**Security gates:** threat model before Phase 2 build starts · AppSec review on every change to auth, review links, AI calls or personal data · scans in CI on every PR · security sign-off before each release (veto on go/no-go).

| Activity | PO | BA | Designer | Content | Tech Lead | DevOps | Engineer | AI Eng | QA | AppSec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Vision, priorities, roadmap | A/R | C | C | C | C | I | I | I | I | I |
| Requirements, user stories, AC, registry | A | R | C | C | C | I | I | C | C | C |
| UX/UI, design system, UX writing | C | C | A/R | C | C | I | C | I | C | I |
| Learning content, rubric, explanation quality | A | I | C | R | I | I | I | C | C | I |
| Architecture and ADRs | C | I | I | I | A/R | C | C | C | C | C |
| Feature implementation | I | C | C | I | A | I | R | C | C | I |
| Prompts, evals, model choice and cost | C | I | I | C | A | I | C | R | C | C |
| Privacy features (masking, storage, export, delete) | A | R | C | I | C | I | R | R | C | C |
| Test strategy, regression, accessibility testing | C | C | C | I | C | I | C | C | A/R | I |
| CI/CD, environments, monitoring, backups | I | I | I | I | A | R | C | I | C | C |
| Application security (threat model, auth, OWASP, secrets, scans, pen test) | I | I | I | I | A | C | C | C | C | R |
| Release go/no-go | A | C | C | C | R | C | I | I | R | R (veto) |

## Roadmap

> **Export note:** this diagram is an embedded widget in the source doc and was dropped by the Markdown export. Its text is kept below as a table, unchanged. Source: https://claude.ai/artifact/FwLRFhWmNwA6Bpcbu1rSuh

**MVP roadmap · 5 phases, 4 gates** — The MVP proves its value at P2; teacher loop and hardening follow

| Phase | Scope | Gate after it |
| --- | --- | --- |
| P0 · Foundation · about 1 week | Repo, CI, Supabase auth and schema, Drizzle migrations · Sign in, onboarding, settings; seed tense units and starter phrases; backups | Gate: sign-in works, seed content loads, CI green |
| P1 · Self-study loop · about 2 weeks | Today session with the session bar, Tense path with the unlock rule · Words and phrases by topic with spaced review; Practice sets by topic | Gate: 5 sessions a week for 2 weeks |
| **P2 · AI writing, the core value · about 2 weeks** (highlighted) | Message review with masking, feedback and rewrite, journal, practice from mistakes · Mistake log and Progress overview | Gate: prompt eval set passes; AI cost under USD 5 a month |
| P3 · Teacher loop · about 2 weeks | Send to teacher, review page, feedback inbox, the 4 email templates · Acknowledged corrections feed phrases and drills | Gate: one real teacher review completed end to end |
| P4 · Extend and harden · optional | Role-play, dark theme, more explanation languages, email OTP on review links · Port sharing and the AI worker to AWS (Lambda, SQS, SES) | — |

Each phase ships only after its gate passes; P2 is where the North Star can first be measured. Durations are estimates for one developer.

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| AI flags wrong or too many issues | Learner loses trust | Max 3 priority issues, quotes must match text, Disagree loop, prompt versioning and eval set |
| Work data leaks to AI or logs | Policy breach | Masking before every call, preview, no raw text stored, no content in logs |
| Habit breaks after a busy week | Goal missed | 10-minute default, capped review queue, no streak punishment |
| Content gets repetitive | Boredom, churn | Rotate exercise types, grow phrases from own corrections, role-play |
| AI cost grows | Budget overrun | Content-hash cache, model by task, monthly budget guard, console spend limit |
| Free-tier limits (DB pause, no backups) | Downtime or data loss | Keep-alive cron, nightly encrypted dump, documented upgrade path |
