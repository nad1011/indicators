# Local invalidation and monthly consistency plan

> Inline executing-plans; one fresh-context Sol requesting-code-review at end.

**Goal:** Improve actual net win rate and positive monthly consistency, following
the user's updated objective. Previous goal turn = verified progress:
H1-motion24paths/1464cycles/75169entries/sevenauditsPASS; goalunmet.

**Design:** Bounded changes to existing monthly study: unchanged IFVG parents,
body>=.5ATR, account/money/BE engine. Compare known IFVG, sweep wick and M5
impulse-origin invalidation regions versus exact six-M5-extrema control.
No nearest-zone outcome fitting, shorter profit targets, partial TP, early
exits, or forced entries. Missing regional evidence rejects that candidate.

**Fixed contract:** NY calendar reset$10000/floatingfloor$9000, entryrisk1%
actualequity for SL/fill costs, no financing reserve. FullTP2.25R gross or
earned full4R after completed supporting breakoutclose>1R. BE liquidity
rejection only after separate earlier executableclose>1R. No trailing/time
exit. Max3live; protected same-direction admission retained. Month-end positions
marked/open separately and never carried. All zero/deficient days and2026
retained;59fullmonths primary,61cycles/1301observedweekdays. No loss clipping.
Earlier requested >6R/month/daily>=3actualentries remain visible; user now
prioritizes win rate and month-to-month consistency, no invented pass thresholds.

**Hypothesis:** Six-bar outer extrema may make profitable TP too distant from
the immediate IFVG setup in quieter years. Regional invalidation beyond a
specific already known IFVG/sweep/origin may improve genuine full-TP success
and monthly stability across regimes, without lower risk or arbitrary stop cuts.
Accepted-width cohort diagnostic is descriptive, not counterfactual or fitted
tiers; strong<1ATR results concentrated in2021/22 and not proof of stability.

## Files and tasks

- [x] RED tests `tests/test_local_invalidation.py`: both directions, frozen
      control, correct region ID/evidence, future/missing regions rejected,
      source unchanged, future OHLC ignored, buffer/tick and actual sizing.
      Implement `src/indicators/local_invalidation.py` pure transform; control
      delegates archived RegionalRule(swing,6,.05).
- [x] RED `tests/test_monthly_consistency.py`: net-win vs TP distinction,
      partial cycles excluded, zero months retained, equal month weights,
      explicit linear quantiles/std, source unmodified. Implement
      `src/indicators/monthly_consistency.py` full-month/closed-trade metrics.
- [x] Implement `scripts/run_local_invalidation_monthly.py` using unchanged
      protected account; 4regions x2management x2cost=8methods/16paths/976cycles.
      L01/L02 exact A05/A06 controls both costs. Archive per-candidate geometry
      decisions including rejects; retain IDs/order and all detailed journals.
      Add scoped inline UI supplement for actual net-win, full-TP rate and
      monthly IQR/std; preserve archived UI and old reports. Fulltests/Ruff;
      one frozen declared run, track retained handle to terminal.
- [x] Author and independent Sol reviewer reconstruct all source geometry
      decisions,16accounts/976cycles/alltrades/SL/risk/TP/BE/earned/P&L/reset/
      CSV/frequency plus four exact controls and every protected admission
      call/reject via immutable parent joins. Verify monthly win/dispersion
      metrics directly, browser8methods/61months/2026/open/detail/metrics/CSV/
      desktop/mobile. Freeze supplemental evidence, audit scope and hashes.
- [x] Summary, combined all-months/averages CSV, results docs and ledger;
      retain actual gaps/financing/floor violations. Claim viability only if
      updated objective and retained requirements proven; no fitted TierA.

Same recorded spreadfloor1.52 sensitivity; stress+2spread/+1adversepoint perfill;
commission0/swaplong3.575short3.438tripleFriday/margin4% unvalidated proxies.
DB/parents/shared engines immutable. No liveorders/Pine/push/merge/commits.
