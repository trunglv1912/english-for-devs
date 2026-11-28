---
title: <Alert or operation> — runbook
type: runbook
status: Planned             # Planned | In progress | In review | Signed off
owner: <name>
related: [NFR-xx]
last_tested: YYYY-MM-DD
updated: YYYY-MM-DD
---

# <Alert or operation> — runbook

> Written for someone tired at 23:00. Short steps, exact commands, no theory. Never paste learner text, tokens or secrets into tickets, logs or chat.

## When to use

- **Trigger:** <alert name and threshold, e.g. "AI failure rate > 10% a day"> or <scheduled task, e.g. quarterly restore test>
- **Severity:** <SEV1 privacy leak / SEV2 core loop down / SEV3 degraded>
- **Impact on the learner:** <what they see; which state copy appears>

## Check first

1. <Dashboard or command> — expected: <value>
2. <Dashboard or command> — expected: <value>

## Fix

> Numbered, one action per step. Mark steps that cannot be undone.

1. <step>
   ```sh
   <command>
   ```
2. <step>

## Verify

- [ ] <signal back to normal>
- [ ] <learner flow works: e.g. message review returns feedback>

## Rollback / escalate

- Rollback: <how>
- Escalate to: <who, how>
- Privacy incident (masking failed, data exposed): stop AI calls first (fail closed, NFR-05), then write a postmortem

## Related

- Alert definition: <link>
- Spec / ADR: <ID>

## Change log

| Date | Change |
| --- | --- |
| YYYY-MM-DD | Draft |
