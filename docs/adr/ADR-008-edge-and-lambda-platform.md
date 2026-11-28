---
id: ADR-008
title: Next.js static export on Cloudflare, FastAPI on AWS Lambda
type: adr
status: Accepted
date: 2026-11-02
deciders: [CY]
supersedes: ADR-001 (draft)
related: [NFR-01, NFR-03, NFR-06, NFR-08, X9, ADR-009, ADR-010, ADR-012, ADR-014]
updated: 2026-11-02
---

# ADR-008 Next.js static export on Cloudflare, FastAPI on AWS Lambda

## Context

- Budget ≤ USD 5 / month including AI (NFR-06); no paid hosting plan (CY, 2026-11-01).
- Vercel Hobby: cron once a day, functions default to `iad1` far from the learner.
- CY wants Next.js (CopilotKit later, ADR-014) and FastAPI (2026-11-02).
- Order of work: local first, then CI, deploy last (CY, 2026-11-01).

## Options

| Option | Pros | Cons |
| --- | --- | --- |
| (a) Next.js static export on Cloudflare + proxy Worker → FastAPI on Lambda (Web Adapter) | Static pages free and unlimited; same origin for cookies; same app runs locally and on Lambda | No SSR or Next.js server features; Python cold starts |
| (b) Full Next.js on Lambda (OpenNext) + FastAPI Lambda | All Next.js features | Every page view is a Lambda call; more infra |
| (c) Full Next.js on Workers (OpenNext) | Edge rendering | 3 MiB and 10 ms CPU limits on Workers Free |
| (d) FastAPI on Lambda Web Functions (Oct 2026) | No adapter, fewer cold starts | Node.js only, not in `ap-southeast-1`, idle memory billed |

## Decision

(a).

| Layer | Choice |
| --- | --- |
| Web | Next.js App Router, TypeScript, `output: 'export'`; data fetched client-side from `/api`; token pages use query strings (`/r?t=`, `/auth/confirm?t=`) |
| Edge | Cloudflare static assets; proxy Worker for `/api/*`, `/r/*` adds `X-Origin-Auth` and security headers |
| API | FastAPI, Python 3.13, Pydantic v2; modules `app/modules/<name>/`; `uvicorn` locally; Lambda arm64 via Lambda Web Adapter, `RESPONSE_STREAM`, region `ap-southeast-1` |
| Contract | FastAPI OpenAPI → `openapi-typescript`; CI fails on drift |
| Environments | `local` (Docker Postgres, Mailpit) → `staging` → `production` |
| IaC / CI | Terraform + GitHub OIDC, SHA-pinned actions (sis-team standards); secrets in SSM Parameter Store |

## Consequences

- **Good:** zero hosting cost; Next.js and Python as CY asked; one codebase for local and Lambda.
- **Bad:** two languages; Python cold starts threaten NFR-01 (lazy imports, arm64, warm-up ping; measure in P0).
- **Follow-ups:** SPEC for the monorepo layout; update the claude.ai Phase 2 sources.

## Revisit when

Cold starts break NFR-01 after mitigation, a page needs SSR, or Lambda Web Functions support Python in `ap-southeast-1` with a free allowance.

## Sources

- https://nextjs.org/docs/app/guides/static-exports
- https://developers.cloudflare.com/workers/platform/limits/
- https://aws.amazon.com/free/serverless
- https://github.com/awslabs/aws-lambda-web-adapter/blob/main/examples/fastapi-response-streaming
- https://aws.amazon.com/about-aws/whats-new/2026/10/aws-lambda-web-functions/
- https://vercel.com/docs/cron-jobs/usage-and-pricing

## Change log

| Date | Change |
| --- | --- |
| 2026-11-01 | Proposed (three revisions: Workers API → Lambda → FastAPI) |
| 2026-11-02 | Accepted by CY |
