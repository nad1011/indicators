# Direct IFVG confirmation: dense base-derived daytrade research

User authorizes autonomous research until a feasible base-derived method exists.
Requirements: average1–2 accepted trades per observed market day including zero days,
minimum3R net/month, desired5R and steady returns,1% cost-budgeted risk per trade,
floating account drawdown≤10%. Never force daily entries, reduce risk or use Astra reviewers.

Temporal-quality experiment completed:540 configs/12 raw controls,442 modeled paired
paths,51 frequency passers,zero both-cost basic/combined passers. Highest modeled
stress0.521R/month only116 trades; lowestDD among frequency passers46.199%.
Entire previously viewed source remains research-only, without independent validation.

Hypothesis: direct IFVG entry after a closed directional confirmation or retracement/
zone reclaim improves net payoff and losing clusters without sacrificing daytrade frequency.
Earlier confirmation experiment covered the sparse Sweep/MSS base; this uses12,253
audited direct IFVG observations. It changes execution timing, not model thresholds.

Alternatives considered: further ridge threshold tuning mostly trades frequency forDD
and has no monthly passer; an exchange calendar filter addresses known quote gaps but
does not by itself repair the demonstrated return/DD failure. Test entry timing first,
keeping holiday uncertainty visible. No retrospective date exclusions or last-bar exits.

Reuse40 previously tested `EntryRule` definitions: immediate; progress0/0.25/0.5/1ATR
over2/6/12bars; breakout0/0.1/0.25ATR over2/6/12; pullback0/0.1/0.25ATR over2/6/12;
IFVGnear-edge reclaim0/0.1/0.25ATR over3/6/12. Reuse frozen `confirm()` semantics:
stop-touch cancellation before same-bar confirmation, first qualifying closed candle,
strict close threshold, inclusive touch, directional reclaim, any waiting gap cancels.

Structural stops×1/1.5/2 frozen at original signal, no later tightening to rescue a
waiting signal. Original signal ATR/body/zone/H1/score/tier stay original snapshots;
confirmation updates decision time and entry price only. Both original signal and
confirmation decision must lie in selected window cash09:30–16NY/extended06–16NY.
Body filters none/≥0.5ATR/≥1ATR use original closed inversion bar only. Retarget from
confirmed close and frozen stop before next opening fill; target3R/BE0.5 or target5R/
BE0.5/bar7 trailing after1R with0.05R buffer. Actual fill RR and deadline rules unchanged.

40 entries×3 stops×3 body rules×2 windows×2 policies=1,440 declared configurations.
Thirty-six immediate configurations are prior-account references inside the grid,
not extra independent controls. They must exactly reproduce matching five-year
direct-ifvg-risk-architecture paired execution fingerprints and account metrics.
Report distinct account paths separately from configurations.

Full source evaluation2021-10-06T17:20Z–2026-10-06T17:20Z,60months and1,293 observed
cash dates including zero days and two partial endpoints. Minimum180R/desired300R;
1,293–2,586 accepted trades. Keep endpoint-exclusion diagnostic separately. Do not
compare directly against four-year temporal R totals without aligning periods.

Confirm all original opportunities independently, not only signals with executable
future labels. Persist allowed/cancelled/missing/window decisions, original and
confirmation times, wait bars and transformed stop; preserve original setup ID.
Stable sort episodes by actual confirmed entry time, ties retain original source order
as in the reviewed prior confirmation engine. Check reordering/delayed overlap.
No funded order before confirmation; pending observations are not accepted trades.

Both costs: historical spread; stress+2pricepoints spread/+1slippage each fill,
commission0. Risk1%costbudget, rounded-down lots, one position, margin4% and current
swap proxies, flat16NY when quotes permit. Delayed confirmed entries must not use later
high/low/close or realized outcome to decide permission. Future-label availability
must not remove an earlier confirmed permission.

Verify original annotation/cache/source SHA and every previously listed file hash before
reuse. New producer declaration/file hashes saved before outcomes. Do not mutate prior
hashed helpers. Account/frequency/monthly/data gates must pass at both costs; all basic
account passers get stability. Only full combined promising paths justify freeze and
extra-friction/delay/opportunity-block/neighbor punishment. A historical result alone
does not prove future protection. Preserve uncertainty/reserve breaches in accounts.

Report in readable Vietnamese: rejected versus promising paths, actual accepted trades,
R/month, floatingDD, costs, years and zero-day denominator. No production Pine/tier edits,
orders, external messages, push or merge. Independent review reuses GPT-6.1 Sol.
