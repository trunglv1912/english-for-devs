---
title: "Phase 2 drafts — architecture and DevOps review"
type: review
status: In review           # Planned | In progress | In review | Signed off
owner: Tech Lead
reviewers: [Solution Architect (sis-team), DevOps / Platform Engineer (sis-team)]
reviewed: [docs/architecture/architecture-overview.md, docs/architecture/system-design.md, docs/adr/adrs.md]
related: [ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, NFR-01, NFR-02, NFR-05, NFR-06, NFR-07, NFR-08, F-01, F-02, F-03, F-09, F-12, F-13, F-14, F-15, F-16, F-17]
updated: 2026-11-01
---

# Phase 2 drafts — architecture and DevOps review

The shape is right for a solo, near-zero-cost MVP: a modular monolith (ADR-001), Postgres (ADR-002), persisted AI jobs (ADR-003), hashed share tokens (ADR-004), FSRS (ADR-005), masking before AI (ADR-006) and content in Git (ADR-007) all hold up. The drafts are **not ready to build from**: 4 Critical and 9 High findings, mostly where the free-tier platform cannot do what the design assumes (5-minute cron, RLS through Drizzle, magic-link scanners, region latency) and where the drafts predate F-12…F-17 and NFR-05. Phase 1 docs win on every conflict below (`docs/README.md` › Current focus).

> **How this review was done.** Two role definitions from CY's `sis-team` plugin (`devops/terraform/repos/ship-it-safely/plugins/sis-team/agents/`) were applied as review lenses: `solution-architect.md` (restate goals by requirement ID, check every platform behaviour against official docs, least privilege, what the user must do by hand, open questions, output as ADR drafts) and `devops-engineer.md` (pipelines, environments, secrets, pinned actions, checks that define done, checkpoint steps). Those agents are written for the AWS/Terraform lab, so their AWS-specific rules were mapped to Vercel, Supabase and GitHub Actions. Platform facts were checked on vendor docs on 2026-11-01 and are cited in **Sources**. The mirrored drafts were not edited; changes are proposed as notes and candidate ADRs.

## Summary

| Severity | Count | Themes |
| --- | --- | --- |
| Critical | 4 | Job trigger impossible on Vercel Hobby; RLS bypassed by Drizzle; masking design does not match NFR-05; magic link vs email scanners (A1, AC-10.12) |
| High | 9 | Function region vs DB region (NFR-01); job claim and double-run; budget race (X3, X4); cache key and 24 h reuse; 6 features missing from data model; preview env shares prod; backups over IPv6; Auth email limits; rate limiting store |
| Medium | 9 | Explanation language hard-coded; content format mismatch; teacher report link; deletion/export lifecycle; role-play turns; pipeline pre-checks; observability gaps; CI security gates; streak/day boundary |
| Low | 5 | Error codes list; event/metrics model; IaC drift; eval cost in CI; runbook set |

**Verdict:** keep the drafts parked. Before P0 starts, accept candidate ADR-008…ADR-012 (below), update the claude.ai sources of the three drafts for F-12…F-17 and NFR-05, and re-export.

## 1. Requirements in scope

| Area | IDs the architecture must satisfy |
| --- | --- |
| Performance | NFR-01 (p95 < 300 ms non-AI), NFR-02 (AI p95 < 20 s, survives closed tab), X9 |
| Privacy | NFR-05 (rule sets, fail closed, versioned, numbered labels), AC-02.2…AC-02.4, M10–M15, J3, N6 |
| Cost | NFR-06 (≤ USD 5 / month incl. AI, hard per-user budget), X4, M13 |
| Availability | NFR-07 (best effort, nightly encrypted backup, quarterly restore) |
| Security | NFR-08 (keys server-side, tokens ≥ 128-bit hashed expiring), AC-10.1, AC-10.9, AC-10.10, AC-10.12, A1, A4, A7, K4, G7, X14 |
| Lifecycle | AC-10.4, AC-10.13, S4–S7, J5, AC-14.5 |
| Scheduling | AC-01.7, AC-01.8, T1, T7, X7, AC-14.2 (weekly report), K2 |

