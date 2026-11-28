---
name: efd-verify
description: Run English for Devs locally and prove a change works - make check, the preview server, Playwright flows and screenshots at 390 and 1280 px. Use after any change to apps/ or before opening a PR.
---

1. `make check`. Stop on the first failure and fix it.
2. `make up && make preview` (API serves the static export on http://127.0.0.1:8000).
3. `make e2e`. Screenshots land in `tests/e2e/artifacts/` per screen and viewport.
4. For anything the suite does not cover, drive the page with the Playwright MCP server (`.mcp.json`):
   keyboard-only pass, dark theme, 360 px width. Sign-in links are in Mailpit (http://127.0.0.1:8025).
5. Report each check with its result and attach the screenshots as the review artifacts. Never report a
   check you did not run.
