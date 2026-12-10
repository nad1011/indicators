# Account reconnect repair

At09:22:07UTC15Oct2026, runtime persisted `account binding changed`. Terminal
journal16:22:07Bangkok records disconnect;16:22:11 records authorization to the
same account/server. Original runtime conflated unavailable account_info() with
wrong login and read it twice. Current config, durable binding and native MT5
are the same; no evidence of an actual account switch in the corresponding
journal. Do not claim proof of the exact missing API value, which was not logged.

Fix: typed AccountUnavailable for missing snapshot/disconnection, a single
runtime account read checking both login and server, waiting_for_account on
ordinary outage. Actual login/server mismatch remains a durable halt. Existing
unresolved intent/amendment or halt never gets erased by reconnect handling.

Explicit Verify may recover exact old account binding changed latch only after
complete fresh verification/preflight and the existing flat recovery guards:
bot stopped under singleton, matching configured/durable/native binding and
offset, connected terminal, no open/pending orders, no unresolved state or newer
bot deals; account and quote checked twice, full previous state saved before
altering halt only. Existing clock recovery behavior retained via shared helper.
No automatic login or account switch. Original regional locks and attempts kept.

21 reconnect regressions RED/GREEN, including missing snapshots at final
preflight and missing feed quote before archive mutation. Full suite1756PASS
36.87s, scoped execution/clock/browser46PASS4.80s and scopedRuffPASS.
Read-only review caught final-preflight availability path; corrected and
reviewed again with no remaining Critical/Important findings.

Native Verify16:12:02UTC passed, blockers[], bound account flat, balance/equity
97900.08USD; recovery changed only halt compared with complete state backup.
Live restart then correctly halted for newly observed broker volume revisions:
M5 08:05UTC5768→5769, H1 08:00UTC56005→56006. Stopped bot, preserved old archive.
All4722archived rows compared twice2.1s apart; only those volume fields differ,
allOHLC/spread unchanged. Exact pure51setup lists match. Prepared separate
feed-recovered-20261015.sqlite and retained oldfiles; no research account run.
Activation/live evidence in reports/nas100/az03-account-reconnect-20261015/.
Independent read-only SQLite/hash review confirmed source4722/target4811,
89additions, exactly2volume changes, integrity_check bothok and equality with
both saved native samples. One-time activation changed archive_file only in
config; halt/last_close/feed_recovery metadata in state, with full prior backup.
Risk/region/execution records unchanged. Verify16:16:50UTC blockers[], live
resumed16:17UTC. Native heartbeat reports waiting_for_close/haltnull, same
account, no positions/orders; real Edge dashboard renders LIVE without halt.
Generic Chromium launch lacked its optional browser binary; installed Edge
verification passed. No deployment control or order click used by browser.
No strategy research, risk/TP/SL/BE/account-limit change or synthetic test order.
