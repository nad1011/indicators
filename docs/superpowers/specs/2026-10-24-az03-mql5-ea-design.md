# AZ03 native MQL5 EA and monitoring dashboard

Date: 2026-10-24 (Asia/Bangkok).
Status: approved for planning by the user on 2026-10-24; implementation plans await review.

## 1. User intent and agreed scope

The user selected an EA written in MQL5 which computes AZ03 signals and executes
orders inside MT5. The web dashboard becomes monitoring only. Port correctness,
thorough testing and explaining missed entries are primary requirements.

The user explicitly removed the existing one-bot-position restriction. This
design introduces no replacement numeric position cap. Each additional entry
must pass account-wide risk, margin, execution and regional-lock checks.
Broker volume/position limits still apply. Multiple positions are not permission
to fill an already consumed structure or overlapping protected region.

The proposed reference is the existing reviewed Python AZ03 signal composition,
not a promise to reproduce every TradingView triangle. The user continued the
design after this reference was proposed, changing the position restriction.
The written-spec review confirms this reference and the operational choices
below before implementation begins.

This is an implementation migration, not strategy optimization. No changes to
frozen research results, original databases, Pine or third-party Position Sizer
files are included. No additional asset, entry filter, TP ratio or profit-based
parameter selection is included.

## 2. Observed problem and limits of the diagnosis

Read-only inspection of local logs for October 21-22 found three opening signals
with outcome `readiness_expired`. At 2026-10-22 15:23:57 UTC a missing MT5 rates
response became durable halt `MT5 completed history unavailable`. The process
was stopped at 17:54 UTC, October 22 (00:54 Bangkok, October 23).

These facts explain the recorded blocked signals and subsequent inactivity.
They do not prove every Pine/MT5 signal difference has the same cause. Pine uses
another feed/account simulation, six-position admission, monthly paper resets
and a declared tie order which differs from Python physical priority.

The migration must report each boundary separately: input availability, source
candidate, strategy rejection, merged setup, account admission, send attempt,
broker result, fill reconciliation and subsequent management. More trades or
better profit alone is not evidence of a correct port.

## 3. Architecture and ownership

### Native EA

One EA instance owns execution for the bound account/server, NAS100 symbol and
AZ03 magic. A second instance must refuse execution. The account must be USD
hedging; netting is unsupported because independently protected positions must
not silently merge.

Use small MQL5 modules under `mt5/`: closed-bar input/time mapping, pure strategy,
regional ledger, native sizing/account guards, execution/reconciliation,
bot-position BE, manual-position BE, durable state and telemetry. The exact file
split belongs in the implementation plan. Strategy modules have no order APIs
or network calls and can run in an offline validation harness.

`OnTick` observes executable quotes and new M5/H1 bars. `OnTimer` handles bounded
input refresh/reconnect work and telemetry. `OnTradeTransaction` marks histories
for reconciliation; transaction callback order is not assumed complete or unique.
Order/deal/position history is the authority for executed outcomes. There must
be no unbounded full-history scan in the entry decision path.

### Monitoring bridge and dashboard

The EA publishes versioned snapshots and an append-only event journal in a
dedicated MT5 Common Files namespace, scoped by account/server/magic. The local
web process reads these files. It does not initialize an MT5 trading adapter,
spawn a Python trading runner, write EA config/state/commands or grant live.
Malformed or stale files produce a visible monitoring error, not cached success.

The new dashboard removes trading controls, Verify/Preflight commands and manual
BE adoption/release endpoints. Process/terminal health, account limits, every
position/order, deals, source decisions, rejected setups, BE state and notification
delivery remain visible. Read-only filters and local display preferences remain.
Ticket/order/deal IDs are serialized as strings to avoid JavaScript precision loss.

### Telegram delivery

The EA durably emits notification events for confirmed entry fills, BE, SL/TP
changes, exits/SL/TP, execution uncertainty and operational blocks/recovery.
Do not report a requested order as a confirmed fill.

A separate native MQL5 notifier service consumes an outbox and records delivery
status. It has no trading functions. It uses the existing bot/chat where locally
configured; no new bot creation is required. HTTP/WebRequest work runs outside
the trading EA's event thread, since OnTimer in the same EA would still block
OnTick during a network request. The dashboard reads delivery status only.

