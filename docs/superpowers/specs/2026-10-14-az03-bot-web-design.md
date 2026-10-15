# AZ03 local bot web app

User requests a small web app to start/stop and monitor the installed bot,
including orders. Existing explicit NAS100 live authorization applies; this
is a local operational UI, no strategy or financial configuration change.

Serve only127.0.0.1 on8780, Python standard-library HTTP server with a single
HTML/CSS/JS page. Reject foreign Host/Origin and require per-process random
token for mutations; only predefined actions, no shell/paths supplied by UI.
Do not expose account passwords/config internals or send information externally.

Dashboard shows process/heartbeat/live/observe/stopped/blocked state, equity,
daily/total floors/headroom, risk100USD/TP2.25R, readiness expiry, calendar/clock,
feed counts, quotes, current bot position, all account positions/orders and
recent deal history with a bot/manual distinction. Recent signal details,
entry/SL/TP/lot and outcomes come from durable state/events. Use Vietnamese,
responsive layout, UTC values rendered in browser local timezone, explicit
last-successful data time and degraded/stale errors. Poll two seconds;
terminal collector serialized, cached separately so server/UI stays responsive.

Controls: startlive, startobserve, stop, verify, preflight. Reuse existing CLI
and durable singleton locks; never clear halt/state/intent or reset archive.
Start live honors existing live authorization and current preflight gates.
Cannot switch modes/start a second bot while singleton held. Stop requests
graceful shutdown and leaves positions/serverSLTP. No order placement/close
or SL/TP amendment endpoints. Commands run hidden on Windows using argument
lists, no shell. Commands serialized with durable control lock; audit results.

Read-only MT5 queries bind login/server from config; wrong/unavailable account
is shown explicitly and no wrong-account rows published. Obtain native clock
offset for broker timestamps; do not imply historical DST certification.
Deals filter configurable lookback7/30/90days, capped500rows; show commission,
swap, fee, realized cash. Deals are individual execution records, not an
invented completed trade winrate. Pagination/rowcaps are explicit.

Test HTTP read/mutation guards, process/stale status, control concurrency/
authorization/state gates, malformed logs/JSON, accountbinding/errors and
native timestamp normalization. Browser tests use fake controller/MT5 only,
cover desktop/mobile, table rendering and stop/start workflow. No actual
start/stop/trade as a test. Install shortcut and launch web app without
restarting current live bot. Check real read-only account/health/status.

Execution ruling: user requested create the app; developer autonomy instructions
authorize reversible local implementation without redundant design approval.
Proceed inline with TDD, fresh review and full tests. No commits/merge/push of
existing unrelated research files; keep local plan/evidence.
