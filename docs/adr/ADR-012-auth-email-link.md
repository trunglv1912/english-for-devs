---
id: ADR-012
title: Own email-link sign-in with a confirm page
type: adr
status: Accepted
date: 2026-11-02
deciders: [CY]
supersedes: —
related: [F-12, AC-10.1, AC-10.9, AC-10.10, AC-10.12, A1, A4, A7, NFR-08, ADR-008, ADR-009, ADR-011]
updated: 2026-11-02
---

# ADR-012 Own email-link sign-in with a confirm page

## Context

- AC-10.1: link valid 15 min, single use. AC-10.12 / A1: link opens a confirm page; only its button signs in.
- A4: ≤ 5 links per hour per email and per IP, same response. A7 / AC-10.9: invite-only, no enumeration.
- AC-10.10: sign out, sign out everywhere, 30-day idle expiry.
- Supabase's default magic link is consumed by email scanners; its default SMTP sends ~2 messages per hour.

## Options

| Option | Pros | Cons |
| --- | --- | --- |
| (a) Own implementation in FastAPI | Exactly the AC; same token pattern as teacher links (ADR-004) | Security-critical code to own |
| (b) Auth library with a magic-link plugin | Less code | Confirm page and allowlist still custom |
| (c) Supabase Auth | Managed | Custom template and SMTP needed anyway; ties sessions to Supabase |
| (d) Cognito email OTP | AWS-native | Flows do not match AC-10.12 / A7 |

## Decision

(a).

| Item | Rule |
| --- | --- |
| Token | 32-byte CSPRNG, SHA-256 stored in `login_tokens`, 15 min, single use |
| Confirm | `GET /auth/confirm?t=` renders only; `POST /api/auth/confirm` consumes and starts the session |
| Session | `sessions` table, cookie `HttpOnly; Secure; SameSite=Lax`, 30-day idle expiry; sign out everywhere deletes all rows |
| Limits | Per email and per IP in Postgres (1 h window); Cloudflare WAF rule as outer limit |
| Email | Outbox → SES (ADR-010, ADR-011); Mailpit locally |

## Consequences

- **Good:** meets A1 by design; no vendor SMTP limits.
- **Bad:** AppSec review required before release (PRD security gates).
- **Follow-ups:** auth section in the threat model; tests for expiry, single use, GET not consuming, no enumeration, limits.

## Revisit when

A second sign-in method (OAuth, passkey) is requested.

## Sources

- https://supabase.com/docs/guides/auth/auth-email-templates
- https://supabase.com/docs/guides/auth/auth-smtp

## Change log

| Date | Change |
| --- | --- |
| 2026-11-01 | Proposed |
| 2026-11-02 | Accepted by CY |
