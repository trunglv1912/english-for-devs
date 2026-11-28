---
id: ADR-015
title: P0 application conventions (monorepo, same-origin local run, CSRF, outbox, web client)
type: adr
status: Accepted
date: 2026-11-28
deciders: [CY]
supersedes: —
related: [ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, NFR-01, NFR-03, NFR-04, NFR-05, NFR-08, SPEC-001, SPEC-002]
updated: 2026-11-28
---

# ADR-015 P0 application conventions

## Context

- ADR-008, 009 and 012 fix the platform, database and sign-in. They leave open how the two apps live in one
  repo, how the browser reaches the API on one origin before Cloudflare exists, how unsafe requests are
  protected, how email leaves the request path, and how the web client is styled and fetches data.
- CY (2026-11-28): build P0 now with the recommended options; Web/PWA, phone-first; free tiers only.
- One developer plus agents; lanes must be disjoint so build agents can work in parallel.

## Decisions

### D1. Monorepo layout: two apps, no shared runtime package

| Option | Complexity | Fit | Verdict |
| --- | --- | --- | --- |
| (a) `apps/api` (uv) + `apps/web` (pnpm), contract through a committed `openapi.json` | Low | Disjoint lanes; each app uses its own native tooling | **Chosen** |
| (b) Nx or Turborepo workspace | Medium | Caching helps at many packages; we have two | Rejected for now |
| (c) Two repositories | Low per repo | Contract drift, two PRs per ticket | Rejected |

### D2. One origin locally: the API serves the static export

Production puts a Cloudflare Worker in front of static assets and `/api` (ADR-008). Locally the same shape
comes from FastAPI mounting `apps/web/out` when `WEB_DIST` is set (`make preview`, used by e2e). `next dev`
proxies `/api` to the API for hot reload.

| Option | Pros | Cons |
| --- | --- | --- |
| (a) FastAPI serves `out/` when `WEB_DIST` is set | Same origin and cookie rules as production; e2e tests the real export; no extra service | The mount must never be on in Lambda (guarded by config) |
| (b) Caddy or nginx container as local edge | Closest to an edge | One more service; cannot run where Docker is missing |
| (c) CORS between two local origins | No proxy | Cookie and CSRF behaviour differs from production, so tests would lie |

Chosen: (a).

### D3. CSRF: SameSite=Lax cookie plus Fetch Metadata / Origin check on unsafe methods

| Option | Pros | Cons |
| --- | --- | --- |
| (a) Reject unsafe requests unless `Sec-Fetch-Site` is `same-origin` (fallback: `Origin` equals the app origin), JSON bodies only | Stateless; nothing for the client to carry; covers sign-in CSRF too | Relies on headers every current browser sends; non-browser clients must send `Origin` |
| (b) Double-submit cookie token | Classic | Extra cookie and header on every call; weaker if a subdomain can set cookies |
| (c) Synchronizer token in the session | Strongest classic form | Needs a token fetch before every form; no session exists before sign-in |

Chosen: (a), with `SameSite=Lax`, `HttpOnly`, `Secure` and a host-only cookie as the first layer.

### D4. Email leaves through an outbox table

Sign-in must answer the same way and in about the same time for every email (A7). Sending SMTP inside the
request breaks that and ties latency to the mail server.

| Option | Pros | Cons |
| --- | --- | --- |
| (a) `email_outbox` row in the same transaction; a drain function sends after commit (in-process task locally, SQS worker later per ADR-010) | Atomic with the token; same response path for all emails; retries | The raw link token sits in the row until sent |
| (b) Send inline | Simple | Timing leak, slow, no retry |
| (c) Queue only (no table) | No stored token | Lost on crash locally; SQS is not accepted yet |

Chosen: (a). The payload is deleted when the mail is sent or after 15 minutes, whichever is first.

### D5. Web client: CSS custom properties + CSS Modules, TanStack Query, generated client

| Concern | Chosen | Rejected | Why |
| --- | --- | --- | --- |
| Styling | Tokens as CSS custom properties in one file, CSS Modules per component | Tailwind; CSS-in-JS | The DS already names tokens (`bg.canvas`, `primary`…); one file maps them for light and dark; no runtime, no build plugin to keep in step with the DS |
| Server state | TanStack Query | Hand-rolled `useEffect`; Redux | Static export means all data is client-fetched; caching, retries and invalidation are the bulk of the work |
| API types | `openapi-typescript` + `openapi-fetch` from the committed `openapi.json`; CI fails on drift | Hand-written types | ADR-008 contract rule |
| Copy | One `en.json` keyed by the registry prefixes; `{product.name}` resolved in one helper | Inline strings; an i18n framework | UI is English only (PRD); the keys keep a later framework possible |
| PWA | Web app manifest, icons and theme colour in P0; no service worker yet | Offline shell now | A service worker caching an authenticated app is a source of stale-session bugs; add it with X1 (offline drafts) in P2 |
| Theme | `data-theme` on `<html>`; System default; saved per account, mirrored in `localStorage` to avoid a flash | Server-rendered theme | No server rendering exists (ADR-008) |

### D6. Database access: synchronous SQLAlchemy sessions

Lambda handles one request per environment with `pool_size=1` (ADR-009), so async sessions add complexity and
no throughput. FastAPI runs sync routes in its thread pool locally. Revisit if streaming AI responses (P2)
need to hold a connection across awaits.

### D7. Seed content: key columns plus a JSONB body

Content items keep `id`, `level`, `kind`, `order`, `status`, `version`, `pack` as columns and the rest of the
item as `body JSONB`. The pack is still in expert review, so its inner shape will change; the columns are
the ones the app filters on. Revisit when a field inside `body` needs an index.

## Consequences

- **Good:** local, CI and production share one origin model; lanes are disjoint; no client-side CSRF or
  styling machinery to maintain.
- **Bad:** requests from tools without `Origin` are rejected on unsafe methods (documented in the API
  README); the raw sign-in token lives in the outbox for up to 15 minutes.
- **Follow-ups:** SPEC-001 and SPEC-002; threat model section for auth before P2 (PRD security gates).

## Revisit when

A second client (native iOS) needs token auth instead of cookies; the pack schema is signed off; SQS
(ADR-010) is accepted.

## Sources

- https://nextjs.org/docs/app/guides/static-exports
- https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Sec-Fetch-Site
- https://docs.sqlalchemy.org/en/20/orm/session_basics.html

## Change log

| Date | Change |
| --- | --- |
| 2026-11-28 | Accepted. CY delegated the choice ("pick the best option you recommend") |
