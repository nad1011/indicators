# H1 external liquidity monthly implementation plan

> Use executing-plans inline, TDD, and one independent reviewer before publication.

Goal: improve actual net wins/monthly profits using completed H1 extreme sweeps
as a denser, causally defined M5 entry source.
Spec: docs/superpowers/2026-10-08-h1-external-liquidity-research.md.
Architecture: isolated scanner, trade narrative and runner; shared verified account
engine has physical candidate priority. Controls reuse frozen near-breaker sources.
No original frozen modules/reports changed; no commits, push or live orders.

## Review focus

- H1 bars ending during the M5 sweep must not supply that candle's reference.
- Gap cancellation must not resurrect a physically consumed H1 extreme.
- Qualifying delayed breakout consumes pending even when H1 rejects it.
- Existing regional SL/account initialization must actually use frozen sweep ATR.
- Source hashes independent of rule must also determine actual account priority.

## Tasks

- [ ] Tests RED for both directions, completed H1 references, consumption/prefix
  causality, exact tick/body boundaries, replacement/cancellation/expiry.
- [ ] Scanner GREEN; rule IDs canonical; regional SL and explanatory journal.
- [ ] Runner14profiles/28costpaths/1708monthlycycles; monthly execution test RED/GREEN.
- [ ] Full suite/scoped lint; independent scanner/runner review before history.
- [ ] One retained primary run; independent source replay and account audits;
  admission/geometry/BE/TP/CSV/browser/hash checks; publish every month/trade.

Additional declared semantics: all valid reclaims require directional sweep body
and supporting half close in both branches. H1 is required at emission, delayed
signals may wait missing/opposing H1 before a geometric breakout, but the first
qualifying geometric breakout consumes pending even if H1 then rejects it. A new
single-sided reclaim cancels opposing pending and replaces same-direction pending
before body/H1/warmup acceptance. Ambiguous reclaim cancels every pending signal.
Exact one-tick/half-body edges inclusive; swept-level close and sweep-extreme wick
cancellation strict beyond the bound (no tick tolerance). Do not clear used levels
on M5 gaps. Strong delayed body uses frozen sweep priorATR; cutoff exactly6bars.
