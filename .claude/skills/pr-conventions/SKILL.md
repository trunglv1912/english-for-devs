---
name: pr-conventions
description: Branching, Conventional Commits, PR title and body format, and the pre-PR checks for this repository. Load before committing, pushing, creating a branch, or opening or reviewing a PR.
---

# PR conventions

## Branches

- Default branch `main`, protected: changes land only through a PR with green checks; squash merge only;
  linear history; no force pushes. The owner merges.
- Names, checked by `scripts/lint/commit_msg.py --branch` (pre-push hook and CI): `<type>/<short-slug>`
  with a commit type (`feat/signin-typo-hint`, `fix/session-expiry`) or `p<0-4>-<slug>` for roadmap phase
  work (`p0-api`).
- One lane per PR (API, web, tooling, docs). A change that needs two lanes is two stacked PRs, lower
  layer first. Aim for a diff a person can review in 15 minutes.
- Short-lived: rebase on `main` before review; delete the branch after merge.

## Commits

`type(scope): subject`, checked by `scripts/lint/commit_msg.py` (`commit-msg` hook; CI job `commits` checks
every commit and the PR title). `make setup` installs the hooks.

| Part | Rule |
| --- | --- |
| `type` | `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert` |
| `scope` | Optional, one lower-case noun: `api`, `web`, `auth`, `account`, `content`, `e2e`, `ci`, `adr`… |
| `subject` | Imperative, lower-case first letter, no trailing period; whole header ≤ 72 characters |
| Body | Why, not what. Cite the IDs: `US-10`, `AC-10.1`, `A1`, `SPEC-002`, `ADR-012` |
| Breaking | `!` before the colon and a `BREAKING CHANGE:` footer |

Stage only intended files; never commit secrets, `.env` files or generated folders. A failed hook means fix
and commit again: no `--no-verify`, no amending pushed commits, no force-push to a shared branch.

## Pre-PR checks

All must pass locally, and the PR says so:

1. `make check` (lint, types, unit tests, web build, OpenAPI drift).
2. `make e2e` when `apps/**` or `tests/e2e/**` changed; attach the screenshots from `tests/e2e/artifacts/`.
3. Docs made true in the same PR: `docs/architecture/*` (stack, database, business rules), the spec, and an
   ADR for any new lasting decision (skill `adr-authoring`). Never edit a `mirror: true` doc or `design/**`.

## Pull request

- **Title**: a Conventional Commit header (it becomes the squash commit).
- **Body**: follow `.github/pull_request_template.md`: Summary, Motivation, Changes, Testing (commands run
  with results; say what was not tested), Screenshots (UI changes), Risks and rollback, Related (IDs and
  linked PRs). Drop a section that does not apply.
- The body is about the change only: no links to chat threads, agent sessions or other internal tools, and
  no "requested by" line (CY, 2026-11-29).
- Review all commits in the PR, not only the last one. Open it ready for review; the owner merges.
