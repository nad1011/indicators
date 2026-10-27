# AZ03 volume-only historical revisions

The user approved retaining volume-only revisions as warnings and recovering
the existing volume halt after reconciliation. AZ03 does not use tick volume
in entry selection, candidate identity, stop structure or liquidity BE.
An offline scan of the saved archive produced the same 54 canonical setups
after replacing every M5/H1 volume with zero. No financial backtest was run.

Archive remains strict by default. Only the AZ03 runtime opts into volume
warnings: retain original rows, record the revision and its disposition,
continue admitting new bars. Identical warnings are deduplicated. OHLC and
spread revisions remain blocking, including mixed price/volume revisions.

Recovery requires explicit successful Verify, a stopped singleton, bound
account and unchanged verified offset, no unresolved execution state, pending
orders or new bot deals. Manual positions are allowed only if their complete
identity, size, entry and SL/TP snapshots remain unchanged. Two full native
M5/H1 reads must agree with the archive except volume and agree with each
other. Missing, duplicate and unexpected native timestamps are refused.
The full previous state and audit hashes are saved before changing only halt.
Verify reports any remaining durable halt as a blocker after recovery attempts.

Review found a missing timestamp-set check: a native-only interstitial bar
could previously escape the hashes. Two regression tests reproduced initial
and second-read insertion; both now refuse recovery. Independent final review
reported no remaining Critical/Important findings.

Fresh verification: 116 scoped tests passed; full suite 1918 passed in 41.75s;
scoped Ruff and git diff whitespace checks passed. Tests cover manual SL/TP
preservation, unchanged execution state/archive, mixed revisions, missing and
extra bars, duplicate timestamps, changing accounts/positions/history, offset,
readiness expiry and accurate blocked Verify reporting.

Real MT5 recovery completed 2026-10-19 11:00 UTC. Both audits covered 4747 M5
and 399 H1 bars; only M5 Oct16 17:25 volume 9250→9251 and H1 Oct16 17:00
volume 109894→109895 differed. No price/spread revision. Subsequent read-only
feed validation admitted new bars to 4922 M5 / 414 H1, preserved all old rows,
manual position SL/TP and execution state. No trading API calls were made.
Local evidence is in `%LOCALAPPDATA%/AZ03-MT5/volume-halt-recovery.json` and
`volume-feed-validation.json`. Authenticated dashboard Verify then succeeded
with no blockers and no halt. The bot remains stopped; no live start was issued.

Risk 100 USD, TP 2.25R, structural SL, liquidity BE and regional locks remain
unchanged. Existing research archives and Pine were not modified.
