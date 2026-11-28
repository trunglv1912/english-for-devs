---
title: F-xx <Feature> — test plan
type: test-plan
status: Planned             # Planned | In progress | In review | Signed off
owner: <name>
feature: F-xx
related: [US-xx, S-xx, SPEC-0xx, NFR-xx]
updated: YYYY-MM-DD
---

# F-xx <Feature> — test plan

> Every acceptance criterion and every P0 edge case from Scenarios gets at least one test. Layers follow the testing strategy in the system design.

## Scope

- **Stories:** US-xx (AC-xx.1 … AC-xx.n)
- **Scenarios:** <section in Scenarios>: happy path + edge cases <IDs>
- **Screens:** S-xx at 1280 px and 390 px
- **Out of scope:** <and why>

## Traceability

| ID | Type | Priority | Test layer | Test name / file | Status |
| --- | --- | --- | --- | --- | --- |
| AC-xx.1 | Acceptance | — | Integration | `tests/integration/<file>` | Planned |
| <A1> | Edge case | P0 | E2E | `tests/e2e/<file>` | Planned |
| <A2> | Edge case | P1 | Unit | | Planned |
| <A3> | Edge case | P2 | — (logged, not tested) | | — |

## Layers

| Layer | What is covered here | Tool |
| --- | --- | --- |
| Unit | | Vitest |
| Integration | API + DB, status transitions | |
| Prompt evals | Labelled cases, false positives on correct text | eval script in CI |
| End-to-end | Happy path at 1280 px and 390 px | Playwright |
| Accessibility | Axe clean, keyboard-only pass, focus, labels (NFR-04) | axe-core, manual |
| Security / privacy | Masking leak tests, token scope and expiry (NFR-05, NFR-08) | |

## Test data

- Fixtures only from `docs/ux/ux-writing.md` › Sample dataset; no real people, companies or URLs
- Content from the seed pack (`content/`); only `approved` items in production tests

## States checklist

- [ ] Default
- [ ] Empty
- [ ] Loading (AI: progress shown, survives closing the tab — NFR-02)
- [ ] Error (non-AI fallback offered; learner text never lost)
- [ ] Success

## Exit criteria

- [ ] All AC and P0 edge cases pass
- [ ] No open SEV1/SEV2 bugs
- [ ] Accessibility check clean
- [ ] Docs or ADR updated if a decision changed

## Change log

| Date | Change |
| --- | --- |
| YYYY-MM-DD | Draft |