## 2. Solution Architect findings

| # | Sev | Finding | Evidence | Recommendation |
| --- | --- | --- | --- | --- |
| SA-1 | Critical | **The job runner's cron cannot run on the planned plan.** The overview relies on "cron every 5 min" for AI job sweeps, the email outbox, link expiry and keep-alive. Vercel Hobby allows cron **once per day**, with ±59 min precision; more frequent expressions fail the deploy. Vercel Pro (paid) breaks NFR-06 (≤ USD 5 / month). | Overview › Containers; [Vercel cron limits][vercel-cron] | Candidate **ADR-008**: keep `waitUntil` as the fast path; move the sweep trigger off Vercel cron. Options: Supabase `pg_cron` + `pg_net` calling `/api/cron/*`, or a GitHub Actions `schedule` (best effort, can be delayed), or Vercel Queues / QStash. Re-check every time-based AC (AC-01.7 reminder at a chosen time, T7, AC-14.2 weekly report, AC-10.13 day-30 deletion) against the chosen trigger's precision. |
| SA-2 | Critical | **RLS is claimed but bypassed.** The design says "RLS on all learner tables; the service role is used only by the job runner", but the app talks to Postgres through Drizzle. A direct Postgres connection uses a database role, not the user's JWT, so RLS policies keyed on `auth.uid()` do not apply unless each transaction sets the role and JWT claims. As drafted, every route handler effectively runs as a privileged role. | System design › Security; ADR-002 | Candidate **ADR-009**: one data-access rule. Either (a) a `withUser(userId)` transaction wrapper that runs `set local role authenticated` and `set local request.jwt.claims` so RLS is enforced, plus app-level `user_id` filters; or (b) app-level authorization only, with RLS as deny-all backstop for the anon/public API. Add integration tests that prove user A cannot read user B (Security row of the test strategy). |
| SA-3 | Critical | **Masking design does not match NFR-05.** Drafts: one `private_terms` table, fixed labels like `[CLIENT]`, a learner-managed name list. NFR-05: ordered rule sets Core → Industry pack → Organisation → learned misses; deterministic and **versioned** (each check stores the rule-set version); numbered labels `[PERSON-1]`; over-mask when unsure; applies to messages, journal **and role-play**; fail closed. M15: the label→name map lives only in the browser. Already logged as D7. | System design › Data model, ADR-006; PRD NFR-05; Scenarios M10–M15 | Candidate **ADR-010** superseding ADR-006: rule sets as versioned files in Git (fits ADR-007), `learned_masks` per user for M10, `mask_ruleset_version` on `messages`, `journal_entries`, `roleplays` and `ai_feedback`, label numbering per text, map returned to the client and never stored (M15). Masking timeout → fail closed with the M11 copy. |
| SA-4 | Critical | **Supabase magic links are consumed by email scanners.** AC-10.12 and A1 require a confirm page where only a POST signs in. Supabase's default `{{ .ConfirmationURL }}` is consumed by link prefetching; Supabase's own docs list a confirm page or email OTP as the fix. The drafts say only "Supabase Auth (magic link)". | PRD AC-10.12; Scenarios A1; [Supabase email templates][sb-templates] | In the F-12 tech spec: custom email template linking to `/auth/confirm?token_hash=…`; the page renders a Continue button that POSTs to a route calling `verifyOtp`. Same pattern is already designed for teacher links (`/r/{token}` → cookie); make both consistent. |
| SA-5 | High | **Job claim and double-execution.** `waitUntil` and the sweep can pick up the same `pending` job; the status set has no `running`, no lease, no `next_attempt_at`. A double run doubles AI cost. | System design › AI pipeline, Status values | Statuses `pending → running → done | failed`; claim with `UPDATE … WHERE id = (SELECT … FOR UPDATE SKIP LOCKED)` setting `locked_until`; sweep only picks `pending` or expired leases; idempotency on `(subject_type, subject_id, content_hash)`. |
| SA-6 | High | **Budget guard has a race and counts failures.** Step 2 checks the budget before creating the job; two parallel jobs can both pass. X3 says a failed job costs nothing to the budget, but `cost_usd` is stored per attempt. | AI pipeline step 2; Scenarios X3, X4 | Reserve an estimated cost when the job is created (single `UPDATE users … WHERE spent + estimate <= budget`), settle with actual tokens on `done`, release on `failed`. Also set an Anthropic console spend limit as the outer guard (PRD Risks). |
| SA-7 | High | **Cache key misses inputs and the 24 h rule.** `content_hash = sha256(text + audience + prompt_version + model)` omits the explanation language (AC-10.6, S2) and the masking rule-set version, and is unique across all users. AC-02.6 and M13 reuse a result only "within 24 h" and show "You checked this at 20:41". | AI pipeline step 1; PRD AC-02.6 | Hash `user_id + masked_text + audience + explanation_lang + prompt_version + model + mask_ruleset_version`; reuse only when `created_at > now() - 24h`. A cross-user cache can come later as a separate, opt-in decision. |
| SA-8 | High | **Six designed features have no data model or module.** Missing: F-12 profile, onboarding progress (A8), consent (AC-10.8), allowlist and waitlist (AC-10.9), appearance, explanation language; F-13 practice sets with resume (AC-11.5); F-14 content tags `industry`, `role[]`, `scenario`, `audience`; F-15 levels, level check, user level, sentence patterns, level-up evidence (AC-12.4, L1–L4); F-16 notebook (encrypted, N6); F-17 report shares per teacher, weekly snapshots, signals with the ≥ 3 points / 2 weeks rule (AC-14.6, G6). Also streaks and freezes (AC-01.8) and email templates (5 on the canvas, 4 in the drafts). Already flagged in `docs/README.md` › Current focus. | Registry F-12…F-17; overview › Domain modules (9 modules) | Add modules `account`, `levels`, `practice`, `notebook`, `report`, `content`; one tech spec each (`SPEC-0xx`) before its phase. Update the overview's module table and the system design's tables in the claude.ai sources. |
| SA-9 | Medium | **Explanation language is hard-coded.** `issues.explanation_vi` and the JSON field `explanation_vi` contradict AC-10.6 (data-driven language list). | Data model; AI JSON schema | Rename to `explanation` + `explanation_lang`; pass the language into the prompt; part of the cache key (SA-7). |
| SA-10 | Medium | **Content format differs from the content pack.** Drafts: `content/tenses/*.mdx`, `phrases/*.json`, tables `tense_units`, `unit_steps`. The repo's content pack is JSON under `content/content/` (levels, 52 units of tenses **and** sentence patterns, 79 items, 96 words, 15 level-check items) with its own validator. | System design › Repository layout; `docs/content/content-pack.md` | The seed loader reads the content pack schema as-is; model `units` with a `kind` (tense, pattern); keep `content_version` and item versions for L9. |
| SA-11 | Medium | **Teacher report (F-17) needs a different link type.** ADR-004 covers per-submission links that expire in 3/7/14 days. The report is per teacher, long-lived, weekly, and must stop "at once" on stop sharing, teacher removal or account deletion (AC-14.5, G2, S5–S7). | ADR-004; PRD US-14 | Extend ADR-004 or add a short ADR: `report_shares` with hashed token, no fixed expiry, revoked on the four events; same headers (`noindex`, empty preview for G7). |
| SA-12 | Medium | **Account lifecycle is not designed.** 30-day deletion grace with a reminder at day 23 (AC-10.13, S5), immediate link shutdown, background data export emailed with a 24 h link (S4). Export needs file storage, which no container provides. | PRD AC-10.4, AC-10.13; Scenarios S4–S7 | Module `account` with `deletion_requests` and `export_jobs`; export files in Supabase Storage (private bucket, signed URL 24 h). Backups keep deleted data for 30 days: state this in the privacy policy. |
| SA-13 | Medium | **Role-play is outside the job pipeline.** `POST /api/roleplays/{id}/turns` needs a live model reply per turn (latency, no polling), masking per turn, a persona output filter (R3) and the 6-turn cap (AC-09.2). | API › Journal / role-play | Specify role-play in its own spec: synchronous streamed turns on Haiku, masking on each learner turn, feedback at finish as a normal job. |
| SA-14 | Medium | **Pre-checks missing from the pipeline.** Before any AI call the PRD requires: under 4 words → no call (AC-02.6, M2); over 1,500 chars → blocked (M3); mostly Vietnamese → no review (AC-02.5 second entry, M6); code blocks and traces excluded and masked as `[CODE]` (M4); journal reviews first 250 words (J2). | AI pipeline steps 1–5 | Add a step 0 "gate" with these rules, all deterministic and unit-tested, with the masking rules. |
| SA-15 | Medium | **"Today" and streaks need a day boundary rule.** AC-01.8, T1 and X7: the day ends at 04:00 in the learner's home time zone; `sessions.date` has no stated rule. | Data model `sessions` | One helper `learnerDay(userTz, now)` used by sessions, streaks, reminders and journal dates. |
| SA-16 | Low | **Metrics need events.** The North Star and the PRD metric table are computable from `ai_feedback`, `issues` and `sessions`, but "rewrite completion" and "disputed removed from stats" (AC-03.5) need clear status rules. | PRD Goals | Define each metric as a SQL view in the `progress` spec. |
| SA-17 | Low | **Error codes are not listed.** One shape is defined, codes are not. | API › Errors | List codes (`budget_exceeded`, `masking_failed`, `too_short`, `too_long`, `not_english`, `link_expired`, `rate_limited`) and map each to its copy key in UX writing. |

