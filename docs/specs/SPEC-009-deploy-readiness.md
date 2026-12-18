---
id: SPEC-009
title: Deploy readiness — tech spec
type: spec
status: In progress
owner: Tech Lead
reviewers: [CY]
related: [NFR-01, NFR-02, NFR-06, NFR-07, ADR-008, ADR-009, ADR-010, ADR-015, SPEC-008, BR-35]
updated: 2026-12-18
---

# SPEC-009 Deploy readiness — tech spec

## Summary

Closes the four gaps the [scaling checklist review](../architecture/reviews/2026-12-18-scaling-checklist-review.md)
found before the first deploy: email that waits on a frozen Lambda (G1), queries without timeouts (G2), no
rate limit outside sign-in (G3) and no measurement (G4). It builds on the SPEC-008 pipeline and image and
on ADR-010 as accepted for P1. No product scope changes.

## Scope

| In scope | Out of scope |
| --- | --- |
| G1: job queue port with an SQS adapter; `POST /events` worker endpoint; idempotent jobs | Terraform for the queue, functions and schedules (cloud deploy spec) |
| G2: statement, lock and connect timeouts; `503` on timeout; web request timeout; pool overflow setting | Async database access (ADR-015 D6) |
| G3: edge rate limit in the SPEC-008 Worker; `429 rate_limited` | A rate-limit service or Redis |
| G4: JSON logs with request fields; failed-mail count in the drain log | Dashboards; X-Ray (only if Insights cannot explain a slow route) |
| Edge cache policy for the static export | Service worker (ADR-015 D5) |
| Settings for reserved concurrency and alarms, listed for the cloud spec | In-process content cache: deferred until the first-deploy baseline shows content reads matter (review item 3) |

## Design

### D1 Jobs (G1, ADR-010)

| Part | Rule |
| --- | --- |
| Port | `JobQueue.enqueue(name, run)`: `name` is the durable identity (`JobName`, P1: `drain-outbox`); `run` is the in-process implementation. Adapters use one or the other |
| Adapters | `ThreadJobQueue` (local: runs `run` in a single worker thread), `InlineJobQueue` (tests), `SqsJobQueue` (Lambda: sends `{"job": name}` to `JOBS_QUEUE_URL`; `boto3` imported lazily so the API cold start does not pay for it) |
| Choice | `JOB_QUEUE=thread` (default) or `sqs`; `sqs` requires `JOBS_QUEUE_URL`; `staging` and `production` refuse `thread` |
| Worker | `POST /events` mounted only when `JOBS_ENDPOINT=true` (worker function). Body is an SQS batch (`Records`) or a scheduler event `{"job": name}`. Jobs: `drain-outbox`, `cleanup`, `purge`, `remind`. Answers `{"batchItemFailures": [...]}` for SQS records that raised; an unknown job is a failure, so it lands in the DLQ |
| Idempotency | Jobs are safe to repeat (ADR-010 P1 table); messages carry names only |

### D2 Timeouts (G2)

| Setting | Default | Where |
| --- | --- | --- |
| `DB_STATEMENT_TIMEOUT_MS` | 5000 (API), 60000 (CLI and worker jobs) | `SET LOCAL` at the start of every transaction through `set_config(..., true)`, so it works behind the transaction pooler |
| `DB_LOCK_TIMEOUT_MS` | 3000 | Same statement |
| `DB_CONNECT_TIMEOUT_S` | 5 | libpq `connect_timeout` |
| `DB_POOL_OVERFLOW` | 4 locally; 0 on Lambda (one request per environment) | `max_overflow` |
| Web request timeout | 15 s | `AbortSignal.timeout` in the API client; a timeout is a `network_error` |

A cancelled statement, a lock timeout or a failed connection answers `503 service_unavailable` with the
standard error body; queries already retry twice on 5xx in the web app (mutations never retry).

### D3 Edge (G3 and cache)

In the SPEC-008 Worker:

| Path | Limit (Workers Rate Limiting binding) | Key |
| --- | --- | --- |
| `/api/auth/*`, `/api/me/deletion*`, `/api/account/reminder-link/*` | 20 a minute | `CF-Connecting-IP` |
| Rest of `/api/*` | 120 a minute | SHA-256 of the session cookie, else the IP |

Over the limit the Worker answers `429` with `Retry-After: 60` and `{"error": {"code": "rate_limited", ...}}`
without calling the API. The Postgres limits on sign-in stay as the inner layer (A4, BR-37).
Cache: `/_next/static/*` gets `Cache-Control: public, max-age=31536000, immutable`; HTML gets `no-cache`.

### D4 Logs and signals (G4)

- One JSON object per log line: `time`, `level`, `logger`, `message`, plus the record's extra fields. The
  request log carries `route`, `method`, `status`, `ms`, `user` as fields, so CloudWatch Logs Insights can
  compute p50, p95 and p99 by route (NFR-01). No learner text, emails or tokens (NFR-05).
- The drain logs `sent` and `failed` (rows that reached `failed` in this run); a metric filter on
  `failed > 0` feeds an alarm.
- Cloud spec settings: API reserved concurrency 10; alarms on API errors, p95 duration > 1 s, throttles,
  DLQ depth, worker errors, schedule failures, failed mail; one SNS email topic; an uptime check on
  `/api/health`; a load baseline (5 virtual users, 2 minutes) recorded in `system-design-build.md`.

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Timeouts bound the worst case; JSON logs give p95/p99; `boto3` is imported only when a job is sent |
| NFR-02 AI time | Unchanged; the `ai-jobs` queue arrives with P2 |
| NFR-05 privacy | Messages carry job names only; log fields never hold learner text |
| NFR-06 cost | SQS, Scheduler, Lambda and 10 alarms are inside the always-free tiers; Workers rate limiting has no charge on Free |

## Tests

| Case | Test |
| --- | --- |
| A statement over the timeout is cancelled and the API answers `503 service_unavailable` | `tests/core/test_db_timeouts.py` |
| `SqsJobQueue` sends `{"job": "drain-outbox"}` and nothing else | `tests/core/test_jobs.py` |
| `/events` is absent unless `JOBS_ENDPOINT=true`; an SQS batch runs the job; an unknown job is a batch item failure; a scheduler event runs `remind` | `tests/core/test_events.py` |
| Settings refuse `JOB_QUEUE=thread` in staging and production, and `sqs` without a URL | `tests/core/test_config.py` |
| Log lines are JSON with the request fields | `tests/core/test_logs.py` |
| Web client aborts after the timeout | `apps/web` Vitest |
| Worker returns `429` over the limit and immutable cache headers on static files | `infra/edge` Vitest |

## Change log

| Date | Change |
| --- | --- |
| 2026-12-18 | Written from the scaling checklist review; CY approved the plan |
