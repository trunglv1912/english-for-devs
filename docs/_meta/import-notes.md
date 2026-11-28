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

## Repo reorganisation (Nov 1, 2026)

Files were moved into topic folders and given YAML front matter (title, type, phase, status, owner, source URL). Body text was not changed. Path map: `prd.md`, `feature-registry.md`, `feature-deep-dive.md`, `scenarios.md` → `product/`; `ux-writing.md` → `ux/`; `content-pack.md` → `content/`; `multi-industry-expansion.md` → `research/`; `phase2/architecture.md` → `architecture/architecture-overview.md`; `phase2/system-design.md` → `architecture/system-design.md`; `phase2/adrs.md` → `adr/adrs.md`; `IMPORT-NOTES.md` → `_meta/import-notes.md`. Front matter `status` and `owner` are filled only where `README.md` › Docs states them.

## Design folder index (Nov 1, 2026)

Added `design/README.md` (repo-only index: board → S-xx → F-xx, phone views, DS, shared components, spec boards) and logged C10–C12, L1–L3 and the `support.js` export loss. No board or `canvas.json` was changed.

## Docs index merged into README (Nov 1, 2026)

`docs/index.md` was merged into `docs/README.md` as the repo-only section **Repo map (local)**, below a `BEGIN repo-local` marker, to follow the workspace convention `README.md` = folder index. The mirrored body above the marker is byte-identical to the export; front matter gained `local_sections`. On re-export, replace only the text above the marker.
