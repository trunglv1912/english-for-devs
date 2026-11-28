---
id: SPEC-002
title: F-12 Sign in, onboarding and settings, plus seed content load — tech spec
type: spec
status: In progress
owner: Tech Lead
reviewers: [CY]
related: [F-12, US-10, AC-10.1, AC-10.2, AC-10.3, AC-10.4, AC-10.5, AC-10.6, AC-10.7, AC-10.8, AC-10.9, AC-10.10, AC-10.11, AC-10.12, AC-10.13, S12, S13, S14, NFR-03, NFR-04, NFR-05, NFR-08, ADR-008, ADR-009, ADR-012, ADR-015, SPEC-001]
updated: 2026-11-28
---

# SPEC-002 F-12 Sign in, onboarding and settings, plus seed content load — tech spec

## Summary

Builds the account foundation of roadmap phase P0: one email-link flow for sign up and sign in with a
confirm page (ADR-012), invite-only access without account enumeration, the 3-step onboarding, Settings, and
the loader that puts the seed content pack into Postgres. The web app is a phone-first static export that
talks to the FastAPI app on the same origin (ADR-008, ADR-015).

## Scope

| In scope | Out of scope |
| --- | --- |
| US-10: AC-10.1 … AC-10.13 | Teacher report sharing switch in Settings (F-17, P3): not rendered |
| Scenarios A1, A3, A4, A7 (P0); A2, A5, A6, A8, A9, A11, A12 (P1); X12 session expired (sign-in part) | "New phrases per day" setting: stored and editable, used from P1 |
| Screens S12, S13, S14 with phone layout | Today (S01) content: P0 ships the shell and a "first session is ready" state only |
| Emails `email.signIn`, waitlist, delete-confirm, `email.deletionReminder` (text + HTML) | Reminder email sending (`email.reminder`, P1); the time is only stored |
| Seed pack load and read-only content API | Sending through SES, scheduling through EventBridge (ADR-010, ADR-011 still *Proposed*) |
| Account purge and reminder as CLI commands | The schedule that calls them |

**Source of truth:** Feature registry row F-12 · PRD US-10 · Scenarios "Account" (A1…A12) · Canvas S12
`SignIn`, S13 `Onboarding`, S14 `Settings` (+ `Phone-Settings`), `Edge-Account`, `Emails`, `States`.

## Requirements traceability

| AC / scenario | How this spec satisfies it | Test |
| --- | --- | --- |
| AC-10.1 | `login_tokens`: 32-byte CSPRNG token, SHA-256 stored, `expires_at = now + 15 min`, consumed by one atomic `UPDATE … WHERE used_at IS NULL AND expires_at > now() RETURNING` | API: expiry, single use, concurrent double confirm |
| AC-10.12, A1 | `/auth/confirm?t=` is a static page; it calls `POST /api/auth/confirm/preview` (never consumes) and signs in only on the button's `POST /api/auth/confirm` | API: preview twice then confirm works; e2e A1 |
| A2 | Session cookie is set by the confirm response, on the confirming device | e2e A1 (new browser context) |
| A3 | Confirm and preview return `410 link_invalid` for expired, used or unknown tokens; preview still returns the email for an expired or used token younger than 24 h so the page can prefill "Send a new link" | API + e2e A3 |
| A4 | `auth_attempts`: at most 5 link requests per email hash and 5 per IP hash in the last hour; over the limit the response is the same and no mail is queued | API |
| AC-10.9, A7 | `POST /api/auth/link` always returns `202 {"ok": true}` after the same writes; allowlisted emails get `email.signIn`, others get the waitlist email | API: same status and body for known, unknown, not-invited, limited |
| AC-10.8 | Confirm creates the user on first use (records `consent_at`, `consent_version`) and returns `next: "onboarding"`; a user with `onboarded_at` gets `next: "today"` | API + e2e |
| AC-10.2, A8, A9 | `PATCH /api/me/onboarding` saves each step and `onboarding_step`; Skip stores the defaults (Tiếng Việt, Software engineer, "Sound professional with clients", 10 min, 21:00); sign-in resumes at the saved step | API + e2e A8, A9 |
| AC-10.3 | `PATCH /api/me/settings` changes industry, role and goal; nothing else is touched | API |
| AC-10.4, AC-10.11, AC-10.13 | `keep_original` defaults to false; `GET /api/me/export` downloads JSON; deletion is request → email confirm → 30-day grace → purge; cancel any time before purge; reminder 7 days before | API |
| AC-10.5 | `teachers` CRUD scoped by `user_id` | API incl. cross-user |
| AC-10.6 | `GET /api/meta/options` lists explanation languages from data (`vi`, `en`); stored in `explanation_lang` | API + e2e |
| AC-10.7 | `appearance` = `system` \| `light` \| `dark` in settings; applied through `data-theme`, mirrored in `localStorage` | Web unit + e2e |
| AC-10.10, A11 | Sign out deletes this session row; sign out everywhere deletes all of the user's rows; 30-day idle expiry on `last_seen_at`; both land on Sign in | API + e2e |
| A5 | Client-side suggestion for common domain typos before sending | Web unit |
| A6 | "Resend" enabled after 30 s on the "Check your inbox" state | Web unit |
| A12 | Purge removes the user row; the same email later creates a new user | API |
| X12 | A `401` from any API call routes to Sign in with the email prefilled | e2e |
| P0 gate "seed content loads" | `python -m app.cli seed` loads the pack; `GET /api/content/summary` returns its counts | API + e2e |

