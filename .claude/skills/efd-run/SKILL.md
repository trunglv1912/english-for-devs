---
name: efd-run
description: Build and verify one ticket or roadmap phase with the efd-team agents - build agents in parallel worktrees, merge, update repo docs, verify in parallel, stop at the checkpoint. Use as /efd-run <ticket or phase>.
argument-hint: <US-xx | F-xx | P0…P4>
disable-model-invocation: true
---

Target: `$ARGUMENTS` (ask if empty).

0. **Preconditions.** Clean working tree, an approved SPEC, a feature branch (never `main`).
1. **Build (parallel).** Pick agents by the path table in `CLAUDE.md`. Each brief stands alone: goal, owned
   paths, SPEC and ADR IDs, out of scope, done checks. The web app builds from the committed `openapi.json`,
   so the API lands first.
2. **Merge.** One small PR per lane, stacked. A conflict means an agent left its lane: stop and show the
   owner. Re-run `make check`.
3. **Docs (you).** Update the repo docs the change made untrue. Never edit a mirror or `design/**`.
4. **Verify (parallel).** `e2e`, `reviewer`, `security-reviewer`, `code-simplifier`, `business-analyst`,
   plus `qa` and `design-reviewer` when `apps/web/**` changed, each with the IDs and `git diff --name-only main...HEAD`.
5. **Fix loop (max 2 rounds).** Critical/High findings, bugs and new e2e failures go back to the owning
   agent. A finding that can recur becomes a lint rule or a test, not a sentence in a prompt. Medium/Low are
   listed for the owner.
6. **Checkpoint.** Report what was built, the verify table, screenshots, the gate status and what the owner
   does by hand. Never merge.