## 3. DevOps / Platform findings

| # | Sev | Finding | Evidence | Recommendation |
| --- | --- | --- | --- | --- |
| DO-1 | High | **Function region vs database region.** New Vercel projects run functions in `iad1` (Washington, D.C.); Hobby allows a single region. A Supabase project near the learner (e.g. Singapore) plus functions in the US adds a trans-Pacific round trip to every query, which threatens NFR-01 (p95 < 300 ms). | [Vercel function regions][vercel-region] | Pick one region for both, close to Vietnam (Supabase and Vercel both offer Singapore, verify at setup). Set `regions` in `vercel.json` in P0. |
| DO-2 | High | **Preview deployments share production.** "Preview per PR on Vercel" with no separate database means previews either use prod data and the prod Anthropic key, or fail. Supabase branching is a paid feature. | System design › Environments | Two Supabase projects: `prod` and `staging` (shared by previews). Separate Anthropic, Resend and cron secrets per Vercel environment; a low Anthropic spend limit on the staging key. Add preview URLs to the Supabase Auth redirect allowlist. |
| DO-3 | High | **Nightly backup will not connect from GitHub Actions as drafted.** Supabase direct connections resolve to IPv6; GitHub-hosted runners are IPv4. The shared pooler (Supavisor) is IPv4. | [Supabase IPv4/IPv6][sb-ipv6]; ADR-002 | Backup job uses the **session pooler** connection string, a `pg_dump` matching the server's Postgres major, encrypts with `age` before upload, keeps 30 copies via a bucket lifecycle rule. Upload to S3 through GitHub OIDC (the ship-it-safely pattern) so no long-lived AWS keys are stored. Write the quarterly restore runbook. |
| DO-4 | High | **Supabase default email cannot send sign-in links.** The built-in SMTP only delivers to project team members and is capped at about 2 messages per hour. | [Supabase custom SMTP][sb-smtp] | Configure Resend as custom SMTP for Supabase Auth in P0, on a verified domain with SPF, DKIM and DMARC. Add the Resend bounce webhook (needed for K1), which the API list does not have yet. |
| DO-5 | High | **Rate limits have no store.** "10 requests/min/IP on `/r/*`" and A4 (5 links/hour per email and per IP) need shared state; serverless instances do not share memory. | System design › Security; Scenarios A4 | A Postgres `rate_limits` table with a fixed window (enough at this scale), or a free Redis tier. Same response either way (A4, A7: no enumeration). |
| DO-6 | Medium | **Keep-alive.** Free Supabase projects pause after 7 days without enough database activity. With one learner, a week off means the app is down when they come back (T2, T3). | [Supabase project pausing][sb-pause]; ADR-002 | The daily trigger from ADR-008 runs a trivial query; alert if it fails. |
| DO-7 | Medium | **Observability has no dead-man switch.** Alerts cover AI failure rate, AI spend and backup failure, but nobody is told when the sweep, outbox or reminder jobs stop running, and the "daily AI cost check" has no owner or channel. | System design › Monitoring, Alerts | Each scheduled job pings a heartbeat monitor; alerts go to one email. Sentry: `sendDefaultPii: false`, scrub request bodies in `beforeSend`, never log `masked_text` or `original_text` (NFR-05). |
| DO-8 | Medium | **CI lacks the PRD security gates.** PRD › Security gates: "scans in CI on every PR". The CI list has lint, typecheck, tests, migration check and Playwright only. | PRD › Team; System design › CI/CD | Add dependency audit (Dependabot), secret scanning (gitleaks), CodeQL; pin third-party actions to full commit SHAs, explicit `permissions:` per job, `step-security/harden-runner` first (sis-team `devops-engineer` standards). |
| DO-9 | Medium | **Migrations have no owner step.** "Merge to `main` deploys" via Vercel, but nothing runs Drizzle migrations or the content seed before the new code serves traffic. | System design › Migrations | A GitHub Actions job runs `drizzle-kit migrate` then the idempotent seed against `prod`, gated on the protected `production` environment, before promoting the Vercel deployment. Expand-then-contract for breaking changes. RLS policies live in migrations. |
| DO-10 | Low | **Platform config is click-ops.** Vercel, Supabase, Resend and DNS settings live in dashboards and drift. | — | Keep `supabase/config.toml` and `vercel.json` in Git; document the rest in a setup runbook. Terraform only when the P4 AWS port starts (reuse ship-it-safely). |
| DO-11 | Low | **Prompt evals in CI cost money and are noisy.** "Run on every prompt change" calls Claude with 50 messages. | System design › Testing | Run only on PRs that touch `prompts/`, with the staging key, report pass rate with a threshold rather than exact output. |
| DO-12 | Low | **Runbook set not listed.** | — | Runbooks for: restore from backup, rotate a secret, AI budget reached, provider outage, leaked review link, unpause the database, account deletion job failed. |

