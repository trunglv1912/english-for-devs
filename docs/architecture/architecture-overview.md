---
title: "English for Devs — Architecture overview"
type: architecture
phase: 2
status: Parked draft
owner: Tech Lead
source: https://claude.ai/artifact/3w4Eq4WgsjPEU5JPZr6JbT
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — Architecture overview

Oct 31, 2026 · @CY

The system is a modular monolith: one Next.js app on Vercel, one Supabase Postgres database, and managed services for AI (Anthropic), email (Resend) and backups. AI grading runs as background jobs inside the same app, so a closed tab never loses a review. Decisions behind this shape are in the ADRs doc; tables and endpoints are in the System design doc.

> **Export note:** this diagram is an embedded widget in the source doc and was dropped by the Markdown export. Its text is kept below as a table, unchanged. Source: https://claude.ai/artifact/3w4Eq4WgsjPEU5JPZr6JbT

**System context · 2 clients, 9 modules, 4 managed services** — One Next.js app holds every module; data, AI, email and backups are managed

| Layer | Box | Detail |
| --- | --- | --- |
| Client | Learner browser | Today, Write, Learn, Progress · magic-link sign-in |
| Client | Teacher browser, no account | Opens a scoped, expiring review link |
| App: Next.js app on Vercel · modular monolith | session | Builds tonight’s plan |
| App | writing | Messages, journal, role-play |
| App | masking | Masks PII before any AI call |
| App | **feedback** (highlighted) | AI jobs, rewrites, hash cache |
| App | learn | Tense units, exercises, unlock |
| App | phrases | Phrase bank, FSRS review |
| App | progress | Mistake log, trends |
| App | sharing | Teacher links, comments |
| App | notify | In-app and email notices |
| App | Job runner | Job runner (waitUntil + cron every 5 min): AI jobs, email outbox, link expiry, keep-alive |
| Managed service | Supabase Postgres | Data, auth, RLS |
| Managed service | Anthropic API | Key on server only |
| Managed service | Resend | Review-link emails |
| Managed service | Backups | Nightly dump to S3/R2 |

Arrows: both clients → the app; the app → each of the 4 managed services.

Every AI call goes through `masking` first and runs as a `feedback` job; the teacher only ever reaches `sharing` through a scoped link.

## Containers

| Container | Technology | Responsibility |
| --- | --- | --- |
| Web app | Next.js (App Router, TypeScript), React Server Components | Learner UI, teacher review page, route handlers `/api/*` |
| Job runner | Same app: `waitUntil` + cron sweep every 5 min | AI grading jobs, email outbox, link expiry |
| Database | Supabase Postgres + Drizzle ORM, RLS on | All app data; JSONB for AI results |
| Auth | Supabase Auth (magic link), email allowlist | Learner sign-in; the teacher uses scoped review links instead |
| AI provider | Anthropic Claude API (server-side key) | Feedback, rewrite re-checks, role-play, content drafting |
| Email | Resend | Review-link emails, "review ready" notices |
| Backups | GitHub Actions + S3/R2 | Nightly encrypted `pg_dump`, 30 copies |
| Content | Git repo (`content/`, `prompts/`) | Versioned lessons, phrases, rubrics, prompts; seeded on deploy |

## Domain modules

Modules call each other only through service functions; each owns its tables. Folder layout: `src/modules/<name>/{service.ts, repo.ts, schema.ts, routes/}`.

| Module | Owns | Key operations |
| --- | --- | --- |
| `session` | sessions, daily plan | Build tonight's plan, record completion |
| `writing` | messages, journal entries, role-play transcripts | Save masked text, request feedback |
| `masking` | private name list | Detect and mask PII before any AI call |
| `feedback` | ai\_feedback, issues, rewrites | Run grading jobs, re-check rewrites, cache by content hash |
| `learn` | tense units, exercises, attempts | Unit progress, unlock rule |
| `phrases` | phrases, srs\_cards, srs\_reviews | FSRS scheduling, add from corrections |
| `progress` | mistake log, weekly check | Aggregate trends, North Star |
| `sharing` | submissions, review\_links, comments, rubric\_scores | Teacher links, review, acknowledge |
| `notify` | notifications, email\_outbox | In-app and email notices |

## Key flows

1. **Review a message.** Learner pastes text → `masking` masks it → preview → `feedback` creates a pending job (or returns a cached result) → runner calls Claude with a JSON schema → validated result stored → client polls and renders → each rewrite is re-checked → fixed issues go to `progress` (mistake log) and `phrases`.
2. **Teacher review.** Learner selects items → `sharing` snapshots them and mints a token (hash stored) → `notify` emails the link → teacher opens `/r/{token}` and gets a short-lived cookie → reviews and submits → learner notified → acknowledged comments feed `learn` and `phrases`.
3. **Evening session.** `session` reads due phrases, the current unit step and today's message count, then returns an ordered plan sized to 10 or 20 minutes.

## Quality attributes

| Attribute | How the architecture meets it |
| --- | --- |
| Privacy | Masking module sits in front of every AI call; teacher scope limited to snapshots |
| Resilience | AI work is a persisted job with retries; UI polls, never blocks on the model |
| Cost | Content-hash cache, model chosen per task, monthly budget guard |
| Evolvability | Module boundaries match future services: `feedback` and `sharing` can move to Lambda + SQS + SES |
| Operability | One deploy, preview per PR, Sentry with text scrubbing, nightly backup |

## Evolution path

- ≥ 10 users: per-user budgets, prompt caching for bursts, Batch API for re-grades.
- High job volume: move the job table to a real queue (SQS or QStash).
- DB > 500 MB or stricter uptime: Supabase Pro.
- Learning goal (AWS): port `sharing` and the AI worker to Lambda, SQS and SES with Terraform, reusing the existing GitHub Actions OIDC pipeline.
