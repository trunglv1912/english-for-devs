---
title: "English for Devs — Architecture Decision Records"
type: adr
phase: 2
status: Parked draft
owner: Tech Lead
source: https://claude.ai/artifact/GBt3ro6Pp69vmYvWj4DC4c
source_date: 2026-10-31
exported: 2026-11-01
mirror: true   # 1:1 copy of the claude.ai source; edit there and re-export
---

# English for Devs — Architecture Decision Records

Oct 31, 2026 · @CY

Seven decisions shape the MVP; all are *Proposed* until the Tech Lead signs off. In the repo each ADR lives at `docs/adr/ADR-0xx-<slug>.md`; a change is a new ADR that supersedes the old one, never an edit.

| ID | Decision | Status | Supersedes |
| --- | --- | --- | --- |
| ADR-001 | Modular monolith on Next.js | Proposed | — |
| ADR-002 | Supabase Postgres + Drizzle | Proposed | — |
| ADR-003 | Asynchronous AI grading with a job table | Proposed | — |
| ADR-004 | Teacher access via scoped share token | Proposed | — |
| ADR-005 | FSRS for spaced repetition | Proposed | — |
| ADR-006 | Mask PII before every AI call; store masked text only | Proposed | — |
| ADR-007 | Teaching content and prompts as versioned files in Git | Proposed | — |

## Template

Copy for every new decision: **Title** · **Status** (Proposed / Accepted / Superseded by ADR-0xx) · **Date** · **Deciders** · **Context** (forces, constraints) · **Options** (at least two, with trade-offs) · **Decision** · **Consequences** (good, bad, follow-ups) · **Revisit when** (the trigger that reopens it).

## ADR-001 Modular monolith on Next.js

- **Context:** solo developer, under 50 users, deploy by `git push`, minimal ops.
- **Options:** (a) Next.js full-stack monolith; (b) SPA + separate API; (c) serverless microservices on AWS.
- **Decision:** (a), with domain modules that talk only through service functions.
- **Consequences:** one deploy and shared types; coupling to Vercel. `feedback` and `sharing` have clean edges so they can move to Lambda + SQS later.
- **Revisit when:** a module needs independent scaling or a separate team owns it.

## ADR-002 Supabase Postgres + Drizzle

- **Context:** relational data (threads, inbox, SRS due queries), JSONB for AI output, near-zero cost.
- **Options:** Supabase Postgres; Neon; Turso/SQLite; DynamoDB.
- **Decision:** Supabase Postgres for database and auth, accessed through Drizzle so the app is not locked into the Supabase SDK.
- **Consequences:** the free tier pauses after inactivity and lacks automated backups, so a keep-alive cron and a nightly encrypted dump are required.
- **Revisit when:** DB > 500 MB, uptime needs grow, or cost matters more than JSONB (then Turso).

## ADR-003 Asynchronous AI grading with a job table

- **Context:** generation takes 5–20 s; serverless timeouts and provider overload errors happen.
- **Options:** (a) synchronous call in the request; (b) job table + `waitUntil` + client polling; (c) external queue (SQS, QStash).
- **Decision:** (b).
- **Consequences:** survives closed tabs, retries via cron, no extra infrastructure; adds polling code.
- **Revisit when:** jobs exceed a few hundred a day or need fan-out → (c).

## ADR-004 Teacher access via scoped share token

- **Context:** the teacher reviews occasionally and will not create an account.
- **Options:** (a) secret expiring link; (b) magic-link teacher account; (c) share through Google Docs.
- **Decision:** (a): 256-bit random token, only its SHA-256 hash stored, scoped to one submission's snapshots, expiring (3/7/14 days), revocable, read-only after submit.
- **Consequences:** no account lifecycle; anyone holding the link can read it, mitigated by short expiry, revoke, `no-referrer` and optional email OTP.
- **Revisit when:** a teacher needs history across submissions → (b).

## ADR-005 FSRS for spaced repetition

- **Context:** phrase review must stay short on busy days and handle long breaks.
- **Options:** SM-2; FSRS.
- **Decision:** FSRS via `ts-fsrs`, default parameters, desired retention 0.9, full review log kept.
- **Consequences:** fewer reviews for the same retention ([Anki docs](https://docs.ankiweb.net/faqs/what-spaced-repetition-algorithm.md)); harder to reason about than SM-2.
- **Revisit when:** \~1,000 reviews logged → fit personal parameters.

## ADR-006 Mask PII before every AI call

- **Context:** the learner pastes real work messages; client names, URLs and secrets must not leave the app.
- **Options:** (a) trust the learner; (b) server-side masking with preview; (c) client-side masking only.
- **Decision:** (b): deterministic masking of emails, URLs, phone numbers, token-like strings and names from a private list runs server-side and is shown as a preview the learner confirms; only masked text is stored by default.
- **Consequences:** some false positives and negatives, so the learner can adjust masks; masking rules need unit tests with realistic samples.
- **Revisit when:** a company policy requires on-device processing → add (c) in front of (b).

## ADR-007 Content and prompts as versioned files

- **Context:** lessons, rubrics and prompts change often and must be reviewable.
- **Options:** (a) headless CMS; (b) database admin UI; (c) MDX/JSON files in Git, seeded on deploy.
- **Decision:** (c), with `prompt_version` stored on every AI result.
- **Consequences:** changes go through PRs and prompt evals; no admin UI to build.
- **Revisit when:** non-engineers author content weekly → (a).
