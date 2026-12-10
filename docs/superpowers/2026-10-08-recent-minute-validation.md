# Recent NAS100 minute-resolution validation

Previous goal turn: progress. It found and independently confirmed aggregate
contamination in the old NAS100 M5 feed and changed the next safe action.
Goal remains active/unmet: improve actual wins and stable positive monthly
profits, >6 account R/month, nearly daily >=3 entries, 1% equity risk,
90% floating floor, monthly reset and full gross TP>2R.

Continuing research authorization covers read-only terminal acquisition and
validation. Scope this turn: verify every available M5/H1 bar in a declared
recent window against separately requested M1 observations; report all missing
minutes, changed values and coverage. Do not infer prices, mutate old cache or
run new monetary studies on unverified data. Direct MT5 M1 is finer-resolution
evidence from the same provider, not an independent exchange feed certificate.

Window: 2024-12-01 00:00 UTC through 2026-10-06 17:20 UTC (exclusive).
December2024 is warmup;2025/2026 are the research period. It is not selected by
strategy profitability. End matches archived research. NAS100 only; no SMT
strategy can reuse this validation for SP500.

Acquire raw M1/M5/H1 through exact native MT5 timeframe constants in calendar
month chunks to a new directory. Preserve numeric API fields and per-call
errors/counts. Filter inclusive API endpoints to declared half-open chunks.
Reject duplicate clocks rather than silently overwrite. Keep per-chunk gzip
hashes and a terminal completion record; run once and retain its process handle.

Validation: exact UTC timestamp alignment, OHLC geometry, native M1 spacing;
every M5 uses exactly five minute clocks and H1 exactly60. Compare O(first),
H(max),L(min),C(last) using decimal representations. Every missing minute is
reported, never filled. Compare all fresh M5/H1 against same-clock frozen cache
OHLC and record revisions; volume/spread are evidence, not equality requirements
across resolutions. Holidays/closures are observed gaps, not verified calendar.
No unqualified clean-data claim from aggregate matching alone.

Outputs: raw chunk manifest, all-bar reconciliation JSONL gzip, per-month CSV,
missing-minute evidence, changed-cache evidence, summary and independently
reviewed validation. If mismatches are material, correct input provenance before
strategy work; if recent OHLC reconciliation passes, declare precisely its scope
and limitations for the next research runner.

Implementation plan: RED unit tests for complete/missing/contaminated/duplicate
minute observations; GREEN comparator. One retained acquisition, deterministic
whole-window comparison, independent reviewer oracle and full-suite/lint checks.
Never Astra. Preserve all frozen strategy reports/code/data, no live orders,
Pine edits, push/merge/unrelated commits. No new daily/profit goals are inferred.
