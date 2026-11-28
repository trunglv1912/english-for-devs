---
name: efd-plan
description: Settle the design of one ticket (US-xx, F-xx) or roadmap phase (P0…P4) before code is written. Spawns the solution-architect, saves its SPEC or ADR, stops for the owner's approval. Use as /efd-plan <ticket or phase>.
argument-hint: <US-xx | F-xx | P0…P4>
disable-model-invocation: true
---

Target: `$ARGUMENTS` (ask if empty).

1. Read the Feature registry row, PRD story and AC, Scenarios section and boards for the target. If an open
   conflict in `docs/_meta/import-notes.md` blocks the design, ask the owner now.
2. Spawn `solution-architect` with the target, its IDs and the accepted ADRs.
3. Save `docs/specs/SPEC-0xx-<slug>.md` (status `In review`); a lasting decision goes to
   `docs/adr/ADR-0xx-<slug>.md` (`Proposed`) with a row in `docs/adr/README.md`. Never edit a mirror.
4. Show the owner: decisions with trade-offs, open questions, what they do by hand. Ask for approval.
5. Stop. Do not build here.
