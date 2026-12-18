---
title: Local deploy pipeline — runbook
type: runbook
status: In progress
owner: Tech Lead
related: [SPEC-008, ADR-008, ADR-009, ADR-010, NFR-05, NFR-08]
last_tested: 2026-12-18
updated: 2026-12-18
---

# Local deploy pipeline — runbook

> Written for someone tired at 23:00. Never paste a secret, a sign-in link or a learner email into tickets, logs or chat.

## When to use

- **Trigger:** before a cloud deploy exists, to run a release the way staging will (SPEC-008); to rehearse a migration or a rollback.
- **Severity:** none; local only. Nothing here calls a cloud API.
- **Impact on the learner:** none.

## Pipeline

| Step | Command | Does |
| --- | --- | --- |
| Build | `make release` | Clean tree only. Builds `efd-api:<sha>` (`PLATFORM=linux/arm64` for the Lambda arch) and `.deploy/artifacts/<sha>/{web.tar.gz,manifest.json}`; `web.tar.gz` carries the `_headers` file |
| Deploy | `make deploy [SHA=<sha>]` | Postgres and Mailpit up, `alembic upgrade head` and `cli seed` from the image, `api` and `scheduler` up, web unpacked, edge restarted, smoke, SHA recorded in `.deploy/local/history` |
| Smoke | `make smoke` | Health and home page through the edge, `Referrer-Policy` and HSTS on `/auth/confirm/`, the API port ignores a forged `X-Client-IP` |
| Roll back | `make rollback` | Deploys the SHA before the current one; migrations stay (forward only) |
| Stop | `make undeploy [CLEAN=1]` | Stops everything; `CLEAN=1` also drops the volume, secrets, certificates and edge state. Release artifacts stay |

## The local target

| Part | Where (127.0.0.1) |
| --- | --- |
| Edge (`wrangler dev`, the entry point) | https://localhost:8443 |
| API container (`APP_ENV=staging`) | http://127.0.0.1:18080 |
| Postgres 17 | 55432 |
| Mailpit SMTP (STARTTLS required), UI | 11025, http://127.0.0.1:18025 |
| Scheduler | `cli remind` every 900 s, no port |

- Compose project `efd-local` (`infra/local/compose.yaml`); it runs beside the dev stack (`make up`).
- First deploy creates `.deploy/local/secrets.env` (mode 600) and a local CA plus a `localhost` certificate in `.deploy/local/tls/`. To open the app in a browser without a warning, trust `.deploy/local/tls/ca.crt` in the OS keychain; remove it again after `make undeploy CLEAN=1`.
- Sign-in needs an invited email: `SHA=<sha> PRODUCT_NAME=x docker compose -f infra/local/compose.yaml exec api python -m app.cli allowlist add <name>@example.com`, then read the link in Mailpit.

## Check first

1. `docker compose -p efd-local ps` — expected: `postgres`, `mailpit`, `api` healthy; `scheduler` running.
2. `tail -n 50 .deploy/local/edge.log` — expected: wrangler ready on 8443.
3. `tail -n 1 .deploy/local/history` — expected: the SHA you meant to deploy.

## Fix

| Symptom | Fix |
| --- | --- |
| `no release for <sha>` | `git checkout <sha> && make release`, then deploy again |
| `release needs a clean tree` | Commit or stash; a release always matches a commit |
| API exits with `unsafe config for staging` | Secrets file damaged: `make undeploy CLEAN=1 && make deploy` (new secrets, data dropped) |
| Edge did not answer | Read `.deploy/local/edge.log`; port 8443 taken by another process |
| Rollback breaks the API | The older code does not run on the newer schema: deploy the newer SHA again and fix forward (`database-migrations.md`, expand then contract) |

## Rollback / escalate

- Rollback: `make rollback`, or `make deploy SHA=<any released sha>`.
- Escalate to: Tech Lead.

## Related

- Spec: SPEC-008. Platform: ADR-008. Database: ADR-009. Scheduler stand-in for ADR-010. Reminders: `reminders.md`.

## Change log

| Date | Change |
| --- | --- |
| 2026-12-18 | First version with SPEC-008 |
