---
title: "English for Devs — Feature registry & change process"
type: product
phase: 1
source: https://claude.ai/artifact/JqwgEw7GWMkrtEUnfciC2f
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — Feature registry & change process

Oct 31, 2026 · @CY

Every feature has one row here, and that row is where a change starts: add, change or remove a feature by editing its row first, then the PRD, the design canvas and the copy, in that order. Fourteen features are designed (F-01 … F-09, F-12, F-13, F-15 … F-17) across 18 screens (S01 … S18) plus 5 email templates. F-14 Industry packs is partly designed: its scaffolding (profile, tags, per-pack rules) ships in the MVP, new packs later. Two more are parked ideas.

## Registry

| ID | Feature | Priority | Status | User stories | Screens | Shared components | Copy key prefix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-01 | Evening session (10 / 20 min) | Must | Designed | US-01 | S01 | NavLinks, Segmented, Step row, SessionBar | `today.*` |
| F-02 | Review today's messages with code-driven masking (business rule sets) | Must | Designed | US-02 | S02 | SubNav, Option buttons, Mask chip | `messages.*` |
| F-03 | Feedback and required rewrite | Must | Designed | US-03 | S03 (+ phone) | Issue card, Input, Badge | `review.*` |
| F-04 | Words and phrases by topic, spaced review | Must | Designed | US-04 | S06 | SubNav, Chips, Topic filter, Rating buttons, SessionBar | `phrases.*` |
| F-05 | Sequential tense path | Must | Designed | US-05 | S05 | SubNav, Unit row, Step bar | `tenses.*` |
| F-06 | Progress and mistake log | Must | Designed | US-06 | S08, S01 card | SubNav, Stat tile, Trend bars | `progress.*` |
| F-07 | Daily journal | Should | Designed | US-08 | S04 | SubNav, Target chips | `journal.*` |
| F-08 | Role-play chat with personas | Should | Designed | US-09 | S07 | SubNav, Option buttons, Chat bubble | `roleplay.*` |
| F-09 | Teacher review loop | Should | Designed | US-07 | S09, S10, S11 | Dialog, Comment card, Rubric | `share.*`, `teacher.*`, `inbox.*` |
| F-10 | Quick check during work hours | Could | Idea | — | — | — | — |
| F-11 | Speaking practice for standups | Could | Idea | — | — | — | — |
| F-12 | Sign up / sign in (one email flow), sign out, onboarding (language and role, goal, session) and settings (your work, teachers, session, data) | Must | Designed | US-10 | S12, S13, S14 (+ phone) | Brand, NavLinks, Switch, Option card | auth.\*, onboarding.\*, settings.\* |
| F-13 | Practice sets by topic, own mistakes first | Must | Designed | US-11 | S15 | SubNav, Option buttons, SessionBar | practice.\* |
| F-14 | Industry packs: roles, audiences, scenarios, content and masking rules per industry | Should (scaffolding) · Could (new packs) | Partly designed | AC-02.2, AC-10.2, AC-10.3 | S13, S14, NFR · Masking, S13 Future (P4) | Option buttons, Mask chip | onboarding.work.\*, settings.work.\* |
| F-15 | Levels CEFR A1–C1: tenses, sentence patterns and words per level, level check | Must | Designed | US-12 | S16 (+ S05, S06) | SubNav, level card, unit row | levels.\* |
| F-16 | Notebook: private notes and saved items | Should | Designed | US-13 | S17 | SubNav, filter chips, note card | notebook.\* |
| F-17 | Learner report for teachers: shared, read-only, weekly signals (no lesson plans) | Should | Designed | US-14 | S18, S14, email.reportShared | Stat card, signal card, switch | report.\*, email.reportShared.\* |

**Status values:** Idea → Proposed → In design → Designed → In build → Shipped; a removed feature becomes **Removed (date)** and its row stays for history.

## Where each part of a feature lives

| Layer | Location | Owner |
| --- | --- | --- |
| Why and acceptance criteria | Business & PRD (US-xx, AC-xx.y) | Product Owner + BA |
| Screens and flows | Design canvas: artboards titled `S-xx · Name`, IA board shows feature tags | Product Designer |
| Menus and tabs | Canvas components Brand (product name), NavLinks (main menu), SubNav (section tabs) and SessionBar (evening flow) — one edit updates every screen | Product Designer |
| Colours, type, components, states | Design system row on the canvas (DS 1–4) | Product Designer |
| Words and sample data | UX writing & content standards; copy keys `screen.section.element` | Designer + Content lead |
| Teaching content | `content/` files (later, Phase 2) | Content lead |
| Emails | Canvas board Emails · 4 templates; copy keys email.\* | Product Designer + Content lead |

