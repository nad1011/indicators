# Cash session mean independent pre-run review

No Critical or Important findings. Reviewed source/spec/tests/runner, ready for
declared simulation after input checks.20 supplied and3 independent checks pass,
23 total; scoped Ruff clean. Reviewer changes only scratch/review artifacts.

Independent mirrored JulyDST cash anchoring verifies09:30NY becomes13:30UTC,
frozen mean includes current arm close and prior14ATR excludes that close.
Large recovery wick widens full structural leg and retains both original pivot
tokens. Scratch: `reports/nas100/cash-session-value-review/test_independent_review.py`.

Six opening bars are required in sequence; opening direction freezes at sixth
close using earlier ATR. Mean starts cash only, unweighted observed close average,
not VWAP. Latest fully confirmed cash width2 pivots become usable only on later
arms; their leftwing stays in cash. Protective12/opposite72bar ages enforced.
Pending firsttouch1–6/bar7 expiry, failedfirsttouch and exactnext hold consume.
Busy-at-bar-start prevents terminalbar rearm; later awaybar can initiate a new
attempt. Intraday gaps disable the same session, while next date's complete09:30
session can restart. Context warmup/freshness/postgap checks are causal.

Full protective-pivot-leftwing through finalconfirmation plus both known prices
form the stop/lock union. Wick extension is allowed and absorbed, not a hidden
percentage stop. Original high/low formation clocks stay unchanged. Actual
nextopen cash rejection remains in unchanged fixed account, as do TP2.25 and
known earned liquidityBE. Software review does not prove outcome/floor/margin
compliance, independent venue truth or untouched validation.
