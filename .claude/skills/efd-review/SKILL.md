---
name: efd-review
description: Run only the efd-team verify agents on the current branch or a PR. Read-only except for the commands e2e runs. Use as /efd-review [PR number].
argument-hint: "[PR number]"
---

Target: PR `$ARGUMENTS` if given (`gh pr diff $ARGUMENTS --name-only`), else `git diff --name-only main...HEAD`.

1. Map the changed files to SPEC, AC and scenario IDs.
2. Spawn in one message: `e2e`, `reviewer`, `security-reviewer`, `code-simplifier`, and `design-reviewer`
   when `apps/web/**` changed.
3. One report: findings Critical to Low with `file:line`, the e2e table, the design table, simplifications.
4. Fix nothing and post nothing unless the owner asks.