## Design

### Flow

```
Browser (static export)                 API (FastAPI)                         Postgres            Mailpit/SES
  /signin ── POST /api/auth/link ─────▶ rate limit, allowlist ──────────────▶ auth_attempts
                                        token (hash) + outbox row, one tx ──▶ login_tokens, email_outbox
          ◀─ 202 {"ok": true} ─────────                                        drain after commit ───────▶ email
  email link → /auth/confirm?t=…
          ── POST /api/auth/confirm/preview ▶ lookup by hash (no write) ─────▶ login_tokens
          ◀─ {email}
  [Continue] POST /api/auth/confirm ──▶ consume atomically, upsert user,
                                        new session ─────────────────────────▶ users, sessions
          ◀─ Set-Cookie + {next}
  /onboarding or /today
```

### Modules touched

| Module | Change |
| --- | --- |
| `core` | Settings, DB session, security helpers (token, hash, cookie, CSRF middleware, client IP), error shape, logging without PII |
| `auth` | Link request, preview, confirm, sessions, sign out, sign out everywhere, allowlist |
| `account` | `me`, onboarding, settings, teachers, export, deletion lifecycle |
| `emails` | Outbox, templates, SMTP sender, drain |
| `content` | Pack loader and read-only endpoints |
| `meta` | Option lists (languages, roles, goals, session lengths, reminder times) |

### Data model

All tables have `id UUID PRIMARY KEY DEFAULT gen_random_uuid()` and `created_at timestamptz` unless noted.
Times are UTC. RLS is enabled with no policies on every table (ADR-009 backstop; the owner role bypasses it).

