# CLAUDE.md — English for Devs

Project codename **English for Devs**. The product name is not final: always write it as the token `{product.name}` (working name *Clearline*). Never hard-code a name in copy, keys or strings.

**Roadmap phase P0 (Foundation) is being built** (approved by CY, 2026-11-28, as an exception to the Phase 1 sign-off rule). Phase 1 docs are still *In review* and still win on every conflict. Binding tech decisions are the accepted ADRs in `docs/adr/` and the specs in `docs/specs/`; the Phase 2 drafts in `docs/architecture/` stay parked. Design direction: Web/PWA, phone-first (CY, 2026-11-28).

## Reading order

1. `docs/README.md` — hub: current focus, doc list, design handoff readiness, conventions (mirrored); its last section **Repo map (local)** maps the `docs/` folders, mirrors vs repo docs, and where a change starts
2. `docs/_meta/import-notes.md` — export losses and open doc/canvas conflicts
3. `docs/product/prd.md` — why, persona, goals, MoSCoW scope, user stories US-01…US-14 with AC-xx.y, NFR-01…NFR-08, roadmap, RACI
4. `docs/product/feature-registry.md` — every feature F-01…F-17 mapped to stories, screens (S01…S18), shared components, copy-key prefixes; add/change/remove checklists
5. `docs/product/scenarios.md` — happy path + edge cases per feature (IDs A1, T3, M6, L4, J1, R1, N1, K1, G1, P1, S1, X1…), P0/P1/P2
6. `docs/ux/ux-writing.md` — voice, simplicity rules, tokens, fixtures, copy-key convention, glossary
7. `design/README.md` — index of the visual spec: board → S-xx → F-xx (boards themselves are viewed on the claude.ai canvas)

Also: `docs/product/feature-deep-dive.md` (options and recommendations for 26 decisions), `docs/content/content-pack.md` (seed curriculum: schema, ID rules, grading, expert review), `docs/research/multi-industry-expansion.md` (F-14 industry packs research).

## Files

| Path | What it is |
| --- | --- |
| `docs/README.md` | Hub, mirrored, plus a repo-only **Repo map (local)** section below the `BEGIN repo-local` marker (keep it on re-export) |
| `docs/product/`, `docs/ux/`, `docs/content/`, `docs/research/` | Phase 1 docs, 1:1 mirrors of claude.ai Docs (`mirror: true`, `source:` URL in front matter) |
| `docs/architecture/` | Phase 2 drafts `architecture-overview.md`, `system-design.md`: parked, reference only; known gaps in `docs/README.md` › Current focus |
| `docs/adr/` | `adrs.md` (parked draft batch ADR-001…007) + one `ADR-0xx-<slug>.md` per accepted decision; log in `docs/adr/README.md` |
| `docs/specs/`, `docs/api/`, `docs/testing/`, `docs/runbooks/`, `docs/changes/` | Phase 2 repo docs (empty for now): tech specs `SPEC-0xx`, API per module, test plans per feature, runbooks + postmortems, change requests `CR-0xx` |
| `docs/_templates/` | Boilerplate: adr, tech-spec, architecture, api, runbook, test-plan, change-request, postmortem; `README.md` says which to use |
| `docs/_meta/import-notes.md` | Import log: export losses, the reorg path map, doc/canvas conflicts still to decide (not a source doc) |
| `design/README.md` | Repo-only index of the canvas: screens by IA section, phone views, DS, shared components, spec boards; folder conventions |
| `design/canvas.json` | Board layout, titles and order of the design canvas |
| `design/tokens.css` | Design tokens v0.2, the single source; `apps/web/src/styles/tokens.css` holds the same declarations |
| `design/*.dc.html` | One file per board: screens S01…S18 (S01–S11 boards are titled `01 · …` to `11 · …`), phone views, DS 1–5, IA, shared components (Brand, NavLinks, SubNav, SessionBar), States, Emails, Masking NFR, Edge cases |
| `content/` | Seed content pack (JSON + `src/` + README) from `content-pack-software-v0.1.0.zip` |

## Rules

- **Docs are the source of truth; the canvas is the visual spec.** If they disagree, flag the conflict in `docs/_meta/import-notes.md`; do not resolve it silently. Phase 1 docs win over Phase 2 drafts and over any new Phase 2 doc.
- Scope from the PRD; features and screens from the Feature registry; copy rules from UX writing; tokens and components from the design canvas (DS rows). Phase 2 drafts are not decisions yet.
- `design/` stays flat and byte-identical to the export: never rename, move or edit a board here (canvas.json keys, `dc-import` names and `href` links use bare file names). Change the canvas source and re-export by copying files over; keep `design/README.md` in sync with the registry.
- Use the IDs everywhere (tickets, PRs, tests): `F-xx`, `S-xx`, `US-xx`, `AC-xx.y`, `NFR-xx`, `ADR-0xx`, `SPEC-0xx`, `CR-0xx`, edge-case IDs. Never renumber or reuse an ID.
- **Mirrors (`mirror: true`):** copy the source faithfully. Do not summarise, rewrite or "fix" their body; changes start in the claude.ai source and are re-exported. Keep the front matter and any repo-local section (between `BEGIN repo-local` / `END repo-local` markers) on re-export.
- **New docs** start from `docs/_templates/`, go in the folder named in `docs/_templates/README.md`, and carry front matter (`title`, `type`, `status`, `owner`, `updated`, `related`).
- A feature add/change/remove starts with a change request and follows the Feature registry order: registry row → PRD → canvas → copy, then spec and tests.
- Privacy masking is an NFR built into code (NFR-05): never a setting, never an onboarding step.
- Sample data comes only from the fixtures in `docs/ux/ux-writing.md`; no real people, companies or URLs (`example.com` only).
- Work ticket by ticket: start from a user story ID and its acceptance criteria.
- Application code is allowed only for a ticket with an approved SPEC. Today that is P0 (SPEC-001, SPEC-002), P1 (SPEC-003, SPEC-004, SPEC-005, SPEC-006, SPEC-007) and deploy readiness (SPEC-009). Anything outside them needs `/efd-plan` first.

