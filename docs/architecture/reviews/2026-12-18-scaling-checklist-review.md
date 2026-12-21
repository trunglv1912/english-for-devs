---
title: "System design vs the 9-point scaling checklist"
type: review
status: Signed off
owner: Tech Lead
reviewed: [docs/architecture/high-level-architecture.md, docs/architecture/system-design-build.md, docs/architecture/database-design.md, docs/architecture/tech-stack.md, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-015, ADR-016, apps/api/app (main at 63739be), apps/web/src/platform]
related: [NFR-01, NFR-02, NFR-05, NFR-06, NFR-07, ADR-008, ADR-009, ADR-010, ADR-011, ADR-015]
updated: 2026-12-18
---

# System design vs the 9-point scaling checklist

**Verdict:** the design is sized right for its load (one learner now, a few hundred at most; reads dominate;
free tiers only). Most "scale to a million" tools (Redis, replicas, sharding, a microservice mesh) are not
needed and would cost money or complexity for nothing. The design already does the hard parts that do not
depend on scale: a stateless API, server-side sessions in Postgres, indexed per-user queries, an outbox,
idempotent writes by client id, and row locks for concurrency.

There are **4 gaps to close before the first deploy**, all small:

| # | Gap | Item | Severity |
| --- | --- | --- | --- |
| G1 | The outbox drain runs in an in-process thread after the response; on Lambda the environment freezes after the response, so sign-in mail can wait until the next request or the next scheduled drain | 6 | High |
| G2 | No database `statement_timeout`, `connect_timeout` or lock timeout; a stuck query holds the only connection of a Lambda until the Lambda timeout | 9 | High |
| G3 | No rate limit outside sign-in (A4) and reminder links (BR-37); the edge limit in ADR-008 is planned but not specified | 8 | Medium |
| G4 | No metrics, alarms or traces: one log line per request, nothing aggregates it; no P95/P99 for NFR-01 | 9 | Medium |

> How this was checked: read the current architecture docs, the ADRs and the API code on `main` (`63739be`);
> checked Cloudflare and Lambda Web Adapter behaviour on vendor docs on 2026-12-18 (Sources). Nothing was
> changed in code.

## Stage and budget assumptions

| Fact | Value | Source |
| --- | --- | --- |
| Users | One learner now; "a few hundred at most" | `system-design-build.md` › Requirements |
| Latency target | Non-AI pages p95 < 300 ms; AI feedback p95 < 20 s | NFR-01, NFR-02 |
| Cost | ≤ USD 5 a month including AI; free tiers only | NFR-06, CY 2026-11-01 |
| Platform | Cloudflare static + proxy Worker → FastAPI on Lambda arm64 `ap-southeast-1` → Supabase Postgres Free via transaction pooler | ADR-008, ADR-009 |

Each recommendation below is tagged **Now** (before first deploy), **Later** (with a named trigger) or **No**
(not for this product).

## 1. Client, server, database; latency and throughput

**Current state.** Browser (static Next.js export) → same-origin `/api` → one FastAPI service → one Postgres.
Every route is sync with a short transaction (ADR-015 D6). The request log writes method, route template,
status and duration in ms (`app/core/middleware.py`). NFR-01 sets a latency target; there is no throughput
target, which is fine at this load.

**Gaps.**
- Latency is logged but never aggregated, so p95 against NFR-01 is unknown (see item 9).
- Lambda cold start is the main latency risk and is still "measure at first deploy" (ADR-008).
- Region path: learner (Vietnam) → Cloudflare edge → Lambda Singapore → Supabase Singapore. Good: API and DB
  share a region, so the several DB round trips per request stay cheap.

**Recommendation.**
- **Now:** at first deploy, run a short load check (for example `k6` or `oha`, 5 virtual users, 2 minutes)
  on `GET /api/study/today` and one write; record cold and warm p50/p95/p99 in `system-design-build.md` ›
  Reliability. That gives the baseline the other items need.
- **Later:** set a throughput target only when real traffic exists.

## 2. Load balancer and stateless servers

**Current state.**
- Stateless: yes. Sessions are rows in `sessions` (hashed token, HttpOnly cookie, ADR-012); no in-memory
  user state; rate-limit counters live in Postgres. Any Lambda environment can serve any request.
- Load balancing: Lambda itself scales out per request (one request per environment), so there is no load
  balancer to run. Cloudflare in front gives the edge layer; Lambda health is managed by AWS.
- Two pieces of in-process state exist: the `ThreadJobQueue` (see G1) and `logging.basicConfig`. Only the
  first matters.

**Gaps.**
- No cap on concurrent Lambda environments. Each one holds up to 1 + 4 (overflow) pooler connections
  (`make_engine`: `pool_size=1, max_overflow=4`). A burst or a bot can open more connections than the
  Supabase Free pooler allows and fail every request at once.

