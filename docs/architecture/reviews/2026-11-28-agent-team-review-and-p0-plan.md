---
title: "Agent team review and P0 build plan"
type: review
status: Signed off
owner: Tech Lead
reviewed: [sis-platform origin/main b09fd64 (sis-team 0.2.0), ship-it-serverless main eb212c9, ship-it-safely main 7cda460, 2026-11-01 sis-team fit review, 2026-11-28 design review]
related: [ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, NFR-03, NFR-04, NFR-05, F-12, US-10, S12, S13, S14]
updated: 2026-11-28
---

# Agent team review and P0 build plan

**Verdict:** the team process is still the right one, and it got better since the 2026-11-01 fit review: sis-team 0.2.0 now lives in `sis-platform`, reads path ownership from the repo's `CLAUDE.md`, and has a much stronger guard. The agents are still not fit to build this app as they are: `backend-dev` is locked to stdlib Python, `e2e` has no browser checks, `security-reviewer` covers infra only, and there is no frontend, AI or design reviewer. Recommendation: install nothing yet; add an `efd-team` in this repo (forked from sis-team 0.2.0) with 4 rewritten and 3 new agents, then run P0 (Foundation) with it.

This is a delta on `2026-11-01-sis-team-fit-review.md`; read that for the full gap list (G1 to G12).

## 1. What changed since 2026-11-01

| Change | Where | Effect on English for Devs |
| --- | --- | --- |
| sis-team moved to `sis-platform` and is generic (0.2.0, on `main` at b09fd64) | `sis-platform/plugins/sis-team` | Agents read owned paths from `CLAUDE.md`; fixes G10 and G12 |
| Guard hardened: quote and shell aware, fails closed, blocks merges, `gh api` writes, pushes to `main`, secret file reads, Edit/Write outside the repo | `scripts/guard.py`, ADR 0002 S | Reusable as is (stdlib, Python 3.9) |
| Board skills (`board`, `board-sync`) for a GitHub Project | sis-team 0.2.0 | Optional; useful once the GitHub repo exists |
| No release tag on `sis-platform` yet | `git tag` is empty | Cannot pin the plugin to a tag, so a fork is safer than an install |
| Design review (2026-11-28): no CSS tokens in boards, 1 of 5 practice types, no session-done screen | Claude Doc PL93LgM9dWsHBKMPMhXQqQ | Frontend needs a tokens step and a design reviewer; P1 screens are blocked on canvas work, P0 screens are not |
| Web/PWA, phone-first (CY, 2026-11-28) | memory | `e2e` and `design-reviewer` test 390 px first, then 1280 px |
| Local machine for the build: Node 22, Python 3.13, Docker, uv in the cloud workspace; the Mac VM has no Docker | checked 2026-11-28 | Build and run checks in the cloud workspace, copy the tree back to `brain/` |

## 2. Agent by agent (sis-team 0.2.0 against this app)

| Agent | Fit | Action |
| --- | --- | --- |
| `solution-architect` | Good. Generic, cites official docs, ADR + build briefs | Keep; inputs become US/AC, NFR, scenario IDs; output SPEC-0xx as well as ADR-0xx; drop the AWS SAP-level Well-Architected table for app specs |
| `backend-dev` | Poor. "Python standard library only, 3.9 floor" | Rewrite: FastAPI, SQLAlchemy 2 + Alembic, Pydantic, pytest, ruff, mypy, Python 3.13, uv; owns `apps/api/**` |
| `devops-engineer` | Good for later (Terraform, OIDC, pinned actions) | Keep; P0 scope is `compose.yaml`, `Makefile`, `mise.toml`, `.github/**`, `scripts/**`; `infra/**` waits for deploy |
| `e2e` | Poor. `make check` + curl + Terraform only | Rewrite: `make up`, Playwright flows by scenario ID (A1…) at 390 then 1280 px, axe on each screen, compare with `main` |
| `reviewer` | Good, generic | Keep; add AC coverage table and refuse edits to `mirror: true` files and `design/` (G7) |
| `security-reviewer` | Partial. IaC and supply chain only | Extend: email-link tokens (ADR-012), cookies and CSRF, authz by `user_id` (ADR-009), invite allowlist without enumeration, no learner text in logs, masking leaks (NFR-05), OWASP Top 10, LLM Top 10 from P2 |
| `code-simplifier` | Good, generic | Keep |
| `frontend-dev` | Missing (G2) | New: `apps/web/**`; Next.js static export, tokens from DS boards, copy keys, `lang` per text, states, phone-first, generated API client |
| `design-reviewer` | Missing (G8) | New, read-only: screen vs board and DS tokens, no hex outside the token file, copy vs `ux-writing.md` and fixtures, empty/loading/error states |
| `ai-engineer` | Missing (G3) | New, but only from P2 (prompts, schemas, eval set, cost guard); not created in P0 |

