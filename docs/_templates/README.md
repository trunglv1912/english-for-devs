---
title: Doc templates
type: meta
status: Proposed
owner: Tech Lead
updated: 2026-11-01
---

# Doc templates

Boilerplate for the docs Phase 2 will add. Copy a template, rename it, fill every `<placeholder>`, and delete guidance lines (`> …`) before review. These templates are new; they do not change any Phase 1 doc.

## Which template

| Template | Use it when | Lives in | File name | ID |
| --- | --- | --- | --- | --- |
| [`adr.md`](adr.md) | One technical choice between real options needs a record | `docs/adr/` | `ADR-0xx-<slug>.md` | `ADR-0xx` (next after the highest in `docs/adr/`, drafts in `adrs.md` included) |
| [`tech-spec.md`](tech-spec.md) | A feature or module needs a build plan before code (RFC) | `docs/specs/` | `SPEC-0xx-<slug>.md` | `SPEC-0xx` |
| [`architecture.md`](architecture.md) | The shape of the system changes (new container, module or service) | `docs/architecture/` | `<slug>.md` | — |
| [`api.md`](api.md) | Endpoints of one domain module are designed or changed | `docs/api/` | `<module>.md` | — |
| [`runbook.md`](runbook.md) | An alert, job or manual operation needs repeatable steps | `docs/runbooks/` | `<slug>.md` | — |
| [`test-plan.md`](test-plan.md) | A feature is about to be built; maps AC and scenario IDs to tests | `docs/testing/` | `test-plan-F-xx-<slug>.md` | uses `F-xx` |
| [`change-request.md`](change-request.md) | A feature is added, changed or removed (follows the Feature registry process) | `docs/changes/` | `CR-0xx-<slug>.md` | `CR-0xx` |
| [`postmortem.md`](postmortem.md) | Something broke in production, privacy or cost | `docs/runbooks/postmortems/` | `YYYY-MM-DD-<slug>.md` | — |

## Rules for every new doc

- **Front matter first.** Every doc starts with the YAML block shown in its template: `title`, `type`, `status`, `owner`, `updated`, and `related` IDs.
- **IDs, never prose references.** Link work to `F-xx`, `US-xx`, `AC-xx.y`, `NFR-xx`, `S-xx`, `ADR-0xx`, scenario IDs (A1, M6…). Never renumber or reuse an ID, including the new `SPEC-`, `CR-` IDs.
- **Phase 1 docs win.** A Phase 2 doc that disagrees with the PRD, Feature registry, Scenarios or UX writing is wrong until the Phase 1 doc changes first. Flag the conflict in `docs/_meta/import-notes.md`; do not resolve it silently.
- **Status words** follow `docs/README.md`: Planned → In progress → In review → Signed off. ADRs use Proposed → Accepted → Superseded by ADR-0xx. A parked draft is not binding.
- **One fact, one place.** Link to the doc that owns a fact instead of copying it.
- **Change log.** Significant changes get a dated line at the end of the doc.
- **Sample data** only from the fixtures in `docs/ux/ux-writing.md`; product name only as `{product.name}`; URLs only `example.com`.