**Recommendation.**
- **Now:** set `max_overflow=0` on Lambda (one request per environment needs one connection; the background
  drain goes away with G1) and set **reserved concurrency** on the API Lambda (for example 10). That is the
  scale-out cap and protects the database pool; it also caps cost.
- **No:** an ALB or API Gateway in front of Lambda. The Cloudflare Worker already proxies; a Function URL
  with the `X-Origin-Auth` check (ADR-008, `app/core/security.py`) is enough.

## 3. Indexing and caching

**Current state.**
- Indexing: good. Every user-owned table has a `user_id`-led index that matches its main read
  (`database-design.md`): `srs_cards (user_id, due_at)`, `practice_attempts (user_id, answered_at)`,
  unique partial indexes for "one active session/run", unique `token_hash` for session lookup, a partial
  index on the outbox's pending rows. The review queue is "one indexed range scan per learner".
- HTTP caching: `/api/*` is `Cache-Control: no-store` (correct for per-user data). The static export has
  content-hashed files under `_next/static/`.
- Application cache: none. Every request re-reads the content catalog (`content_packs`, units, words,
  items) from Postgres, although that data only changes when `cli seed` runs.

**Gaps.**
- Content reads repeat on every request, adding DB round trips to every page for data that is effectively
  static.
- Nothing checks that new queries use an index.

**Recommendation.**
- **Now:** no Redis. Cache the content catalog **in process**, keyed by `(pack, version)` from
  `content_packs`: one cheap version read per request, then content from memory. Invalidation is free: a
  new seed changes the version. TTL is the life of the Lambda environment. This is cache-aside without a
  second service and removes most read load.
- **Now (edge):** in the Worker, serve `_next/static/*` with `Cache-Control: public, max-age=31536000,
  immutable` and HTML with a short or no-cache policy, so a deploy shows at once (see item 5).
- **Later:** add an `EXPLAIN`-based test or `pg_stat_statements` review when a table passes ~100k rows.
- **No:** Redis/ElastiCache or Upstash. There is no hot shared data that Postgres cannot serve at this
  load, and it adds a vendor and a stale-data class of bugs.

## 4. Read replicas and sharding

**Current state.** One Supabase Postgres Free instance, 500 MB cap, pause after 7 idle days (ADR-009).
No replicas, no sharding. Nightly encrypted `pg_dump` to S3 is planned (ADR-009, NFR-07).

**Gaps.**
- Failover: none; availability is "best effort" by NFR-07, which accepts this.
- The backup job and restore runbook are still follow-ups (ADR-009), and the keep-alive depends on ADR-010.

**Recommendation.**
- **Now:** ship the backup job and the restore runbook with the first deploy; they are the real
  "redundancy" at this stage. Keep the daily keep-alive in the scheduler.
- **Later:** if read latency ever matters, the content cache (item 3) removes most reads first. Revisit at
  the ADR-009 trigger (database near 400 MB) by moving to a paid single instance, not to replicas.
- **No:** read replicas (paid on Supabase, and read-your-writes would complicate every "rate then refetch"
  flow) and sharding (data is per user and tiny; `user_id` would be the shard key if it were ever needed,
  and every table already carries it).

## 5. Object storage and CDN

**Current state.**
- CDN: the whole web app is a static export served from Cloudflare's edge (ADR-008), so pages load from a
  nearby PoP; only `/api` goes to Singapore.
- Object storage: no files in the product today. The database stores text and JSON only. S3 is used only
  for backups (ADR-009).

**Gaps.**
- Cache headers for the static assets are not yet specified (planned with the Worker).

**Recommendation.**
- **Now:** specify the cache policy above in the Worker; keep security headers there (ADR-008).
- **Later:** if a feature adds uploads (audio for speaking practice, images), store them in S3 or
  Cloudflare R2 (both have free allowances), keep only the key in Postgres, and upload with a pre-signed URL
  so the file never passes through Lambda. Open a CR at that point.

## 6. Message queues and workers

**Current state.**
- Built: `email_outbox` written in the request transaction (ADR-015 D4); `drain` claims rows with
  `FOR UPDATE SKIP LOCKED`, retries with linear backoff (`send_after = now + attempts` minutes), marks
  `failed` after 5 attempts and scrubs token payloads after 15 minutes. CLI commands (`drain-outbox`,
  `cleanup`, `purge`, `remind`) are the jobs; `remind` runs every 15 minutes in batches of 200.
- Planned (ADR-010, still **Proposed**): SQS + DLQ (`maxReceiveCount` 4) → worker Lambda; EventBridge
  Scheduler every 5 minutes and daily; CloudWatch alarm on DLQ depth.

