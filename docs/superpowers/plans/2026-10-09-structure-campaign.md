# Structure campaign research implementation plan

**Goal:** Test the declared new-structure/retest hypothesis without replacing S04.
**Spec:** docs/superpowers/specs/2026-10-09-structure-campaign-design.md
**Architecture:** New causal annotation/ledger, isolated account fork and runner.
**Tech stack:** Existing Python/pytest research infrastructure.

- [ ] Tests first: mirrored structural pivots, prefix/gap/invalidation,
  new structure after fill, fresh evidence, lock after exit, live overlap,
  and full retest-leg stop including pre-break extremes.
- [ ] Implement src/indicators/structure_campaign.py and isolated account fork.
  Prior engines remain unchanged; default baseline delegates exactly.
- [ ] Fresh integrity diagnostic, hash-bound native evidence, regenerated sources
  and 22 accounts per profile; baseline equals archived raw accounts.
- [ ] Export monthly/trades/days/weeks/decisions, audit geometry/economics/locks,
  retain open trades as null PnL and all quality flags; classify every candidate.
- [ ] Run relevant tests and full checks, request independent review, fix issues.
- [ ] Record all outcomes and next falsifiable research step if none qualifies.
