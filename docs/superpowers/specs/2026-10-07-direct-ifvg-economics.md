# Direct IFVG: entry-known cost and volatility filters

User constraints remain average 1–2 accepted trades per observed market day,
zero days allowed; ≥3R net/month, desired5R; 1% cost-budgeted risk; floating DD≤10%.
Autonomous local research is authorized; no Astra reviews/orders/production Pine edits.

Previous turn made concrete progress: audited direct IFVG source restored adequate
frequency, and structural stop×1.5 improved minimum stress DD from24.446% to13.792%.
It still fails DD and monthly R (2.865R/month); all420 stop/exit configurations fail.
The next hypothesis is that cost-consuming, low-volatility entries dilute the edge:
reject them using only information available at executable next-open entry, while
retaining enough opportunities from the less restrictive direct IFVG source.

Alternatives are account cooldowns (often remove too many opportunities) and
predictive quality models (higher calibration/selection burden). Reuse the reviewed
entry-economics rules first. This is a meaningful new branch on direct IFVG, not a
new validation period or a production tier change.

Rules: use lagged completed-bar spread, opening bid and pre-entry signed stop
distance; estimated stress friction=(lagged spread+2spread+2×1slippage)/bid-stop risk.
Closed volatility=TR12/TR72. Original closed inversion-body filters none/≥0.5/≥1ATR.
Features unavailable on invalid ATR, noncontiguous entry, missing spread/point,
72-bar warmup or an unresolved gap in the required72-bar context. Required economics
filters deny unavailable features; the unfiltered control retains raw base signals.
Do not use opening high/low/close/current spread as a selection feature.

Grid: maximum estimated friction R none/0.10/0.15/0.20/0.30/0.40;
minimum volatility ratio none/0.75/1/1.25.24 economics gates ×3 body filters ×
2windows NYcash09:30–16/06–16 ×3 structural stops×1/1.5/2 ×2 exitsTP3BE0.5/TP5bar7
=864 configurations.36 no-economics baseline accounts must fingerprint-match the
previous stop/exit grid at both costs; these are references, not independent configs.

Source is the same reviewed12,253 direct IFVG annotations and fixed5-year cache.
Verify all source/implementation hashes and snapshot fields. Both historical spread
and stress+2pricepoints spread/+1slippage eachfill, commission0, swapcurrentproxy.
Next-open, oneposition, flat16NY,1%costbudget/rounddown/margin4%proxy.
Full60months/1293observedNYcashdates inclzeros; boundaries partial and holiday
calendar unverified. Combine frequency/monthly/DD/data/cost gates at both costs.

Retain per-stop feature availability/reasons, signal membership and every execution
decision. All old account passers receive stability; freeze full combined passers
before extra cost/delay/opportunity-block punishment. Do not erase gap-affected
trades or fix holidays using later outcomes. Independently audit/report all results;
no promotion if required evidence absent. Exact Pine lifecycle/feed parity unproven.

Separately inspect uncertain/reserve-breach trade intervals to distinguish broker
holiday closures and acquisition gaps. Any calendar remedy requires external
broker schedule evidence available before affected entries, not hindsight labels.
