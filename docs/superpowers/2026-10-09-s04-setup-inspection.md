# S04 setup inspection

User reported invisible setup/Entry/SL/TP and requested detail on double-click.
Pine exposes no chart double-click handler. User selected hover tooltip plus
Settings timestamp selection. Bounded change to existing Pine presentation;
no new strategy, no account research, no MT5, no agents or commits.

Cause: setupMark was never plotted, only entry triangles existed; last-bar
drawings came exclusively from open positions and vanished on exit. Data
Window alone provided prices, and no setup history or explanation was stored.

New presentation-only primitive SetupView archive defaults60/max120, retains
live records, records causal H1/sweep/IFVG/OB/origin facts at confirmation;
entry/admission, BE activation and actual simulator exits update same record.
Month reset gets an explicit boundary state without a fabricated exit.
Circle marks confirmation, triangle marks accepted next-open entry. Tooltips
contain current archived state/outcome. One chosen setup owns all price lines
and union overlay; detail table optional, automatic in historical selection.
Timestamp matches the M5 marked candle, entry takes precedence if overlapping;
missing timestamp shows no-match rather than substituting another trade.

Source-contract regressions failed before implementation, then passed.
These are local text/contract checks, not executed Pine or TradingView compile.
Original simulator gates/H1/risk/SL/TP/BE/cost formulas remain unchanged;
all frozen account/database/replay artifacts retained. External platform
compilation and visual/runtime confirmation remain required.

Verification: targeted S04 suite13passed in1.48s (including6Pine source-contract
tests); latest Pine check6passed in0.36s; RuffPASS. New visibility/history tests
failed before the implementation. Frozen replay JSON/originalreport/database
hashes verified unchanged after edit. Existing verification.json describes the
2026-10-08 build; its Pine/docs/test hashes intentionally describe that older
version, not this UI revision. No fresh research/account replay was run.
Tooltip and table text wraps to keep detail readable; table hidden by default.

## Revision: entry triangles and detail table

User rejected circles and black hover panels, requesting direct triangle clicks
to select Entry/SL/TP and the detail table. Removed circles, marker tooltips and
the unused tooltip formatter. The selected entry triangle is yellow and larger;
details are in the table, enabled by default.

Pine labels have no click callbacks. The supported native approximation uses
input.time(confirm=true), Reset points and a draggable vertical time marker.
Selection mode defaults on; turning it off follows the latest open position or
setup. Only accepted-entry candle intervals match. No-match clears drawings and
shows guidance in the table. The H1 overlay uses the selected record's stored H1.
No direct-label click behavior is claimed. Official interaction reference:
https://www.tradingview.com/pine-script-docs/concepts/inputs/#time-input

An optional clarification offered the native selector versus a separate replay
interface. The scoped default uses TradingView selection; no replay UI was changed.
Local verification: 13 targeted S04 checks passed, Ruff passed. The H1/M5 and
account simulation block hash is unchanged from before this revision. Pine
compilation and actual chart interaction remain pending external verification.