Skills: keep `plan`, `run`, `review`, `close`, `team` with the lab names removed; the unit of work is a ticket (`US-xx` or `F-xx`) inside a roadmap phase (`P0`…`P4`). `diagram` and `board` stay out until needed.

## 3. Preconditions for building

| # | Precondition | Status | Proposed handling |
| --- | --- | --- | --- |
| P1 | Git history and a GitHub repo | Missing. No `.git`, no GitHub repo | Claude starts git in the cloud workspace now; CY creates the empty GitHub repo `english-for-devs` (private) so branches and PRs can be pushed and CI can run |
| P2 | Permission to write app code (`CLAUDE.md` forbids it until Phase 1 sign-off) | CY asked to build (2026-11-28) | Record "P0 build approved by CY, 2026-11-28" in `CLAUDE.md`; Phase 1 docs stay *In review* and still win on conflicts |
| P3 | Accepted stack | ADR-008, 009, 012 accepted; 010, 011 proposed; ADR-013 masking not written | Enough for P0. Local stand-ins: in-process jobs, Mailpit for email. ADR-013 before P2 |
| P4 | PRD P0 row says "Supabase auth, Drizzle migrations" | Conflicts with ADR-009 (SQLAlchemy + Alembic) and ADR-012 (own email link) | Log as D9 in `docs/_meta/import-notes.md`; build follows the accepted ADRs; fix the PRD at the claude.ai source |
| P5 | Design tokens | Boards have hex only | `frontend-dev` builds `tokens.css` from DS 1 and DS 5 (light, dark) values; the canvas update stays a design task |

## 4. P0 plan (Foundation)

Gate (PRD roadmap): **sign-in works, seed content loads, CI green.** Scope: F-12 (US-10) screens S12 Sign in, S13 Onboarding, S14 Settings, and the seed content pack.

| Step | Owner | Output | Done when |
| --- | --- | --- | --- |
| 0 | Orchestrator | `git init`, first commit of the current tree; `efd-team` agents in `.claude/agents/` + guard; `CLAUDE.md` agent table and P2 exception | Guard tests pass; `/efd-team` roster lists 9 agents |
| 1 | `solution-architect` | SPEC-001 repo layout and local stack; SPEC-002 F-12 sign-in, onboarding, settings (data model, API, scenarios) | CY approves both |
| 2a | `devops-engineer` | `compose.yaml` (Postgres 17, Mailpit), `Makefile` (`up`, `check`, `test`), `mise.toml`, CI workflow (lint, test, build, pinned actions) | `make check` green locally |
| 2b | `backend-dev` | `apps/api`: FastAPI app, Alembic schema (users, sessions, sign-in tokens, profile, settings, content tables), ADR-012 email link + confirm page API, invite allowlist, seed loader from `content/`, OpenAPI | pytest green; seed loads into Postgres |
| 2c | `frontend-dev` | `apps/web`: tokens, Brand/NavLinks shell, S12, S13 (3 steps + ready), S14; phone-first; copy keys; generated client | build passes; screens match boards at 390 and 1280 px |
| 3 | Verify (parallel) | `e2e` (scenarios A1…, axe), `reviewer`, `security-reviewer`, `design-reviewer`, `code-simplifier` | No open Critical/High; at most 2 fix rounds |
| 4 | Checkpoint | Report + commands for CY (push, PR) | CY reviews the PR; gate "CI green" needs the GitHub repo |

Out of P0: deploy (Cloudflare, Lambda, Terraform), SES, SQS, AI, Today/Practice/Review screens (P1, blocked on the design P0 fixes).

## 5. Decisions for CY

1. Approve the `efd-team` roster above (fork in this repo, not an install of sis-team).
2. Create the empty GitHub repo for English for Devs (Claude cannot create repos from here).
3. Approve the P0 exception to the Phase 1 sign-off rule.

## Change log

| Date | Change |
| --- | --- |
| 2026-11-28 | First version |