**Gaps.**
- **G1 (High).** After a sign-in request commits, `drain_later` submits the drain to a `ThreadJobQueue`
  in the same process. Locally that works. On Lambda the execution environment is frozen as soon as the
  response is returned, so the thread may run only when the next request thaws it, or the mail waits for the
  scheduled drain. Sign-in links expire in 15 minutes, so a delayed send is a broken sign-in (A1). AWS
  documents this freeze and the work-arounds (Sources).
- ADR-010 is not accepted, so the production scheduler for `remind`, `cleanup`, `purge`, keep-alive and the
  drain has no decided home yet.
- The outbox has a "failed" state but no alert when rows land there; that is the DLQ equivalent today.

**Recommendation.**
- **Now:** accept ADR-010, trimmed to what P1 needs: one SQS queue `email-outbox` + DLQ + worker Lambda,
  and EventBridge Scheduler for `remind` (15 min), `drain-outbox` (5 min, as the safety net), `cleanup`
  and keep-alive (daily). Replace `ThreadJobQueue` on Lambda with a `JobQueue` adapter that sends the
  outbox id to SQS after commit (the port already exists in `app/core/ports.py`; local keeps the thread).
  Messages carry ids only (ADR-010).
- **Now:** alarm on DLQ depth > 0 and on `email_outbox.status = 'failed'` count > 0 (the drain can log a
  metric, item 9).
- **Later:** the `ai-jobs` queue arrives with P2 exactly as ADR-010 describes.
- **No:** Kafka, Step Functions, or a separate broker.

## 7. Idempotency

**Current state.** Strong for the stage:
- Writes that create something take a client-generated `id` (`crypto.randomUUID()`); a repeat returns the
  first result (`system-design-build.md` › API conventions). Practice answers and review ratings work this
  way; session and run starts return the active row (advisory lock + unique partial index).
- Unique constraints + upsert: `UNIQUE(user_id, item_kind, item_id)` on cards, `UNIQUE(run_id, item_id,
  attempt_no)` on attempts, unique partial "one active session/run", `study_reminders` claim upserted only
  forward.
- Concurrency: row locks on session, card and run; advisory locks on start; `409` with a stable code on
  stale writes.
- Mutations are not retried by the web client (`mutations: { retry: false }`), so retries are explicit.
- Planned: AI jobs claimed with a conditional update `pending → running` (ADR-010).

**Gaps.**
- The outbox send is at-least-once: if SMTP/SES accepts the mail and the commit that marks it `sent` fails,
  the mail is sent again. Low impact (a duplicate sign-in mail), but it becomes real once SQS redelivers.
- Sign-in link request is not idempotent by design (each click issues a new link), which is correct.

**Recommendation.**
- **Now:** when the SQS worker lands, mark the row `sending` with the claim, and treat a redelivered
  message for a row that is not `pending` as done. That makes the worker idempotent by outbox id.
- **No:** a general `Idempotency-Key` header layer; the client-id pattern already covers every write that
  matters, and there are no payments.

## 8. Rate limiting

**Current state.**
- Sign-in links: 5 per hour per email hash and per IP hash, counted in `auth_attempts` under an advisory
  lock (A4). When limited the API still answers `202`, so the limit does not reveal which emails exist (A7).
- Reminder links: 5 failed links per hour per address (BR-37).
- The real client IP is trusted only when the request carries the edge secret (`X-Origin-Auth`), so the
  limit cannot be bypassed by a spoofed `X-Forwarded-For`.
- Planned: "outer rate limit" in the Worker (high-level architecture › Edge), not specified.

**Gaps (G3).** Every other route (authenticated reads and writes, `/api/health`, preview/confirm of links)
has no limit. A script with a valid cookie, or a flood of unauthenticated requests, reaches Lambda and
Postgres directly; reserved concurrency (item 2) caps the damage but fails everyone at once.

**Recommendation.**
- **Now:** use the Cloudflare **Workers Rate Limiting binding** in the proxy Worker, which is generally
  available and runs at the edge in front of the API (Sources). Two simple keys: per IP for `/api/auth/*`
  and `/r/*` (for example 20 a minute), and per session cookie hash for the rest of `/api/*` (for example
  120 a minute). Answer `429` with `Retry-After` and the standard `{"error": {"code": "rate_limited"}}`
  shape so the web app can map it to a copy key. Keep the Postgres limits as the inner layer for sign-in.
- **No:** a token-bucket service in Redis or API Gateway usage plans.

## 9. Timeouts, backoff, circuit breakers, monitoring