## 4. Gaps against PRD and scenarios

| Requirement / scenario | Covered by drafts? | Finding |
| --- | --- | --- |
| NFR-02, X2 (survives closed tab) | Yes | ADR-003; needs SA-1, SA-5 to be true in practice |
| X3 (no budget charge on failure), X4 | Partly | SA-6 |
| X5 (off-format output: one retry) | Partly | Drafts retry only 429/5xx; add one retry on schema failure |
| X1 (offline autosave), X6 (two devices) | No | Client-side drafts in local storage; `updated_at` per row, last write wins |
| X12 (silent session refresh) | No | Part of the F-12 spec |
| X14 (prompt injection) | Yes | Delimiters, no tools, schema output |
| AC-02.3, M10, M12, M15 | Partly | SA-3 |
| AC-02.5 (second), AC-02.6, M2–M4, M6, J2 | No | SA-14 |
| AC-02.6, M13 (24 h reuse) | Partly | SA-7 |
| AC-10.1, AC-10.12, A1, A3 | Partly | SA-4 |
| AC-10.9, A4, A7 | Partly | DO-5; waitlist email and allowlist table missing (SA-8) |
| AC-10.10 (sign out everywhere, 30-day idle) | No | Verify Supabase session settings in the F-12 spec |
| AC-10.13, S4–S7, J5 | No | SA-12 |
| AC-01.7, T7, T8 | No | Reminder job + one-click unsubscribe token; depends on SA-1 |
| AC-01.8, T1, X7 | No | SA-15 |
| AC-14.x, G1–G7 | No | SA-8, SA-11 |
| K1 (bounce) | No | DO-4 |
| K7 (teacher verdict wins) | Yes | `comments.teacher_verdict` |
| N6 (notes encrypted) | Unclear | Decide: provider at-rest encryption only, or app-level encryption for notebook and original text |
| NFR-01 | At risk | DO-1 |
| NFR-06 | At risk | SA-1 (Pro plan), DO-2 (second project stays free) |
| NFR-07 | Partly | DO-3, DO-6 |

