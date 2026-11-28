---
title: "English for Devs — Content pack v0.1 (seed curriculum)"
type: content
phase: 1
source: https://claude.ai/artifact/1Fi8rHkMvBDEXTRTmCfaUc
source_date: 2026-11-01
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — Content pack v0.1 (seed curriculum)

Nov 1, 2026 · @CY

## Summary

The app ships with one ready-made content pack, so it works on day one without any expert input. Experts review the pack later, and their approved changes ship as new versions. Every item is **original** and written for Vietnamese software engineers. Lessons, examples and answers are in English; explanations are in Vietnamese.

|  | Count |
| --- | --- |
| Levels | 5 (CEFR A1, A2, B1, B2, C1) |
| Units | 52 (26 tense, 26 sentence pattern) |
| Practice items | 79 (choose, fill, rewrite) |
| Words | 96 in 12 topics |
| Level check | 15 items (3 per level) |

**Status: draft v0.1.0.** One internal review pass has been done (38 fixes applied: ambiguous answers, missing variants, unnatural English, Vietnamese wording, level placement). The pack is not yet expert-approved.

**Files:** `content-pack-software-v0.1.0.zip` holds the JSON the app loads, a validator and a README for Claude Code. `content-pack-v0.1-review.xlsx` is the workbook for expert reviewers.

## Curriculum map

Each level has tense units, sentence patterns for work, and word topics. Units link to S05 (Tenses), S06 (Phrases) and S15 (Practice); S16 Levels shows this map.

| Level | Can do at work | Tenses | Sentence patterns | Word topics |
| --- | --- | --- | --- | --- |
| **A1** Starter | Introduce yourself, your role and simple daily tasks. | Present Simple: be · Present Simple: routines · Present Continuous: now · Past Simple: was / were · can / can't | I'm a/an + role on the + team · I work on + area · Can you + verb, please? · Thanks for + noun / V-ing | Daily work · Team and roles |
| **A2** Elementary | Give short updates, report a bug, ask simple questions. | Past Simple: regular and irregular · Past Continuous · Future: going to and will · Present Perfect: just, already, yet, ever · have to / should | I'm going to + verb + time · I've just + past participle · Could you + verb, please? · Sorry, do you mean …? · Let me + verb | Bugs and testing · Meetings |
| **B1** Intermediate | Write clear status updates, bug reports and polite requests. | Past Simple vs Present Perfect · Present Perfect Continuous · Future: will vs going to vs present continuous · Passive: present and past · First and second conditional · used to | Could you please + verb…? · I've been + V-ing + for / since · Sorry for + V-ing / Apologies for + noun · Quick update: … · I'm not sure if / whether … · It looks like + clause | Testing and bugs · Deploys and releases · Meetings and planning · Priorities and follow-up |
| **B2** Upper intermediate | Explain trade-offs, push back, write neutral incident notes. | Past Perfect in incident reports · Future Continuous and Future Perfect · Passive in all tenses, and reporting · Reported speech · Third conditional · Past modals: must have, might have, should have · Tense distancing for politeness | If we …, we'll … (trade-offs) · It might be worth + V-ing · Would it be possible to + verb…? · I'd suggest + V-ing / that we … · Unfortunately, we won't be able to … because … · The main reason is that … · Just to clarify / To recap … | Estimates and risk · Architecture talk |
| **C1** Advanced | Lead meetings, write postmortems and diplomatic emails. | Narrative tenses for postmortems · Mixed conditionals · Inversion for formal writing | It seems / appears that … · What we need is … (cleft) · I take your point, but … · Had we known …, we would have … | Strategy and stakeholders · Incidents and postmortems |

**Level-up rule (AC-12.4):** core units done, practice accuracy ≥ 80%, and the level's patterns used ≥ 5 times in real writing. A change suggested by real writing always asks the learner first (AC-12.6).

**Sample unit (B1-PT-03, Sorry for / Apologies for):** rule\_vi “Teammate: Sorry for the late reply. Client: Apologies for the delayed response… Nhớ mạo từ the.” · mistake “Sorry for late reply.” → “Sorry for the late reply.” · practice: rewrite “Sorry for late reply.” for a client → “Apologies for the delayed response.”

## Data model and files

| File | One record = | Key fields |
| --- | --- | --- |
| `manifest.json` | the pack | `pack`, `version`, `status`, `counts`, `review.statuses` |
| `levels.json` | a CEFR level | `id` (A1…C1), `name`, `cando`, `unit_ids.tense[]`, `unit_ids.pattern[]`, `word_topics[]`, `level_up` |
| `units.json` | a tense or pattern unit | `id`, `level`, `kind`, `order`, `title`, `goal`, `rule_en`, `rule_vi`, `form[]`, `examples[]`, `common_mistakes[{wrong,right,why_vi}]`, `use_in_real_writing`, `practice_ids[]`, `pack`, `industry`, `roles[]`, `audience[]`, `core` |
| `practice.json` | a practice item | `id`, `unit_id`, `type` (choose / fill / rewrite), `prompt`, `source`, `options[]`, `answer`, `accept[]`, `explain_vi`, `audience`, `grading` |
| `words.json` | a word or phrase | `id`, `level`, `topic`, `term`, `pos`, `meaning_vi`, `example`, `collocations[]`, `register` |
| `placement.json` | a level-check question | `id`, `level`, `prompt`, `options[]`, `answer`, `explain_vi` |

