# Confirmed Zone Retest Implementation Plan

**Goal:** Test completed midpoint rejection before nextopen fill with fixedTP2.25R.
**Architecture:** New isolated defer/source adapter; existing S04/trend source
and fixed account/manager remain unchanged. Primary implementation and reviewer.
**Tech Stack:** Python, pytest, frozenrecentSQLite, researchHTML renderer.
**Spec:** ../specs/2026-10-12-confirmed-zone-retest-design.md

## Global Constraints

TP2.25,fullstructuralSL+.25ATR/tick,earnedliquidityBE only,strictregionlocks,
monthly10000/floor9000/risk1%/max6/margin4%,basecosts/recentcheckedDB.

## Review Focus

Samebar midpoint cannot fill; firstweak touch cannotretry; expiry6allowed/7denied.
Stop cancellation before qualification including samebar stop/touch ambiguity.
Future/stale/opposite/postgap context cannotlicense retest; cashfirsttouchconsumes.
Retest wick must joinSL; originalforming tokens mustnot be replaced bylaterprices.
Fullsource prefix isexact withfuturecontext; actualaccount gapcost/floor evidence.

### Task1: Deferred confirmed retest

Create src/indicators/confirmed_zone_retest.py,confirmed_retest_account.py,
tests/test_confirmed_zone_retest.py. New account differs from fixedaccount only
by executable price-improvement admission; never edit original account engines.
RetestRule(context='fvg',cash_only=False,ifvg_only=False),
defer(parents,bars,contexts,spec,rule) and scan(bars,h1,spec,rule) return setups/decisions.

- [x] RED mirroredsuccessfulretouch, weakfirsttouch/no retry, priceimprovement,
      SLunion/originaltokens, gap/futurestale/stopbar, expiry6/7, cash andprefix,
      actual bid/ask nextopen improvement on both directions.
- [x] Implement originalparenttransforms and strictcompletedfirsttouchstate.
- [x] GREENtests/Ruff; independent pre-run review and regressionrepairs.

### Task2: Actual account research

Create scripts/run_confirmed_zone_retest.py and reportfolder.

- [x] Freshreadonlydiagnostic/nativehashes; freezeallimplementation/declaration.
- [x] ActualS04+G01–G04prefix/source/account runs with isolated copied account.
- [x] Independentreconstruct allretouchsources andactualaccount/BE/locks/costs/
      quality/margin/floor, primaryrerun, fulltests/browser/immutablehashes.
- [x] Publish failures/winners againstunchangedjointgoals; retainoriginalPine.

Validation: 1,271 tests passed in 19.27s; scoped Ruff clean. Independent actual
audit and primary rerun passed. Four G profiles fail all combined goals;
229 entries, one unresolved, 6,897 paths and 43 liquidity BE updates checked.
Browser: 273 profile/month selections, 18 family filters, 36 policy combinations,
74 overview rows and 63 fixed-target-compatible rows; no JavaScript errors.
Original S04, Pine and previous account engines remain unchanged.