## 5. Candidate ADRs

IDs are proposals; assign them for real only when each file is created in `docs/adr/` (next free ID today: ADR-008).

| ID | Decision to make | Options | Leaning | Blocks |
| --- | --- | --- | --- | --- |
| ADR-008 | Trigger for background jobs on a zero-cost plan | (a) Supabase `pg_cron` + `pg_net` → `/api/cron/*`; (b) GitHub Actions `schedule`; (c) Vercel Queues or QStash; (d) Vercel Pro | (a) for the sweep, `waitUntil` for the fast path; verify `pg_cron`/`pg_net` on the free plan at P0 | P0 |
| ADR-009 | How the app enforces per-user data access | (a) RLS through a `withUser` transaction wrapper; (b) app-level checks, RLS deny-all backstop; (c) Supabase client instead of Drizzle | (a) | P0 |
| ADR-010 | Masking rule sets (supersedes ADR-006) | Rule sets as versioned files vs in database | Files in Git (ADR-007), `learned_masks` in DB | P2 |
| ADR-011 | Environments and secrets | One Supabase project vs prod + staging | prod + staging, keys per Vercel environment | P0 |
| ADR-012 | Region | Singapore for both vs defaults | One region close to the learner | P0 |
| (amend ADR-004) | Long-lived report links (F-17) | Extend ADR-004 vs new ADR | New short ADR, same token rules | P3 |

