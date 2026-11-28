## Conclusion

One sentence: what this PR changes and the outcome for the learner or the team.

## Why

- Key reason or finding, most important first
- Supporting point

## IDs

US-xx, AC-xx.y, F-xx, S-xx, scenario IDs, SPEC-0xx, ADR-0xx, CR-0xx

## Verification

- [ ] `make check`: result
- [ ] `make e2e` (when `apps/**` or `tests/e2e/**` changed): result
- Screenshots at 390 px and 1280 px from `tests/e2e/artifacts/`:
- Not verified:

## Risk and rollback

Blast radius, and how to undo (revert the squash commit, migration down, flag off).

## Checklist

- [ ] One lane, Conventional Commit title (it becomes the squash commit and the changelog line), IDs in the body
- [ ] Tests cover the acceptance criteria
- [ ] No comments except tool directives and `WHY:` lines
- [ ] `docs/architecture/*`, the spec or an ADR updated when behaviour changed
- [ ] No secrets, `.env` files, real names or real URLs (`example.com` only)
