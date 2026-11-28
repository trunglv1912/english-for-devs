---
title: System design (as built)
type: architecture
status: In progress
owner: Tech Lead
related: [SPEC-001, SPEC-002, ADR-008, ADR-009, ADR-012, ADR-015]
updated: 2026-11-28
---

# System design (as built)

How the built parts work. Updated with every merged spec. The parked Phase 2 draft
([system-design.md](system-design.md)) is reference only. Tables: [database-design.md](database-design.md).
Rules: [business-rules.md](business-rules.md). Full API contract: `apps/api/openapi.json`.

## Requirements that shape the design

| Kind | Requirement |
| --- | --- |
| Functional (P0) | Sign up and sign in by email link, onboarding, settings, seed content (US-10, SPEC-002) |
| Load | One learner now, a few hundred at most; reads dominate |
| Latency | Non-AI pages p95 < 300 ms (NFR-01) |
| Cost | Free tiers; ≤ USD 5 a month (NFR-06) |
| Team | One developer plus agents: boring tech, disjoint lanes, checks over conventions |

## Request path

```mermaid
sequenceDiagram
  participant B as Browser (static app)
  participant A as API
  participant D as Postgres
  participant M as Mail
  B->>A: POST /api/auth/link {email}
  A->>D: attempt + token hash + outbox row (one transaction)
  A-->>B: 202 (same for every email)
  A->>M: drain outbox after commit
  B->>A: POST /api/auth/confirm/preview {token}
  A-->>B: email (nothing consumed)
  B->>A: POST /api/auth/confirm {token}
  A->>D: consume token atomically, upsert user, new session
  A-->>B: Set-Cookie + next step
  B->>A: GET /api/me (cookie)
  A->>D: session by hash → user, settings
```

## API conventions

| Topic | Rule |
| --- | --- |
| Shape | JSON; errors `{"error": {"code", "message"}}` with stable codes the web app maps to copy keys |
| Auth | Session cookie; `401 not_authenticated` routes the web app to Sign in |
| Unsafe methods | Rejected unless same-origin (ADR-015 D3) |
| Ownership | A resource that is not the caller's is `404`, never `403` |
| Caching | `Cache-Control: no-store` on `/api/*` |

## Web conventions

| Topic | Rule |
| --- | --- |
| Layers | `app` (routes) → `features` → `components` → `platform`; imports only point down (ESLint) |
| Data | TanStack Query over the generated client; no `useEffect` outside `platform` (ESLint) |
| Style | Tokens in `tokens.css`; CSS Modules; no colour literals elsewhere (stylelint) |
| Copy | Keys in `copy/en.json`; no string literals in JSX (ESLint) |
| Layout | Phone-first from 360 px; breakpoints 761 and 1024 |

## Background work

Email goes through `email_outbox` (ADR-015 D4): written in the request's transaction, sent after commit.
`python -m app.cli` exposes `seed`, `export-openapi`, `drain-outbox`, `cleanup`, `purge`, `allowlist`. A scheduler calls the
same commands later (ADR-010).

## Reliability and scale

| Risk | Handling now | Revisit at |
| --- | --- | --- |
| Lambda cold start vs NFR-01 | No work at import time; `/api/health` without a database call for a warm-up ping | First deploy: measure |
| One database connection per Lambda (ADR-009) | Sync sessions, short transactions | Streaming AI responses (P2) |
| Supabase pause after 7 idle days | Daily keep-alive (planned with ADR-010) | Deploy |
| Email delivery failure | Outbox retries with backoff at each drain (a request, `drain-outbox`, `cleanup` or `purge`); token mail is dropped after 15 minutes; a drain runs until nothing is due and a bad row fails alone; "Resend" in the UI after 30 s | SES bounce handling (P3) |
| Growth to 10x users | Stateless API scales out; rate-limit and session tables are indexed by hash | 400 MB database (ADR-009) |

## Verification

| Layer | Tool |
| --- | --- |
| Static | ruff, mypy strict, import-linter, ESLint, stylelint, tsc strict, comment and product-name checks |
| Unit | pytest (+ hypothesis for token, email and rate-limit properties), Vitest |
| Contract | OpenAPI and TS schema regenerated in CI with an empty diff |
| End to end | Playwright by scenario ID at 390 and 1280 px with axe; screenshots are the review artifact |
