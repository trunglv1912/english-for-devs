---
title: "Multi-industry expansion: research & recommendations"
type: research
phase: 1
source: https://claude.ai/artifact/4pZCh92FMPLhpCujFrQKhp
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# Multi-industry expansion: research & recommendations

Oct 31, 2026 · @CY

## Summary

**Answer:** yes, add a short "About your work" step. Keep it to three questions: industry, role, and the one goal that matters most. Every answer must visibly change the first session. Behind it, model content as **Industry packs**, so a new industry is new content and config, not new screens.

The market agrees on the shape. ELSA sells by industry and department (Banking, IT, Manufacturing…), with linguists tailoring vocabulary per business unit \[1\]\[2\]. Busuu builds sector content with industry experts \[3\]. Consumer apps ask *why* you learn before anything else and delay heavy questions until you have seen value \[4\]\[5\]\[6\].

**Five decisions to lock now (cheap in MVP, expensive later):**

1. **Profile = industry + role + goal + audiences**, stored as IDs, not text. MVP has one value per field: `software` / `engineer`.
2. **All learning content is tagged** with `industry`, `role[]`, `scenario`, `audience`. Untagged = `general`.
3. **Audiences become data.** Teammate / Manager / Client is the software set. Banking gets Colleague / Manager / Customer / Regulator.
4. **Onboarding questions come from config.** The step renders whatever options the active packs provide.
5. **Copy uses tokens** for industry nouns (`{audience.external}`, `{artifact.ticket}`), never hard-coded "client", "PR" or "staging".

What not to do: no industry picker with 20 empty industries, no long survey, no separate app per industry.

## Market scan

| Product | What it asks / tailors | Lesson for us |
| --- | --- | --- |
| **ELSA (enterprise)** | Industry pages (IT, Banking, Manufacturing, Logistics, Consumer goods). Paths per department: e.g. Banking → retail banking, operations, IT, sales, legal, HR. Level test sets the plan; linguists tailor vocabulary per business unit \[1\]\[2\]\[7\]. | Industry → department/role is the proven hierarchy. Customisation is human-heavy and B2B. |
| **ELSA (consumer app)** | Name → mother tongue → level → reason for learning → interests → focus area → voice \[8\]. No profession question. | Mother tongue and goal come first. Interests are multi-select chips. |
| **Busuu for Business** | Sector content written with industry experts; business language for meetings, presentations, negotiation; fits shift work \[3\]. | Credibility comes from expert-reviewed content per sector. |
| **Babbel for Business** | Public pages show general business courses, not industry tracks \[9\]. | Generic business English is the baseline we must beat. |
| **Duolingo** | Goal → motivation ("why are you learning?") → level or placement test → first lesson. Sign-up comes *after* the first lesson \[4\]\[5\]. | Ask why first. Show value before asking for more. |
| **SaaS onboarding (Notion, Clay)** | Welcome survey where each answer changes what you see next; inferred answers shown and editable \[6\]. | A question that changes nothing is a tax. |
| **Role-based SaaS** | Ask role at sign-up or later (progressive profiling); route each role to its own starting point \[10\]. | Ask the minimum now, the rest later in context. |

**Gap in the market:** ELSA does industry content for companies, and consumer apps do motivation. No one we found does *your real messages, scored against your industry's audiences*. That is our wedge, and it travels to any industry.

## Onboarding options

### A. Where the work questions go

| Option | Pros | Cons |
| --- | --- | --- |
| **A1. Full survey up front** (industry, role, seniority, goals, level, audiences, time) | Rich profile from day one | Drop-off; users pick anything to get through; most answers change nothing yet \[6\] |
| **A2. Three questions, then value** (industry → role → top goal), rest asked in context ⭐ | Fast; every answer shapes session 1; matches Duolingo and progressive profiling \[4\]\[10\] | Profile is thin at first |
| **A3. Infer from first message** (detect industry/role from pasted text) | Zero questions | Wrong guesses feel creepy; needs a pasted message first; privacy risk |
| **A4. Invite / company code sets it** (B2B) | Zero friction for employees; admin picks the pack | Only works with a company buyer |

**Recommendation: A2 now, A4 when B2B arrives.** Use A3 only as a suggestion ("Looks like you work with customers. Add *Customer*?"), never a silent decision.

### B. How to pick industry