Delivery failure never rolls back a confirmed trade or blocks entry/BE. Event
IDs and persisted cursors prevent ordinary restart duplicates. Telegram timeout
after possible acceptance is logged as uncertain; exactly-once remote delivery
is not promised. Scope remains AZ03 plus explicitly adopted NAS100 manual trades.
Token provisioning is local, excluded from Git/telemetry/logs and protected with
local Windows file permissions. Existing DPAPI ciphertext is not assumed readable
by MQL5; migration uses a documented local provisioning step.

## 4. Trading controls and lifecycle

Controls live inside MT5, not the web app. The EA starts in Observe mode unless
its native live configuration has been explicitly activated. Installing or
attaching the EA does not activate live trading.

- Observe: calculate and log decisions; no order or SLTP request.
- Live: new entries and eligible BE, subject to their respective guards.
- Pause entries: stop new entries while continuing eligible BE for positions
  already under management. The MT5 panel makes this distinction explicit.
- Removing/stopping the EA or disabling terminal algorithmic trading prevents
  its amendments; existing server SL/TP remain. No control closes a position.

The small MT5 panel also handles confirmed per-ticket manual BE adoption and
release, and local verified configuration/baseline input. These are the minimum
controls needed to preserve existing behavior when the web app becomes read-only.
The panel must not offer a manual market-entry, close or partial-close shortcut.

## 5. Signal contract and port reference

Freeze exact source hashes and fixture metadata before porting, including dirty
working-tree changes that are part of the selected reference. A Git commit ID
alone does not identify the current Python implementation. Record all transitive
strategy dependencies and the comparison harness version.

Reference composition is `src/az03_mt5/strategy.py`: original S04 sources and
opening-range source, opening H1 trend consensus, required S04 M5 protection
before the shared merge, then optional opening M5 protection. Preserve:

- Closed M5/H1 observations and H1-boundary ordering, without future information.
- Original IFVG/OB source rules, sweep history, expiry, gaps and H1 respect state.
- Opening windows 03:00, 09:30 and 14:00 New York; original first 15-minute range,
  first eligible break consumption, displacement and closed H1 trend conditions.
- Original ATR calculation/warmup, strict pivots, source extrema and entire
  protective-leg union. Protective pivots do not refresh original structure ages.
- Physical source priority, parent/child identities and collision ordering.
- Original region/evidence timestamps, one-fill locks and new-structure eligibility.

The MQL5 implementation must reproduce reference stable IDs and priority ordering
where they affect selection or migration. Implement/test canonical serialization
and hashing against Python fixtures, including datetime, null and numeric forms.
No replacement with array order or a different hash-based tie is permitted.

Comparisons record candidate/rejection evidence as well as final setups. Match
source, direction, known/formed times, sweep, H1 context, protective region,
initial SL and intended reference TP. Quantized prices, lot steps, selected
sources and discrete comparisons must agree exactly. Diagnostic raw floating
values use explicit per-field tolerances which never permit a changed decision.
Do not use a global epsilon to hide a one-tick rule difference.

Pine is a secondary comparison. A mismatch report separates input feed/bar
differences, declared paper-account differences and actual algorithm differences.
The EA must not copy Pine's different tie order merely to increase visual parity.

## 6. Risk, multiple positions and admission

Each new trade targets at most 100 USD native price loss at its reference quote
and structural SL. Use `OrderCalcProfit`, native volume min/max/step and volume
limits; floor lot so the selected volume does not exceed 100 USD. Reject if
minimum lot exceeds that budget. Do not alter SL distance to force a chosen lot.

Fees, swap and entry/stop slippage are additional and separately visible. Preserve
the configured reserve policy with verified broker economics, not an assumption
that 42 USD/lot will always remain correct. Planned price risk, cost reserve,
estimated total risk and actual adverse fill difference are separate fields.
Actual fill slippage can make the realized price risk exceed 100 USD; record it.

SL remains outside the original complete protective region plus
`max(tick, 0.25 * original ATR)`, rounded outward. TP remains 2.25R from actual
fill to original SL, rounded outward. Submit protection with entry; no naked
fallback, partial profit or target extension.

