---
title: ADR log
type: meta
status: Active
updated: 2026-12-18
---

# ADR log

Each decision lives at `docs/adr/ADR-0xx-<slug>.md` (rule from [`adrs.md`](adrs.md)). An accepted ADR is never edited; a change is a new ADR that supersedes it. Template: [`../_templates/adr.md`](../_templates/adr.md).

[`adrs.md`](adrs.md) is the parked draft batch ADR-001…007 mirrored from claude.ai, all *Proposed*. When an ADR is accepted, move it into its own file and add a row below. Next free ID: **ADR-017**. ADR-013 is reserved for masking rule sets (supersedes ADR-006).

| ID | Decision | Status | Supersedes | File |
| --- | --- | --- | --- | --- |
| ADR-008 | Next.js static export on Cloudflare, FastAPI on AWS Lambda | Accepted (2026-11-02) | ADR-001 (draft) | [ADR-008](ADR-008-edge-and-lambda-platform.md) |
| ADR-009 | Supabase Postgres via the pooler, SQLAlchemy, app-level authorization | Accepted (2026-11-02) | ADR-002 (draft) | [ADR-009](ADR-009-database-postgres.md) |
| ADR-010 | Background jobs on SQS, worker Lambda, EventBridge Scheduler | Accepted (2026-12-18) | ADR-003 (draft) | [ADR-010](ADR-010-jobs-sqs-scheduler.md) |
| ADR-011 | Transactional email through Amazon SES | Proposed | — | [ADR-011](ADR-011-email-aws-ses.md) |
| ADR-012 | Own email-link sign-in with a confirm page | Accepted (2026-11-02) | — | [ADR-012](ADR-012-auth-email-link.md) |
| ADR-014 | Chat assistant later with CopilotKit (deferred until a chat CR) | Proposed | — | [ADR-014](ADR-014-chat-assistant-copilotkit.md) |
| ADR-015 | P0 application conventions: monorepo, same-origin local run, CSRF, email outbox, web client | Accepted (2026-11-28) | — | [ADR-015](ADR-015-p0-app-conventions.md) |
| ADR-016 | Study session state on the server, FSRS scheduling in the API | Accepted (2026-11-28) | ADR-005 (draft) | [ADR-016](ADR-016-study-session-and-fsrs.md) |
