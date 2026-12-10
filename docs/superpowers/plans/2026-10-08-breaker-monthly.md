# Breaker Monthly Implementation Plan

Use executing-plans inline; independent final review via existing Sol agent.
Goal: improve actual net wins and positive monthly consistency by testing
failed-block retests, preserving all original account requirements.
Spec: docs/superpowers/2026-10-08-breaker-research.md.
Tech: Python, existing immutable SQLite and account/report engine.

- [x] TDD `src/indicators/breaker.py`: BreakerRule(near/midpoint), scan,
  regionalize(block/origin), entry_reason. Mirrored actual sequence, strict
  cross/body/tick, firstfailure consumption,24/25candidate,12/13retest,
  gap/H1, prefix/no future, sweep/used/doji/regional rounding.
- [x] TDD `scripts/run_breaker_monthly.py` and isolated breaker journal:
  8new+2 exact controls; actual nextopen1%entry/fullTP/public reasons.
  Scoped Ruff/format, fullsuite and independent preflight.
- [x] One retained primary; independent full source/H1/5geometrypolicies,
  author and reviewer account/admission/raw+publiccontrols, all violations.
- [x] Desktop/mobile report, monthly/annual CSV/HTTP/hash arithmetic;
  readable results and ledger. Never claim goal achieved on sparse or
  negative results. No live orders/Pine/Astra/push/merge/extra commits.

Review focus: source formation does not require original H1 side; opposite
H1 required at first failure and retest. First strict close consumes even
subtick/weakbody/H1reject; wick not consumption. No entry on failure bar,
24/12 inclusive boundaries, gaps clear state, exact original block/origin
evidence and failure ATR, used identity never recreated within segment.
