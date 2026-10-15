# Inside expansion independent code review

Reviewed 2026-10-12 against the inside-expansion design and implementation plan.
Scope: `src/indicators/inside_expansion.py`, `tests/test_inside_expansion.py`.
Read unchanged fixed account, execution initializer, campaign ledger and quality
contract to verify integration. Existing dirty changes were outside scope.

## Verdict

No Critical or Important findings. Source implementation is ready for the
declared simulation after required read-only input checks. This software review
does not certify market truth, historical profitability or quality completeness.

## Evidence

- Source tests: 7 passed.
- Existing campaign ledger and fixed liquidity management tests: 18 passed.
- Independent scratch checks: 5 passed, retained in
  `reports/nas100/inside-expansion-review/test_independent_review.py`.
- Ruff on source and supplied tests: passed.
- Actual fixed account smoke execution admitted a next-open fill, preserved the
  source whole-cluster stop, retained gross target at least 2.25R after outward
  tick rounding, and sized within the 1% entry risk budget.

Prior fourteen true ranges are frozen before the mother, rather than including
its expansion. Inside formation is immediately adjacent and strictly interior.
Pending clusters consume first weak/poor-location/filter-rejected close breaks
and two-sided one-tick sweeps, allow confirmation on subsequent bars one through
three, and expire on bar four. Native gaps clear pending state and ATR warmup.
Postterminal mother opening must be strictly later than the terminal close.

Stop and campaign intervals include mother, inside and all observed bars through
confirmation; protected extreme clocks use the actual candle attaining that
extreme, while broken extreme clock remains mother close. Earliest equal-price
extreme is retained conservatively. Both clocks meet the ledger's freshness
contract without relabeling old structure. Completed H1 context cannot come from
the future; stale hourly contexts cannot satisfy the slope filter. Cash source
and actual entry filters remain separate in scanner and fixed initializer.

## Minor coverage observations

Supplied tests do not directly prove fourteen-bar rewarming after a gap, cash
entry rejection at the 16:00 boundary, stale/misaligned H1 rejection, or fresh
mother acceptance following a terminal observation. These are readable in the
implementation; retain regression coverage when those paths change. Independent
checks supplement prior-mother ATR exclusion, strict equality rejection,
intermediate adverse extreme formation and terminal recycling prevention.

## Reproduction

```powershell
.venv/Scripts/python.exe -m pytest tests/test_inside_expansion.py -q
.venv/Scripts/python.exe -m pytest tests/test_structure_campaign.py tests/test_fixed_liquidity_management.py -q
.venv/Scripts/python.exe -m ruff check src/indicators/inside_expansion.py tests/test_inside_expansion.py
$env:PYTHONPATH='src;tests'
.venv/Scripts/python.exe -m pytest reports/nas100/inside-expansion-review/test_independent_review.py -q
```

Original scanner and supplied tests were not modified during review.