| Option | Pros | Cons |
| --- | --- | --- |
| **B1. Flat list** of all industries | Simple | Long; shows industries with no content |
| **B2. Cards for live packs + "Other" with free text** ⭐ | Honest; free text becomes demand data for the next pack | "Other" users get the general pack |
| **B3. Search box** | Scales to 100+ | Overkill under \~12 packs |

### C. How to pick role

Roles come from the chosen pack (Banking: Teller, Relationship manager, Operations, Compliance, IT…). Show 4–8 cards plus "Something else". Allow **one primary role**; multi-role adds confusion for little gain.

### D. How to pick the goal

Ask the outcome, not the skill. Single choice, with examples in the user's world:

- Write clearer messages to {audience.internal}
- Sound professional with {audience.external}
- Speak up in meetings
- Prepare for an interview or promotion

Goal sets the default session mix (more Messages vs more Phrases vs Role-play). It never locks features.

### E. Skip and edit

Every question has **Skip** (falls back to `general`). Everything is editable in Settings › Your work. Changing the pack re-ranks content; it never deletes history.

## Content architecture: Industry packs

> **Export note:** this diagram is an embedded widget in the source doc and was dropped by the Markdown export. Its text is kept below as a table, unchanged. Source: https://claude.ai/artifact/4pZCh92FMPLhpCujFrQKhp

**content model · profile, industry pack, shared core** — A new industry is a new pack on the same core

| Box | Contents |
| --- | --- |
| Learner profile | industry · role · goal · audiences · mother tongue |
| → *picks* → **Industry pack (e.g. Banking)** (highlighted) | contains the four boxes below |
| Industry pack › Roles | Teller, Relationship manager · Compliance, Operations, IT |
| Industry pack › Audiences + tone rules | Colleague, Manager, · Customer, Regulator |
| Industry pack › Scenarios | Explain a fee, chase a doc, · report an incident |
| Industry pack › Content | Phrases, words, practice · sets, role-play prompts |
| ↓ Core, shared by every pack | Tense path · grammar · journal · mistake log · masking · review engine · teacher loop |

Grammar and tenses do not change by industry; audiences, scenarios and vocabulary do. So the app splits into a **shared core** and swappable **packs**.

| Pack part | Software (MVP) | Banking (example) | Construction (example) |
| --- | --- | --- | --- |
| Roles | Engineer, QA, Lead, PM | Teller, RM, Operations, Compliance | Site engineer, PM, Safety officer |
| Audiences | Teammate, Manager, Client | Colleague, Manager, Customer, Regulator | Crew, Subcontractor, Client, Inspector |
| Channels | Slack, email, PR, stand-up | Email, phone, chat with customer | Email, site report, radio, RFI |
| Scenarios | Status update, bug report, estimate push-back | Explain a fee, request KYC docs, apologise for a delay | Report a delay, raise a safety issue, request a change order |
| Tone rules | Client = polite, no jargon | Customer = clear, no promises; Regulator = formal, exact | Inspector = formal; Crew = short, direct |
| Masking | Client, project, URLs | + account numbers, customer names | + site address, contract values |

**One pack = one folder of data:** `pack.json` (roles, audiences, channels, tone rules, masking patterns), plus tagged phrases, words, practice sets and role-play prompts. Content IDs stay global so a phrase can sit in several packs ("Could you please confirm…" is in all of them).

**Quality bar per pack:** at least 6 scenarios, 150 phrases, 3 practice sets per role, and a review by someone who works in that industry (Busuu and ELSA both rely on industry experts \[2\]\[3\]).

## Build into the MVP now

The MVP still ships only the Software pack. These changes cost days now and save a rewrite later.

| # | Change | Where | Effort |
| --- | --- | --- | --- |
| 1 | `profile` record: `industryId`, `roleId`, `goalId`, `audienceIds[]`, `explainLang` | Data model | S |
| 2 | Tags on every content item: `industry`, `roles[]`, `scenario`, `audience`, `level` | Content schema | S |
| 3 | Audience picker in S02 reads from the pack, not a fixed list of 3 | S02, S03, S07, S08 | S |
| 4 | Tone rules and masking patterns live in `pack.json`, not in prompts | Review engine | M |
| 5 | Copy tokens for industry nouns: `{audience.internal}`, `{audience.external}`, `{channel.chat}` | UX writing doc | S |
| 6 | Onboarding step renders from config; MVP shows Software pre-selected | S13 | S |
| 7 | Settings › Your work: change industry, role, goal | S14 | S |
| 8 | Product events: `onboarding.answered`, `industry.other_text` (demand signal) | Analytics | S |