Every record also has `source` (`original`), `status`, `reviewed_by` and `version`, matching the PRD content strategy fields.

**ID rules.** `B1-T-02` tense, `B1-PT-03` pattern, `B1-W-T2-05` word, `B1-PT-03-P01` practice, `PL-07` level check. IDs never change after release; a removed item becomes `retired`, so learner history stays valid.

**Grading.** `choose` and `fill` use `exact_normalised` (ignores case, extra spaces, curly vs straight apostrophes; `accept` lists variants). `rewrite` uses `ai_rubric`: `answer` and `accept` are reference answers for the AI grader, not the only correct ones.

**Tags for later packs (F-14).** `pack`, `industry`, `roles[]` and `audience[]` already exist, so a Banking pack adds files without a schema change. Tense units are tagged `industry: general` and are shared by every pack.

**Checks.** `python3 src/validate.py` fails on duplicate IDs, unknown levels or units, a `choose` answer missing from its options, a `fill` item without a blank, missing Vietnamese explanations, or a word whose example doesn't use it.

## Writing rules for content

1. **Real work, real people.** Every example is something a Vietnamese engineer would send to a teammate, lead or client. Use the fixtures (Minh, Linh, David, Sarah, \[CLIENT\], \[PROJECT\]); no real company or person names.
2. **One unit, one idea.** A rule fits in one sentence (`rule_en`) and two or three in Vietnamese (`rule_vi`).
3. **Teach the mistake Vietnamese speakers actually make.** Each unit lists 1–3 `common_mistakes` with a short reason: missing articles, tense with a finished time, literal translation, too casual for clients.
4. **Audience matters.** Patterns show the teammate and the client version when they differ. Client versions are polite, specific and never casual.
5. **Practice that has one right answer.** A `choose` item has exactly one correct option. A `fill` gives a hint, and the answer is not the hint repeated. `accept` lists contractions, full forms and US/UK variants.
6. **Vietnamese explanations are plain and short.** Name the rule, give the reason, no grammar jargon beyond the tense name. Where US and UK English differ, say so instead of calling one wrong.
7. **Level by what the learner can do at work,** guided by public CEFR descriptions (Core Inventory, English Grammar Profile) \[1\]\[2\]; put an item one level higher when it is mainly for client-facing or formal writing.
8. **Original only.** No sentences copied from books, courses or tests. Placement items must not repeat practice items.
9. **Every unit ends with real use:** a `use_in_real_writing` prompt that sends the learner back to Today's messages or the journal.

## Expert review workflow

**Who reviews:** an ESL teacher who knows CEFR (grammar, level, Vietnamese explanations), and a software-team English reviewer (is this how engineers and clients really write?). Both are part-time content roles in the PRD team table.

**Statuses:** `draft` → `in_review` → `approved` or `needs_changes`; `retired` hides an item from new learners but keeps history.

**Steps**

1. The PO exports the workbook (`src/review_book.py`) and sends it to reviewers. Each sheet has three orange columns: Review status, Reviewer, Comment / suggested fix.
2. Reviewers set a status per row and, for `needs_changes`, write the exact replacement text. They never edit IDs.
3. The content owner merges changes into `src/*.py` (or the JSON), runs `build.py` and `validate.py`, and records `reviewed_by` and a new item `version`.
4. The pack version goes up: patch for wording fixes (0.1.1), minor for new units or topics (0.2.0), major for a level restructure (1.0.0).
5. Only `approved` items reach production. Draft items stay available in dev and staging, so the app keeps working during review.
6. Learner data refers to item IDs, so edits never break history. If an answer changes, past practice results stay as they were and are marked "item updated".

**Feedback from the app.** Learner "Not right?" reports (M7) and teacher disagreements (K7) are grouped by item ID each week, and the top items go into the next review batch.

## Known gaps and next batches

| Gap | Why it matters | Next batch |
| --- | --- | --- |
| Only 1–3 practice items per unit | A 10-minute session needs \~10 items; repeats get boring | v0.2: 6 items per unit, mixed types |
| Tense units have no 4-step content yet (notice → rule → practice → use) | S05 expects 4 steps | v0.2: a "notice" text and a short dialogue per unit |
| Topic-based practice sets (S15) are not defined | Practice by topic is a Must (F-13) | v0.2: 2 sets per word topic, drawn from words and patterns |
| Role-play scenarios and journal prompts | F-07, F-08 need seed prompts | v0.2: 10 scenarios, 30 journal prompts |
| Level check has 15 items | Short tests misplace learners | v0.3: 40-item bank, 15 drawn at random |
| C1 is thin (3 tense, 4 pattern units) | Fewer learners there at launch | v0.3 |
| Only the Software pack | F-14 later | Banking pack after demand data |
| No audio | Speaking is out of MVP scope | Later |

My self-score for this draft: **7/10** as seed content (correct, original, reviewable, runs the app), **not** production-ready until an ESL expert has approved it.

## References

1. [British Council / EAQUALS Core Inventory for General English — TeachingEnglish](https://www.teachingenglish.org.uk/article/british-council-eaquals-core-inventory-general-english?page=1)
2. [English Profile Programme: the first three years — Cambridge](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/B38E07193AFBADA096CA556CE35503D5/S2041536210000061a.pdf/english_profile_programme_the_first_three_years.pdf)
3. [English grammar CEFR level requirements — TrackTest](https://tracktest.eu/english-grammar-cef-level-requirements/) (used only as a cross-check)

The references set the grammar scope per level. No text from them is reproduced.