### 5.1 Update: free-only platform, backend on Lambda (CY, Nov 1, 2026)

CY's answers: **no paid plan; free first, Cloudflare or AWS or both**, then **use Lambda for the backend**. The candidate IDs above are replaced by these ADR files. ADR-008, 009 and 012 were **accepted by CY on 2026-11-02**; ADR-010, 011 and 014 stay *Proposed*.

| ADR | Decision | Supersedes (draft) | Findings it closes |
| --- | --- | --- | --- |
| [ADR-008](../../adr/ADR-008-edge-and-lambda-platform.md) | Next.js static export on Cloudflare; thin proxy Worker for `/api/*`, `/r/*` → FastAPI on one Lambda (Lambda Web Adapter, arm64, `ap-southeast-1`); OpenAPI-generated TS types; Terraform + GitHub OIDC; SSM Parameter Store | ADR-001 | SA-1, DO-1, DO-2, DO-10 |
| [ADR-009](../../adr/ADR-009-database-postgres.md) | Supabase Postgres Free (Singapore) via the transaction pooler, SQLAlchemy 2 + Alembic; app-level authorization, RLS deny-all backstop; nightly `pg_dump` → `age` → S3 | refines ADR-002 | SA-2, DO-3, DO-6 |
| [ADR-010](../../adr/ADR-010-jobs-sqs-scheduler.md) | SQS + DLQ → worker Lambda; EventBridge Scheduler every 5 min and daily | ADR-003 | SA-1, SA-5, SA-6, DO-7 |
| [ADR-011](../../adr/ADR-011-email-aws-ses.md) | Amazon SES from the worker Lambda role (no stored key), bounces via SNS | — | DO-4, K1 |
| [ADR-012](../../adr/ADR-012-auth-email-link.md) | Own email-link sign-in with a confirm page; limits in Postgres + Cloudflare WAF | — | SA-4, DO-5 |