| Table | Columns (key ones) | Notes |
| --- | --- | --- |
| `users` | `email citext UNIQUE`, `consent_at`, `consent_version`, `onboarding_step smallint DEFAULT 1`, `onboarded_at`, `deletion_requested_at`, `deletion_due_at`, `deletion_reminded_at` | A user exists only after a confirmed link |
| `user_settings` | `user_id PK → users ON DELETE CASCADE`, `explanation_lang` (`vi`), `industry` (`software`), `role`, `role_other`, `goal`, `session_minutes` (10), `reminder_time` (`21:00`, null = none), `new_phrases_per_day` (10), `appearance` (`system`), `keep_original` (false), `timezone` (`Asia/Ho_Chi_Minh`), `updated_at` | Values validated against the `meta` option lists |
| `teachers` | `user_id → users CASCADE`, `name`, `email citext`, `UNIQUE(user_id, email)` | AC-10.5 |
| `allowlist` | `email citext PK`, `note` | Managed by CLI in P0 |
| `login_tokens` | `token_hash bytea UNIQUE`, `email citext`, `purpose` (`sign_in` \| `delete_account`), `expires_at`, `used_at`, `request_ip_hash` | No FK to `users`: the user may not exist yet |
| `auth_attempts` | `email_hash bytea`, `ip_hash bytea`, `created_at`; indexes on `(email_hash, created_at)`, `(ip_hash, created_at)` | Keyed HMAC-SHA-256 hashes, so the table holds no addresses |
| `sessions` | `token_hash bytea UNIQUE`, `user_id → users CASCADE`, `last_seen_at`, `expires_at`, `user_agent varchar(200)` | `last_seen_at` written at most once per hour per session |
| `email_outbox` | `template`, `to_email`, `payload jsonb`, `status` (`pending` \| `sent` \| `failed`), `attempts`, `send_after`, `sent_at` | `payload` set to null when sent or after 15 min (ADR-015 D4) |
| `content_packs` | `pack PK`, `version`, `status`, `loaded_at`, `manifest jsonb` | |
| `content_levels`, `content_units`, `content_practice_items`, `content_words`, `content_placement_items` | `id text PK`, `pack`, `level`, `kind`/`type`/`topic`, `order`, `status`, `version`, `body jsonb` | ADR-015 D7; loader upserts by `id`, one pack at a time, and refuses a load that drops ids or changes the pack |

Clean-up (`python -m app.cli cleanup`): delete used or expired `login_tokens` older than 24 h,
`auth_attempts` older than 24 h, expired `sessions`, sent and failed `email_outbox` rows older than 7 days
(from `created_at`).

### API

JSON only. Errors: `{"error": {"code": "<stable_code>", "message": "<for developers>"}}`. Unsafe methods
pass the CSRF check (ADR-015 D3). Authenticated routes read the session cookie; a missing, unknown or
expired session is `401 not_authenticated`. Full contract: `apps/api/openapi.json`.

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| GET | `/api/health` | — | Liveness, no database call |
| GET | `/api/meta/options` | — | Languages, roles, goals, session lengths, reminder times, phrase caps, defaults |
| POST | `/api/auth/link` | — | `{email}` → always `202 {"ok": true}` |
| POST | `/api/auth/confirm/preview` | — | `{token}` → `200 {email, state: "valid"}`; `410 link_invalid` with `{email}` when known and younger than 24 h |
| POST | `/api/me/deletion/confirm/preview` | — | `{token}` → `200 {email, state: "valid"}`; `410 link_invalid`; never consumes |
| POST | `/api/auth/confirm` | — | `{token}` → sets the cookie, `200 {next: "onboarding" \| "today"}`; `410 link_invalid` |
| POST | `/api/auth/sign-out` | ✓ | Ends this session, clears the cookie, `204` |
| POST | `/api/auth/sign-out-everywhere` | ✓ | Ends all sessions of the user, `204` |
| GET | `/api/me` | ✓ | `{id, email, onboarding: {step, done}, settings, deletion: {requested_at, due_at} \| null}` |
| PATCH | `/api/me/onboarding` | ✓ | `{step: 1 \| 2 \| 3, data \| skip: true}` saves and advances; step 3 sets `onboarded_at` |
| PATCH | `/api/me/settings` | ✓ | Partial update of `user_settings` |
| GET, POST | `/api/me/teachers` | ✓ | List, add |
| PATCH, DELETE | `/api/me/teachers/{id}` | ✓ | Edit, remove; `404` when not the caller's |
| GET | `/api/me/export` | ✓ | `Content-Disposition: attachment`; JSON with every row the user owns |
| POST | `/api/me/deletion` | ✓ | Queues the confirm email; `202` |
| POST | `/api/me/deletion/confirm` | — | `{token}` (purpose `delete_account`) starts the 30-day grace, ends all sessions |
| DELETE | `/api/me/deletion` | ✓ | Cancels a pending deletion |
| GET | `/api/content/summary` | ✓ | Pack id, version, counts per table |
| GET | `/api/content/levels` | ✓ | Levels with unit ids |
| GET | `/api/content/units/{id}` | ✓ | One unit |

