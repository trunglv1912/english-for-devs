---
title: "Folder structure — modular monolith review"
type: review
status: In review           # Planned | In progress | In review | Signed off
owner: Tech Lead
reviewers: [Solution Architect]
reviewed: [apps/api, apps/web, content, scripts, tests/e2e, docs, root tooling]
related: [ADR-015, SPEC-001, ADR-008, ADR-009, NFR-05, F-12]
updated: 2026-12-18
---

# Folder structure — modular monolith review

Reviewed `main` at `63739be` (P1 merged). The repo already is a modular monolith and the shape is right:
two apps with native tooling (ADR-015 D1), one module per domain under `apps/api/app/modules/`, ports and
adapters with a single composition root, tests mirroring modules, and boundaries checked by import-linter
and ESLint. **No big restructure is needed.** The gaps are in what the checks do not cover yet: the module
dependency graph (cycles, direction), an inconsistent public API per module, feature-to-feature imports on
the web, and two path assumptions (`content/`, `tests/e2e/`) that will break or bloat once the app is
packaged for deploy. 0 Critical, 3 High, 5 Medium, 4 Low.

## 1. What is good (keep)

| Area | Evidence |
| --- | --- |
| Two apps, contract through committed `openapi.json` | `apps/api`, `apps/web`, `make check` fails on drift |
| Module shape is uniform | Every module has `router.py`, `service.py`, `repo.py`, `schemas.py`, `models.py` |
| Core never imports modules; only the container picks adapters | import-linter contracts 1–3 in `apps/api/pyproject.toml` |
| Internals protected per module | `protected` contracts: `models`, `repo`, `router` reachable only from the module, `main`, `models.py` |
| Vendor isolation | `fsrs` imported only by `phrases.scheduler` |
| Tests mirror modules | `apps/api/tests/<module>/` |
| Web layers point down | ESLint: `app → features → components → platform`; unknown folders under `src/` fail lint |
| Tables are owned by one module | `srs_*`, `practice_*`, `content_*`, `study_*` prefixes; registry in `app/models.py` |

## 2. Findings

### High

**H1. The module graph has no direction and has a cycle.** Contracts protect each module's internals but
say nothing about which module may depend on which. Current service-level edges (from imports in
`app/modules/*`):

```
study    → account, auth, content, emails, phrases, practice, tenses, meta
tenses   → practice, content, auth, meta
practice → content, auth, meta
phrases  → account, content, auth, meta
account  → auth, emails, meta, phrases, practice, study, tenses   (router: data export)
auth     → account, emails, meta
content  → auth, meta
```

