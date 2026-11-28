---
id: CR-0xx
title: <Add | Change | Remove> F-xx <feature>
type: change-request
kind: change                # add | change | remove
status: Proposed            # Proposed | Approved | Rejected | Done
requested_by: <name>
feature: F-xx               # next free F-xx for "add"
related: [US-xx, AC-xx.y, S-xx, NFR-xx]
updated: YYYY-MM-DD
---

# CR-0xx <Add | Change | Remove> F-xx <feature>

> Follows `docs/product/feature-registry.md` › How to add / change / remove a feature. Order is fixed: **registry row → PRD → design canvas → copy**, then engineering. This CR tracks the work; the facts still live in those docs.

## Why

<Problem, evidence (research log, learner feedback, metric), and the outcome expected.>

## What changes

| Layer | Before | After |
| --- | --- | --- |
| Registry row F-xx | | |
| User stories / AC | | |
| Screens S-xx | | |
| Shared components | | |
| Copy keys | | |
| Scenarios / edge cases | | |

## Product and design checklist

### Add

- [ ] PO adds a registry row with the next ID, priority and status *Proposed*
- [ ] BA writes the user story and acceptance criteria in the PRD (next US-xx)
- [ ] Designer decides where it lives in the IA: new tab (SubNav), new section (NavLinks) or inside an existing screen
- [ ] Designer adds artboards titled `S-xx · Name`, built only from DS tokens and components; designs all five states
- [ ] Designer tags the screen on the IA board with the feature ID
- [ ] Content lead writes copy with keys and checks sample data against the fixtures table
- [ ] PO reviews against acceptance criteria; status → *Designed*; changelog line added

### Change

- [ ] Note the change and reason in the registry row and the changelog
- [ ] Update affected acceptance criteria in the PRD (edit in place; keep the ID)
- [ ] Change the screens; if a shared component changes, check every screen listed in its row
- [ ] Re-check copy keys, states and accessibility (contrast, focus, labels)

### Remove

- [ ] Set the registry row to *Removed (date)* with a one-line reason; never delete the row or reuse its ID
- [ ] Mark its user stories *Removed* in the PRD
- [ ] Remove its tab or menu item in SubNav / NavLinks, then delete its artboards
- [ ] Remove its feature tags from the IA board and fix any flow that pointed to it
- [ ] Retire its copy keys; add a changelog line

> Keep only the block that matches `kind` and delete the other two.

## Engineering impact (Phase 2)

| Area | Impact | Doc to update |
| --- | --- | --- |
| Tech spec | | SPEC-0xx |
| Architecture / ADR | | ADR-0xx (new ADR if a decision changes) |
| Data model / migration | | |
| API | | `docs/api/<module>.md` |
| AI prompts / evals | | |
| Privacy masking (NFR-05) | | |
| Tests | | `docs/testing/test-plan-F-xx-*.md` |
| Content pack | | `content/` |

## Decision

- **Decided by:** <PO> on <date>
- **Outcome:** <Approved / Rejected> — <reason>

## Change log

| Date | Change |
| --- | --- |
| YYYY-MM-DD | Proposed |
