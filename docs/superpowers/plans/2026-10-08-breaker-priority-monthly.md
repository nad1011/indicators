# Breaker physical priority implementation plan

> Use executing-plans inline; independent final reviewer required.

Goal: remove rule-dependent simultaneous-entry ordering from breaker comparison.
Spec: docs/superpowers/2026-10-08-breaker-priority-research.md.

Architecture: isolated priority helper and protected account fork, frozen source
reuse, new monthly runner. Original research artifacts remain untouched.

## Review focus

- Physical priority must use restored datetimes, not serialized ISO strings.
- Parent IDs, source evidence and reviewer joins must remain intact.
- Every candidate, including rejected entries, must use declared priority.
- Strict/strong controls must match archived execution and money, not just means.
- Source audit reuse must verify every frozen file hash and audit status.

## Tasks

- [ ] Write priority/selection regression tests and observe RED.
- [ ] Implement canonical physical priority and isolated account sort; GREEN/full suite.
- [ ] Add new runner using five frozen sources, test monthly execution and declaration.
- [ ] Independent review; fix important findings with RED/GREEN before history run.
- [ ] Run one retained 20-path/1220-cycle history comparison; account, priority,
      admission, geometry, public journal, CSV/browser/hash checks; publish results.

No commits/push/merge in this accumulated research worktree. Record evidence in
.superpowers/sdd/2026-10-08-breaker-priority-monthly/progress.md.