Before every send, recompute account-wide exposure for all bot and manual
positions from current executable liquidation quotes to their active stops.
Include conservative remaining cost reserves for current exposure and the new
trade, without charging accrued swap twice against equity. Unknown exposure,
unprotected positions or unsupported instruments block new entry with a reason.

Use the more conservative of balance/equity, account-wide remaining exposure,
new planned price risk plus reserve and the existing 200 USD operational buffer
when testing daily and total floors. Current verified Two-Step total floor is
90,000 USD and Summer daily loss is 3% of the verified daily baseline. Rules and
binding remain explicit configuration with evidence, not inferred from DEMO mode.

There is no `bot_position_limit` rejection based on a count of one or six.
Every additional entry still passes broker/account limits and the regional ledger.
Same-direction/same-close source collisions use the original strategy merge.
Distinct surviving setups are admitted sequentially in deterministic priority;
no concurrent sends or reuse of pre-fill free margin/headroom. A previous send
must be reconciled or reserved as pending exposure before evaluating the next.

Refresh account, orders, positions, quotes and margin after durable intent save
at the final send boundary. Any account pending order blocks new entry until
resolved, preserving the current conservative treatment of contingent exposure.

## 7. Time, new bars and daily limits

Use broker-native timestamps for order history, transaction identity and daily
server rollover. Use explicit, versioned, evidence-backed broker-to-UTC and
UTC-to-New-York mappings for session-dependent strategy calculations. Never
blindly equate server midnight with a 17:00 New York boundary.

MQL5 `TimeGMT` in Strategy Tester can equal simulated server time; do not infer
historical offsets from it. The harness provides the same declared mapping and
normalized input times to both languages. Test NY/EU DST divergence weeks and
year boundaries. Unknown historical mapping produces a scoped input blocker;
porting to MQL5 does not certify the broker's historical timezone policy.

Use native history synchronization, a successor bar and bounded observations
to establish completed M5/H1 inputs. Read both frames coherently at an H1 close.
Strategy decisions are based on closed bars. Retain the existing fresh entry
window of 15 seconds after setup close; never trade startup/backfilled signals.
Log input-wait and processing duration separately so late entry is explainable.

Replace the blanket manual 12-hour Verify dependency with component readiness:
bound account, synchronized/fresh input, time mapping, broker economics, daily
baseline, calendar and reconciled execution. Automatically refresh components
whose evidence can actually be acquired; never renew flags without evidence.

Persist account samples and ledger markers around server rollover. When native
history proves no exposure at the boundary and a complete cash ledger reconciles,
reconstruct that day's starting balance and equity as equal, as the current
verified Python path does. Account for deposits, withdrawals, fees and swaps;
do not assume an account without positions now was flat at midnight.

For exposure across midnight, nearby account samples are diagnostic evidence,
not automatically exact broker midnight equity. For the first release, require
official The5ers daily evidence entered in MT5 and checked against the current
bound account/day and ledger. This applies even if the EA was online, until a
separate boundary-sampling contract is independently validated and approved.
Being native cannot recover historical equity that MT5 never stored. Do not
substitute current equity, stale samples or balance, and show this outstanding
daily prerequisite explicitly rather than a generic Verify failure.

Loss of a valid daily baseline blocks entries, not all monitoring. BE has its own
guards: binding, fresh quotes/data/time, ownership, original risk/ATR evidence,
broker permissions, applicable news restrictions and no unresolved amendment.
A midnight baseline alone is not needed to improve an already protected stop.
Observe mode still cannot amend. Ambiguous ownership/execution blocks affected
management as well as entries; the split never bypasses reconciliation.

Fetch and persist the verified high-impact USD calendar with explicit timezone
and freshness/coverage. Network fetch runs outside the trading event thread via
the native service. Missing/stale coverage blocks entries and relevant BE under
the current news policy, with independent status. No unbounded HTTP call belongs
in a signal or send path.

## 8. Position BE and manual trades

Keep a registry per native position identifier/ticket, not one global position.
Each record retains original SL/risk, entry, original ATR, source identity,
earned state, last managed close, active/pending SL and reconciliation history.

