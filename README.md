# English for Devs

## Running locally

1. Install [mise](https://mise.jdx.dev) and Docker, then run `mise install`
2. Run `./run.sh`
3. Open the URLs printed after a successful start:

   ```text
   - App:     http://127.0.0.1:3000
   - API:     http://127.0.0.1:8000/api/docs
   - Mailbox: http://127.0.0.1:8025
   ```

## Notes

- Sign-in is invite only. Invite yourself with `cd apps/api && uv run python -m app.cli allowlist add you@example.com`; the sign-in link arrives in the local mailbox.
- No Docker? Any Postgres 16 or newer (CI and compose use 17) and Mailpit already running on the default ports work too.
- **Do not** deploy, merge or push to `main` from a dev machine. The owner merges PRs.
- Everything else is in [`docs/`](docs/README.md): [local development](docs/runbooks/local-development.md), [architecture](docs/architecture/README.md), [decisions](docs/adr/README.md), [specs](docs/specs/README.md).

## Testing

Run every check a PR must pass

> make check

Run the end-to-end flows

> make e2e

Run one API test file

> cd apps/api && uv run pytest tests/auth/test_link.py
