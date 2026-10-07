# Direct IFVG Economics Implementation Plan

> Execute inline with executing-plans; use existing non-Astra reviewer. User has
> authorized autonomous base-method research. No orders or production Pine edits.

**Goal:** Find whether entry-known friction/volatility removes costly IFVG entries
while satisfying frequency, monthly R and account DD at fixed1%risk.
**Architecture:** immutable reviewed annotations → closed economics snapshot for
transformed stop → explicit gate → existing episode/account simulator.
**Tech stack:** Python, existing EconomicsGate/StopRule/research account engine.
**Spec:** `../specs/2026-10-07-direct-ifvg-economics.md`.

## Global constraints

- 864 unique configs;36 no-economics fingerprint references, both costs.
- 1–2avgtrades/day inclzero days;≥3R/month desired5;1%risk;floatingDD≤10%.
- No current opening intrabar fields or future outcome/calendar selection.
- Required features deny unavailable/unknown-gap context; unfiltered controls survive.

## Tasks

- [x] Verify/reuse reviewed snapshot and gate tests; implement driver with source
      chain/grid declared before outcomes, per-stop features/permissions/ledgers.
- [x] Run864bothcostaccounts and36 exact control comparisons; fullcombinedgates,
      stabilityalloldpassers andunique shortlisttrades.
- [x] Independent audit including gap/reserve explanation; punishment only for
      fullcombinedpromisingpaths; plain Vietnamese report/docs, appropriate
      checks/browser/localcommit. Keep goalactiveuntil achieved.

Evidence: all864stressDD>10%,490frequencyboth,zeroaccount/combinedpassers.
Best R3.251R/month/DD24.613%;lowestDD11.393% at0.488trades/day/0.887Rmonth.
GPT-6.1Sol full independent numerical/code/report review PASS, no Important/Critical.
210 tests and Ruff pass; Edge desktop/mobile4tables16links, no errors/overflow.
Audit5uncertaincases20crossstreamclosures,allprior72unknown0 andreserve0.
No retrospective exclusions/calendar changes. Extra punishment not justified.
Record: `../2026-10-07-nas100-direct-ifvg-economics-results.md`.
