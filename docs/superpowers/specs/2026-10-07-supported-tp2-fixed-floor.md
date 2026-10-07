# User steering: TP2 default, conditional support and fixed funded floor

The user clarified on2026-10-07: default reward:risk2:1; extend/trail only when
market supports the trade; do not automatically BE at small profit, only after
liquidity sweep and reversal risk. The funded floor example100k→90k is fixed initial
capital, including prior realized wins/losses and current floating liquidation value.
Peak drawdown stays diagnostic. These instructions supersede the unrun1,440 direct
confirmation TP3/TP5 experiment. Keep its useful tested original-context/confirmation
helpers; do not run obsolete management as the user's preferred method.

Existing simulator already accumulates realized P&L and floating troughs correctly:
`max_loss_from_initial_pct` measures fixed-floor risk. Prior acceptance ALSO rejected
peak DD>10%, an overly strict different rule. New `funded_account_floor` gates only
the fixed initial floor; old hashed source/gates/artifacts unchanged. Saved dense
studies reclassified separately; no combined passer even under the clarified floor.
Actual account capital is not supplied;100k is the user's example. Research10k and
100k test arithmetic are disclosed separately, including lot/margin cap differences.

Constraints retained:1% current-account cost-budget risk/rounded-down lots,
average1–2acceptedtrades/observedday including zero days,≥3Rnet/month desired5R,
steady returns. Account equity must never be below90%initialcapital in modeled
certain paths. This is not a guaranteed live floor, stop losses can gap.

Hypothesis: preserve2R take-profit normally; early closed-bar evidence of continuation
licenses a larger target and later trailing; closed liquidity sweep/rejection licenses
cost-aware BE. Avoid unconditional early BE and unconditional large targets.

Three support modes, declared independently of future trade outcomes:
1. `breakout`: completed bar closes strictly past priorNbars directional extreme,
   directional body≥0.5originalATR, directional close-location≥0.75.
2. `continuation_fvg`: newest completed three-bar directional FVG (longcurrentlow>
   two-bars-earlierhigh; shortcurrenthigh<two-bars-earlierlow), middle directional
   body≥0.5originalATR, newest directional close-location≥0.75.
3. `either`: either condition. `none` is fixedTP2 control without support features.
Required recent bars are contiguous, any gaps invalidate the evidence; all levels
exclude the current candle when detecting a sweep/breakout. Original ATR is fixed.

Defensive liquidity evidence: bar sweeps past priorNhigh(long)/low(short), then closes
strictly back through that known level with opposite body≥0.25originalATR. If price
still allows a valid cost-covered BE stop, arm it after that close for NEXT bar only.
No unconditional profit-threshold BE. Stop invalidation/target fill has priority
within a bar; evidence from an already exited bar cannot rescue/extend the trade.

Initial target2R measured from executed entry to frozen stop before commissions/
exit-slippage/financing; net realizedR may differ due costs and lot rounding.
Support must occur strictly before the initial2R exit. Once supported, extend target
to3R/4R/5R from executed entry and original risk. Last support is valid for6/12closed
M5bars; renewal requires new evidence. When support expires, schedule liquidation at
the NEXT available opening bid, with costs; no retrospective close. After extension,
trail only when a closed bar shows at least2R profit; lookback3/7bars, buffer0.05R.
Support remains required. BE and trailing proposals never loosen the stop.

Control routes: fixedTP2/noBE; fixedTP2/defensive-sweepBE. Conditional routes:
3supportmodes×N6/12×extension3/4/5×lease6/12×trail3/7=72routes, all with defensiveBE.
Do not add unconditionalTP5/earlyBE as candidates; old paths remain explanatory
references. Bound account grid before results after causal-engine tests pass.
Direct source body filters none/≥0.5/≥1ATR, frozen structural stops×1/1.5/2,
cash09:30–16/extended06–16, original directIFVG source. Entry initially immediate;
confirmation extension belongs to a separately declared next grid after this baseline.
74routes×3body×3stop×2window=1,332 configurations, including36fixedTP2controls.

Evaluate full60months/1,293observedcashdates on immutable five-year source; minimum180R,
desired300R/1,293–2,586acceptedtrades; partial endpoints disclosed separately.
Bothhistoricalspread andstress+2spread/+1slippageperfill,commission0,currentfinancing/
margin4%proxies. New dynamic-target episode producer must retain reviewed fill priority,
financing,oneposition,uncertainty,budget and peak/trough accounting. Every management
change needs a closed-time evidence ledger; no future labels or intrabar reorder assumption.
No source/calendar censorship or silent broker-hours inference.

Compare fixedTP2 normalized-entry targets against the frozen static engine where
openingbid=signalclose and costszero; explain actualopening-target difference under
spread/gap. Independent Sol review covers arithmetic, causal support/defense,
samebar exit precedence, renewal/expiry,nextbar stops/targets and fixedfloor gates.
Only full combined promising paths get stability/frozen-cost/delay/block/neighbor
punishment. Retrospective history is not fresh validation. No Astra/orders/Pinechanges.
