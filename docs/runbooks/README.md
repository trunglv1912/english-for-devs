---
title: Runbooks
type: meta
status: Active
updated: 2026-12-18
---

# Runbooks

Repeatable steps for alerts, jobs and manual operations: `<slug>.md` from [`../_templates/runbook.md`](../_templates/runbook.md). Postmortems go in `postmortems/YYYY-MM-DD-<slug>.md` from [`../_templates/postmortem.md`](../_templates/postmortem.md).

| Runbook | For |
| --- | --- |
| [Local development](local-development.md) | Tools, commands, layout, Claude Code setup |
| [Database migrations — standard](database-migrations.md) | Rules, zero-downtime patterns, commands |
| [CI, release and dependency updates](ci-cd.md) | Workflows, release-please flow, Dependabot, repo settings |
| [Reminder email schedule](reminders.md) | `cli remind` schedule contract, checks, P1 gate queries |
| [Local deploy pipeline](local-deploy.md) | `make release`, `deploy`, `smoke`, `rollback`, `undeploy` on the local target |
