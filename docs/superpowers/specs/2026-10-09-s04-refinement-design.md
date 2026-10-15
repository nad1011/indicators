# S04: one region, protected stop, broader daily coverage

User request authorizes new research after the prior three-round search stopped.
The original S04 stays frozen. User clarified: one trade per region, including
after exit; another entry requires new structure. Preserve net profit and win
rate, reduce empty trading days, protect SL structurally. No outcome is promised.

Run a finite study: baseline plus five declared variants, no adaptive grid.
1. R01: original S04 source and SL, campaign admission only.
2. R02: R01 plus complete sweep-to-confirmation price extremes in SL union.
3. R03: R02 plus latest relevant confirmed M5 pivot, age <=12 bars.
4. R04: R03 plus fresh sweep/reclaim range-break entries aligned with S04 H1.
5. R05: R04 source plus displacement-only fallback H1 pivot-break context on
   bars where original respected H1 context is absent. This is explicitly a
   different context hypothesis, not original S04. Original setups retain their
   exact context. The fallback gets the same sweep, displacement and stop rules.

Campaign admission uses only accepted entries, not rejected candidates. Lock
each original regional price interval in its direction. Block any later use of
the same sweep, and any overlap with a consumed interval under the same H1
structure. A new H1 structure can reuse price only with a new sweep after the
previous entry; distinct non-overlapping regions remain eligible. Keep locks
after exit for the monthly cycle. No drifting regions or retrospective winner
selection. No source/fill-time future high/low may enter admission.

New source: confirmed unambiguous pivot/previous-day sweep <=12 M5 bars old,
aligned completed H1 context <=24h old, M5 body >=0.5 prior ATR, close breaks
the completed previous six-bar directional range by >=tick, previous close
not beyond that range. At most one setup per direction/close, existing IFVG
then OB have precedence. Next contiguous open only. Regional stop includes
sweep, signal, full sweep-to-signal leg, latest relevant confirmed pivot.

Stop transformation retains original 0.25 ATR buffer, never shrinks original
union, does not create components across a gap, and uses only pivots confirmed
by signal close. TP remains gross 2.25R from actual entry and transformed SL;
lot is recalculated at planned 1% equity. No partial/trailing/time exit.

Evaluation: independently rebuild the recent native M1 observations against
read-only M5/H1 input, retain all 40/958 quality flags. Same provider is not
independent market truth. Rebuild original S04 signals and every monthly account,
prove equality to frozen source/account before comparisons. Use historical base
spread floor1.52, financing and 4% margin, initial10000, floor9000, max6. No stress
profit runs, no 2021/2022 input, no missing-price inference, no terminal/orders.

Report all profiles/months/accepted and rejected decisions, win rate on closed
net-positive trades, profit including month-end floating, zero-entry days,
weekly/day distribution, repeated-region violations, floor/risk/margin/quality
exposure. 2025 and 2026 slices are reused-history sensitivity, not holdout.
October2026 is partial and excluded from full-month ranking.

Promotion requires no region violations, no newly observed floor breaches, no
planned risk violations, win rate >=baseline, net mean >=baseline, median >=0,
and fewer empty weekdays with at least the same full-month positive count.
If no candidate meets all conditions, retain original S04 and report tradeoffs;
do not quietly install a less profitable profile into Pine.