**Registry entry to add:** F-14 Industry packs (Idea, P3). MVP scope is items 1–8; new packs are P3.

**MVP UX rule:** while only one pack is live, do not show an industry picker. Show one line: "Built for software teams. More industries soon." with a "Tell us yours" free-text field. The step gains cards only when a second pack ships.

## Proposed onboarding flow (multi-pack)

Sign in (S12) → S13, four short steps. One question per screen, big tap targets, a progress line, and **Skip** on every step. Total under 60 seconds.

| Step | Title | Options | What it changes immediately |
| --- | --- | --- | --- |
| 1 | **About you** | Name · Explain mistakes in (Tiếng Việt / English only) | Feedback language |
| 2 | **Where do you work?** | Cards for live packs + Other (free text) | Pack, vocabulary, masking patterns |
| 3 | **What's your role?** | 4–8 cards from the pack + Something else | Scenarios and phrases ranked first |
| 4 | **What matters most?** | One goal (examples use pack tokens) | Default session mix; first practice set |

Then one confirmation screen that *shows the payoff* \[6\]:

> **Your first session is ready.** 6 phrases for talking to customers · Present Perfect, step 1 · Your first message \[Start\] · Change answers

**Asked later, in context (progressive profiling \[10\]):**

- Who you write to most → on the first S02 audience pick.
- Level → inferred from the first 3 reviews, shown and editable.
- Reminder time → after the first finished session.
- Teacher → when the user first opens Send to teacher.

**Copy keys:** `onboarding.work.title`, `onboarding.work.other`, `onboarding.role.title`, `onboarding.goal.title`, `onboarding.ready.title`.

## Risks, open questions, roadmap

**Risks**

| Risk | Mitigation |
| --- | --- |
| Thin packs feel generic and break trust | Ship a pack only when it meets the quality bar; show "coming soon" otherwise |
| Regulated industries (banking, insurance) carry more sensitive data | Pack-level masking patterns; keep the "names masked before AI" promise; AppSec review per pack |
| Domain errors in AI feedback (wrong financial or legal term) | Expert-reviewed phrase bank; review engine prefers pack phrases; teacher loop stays |
| Brand stretch: "for engineers" positioning dilutes | Keep `{product.name}` neutral; tagline "Sound natural at work." already works for any industry |
| Onboarding grows with each pack | Hard cap: 4 steps; new questions must move to "asked later" |

**Open questions**

1. B2C first or B2B (company code, A4) for new industries?
2. Which second pack? Pick from `industry.other_text` demand and your own network (banking and finance are common in Vietnam's outsourcing clients).
3. Who writes and reviews packs: in-house linguist, industry freelancers, or teachers already in the loop?

**Roadmap**

| Phase | Scope |
| --- | --- |
| MVP (now) | Software pack only; items 1–8 built in; "Tell us yours" field |
| P3 | Pack authoring format and checklist; 2nd pack (data-driven choice) |
| P4 | Industry and role cards in onboarding; company code for B2B; pack-level reports |

## References

1. [ELSA for Banking](https://vn.elsaspeak.com/en/banking), accessed Oct 31, 2026
2. [ELSA for IT](https://vn.elsaspeak.com/en/IT), accessed Oct 31, 2026
3. [Busuu for Business, Retail](https://business.busuu.com/retail), accessed Oct 31, 2026
4. [Duolingo user onboarding, GoodUX by Appcues](https://goodux.appcues.com/blog/duolingo-user-onboarding)
5. [Duolingo's onboarding 2 years on, UX Collective](https://uxdesign.cc/duolingos-onboarding-2-years-on-3cbccad139f7)
6. [User onboarding flow for motivation, Appcues](https://www.appcues.com/blog/user-onboarding-flow-for-motivation)
7. [ELSA Enterprise](https://elsaspeak.com/en/enterprise/business)
8. [ELSA Speak onboarding screens, ScreensDesign](https://screensdesign.com/apps/elsa-speak-english-learning/?vs=157193)
9. [Babbel for Business shop](https://shop.babbelforbusiness.com/), accessed Oct 31, 2026
10. [Customized SaaS onboarding by role, Clearbit](https://clearbit.com/blog/customized-saas-on-boarding-actions-person-role-referring-link)

Not verified: Speak's onboarding questions (flow screens are gated) and Grammarly's personal onboarding (its public page covers teams only).
