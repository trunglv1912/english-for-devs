---
title: "English for Devs — README"
type: hub
phase: 1
owner: Product Owner
source: https://claude.ai/artifact/UtJBErtmjFexLgYcN3yRX4
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
local_sections: ["Repo map (local)"]   # repo-only, below the BEGIN repo-local marker; keep on re-export
---

# English for Devs — README

Oct 31, 2026 · @CY

English for Devs is a web app that helps a Vietnamese software engineer write natural, audience-appropriate English at work (Slack, email, PR/Jira) in a 10–20 minute evening session. English for Devs is the project codename; the product name is not final (`{product.name}`, working name Clearline). This README is the entry point: start here, then open the doc you need.

## Current focus

**Phase 1 — Product, business and UX/UI (now).** Make the problem, scope and experience unambiguous before any technical commitment. **Phase 2 — Technology (later).** Architecture, ADRs and system design exist as early drafts only; they are parked and not reviewed until Phase 1 is signed off.

**Known gaps in the Phase 2 drafts:** they predate F-12 (sign in, onboarding, settings), F-13 (practice), the email templates, the dark theme, the explanation-language choice and the shared canvas components. Update them before any build starts; until then the Phase 1 docs win on every conflict.

## Docs

| Doc | Answers | Phase | Status | Owner |
| --- | --- | --- | --- | --- |
| English for Devs — Business & PRD | Why, for whom, scope, user stories, acceptance criteria, metrics, roadmap | 1 | In review | Product Owner + BA |
| English for Devs — UX writing & content standards | How every word and sample value appears in designs and UI | 1 | In review | Product Designer |
| [Design canvas](https://claude.ai/artifact/Hzep24FNEpCFx1h4jPxiEj) | 18 screens, IA map, flows, states, 4 phone views, 5 email templates and the masking NFR spec | 1 | In review | Product Designer |
| Design system v0.1 (bottom row of the design canvas) | Light and dark tokens, type, components with states, responsive rules, sample data | 1 | In review | Product Designer |
| Research & validation log | What we tested with the learner and what changed | 1 | Planned | PO + Designer |
| English for Devs — Architecture overview | The parts of the system and how they talk | 2 | Parked draft | Tech Lead |
| English for Devs — ADRs | Why each major technical choice was made | 2 | Parked draft | Tech Lead |
| Doc | Data model, API, AI pipeline, security, testing | 2 | Parked draft | Tech Lead |

**Start any product change in** English for Devs — Feature registry & change process: every feature (F-xx) is mapped to its user stories, screens (S-xx), shared components and copy keys, with checklists to add, change or remove a feature.

**Why each feature is designed this way:** English for Devs — Feature deep-dive & decision options — options, pros and cons, and the recommendation for 26 product decisions.

**Growing beyond software:** Multi-industry expansion: research & recommendations — Industry packs (F-14): profile, content tags and per-pack rules built into the MVP, new industries later.

**Built in, never a setting:** privacy masking is a non-functional requirement (PRD › NFR). It runs in code with business-defined rule sets and has no onboarding step or Settings section. Canvas spec: NFR · Masking rule sets.

**Before building any feature:** read its happy path and edge cases in English for Devs — Scenarios: happy paths & edge cases. Each case has an ID (A1, M6, G2…) used on the canvas Edge cases boards and in tests.

**Learning content:** English for Devs — Content pack v0.1 (seed curriculum) — the seed curriculum the app loads (JSON in `content/`), its schema and the expert review workflow.

## Design handoff readiness

Phase 1 scores 9.0 / 10 against the review below and is ready for engineering handoff once the visual check in the last row is done. The product name is a token, so choosing it later does not block handoff.

| Area | Score | Evidence | Still open |
| --- | --- | --- | --- |
| Product clarity | 9.5 | Vision, persona, North Star and targets in Business & PRD | Baselines measured in week 1 |
| Requirements | 9 | US-01…US-11 with acceptance criteria; NFRs; checked against the original brief | Edge cases for very long messages |
| Information architecture | 9.5 | IA board: 5 sections, 18 screens, 15 features, 6 flows | — |
| Screen coverage | 9 | All MVP flows incl. sign in, onboarding, settings, levels, notebook, teacher review and learner report | Done: 18 screens + 5 email templates |
| States | 8.5 | DS state patterns, state copy table, core-flow states board | Empty/error frames for Journal and Role-play |
| Design system | 9 | Light and dark tokens, type, spacing, components with states | Dark frames per screen not drawn (tokens are) |
| Responsive | 8.5 | Layout rules + 4 phone frames | Phone frames for Phrases and Progress |
| Accessibility | 8.5 | Contrast ≥ 4.5:1, 44 px targets, real controls, labels, focus | Screen-reader walkthrough before build |
| Content and copy | 9 | Voice, glossary, fixtures, tokens, copy-key convention | Copy keys written per screen during build |
| Changeability | 9.5 | Feature registry + change checklists; shared Brand, NavLinks, SubNav, SessionBar; IDs everywhere | — |
| Visual QA | Pending | — | Designer clicks through every screen in Play after the shared-component refactor |

## Conventions

- **IDs:** user stories `US-xx`, acceptance criteria `AC-xx.y`, non-functional requirements `NFR-xx`, decisions `ADR-0xx`. Use them in tickets, designs and PRs.
- **Language:** product and engineering docs in English; UI and lessons in English; explanations of mistakes in the learner's chosen language (default Tiếng Việt).
- **Single source of truth:** a fact lives in one doc; others link to it instead of copying.
- **Status words:** Planned → In progress → In review → Signed off; a parked draft is not binding.
- **Change log:** significant changes get a dated line at the end of the doc that changed.

## Using these docs with Claude Code

1. Export each doc as Markdown into the repo under `docs/` (one file per doc) and keep this README as `docs/README.md`.
2. Add a short `CLAUDE.md` at the repo root that points to `docs/README.md` and states the binding rules: scope from the PRD, features and screens from the Feature registry, copy rules from UX writing, tokens and components from the design canvas, and that Phase 2 drafts are not decisions yet.
3. Work ticket by ticket: give Claude Code the user story ID and its acceptance criteria.

<!-- BEGIN repo-local: not part of the claude.ai source. On re-export, replace only the text above this marker and keep this section. -->

## Repo map (local)

> Repo-only section, not in the claude.ai source. It says where each file lives in this repo and where new docs go; it adds no product facts. Merged from the former `docs/index.md` on Nov 1, 2026.

### Folders

| Folder | Holds | Phase | Source of truth? |
| --- | --- | --- | --- |
| [`README.md`](README.md) | This page. Above the marker: hub (current focus, doc list, handoff readiness, conventions), mirrored. Below: this repo map, local | 1 | Yes (mirror part) |
| [`product/`](product/) | [PRD](product/prd.md), [Feature registry](product/feature-registry.md), [Feature deep-dive](product/feature-deep-dive.md), [Scenarios](product/scenarios.md) | 1 | Yes (mirror) |
| [`ux/`](ux/) | [UX writing & content standards](ux/ux-writing.md) | 1 | Yes (mirror) |
| [`content/`](content/) | [Content pack v0.1](content/content-pack.md) (the JSON lives in `/content`) | 1 | Yes (mirror) |
| [`research/`](research/) | [Multi-industry expansion](research/multi-industry-expansion.md) | 1 | Yes (mirror) |
| [`architecture/`](architecture/) | [Architecture overview](architecture/architecture-overview.md), [System design](architecture/system-design.md) | 2 | Parked draft, not binding |
| [`adr/`](adr/) | [ADR drafts ADR-001…007](adr/adrs.md); one file per new ADR | 2 | Parked draft, not binding |
| [`specs/`](specs/) | Tech specs / RFCs (`SPEC-0xx`) | 2 | Empty |
| [`api/`](api/) | API contract per domain module | 2 | Empty |
| [`testing/`](testing/) | Test plans per feature | 2 | Empty |
| [`runbooks/`](runbooks/) | Runbooks and postmortems | 2 | Empty |
| [`changes/`](changes/) | Feature change requests (`CR-0xx`) | 1–2 | Empty |
| [`_templates/`](_templates/) | Boilerplate for every doc type above | — | — |
| [`_meta/`](_meta/) | [Import notes](_meta/import-notes.md): export losses and open conflicts; [Claude project instructions](_meta/claude-project-instructions.md) (proposed) | — | No |

The visual spec is in `/design` (canvas boards; index: [`../design/README.md`](../design/README.md)), the seed curriculum in `/content`.

### Two kinds of files

- **Mirrors** (`mirror: true` in front matter): 1:1 Markdown exports of claude.ai docs, linked by `source`. Never edit the body here. Change the source, re-export, keep the front matter.
- **Repo docs** (`mirror: false` or no `source`): written in the repo from `_templates/`. Phase 2 docs start here.

### Where a change starts

| Change | Start in | Then |
| --- | --- | --- |
| Add / change / remove a feature | `changes/CR-0xx-*.md` → Feature registry row | PRD → canvas → copy → spec, tests |
| A technical choice | `adr/ADR-0xx-*.md` | Architecture or spec that depends on it |
| Build a feature | `specs/SPEC-0xx-*.md` + `testing/test-plan-F-xx-*.md` | `api/<module>.md` |
| An alert or manual operation | `runbooks/<slug>.md` | — |
| A production problem | `runbooks/postmortems/YYYY-MM-DD-*.md` | Runbook, ADR, Scenarios |

### IDs

Existing (owned by the Phase 1 docs): `F-xx`, `S-xx`, `US-xx`, `AC-xx.y`, `NFR-xx`, `ADR-0xx`, scenario IDs (A1, M6…). New for Phase 2: `SPEC-0xx`, `CR-0xx`. Never renumber or reuse an ID.

### Before Phase 2 starts

1. Resolve the conflicts (C1–C12) in [`_meta/import-notes.md`](_meta/import-notes.md) in the source docs and canvas.
2. Update the parked drafts for the gaps listed in `README.md` › Current focus (F-12, F-13, emails, dark theme, explanation language, shared components; masking model D7).
3. When the Tech Lead accepts an ADR draft, copy it into `adr/ADR-0xx-<slug>.md` with the ADR template, as `adrs.md` prescribes.

<!-- END repo-local -->
