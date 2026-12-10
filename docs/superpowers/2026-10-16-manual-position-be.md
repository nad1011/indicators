# Manual-position BE implementation

User approved per-position NAS100 BE adoption through existing dashboard.
Only SLTP is permitted for adopted positions: preserve TP/volume/source magic,
never send DEAL/close/partial or widen SL. Existing automatic AZ03 behavior,
risk100USD, TP2.25R, structural SL and liquidityBE remain unchanged. Hand-entered
positions retain their own risk and TP. No research or financial backtest run.

`manual_be.py` owns a separate locked atomic registry/command queue. Web writes
consent only through same-origin/token-authenticated `/api/manual-be`; runner
revalidates exact native identity/prices and expires queued adoption after60s.
PositionSizer magic is accepted by explicit selection, AZ03 magic rejected.
OriginalSL explicitly confirmed by user, ATR14 frozen at adoption, no historical
BE arming before adoption. Uses existing be_stop function and subsequent closed
bars, priorclose>1R then sweep/rejection, next-bar15s send deadline. Fresh
account/quote/clock/readiness/news/stopfreeze checks after durable sending intent.
Only confirmed nativeSLTP with exact expected identity/TP marks BE complete.
Unknown result persists intent and blocks retries/release. Per-position changes
block that record without adopting/rebinding a different position. Released
records can be opted in again with new consent, preserving prior history.

Existing Runner polls manual manager even while waiting for same bar close;
web adds selection/SL-confirmation/release controls, registry status and events.
No mutation of bot entry state, attempts or regional locks by manual manager.

TDD: adoption/send/ownership/gates/persistence/regression/browser tests authored
before implementation. Read-only review found4Important issues (unreachable
column, durablewrite timing, lock contention response, UTF8 text), all corrected
and re-reviewed with no remaining Critical/Important findings. Extra regressions
cover slow-send-save crossing deadline/readiness/news, real NoneSLTP result with
restart/release, PositionSizer magic, short ask, downtime skip, re-adoption.
Final test/deployment evidence stored separately; no real adoption or sample
order performed by deployment.

Final fullpytest1792PASS32.20s; manual/browser35PASS3.81s; scopedRuffPASS.
Native freshVerify17:24UTC15Oct (00:24Bangkok16Oct) blockers[], original account,
one externally entered PositionSizerNAS100 position. Bot cooperatively stopped,
then resumed with new code under existing authorization, PID20740 fresh live
heartbeat with nohalt/blockers. No registration/SLTP send performed; current
hand position still requires explicit dashboard consent.

Deployment limitation: automatic execution review rejected the combined
dashboard-process restart command with "blocked by policy", no detailed reason.
Do not retry via another mechanism. Existing dashboard retains old in-memory
handler/template until user restarts it locally; it does not expose new BE
controls yet. This limitation is reported explicitly to user. Bot process was
resumed through already supported controls, not through blocked dashboard
process termination. No automatic live trade/test order used for validation.
