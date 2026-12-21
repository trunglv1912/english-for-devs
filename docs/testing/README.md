---
title: Test plans
type: meta
status: Active
updated: 2026-12-21
---

# Test plans

Tests are named by the ID they cover: API tests per module in `apps/api/tests/`, web tests next to the
code, and Playwright flows in `tests/e2e/` named by acceptance criterion or scenario ID. Each spec's
requirements traceability and test plan sections map its AC and scenarios to tests. Write `test-plan-F-xx-<slug>.md` from
[`../_templates/test-plan.md`](../_templates/test-plan.md) only when a feature needs more than that.
