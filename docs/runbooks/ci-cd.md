---
title: CI, release and dependency updates — runbook
type: runbook
status: Active
owner: Tech Lead
related: [SPEC-001, NFR-08]
last_tested: 2026-11-28
updated: 2026-12-18
---

# CI, release and dependency updates — runbook

## Pipeline

| Workflow | Trigger | Does | Permissions |
| --- | --- | --- | --- |
| `ci.yml` | `pull_request`, push to `main` | `repo`: lint scripts, hook tests, `make lint-github`. `commits`: PR title, branch and commit headers (skipped for Dependabot). `api`: ruff, import-linter, mypy, pytest on Postgres 17. `web`: eslint, stylelint, tsc, vitest, static build, OpenAPI drift. `edge`: eslint, tsc, Vitest for the Worker. `image`: builds `infra/api/Dockerfile` and runs the CLI (SPEC-008). Playwright stays local (`make e2e`, SPEC-001) | `contents: read` |
| `release.yml` | push to `main` | release-please CLI: tags and publishes a merged release PR, then opens or updates the next one | `contents: write`, `pull-requests: write` |
| Dependabot | Monday 06:00 ICT | `uv` (`apps/api`), `npm` (`apps/web`, pnpm lockfile), `docker-compose` (`compose.yaml`), `github-actions` | n/a |

Rules: actions pinned to commit SHAs, tools pinned to exact versions, least-privilege `permissions`, no
secrets beyond `GITHUB_TOKEN`. `make lint-github` (actionlint, zizmor, Dependabot schema) runs locally and in CI.

## Release flow

1. Squash-merge PRs with Conventional Commit titles. The title is the changelog line.
2. `release.yml` keeps one open PR `chore(main): release x.y.z` that bumps `version.txt`, `CHANGELOG.md`
   and `.release-please-manifest.json`. `feat` and `fix` show in the changelog; other types are hidden.
3. Merge that PR to cut the release: tag `vx.y.z` and a GitHub release are created.
4. Before 1.0.0: `feat` and `feat!` bump the minor, `fix` bumps the patch. The first release is `v0.1.0`.

Versioning is one version for the whole repo (API and web ship together). No cloud deploy runs yet; the same steps run locally
(`local-deploy.md`, SPEC-008), and cloud deploy jobs (Cloudflare, Lambda, ADR-008) join `release.yml` later.

## Dependabot

- Minor and patch updates are grouped per ecosystem (`api`, `web`, `images`, `actions`); majors come as
  single PRs. Security updates come as single PRs and skip the cooldown.
- `cooldown: 7 days` keeps freshly published versions out (supply-chain risk).
- Review: read the changelog of majors, let CI run, squash-merge.

## One-time repo settings (owner)

1. Settings › Actions › General › Workflow permissions: allow GitHub Actions to create pull requests
   (needed by `release.yml`).
2. Settings › General › Pull requests: allow squash merging only; default commit message "Pull request
   title" (`PR_TITLE`), so a one-commit PR still lands under its linted PR title.
3. Settings › Code security: turn on Dependabot alerts and security updates.
4. Ruleset `main`: require a PR, the `repo` and `commits` checks, linear history, squash only; block
   deletion and force pushes (SPEC-001 Q2). Bypass list: Repository admin, mode "pull requests only", so the
   owner can merge the release PR, which gets no checks (see Troubleshooting).

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `commits` fails | Rename the PR title or reword commits to `type(scope): subject`, max 72 chars |
| `make lint-github` fails | Run it locally; zizmor prints the rule and a docs link per finding |
| Release PR waits for `repo` and `commits` | Expected: PRs opened with `GITHUB_TOKEN` trigger no workflows. Its diff is only version and changelog files; the owner merges it with the admin bypass. Switch to a GitHub App token to run checks on it |
| Release PR not created | Check setting 1 above, then the `release` run log |
| Bad release | Revert the release commit on `main`, delete the tag and the GitHub release; the next release PR recalculates |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-28 | First version: CI hardening, release-please, grouped Dependabot |
| 2026-11-28 | Repo settings checked against the API; ruleset bypass for release PRs, `PR_TITLE` squash title |
| 2026-12-18 | `edge` and `image` jobs; Dependabot for `infra/edge`, `infra/api` and `infra/local` (SPEC-008) |
