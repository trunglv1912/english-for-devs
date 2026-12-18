---
title: High-level architecture
type: architecture
status: In progress
owner: Tech Lead
related: [ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-015, NFR-01, NFR-05, NFR-06]
updated: 2026-11-29
---

# High-level architecture

A static web app (PWA, phone-first) talks to one FastAPI service on the same origin; the service owns all
rules and data in one Postgres database. Reasons are in the ADRs; this page only shows the parts.
Built = exists in the repo today (P0). Planned = decided or drafted, not built.

## System context

```mermaid
flowchart LR
  learner([Learner · phone or laptop]) -->|HTTPS| edge
  teacher([Teacher · link only, P3]) -->|HTTPS| edge
  subgraph cloudflare [Cloudflare · free]
    edge[Static assets + proxy Worker]
  end
  subgraph aws [AWS ap-southeast-1 · free tier]
    api[FastAPI on Lambda]
    worker[Worker Lambda · SQS, P2]
    ses[SES email]
  end
  edge -->|/api, /r| api
  api --> db[(Supabase Postgres)]
  api --> ses
  api -.-> worker
  worker --> db
  worker -->|masked text only| ai[AI model API · P2]
```

Locally the API serves the static export itself and Mailpit stands in for SES (ADR-015 D2), so the whole
system runs on one machine with no cloud account.

## Containers

| Container | Tech | Responsibility | State |
| --- | --- | --- | --- |
| Web | Next.js static export, TypeScript | Screens S01…S18, PWA shell; no business rules | Built: S12, S13, S14, S01 (Today with tonight's pattern, two-step session, Session done), S06 review card, S05 (Learn › Tenses, guided practice) |
| Edge | Cloudflare assets + Worker | Serve the export, proxy `/api`, security headers, outer rate limit | Planned (deploy) |
| API | FastAPI, Python 3.13 | Auth, accounts, content, all rules; the only writer to the database | Built: auth, account, content, meta, emails, study, phrases, tenses, practice |
| Database | Postgres 17 | All data; RLS deny-all backstop | Built locally |
| Jobs | Outbox + CLI locally; SQS + worker Lambda (`POST /events`) + EventBridge Scheduler in the cloud | Email, reminders, clean-up, purge; AI checks from P2 | Built: outbox, CLI, SQS adapter, `/events` |
| Email | Mailpit locally; SES later | Sign-in links and notices | Built locally |
| AI | Model API behind the masking step | Feedback on learner writing | Planned (P2) |

## Domain modules (API)

Modules live in `apps/api/app/modules/<name>/` and reach each other only through `service.py` (functions)
and `schemas.py` (DTOs); every other file is private (checked by import-linter, and `tests/test_boundaries.py`
fails when a module has no contract or a new file is left out of it). Modules depend only downward:
`study` → `tenses` → `practice` | `phrases` → `auth` | `content` → `account` → `emails` → `meta`
(import-linter `layers`). Routers may use the auth principal; the data export, which reads every module,
lives in the composition root (`app/export.py`).

| Module | Owns | State |
| --- | --- | --- |
| `auth` | `login_tokens`, `sessions`, `auth_attempts`, `allowlist` | Built |
| `account` | `users`, `user_settings`, `teachers` | Built |
| `emails` | `email_outbox`, templates | Built |
| `content` | `content_*` | Built (load + read) |
| `meta` | Option lists (code, no table) | Built |
| `study` | `study_sessions`, Today plan, session steps | Built (SPEC-003, SPEC-004) |
| `phrases` | `srs_cards`, `srs_reviews`, FSRS warm-up | Built (SPEC-003) |
| `tenses` | `unit_progress`, tense path, unit steps, unlock, tonight's tense step | Built (SPEC-004) |
| `practice` | `practice_runs`, `practice_attempts`, grading without AI | Built (SPEC-004) |
| `levels`, `notebook` | Study loop | Planned (P1) |
| `review`, `masking`, `ai`, `journal`, `progress` | AI writing loop | Planned (P2) |
| `teacher`, `report` | Teacher loop | Planned (P3) |

## Cross-cutting

| Concern | How |
| --- | --- |
| Shared kernel | `app/core/studyday.py`: the study day starts at 04:00 local time; used by `study` and `phrases`, so it sits in `core` |
| Identity | Email link + confirm page, server-side sessions in an HttpOnly cookie (ADR-012) |
| Authorization | In the app: every query on user data filters by `user_id` (ADR-009) |
| CSRF | SameSite=Lax + Fetch Metadata / Origin check (ADR-015 D3) |
| Privacy | Masking before any AI call, fail closed (NFR-05); no learner text, emails or tokens in logs |
| Third-party services | Behind ports (`typing.Protocol`) with one adapter per provider, wired by dependency injection; swapping SES, SQS or the AI model is a new adapter, not a rewrite |
| Migrations | Alembic, rules in [the migration standard](../runbooks/database-migrations.md) |
| Contract | `openapi.json` committed; TypeScript types generated; CI fails on drift |
| Cost | Free tiers only; ≤ USD 5 a month including AI (NFR-06) |
