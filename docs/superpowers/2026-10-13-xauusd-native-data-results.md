# XAUUSD: native MT5 data check for AZ03

User requested a further test on XAUUSD and downloading/checking its local MT5
history. This authorizes asset validation of unchanged AZ03, not additional
NAS100 optimization, TP changes or a gold parameter search.

Report: [XAUUSD data check](../../reports/xauusd/az03-validation-20261013/report.html).

Downloaded 69 monthly native calls from FivePercentOnline-Real, December 2024
through October 13, 2026. Closed observations: 655,192 M1; 131,083 M5;
11,039 H1. The endpoint is raw native epoch rendered as
`2026-10-13T17:20:00+00:00`, not a certified historical UTC interpretation.
One forming H1 remains in the raw archive and is excluded from the closed cache.

All 130,982 M5 and 10,063 H1 with complete M1 observations reconcile exactly.
101 M5 and 976 H1 have missing-minute flags. Keep every flagged bar and missing
clock; no price interpolation, repair or performance-based exclusion occurred.
953 H1 flags are at native hour 01/23, consistent with partial session hours.
Observed minutes within incomplete bars have no conflicting extrema or available
boundary prices. Every M1 minute in a completed M5/H1 interval has its native
higher-resolution bar. No duplicate, unordered, misaligned clocks or invalid
price geometry were observed.

Read-only `scripts/check_history_integrity.py` returned `no_repeated_signature`.
This diagnostic and same-provider M1 reconciliation do not establish independent
market-data validity.

## Material clock finding

Machine UTC at acquisition was 14:22:01 while native tick epoch rendered
17:22:00: approximately three hours ahead. Independent HTTP Date headers agree
with machine UTC. The5ers' official
[Market Trading Hours](https://the5ers.com/faqs/market-trading-hours/) article
states GMT+2 winter/GMT+3 summer but does not specify historical DST transitions.
This conflicts with the general MetaQuotes documentation that Python rate data
are UTC without shift. Raw Monday opening clocks are compatible with a NY+7
server convention, but do not prove that rule. Bounded independent historical
Dukascopy requests timed out or returned HTTP403.

No AZ03 account run was made. Opening windows, liquidity days, gap calendars,
financing and monthly boundaries require correctly understood clocks. Do not
declare a gold win rate/profit from this unverified input. Do not silently
subtract three hours over the whole history or assume European/US DST.
Future conversion must preserve raw files, use declared evidence and create
a separate derived cache. Existing NAS100 session interpretations also need
checking before new calendar-dependent claims; old evidence is preserved.

## Contract calibration

XAUUSD tick size 0.01 and tick value 1 USD/lot yield 100 USD per price unit/lot.
Lot min/step 0.01, max 100. Native historical spread is converted with point
0.01: median 0.27, p95 0.52, maximum 2.72 price units, no zero-spread M5 bars.
The NAS100 floor of 1.52 is not transferred to gold.

Current point-denominated swap is -89.1 broker points both ways, equivalent to
a charge of 0.891 price units/day; Friday triple. It is a current-rate historical
proxy, not verified historical financing. Read-only broker margin calculation
for one lot agrees with 4% of contract notional. Historical commission/slippage
are unverified. No orders, positions or account settings were changed.

## Verification and preserved evidence

- Independent auditor checked all 69 raw SHA256 hashes, all 1,077 quality flags,
  native-to-cache clocks/OHLC/spread/volume equality and partial observations.
- Diagnostic cache SHA256:
  `ae59e1daf817dbcc24b3d0da7411cf20899397c9090bbe91f0110eefdd006c61`.
- Original acquisition implementation remains in `acquisition-implementation/`
  with exact declared hash. A shorter limitation string for Ruff changed the
  current script after acquisition; original/current hashes are both disclosed.
- Test script import was changed to explicit file loading so normal pytest
  collection works without setting scripts on PYTHONPATH.
- Full suite: 1,580 passed in 20.84 seconds. Scoped data checks: 18 passed.
  Scoped Ruff passed for both XAU scripts and the new tests.
- Independent reviewer evidence:
  `reports/xauusd/az03-cross-asset-review/timezone-review.md`.

Active AZ03 Pine, strategy/account modules and NAS100 datasets were not modified
for this check. Fixed TP2.25, structural SL, liquidity BE, 1% sizing and regional
one-fill locks remain the intended transfer-test rules.