Rules:

- **Session cookie:** name `__Host-efd_session` when `Secure` (plain `efd_session` in `local`/`test`),
  `HttpOnly; SameSite=Lax; Path=/; Max-Age=30 days`. Value is a 32-byte URL-safe token; only its SHA-256 is
  stored. A new session row is always created at confirm (no fixation).
- **Rate limit and enumeration:** the link endpoint normalises the email (trim, lower), takes a
  transaction advisory lock on the email hash and then the IP hash, counts the attempts of the last hour and
  takes one of four branches (limited, not allowlisted, known user, new user) that all end in the same
  response. A limited request is not recorded, so retries cannot extend a lock-out. Every other branch
  records the attempt and inserts one outbox row, so the work done is comparable.
- **Client IP:** `request.client.host`, or the single `X-Client-IP` header set by the edge, only when
  `TRUST_PROXY_SECRET` is set and `X-Origin-Auth` matches it in constant time. `X-Forwarded-For` is never
  read (clients can forge it). A missing, repeated or malformed value falls back to the socket address.
- **Deletion:** while `deletion_due_at` is set the user can still sign in and sees a banner with "Keep my
  account". `python -m app.cli purge` deletes users whose `deletion_due_at` has passed (cascade, plus their
  outbox rows and login tokens; the allowlist row stays so the same email can start again, A12), queues
  `email.deletionReminder` for users within 7 days of deletion (the mail states the real days left), drains
  the whole outbox and prints `{reminded, purged, outbox_sent}`. `deletion_reminded_at` is set only after the
  reminder was sent; until then every run re-queues it. A second confirmation keeps the first due date. The delete page calls
  `POST /api/me/deletion/confirm/preview` first (never consumes; `410 link_invalid` for a dead link).
- **Security headers** on every response: `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`
  (the confirm URL carries a token), `X-Frame-Options: DENY`, `Cache-Control: no-store` on `/api/*`, and a
  CSP on HTML when the API serves the export. The Cloudflare Worker sets the same headers later.
- **Logging:** request id, route template, status, duration, user id. Never the email, token, cookie or body.

### AI and prompts

None in this spec.

### UI

Static export routes (all client components; `trailingSlash: true`):

| Route | Screen | States |
| --- | --- | --- |
| `/signin/` | S12 | default; A5 typo suggestion; sending; "Check your inbox" with A6 resend after 30 s; error (network) |
| `/auth/confirm/?t=` | S12 · A1 | loading; "Continue to {product.name}" with the email; A3 expired with "Send a new link"; signing in |
| `/onboarding/` | S13 | step 1 language + role, step 2 goal, step 3 session + reminder, ready screen; A8 "Pick up where you left off"; Skip on every step; Back |
| `/today/` | S01 shell | P0: app shell (top bar and bottom tab bar on phone, side nav from 761 px, per the TabBar board) and the "Your first session is ready" card; deletion banner when pending |
| `/settings/` | S14 | Language and appearance; Your work; Evening session; Teachers (list, add, edit, remove); Data and privacy (keep original, download, delete with confirm dialog); Account (sign out, sign out everywhere); save feedback through an `aria-live` region |
| `/account/delete/?t=` | S14 · AC-10.11 | Preview shows the account, delete only on the button; dead link sends the user to Settings |
| `404.html`, error page | — | Not-found and error pages with a link home; every route has its own title |

- Guard: a client-side `useMe()` (TanStack Query on `/api/me`) redirects `401` to `/signin/`, an
  un-onboarded user to `/onboarding/`, and a signed-in user away from `/signin/`. Authorization is always
  enforced by the API; the guard is only navigation. A user with a pending deletion lands on `/settings/`
  with the "Keep my account" banner. Confirm ignores any `next` value and reads `/api/me`. `me` is refetched
  on window focus and re-checked on a back-forward cache restore, so a signed-out tab shows no account data.
