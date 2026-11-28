---
title: <Module> API
type: api
status: Planned             # Planned | In progress | In review | Signed off
owner: <name>
module: <module>
related: [F-xx, US-xx, SPEC-0xx]
updated: YYYY-MM-DD
---

# <Module> API

> REST + JSON under `/api` (system design). Request and response types come from shared Zod schemas; this doc is the human-readable contract. One file per domain module.

## Conventions

- Auth: <learner session | teacher link cookie (`/api/r/*`) | cron secret header>
- Errors: `{ "error": { "code": "<snake_case>", "message": "…" } }` with HTTP 4xx/5xx
- Learner text is masked before any AI call (NFR-05) and never logged
- Times are ISO 8601 UTC; IDs are <uuid | slug>

## Endpoints

| Method | Path | Purpose | Auth | AC |
| --- | --- | --- | --- | --- |
| GET | `/api/<resource>` | | learner | AC-xx.y |

---

### `<METHOD> /api/<path>`

<What it does, one sentence.>

**Request**

```json
{
  "<field>": "<type> — <meaning>"
}
```

**Responses**

| Status | When | Body |
| --- | --- | --- |
| 200 | | `<Type>` |
| 202 | Accepted, async job created | `{ "id": "…" }` |
| 400 | Validation failed | error `invalid_input` |
| 401 / 403 | Not signed in / out of scope | error |
| 429 | Rate or budget limit | error `budget_exceeded` |

**Side effects:** <rows written, jobs queued, emails sent>

**Idempotency / caching:** <key, TTL>

**Edge cases:** <scenario IDs, e.g. M6>

---

## Error codes

| Code | HTTP | Meaning | UI copy key |
| --- | --- | --- | --- |
| `<code>` | | | `<prefix>.error.*` |

## Change log

| Date | Change | Breaking? |
| --- | --- | --- |
| YYYY-MM-DD | Draft | — |