Also: [ADR-014](../../adr/ADR-014-chat-assistant-copilotkit.md) records how a CopilotKit chat assistant fits later (self-hosted Node runtime Lambda → FastAPI AG-UI endpoint); deferred until a chat CR exists, since chat is not in the PRD.

Still open: masking rule sets (old candidate ADR-010, now **ADR-013**, supersedes ADR-006), long-lived report links (F-17).

**Combined shape:** Cloudflare is the front door (DNS, static SPA, proxy Worker, WAF rule). AWS runs all backend work (API and worker Lambdas, SQS, EventBridge Scheduler, SES, SSM, S3 backups, CloudWatch). Supabase is only the Postgres database. Expected monthly cost: USD 0 for Cloudflare and the AWS always-free services, a few cents for SES, about USD 1 for Anthropic (system design estimate), plus a domain.

**Request path:** browser → Cloudflare (static SPA, or proxy Worker adds `X-Origin-Auth`) → Lambda function URL → Supabase pooler. **Job path:** API → `ai-jobs` SQS → worker Lambda → Claude → Postgres; EventBridge Scheduler → worker for sweeps.

**New risks this brings:**

| # | Sev | Risk | Mitigation |
| --- | --- | --- | --- |
| FR-1 | High | Python Lambda cold starts (FastAPI, SQLAlchemy, Pydantic) with a single learner can push non-AI p95 over 300 ms (NFR-01) | Lazy imports (Anthropic SDK only in the worker), arm64, warm-up ping every 5 min in the session window; measure in P0; SnapStart is billed for Python |
| FR-2 | Medium | Function URL is public; only the proxy secret header protects it | Reject requests without the header; rotate the secret; a CloudWatch alarm on 4xx spikes |
| FR-3 | Medium | No RLS guard on the app role (ADR-009) | `userId` required by every repo function; cross-user integration tests; review checklist |
| FR-4 | Medium | AWS accounts created after 15 Jul 2025 must upgrade to pay-as-you-go after 6 months; always-free services stay free | Check the account age; AWS Budgets alert at USD 1 |
| FR-5 | Medium | Three vendors (Cloudflare, AWS, Supabase) to configure and monitor | Terraform for AWS (and the Cloudflare provider for DNS and the Worker if wanted); one setup runbook |
| FR-6 | Medium | SES sandbox: production access must be requested before real users get email | Request in P0 week 1 |
| FR-7 | Low | Supabase Free: 500 MB database, pause after 7 idle days | Daily keep-alive from EventBridge; alarm on keep-alive failure |
| FR-8 | Low | Static export: no SSR, cookies, headers or Server Actions in Next.js (ADR-008); first load under 200 KB JS (X9) | Auth and headers live in FastAPI and the proxy Worker; route-level code splitting; bundle-size check in CI |
| FR-9 | Medium | Two languages; API types cross only through OpenAPI | Generate TS types from FastAPI's OpenAPI in CI and fail on drift |

### 5.2 Priority: local first (CY, Nov 1, 2026)

The app must run end to end on a laptop before any deploy work; CI comes next; cloud setup (§6) waits. ADR-008…012 describe the deploy target only. To keep local work unblocked, every cloud piece sits behind an interface with a local stand-in:

| Cloud piece (ADR) | Local stand-in |
| --- | --- |
| API Lambda + proxy Worker (ADR-008) | The same FastAPI app on `uvicorn --reload`; `next dev` with a dev-only rewrite of `/api` and `/r` to it |
| Supabase Postgres (ADR-009) | Docker Postgres (same major version), Drizzle migrations and seed |
| SQS + worker Lambda (ADR-010) | An in-process queue adapter (asyncio task) calling the same Python handler |
| EventBridge Scheduler (ADR-010) | `make sweep` (or APScheduler in dev) calling the same sweep handlers |
| SES (ADR-011) | Mailpit (local SMTP inbox) behind the same mail adapter |
| Claude API | Real key from `.env.local`, or a recorded-response fake for tests |

