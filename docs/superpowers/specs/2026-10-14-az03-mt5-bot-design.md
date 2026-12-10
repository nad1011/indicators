# AZ03 NAS100 MT5 bot

User authorization: create and execute a plan; NAS100 AZ03 on the current
The5ers High Stakes Summer 100,000 USD evaluation; planned risk 100 USD per fill.

## Strategy and execution

Reuse the immutable Python S04, opening-range, H1 consensus, and native M5
protection modules. Required S04 protection and optional opening protection
operate on unmerged parents, preserving physical priority and original extrema.
TP is permanently 2.25R, rounded outward to the broker tick. SL remains beyond
the complete protective region plus max(tick, 0.25 original ATR). Regional locks
persist after exit and across restarts; only new original structure can unlock.
BE requires a previous closed candle above 1R, then a continuous six-candle
liquidity sweep and opposite rejection body of at least 0.25 original ATR.
BE modifications apply after confirmation; TP never extends or partially exits.

Use MT5 order_calc_profit to floor lots to the native volume step. Gross stop
loss plus configured round-trip fees, financing and adverse fill reserve must
be <=100 USD. This is planned risk, not a guarantee against gaps or slippage.
Unknown costs block live entry. Position Sizer can independently check money
risk and lots; its installed third-party files remain untouched.

Live execution defaults to one NAS100 bot position at a time (a conservative
execution restriction versus the research six). Account guards include manual
positions and orders, reject positions without SL, account/server/currency
binding, margin, account-wide stop exposure, and daily/total headroom. No monthly
account reset. General High Stakes advertised 5% daily /10% total loss must not
be treated as verified Summer-specific terms or an inferred daily baseline.
Live activation requires confirmed Summer rules, daily baseline/timezone and
fresh explicit-timezone high-impact USD calendar covering the current date.
Do not infer UTC timestamps from the timezone-less ForexFactory XML export.

## Clock and inputs

Detect current integer-hour broker offset from a fresh tick and UTC clock.
Normalize recent warmup only where NY7 and European +2/+3 mappings agree and
match the observed offset. Reject ambiguity/DST transitions, stale ticks,
unclosed bars, and inconsistent overlapping archive values. Keep a fixed
bootstrap anchor and an append-only normalized archive across restarts.
Only a fresh newly closed signal can enter within 15 seconds of its next open;
startup never trades a historical signal. Late entries are skipped, never retried.
Observed data are same-provider input, not certified historical market truth.

## Persistence and orders

New package src/az03_mt5; new CLI scripts/az03_mt5_bot.py. Existing read-only
reader, research engines, archived reports/databases and Pine remain unchanged.
Atomic state, process singleton lock and an intent written BEFORE order_send.
An unknown/rejected/partial result halts new orders until reconciliation;
never automatically resend an entry. Reconcile using magic, exact unique comment
and account-wide positions/orders/deals. Never modify manual/foreign positions.
Send SL/TP with market entry; no naked fallback. Pin target to actual fill when
confirmed; if protection or risk cannot be verified, halt with actionable status.

Observe mode has no order_send path and remains the installed default. Installation
provides start/stop/status shortcuts, local private account binding and audit logs.
Python and MT5 must stay running. Live activation is a separate financial action;
implementation and observation do not activate trading.

## Verification

Synthetic strategy parity against the reviewed AZ03 helper (no monetary run),
sizing/clock/BE boundary tests, fake MT5 order/restart tests, scoped Ruff, full
pytest and fresh code review. Read-only preflight on the actual terminal and a
running observer verify installation. All unresolved live prerequisites are
visible in status and the user guide.