BE requires a separate earlier close above 1R, then a known six-contiguous-M5
liquidity sweep and opposite rejection body at least 0.25 original ATR. A profit
threshold alone never arms BE. Account for bid/ask on SELL liquidation, preserve
the configured cost-aware BE level and apply only after the confirming close.
Only improve SL, respect stop/freeze limits and keep TP/volume unchanged.
Do not apply an old rejection retrospectively after downtime.

Manual NAS100 trades require explicit per-position adoption in MT5, original SL
confirmation and a frozen adoption ATR. No automatic management of every manual
trade. Preserve their own lot/risk/TP and use SLTP-only amendments; no close,
partial close or replacement entry. Release removes management consent and
retains server protection. Position changes or uncertain amendments require
reconciliation before further changes.

## 9. Persistence, reconciliation and error recovery

Maintain a versioned, checksummed durable journal/snapshot for execution intents,
attempts, consumed regions, daily evidence and per-position/manual-BE records.
Write and flush intent before send. Publish snapshots with sequence/checksum
and a commit marker so readers can reject incomplete writes. A corrupted state
must not silently initialize an empty ledger.

Reconcile account/server/magic, symbol, position identifier, tickets, order/deal
IDs, comments, direction, volume and protection. Handle fragmented transactions,
partial fills/exits, duplicate callbacks and timeout-after-fill without sending
an automatic duplicate. FOK is preferred where supported; unsupported fill mode
is explicitly rejected rather than silently switching to partial execution.

Full exits retire tracked positions only after native history proves them.
SL/TP/external close reasons come from broker deal reason plus matching position
history. Keep actual swaps, commissions, fees, slippage and overruns visible.

Transient disconnected/unsynchronized/empty history reads enter a waiting state
with capped retry frequency and recover automatically when coherent data returns.
They do not become permanent execution halts. Distinguish no fresh market quotes
during a closed session from evidence of a clock-offset change. Observe-only
health and history can still update while trading is unavailable.

Price/spread revisions affecting consumed decisions remain integrity blockers;
tick-volume-only changes are journaled while the original decision input is
retained. Native storage must not silently rewrite evidence behind existing
locks. Confirmed configuration/binding changes, corrupt state, conflicting fills
or unknown sends require reconciliation and cannot be cleared by reconnecting.

Each state has a structured reason, first/last occurrence, affected capability,
retry/recovery condition and last successful input time. Notify block/recovery
transitions without sending one message per failed poll.

## 10. Telemetry and monitoring contract

Snapshots contain schema/EA versions, monotonically increasing sequence, bound
identity, mode, heartbeat, server/UTC time provenance, latest closed M5/H1,
input/readiness components, balance/equity/floors/headroom, native quotes,
all bot positions, account positions/orders, pending intents and last events.
Monetary/quote values include currency and native precision; timestamps are
explicitly UTC or explicitly broker-time, never ambiguously relabeled.

Event types include `source_candidate`, `strategy_rejected`, `setup_selected`,
`entry_blocked`, `entry_intent`, `entry_result`, `entry_filled`, `BE_pending`,
`BE_confirmed`, `SLTP_changed`, `position_exit`, `waiting`, `blocked`, `recovered`
and `notification_status`. IDs link setup, source, position and send attempt.

The dashboard shows both setup time and actual evaluation/send time, last good
sample, data age, scope/caps for history, detailed rejection evidence and each
independent position's BE state. A missing heartbeat is not proof the terminal
has closed trades. The native event journal remains available if the web app
is stopped; notification delivery does not require the dashboard process.

## 11. Verification and acceptance

### A. Compile and deterministic fixtures

Compile EA, service and MQL5 harness with installed MetaEditor. Require zero
errors and no unexplained warnings. Execute fixtures inside MQL5; a Python
translation of new MQL5 code is not an adequate native test.

Cover long/short IFVG and OB; accepted/rejected opening breaks; H1 boundary and
warmup; ATR, exact-tick thresholds, pivots, gaps and expiry; source collisions;
required/optional protection; consumed regions/new structures; canonical IDs;
and previous-close/liquidity BE ordering, including no-sweep refusals.

### B. Differential replay

Export a read-only, hashed common M5/H1/spec/time input pack from the existing
recent/live archive and deterministic fixtures. Keep all raw bars and quality
flags; disclose clock/quality scope. Compare the pure Python and actual MQL5
decision journals over the entire declared window, including no-trade bars.
Incremental processing, batch replay and restart at intermediate checkpoints
must produce equivalent events and locks.

