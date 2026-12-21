---
title: Architecture
type: meta
status: Active
updated: 2026-12-21
---

# Architecture

Kept true in the same PR as the code that changes the behaviour.

| Doc | Answers |
| --- | --- |
| [High-level architecture](high-level-architecture.md) | The parts and how they talk; built vs planned |
| [System design (as built)](system-design-build.md) | Request path, API and web conventions, jobs, reliability, verification |
| [Tech stack](tech-stack.md) | Every technology choice and the ADR behind it |
| [Database design](database-design.md) | Conventions, entities, retention, trade-offs |
| [Business rules](business-rules.md) | Each product rule, its value, and the code and test that enforce it |

## Reviews

| Date | Review | Outcome |
| --- | --- | --- |
| 2026-11-01 | [Phase 2 drafts](reviews/2026-11-01-phase2-drafts-review.md) | Cloudflare edge + AWS Lambda on free tiers; ADR-008 to ADR-012 |
| 2026-11-01 | [sis-team fit](reviews/2026-11-01-sis-team-fit-review.md) | Process adopted as the efd-team agents |
| 2026-11-28 | [Agent team and P0 plan](reviews/2026-11-28-agent-team-review-and-p0-plan.md) | P0 build plan |
| 2026-12-18 | [Folder structure](reviews/2026-12-18-folder-structure-review.md) | Modular monolith kept; targeted fixes |
| 2026-12-18 | [Scaling checklist](reviews/2026-12-18-scaling-checklist-review.md) | Four gaps fixed before first deploy (SPEC-009) |

Done plans: [P1 slicing plan](p1-self-study-plan.md). Parked Phase 2 drafts, reference only:
[Architecture overview](architecture-overview.md), [System design](system-design.md) (mirrors). New
architecture docs start from [`../_templates/architecture.md`](../_templates/architecture.md).
