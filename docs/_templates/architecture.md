---
title: <System or subsystem> — architecture
type: architecture
status: Planned             # Planned | In progress | In review | Signed off | Done
owner: <Tech Lead>
related: [ADR-0xx, NFR-xx]
updated: YYYY-MM-DD
---

# <System or subsystem> — architecture

> Sections mirror `docs/architecture/architecture-overview.md`. Describe parts and how they talk; reasons go in ADRs, tables and endpoints in the system design or specs.

<One paragraph: the shape of the system in plain words.>

## System context

> Who and what talks to the system. Keep a diagram as text (table or Mermaid) so it survives Markdown export.

| Actor / external system | Talks to | How | Data |
| --- | --- | --- | --- |
| Learner (browser) | | HTTPS | |
| Teacher (link-scoped) | | | |
| <AI / email / storage service> | | | |

```mermaid
flowchart LR
  learner[Learner] --> app[App]
  app --> db[(Database)]
```

## Containers

| Container | Tech | Responsibility | Deploy |
| --- | --- | --- | --- |
| | | | |

## Domain modules

| Module | Owns (tables) | Exposes | Depends on |
| --- | --- | --- | --- |
| | | | |

## Key flows

> One numbered list per flow that crosses modules or services. Name the failure path too.

1. <step>

## Quality attributes

| Attribute | Target (NFR) | How the architecture meets it |
| --- | --- | --- |
| Performance | NFR-01, NFR-02 | |
| Privacy | NFR-05 | |
| Cost | NFR-06 | |
| Availability | NFR-07 | |
| Security | NFR-08 | |

## Evolution path

> What changes at the next scale step, and which ADR covers it.

## Decisions

| ADR | Decision | Status |
| --- | --- | --- |
| ADR-0xx | | |

## Change log

| Date | Change |
| --- | --- |
| YYYY-MM-DD | Draft |
