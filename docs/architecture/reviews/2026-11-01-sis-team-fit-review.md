---
title: "sis-team — fit review for building English for Devs"
type: review
status: Signed off
owner: Tech Lead
reviewed: [ship-it-safely origin/main f8ccd7d (2026-10-31) plugins/sis-team, .claude/skills, docs/adr/0001, progress note]
related: [ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, NFR-04, NFR-05, NFR-08]
updated: 2026-11-02
---

# sis-team — fit review for building English for Devs

**Verdict:** the sis-team *process* is worth moving to: plan with an ADR, build in parallel worktrees with disjoint path ownership, verify with read-only agents, stop at a human checkpoint, close with recorded evidence. It has been proven over 8 phases and about 35 PRs. The *agents* are not reusable as they are: 6 of 7 hard-code the ship-it-safely lab (Python stdlib app of about 100 lines, ECS, IAM/OIDC). English for Devs is a TypeScript web app with 18 screens, AI grading and privacy rules, and needs roles sis-team does not have (frontend, AI, design/a11y review). Recommendation: **fork the process into the English for Devs repo as its own plugin** (`efd-team`), rewrite the agents, keep the guard and the skills' shape; extract a shared core later only if both plugins stay alive.

> How this was checked: read every file of `plugins/sis-team/` and `.claude/` on `origin/main` (`f8ccd7d`, 2026-10-31), `CLAUDE.md`, ADR 0001 (D1–D16) and the progress note in `brain/devops/terraform/notes/`. The local checkout of ship-it-safely is on an old branch (`f6d8f06`), so its working tree shows an older plugin without `/sis-team:close`.

## 1. What sis-team is today

| Part | What it does | State |
| --- | --- | --- |
| `solution-architect` (opus, read-only + web) | ADR per phase from official docs, build briefs | Used every phase |
| `backend-dev` (sonnet, worktree) | `app/**`: Python 3.13 stdlib app, Dockerfile, compose, unittest TDD | Lab-specific |
| `devops-engineer` (sonnet, worktree) | `infra/**`, `.github/**`, Makefile, scripts: Terraform, workflows, pinned actions | Lab-specific but close to ADR-008 needs |
| `e2e` (Bash, no edits) | compose up, curl the 4 endpoints, offline `terraform test`, compare with `main` | Lab-specific |
| `reviewer` (read-only) | Bugs, FR/NFR coverage, docs drift | Mostly generic |
| `security-reviewer` (opus, read-only) | IAM, OIDC trust, PassRole, pinning, secret leaks | Infra and supply chain only |
| `code-simplifier` (read-only) | Terraform/YAML duplication, 100-line app budget | Mostly generic |
| Skills `plan`, `run`, `review`, `close`, `team`, `diagram` | Phase lifecycle; roster table; draw.io AWS diagrams | Shape generic; text names the lab, `PLAN.md` phases and the GitHub repo |
| Guard hook `guard.py` + deny rules | Blocks `terraform apply/destroy/state`, secret values, IAM writes, `gh secret set` | Generic for AWS work |
| Project skills (in `.claude/skills/`, **not in the plugin**) | `pr-conventions`, `checkpoint-commands`, `pin-versions`, `ci-triage` | Would not travel with the plugin |

