# English for Devs

A phone-first web app that helps a Vietnamese software engineer write clear, natural English at work
(Slack, email, PRs) in a 10 to 20 minute evening session. *English for Devs* is the codename; the product
name is not final.

**Status:** P0 (accounts, onboarding, settings) and P1 (self-study loop: Today session, tenses, practice
sets, phrases, habit) are built and run locally. Nothing is deployed yet.

**Stack:** Next.js static export (TypeScript) · FastAPI (Python 3.13) · Postgres · Cloudflare + AWS
Lambda on free tiers. Details in [Tech stack](docs/architecture/tech-stack.md).

## Run locally

1. Install [mise](https://mise.jdx.dev) and Docker, then run `mise install`.
2. Run `./run.sh` (setup, services, migrations, seed, dev servers).
3. Open the app at <http://127.0.0.1:3000>, the API docs at <http://127.0.0.1:8000/api/docs> and the
   local mailbox at <http://127.0.0.1:8025>.

Sign-in is invite only. Add yourself, then sign in; the link arrives in the local mailbox:

```sh
cd apps/api && uv run python -m app.cli allowlist add you@example.com
```

No Docker? Any running Postgres 16+ and Mailpit on the default ports work too.

## Common commands

| Command | Does |
| --- | --- |
| `make help` | List every target |
| `make dev` | API on :8000 and web on :3000 with reload |
| `make check` | Lint, types, tests, web build, OpenAPI drift (required before a PR) |
| `make e2e` | Playwright flows at 390 and 1280 px with axe |
| `make openapi` | Regenerate `openapi.json` and the web API types |

More in [Local development](docs/runbooks/local-development.md).

## Repository

| Path | What |
| --- | --- |
| `apps/api` | FastAPI service: auth, accounts, content and all product rules |
| `apps/web` | Next.js static export: screens, copy and design tokens |
| `tests/e2e` | Playwright flows, one file per acceptance criterion or scenario ID |
| `infra` | API image, Cloudflare Worker, local deploy target |
| `content` | Seed curriculum (JSON) |
| `design` | Design canvas export, read-only |
| `docs` | Product, architecture, decisions, specs and runbooks ([start here](docs/README.md)) |

## Contributing

- Work from a user story (`US-xx`) and its approved spec (`docs/specs/`).
- Small PRs, Conventional Commits, tests with the change; `make check` must pass.
- Do not deploy or push to `main`. PRs are squash-merged after CI and review.
