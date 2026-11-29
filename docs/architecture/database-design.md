---
title: Database design
type: architecture
status: In progress
owner: Tech Lead
related: [ADR-009, ADR-012, ADR-015, ADR-016, SPEC-002, SPEC-003, SPEC-004, SPEC-005, SPEC-006, NFR-05, NFR-08]
updated: 2026-11-29
---

# Database design

Postgres 17. The Alembic migrations in `apps/api/migrations/` are the source of truth; this page explains
them. Only built tables are listed; planned ones arrive with their spec.

## Conventions

| Topic | Rule |
| --- | --- |
| Keys | `id UUID DEFAULT gen_random_uuid()`; content rows keep their pack ID as a text key |
| Time | `timestamptz`, UTC; the learner's zone is `user_settings.timezone` |
| Email | `citext`, trimmed and lower-cased before any lookup |
| Secrets | Tokens are never stored: only `SHA-256(token)`. Rate-limit keys are keyed HMAC hashes |
| Ownership | Every user-owned table has `user_id → users ON DELETE CASCADE`; every query filters by it (ADR-009) |
| RLS | Enabled with no policies on every table: a backstop if a non-owner role ever connects |
| Migrations | Never edited after merge; each has a working downgrade |
| Deletion | Hard delete by cascade from `users` on purge (AC-10.13); no soft-delete flags |

## Entities (P0, P1)

```mermaid
erDiagram
  users ||--|| user_settings : has
  users ||--o{ teachers : saves
  users ||--o{ sessions : "signed in on"
  login_tokens }o..o| users : "by email, before the user exists"
  content_packs ||--o{ content_levels : contains
  content_levels ||--o{ content_units : groups
  content_units ||--o{ content_practice_items : drills
  content_levels ||--o{ content_words : lists
  content_packs ||--o{ content_placement_items : checks
  users ||--o{ study_sessions : studies
  users ||--o{ srs_cards : reviews
  srs_cards ||--o{ srs_reviews : "rated in"
  study_sessions ||--o{ srs_reviews : records
  users ||--o{ unit_progress : "steps of"
  users ||--o{ practice_runs : practises
  practice_runs ||--o{ practice_attempts : answers
  users ||--o| study_reminders : "reminded on"
```

