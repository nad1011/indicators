# AZ03 transfer test on XAUUSD

The user explicitly requested starting the test after the raw-clock problem
was disclosed. Two clock interpretations were declared before accounts ran:
NY7 (raw server wall clock minus seven hours, localized New York) and EET
(raw wall clock localized Europe/Helsinki). They remain hypotheses, not verified
historical offsets. Both results are reported, with no selection by profit.

[Interactive report](../../reports/xauusd/az03-transfer-test-20261013/report.html).

| Clock hypothesis | Mean account R/month | Net win rate | Entries/month | Positive months |
| --- | ---: | ---: | ---: | ---: |
| NY7 | 1.56084 | 35.54217% | 31.76190 | 11/21 |
| EET | 1.61200 | 35.62874% | 31.95238 | 11/21 |

Full months are January 2025 through September 2026. NY7 has 667 fills and
664 closed trades; EET has 671 and 668. Both have three unresolved positions
marked at month end, included in account equity and excluded from realized
win rate. Mean R uses the monthly $10,000 reset equity change divided by $100.
Median month is 0.46209R. Winning realized UTC days: 136 NY7, 140 EET.
Observed New York weekdays: 454; empty entry days: 123/122.
October through October 13 is partial: 13 entries and -8.17955R in both cases.

The unchanged strategy falls short of the requested >4R/month and >40% wins;
participation is below the reference around 50 monthly entries. Source
attribution shows opening wins 39.8256% NY7 / 38.8889% EET versus S04
30.9375% / 31.8182%. This is shared-account fill attribution, not a standalone
source backtest or permission to optimize/remove a source.

## Strategy and costs

Reuse exact `sources`, `opening_scan(trend_filter=True)`, prepared shared
parents, `apply_enhancement(opening_trend)` and required S04/optional opening
native M5 protection. Original ATR, extrema identities, structural locks and
physical priorities remain governed by the same helpers. TP2.25, structural
union SL plus max(tick,.25 original ATR), earlier executable close >1R plus
known six-bar liquidity sweep/rejection BE, next-open management, max six
positions, 1% risk, $9,000 admission floor and 4% margin are unchanged.

Gold uses verified tick0.01/value1USD (100USD/price unit/lot), historical
native spread*point without NAS100's1.52 floor. Commission/slippage assumed0;
swap uses current.891 both directions Friday3x, charged at the research
engine's UTC-midnight proxy. Broker historical rollover/swap and tick bid/ask
are not validated. Account outcomes are provisional and do not certify
TradingView parity or deployment.

## Actual risk observations

No observed floor breaches, conservative floor-bound breaches, actual close
margin violations, planned-risk violations or regional lock violations were
found. This is historical evidence, not a protection guarantee.

There are 36 NY7 / 33 EET closed losses exceeding their initial equity risk
budgets: 31/28 financed ordinary stops and five gap stops. Worst in both
hypotheses: May22 2026 entry, May24 weekend gap exit, loss384.957USD versus
100.77462USD risk budget, excess284.18238USD. Financing accounts for24.057USD
of that loss. Keep these overruns visible; planned sizing did not cap gap loss.

All101M5/976H1 missing-minute flags are retained and converted with raw flag
IDs. NY7 setup exposure243 fills / holding5; EET246 / holding5. All admitted
full-month fills have possible prior H1 recursive quality influence. Each
derived cache passed the read-only aggregate-signature diagnostic; this and
same-provider minute consistency do not prove independent market validity.

## Verification

Independent read-only saved-path replay and primary replay both passed,
without a second account simulation: 35,519 NY7 /35,270 EET path events,
207/206 BE updates across full and partial cycles. Reviewed executable
entry spreads, tick rounding, lot sizing, structural stop, fixed TP,
earlier earned close, liquidity rejection, financing and realized accounting.

Independent raw-to-derived clocks/OHLC/spread/volume bindings, quality
lineage, live-region locks, close equity, actual close margin and summaries
also passed. Original/current snapshots and protected raw/NAS/Pine hashes
remain exact. Full-month counters exclude October and unresolved wins.

Browser checks passed all46 clock/month selections and184 table row counts,
chart counts, CSV bindings and desktop/mobile rendering, no JavaScript errors.
Full suite1,588PASS24.37s, scoped37PASS and Ruff. The first full-suite run had
an unrelated browser fixture allocated unsafe port2049; a full rerun passed
without changing source. Financial studies were not rerun.

Artifacts and audit scripts:

- `reports/xauusd/az03-transfer-test-20261013/NY7/` and `EET/` hold sources,
  gate/protection journals, monthly cycles, CSVs, quality and integrity checks.
- `reports/xauusd/az03-cross-asset-review/transfer-path-audit.py`,
  `transfer-data-audit.py` and JSON evidence hold independent replay checks.
- `run-artifact-manifest.json` binds the completed financial output and frozen
  implementation; publication evidence is bound separately.

No strategy tuning, NAS100 financial reruns, terminal orders or Pine edits
were made. Preserve both clock results and original raw validation evidence.