- Session storage only, cleared on sign-out: `efd.lastEmail` (prefill on `/signin/?expired=1` after a `401`,
  X12) and `efd.returnTo` (`/today/` or `/settings/`, to return to the same screen after signing in again;
  never a URL parameter). Local storage holds only the theme.
- Time zone: the device zone is saved silently when it differs from `settings.timezone` (D15); no setting.
- Settings saves run one at a time per section with an optimistic update; a failed field rolls back.
- Tokens: `src/styles/tokens.css`, the same declarations as `design/tokens.css` (v0.2); no colour literals elsewhere.
- Copy keys `auth.*`, `onboarding.*`, `settings.*`, `today.*`, `common.*` in `src/copy/en.json`; wording from the boards.
- Vietnamese option labels carry `lang="vi"`.
- PWA: `manifest.webmanifest` built from `src/app/manifest.ts` (name from the product-name token at build time, `display: standalone`,
  theme colour from tokens), icons, `viewport-fit=cover` with safe-area padding on the bottom tab bar.

### Emails

Text and HTML per template, wording from the `Emails` board: `email.signIn` ("Your sign-in link"),
waitlist ("{product.name} is not open yet", body "Sign-up is by invitation for now": no board, no promise of
a follow-up because no waitlist is stored, flagged for the designer), delete confirm (same), `email.deletionReminder`. Links are `APP_ORIGIN` + path + `?t=`.

## Non-functional

| NFR | Impact and how it is met |
| --- | --- |
| NFR-01 latency | Each request is 1 to 3 indexed queries; `last_seen_at` write throttled to once an hour; no network call in the request path (mail goes through the outbox) |
| NFR-03 responsive | Phone-first CSS from 360 px; DS breakpoints 761 and 1024; targets ≥ 44 px; e2e at 390 and 1280 |
| NFR-04 accessibility | Real form controls and labels, radio groups for option cards, focus management on step change, `aria-live` for async results, axe in e2e |
| NFR-05 privacy | No learner text exists yet; emails and tokens never logged; rate-limit table stores keyed hashes only |
| NFR-06 cost | No paid service involved |
| NFR-08 security | ADR-012 token and session rules; CSRF (ADR-015 D3); authorization by `user_id` with cross-user tests; security headers |

## Alternatives considered

- **JWT in a cookie instead of a session row:** no database read per request, but "sign out everywhere"
  and idle expiry need a server-side list anyway (AC-10.10). Rejected.
- **Rate limit in memory or at the edge only:** Lambda environments do not share memory, and the edge rule
  is the outer limit (ADR-012). Postgres rows are exact and cheap at this scale.
- **Create the user at link request:** would let anyone create rows for any email. The user is created only
  when a link is confirmed.
- **Onboarding state in the browser only:** A8 needs resume on another device, so it is stored per user.

## Rollout

- Migration order: one initial Alembic revision for all tables above.
- Rollback: downgrade drops the tables (no production data exists in P0).
- Monitoring: none before deploy; request logs only.

## Risks and open questions

| # | Question | Owner | Due |
| --- | --- | --- | --- |
| Q1 | Waitlist and delete-confirm emails have no board; wording here is provisional | Product Designer | Before P3 |
| Q2 | Terms and Privacy Policy pages do not exist; the consent line links to placeholders and `consent_version` is `draft-0` | Product Owner | Before any outside user |
| Q3 | Threat model for auth (PRD security gate) is covered by the security review of this build; a standalone document is still owed | Tech Lead | Before P2 |
| Q4 | Timing equality of the link endpoint is "comparable work", not constant time; measure after deploy behind the Worker | Tech Lead | Deploy |

## Change log

| Date | Change |
| --- | --- |
| 2026-11-28 | Draft for the P0 build |
