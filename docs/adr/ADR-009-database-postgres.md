---
id: ADR-009
title: Supabase Postgres via the pooler, SQLAlchemy, app-level authorization
type: adr
status: Accepted
date: 2026-11-02
deciders: [CY]
supersedes: ADR-002 (draft; Postgres kept, Drizzle, Supabase Auth and RLS-as-guard dropped)
related: [NFR-05, NFR-06, NFR-07, AC-10.4, AC-10.13, ADR-008]
updated: 2026-11-02
---

# ADR-009 Supabase Postgres via the pooler, SQLAlchemy, app-level authorization

## Context

- About 25 relational tables, JSON for AI results (system design draft).
- API on Lambda in `ap-southeast-1` (ADR-008); Lambda has IPv4 egress only.
- Supabase Free: direct connection is IPv6 only, shared pooler is IPv4; projects pause after 7 idle days; 500 MB.
- Drizzle connections bypass RLS, so RLS cannot be the authorization layer (review SA-2).

## Options

| Option | Pros | Cons |
| --- | --- | --- |
| (a) Supabase Postgres Free (Singapore) via transaction pooler + SQLAlchemy 2 / Alembic | Keeps the drafted schema; same region; no VPC | Second vendor; pause and size limits |
| (b) Aurora DSQL | AWS-native | Not full Postgres; free allowance not guaranteed |
| (c) DynamoDB | Always free | Large redesign for relational data |
| (d) Cloudflare D1 | No pause | Reachable from Lambda only over HTTP |

## Decision

(a).

- SQLAlchemy 2 + psycopg 3, `pool_size=1`, prepared statements off (transaction pooler); Alembic migrations, never edited after merge; Docker Postgres locally.
- Authorization in the app: every repository function takes `user_id`; teacher token routes read snapshot tables only. RLS on with no policies for `anon` / `authenticated` (backstop).
- Daily keep-alive query (ADR-010).
- Nightly backup: GitHub Actions → session pooler → `pg_dump` → `age` → S3 (OIDC), 30 copies; quarterly restore test into `staging`.

## Consequences

- **Good:** drafted data model stays; no IPv6 or VPC issues.
- **Bad:** no RLS guard on the app role, so every query needs a `user_id` filter (cross-user tests in CI); 500 MB cap.
- **Follow-ups:** backup and restore runbook; `alembic upgrade head` in CI before deploy.

## Revisit when

Database nears 400 MB, Supabase changes the free tier, or Aurora DSQL covers the schema.

## Sources

- https://supabase.com/docs/guides/troubleshooting/supabase--your-network-ipv4-and-ipv6-compatibility-cHe3BP
- https://supabase.com/docs/guides/platform/free-project-pausing
- https://aws.amazon.com/rds/aurora/dsql/pricing/

## Change log

| Date | Change |
| --- | --- |
| 2026-11-01 | Proposed (D1, then Postgres, then SQLAlchemy) |
| 2026-11-02 | Accepted by CY |