CI first runs what runs locally: ruff, mypy and pytest (with a Postgres service container) for the API; ESLint, `tsc` and the OpenAPI type-drift check for the web app; Playwright smoke later. Cloud items in §6 (AWS bootstrap, Budgets alert, SES sandbox exit, Cloudflare) are deferred until the app works locally.

## 6. What CY needs to do by hand (checkpoint)

> Updated for ADR-008…012: AWS bootstrap (Terraform state bucket, GitHub OIDC deploy role; ship-it-safely pattern), SES domain identity and sandbox exit request, SSM parameters per env (`ANTHROPIC_API_KEY`, `DATABASE_URL` pooler string, `ORIGIN_AUTH_SECRET`), Budgets alert; two Supabase projects in Singapore; Cloudflare zone, the proxy Worker's secret, a WAF rate-limit rule; backup `age` key offline. The list below is the original one for the Vercel drafts.

- Choose and record the region for Supabase and Vercel (ADR-012).
- Create two Supabase projects, a Resend domain with SPF/DKIM/DMARC, and an S3 or R2 bucket with a 30-copy lifecycle.
- Set secrets per environment in Vercel and GitHub (`ANTHROPIC_API_KEY`, `DATABASE_URL` pooler string, `SUPABASE_SERVICE_ROLE_KEY`, `RESEND_API_KEY`, `CRON_SECRET`, backup `age` public key); keep the `age` private key offline.
- Set an Anthropic console spend limit per key.

## 7. Open questions

1. ~~Is a paid plan acceptable later?~~ Answered Nov 1, 2026: no; free first on Cloudflare and/or AWS, backend on Lambda (see §5.1).
2. N6: is provider at-rest encryption enough for notebook notes and opted-in original text, or is app-level encryption required?
3. Should cached AI results ever be shared across users (cost) or stay per user (privacy)?
4. Where does CY want the P4 AWS port to start: `sharing` first, or the AI worker first?

## Sources

- [Vercel — Cron jobs usage and pricing][vercel-cron] (Hobby: once per day, ±59 min)
- [Vercel — Configuring regions for functions][vercel-region] (default `iad1`, Hobby single region)
- [Supabase — Project pausing][sb-pause] (inactive after 7 days)
- [Supabase — IPv4 and IPv6 compatibility][sb-ipv6] (direct connection IPv6, shared pooler IPv4)
- [Supabase — Custom SMTP][sb-smtp] (default server: team members only, ~2 messages/hour)
- [Supabase — Email templates][sb-templates] (prefetching consumes links; confirm page or OTP)
- Repo: `docs/product/prd.md`, `docs/product/feature-registry.md`, `docs/product/scenarios.md`, `docs/content/content-pack.md`, `docs/_meta/import-notes.md` (D7)
- Review lenses: `brain/devops/terraform/repos/ship-it-safely/plugins/sis-team/agents/solution-architect.md`, `devops-engineer.md`

[vercel-cron]: https://vercel.com/docs/cron-jobs/usage-and-pricing
[vercel-region]: https://vercel.com/docs/functions/configuring-functions/region
[sb-pause]: https://supabase.com/docs/guides/platform/free-project-pausing
[sb-ipv6]: https://supabase.com/docs/guides/troubleshooting/supabase--your-network-ipv4-and-ipv6-compatibility-cHe3BP
[sb-smtp]: https://supabase.com/docs/guides/auth/auth-smtp
[sb-templates]: https://supabase.com/docs/guides/auth/auth-email-templates

## Change log

| Date | Change |
| --- | --- |
| 2026-11-01 | First review of the three Phase 2 drafts (exports of 2026-10-31) |
| 2026-11-01 | §5.1 added: free-only constraint, ADR-008…012 proposed on Cloudflare + AWS |
| 2026-11-01 | §5.1 revised: backend on Lambda, SQS, EventBridge; database back to Supabase Postgres |
| 2026-11-01 | §5.2 added: local first, then CI; cloud setup deferred |
| 2026-11-02 | Stack revised (CY): Next.js static export + FastAPI; ADR-014 CopilotKit chat recorded as deferred |