| Table | Purpose | Key columns | Indexes and constraints |
| --- | --- | --- | --- |
| `users` | One learner | `email`, `consent_at`, `consent_version`, `onboarding_step`, `onboarded_at`, `deletion_requested_at`, `deletion_due_at`, `deletion_reminded_at` | `UNIQUE(email)`; partial index on `deletion_due_at` |
| `user_settings` | Onboarding answers and settings (1:1) | `explanation_lang`, `industry`, `role`, `role_other`, `goal`, `session_minutes`, `reminder_time`, `new_phrases_per_day`, `appearance`, `keep_original`, `timezone` | PK `user_id`; `CHECK` on enumerated values |
| `teachers` | Teacher contacts (AC-10.5) | `user_id`, `name`, `email` | `UNIQUE(user_id, email)` |
| `allowlist` | Invited emails (AC-10.9) | `email`, `note` | PK `email` |
| `login_tokens` | One-time links (sign in, delete account) | `token_hash`, `email`, `purpose`, `request_ip_hash`, `expires_at`, `used_at` | `UNIQUE(token_hash)`; index on `expires_at` |
| `auth_attempts` | Rate-limit window (A4); a failed reminder link is a row with no `email_hash` (BR-37) | `email_hash` (nullable), `ip_hash`, `created_at` | `(email_hash, created_at)`, `(ip_hash, created_at)` |
| `sessions` | Signed-in devices (AC-10.10) | `token_hash`, `user_id`, `last_seen_at`, `expires_at`, `user_agent` | `UNIQUE(token_hash)`; index on `user_id` |
| `email_outbox` | Mail to send (ADR-015 D4) | `template`, `to_email`, `payload`, `status`, `attempts`, `send_after`, `sent_at` | Partial index on `send_after WHERE status = 'pending'` |
| `content_packs` | Loaded pack and version | `pack`, `version`, `status`, `manifest` | PK `pack` |
| `content_levels`, `content_units`, `content_practice_items`, `content_words`, `content_placement_items` | Seed curriculum (ADR-015 D7) | `id`, `pack`, `level` (not on levels), kind, type or topic column, `order`, `status`, `version`, `body JSONB` | PK `id`; practice items indexed on `unit_id`; see the models for the rest |
| `study_sessions` | One evening session (AC-01.8), full or Quick 5 (BR-36) | `user_id`, `study_day`, `kind` (`full`, `quick`), `minutes`, `status`, `steps JSONB`, `started_at`, `finished_at` | Unique partial index on `user_id` where `status = 'active'`; `(user_id, study_day)` (also serves the counted-days read and the reminder's session check); `CHECK` on `status`, `minutes`, `kind` |
| `study_reminders` | The reminder claim: the last study day a reminder was queued (BR-35) | PK `user_id`, `study_day`, `sent_at` | One row per learner, upserted only to a later study day; RLS on |
| `srs_cards` | A learner's card for one content item, with FSRS state; paused while `suspended_at` is set (BR-33) | `user_id`, `item_kind`, `item_id`, `introduced_on`, `due_at`, `state`, `step`, `stability`, `difficulty`, `last_review_at`, `reps`, `lapses`, `suspended_at` | `UNIQUE(user_id, item_kind, item_id)`; `(user_id, due_at)`; `(user_id, introduced_on)` |
| `srs_reviews` | Review log, one row per rating; `session_id` is null for a rating in Review outside the session | `user_id`, `card_id`, `session_id`, `rating`, `reviewed_at`, `due_before`, `due_after`, `state_before` | `(card_id)`, `(session_id)`, `(user_id, reviewed_at)`; `CHECK rating BETWEEN 1 AND 4` |
| `unit_progress` | Acknowledged unit steps (AC-05.1) | `user_id`, `unit_id`, `concept_at`, `examples_at`, `use_seen_at`, `updated_at` | `UNIQUE(user_id, unit_id)`; practice passed is read from `practice_runs`, not copied |
| `practice_runs` | One guided-practice run of a unit (`kind = 'unit'`, `ref` = unit id) or one practice set run (`kind = 'set'`, `ref` = `missed` or a level) | `user_id`, `kind`, `ref`, `item_ids JSONB` (ordered snapshot), `status` (`active`, `passed`, `failed`, `done`), `right_count` (right first tries), `started_at`, `finished_at` | Unique partial index `(user_id, kind, ref)` where `status = 'active'`; `(user_id, kind, ref, status)`; `CHECK` on `kind`, `status`, `right_count >= 0`, active ⇔ `finished_at IS NULL`, and `kind_status` (a unit is never `done`, a set is only `active` or `done`) |
| `practice_attempts` | One answer to one item of a run; `id` from the client; `attempt_no` 2 is the return of a missed set question | `user_id`, `run_id`, `item_id`, `item_version`, `attempt_no`, `answer varchar(300)`, `outcome`, `graded_by`, `answered_at` | `UNIQUE(run_id, item_id, attempt_no)`; `ix_practice_attempts_user_id_answered_at` (also serves the 60-day first-try read); `CHECK` on `outcome`, `graded_by`, `attempt_no IN (1, 2)` |

## Retention

| Data | Kept for | Removed by |
| --- | --- | --- |
| Used or expired `login_tokens`, `auth_attempts` | 24 hours | `cli cleanup` |
| `sessions` | 30 days idle | `cli cleanup` |
| `email_outbox.payload` | Until sent; token mail (sign in, delete confirm) at most 15 minutes, checked at each drain | Drain |
| Sent and failed `email_outbox` rows | 7 days from `created_at` | `cli cleanup` |
| `email_outbox` rows and `login_tokens` of a purged user | At purge | `cli purge` |
| `allowlist` row | Kept after purge: the invitation lets the same email start again (A12) | Owner |
| `study_sessions`, `study_reminders`, `srs_cards`, `srs_reviews`, `unit_progress`, `practice_runs` | Until account purge; exported | `cli purge` (cascade) |
| `email_outbox.payload` of `email.reminder` (holds the 30-day reminder link) | Until sent | Drain |
| `practice_attempts.answer` (learner text, never logged) | Until account purge; exported | `cli purge` (cascade) |
| Everything owned by a user | 30 days after a confirmed deletion | `cli purge` |

## Trade-offs

| Choice | Instead of | Why | Revisit when |
| --- | --- | --- | --- |
| Settings as typed columns | One JSONB blob | `CHECK` constraints and simple queries; the list is short and stable | Settings pass ~25 columns |
| Content as key columns + JSONB | Fully normalised tables | The pack schema is still in expert review | A body field needs an index |
| Session rows | Signed JWT cookies | Sign out everywhere and idle expiry need server state | Never, for cookie auth |
| Hash-only tokens | Encrypted tokens | A leaked table cannot sign anyone in | — |
| Session steps as JSONB on the session | A steps table | Read and written together, at most four | A step needs its own query |
| `srs_cards.item_id` without a foreign key | One table per item kind | Content ids never change or disappear (loader refuses drops) | A second pack can be loaded |
| A paused card is `srs_cards.suspended_at` | A `state` value · a `leeches` table | `state` stays the scheduler's; the due reads add a filter, not a join or an index | Pauses need a reason or a history |
| One `practice_runs` table with `kind` | Unit counters now, a set-runs table later | One run mechanism (resume, scoring) for units and sets | — |
| `attempt_no` on the attempt, queue derived from attempts | The item appended again to `item_ids` · a second run for the misses | "One attempt per item and try" stays a key; first-try scores stay simple; the return keeps the resume point | A set needs more than one return |
| Practice passed derived from `practice_runs` | `unit_progress.practice_passed_at` | One fact in one place | The path query gets slow |
| Freezes derived by replaying counted days | A `streak_freezes` table written by a nightly job | No job, nothing to repair after a late session or a zone change (D86) | The freeze rule changes after real use: store a snapshot |
| A claim row per learner for the reminder | Looking for a sent reminder in `email_outbox` | The outbox is cleaned after 7 days and has no key that stops two runs | — |
| Signed reminder link | A stored token table | One low-value capability; no cleanup; the key is separate from every other secret | The link gains a second capability |
