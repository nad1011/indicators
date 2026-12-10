# Protected additions monthly plan

> Inline executing-plans, final fresh Sol requesting-code-review. Never Astra.

**Goal:** Test whether correlated unprotected entries cause avoidable clustered
losses, without reducing risk per trade or changing the daily-profit objective.
**Architecture:** Explicit new account fork dispatches a pure entry-admission
policy; immutable signals, management, sizing, fills, floor and reports reused.
**Spec:** Bounded in-chat design authorized by the user's autonomous risk
management experiments. Four capacity policies, otherwise identical accounts.

Previous goal turn = verified progress: IFVG formation study terminal exit0,
24 paths/1464 cycles/85693 entries/all six audit artifacts PASS. Goal unmet,
no live job inherited. Best new mean +.819631R, median -9.558283R, two floor
cycles. No fitted Tier A labels and no newly unused history.

Descriptive C05 stress accepted trades: same-direction live counts 0/1/2 have
means +.052540/-.031391/-.045827R. These are cohorts, not a counterfactual and
not evidence that the proposed account rule profits. Original H1-episode-first
and repeat cohorts have similar near-zero means, so avoid adding episode filters.

## Fixed contract

NYmonthly reset $10000, floating floor $9000; each admitted entry risks1%
current equity including SL/fill fees, no future financing reserve. Full TP
2.25Rgross with optional earned4R after current supporting completed close>1R.
BE liquidity rejection requires separate earlier completed executable close>1R;
no partialTP or holdingdeadline. SL six completed M5 extremes+.05 inversionATR.
Nearlydaily>=3actual entries, steady net>6R/month remain requirements. All61
windows/59complete months/1301observedweekdays/zeros/2026/terminalopens retained.
Frozen parents body>=.5ATR, originalIDs/order; costs unchanged, no loss clipping.

## Capacity policies

All policies retain the original maximum three total live positions and floor.
`control`: unchanged engine, exact delegation to archived simulate.
`single`: reject new entry when any position is live (one-position comparator).
`protected_same_direction`: new entry allowed if every live position in its
direction has active stop that locks nonnegative modeled net money at current
OPEN, including accrued financing/commission/exit slippage. Opposite-direction
positions do not trigger this new rule; ordinary floor/capacity still applies.
`fresh_zone`: reject same-direction addition unless its original FVG completed
strictly after every same-direction live position's actual entry. A new zone
provides new price evidence but does not imply statistically independent risk.

Use Decimal on recorded executable entry, active stop and current known fees.
Financing known at open only; no future fee reserve or future close. Orders
that gap-exit at this OPEN are processed before capacity. Intrabar later exits
cannot authorize entry at the earlier OPEN. Admission reasons and contributing
live IDs/stops/fees/zone clocks retained. Rejecting entry never closes a live
position early. No manager changes, no smaller individual risk, no future tiers.

4policies x2management(fixed/earnedbreakout4) x2costs =16paths/976monthlycycles.
Controls A01=C04,A02=C05 at both costs, full raw/public economic equality.

## Tasks

- [x] RED tests: long/short zero boundary with costs/financing, mixed directions,
      freshzone strict boundary, actual account rejected entry and next-open
      chronology, preserved1%risk, control full equality and invalid policy.
- [x] Implement pure `addition_admission` in protected_additions.py and explicit
      protected_additions_account.py fork changing only entry-admission hook.
- [x] Add run_protected_additions_monthly.py; parent decisions unchanged;
      admission records/raw exports/rules/entry explanation/months/trades/CSV.
      Full suite and scoped Ruff; declare once, run once and track live handle.
- [x] Author/reviewer alltrade/account/admission/management/reset/risk/CSV
      and four exact controls. Scope exclusions explicit; immutable hashes.
- [x] Browser16accounts/eightmethods/2026/opens/details/CSV/desktopmobile;
      results/averages/ledger. Original goal active unless proven achieved.

## Review focus

Every recorded entry-equity and fee comes from actual current open, never a
later mark. BE may have lost protection after a new financing charge; do not
classify a position from `stop_kind` alone. Short entry/SL fees use same signed
net money convention as long. Equality qualifies protection, fresh-zone clock
equality does not. Controls preserve old raw fields; new rules never clip risk
or P&L, invent fills or relax floor. Preserve archived source/code bytes and all
unrelated uncommitted work; no orders/Pine/push/merge/unrelated commits.
