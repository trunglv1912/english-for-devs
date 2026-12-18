---
id: SPEC-001
title: Repo layout, local stack and CI — tech spec
type: spec
status: In progress
owner: Tech Lead
reviewers: [CY]
related: [ADR-008, ADR-009, ADR-012, ADR-015, NFR-01, NFR-03, NFR-04, NFR-08, SPEC-002]
updated: 2026-12-18
---

# SPEC-001 Repo layout, local stack and CI — tech spec

## Summary

Sets up the monorepo for roadmap phase P0: a FastAPI app and a Next.js static-export app in one repository,
a local stack that runs end to end without any cloud account, one `make check` entry point, and a GitHub
Actions pipeline. Order of work is local first, then CI, deploy last (CY, 2026-11-01), so nothing here
deploys.

## Scope

| In scope | Out of scope |
| --- | --- |
| Folder layout and path ownership | Terraform, Cloudflare, Lambda, SES, SQS (after the P0 gate) |
| Local Postgres 17 and Mailpit (`compose.yaml`) | Staging and production environments |
| `Makefile`, `mise.toml`, pre-commit | Backups (needs the hosted database) |
| CI: lint, types, tests, build, contract drift | Deploy workflows |
| Release: tag and changelog (release-please), Dependabot | |

**P0 gate (PRD roadmap):** sign-in works, seed content loads, CI green.

## Layout

```
apps/
  api/                 FastAPI app (backend-dev)
    app/
      main.py          app factory, middleware, router mount, optional static mount (ADR-015 D2)
      core/            settings, db session, security (tokens, cookies, CSRF), errors, logging
      modules/<name>/  router.py, service.py, repo.py, schemas.py, models.py
      adapters/        one folder per provider behind the ports in core/ports.py (smtp, system, memory)
      models.py        model registry for Alembic
      cli.py           seed, export-openapi, drain-outbox, cleanup, purge, allowlist
    migrations/        Alembic
    tests/
    openapi.json       generated, committed; the web client builds from it
    pyproject.toml, uv.lock, .env.example
  web/                 Next.js static export (frontend-dev)
    src/app/           routes, manifest.ts, not-found and error pages
    src/features/      one folder per feature; others import it only through its index.ts (shell holds the
                       signed-in page, session gate and route guard)
    src/components/    shared components (Brand, AppShell, Button, Field, …)
    src/styles/tokens.css
    src/copy/en.json
    src/platform/      api (generated schema.d.ts + client), product name, effects
    public/            icons
tests/e2e/             Playwright specs by scenario ID (frontend-dev)
content/               seed pack: pack/ (JSON), tools/ (build, validate), review/ (orchestrator)
design/                canvas export (never edited)
docs/                  specs, ADRs, runbooks (orchestrator); mirrors (never edited)
compose.yaml, Makefile, mise.toml, .github/, scripts/   (devops-engineer)
.claude/               efd-team agents, skills, guard hook (orchestrator)
```

## Local stack

| Service | How | Port | Notes |
| --- | --- | --- | --- |
| Postgres 17 | `compose.yaml` (`postgres:17-alpine`, pinned digest) | 127.0.0.1:5432 | Databases `efd`, `efd_test`; extension `citext`. Any Postgres 16+ reachable through `DATABASE_URL` also works (machines without Docker) |
| Mailpit | `compose.yaml` (`axllent/mailpit`, pinned digest) | SMTP 127.0.0.1:1025, UI/API 127.0.0.1:8025 | Stand-in for SES (ADR-011); e2e reads sign-in links from its API |
| API | `uv run uvicorn app.main:app --reload` | 127.0.0.1:8000 | Runs migrations on `make up`, not on import |
| Web (dev) | `pnpm dev` | 127.0.0.1:3000 | Proxies `/api/*` to the API (dev-only rewrite) |
| Preview | `make preview`: build the export, API serves it (`WEB_DIST=apps/web/out`) | 127.0.0.1:8000 | Same origin as production; what e2e tests |

