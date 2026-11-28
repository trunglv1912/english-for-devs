---
name: efd-review
description: Run only the efd-team verify agents on the current branch or a PR. Read-only except for the commands e2e runs. Use as /efd-review [PR number].
argument-hint: "[PR number]"
---

Target: PR `$ARGUMENTS` if given (`gh pr diff $ARGUMENTS --name-only`), else `git diff --name-only main...HEAD`.

1. Map the changed files to SPEC, AC and scenario IDs.
2. Spawn in one message: `e2e`, `reviewer`, `security-reviewer`, `code-simplifier`, `business-analyst`, and
   `design-reviewer` and `qa` when `apps/web/**` changed.
3. Run the `engineering:code-review` skill on the PR diff when it is installed.
4. One report: findings Critical to Low with `file:line`, the BA traceability table and verdict, the QA test
   cases and bugs, the e2e table, the design table, simplifications.
5. Fix nothing and post nothing unless the owner asks.

**Merge gate (CY, 2026-11-28):** CI green, no open Critical or High finding, BA verdict not "reject", no open
QA bug of severity High. Then the PR is squash-merged.
