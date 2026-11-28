---
title: Business rules
type: architecture
status: In progress
owner: Tech Lead
related: [US-10, AC-10.1, AC-10.2, AC-10.4, AC-10.9, AC-10.10, AC-10.13, NFR-05, NFR-06, SPEC-002]
updated: 2026-11-28
---

# Business rules

Where each product rule is enforced. The PRD and Scenarios own the rule; this page only maps it to code and
tests, so a change starts there (change request), never here. A rule without a test is not enforced.

## Built (P0)

| # | Rule | Value | Source | Enforced in | Test |
| --- | --- | --- | --- | --- | --- |
| BR-01 | Sign-in link lifetime | 15 minutes, single use | AC-10.1 | `auth.service` | `tests/auth` |
| BR-02 | Only the confirm button signs in | GET never consumes | AC-10.12, A1 | `auth.router` | `tests/auth`, e2e A1 |
| BR-03 | Link requests | ≤ 5 per hour per email and per IP; same response | A4 | `auth.service` | `tests/auth` |
| BR-04 | Invite only, no enumeration | Same screen and status for every email; waitlist email if not invited | AC-10.9, A7 | `auth.service` | `tests/auth`, e2e A7 |
| BR-05 | One flow for sign up and sign in | New email → onboarding; known → Today; consent recorded at first confirm | AC-10.8 | `auth.service` | `tests/auth` |
| BR-06 | Session lifetime | 30 days without use; sign out here or everywhere | AC-10.10 | `auth.service` | `tests/auth` |
| BR-07 | Onboarding | 3 steps, each skippable; progress saved per step | AC-10.2, A8 | `account.service` | `tests/account`, e2e A8 |
| BR-08 | Onboarding defaults | Tiếng Việt, Software engineer, "Sound professional with clients", 10 min, 21:00 | A9 | `meta.service` `DEFAULTS`, `account.service` | `tests/account` |
| BR-09 | Explanation languages | Tiếng Việt, English; list is data | AC-10.6 | `meta.options` | `tests/meta` |
| BR-10 | Changing work settings keeps history | Industry, role, goal editable any time | AC-10.3 | `account.service` | `tests/account` |
| BR-11 | Keep original text | Off by default | AC-10.4 | `user_settings` default | `tests/account` |
| BR-12 | Account deletion | Confirm by email → 30-day grace → purge; reminder within 7 days before, stating the days left; cancel any time before purge; a second confirmation keeps the due date; same email later is a new account (the invitation is kept) | AC-10.11, AC-10.13, A12 | `account.service`, `cli purge` | `tests/account` |
| BR-13 | Appearance | System (default), Light, Dark; per account | AC-10.7 | `account.service`, web theme | `tests/account`, web unit |
| BR-14 | Content visibility | Only `approved` items in production; drafts allowed in dev and staging; `retired` hidden | Content pack README | `content.service` | `tests/content` |
| BR-15 | Built-in behaviour has no settings | Masking, security, retention | AC-10.3, NFR-05 | No such column or route exists | Review |

## Planned (rule decided in Phase 1, built later)

| Rule | Value | Source | Phase |
| --- | --- | --- | --- |
| Session resume | Until 04:00 local | AC-01.8 | P1 |
| Streak | Counts finished sessions; up to 2 freezes cover missed days | AC-01.8 | P1 |
| New phrases per day | Default 10 | AC-04.3 | P1 |
| Overdue reviews | Capped at 40 a night; rest spread, oldest and weakest first | AC-04.5 | P1 |
| Unit unlock | ≥ 80% on guided practice and ≥ 1 correct real use | AC-05.2 | P1 |
| Level up | Core units done, practice accuracy ≥ 0.8, ≥ 5 real uses | `content/levels.json` | P1 |
| Masking before every AI call | Rule sets in order, fail closed, versioned | NFR-05 | P2 |
| AI budget | Hard monthly cap per user; ≤ USD 5 a month in total | NFR-06 | P2 |
| Natural full version | Unlocks after all priority issues are fixed | AC-03.4 | P2 |
| Teacher links | ≥ 128-bit tokens, hashed, expiring; masked snapshots only | NFR-08, NFR-05 | P3 |
| Report signals | Only with ≥ 3 data points in 2+ weeks | G6 | P3 |