Jobs (ADR-010 is still *Proposed*): P0 runs the outbox drain in-process after commit and exposes the same
function through `python -m app.cli`. Scheduled work (session clean-up, account purge) is a CLI command a
scheduler will call later.

### Environment variables (API)

| Name | Local default | Meaning |
| --- | --- | --- |
| `APP_ENV` | none: required (`.env.example` sets `local`; the dev scripts and `make openapi` fall back to `local` only when `apps/api/.env` is missing) | `local`, `test`, `staging`, `production` |
| `DATABASE_URL` | `postgresql+psycopg://efd:efd@127.0.0.1:5432/efd` | SQLAlchemy URL |
| `APP_ORIGIN` | `http://127.0.0.1:3000` | The one allowed origin (CSRF check, links in email) |
| `SMTP_HOST`, `SMTP_PORT` | `127.0.0.1`, `1025` | Mail sink |
| `MAIL_FROM` | `hello@example.com` | Sender address |
| `SESSION_COOKIE_SECURE` | `false` locally; must be `true` outside `local`/`test` | Cookie flag |
| `TRUST_PROXY_SECRET` | empty | When set, `X-Client-IP` from the edge is trusted only with a matching `X-Origin-Auth` (ADR-008); ≥ 32 characters, required outside `local`/`test` |
| `SMTP_STARTTLS`, `SMTP_USERNAME`, `SMTP_PASSWORD` | `false`, empty, empty | STARTTLS and login for the relay; STARTTLS is required outside `local`/`test` |
| `WEB_DIST` | empty | Folder of the static export to serve (never set on Lambda) |
| `CONTENT_DIR` | `content/pack` in the repo | Folder of the content pack that `seed` loads; a deploy bundle copies the pack and points this at it |
| `AUTH_HASH_KEY` | local default | Secret (never printed, like `TRUST_PROXY_SECRET` and `SMTP_PASSWORD`). Key for the rate-limit hashes; ≥ 32 characters and not the default outside `local`/`test` |
| `EMAIL_PROVIDER` | `smtp` | Adapter behind the `EmailSender` port (`smtp`, `memory`) |
| `PRODUCT_NAME` | `Clearline` | Value of `{product.name}` in emails |

Startup fails when `APP_ENV` is missing, and outside `local`/`test` if `SESSION_COOKIE_SECURE` is false,
`APP_ORIGIN` is not `https`, `WEB_DIST` is set, `EMAIL_PROVIDER` is not `smtp`, `SMTP_STARTTLS` is off,
`AUTH_HASH_KEY` or `TRUST_PROXY_SECRET` is short or default, or `PRODUCT_NAME` is not set explicitly. API docs
(`/api/docs`, `/api/openapi.json`) are served in `local`/`test` only.

## Make targets

| Target | Does |
| --- | --- |
| `make help` | Lists targets |
| `make setup` | `uv sync`, `pnpm install --frozen-lockfile`, Playwright browser check |
| `make up` / `make down` | Start/stop compose services, wait for health, `alembic upgrade head`, seed |
| `make seed` | Validate the content pack, load it (idempotent) |
| `make dev` | API and web dev servers |
| `make preview` | Build the export and serve it from the API |
| `make lint`, `make typecheck`, `make test` | Per-app linters, type checks, unit tests |
| `make openapi` | Regenerate `apps/api/openapi.json` and `apps/web/src/platform/api/schema.d.ts` |
| `make check` | `lint` + `typecheck` + `test` + web build + OpenAPI drift (`git diff --exit-code`) |
| `make e2e` | Playwright against `make preview` at 390 px and 1280 px |

No deploy targets, ever.

## Deterministic checks

A mistake an agent or a person can repeat becomes a check, not a sentence in a prompt (CY, 2026-11-28).
All run in `make lint` and in the Claude `PostToolUse` hook on the edited file.