## How to add a feature

- [ ] PO adds a registry row with the next ID, priority and status *Proposed*
- [ ] BA writes the user story and acceptance criteria in the PRD (next US-xx)
- [ ] Designer decides where it lives in the IA: new tab (edit SubNav), new section (edit NavLinks) or inside an existing screen
- [ ] Designer adds artboards titled `S-xx · Name`, built only from DS tokens and components; designs all five states
- [ ] Designer tags the screen on the IA board with the feature ID
- [ ] Content lead writes copy with keys and checks sample data against the fixtures table
- [ ] PO reviews against acceptance criteria; status → *Designed*; changelog line added

## How to change a feature

- [ ] Note the change and reason in the registry row and the changelog
- [ ] Update affected acceptance criteria in the PRD (edit in place; keep the ID)
- [ ] Change the screens; if a shared component changes, check every screen listed in its row
- [ ] Re-check copy keys, states and accessibility (contrast, focus, labels)

## How to remove a feature

- [ ] Set the registry row to *Removed (date)* with a one-line reason; never delete the row or reuse its ID
- [ ] Mark its user stories *Removed* in the PRD
- [ ] Remove its tab or menu item in SubNav / NavLinks, then delete its artboards
- [ ] Remove its feature tags from the IA board and fix any flow that pointed to it
- [ ] Retire its copy keys; add a changelog line

## Design definition of done

- Uses only DS tokens and components; a new component is added to the DS row first
- Default, empty, loading, error and success states designed with written copy
- Works at 1280 px and 390 px; touch targets ≥ 44 px; contrast ≥ 4.5:1
- Sample data only from the fixtures table; every dynamic value annotated as a token
- Screen ID and feature tag present on the IA board

## Changelog

| Date | Change | Features |
| --- | --- | --- |
| Oct 31, 2026 | Registry created; nav and tabs moved to shared components; Theme B applied; fixture names applied to all screens | All |
| Oct 31, 2026 | Practice, Vocabulary and Workplace screens replaced by Tense path, Phrases, Today's messages and Role-play | F-02, F-04, F-05, F-08 |
| Oct 31, 2026 | Added F-12 (sign in, onboarding, settings incl. private-name list required by AC-02.2); product name moved to Component · Brand (working name Clearline); core-flow states board; 2 more phone frames | F-02, F-03, F-12 |
| Oct 31, 2026 | Dark theme (DS 5, token mapping) and Appearance setting; explanation language choice in onboarding and Settings (AC-10.6, AC-10.7) | F-12, F-03 |
| Oct 31, 2026 | User review against original brief: added Practice by topic (F-13), words + topic filter in Phrases, SessionBar for the evening flow, journal as step-3 option, 4 email templates | F-01, F-04, F-07, F-09, F-13 |
| Oct 31, 2026 | Phase 1 final review: counts and statuses aligned across docs; PRD scope table carries feature IDs; roadmap includes F-12/F-13; stale button names, hard-coded product name and 'big fixes' wording removed; glossary extended | All |
| Oct 31, 2026 | Account lifecycle made explicit: one flow for sign up and sign in, consent line, invite-only allowlist without enumeration, sign out and sign out everywhere (AC-10.8 … AC-10.11) | F-12 |
| Oct 31, 2026 | Masking reclassified as an NFR: built into code with business-defined rule sets (Core, Industry pack, Organisation, learned misses), fail closed, versioned; removed from onboarding and Settings. Onboarding cut to 3 steps + ready screen. Settings gains Your work. Added F-14 and the NFR · Masking board. | F-02, F-12, F-14 |
| Oct 31, 2026 | Personal learning + teacher insight: Levels CEFR A1–C1 (S16), Notebook (S17), Learner report for teachers (S18) with sharing switch in Settings and email.reportShared. Learn tabs: Levels, Tenses, Phrases, Practice, Notebook. Principle: the app connects; teachers write their own lesson plans. | F-15, F-16, F-17, F-04, F-05 |
