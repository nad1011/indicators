# Stop-risk sizing and confirmed IFVG monthly comparison

Previous goal turn: progress. Monthly-reset journals completed 4,758 independent
cycles / 344,740 trades and established that no stress configuration is positive.
The goal remains active; reporting alone does not meet the strategy objective.

Use backtest-expert, executing-plans inline, TDD and one final Sol review.
No Astra. User authorized continued research, exact risk1%, monthly reset,
TP>2R gross, no partial TP, conditional BE and H1/M5 regional entry/stops.

Ruling: the prior 7-day reserve divides away most short-stop risk and also puts
BE beyond an arbitrary future-fee buffer. Compare a separately versioned account
engine that preserves execution but sizes on actual initial entry-to-SL distance
plus declared exit slippage/commission. Actual accrued swap is charged normally.
Future swap is not known at entry; explicit actual-loss flags are required.
Neither stop sizing nor a floor-admission rule guarantees gap execution limits.

Ruling: use actual independent monthly accounts for every method, not additional
shadow episodes; user explicitly requested monthly trades/profit/account values.
Do not overwrite prior engine/source/output declarations. A new module fork is
small enough to audit against the old engine, and avoids changing old reproductions.

- [x] Tests: same funded outcomes as old engine with no swap, sizing stop+
  commission/slippage (excluding speculative reserve), actual rollover fees,
  and gap losses exceeding planned1%. Test before implementing the versioned engine.
- [x] Validate existing causal reclaim generator, extend journal entry reasons
  with original inversion and actual confirmation/sweep/pullback evidence.
- [x] Declare18 direct controls (3 frozen sources ×IFVG/sweep/origin SL ×2costs),
  max3 positions, fixed2.25grossTP and existing OR-defensiveBE.
- [x] Declare36 reclaim variants using broad fast24h source, mode3 ×expiry2
  ×SL(IFVG/origin/pullback)3 ×cost2, same max3/TP/BE and economic model.
- [x] Preserve all confirmed/cancelled decisions, deduplicate confirmed same-time
  opportunities by earliest parent inversion then stableID (no outcome selection).
  Run each month fresh at10k/floor9k; terminal marks not fictitious exits.
- [x] Export every trade with reasons and monthly results. Primary mean59 full
  months, 1accountR=$100; preserve partial endpoints. Report exact daily>=3
  coverage, deficits and realized risk overshoots. Statistical thresholds advisory.
- [x] Check arithmetic, actualrisk, chronology, source/code hashes, margin/floor
  and zero days. Review, fulltests/Ruff, browser and record results.

No fitted TierA label, production orders, Pine edits or promised live guarantees.
