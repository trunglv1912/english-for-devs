# Content pack: software · v0.1.0 (draft)

Seed curriculum for {product.name}. The app must run on this pack alone. Experts review it in `review/content-pack-v0.1-review.xlsx`; approved changes are merged back into `content/*.json` and the pack version is bumped.

## Files

| File | What it holds |
|---|---|
| `content/manifest.json` | Pack id, version, status, counts, review roles and statuses |
| `content/levels.json` | CEFR A1–C1: name, can-do line, unit ids by kind, word topics, level-up rule |
| `content/units.json` | 52 units (26 tense, 26 sentence pattern): goal, rule_en, rule_vi, form, examples, common_mistakes, use_in_real_writing, practice_ids, tags, review metadata |
| `content/practice.json` | Practice items: `choose` / `fill` / `rewrite`, answer, accept, explain_vi, grading |
| `content/words.json` | Words by level and topic: term, pos, meaning_vi, example, collocations, register |
| `content/placement.json` | 15-item level check, 3 per level |
| `src/*.py` | Source of truth for the draft; `python3 src/build.py && python3 src/validate.py` regenerates and checks the JSON |
| `src/review_book.py` | Builds the expert review workbook from the JSON |

## Rules the app relies on

- IDs never change once shipped: `{level}-T-NN` tense, `{level}-PT-NN` pattern, `{level}-W-Tn-NN` word, `{unit}-PNN` practice, `PL-NN` placement.
- `status`: draft → in_review → approved | needs_changes; `retired` hides an item but keeps learner history.
- Only `approved` items ship to production; `draft` items are allowed in dev and staging.
- `grading`: `exact_normalised` (case, spaces, curly vs straight apostrophes ignored; `accept` lists variants) or `ai_rubric` (rewrite items: `answer` and `accept` are reference answers, not the only right ones).
- `rule_vi` and every `*_vi` field follow the learner's explanation language; English-only learners see `rule_en`.
- Content is original, written for this app. Grammar scope per level is aligned with public CEFR descriptions, not copied from any course.
