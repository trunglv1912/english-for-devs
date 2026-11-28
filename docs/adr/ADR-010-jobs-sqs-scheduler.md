---
id: ADR-010
title: Background jobs on SQS, a worker Lambda and EventBridge Scheduler
type: adr
status: Proposed
date: 2026-11-01
deciders: [Tech Lead]
supersedes: ADR-003 (draft, when this is accepted)
related: [NFR-02, NFR-06, X2, X3, X4, X5, AC-01.7, T7, AC-10.13, AC-14.2, ADR-008]
updated: 2026-11-02
---

# ADR-010 Background jobs on SQS, a worker Lambda and EventBridge Scheduler

> Follows review findings SA-1 (cron once a day on Vercel Hobby), SA-5 (double runs) and SA-6 (budget race).

## Context

- AI feedback takes 5–20 s and must survive a closed tab (NFR-02, X2), retry on provider errors and on off-format output (X3, X5), and never be charged to the budget when it fails (X3).
- Time-based work: reminder at the learner's time (AC-01.7, T7), link expiry, outbox retries, weekly report (AC-14.2), day-30 deletion and the day-23 reminder (AC-10.13).
- Always-free: SQS 1M requests a month; EventBridge Scheduler 14M invocations a month; Lambda 1M requests.

## Options

| Option | Pros | Cons | Cost / effort |
| --- | --- | --- | --- |
| (a) SQS standard queue → worker Lambda (event source mapping), EventBridge Scheduler for periodic sweeps | Managed retries, redrive to a DLQ, 4-day default retention; all free | At-least-once delivery, so handlers must be idempotent | Free |
| (b) Step Functions per job | Visual retries and waits | State transitions billed beyond the free tier; more setup | Free at first |
| (c) Cloudflare Queues + Cron (previous version) | One vendor with the edge | Worker 10 ms CPU limit | Free |

## Decision

(a). Handlers are Python functions in the FastAPI package (`app/jobs/`), so the same code runs in the worker Lambda and locally (an in-process queue and a `make sweep` command stand in for SQS and the Scheduler; review §5.2). The `ai_feedback` row is the source of truth for status (`pending → running → done | failed`); the client polls it. The API inserts the row and sends `{feedbackId}` to `ai-jobs`. The worker claims the row with a conditional update (`status = 'pending'` → `running`, `locked_until`), calls Claude, validates, stores and returns success. Queue settings: batch size 1, visibility timeout 6× the worker timeout, `maxReceiveCount` 4 then a DLQ, partial batch responses on. Provider 429/5xx retry up to 3 with backoff, schema failure once (X5), then `failed`. Budget: reserve an estimate when the row is created, settle actual cost on `done`, release on `failed`. An `email-outbox` queue works the same way for SES sends (ADR-011).

Schedules (EventBridge Scheduler, time zone `Asia/Ho_Chi_Minh`): every 5 minutes, re-queue stale `pending` or expired `running` rows, send due reminders, expire links; daily at 03:00, Sunday weekly reports, deletion reminders, day-30 deletions, database keep-alive (ADR-009). Optional warm-up ping for the API Lambda during the session window (ADR-008).

## Consequences

- **Good:** jobs survive closed tabs and deploys; reminders accurate to 5 minutes; DLQ shows failed jobs; no paid plan.
- **Bad:** at-least-once delivery needs idempotent handlers (the conditional claim covers AI jobs; email sends use an outbox id as the SES idempotency key in our table); messages carry IDs only, never learner text.
- **Follow-ups:** CloudWatch alarms (always-free 10 alarms): DLQ depth > 0, worker errors, schedule failures, to an SNS email topic (review DO-7); Terraform module for queue + DLQ + mapping.

## Revisit when

Jobs need fan-out or long waits between steps (then Step Functions), or volume passes the free tiers.

## Sources

- EventBridge pricing (Scheduler 14M free a month): https://aws.amazon.com/eventbridge/pricing/
- SQS and Lambda always-free: https://aws.amazon.com/free/serverless
- Vercel cron limits (why not ADR-003 as drafted): https://vercel.com/docs/cron-jobs/usage-and-pricing

## Change log

| Date | Change |
| --- | --- |
| 2026-11-01 | Proposed: Cloudflare Queues + Cron Triggers |
| 2026-11-01 | Revised before acceptance (CY: use Lambda): SQS + worker Lambda + EventBridge Scheduler |
| 2026-11-02 | Revised before acceptance (FastAPI): handlers in Python, shared with the API package |
