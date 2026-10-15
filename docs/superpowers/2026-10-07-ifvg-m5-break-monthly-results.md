# Completed M5 structural-break monthly comparison

Twelve methods / 24 cost paths / 1,464 independent NY calendar-month cycles /
89,542 trade records executed. Every cycle begins at $10,000, floor $9,000
including floating. Risk budget is 1% equity at entry for regional SL and modeled
fill costs; no seven-day financing reserve. Reset never transfers a prior
month's losses, gains or open positions. Terminal positions remain marked,
with unknown realized profit and no invented exit. Mean monthly account R uses
equity change / $100 over 59 complete months; both partial endpoint months
remain in the report. All actual observed weekday zero/deficient days remain.

## Declared methods

M01/M02: direct frozen IFVG control. M03/M04: direct directional inversion
body ≥0.5 original ATR. M05/M06: completed break of a locked width-1 opposing
pivot and directional body ≥0.25 original ATR. M07/M08: width-2 / body ≥0.5ATR.
M09/M10: M05/M06 plus earlier source-qualified sweep ≤60minutes old.
M11/M12: M07/M08 plus earlier sweep. Odd codes keep full TP2.25R;
even codes can extend full TP4R after a completed supporting breakout close >1R.
BE requires a separate earlier completed close >1R followed by liquidity
sweep/rejection OR a strong continuation-FVG pullback. No partial TP, trailing
or holding deadline. SL is behind six completed contiguous M5 extrema plus
0.05 original ATR. Maximum three simultaneous positions.

The structural break must occur on inversion close or within six following
contiguous bars. Pivot is confirmed before inversion open, unconsumed and
≤72bars old; no later pivot replaces it. Latest completed H1 must be aligned,
observed in the current hour, structure ≤24hours old. A required sweep must
strictly precede the confirming close. Executable next open and canonical
parent-ID same-clock selection are recorded before trade outcomes.

## Results

| Method | Mean R historical | Mean R stress | Median R stress | Entries/month stress | Positive stress months | Days ≥3 stress | Floor cycles stress |
|---|---:|---:|---:|---:|---:|---:|---:|
| M01 | +9.109 | -4.129 | -9.458 | 67.37 | 7/59 | 33.44% | 2 |
| M02 | +10.589 | -3.346 | -9.587 | 67.31 | 8/59 | 35.28% | 2 |
| M03 | +11.252 | -0.287 | -9.429 | 61.69 | 11/59 | 36.66% | 2 |
| M04 | +12.524 | +0.411 | -9.460 | 61.90 | 11/59 | 38.20% | 2 |
| M05 | +7.758 | -0.808 | -9.496 | 61.19 | 13/59 | 44.20% | 1 |
| M06 | +8.355 | -0.209 | -9.363 | 56.46 | 13/59 | 42.43% | 1 |
| M07 | +5.031 | -1.333 | -9.398 | 50.53 | 14/59 | 42.58% | 1 |
| M08 | +4.945 | -0.636 | -9.269 | 48.05 | 15/59 | 41.20% | 1 |
| M09 | +2.828 | -3.029 | -9.385 | 48.86 | 14/59 | 37.51% | 0 |
| M10 | +2.151 | -1.403 | -9.278 | 45.95 | 18/59 | 36.05% | 1 |
| M11 | +1.753 | -2.201 | -9.149 | 40.34 | 19/59 | 34.05% | 2 |
| M12 | +1.509 | -1.991 | -8.588 | 39.05 | 18/59 | 33.05% | 2 |

M04 has the highest stress mean, +0.411020R / +$41.102 monthly, but median
−9.459741R, only 11/59 positive complete months, 61.90entries/month and
38.20% observed days with ≥3entries. Two cycles breach the conservative
floating-equity floor bound. Its nine complete 2026 months average −2.994102R.
Its historical mean +12.524042R is not consistent profit: median −9.152462R
and only 21/59positive months. Large profitable months pull up the mean.

No method satisfies the requested >6R/month, stable profits, nearly daily
≥3actualentries, and floor requirement. No viable method or fitted Tier A
is claimed. A positive exploratory mean does not establish a usable strategy.

## Verification and limitations

Full suite: 431 passed. Ruff passed on the new module/runner/tests.
Author monetary/export/management audit checks every trade and all 1,464cycles,
including entry-risk budgets, SL/TP geometry, monthly reset/floating accounting,
daily counts, CSV counts, hashes and exact four control paths M01→E01/M02→E03.
Archived M02/E03 raw records differ only in260extension-R annotation values
(maximum4.58e-13) after corrected Decimal arithmetic; economic fields, fills,
paths and month records are unchanged. Reviewer detail records all differences.
Separate author reconstruction checks all 110,850 parent decisions without
calling the selector module. Independent Sol reviewer reconstructs all73,900
structural decisions and8,691unique sweep geometries from immutable OHLC;
zero mismatches. Independent account audit is recorded separately.
It rebuilds3,892,676path events,2,602,738regular close book rows and every
entry-equity/floor-admission decision. The26floor-breachcycles and4,605actual
losses exceeding entry budgets remain visible across the comparison paths.
Browser passed 12methods/61months/distributioncards/2026filters/openfilters,
four account samples, entrydetails, and desktop/mobile with no JavaScript errors.

Evidence: final_audit.json, confirmation_audit.json,
reviewer-confirmation-audit.json, reviewer_monthly_audit.json and browser_check.json.
Additional full review evidence: reviewer-account-audit.json,
reviewer-controls-audit.json and reviewer_control_detail.json.
Entry reconstruction evidence: reviewer_entry_equity.json. Open-gap book rows
are included in minimum/entry reconstruction, but not individually rebuilt
in the regular-close book-row audit.
Audit/browser scripts are frozen alongside the artifacts. Production declaration
hashes match executed code and immutable source at completion.

Historical spread floor1.52points is a sensitivity assumption. Stress adds
2spreadpoints and1adversepoint/fill. Commission0, swap long3.575/short3.438points
with triple Friday, and margin4% are unvalidated proxies. Gap and accrued
financing may make actual losses exceed the1%entry budget or floor; no loss
clipping. Floor/peak and margin checks use conservative OHLC bounds; conflicting
intrabar extrema need not be simultaneous. Inherited floating regional buffer
arithmetic remains unchanged from controls. Reused outcome-informed research
history is not an unused holdout. MT5 source/provenance unchanged.

Report: http://127.0.0.1:8765/runs/ifvg-m5-break-monthly/report.html
No orders, Pine changes, push, merge or unrelated commits. Original strategy
goal remains active and unmet; this bounded experiment is completed progress.
