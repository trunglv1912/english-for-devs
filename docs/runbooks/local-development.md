---
title: Local development
type: runbook
status: Active
owner: Tech Lead
related: [SPEC-001, ADR-015]
updated: 2026-11-28
---

# Local development

## Tools

`mise install` pins Python, Node, uv and pnpm from `mise.toml`. Docker runs Postgres and Mailpit
(`compose.yaml`); without Docker, point `DATABASE_URL` and `SMTP_*` at services you already run.

## Commands

`make help` lists every target. Each one calls a script in `scripts/dev/`.

| Task | Command |
| --- | --- |
| First setup (dependencies, git hooks, browser) | `make setup` |
| Start services, migrate, seed | `make up` |
| API on :8000 and web on :3000 with reload | `make dev` |
| Production-like run: API serves the static export on :8000 | `make preview` |
| Load or reload the content pack | `make seed` |
| New migration ([standard](database-migrations.md)) | `make migration m="add x"` |
| Regenerate `openapi.json` and the TypeScript schema | `make openapi` |
| Everything a PR must pass | `make check` |
| Playwright at 390 and 1280 px, screenshots in `tests/e2e/artifacts/` | `make e2e` |
| Stop services | `make down` |

`make e2e` (`scripts/dev/e2e.sh`) runs Playwright against the preview on `http://127.0.0.1:8000`. To run
it against another server (for example a second worktree with its own `DATABASE_URL` on a free port), start
the API with `APP_ORIGIN` set to that address and run `pnpm e2e` in `apps/web` with `E2E_BASE_URL` set to the
same value: sign-in links in Mailpit are matched against `E2E_BASE_URL`, so it must equal the API's public
URL. Playwright reuses a server that already answers on that address.

The reminder flow (`T8-reminder-link`) runs `python -m app.cli remind` and needs `REMINDER_LINK_KEY`.
`scripts/dev/e2e.sh` exports the local example key from `apps/api/.env.example` only when `APP_ENV` is unset or
`local`, the variable is unset and `apps/api/.env` does not set it. When you run `pnpm e2e` against your own server, export the same key for
both the server and Playwright.

## Where things are

| Path | What |
| --- | --- |
| `apps/api` | FastAPI, SQLAlchemy, Alembic (uv) |
| `apps/web` | Next.js static export (pnpm) |
| `tests/e2e` | Playwright flows named by scenario ID |
| `content` | Seed curriculum |
| `design` | Canvas export (read-only) |
| `scripts/dev`, `scripts/lint` | Run scripts and repo lint rules |
| `docs` | Product docs, ADRs, specs, architecture, runbooks |
| `.claude`, `.mcp.json` | Agent team, skills, hooks, status line, Playwright MCP |

## Environment

Defaults work out of the box. Variables and their meaning: SPEC-001 › Environment variables;
template in `apps/api/.env.example`.

## Working with Claude Code

- Hooks (`.claude/settings.json`): a guard blocks deploys, merges, pushes to `main` and secret reads; after
  every edit the touched file is formatted, auto-fixed and type-checked, and remaining errors go back to
  Claude.
- Skills: `/efd-plan`, `/efd-run`, `/efd-review`, `/efd-verify`, `adr-authoring`, `pr-conventions`.
- Status line: model, branch with PR state, context usage.
- Git conventions: skill `pr-conventions`.