| Rule | Tool | Owner |
| --- | --- | --- |
| No comments in product code, except tool directives and lines starting `WHY:` | `scripts/lint/no_comments.py` | devops-engineer |
| The product name literal appears only in config (`PRODUCT_NAME`, `product.ts`) | `scripts/lint/product_name.py` | devops-engineer |
| Conventional Commit subject | `scripts/lint/commit_msg.py` (pre-commit `commit-msg`) | devops-engineer |
| API modules import each other only through `service` and `schemas`; `core` imports no module | import-linter + `tests/test_boundaries.py` | backend-dev |
| Strict types | `mypy --strict`; `tsc` strict + `noUncheckedIndexedAccess` | both |
| No commented-out code, no unused code, no `print` | ruff (`ERA`, `F`, `T20`, `S`, `B`, `UP`, `SIM`) | backend-dev |
| Web layers `app → features → components → platform`, imports only point down | ESLint `no-restricted-imports` per folder | frontend-dev |
| No `useEffect` / `useLayoutEffect` outside `src/platform/` | ESLint `no-restricted-imports` | frontend-dev |
| No string literals in JSX (copy keys only) | ESLint `react/jsx-no-literals` | frontend-dev |
| No colour literals outside `tokens.css` | stylelint `color-no-hex`, `color-named: never`, no `rgb()`/`hsl()` | frontend-dev |
| API types come only from the generated schema | ESLint ban on hand-written `fetch` outside `src/platform/api` | frontend-dev |

Verification on top of the checks: property-based tests (hypothesis) for email normalisation, tokens and
the rate-limit window; Playwright screenshots per screen and viewport in `tests/e2e/artifacts/` as the
review artifact.

## CI (`.github/workflows/ci.yml`)

One simple workflow (CY, 2026-11-28): lint, type check, test and build, on `pull_request` and on `push` to
`main`. `permissions: contents: read`. Concurrency cancels superseded runs. Third-party actions pinned to
commit SHAs.

| Job | Steps | Fails when |
| --- | --- | --- |
| `api` | uv sync (frozen) → ruff → mypy → pytest against a Postgres 17 service | Any step fails |
| `web` | pnpm install (frozen) → eslint → tsc → vitest → `next build` → OpenAPI and TS schema regenerate with an empty diff (ADR-008) | Any step fails |

Kept out of CI on purpose, run locally with `make e2e` and `make check`: Playwright end-to-end flows, the
content pack validator and the guard tests. Add an `e2e` job when the suite is stable and worth the minutes.
Plus the `repo` (lint scripts, `make lint-github`) and `commits` jobs. Release (`release.yml`, release-please)
and Dependabot (weekly, grouped minor and patch, 7-day cooldown, `uv`, `npm`, `docker-compose`,
`github-actions`): [CI/CD runbook](../runbooks/ci-cd.md).

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Not measurable before deploy. P0 keeps imports lazy-friendly (no work at import time) and adds a `/api/health` that does not touch the database, for the later warm-up ping |
| NFR-03, NFR-04 | `make e2e` runs at 390 and 1280 px with axe on every screen (local, before each PR) |
| NFR-08 security | Pinned actions, frozen lockfiles, least-privilege workflow permissions, guard hook, no secrets in the repo |

## Alternatives considered

See ADR-015 (D1 layout, D2 same-origin preview). Docker-only local stack was rejected as the single path
because some build machines have no Docker; `DATABASE_URL` and `SMTP_*` make the services replaceable.

## Risks and open questions

| # | Question | Owner | Due |
| --- | --- | --- | --- |
| Q1 | Supabase project runs Postgres 17; confirm the major version when the project is created, and match `compose.yaml` | CY | Before deploy |
| Q2 | Branch protection on `main` (require `ci`, no direct pushes) is a repo setting only the owner can turn on | CY | After the first green run |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-28 | Draft for the P0 build |
| 2026-11-28 | Release workflow and Dependabot details moved in scope; see the CI/CD runbook |
| 2026-12-18 | `CONTENT_DIR` setting; `content/content` → `content/pack`, `content/src` → `content/tools` (structure review H3, M4) |
