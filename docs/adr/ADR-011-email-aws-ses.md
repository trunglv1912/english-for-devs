---
id: ADR-011
title: Transactional email through Amazon SES
type: adr
status: Proposed
date: 2026-11-01
deciders: [Tech Lead]
supersedes: —
related: [ADR-010, AC-01.7, AC-07.5, AC-10.1, AC-10.9, AC-10.13, AC-14.1, K1, ADR-008, ADR-012]
updated: 2026-11-01
---

# ADR-011 Transactional email through Amazon SES

> Follows review finding DO-4 (Supabase default SMTP: team members only, about 2 messages an hour).

## Context

- Emails: sign-in link, waitlist, reminder, review request, review ready, report shared, deletion confirm and reminder. A few hundred a month at most.
- Cloudflare Email Service sends to arbitrary recipients only on Workers Paid; Workers Free can only send to verified addresses in the account.
- Amazon SES: USD 0.10 per 1,000 emails (à la carte). New accounts start in the SES sandbox and must request production access. AWS accounts created after 15 Jul 2025 are on a free plan that ends after 6 months; after that the account must be upgraded to keep running, and usage is billed at normal prices.
- CY already runs AWS with GitHub OIDC in the ship-it-safely lab.

## Options

| Option | Pros | Cons | Cost / effort |
| --- | --- | --- | --- |
| (a) Amazon SES, called from the worker Lambda with its execution role | Cents a month; no stored AWS key; bounce and complaint events via SNS; reuses CY's AWS skills | Sandbox exit request | About USD 0.01–0.05 / month |
| (b) Resend free tier | Simple API, free at this volume | Not Cloudflare or AWS; vendor limits can change | Free |
| (c) Cloudflare Email Service | Same platform as the app | Needs Workers Paid (USD 5 / month) | USD 5 / month |

## Decision

(a) SES in `ap-southeast-1`, next to the Lambdas (ADR-008). Sends go through the `email-outbox` queue and the worker Lambda (ADR-010), never inline. The worker's execution role allows only `ses:SendEmail` and `ses:SendRawEmail` on the verified domain identity, with a condition on the `From` address; no access keys exist. Domain with SPF, DKIM and DMARC; bounce and complaint notifications through SNS to an HTTPS endpoint `/api/webhooks/ses` (needed for K1).

## Consequences

- **Good:** effectively free; deliverability tools (suppression list, bounce events) built in; good AWS practice for the P4 port.
- **Bad:** SES sandbox exit can take a day or more; the AWS account must stay on a paid (pay-as-you-go) plan after the free plan ends, even if the bill is cents.
- **Follow-ups:** Terraform for the SES identity, IAM user and SNS topic in the ship-it-safely style; AWS Budgets alert at USD 1; email templates from the canvas Emails board with plain-text versions (AC-07.5).

## Revisit when

Cloudflare Email Service becomes free for arbitrary recipients, or volume passes 3,000 emails a month.

## Sources

- SES pricing: https://aws.amazon.com/ses/pricing/
- Cloudflare Email Service pricing: https://developers.cloudflare.com/email-service/platform/pricing/
- AWS free plan: https://aws.amazon.com/blogs/aws/aws-free-tier-update-new-customers-can-get-started-and-explore-aws-with-up-to-200-in-credits
- Supabase default SMTP limits: https://supabase.com/docs/guides/auth/auth-smtp

## Change log

| Date | Change |
| --- | --- |
| 2026-11-01 | Proposed |
| 2026-11-01 | Revised before acceptance: send from the worker Lambda role, no stored key |
