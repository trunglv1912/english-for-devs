---
title: Reminder email schedule — runbook
type: runbook
status: In progress
owner: Tech Lead
related: [SPEC-007, F-01, AC-01.7, BR-35, BR-37, ADR-010, ADR-011, NFR-02, NFR-05]
last_tested: 2026-11-29
updated: 2026-11-29
---

# Reminder email schedule — runbook

> Written for someone tired at 23:00. Never paste a reminder link, a learner email or a secret into tickets, logs or chat.

## When to use

- **Trigger:** scheduled task, `python -m app.cli remind` every 15 minutes, every day. Also: the P1 gate counts.
- **Severity:** SEV3 when reminders stop (the core loop still works).
- **Impact on the learner:** no "Ten minutes tonight?" email; nothing else changes.

## Schedule contract

| Item | Contract |
| --- | --- |
| Cadence | Every 15 minutes. Reminder times are on the half hour and some zones are offset by 45 minutes; 15 is the largest step that is on time everywhere. Hourly still works, up to 59 minutes late; never slower |
| Safety | Safe to run more often, twice at once or late: one claim row per learner and study day sends once; a run more than 90 minutes after the chosen time skips that night |
| Needs | `DATABASE_URL`, the mail sender (`SMTP_*`; locally Mailpit on 127.0.0.1:1025, UI on :8025), `APP_ORIGIN` and `REMINDER_LINK_KEY` (32+ characters, not `AUTH_HASH_KEY`) |
| Output | One JSON line `{"failed": f, "outbox_sent": k, "reminded": n, "skipped": m}`; non-zero exit on error or when `failed` is above 0 (each failing learner is logged as `reminder failed user_id=… error=…` and the run goes on), and `REMINDER_LINK_KEY is not set; reminders are off` when the key is missing |
| Cost | One keyset read per 200 learners with a reminder time, then 16 statements for each learner inside the window |
| Who runs it | Decided at deploy time under ADR-010; until then by hand or a local loop |

Local loop for the gate:

```sh
cd apps/api
while true; do uv run python -m app.cli remind; sleep 900; done
```

## Check first

1. The last run printed a JSON line and exited 0.
2. Learners who should get one exist:
   ```sql
   SELECT count(*) FROM users u JOIN user_settings s ON s.user_id = u.id
   WHERE u.onboarded_at IS NOT NULL AND u.deletion_requested_at IS NULL AND s.reminder_time IS NOT NULL;
   ```
3. Claims for tonight: `SELECT study_day, count(*) FROM study_reminders GROUP BY 1 ORDER BY 1 DESC LIMIT 3;`
4. Outbox: `SELECT status, count(*) FROM email_outbox WHERE template = 'email.reminder' GROUP BY 1;`

## Fix

1. Key missing: set `REMINDER_LINK_KEY` in the environment (the owner sets secret values), then run `remind` again.
2. Mail stuck as `pending` or `failed`: fix the sender. Do not drain to catch up on tonight's reminders: a pending `email.reminder` older than 90 minutes is failed and its links scrubbed by the next drain or `cleanup`, so a late drain sends only the ones still inside the window. A failed reminder is not re-sent for that night (the claim stays); that is by design (NFR-02).
3. `"failed"` above 0: find the user ids in the log line `reminder failed user_id=…`, then reproduce with that learner's Today; the other learners were reminded.
4. Nobody reminded although learners are in the window: check that they have no session row for the study day and that tonight's plan is not empty (content visible, BR-14).

## Verify

- [ ] `remind` inside a learner's window prints `"reminded": 1` and Mailpit shows "Ten minutes tonight?".
- [ ] A second run prints `"reminded": 0`.
- [ ] The footer link opens `/reminder/` without a session cookie and Save changes the time.

## P1 gate queries

Counted full and light days per learner and week (BR-19, BR-26), from `study_sessions` only:

```sql
SELECT user_id, date_trunc('week', study_day)::date AS week,
       count(DISTINCT study_day) FILTER (WHERE kind = 'full')  AS full_days,
       count(DISTINCT study_day) FILTER (WHERE kind = 'quick') AS light_days
FROM study_sessions
WHERE status = 'finished'
  AND study_day >= :first_monday AND study_day < :first_monday + 14
  AND EXISTS (SELECT 1 FROM jsonb_array_elements(steps) AS step WHERE step->>'status' = 'done')
GROUP BY 1, 2 ORDER BY 1, 2;
```

A day with both kinds counts once as full in the app (BR-19); here it shows in both columns, so read `full_days` for the gate.

Where sessions stop, per night: reminded or not, started or not.

```sql
SELECT r.study_day, count(*) AS reminded,
       count(s.id) FILTER (WHERE s.status = 'finished') AS finished_after
FROM study_reminders r
LEFT JOIN study_sessions s ON s.user_id = r.user_id AND s.study_day = r.study_day
GROUP BY 1 ORDER BY 1 DESC;
```

`study_reminders` keeps only the last reminded day per learner, so run this daily during the gate and keep the output.

## Deploy note

The change and stop links carry the token in the query string (`/reminder/?t=…`), like the sign-in
link. The static host that serves the web app must send `Referrer-Policy: no-referrer` on `/reminder/`
and must not log query strings, the same as for the sign-in link at `/auth/confirm/` (the page also sets
the policy in a meta tag, which does not cover every request). Check both before the first real reminder.

## Rollback / escalate

- Rollback: stop the schedule. Nothing else depends on it; the migration can stay.
- Escalate to: Tech Lead.

## Related

- Spec: SPEC-007 (BR-35, BR-37). Scheduler: ADR-010. Production sender: ADR-011.

## Change log

| Date | Change |
| --- | --- |
| 2026-11-29 | First version with the SPEC-007 API |
| 2026-11-29 | Stale reminders are not sent late; `failed` count and exit code; deploy note on the link URL |
