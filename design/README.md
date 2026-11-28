---
title: Design canvas index
type: note        # workspace enum; repo role: folder index (README.md = index)
status: active
tags: [design, canvas, index]
owner: Product Designer
updated: 2026-11-28
mirror: false     # repo-only page; the boards and canvas.json are exported unchanged
source: https://claude.ai/artifact/Hzep24FNEpCFx1h4jPxiEj
related: [S01-S18, F-01-F-17, NFR-05, ../docs/product/feature-registry.md, ../docs/_meta/import-notes.md]
---

# Design canvas index

The visual spec for {product.name}. Every `*.dc.html` file, `canvas.json` and `tokens.css` is a 1:1 export of the claude.ai Design canvas. This page adds no design facts; it only says which board is which.

## How to view

- Open the [Design canvas on claude.ai](https://claude.ai/artifact/Hzep24FNEpCFx1h4jPxiEj). The files here load `./support.js` from the canvas runtime, which is not exported, so they do not render when opened locally.
- `canvas.json` holds each board's position, size, title and the `order` list. Boards link to each other by bare file name (`dc-import name="…"`, `href="….dc.html"`), so **do not rename or move files here**.

## Conventions for this folder

| Rule | Why |
| --- | --- |
| `README.md` is the only repo-authored file here; everything else (boards, `canvas.json`, `tokens.css`) is a 1:1 export | Workspace convention: `README.md` = folder index. Re-exports overwrite boards, never this page |
| File names stay as exported (PascalCase `*.dc.html`), not kebab-case | Exception to the workspace naming rule: `canvas.json` keys, `dc-import name="…"` and `href` links all use these exact names in one flat folder. Renames happen in the canvas source, then re-export |
| No subfolders | Same reason: a board in a subfolder drops off the canvas and breaks imports and links |
| Colours, type, space and radius come only from `tokens.css` (`var(--…)`) | One source for every board and for `apps/web/src/styles/tokens.css`; light and dark share names. Only `Emails`, `DS-ThemeB` and `DS-Dark` keep literal values (mail clients; palette studies) |
| The Feature registry owns the S-xx ↔ F-xx mapping | "One fact, one place": this index is navigation only. When the registry or IA board changes, update the tables below in the same change |

## Rules

- Change a board in the canvas source, then re-export the whole folder. Do not edit files here.
- Docs are the source of truth. If a board disagrees with a doc, log it in [`docs/_meta/import-notes.md`](../docs/_meta/import-notes.md).
- Feature changes follow the Feature registry order: registry row → PRD → canvas → copy.

## Screens (S01–S18)

Grouped by IA section. "Canvas title" is the board title in `canvas.json`.

| ID | Screen | File | Canvas title | Features | Phone |
| --- | --- | --- | --- | --- | --- |
| **Today** | | | | | |
| S01 | Today — evening session | `Main.dc.html` | 01 · Today — evening session | F-01, F-06 | `Phone-Today` |
| S01 | Session done + leave session (end states) | `SessionDone.dc.html` | S01 · Session done + leave session (phone) | F-01, F-06 | (phone board) |
| **Write** | | | | | |
| S02 | Today's messages | `Messages.dc.html` | 02 · Write › Today's messages | F-02 | `Phone-Messages` |
| S04 | Journal | `Journal.dc.html` | 04 · Write › Journal | F-07 | `Phone-Journal` |
| S07 | Role-play | `Roleplay.dc.html` | 07 · Write › Role-play | F-08 | |
| S03 | Feedback & rewrite | `Review.dc.html` | 03 · Feedback & rewrite | F-03 | `Phone-Review` |
| **Learn** | | | | | |
| S16 | Levels (CEFR A1–C1) | `Levels.dc.html` | S16 · Learn › Levels (CEFR A1–C1) | F-15 | |
| S05 | Tenses | `Tenses.dc.html` | 05 · Learn › Tenses | F-05 | `Phone-Tenses` |
| S06 | Phrases | `Phrases.dc.html` | 06 · Learn › Phrases | F-04 | `Phone-Phrases` |
| S15 | Practice | `Practice.dc.html` | S15 · Learn › Practice | F-13 | `Phone-Practice` |
| S15 | Practice: 5 exercise types and answer states | `Exercises.dc.html` | S15 · Practice › Exercise types (5) and answer states | F-13 | (360 px cards) |
| S17 | Notebook | `Notebook.dc.html` | S17 · Learn › Notebook | F-16 | |
| **Progress** | | | | | |
| S08 | Progress overview | `Progress.dc.html` | 08 · Progress | F-06 | `Phone-Progress` |
| S11 | Feedback inbox | `Feedback.dc.html` | 11 · Progress › Feedback inbox | F-09 | |
| **Account & settings** | | | | | |
| S12 | Sign in | `SignIn.dc.html` | S12 · Sign in | F-12 | |
| S13 | Onboarding | `Onboarding.dc.html` | S13 · Onboarding (3 steps + ready) | F-12, F-14 | |
| S14 | Settings | `Settings.dc.html` | S14 · Settings | F-12, F-14, F-17 | `Phone-Settings` |
| **Teacher (outside the app)** | | | | | |
| S09 | Send to teacher | `SendTeacher.dc.html` | 09 · Send to teacher | F-09 | |
| S10 | Teacher review (teacher's view) | `TeacherReview.dc.html` | 10 · Teacher review (teacher's view) | F-09 | |
| S18 | Learner report (teacher's view) | `LearnerReport.dc.html` | S18 · Learner report (teacher's view) | F-17 | |

Future: `Onboarding-Packs.dc.html` — S13 · Future (P4) · Onboarding with industry packs (F-14, not MVP).

## Phone views (390 px)

Phone-first: the 390 × 844 boards are the primary layout for these screens; the desktop board is the wide variant. Native boards are drawn for the phone; `Phone-Settings` still embeds the desktop board with `dc-import`.

| File | Kind | Screen |
| --- | --- | --- |
| `Phone-Today.dc.html` | Native, with `TabBar` | S01 |
| `Phone-Messages.dc.html` | Native, in-session header | S02 |
| `Phone-Review.dc.html` | Native, in-session header | S03 |
| `Phone-Phrases.dc.html` | Native, in-session header | S06 |
| `Phone-Tenses.dc.html` | Native, section chips, `Lesson`, `TabBar` | S05 |
| `Phone-Practice.dc.html` | Native, section chips, `TabBar` | S15 |
| `Phone-Progress.dc.html` | Native, section chips, `TabBar` | S08 |
| `Phone-Journal.dc.html` | Native, section chips, `TabBar` | S04 |
| `Phone-Settings.dc.html` | Embeds `Settings` | S14 |

## Design system v0.2

| File | Canvas title |
| --- | --- |
| `tokens.css` + `Tokens.dc.html` | DS 0 · Tokens (tokens.css) |
| `DS-Foundations.dc.html` | DS 1 · Foundations |
| `DS-Components.dc.html` | DS 2 · Components & states |
| `DS-Content.dc.html` | DS 3 · Content, copy & sample data |
| `DS-ThemeB.dc.html` | DS 4 · Theme B — Navy & Sky (applied) |
| `DS-Dark.dc.html` | DS 5 · Dark theme |

## Shared components

Edit these once; every board that imports them updates.

| File | What | Imported by |
| --- | --- | --- |
| `Brand.dc.html` | Product name (Tweaks › productName) | Almost every screen, Emails |
| `NavLinks.dc.html` | Main menu | S01–S08, S11, S14–S17 |
| `SubNav.dc.html` | Section tabs (Write, Learn, Progress) | S02, S04–S08, S11, S15–S17 |
| `SessionBar.dc.html` | Evening session steps; Finish opens SessionDone | S02, S03, S05, S06 |
| `TabBar.dc.html` | Phone tab bar: the NavLinks sections at 390 px | Phone-Today, Phone-Tenses, Phone-Practice, Phone-Progress, Phone-Journal |
| `Lesson.dc.html` | Lesson sheet: key rule, watch-out, pattern, Vietnamese gloss, teammate vs client | Tenses, Phone-Tenses (full); Phone-Today (compact) |

## Specs and coverage boards

| File | Canvas title | Ties to |
| --- | --- | --- |
| `IA.dc.html` | IA · Sitemap, screen and feature IDs | Feature registry |
| `States.dc.html` | States · core flow | S02, S03 |
| `Emails.dc.html` | Emails · 6 templates | F-09, F-12, F-17 (see conflict C1) |
| `Masking.dc.html` | NFR · Masking rule sets (built in, no settings) | NFR-05, F-02, F-14 |
| `Edge-Account.dc.html` | Edge cases · account & session (A, T, X) | Scenarios doc |
| `Edge-Review.dc.html` | Edge cases · review, teacher & progress (M, K, G, P, S) | Scenarios doc |

## Change log

- Nov 28, 2026: P1 (canvas version 50). Tenses uses the `Lesson` component in place of its own examples card. New native phone boards `Phone-Tenses`, `Phone-Practice`, `Phone-Progress` and `Phone-Journal`; outside a session, phone boards show section chips under the brand. TabBar Learn opens Phone-Tenses and Progress opens Phone-Progress.
- Nov 28, 2026: phone-first (canvas version 49). `Phone-Today`, `Phone-Messages` and `Phone-Review` redrawn as native 390 × 844 boards; added `Phone-Phrases` (S06 review with interval buttons) and the `TabBar` component; accent colour now comes only from `tokens.css` (the Tweaks accent was removed).
- Nov 28, 2026: P0 from the design review. Added `tokens.css` and DS 0 · Tokens; replaced 1,640 hex values on 35 boards with tokens; added `Exercises` (S15, five types × four answer states), `SessionDone` (S01 end states) and the `Lesson` component; SessionBar Finish now opens SessionDone.

- Nov 1, 2026: page created from the design-folder review. Boards and `canvas.json` unchanged.
