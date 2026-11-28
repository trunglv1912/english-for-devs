# CLAUDE.md — English for Devs

Project codename **English for Devs**. The product name is not final: always write it as the token `{product.name}` (working name *Clearline*). Never hard-code a name in copy, keys or strings.

**Phase 1 (product, business, UX/UI) is current. No application code yet.** Phase 2 tech drafts are parked and not binding. Templates for Phase 2 docs are ready in `docs/_templates/`.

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
- Do not write application code until Phase 1 is signed off and asked for.
