---
title: Architecture
type: meta
status: Active
updated: 2026-11-28
---

# Architecture

Current, kept up to date with every merged spec:

| Doc | Answers |
| --- | --- |
| [High-level architecture](high-level-architecture.md) | The parts and how they talk; built vs planned |
| [System design (as built)](system-design-build.md) | Request path, API and web conventions, jobs, reliability, verification |
| [Tech stack](tech-stack.md) | Every technology choice and the ADR behind it |
| [Database design](database-design.md) | Conventions, entities, retention, trade-offs |
| [Business rules](business-rules.md) | Each product rule, its value, and the code and test that enforce it |

Phase 2 drafts, parked and not binding: [Architecture overview](architecture-overview.md) and [System design](system-design.md), mirrored from claude.ai. Known gaps are listed in [`../README.md`](../README.md) › Current focus. New architecture docs use [`../_templates/architecture.md`](../_templates/architecture.md).

Reviews: [2026-11-01 Phase 2 drafts review](reviews/2026-11-01-phase2-drafts-review.md) (Solution Architect + DevOps lenses; 4 Critical, 9 High; ADR-008…012 proposed: Cloudflare edge + AWS Lambda backend, all free tiers). Tooling: [2026-11-01 sis-team fit review](reviews/2026-11-01-sis-team-fit-review.md) (adopt the process as an `efd-team` plugin; 12 gaps). Structure: [2026-12-18 folder structure review](reviews/2026-12-18-folder-structure-review.md) (modular monolith; 3 High, 5 Medium, 4 Low; no big restructure). Scale: [2026-12-18 scaling checklist review](reviews/2026-12-18-scaling-checklist-review.md) (9 items; 4 gaps before first deploy; no Redis, replicas or sharding needed).
