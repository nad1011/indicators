# RSI exhaustion independent pre-run review

Reviewed 2026-10-12 against the RSI exhaustion design and implementation plan.
Scope: source scanner, seven supplied tests, and runner artifact contract.
Fixed account/liquidity manager unchanged; existing dirty worktree intentional.

## Verdict

No Critical or Important findings. Ready for the four predeclared profile
simulation after fresh read-only input checks. This verdict does not certify
profitability, actual equity-floor compliance or independent market truth.

Source event kind now reads `completed_rsi_exhaustion_recovery`; the earlier
price-break-implying label was corrected before freeze. Directional pretrigger
extreme remains a ledger token, without requiring recovery to break that price.

## Verification

Seven supplied tests and four independent reviewer scratch checks pass, 11 total.
Ruff passes on scanner, supplied tests and runner. Independent checks retain a
nontrivial Wilder seed with both gains/losses, analytically computed trigger RSI,
third-bar recovery below the directional reference extreme, fourteen-bar gap
rewarming, and actual next-open fixed account entry/stop/target integration.
Scratch checks live at `reports/nas100/rsi-exhaustion-review/test_independent_review.py`.

Wilder RSI2 uses two close differences for its mean seed and alpha one-half
updates. Equal-zero seed yields 50. Current completed RSI arms or confirms while
ATR uses only fourteen earlier true ranges. Current trigger cannot fill the same
bar. First recovery consumes even if weak, ambiguous or filtered; confirmation
bars one through three are eligible and bar four expires. Both prior3 extreme
crossings are rejected only when that bar confirms recovery, matching the spec.

Terminal observation requires a later neutral RSI observation and all three
future trigger references opening strictly after that terminal close. Native
gaps clear RSI, ATR, pending/reset state. Entire prior3, trigger and subsequent
observed recovery interval form the protective stop; earliest extrema ties
preserve conservative actual formation clocks. Completed fresh H1 context and
cash/long filters match the existing integration contracts. Reviewed runner
freezes implementation/declaration, regenerates S04, saves complete sources and
source decisions, tests prefix output and reuses fixed monthly account unchanged.

## Minor coverage observations

Supplied tests do not directly demonstrate cash-close entry rejection, stale or
opposite H1 contexts, neutral-reset acceptance with fresh references, or exact
RSI threshold equality. Their implementation paths are consistent with the
design. Preserve targeted regressions when those paths change.

Realized gaps and accrued financing can exceed planned loss budgets despite the
correct admission floor. Actual post-run audit must disclose every observed
90% floor breach, as in the preceding inside-expansion study.

```powershell
$env:PYTHONPATH='src;tests'
.venv/Scripts/python.exe -m pytest reports/nas100/rsi-exhaustion-review/test_independent_review.py tests/test_rsi_exhaustion.py -q
.venv/Scripts/python.exe -m ruff check src/indicators/rsi_exhaustion.py tests/test_rsi_exhaustion.py scripts/run_rsi_exhaustion.py
```

Source/account/supplied tests were not modified by the reviewer.