Where the lab stands: phases 0–6 done; phase 7 (prod account, promote, rollback) and phase 8 (PR previews) partly done with open PRs (#33, #35). The dev stack is destroyed; bootstrap is live.

## 2. Strengths to keep

1. **Lifecycle with gates**: plan (ADR, user approves) → run (build, merge, docs, verify, fix loop of at most 2 rounds) → checkpoint (human runs risky commands) → close (results recorded with evidence). Maps directly to the PRD roadmap gates (P0…P4).
2. **Disjoint path ownership + worktrees** (D9): parallel build agents without merge conflicts; a conflict means an agent left its lane.
3. **Verifiers cannot edit** (D10): no "fix it to pass".
4. **Orchestrator owns docs** (D14) and the reviewer checks docs drift.
5. **Evidence rules**: never claim a check that was not run; e2e labels failures new vs pre-existing against `main`.
6. **Guardrails in layers** (D8): no credentials in the shell, deny rules, a regex hook that catches `-chdir` and `bash -c` forms.
7. **Cost split** (D13): opus for design and security, sonnet for the rest.
8. **Supply-chain discipline**: SHA-pinned actions, checksum-verified tools, `mise` pins, `make check` as the one entry point (D15).

## 3. Gaps for English for Devs

| # | Sev | Gap | Why it matters here |
| --- | --- | --- | --- |
| G1 | Medium | `backend-dev` is a Python stdlib, ~100-line, no-database builder | The backend is now FastAPI (ADR-008, Nov 2), so the language and the Python standards (ruff, mypy) carry over; the constraints still need a rewrite: FastAPI, SQLAlchemy + Alembic, Postgres, job handlers, masking, pytest |
| G2 | High | No frontend agent | 18 screens, design-system tokens, copy keys, NFR-03 (360–1440 px), NFR-04 (WCAG 2.2 AA) |
| G3 | High | No AI agent | Prompts, structured output, eval set gate at P2, cost and budget guard (NFR-06), X5, X14 |
| G4 | High | `security-reviewer` covers IAM and pipelines only | Needs app security: email-link auth (ADR-012), review and report tokens, NFR-05 masking leaks, no learner text in logs, prompt injection, OWASP Top 10 and LLM Top 10 (PRD security gates) |
| G5 | High | `e2e` = docker compose + curl on 4 endpoints | Needs Playwright flows from Scenarios IDs (A1, M6, M11, K3…) at 1280 and 390 px, axe on every screen |
| G6 | Medium | Unit of work is a `PLAN.md` phase with FR/NFR IDs | Here work is ticket by ticket from US-xx / AC-xx.y, grouped by roadmap phase P0…P4 with gates; IDs F-xx, S-xx, NFR-xx, scenario IDs, SPEC-0xx, CR-0xx |
| G7 | Medium | Orchestrator may edit all of `docs/**` | Here most docs are **mirrors** (`mirror: true`) that must never be edited in the repo; only repo docs (ADRs, specs, test plans, reviews, `_meta`) may change |
| G8 | Medium | No design review | Screens must match canvas boards and DS tokens; copy must follow `docs/ux/ux-writing.md` keys and fixtures |
| G9 | Medium | Project skills live in the lab's `.claude/skills/`, not in the plugin | `pr-conventions` and `pin-versions` would not come along |
| G10 | Medium | Repo and GitHub names are hard-coded (`close`, `ci-triage`, plugin metadata) | Every command would point at ship-it-safely |
| G11 | Low | `diagram` knows AWS icons only | Fine for ADR-008 deploy diagrams later; app diagrams need other shapes |
| G12 | Low | Plugin version still `0.1.0` after many changes; author email is a work address | Hard to tell which version a project uses |

## 4. Preconditions in English for Devs

| # | Precondition | Status |
| --- | --- | --- |
| P1 | Git history and a GitHub remote (worktrees, PRs and `close` need them) | **Missing**: the Mac copy has no `.git`; CY creates the GitHub repo, then `git init` and first commit locally |
| P2 | Permission to write application code | `CLAUDE.md`: "Do not write application code until Phase 1 is signed off and asked for". Phase 1 docs are *In review*. CY's "continue building the app" can count as the ask, but the sign-off (or an explicit exception) should be recorded |
| P3 | Accepted stack decisions | ADR-008…012 are *Proposed*; ADR-013 (masking) not written. P0 needs at least ADR-008, 009 and 012 accepted |
| P4 | Local-first toolchain | Review §5.2: Docker Postgres, Mailpit, in-process queue; plus a pinned Node and package manager (`mise.toml`), monorepo layout |
| P5 | Phase 1 conflicts settled | `docs/_meta/import-notes.md` lists open doc/canvas conflicts (D1–D8); build should not start on a screen whose conflict is open |

## 5. Options

| Option | Pros | Cons |
| --- | --- | --- |
| (a) **Fork into the English for Devs repo** as `plugins/efd-team/` with a repo-local marketplace (same pattern as D6) | Fully tailored agents and IDs; versioned with the app; quick | Duplicates the lifecycle skills and guard; fixes must be copied by hand |
| (b) Generalise sis-team into one shared plugin (own repo), agents read a per-project profile (stack, path owners, ID scheme, check commands) | One source; reusable for later projects | Larger refactor while ship-it-safely phases 7–8 are open; generic prompts get weaker |
| (c) Use sis-team as it is | No work | Wrong builders (G1–G3), wrong checks (G5), would edit mirrors (G7) |

**Recommendation: (a) now, (b) later** if both plugins are still used after English for Devs P2.

## 6. Proposed efd-team roster

| Agent | Phase | Model | Access | Owns / checks |
| --- | --- | --- | --- | --- |
| `solution-architect` | Plan | opus | Read-only + web | ADR-0xx and SPEC-0xx drafts from US/AC, NFRs and vendor docs; build briefs per agent |
| `backend-dev` | Build | sonnet | Worktree | `apps/api/**` (FastAPI, SQLAlchemy + Alembic, job handlers, masking, FSRS, unlock rules): pytest TDD, ruff, mypy |
| `frontend-dev` (new) | Build | sonnet | Worktree | `apps/web/**`: Next.js static export from DS tokens, copy keys, states, responsive and a11y; OpenAPI-generated client |
| `ai-engineer` (new) | Build | sonnet | Worktree | `prompts/**`, `apps/api/app/ai/**`, `tests/evals/**`: prompts, Pydantic output schemas, eval set, cost; later the CopilotKit agent (ADR-014) |
| `devops-engineer` | Build | sonnet | Worktree, no deploy | `.github/**`, `compose.yaml`, `Makefile`, `scripts/**`, `mise.toml`; later `infra/**` (ADR-008) |
| `e2e` | Verify | sonnet | Bash, no edits | `make up`, Playwright flows by scenario ID at 1280/390 px, axe, compare with `main` |
| `reviewer` | Verify | sonnet | Read-only | Bugs; AC and scenario coverage table; repo-doc drift; refuses any edit to a `mirror: true` file |
| `security-reviewer` | Verify | opus | Read-only | Auth and tokens, authorization by `user_id`, masking leak paths, logs, prompt injection, OWASP + LLM Top 10, supply chain |
| `design-reviewer` (new) | Verify | sonnet | Read-only | Screen vs canvas board and DS tokens; copy keys and fixtures vs UX writing; states (empty, loading, error) |
| `code-simplifier` | Verify | sonnet | Read-only | Over-abstraction, duplicated code, dead code |

Content (`content/`) stays with the orchestrator plus the content pack validator; it is data, not code.

Skills: `plan <US-xx | F-xx | P0…P4>`, `run`, `review`, `close` (writes results into the spec or ADR and the roadmap gate), `team`; port `pr-conventions` (US/AC IDs in commit bodies) and `pin-versions` into the plugin. Guard: keep the AWS rules (for ADR-008 later), add blocks for `drizzle-kit push` / migrations against a non-local `DATABASE_URL`, reading `.env.local`, and any deploy command (`wrangler deploy`, `aws lambda update-function-code`).

## 7. Housekeeping in ship-it-safely (independent of the move)

- 8 prunable worktrees under `.claude/worktrees/` (phases 6–8 and two docs branches): `git worktree prune` after checking none holds unmerged work.
- The local checkout is on `feat/sis-team-team-diagram-skills` at `f6d8f06`, far behind `origin/main`: switch to `main` and pull before copying the plugin.
- Bump the plugin version when its files change, so a fork can say which version it started from.

## 8. Next steps if CY picks (a)

1. CY creates the GitHub repo for English for Devs; `git init`, first commit of the current tree (P1).
2. Record the Phase 1 sign-off or the exception for P0 (P2); accept ADR-008, 009, 012 (P3).
3. Scaffold `plugins/efd-team/` from sis-team `origin/main` with the roster above, and a repo-local marketplace; one PR.
4. `/efd-team:plan P0` → SPEC for repo layout, local stack and CI; then `/efd-team:run P0` until the P0 gate: sign-in works locally, seed content loads, CI green.

## Change log

| Date | Change |
| --- | --- |
| 2026-11-01 | First review |
| 2026-11-02 | Roster updated for Next.js + FastAPI (ADR-008 revision) |
