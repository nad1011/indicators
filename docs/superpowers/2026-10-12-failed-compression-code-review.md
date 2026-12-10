# Independent failed compression pre-run review

Reviewed 2026-10-12 using requesting-code-review instructions. Scope: new
failed_compression.py, fixed_structure_account.py, fixed_liquidity_management.py,
their two focused test files, design and implementation plan. Follow-up review
also inspected run_failed_compression.py and its shared monthly-account call.
No source or archived evidence was modified by this reviewer; no simulation,
orders, stress runs, or parameter research was performed.

## Critical

None found.

## Important — resolved before batch

The original scanner only consumed a two-sided penetration when its close was
also outside the box. An inside-close candle could sweep both boundaries and
leave the ambiguous box available for a subsequent failed-break entry.
Reproduction: sample()[14] changed to high=101.2, low=98.8, close=100 still
produced one setup with the original code. This contradicted the frozen design.

Coordinator added a failing inside-close regression and moved the ambiguity
check before outside-close direction selection. Independent reinspection
confirmed any pre-break box candle with both tick penetrations now consumes
the box. The reclaim leg remains eligible to traverse the full box and its
whole wick remains included in the protective region, as clarified by the
coordinator. The fixed test suite passes.

## API scope clarification

fixed_structure_account.simulate intentionally defaults regional stop,
minimum_extension_r=1 and be_mode="liquidity" under the new fixed-policy
contract. The original general baseline has different defaults. Exact S04
delegation refers to the explicit original S04 configuration supplied by the
runner, not generic omitted-argument compatibility. Coordinator clarified this
scope and moved immutable guards before campaign=False delegation, preventing
alternative target or BE policies from bypassing them. Independent inspection
confirmed the change; the 19 focused tests pass again. No outstanding issue.

## Findings and limits

Prior six-bar boundaries and fourteen completed true ranges are frozen before
the attempt candle; current-bar true range does not enter its own ATR.
First outside close, first reclaim consumption, 1–3-bar timeout, no same-bar
reclaim, gap state reset, and strictly fresh post-terminal reference opens
are causal. Earliest extrema ties use stable chronological min/max selection.
The stop includes references and every attempt/reclaim candle and rounds the
buffer outward. Structure token clocks and persistent actual-fill ledger use
the reviewed account implementation. Cash source/entry filtering is separate;
long-only and completed H1 filters consume rejected first reclaims.

K04 uses the reviewed trend_timeline producer, whose direction is unavailable
until 100 observed H1 bars. Scanner selection excludes future contexts and
requires the current completed-hour context. Supplying arbitrary fabricated
context dictionaries is outside that producer contract.

Campaign target/stop/management guards fix 2.25R, regional stop, no support,
no trailing and liquidity BE only. The wrapper's reviewed manager has no
supported event under support_mode="none", so the extension branch cannot
run. BE needs a prior strict >1R completed quote plus prior-six-bar known
liquidity sweep, close back inside, and opposite rejection body. Management
arms at close after processing that bar. Target stays unchanged; fees and
accrued financing enter BE. The account diff preserves reviewed execution,
spread/slippage/commission/financing, admission floor, lot sizing, margin,
open-gap chronology and closed-bar bounds.

Runner declares exactly K01–K04, all 2.25R, regenerates original S04 sources,
passes explicit control configuration, freezes module snapshots, and records
source decisions, prefix equality, native/raw hashes and quality lineage.
Monthly reset and partial-month handling remain in the shared reviewed runner.
This review does not certify market-data truth or actual-run outcomes. Actual
source/account audit and final artifact/hash verification remain required.

## Verification

`.venv/Scripts/python.exe -m pytest tests/test_failed_compression.py tests/test_fixed_liquidity_management.py -q`
completed with **19 passed** after the ambiguity fix.

Ruff check of all five scoped files and scripts/run_failed_compression.py
completed with **All checks passed**.

Assessment: no outstanding Critical/Important findings; ready for the declared
batch followed by the required independent actual-evidence audit.
