# English for Devs

A web app (PWA, phone-first) that helps a Vietnamese software engineer write natural English at work in a
10 to 20 minute evening session. Codename only; the product name is the token `{product.name}`.

Status: roadmap phase **P0 Foundation** (sign-in, onboarding, settings, seed content). Deploy comes later.

## Run it locally

Needs Python 3.13, Node 22, `uv`, `pnpm` (`mise install` pins them) and Docker, or any Postgres 16+ and
Mailpit already running.

```sh
make setup     # install dependencies
make up        # Postgres + Mailpit, migrate, seed
make dev       # API on :8000, web on :3000
make check     # lint, types, tests, build, contract drift
make e2e       # Playwright at 390 and 1280 px
```

Sign-in links arrive in Mailpit at http://127.0.0.1:8025. Invite an email first:
`cd apps/api && uv run python -m app.cli allowlist add you@example.com`.

## Where things are

| Path | What |
| --- | --- |
| `apps/api` | FastAPI, SQLAlchemy, Alembic |
| `apps/web` | Next.js static export |
| `tests/e2e` | Playwright flows by scenario ID |
| `content` | Seed curriculum |
| `design` | Canvas export (read-only) |
| `docs` | Product docs, ADRs, specs, [architecture](docs/architecture/README.md) |
| `.claude` | Agent team, skills and hooks ([CLAUDE.md](CLAUDE.md)) |

## Contributing

One small PR per change, Conventional Commits with the IDs (`US-xx`, `AC-xx.y`, `SPEC-0xx`) in the body,
tests with the change, `make check` green. The owner merges.
