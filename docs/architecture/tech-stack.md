---
title: Tech stack
type: architecture
status: In progress
owner: Tech Lead
related: [ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-014, ADR-015]
updated: 2026-12-18
---

# Tech stack

One row per choice. The reason lives in the ADR; exact versions live in the lockfiles and `mise.toml`.

| Layer | Choice | Decision | State |
| --- | --- | --- | --- |
| Web framework | Next.js App Router, static export, TypeScript strict | ADR-008 | Built |
| Styling | CSS custom properties (DS tokens) + CSS Modules | ADR-015 D5 | Built |
| Server state | TanStack Query | ADR-015 D5 | Built |
| API client | `openapi-typescript` + `openapi-fetch` | ADR-008 | Built |
| PWA | Web app manifest; service worker later | ADR-015 D5 | Manifest built |
| API | FastAPI, Pydantic v2, Python 3.13 | ADR-008 | Built |
| Data access | SQLAlchemy 2 (sync) + psycopg 3, Alembic | ADR-009, ADR-015 D6 | Built |
| Database | Postgres 17 (Supabase Free in production, local Postgres in dev) | ADR-009 | Local built |
| Auth | Own email-link sign-in, server-side sessions | ADR-012 | Built |
| Email | SMTP to Mailpit locally; Amazon SES | ADR-011 (Proposed) | Local built |
| Jobs | Outbox + CLI; SQS, worker Lambda, EventBridge Scheduler | ADR-010 | Outbox, CLI, SQS adapter and `/events` built |
| Hosting | Cloudflare static assets + Worker; AWS Lambda arm64 (Web Adapter), `ap-southeast-1` | ADR-008, SPEC-008 | Worker and API image built, run locally |
| IaC | Terraform + GitHub OIDC | ADR-008 | Planned |
| AI | Model API behind masking; chat assistant with CopilotKit later | P2 spec; ADR-014 (Proposed) | Planned |
| Package managers | uv (Python), pnpm (Node) | ADR-015 D1 | Built |
| Lint and types | ruff, mypy strict, import-linter; ESLint, stylelint, tsc strict | SPEC-001 | Built |
| Tests | pytest, hypothesis; Vitest, Testing Library; Playwright + axe | SPEC-001 | Built |
| CI | GitHub Actions, one workflow: lint, types, tests, build, API image | SPEC-001, SPEC-008 | Built |
| Deploy | `make release`, `deploy`, `smoke`, `rollback` on a local staging-shaped target | SPEC-008 | Local built |
| Agent tooling | efd-team agents, skills, guard and lint hooks, Playwright MCP | `CLAUDE.md` | Built |