## Code map

| Path | What it is |
| --- | --- |
| `apps/api/` | FastAPI app (Python 3.13, uv, SQLAlchemy 2, Alembic). `openapi.json` is generated and committed |
| `apps/web/` | Next.js static export (TypeScript, pnpm). Tokens in `src/styles/tokens.css`, copy in `src/copy/en.json` |
| `tests/e2e/` | Playwright flows named by scenario ID, 390 px then 1280 px, with axe |
| `infra/` | `api/Dockerfile` (Lambda Web Adapter image), `edge/` (Cloudflare Worker), `local/` (local deploy target); `make release`, `deploy`, `smoke`, `rollback` (SPEC-008, `docs/runbooks/local-deploy.md`) |
| `compose.yaml`, `Makefile`, `mise.toml`, `scripts/`, `.github/` | Local stack, entry points (`make help`), CI |
| `.claude/`, `.mcp.json` | efd-team agents, skills (`/efd-plan`, `/efd-run`, `/efd-review`, `/efd-verify`, `adr-authoring`, `pr-conventions`), hooks (guard, lint on edit), Playwright MCP |
| `docs/architecture/` | Current: high-level architecture, system design, tech stack, database design, business rules. Parked drafts: `architecture-overview.md`, `system-design.md` |

## Engineering standard

Trust comes from the environment, in this order (CY, 2026-11-28):

1. **Codebase.** It is the example every agent copies: no anti-patterns, dead code or TODOs left behind.
2. **Deterministic checks.** A mistake that can recur becomes a lint rule, a type or a test (list in SPEC-001), not a line here. No comments in product code except tool directives and `WHY:` lines. Module and layer boundaries, `useEffect`, colour literals, JSX strings and the product name are all linted.
3. **Verification.** Run it: `/efd-verify` (`make check`, `make e2e`, screenshots at 390 and 1280 px, Playwright MCP). A PR carries its verification artifacts.
4. **Prose.** This file and the agent files hold only what needs judgment.

Small PRs, one lane each, Conventional Commits with IDs in the body, tests with the change, review by the verify agents before the owner. Be concise in code, docs and messages. Keep `docs/architecture/` (architecture, system design, tech stack, database, business rules) true in the same PR that changes the behaviour.

`make check` must pass before a PR. Never deploy, push to `main` or touch secret values: prepare the command, the owner runs it (the guard hook in `.claude/hooks/guard.py` blocks these). A PR is squash-merged only by the orchestrator, and only when CI is green and the review gate in `/efd-review` has passed (CY, 2026-11-28).

## Agent team (efd-team)

The main session orchestrates: it talks to the owner, writes specs and ADRs from the architect's draft, briefs each agent, merges, owns the repo docs, and re-runs `make check`. Subagents do the work. Models: Fable for design and review, Opus for code (CY, 2026-11-28).

| Agent | Phase | Model | Owns / checks |
| --- | --- | --- | --- |
| `solution-architect` | Plan | fable | SPEC and ADR drafts, build briefs; read-only |
| `backend-dev` | Build | opus | `apps/api/**` |
| `frontend-dev` | Build | opus | `apps/web/**`, `tests/e2e/**` |
| `devops-engineer` | Build | opus | `compose.yaml`, `Makefile`, `mise.toml`, `scripts/**`, `.github/**`, root tooling files, later `infra/**` |
| `e2e` | Verify | fable | Runs the stack, unit suites, Playwright and axe; never edits |
| `reviewer` | Verify | fable | Bugs, AC and scenario coverage, repo-doc drift; read-only |
| `security-reviewer` | Verify | fable | Auth, sessions, authorization, privacy, injection, supply chain; read-only |
| `design-reviewer` | Verify | fable | Screens vs boards, DS tokens, copy rules; read-only |
| `code-simplifier` | Verify | fable | Needless complexity; read-only |
| `business-analyst` | Verify | fable | Stories, AC, business rules and scenarios from the product's view; read-only |
| `qa` | Verify | fable | Tests the flows as a learner in a browser at 390 and 1280 px; never edits |

The orchestrator owns `README.md`, `CLAUDE.md`, `.claude/**`, `docs/**` (repo docs only) and `content/**`. An `ai-engineer` joins at P2. Build agents work in their own worktrees on disjoint paths; verify agents never edit.