`account ↔ auth` is a package cycle (`account.router` uses `auth.service.CurrentPrincipal`;
`auth.service` calls `account.service`). `account → study/phrases/practice/tenses` points from the most
basic module to the most composite one, only to build the data export. Each new module (levels, notebook,
review, journal) will add another edge into `account` and another chance of a cycle.
**Fix:** (a) Move the export fan-out to the composition root: each module exposes `export_rows(db, user_id)`
and `main.py` (or a small `app/composition/export.py`) wires them into the account router, so `account`
depends on none of them. (b) Move the current-principal dependency to a tiny `auth` public surface that
does not import `account` (or resolve the user through a port in `core/deps.py` wired by the container).
(c) Add a `layers` contract over `app.modules` that fixes the order, e.g.
`study | tenses | practice | phrases | content | account | auth | emails | meta` (higher may import lower),
or `acyclic_siblings` if the pinned import-linter version supports it
([import-linter contract types](https://import-linter.readthedocs.io/en/stable/contract_types/)).

**H2. The public API of a module is not one rule.** `schemas.py` is protected in `account`, `auth`,
`content`, `study` but not in `phrases`, `practice`, `tenses`, and `study`/`tenses` import
`practice.schemas`, `phrases.schemas`, `tenses.schemas` directly. Each contract is hand-written, so a new
module can ship with none. Good practice is one explicit public surface per module, everything else
internal ([Internal vs public APIs in modular monoliths](https://milanjovanovic.tech/blog/internal-vs-public-apis-in-modular-monoliths)).
**Fix:** Decide the surface once: `service.py` (functions) plus the DTOs it returns. Either re-export those
DTOs from `service.py`, or split `schemas.py` into a public `contracts.py` (cross-module DTOs) and private
HTTP models. Then generate the same `protected` contract for every module and add a unit test that fails
when a folder under `app/modules/` has no contract.

**H3. The API reads the content pack from the repo root.** `content/service.py` sets
`DEFAULT_PACK_DIR = Path(__file__).parents[5] / "content" / "content"`. Packaging `apps/api` alone for
Lambda (ADR-008) drops `content/`, so seed fails at deploy; the path also breaks if any folder moves.
**Fix:** read `CONTENT_DIR` from settings (default to the repo path locally) and have the deploy build copy
the pack into the artifact. Coordinate with the local deploy scripts work.

### Medium

**M1. Web features import each other freely.** `today → study, tenses, settings, practice`;
`study → phrases, practice, tenses, session`; `settings, deletion → auth`. ESLint guards layers, not
features, and no feature has an entry file, so any internal file can be imported.
**Fix:** one `index.ts` per feature as its public API; ESLint `no-restricted-imports` pattern
`@/features/*/*` (deep imports) across features; keep composite screens (Today, the study session) as the
only features allowed to compose others, mirroring H1's layer order.

**M2. `features/session` is not a feature.** It holds `AppPage`, `SessionGate`, `OptionsGate`, `guard`,
`useSession` (the signed-in shell and auth session), and 9 of 13 features import it. The name also clashes
with the study session (`features/study`, `/session` route).
**Fix:** move it to `src/platform/session/` (or `src/features/shell/`) and name it for what it is.

**M3. `tests/e2e/` mixes three things.** Playwright specs, Python DB helpers (`local_guard.py`,
`seed_*.py`, `reset_accounts.py`, `remind_tonight.py`) that import `app.*` internals outside import-linter,
and 140 committed screenshots (8.5 MB in `tests/e2e/artifacts/`) that grow the history every UI PR.
**Fix:** move the helpers behind `app.cli` test-only commands (guarded to `local`/`test`) so they go
through services; stop committing `artifacts/` (gitignore it; upload as CI artifacts and attach to PRs).

**M4. `content/` layout.** `content/content/` (data) is doubly nested; `content/src/` holds build and
validation scripts that run on system `python3` with no lockfile.
**Fix:** `content/pack/` for the JSON, `content/tools/` for scripts, and run them through `uv run` with
the API's environment (or a small `pyproject.toml`). Rename together with H3.

**M5. The architecture docs lag the code.** `SPEC-001 › Layout` lists 6 web features (there are 13) and
`high-level-architecture.md › Domain modules` still lists `levels`, `notebook` as P1 planned. Update in the
same PR as the moves (CLAUDE.md engineering standard).

### Low

| ID | Finding | Fix |
| --- | --- | --- |
| L1 | Auth table `sessions` next to `study_sessions` | Rename to `auth_sessions` with the next auth migration |
| L2 | `core/studyday.py` is a business rule (day starts 04:00), not infrastructure | Keep in core as the shared kernel, but name it so in `high-level-architecture.md` |
| L3 | `run.sh` at the root duplicates `make setup up dev` | Fold into `make` (`make start`) or document it in `README.md` |
| L4 | `docs/api/`, `docs/testing/`, `docs/changes/` hold only a README | Fine as placeholders; fill per SPEC or remove later |

## 3. Recommended target structure

Only the marked lines change; everything else stays.

```
apps/
  api/
    app/
      main.py            composition root: routers, export registry (H1)
      cli.py             + test-only fixtures commands (M3)
      core/              config (+ CONTENT_DIR, H3), db, security, ports, studyday (shared kernel)
      adapters/          smtp, system, memory (+ ses, sqs at deploy)
      modules/<name>/
        service.py       public functions                         ← public
        contracts.py     DTOs other modules use (H2)              ← public
        router.py, repo.py, models.py, schemas.py (HTTP), internals ← private
      models.py          Alembic model registry
    migrations/ tests/ openapi.json pyproject.toml
  web/src/
    app/                 routes only
    features/<name>/
      index.ts           public API (M1)
    components/          shared UI
    platform/            api client, copy t(), effects
      session/           signed-in shell, gates, guard (moved from features/session, M2)
    styles/ copy/
  edge/                  later: Cloudflare Worker proxy (ADR-008), its own lane
content/
  pack/                  JSON (was content/content, M4)
  tools/                 build, validate, review book (was content/src, M4)
  review/
infra/                   later: Terraform (ADR-008), devops lane
scripts/
  dev/ db/ lint/
  deploy/                local deploy scripts (other thread)
tests/e2e/
  *.spec.ts, support.ts, env.ts
  artifacts/             gitignored (M3)
docs/ design/ .claude/ .github/
```

Rejected: a shared `packages/` folder or Nx/Turborepo (two apps, ADR-015 D1); one Postgres schema per
module now (one owner per table and prefixes are enough at this size; revisit if a module is ever
extracted); splitting modules into separate deployables (NFR-06 cost, one Lambda).

## 4. Plan (small PRs, one lane each)

| # | PR | Lane | Risk |
| --- | --- | --- | --- |
| 1 | H3 + M4: `CONTENT_DIR` setting, `content/pack`, `content/tools`; update `seed.sh`, CI, SPEC-001 | backend + devops | Low; do it before the deploy scripts package the API |
| 2 | M3: stop committing e2e artifacts; move DB helpers into `app.cli` | frontend + backend | Low |
| 3 | H2: one public surface per module + generated contracts + "every module has a contract" test | backend | Low, mechanical |
| 4 | H1: export registry in the composition root, break `account ↔ auth`, add the `layers` contract | backend | Medium; covered by account export and auth tests |
| 5 | M1 + M2: feature `index.ts`, deep-import rule, move `features/session` | frontend | Low, mechanical |
| 6 | M5 + L1–L3: docs and small renames | orchestrator | Low |

Coordination with the local deploy scripts work: it owns `scripts/deploy/`, `Makefile` targets and later
`infra/`; PR 1 changes `scripts/dev/seed.sh` and the content path, so land PR 1 first or rebase it on
top. None of the moves above touch `design/` or the doc mirrors.

## 5. Status

CY approved the plan on 2026-12-18.

| Finding | Outcome |
| --- | --- |
| H1 module graph | Done in #62: `layers` contract, export in `app/export.py`. Routers may still import `auth.service` for the principal, so `account.router → auth` stays by design |
| H2 public surface | Done in #59: `service` + `schemas` public in every module, `tests/test_boundaries.py` |
| H3 content path | Done in #50: `CONTENT_DIR`; the deploy image (#49) copies the pack |
| M1, M2 web features | #63: `index.ts` per feature, deep-import rule, `features/shell` |
| M3 e2e folder | Helpers moved in #52. Screenshots stay committed: they are how a PR carries UI evidence today; revisit when CI uploads them as artifacts |
| M4 content layout | Done in #50: `content/pack`, `content/tools` |
| M5 docs | SPEC-001 and `high-level-architecture.md` updated in each PR; `levels`, `notebook` are still not built, so "Planned" is correct |
| L1 `sessions` table | Not done: the migration standard asks for expand/contract over releases for a rename, which costs more than the name |
| L2 `studyday` | Named as the shared kernel in `high-level-architecture.md` |
| L3 `run.sh` | Kept: `README.md` uses it as the one-command start |
| L4 empty doc folders | Kept as placeholders |

## Sources

- [import-linter contract types](https://import-linter.readthedocs.io/en/stable/contract_types/) (forbidden, protected, layers, independence, acyclic siblings)
- [Internal vs. public APIs in modular monoliths](https://milanjovanovic.tech/blog/internal-vs-public-apis-in-modular-monoliths)
- [How to keep your data boundaries intact in a modular monolith](https://milanjovanovic.tech/blog/how-to-keep-your-data-boundaries-intact-in-a-modular-monolith)
- ADR-015 D1, SPEC-001 › Layout, `docs/architecture/high-level-architecture.md` › Domain modules
