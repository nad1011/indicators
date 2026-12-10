# New M5 structure and breakout–retest research

User reopened research until a strategy meets requirements. This is a bounded
research extension, not a replacement of selected S04 or a Pine deployment.
One region may be traded once after exit; another entry needs new structure.

## Hypothesis

A displacement through an already confirmed M5 pivot, supported by a newly
confirmed opposing swing, identifies a new price structure more precisely than
waiting for an entirely new H1 FVG. Completed breakout–retest opportunities may
fill some days on which IFVG/OB does not fire. Their edge is unknown.

## Rules declared before outcomes

- Keep original respected H1 FVG context; do not broaden H1 with the failed R05.
- M5 pivot has two bars on both wings. A structural event requires a close at
  least one tick through the pivot, directional body >=0.5 prior 14-bar ATR,
  both pivots confirmed before this candle, and opposing pivot age <=12 bars.
  Each broken pivot is consumed once. Gap resets state. A close through the
  protected opposing swing invalidates the event; event lasts <=12 M5 bars.
- Successful fills consume a fixed original regional interval. Same sweep or
  breakout source cannot be reused. Overlapping prices in either direction
  require a new structural event whose broken and protected pivots formed after
  previous entry, and fresh entry evidence after that entry. The lock survives
  TP/SL. A still-live overlapping region is always blocked, regardless of event.
  Locks reset with the existing independent monthly account cycles.
- S04 stops include its original union plus the entire completed sweep-to-close
  leg. Retest stops include all bars from range start to entry confirmation.
  Both also protect the supporting pivot of an active structural event, when
  present. Buffer remains max(tick,0.25 original source ATR), never narrowed.
- Retest reuses the existing causal scanner: displacement >=0.5 prior ATR
  through completed 6/12-bar range, retest <=12 bars, reclaim close and same
  direction body, better close than breakout. Held variant needs a separate
  earlier holding close. Entry is next continuous M5 open.
- N01: protected S04 with new structural campaign lock.
- N02: N01 plus 6-bar immediate retest. Existing IFVG/OB wins same-direction close.
- N03: N01 plus 12-bar held retest. Existing IFVG/OB wins same-direction close.
- N04: 6-bar immediate retest alone, same protection and campaign lock.
- All profiles: base historical spread floor1.52, financing, 1% equity risk,
  monthly $10,000 reset, $9,000 floor, max6 positions, TP2.25R, original earned
  liquidity BE, no stress-profit runs, no new exit optimization.

## Assessment and falsification

Compare all 21 complete months against regenerated S04, October partial separate.
Require mean profit and net win >=S04, positive months >=14/21, median>=0,
lower monthly profit standard deviation, fewer empty days, and no campaign,
planned-risk or observed floor violations. Report entry count and distance from
50/month; do not invent an exact frequency gate. Report yearly/monthly results,
all source/account denials and retained quality exposure. A failure is not success.

Inspect exact recent database before accounts, retain 40 M5/958 H1 quality flags.
Reuse native M1 reconciliation with matching input/raw hashes as same-provider
evidence; no claim of independent market truth or untouched holdout. Suspicious
2021–2022 cache is excluded. Preserve original S04, Pine and prior artifacts.
