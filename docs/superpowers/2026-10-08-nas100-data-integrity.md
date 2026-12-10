# NAS100 historical feed integrity failure

User intent: research patterns that work in 2025–2026 while preserving 1% risk,
monthly reset, 90% floating-equity floor, gross TP>2R and nearly daily three entries.
The 2022 performance benchmark cannot be used until its historical data is repaired
from independently verified observations.

## Reproduction and source

Immutable database: data/processed/nas100-five-year.sqlite,
SHA256 f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484.
At 2021-10-06 20:00 UTC, the first NAS100 M5 bar is
O14600.75/H14704.25/L14567.5/C14689.75. The same H1 bar has exactly these
values; the next M5 opens at14593 and the last M5 closes at14689.75.
The feed labels completed-hour values as known at minute05.

Direct MetaTrader5 copy_rates_range(TIMEFRAME_M5) returns the same anomaly as
the cache. Separate timeframe constants, normalization and SQLite primary keys
were inspected; no local timeframe overwrite was found. The exact upstream
broker/import origin has not been established.

NAS100: 2021 has1903/1903 hour starts with identical M5/H1 OHLC;
2022 has3249/5853;2025 has2/5627 and2026 has4/4321. Of the complete anomalous
hours,1818 in2021 and3195 in2022 have the first M5 close equal to the last
M5 close, with different intermediate closes. Rare isolated identical bars can
be legitimate; this repeated variable-hour signature is the concern.

The issue extends beyond identical OHLC: the first M5 contains both completed
H1 extremes in every complete NAS100 hour in January–September2022 and most
of October. Therefore an OHLC-only cutoff does not establish a safe boundary.
Summing M5 into H1 also passes despite this contamination and cannot certify
the intrahour availability of those prices.

## Attempted recovery

Direct M1 sample returned only13 bars spaced300seconds apart and reproduced
the same aggregate first bar. Historical ticks returned no data. M15/M30
also contain the suspicious extremes. These samples cannot independently
reconstruct the true first five minutes. No prices were invented or patched;
the original database, signals and monetary results were preserved.

## Consequences and continuation

All strategy conclusions using this cache are provisional, including apparent
2022 superiority, monthly averages, wins, frequency and year comparisons.
Accounting/source replay audits remain evidence of implementation consistency;
they do not establish historical market-data correctness.

The entry-shape study completed16 paths/976 monthly cycles/25979 entry instances.
Its mechanical audits passed; it does not provide a validated best strategy.
Do not optimize 2025–2026 to imitate the compromised2022 results.

Future studies must first inspect cross-timeframe integrity of the exact input
window and obtain independently validated replacement history where needed.
No recurring signature in recent years is a limited diagnostic observation,
not a clean-data certificate. Explore new ICT methods only against a validated
window; reused historical research is not an untouched out-of-sample test.

New read-only diagnostic:
`.venv/Scripts/python.exe scripts/check_history_integrity.py`
returns2 when at least24 suspect variable hours constitute at least50% of
complete hours in a calendar month. This is a quarantine alarm, not a trading
filter; isolated and flat-hour coincidences do not automatically fail a feed.
It preserves all evidence and does not remove bars or infer replacements.

Evidence: reports/nas100/data-integrity-research/ contains the independent
full-database review, annual/monthly counts, every complete-hour record,
direct terminal samples and author diagnostic. No live orders were placed.
The trading objective remains active and unmet.

Verification:875testsPASS12.87s;6newRED?GREEN,11independent diagnostic probes;
rawSQLiteoracle matches all monthlycount/evidence records. Recent2025/2026 M1
one-hour samples each rebuild12M5bars exactly; samples are not whole-window
certification. Independentdiagnostic reviewPASS, historicalfeedDATA_INTEGRITY_FAIL.
