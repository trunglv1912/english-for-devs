---
id: SPEC-008
title: Local deploy pipeline — tech spec
type: spec
status: In review
owner: Tech Lead
reviewers: [CY]
related: [ADR-008, ADR-009, ADR-010, ADR-012, NFR-01, NFR-05, NFR-08, SPEC-001, SPEC-007]
updated: 2026-12-18
---

# SPEC-008 Local deploy pipeline — tech spec

## Summary

A deploy pipeline that runs on the developer's machine before any cloud account is used: build the release
artifacts once per commit, then migrate, deploy, smoke test and roll back a staging-shaped stack in Docker.
The artifacts and steps are the ones the later cloud pipeline promotes (ADR-008), so CI only adds the
targets. Order of work stays local first, then CI, cloud last (CY, 2026-11-01; asked again 2026-12-18).

## Scope

| In scope | Out of scope |
| --- | --- |
| API image packaged for Lambda (Web Adapter), arm64 or host arch | Pushing images, ECR, Lambda, Terraform |
| Edge Worker: static assets, `/api/*` proxy, security headers | `wrangler deploy`, Cloudflare account, DNS |
| `make release`, `deploy`, `smoke`, `rollback`, `undeploy` for target `local` | Targets `staging`, `production` (next spec, run by CI with OIDC) |
| Local target with `APP_ENV=staging` guards, TLS, generated secrets | Content-Security-Policy (needs an audit of the static export) |
| Scheduler stand-in for `remind` every 15 minutes (SPEC-007) | SQS, EventBridge Scheduler (ADR-010 Proposed) |
| CI: build the image, lint and test the Worker | Running the deployed stack in CI |

## Design

### D1 Build once per commit

`make release` refuses a dirty tree, then writes, keyed by the short SHA:

| Artifact | Where |
| --- | --- |
| API image | `efd-api:<sha>` in the local Docker store; `PLATFORM=linux/arm64` builds the Lambda arch |
| Web export | `.deploy/artifacts/<sha>/web.tar.gz` (`pnpm build` of `apps/web`) |
| Manifest | `.deploy/artifacts/<sha>/manifest.json`: SHA, image ID, platform, web SHA-256, build time |

Deploy and rollback only use artifacts that exist; they never build. `.deploy/` is git-ignored.

### D2 API image (`infra/api/Dockerfile`)

- Multi-stage on `python:3.13-slim` pinned by digest; `uv sync --frozen --no-dev`; non-root user.
- Lambda Web Adapter copied from `public.ecr.aws/awsguru/aws-lambda-adapter` (pinned by digest) into
  `/opt/extensions`; it is inert outside Lambda, so the same image runs in Docker and on Lambda.
- `PORT=8080`, `AWS_LWA_INVOKE_MODE=response_stream`; `CMD` runs `uvicorn app.main:app` on `0.0.0.0:8080`.
- Ships `alembic.ini`, `migrations/` and the content pack at `/srv/content` (`CONTENT_DIR`) so migrate and seed run from the
  artifact itself.

### D3 Edge Worker (`infra/edge/`)

- Wrangler config with `assets.directory` pointing at the unpacked web export and `run_worker_first` for
  `/api/*` only (the token pages `/auth/confirm/` and `/reminder/` are static, ADR-008).
- `/api/*`: forwards to `API_ORIGIN`; drops any inbound `X-Origin-Auth` and `X-Client-IP`, then sets
  `X-Origin-Auth` from the secret `ORIGIN_AUTH` and `X-Client-IP` from `CF-Connecting-IP`
  (`app/core/security.py`).
- Every response: `Referrer-Policy: no-referrer`, `Strict-Transport-Security`, `X-Content-Type-Options:
  nosniff`, `X-Frame-Options: DENY`, `Permissions-Policy` (reminders runbook deploy note).
- Locally run by `wrangler dev` on `https://localhost:8443` with the local CA certificate; secrets come from
  a generated `.dev.vars`. Unit tests (Vitest) cover the header and proxy rules.

### D4 Target `local`

Compose project `efd-local` (`infra/local/compose.yaml`), separate from the dev stack so both can run:

| Service | Role | Port (127.0.0.1) |
| --- | --- | --- |
| `postgres` | Postgres 17 (same pinned image), own volume | 55432 |
| `mailpit` | SMTP with required STARTTLS (local CA), web UI | 11025, 18025 |
| `api` | `efd-api:${SHA}` with `APP_ENV=staging` | 18080 |
| `scheduler` | Same image, `python -m app.cli remind` every 900 s | none |
| edge (host) | `wrangler dev`, the only public entry | 8443 |

- `APP_ENV=staging` keeps every production guard of `Settings.refuse_unsafe_config` on (https origin,
  secure cookie, STARTTLS, 32+ character secrets) while draft content stays visible (BR-14).
- First deploy generates `.deploy/local/secrets.env` (mode 600: `AUTH_HASH_KEY`, `REMINDER_LINK_KEY`,
  `TRUST_PROXY_SECRET`) with `openssl rand`, and a local CA plus a `localhost` certificate in
  `.deploy/local/tls/`. Values are never printed. The API trusts the CA through `SSL_CERT_FILE`.

### D5 Commands

| Command | Does |
| --- | --- |
| `make release` | D1 |
| `make deploy [SHA=…]` | Preflight (artifacts exist) → start Postgres and Mailpit → `alembic upgrade head` and `cli seed` from the image → start `api` and `scheduler` → unpack web, restart the edge → smoke → record the SHA in `.deploy/local/history` |
| `make smoke` | Through the edge: `/api/health` 200, `/` 200, `/auth/confirm/` has `Referrer-Policy: no-referrer`, HSTS present, `/api/*` without the edge (port 18080) does not trust `X-Client-IP` |
| `make rollback` | Deploys the SHA before the current one in the history; no down-migration |
| `make undeploy [CLEAN=1]` | Stops the target; `CLEAN=1` also drops volumes, secrets and certificates |

Scripts live in `scripts/deploy/`, take the target as their first argument and refuse any target but
`local` until the cloud spec lands. None of them call a cloud API.

### D6 Migrations and rollback

Migrations are forward only and run before the API switches (ADR-009 follow-up). A rollback is safe only
when the older code works on the newer schema, which `docs/runbooks/database-migrations.md` already requires
(expand, then contract in a later release).

### D7 CI

`ci.yml` gains `edge` (eslint, tsc, Vitest for `infra/edge`) and `image` (build `infra/api/Dockerfile` for
`linux/amd64`, no push, then run the image's `python -m app.cli --help`). No secrets, `contents: read`.

## Verification

1. `make release` on a clean tree, then `make deploy`, `make smoke`: all green.
2. Sign in through `https://localhost:8443` (curl with the local CA), link from Mailpit over STARTTLS.
3. A second commit, `make release && make deploy`, then `make rollback` returns to the first SHA, smoke green.
4. `make undeploy CLEAN=1` leaves no container, volume or `.deploy/local/` state.
5. `make check` passes; CI `edge` and `image` are green.

## Open questions

| # | Question | Default until answered |
| --- | --- | --- |
| Q1 | Staging host names and the Cloudflare and AWS accounts | Next spec; CY creates the accounts |
| Q2 | CSP for the static export | Follow-up after an inline-script audit |

## Change log

| Date | Change |
| --- | --- |
| 2026-12-18 | First version, requested by CY ("scripts or a deploy pipeline locally first") |