**Current state.**
- Timeouts: SMTP `timeout=10` s. Lambda will have its own function timeout. No `statement_timeout`,
  `lock_timeout` or `connect_timeout` on Postgres (`app/core/db.py`); no request timeout in the web client
  (`openapi-fetch` with default `fetch`).
- Backoff: outbox retries back off linearly (1, 2, 3, 4 minutes); web queries retry twice on network or 5xx
  errors with TanStack Query's default exponential delay, which has no jitter; mutations never retry.
- Circuit breaker: none; the only external call is SMTP, and the outbox already isolates it from the request.
- Monitoring: one structured log line per request (route template, status, ms, user id, error class, no
  learner text, per NFR-05). No metrics, dashboards, alarms or traces.

**Gaps.**
- **G2 (High).** A slow query or a lock wait (the design uses row and advisory locks on purpose) can hold
  a Lambda's only connection until the Lambda timeout; with reserved concurrency that can starve all
  requests.
- **G4 (Medium).** Nothing measures the 4 golden signals; the first sign of an outage would be the learner.
- No client timeout means a hung request shows a spinner forever.

**Recommendation.**
- **Now (G2):** set `connect_timeout=5` and `options=-c statement_timeout=5000 -c lock_timeout=3000` in
  `make_engine` for the API, a longer statement timeout for the CLI jobs; set the Lambda timeout to about
  15 s for the API. Map a timeout to `503` with a stable code. Add an `AbortSignal.timeout(15000)` in the
  web client's fetch.
- **Now (G4):** stay in free tiers.
  - Log as JSON (same fields) so CloudWatch Logs Insights can compute p50/p95/p99 by route; Lambda already
    emits invocations, errors, duration and throttles (traffic, errors, latency, saturation).
  - Alarms (CloudWatch always-free 10 alarms, ADR-010 follow-up) to one SNS email topic: API Lambda
    errors > 0 over 5 min, p95 duration > 1 s, throttles > 0, DLQ depth > 0, scheduled job failures.
  - An external uptime check on `/api/health` (free tier of any uptime service, or a Cloudflare cron
    Worker).
  - Turn on Lambda X-Ray active tracing only if the Insights queries cannot explain a slow route.
- **Later:** jitter matters when many clients retry at once; add `retryDelay` with jitter to the query
  client and to the outbox backoff when traffic exists. Add a circuit breaker around the AI provider in P2
  (with ADR-010's retry budget), since that is the first dependency whose outage could pile up work.
- **No:** a service mesh or a general circuit-breaker library for a single monolith.

## Summary by item

| # | Item | State | Action |
| --- | --- | --- | --- |
| 1 | Client / server / DB, latency and throughput | Good shape; latency logged, not measured | Now: baseline load check at first deploy |
| 2 | Load balancer and stateless servers | Stateless; Lambda scales out; no concurrency cap | Now: reserved concurrency, `max_overflow=0` |
| 3 | Indexing and caching | Indexes good; no app cache | Now: in-process content cache keyed by pack version; immutable static assets. No Redis |
| 4 | Replicas and sharding | Single instance; backups planned | Now: backup job + restore runbook. No replicas or shards |
| 5 | Object storage and CDN | CDN via Cloudflare; no files | Now: cache headers. Later: S3/R2 when uploads arrive |
| 6 | Queues and workers | Outbox built; SQS planned, not accepted | Now: accept trimmed ADR-010, fix G1 |
| 7 | Idempotency | Strong (client ids, unique keys, locks) | Now: idempotent outbox worker with SQS |
| 8 | Rate limiting | Sign-in and reminder links only | Now: Worker rate-limit binding, `429` |
| 9 | Timeouts, backoff, circuit breakers, monitoring | SMTP timeout only; logs only | Now: DB and client timeouts (G2); JSON logs, alarms, uptime (G4). Later: jitter, AI breaker |

## Next steps

1. Accept ADR-010 trimmed to P1 (email-outbox queue, scheduler, alarms) and write a SPEC for the deploy
   readiness items G1–G4, reserved concurrency, the content cache and the Worker (cache + rate limit).
2. Update `system-design-build.md` › Reliability and scale with the measured baseline after the first deploy.

## Sources

- Cloudflare Workers Rate Limiting binding: https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/
- Rate Limiting in Workers is GA (2025-09-19): https://developers.cloudflare.com/changelog/2025-09-19-ratelimit-workers-ga/
- Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Running code after returning a response from a Lambda function: https://aws.amazon.com/blogs/compute/running-code-after-returning-a-response-from-an-aws-lambda-function
- Lambda Web Adapter async init: https://aws.github.io/aws-lambda-web-adapter/configuration/async-init.html
- PostgreSQL client connection settings (`statement_timeout`, `lock_timeout`): https://www.postgresql.org/docs/17/runtime-config-client.html