Acceptance is zero unexplained candidate/selection/SL/BE/region discrepancies.
Do not cherry-pick profitable dates or repair inputs to force a match. A discovered
reference bug is recorded separately and resolved explicitly before changing
the strategy contract. TradingView comparisons require its exact symbol/feed,
settings and candle times; absent that evidence, mark visual parity unverified.

### C. Native execution and fault tests

Use Strategy Tester with explicit custom-symbol/input mapping and available real
ticks, while recording modeled ticks/spreads/fills as limitations where applicable.
Replay/execution tests verify implementation, not a new optimized financial study.
Exercise multiple independent tickets, aggregate headroom/cost reserve, same-close
sequencing, margin changes at send boundary, min-lot refusal, slippage/TP correction,
stop/freeze refusal, partial/unknown results, external modifications and restart.

Use injected adapter fixtures for failures Tester cannot reproduce reliably:
disconnect during requests, empty rates, unknown acceptance, reordered/duplicate
trade callbacks, corrupted snapshots, interrupted writes, competing EA ownership,
missing midnight evidence, DST ambiguity, lost notification acknowledgements and
calendar outages. Production order APIs remain behind a native adapter so the
fault harness cannot accidentally send to the evaluation account.

### D. Monitoring, notification and forward observation

Verify the HTTP dashboard has no trading/control mutations and works when EA is
observing, trading, paused, stopped or stale. Test multiple-position rendering,
string IDs, invalid/incomplete snapshots and disconnected web clients. Verify
no secrets are served and a stopped dashboard cannot stop EA management.

Test notifications with an isolated outbox/mock transport; one explicitly
authorized Telegram connectivity test may be used locally. Closing dashboard
must not disable native notification delivery. Delayed service/network calls
must not increase the EA's signal-processing latency.

Forward Observe on the same broker must cover at least two complete broker
trading days, one server-day rollover and an accepted setup, extending if no
setup occurs. Compare decisions against the Python reference operating only
offline/read-only. No evaluation-account order is placed to manufacture a test.
If this window cannot be completed in-session, report it pending and keep Live
disabled. Synthetic rollover tests do not count as observed broker rollover.

Deliver a verification report with exact versions, hashes, coverage, mismatches,
timing, input limitations, test/compile results and remaining live prerequisites.
Passing test counts alone is insufficient. No live-ready claim before these gates.

## 12. Migration, rollout and rollback

Implementation work and Observe installation are separate from activating the
new execution owner. At cutover, stop and verify the Python runner, disable its
automatic launch/control entry points and validate that no old send/amendment is
in flight. Keep original files/state/backups; do not reset them to remove a halt.

Import validated attempts, consumed structures, original IDs and account binding
through a versioned local migration artifact with an audit of unchanged fields.
The new EA must preserve consumed-region behavior; a new magic/ID namespace is
not permission to re-enter used structures. Default cutover requires no open
AZ03 position, pending order or unresolved intent/amendment. Otherwise defer
cutover until an explicit ownership migration is proven; do not close positions
or silently abandon their BE to make deployment easier. Manual positions remain
untouched and require native consent unless a validated explicit consent import
is approved and implemented.

Archive any daily official evidence and verify its date/binding before reuse.
Do not carry an expired baseline into the new day. Existing encrypted Telegram
credentials stay outside source control; provisioning must not print tokens.

Deploy the monitoring adapter only after the native telemetry contract passes.
The final release may retain Python for the local read-only web server and
offline comparison tools; no Python process is needed for native trading, BE,
calendar acquisition or Telegram delivery.

Rollback first disables the EA's writes and reconciles broker state. Python
cannot simply restart against a pre-cutover ledger: synchronize all native
fills/locks and ownership before enabling it. Never operate two senders as a
fallback. Initial cutover and any later live activation are explicit MT5 actions
after verification; this design/implementation approval does not place a trade.

## 13. Design-stage handoff

This spec is reviewed for scope, contradictions, placeholders and testability.
It does not start implementation. After the user approves this written artifact,
the next stage is a written implementation plan using `writing-plans`, including
the migration/monitoring work and validation gates. The user reviews that plan
and selects execution before product-code changes begin.
