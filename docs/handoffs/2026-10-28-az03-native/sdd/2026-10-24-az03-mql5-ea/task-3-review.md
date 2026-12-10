### Spec Compliance

- ❌ Issues found: observed-gap handling prevents the required reference timeline, and input validation accepts nonpositive OHLC. The requested files/interfaces and authorized supporting extensions are otherwise present in `c8a5528..5d91b376609910de1a1114af2b25d576b7c910d4`.
- ⚠️ Cannot verify production clock evidence or sufficiently long same-broker forward readiness. Actual native observations remain 256 M5 / 24 H1, `ready=false`, `reason=warmup`; positive 200/100 coverage is injected. These are accurately disclosed release prerequisites, not additional Task 3 defects (`mt5/Tests/AZ03/FeedCases.mqh:341`; `tests/test_az03_native_timepack.py:84`).
- ⚠️ Durable journal/checkpoint commit before acknowledgement belongs to Task 9. This diff supplies the queue/acknowledgement interface and contains no writer; end-to-end durability remains unverified (`mt5/Include/AZ03/Feed.mqh:271`; shared-contracts.md, “Task 3 feed and journal handoff”).

### Strengths

- Native reads use exact positional overlap, bounded forward chunks, and quote/successor checks across both frames. Missing overlap waits rather than jumping to latest (`mt5/Include/AZ03/Feed.mqh:24`, `:64`, `:389`).
- Explicit interval evidence controls conversion; neither legacy envelope fields nor `TimeGMT` authorize a mapping. Dated NY transitions have native coverage (`mt5/Include/AZ03/Clock.mqh:25`, `:55`; `mt5/Tests/AZ03/FeedCases.mqh:96`).
- Original IDs/flags/OHLC/spread revisions retain both observations and block explicitly. Restore resets unconfirmed samples, and acceptance requires the stability delay (`mt5/Include/AZ03/Feed.mqh:120`, `:351`, `:413`).
- Pending volume events retain immutable original volume and consecutive sequence numbers separately from fingerprints. Prefix acknowledgement validates ordering and issued cursors; events never auto-acknowledge (`mt5/Include/AZ03/Feed.mqh:175`, `:271`).

### Issues

#### Critical (Must Fix)

- None found.

#### Important (Should Fix)

1. **Ordinary observed closures permanently obstruct the strategy timeline.** `mt5/Include/AZ03/Feed.mqh:143` rejects any next open unequal to the preceding close, including valid ascending overnight/weekend or missing-observation gaps. The successor predicate at `:147` also requires exact adjacency, Restore repeats that requirement at `:329`, and the absolute-hour H1 gate at `:416` would continue withholding reopening M5 bars when the last observed closed H1 precedes a closure. Therefore this is more than explicit failure for missing requested overlap or malformed/incoherent input: normal retained market history cannot pass warmup/catch-up, and later Task 4 cannot observe the gaps it must process.

   The frozen reference explicitly accepts ordered nonoverlapping bars (`.tmp/az03-native-reference-final/bytes/src/indicators/h1_session_continuity.py:59`), processes each observed H1 gap with an unknown-closure reset or recognized recurring closure (`.../h1_fvg_continuity.py:47`), and recognizes the third matching observation (`.../calendar.py:18`). Task 4 requires those exact decisions (`.superpowers/sdd/2026-10-24-az03-mql5-ea/task-4-brief.md:11`). Preserve present ordered bars unchanged, distinguish overlap/order/data failures from positive observed gaps, allow a genuinely later observed successor to establish completion, and make H1 coherence follow observed availability while preserving delayed-successor protection. Add native cases covering startup, reconnect/catch-up and restore across actual ordered closure gaps, including reopening M5 availability; do not infer a future calendar or synthesize bars. The existing shifted-row gap rejection case does not cover these valid histories.

2. **Zero and negative prices are accepted as valid input.** `mt5/Include/AZ03/Feed.mqh:135` checks OHLC finiteness and geometry but never requires prices greater than zero; Restore repeats the omission at `:322`. A correctly timed, geometrically valid bar whose four OHLC values are all zero or all negative passes these checks. The remaining Poll path performs mapping, revision comparison, journaling, stability and append; none calls a positive-price guard before readiness/output. The frozen input contract rejects these values explicitly (`.tmp/az03-native-reference-final/bytes/src/indicators/domain.py:40`). Reject nonpositive OHLC in both observation and restoration, preferably through one shared validation helper, and add native zero/negative regressions for both paths. Invalid prices must not become accepted decision inputs.

#### Minor (Nice to Have)

- None recorded.

### Evidence Checks

- Read the supplied diff once, in consecutive nonoverlapping ranges. No changed source file was reread; no Git command, terminal launch, suite rerun, account API or implementation mutation was performed.
- Named outside-diff checks: observed-gap compatibility against the frozen H1 validator/calendar/timeline and Task 4 brief; nonpositive-price compatibility against frozen `domain.Candle`. These checks established the two findings above.
- `.tmp/task3-native-final-focused.log:1` records accepted native proof `17111761de4d41deab44aa7857bbb837`; its retained summary reports 63 assertions / 0 failures.
- Independently hashed every retained artifact and compiled input, plus every current source listed by the four final provenance files: all matched. Smoke 1/0, deliberate smoke-red 1/1, contracts 93/0 and feed 63/0 match the report. Each proof binds 13 source files / 15 compiled inputs; all four compile logs contain `Result: 0 errors, 0 warnings`. Final feed observations match the reported H1 boundary, recovery, immutable-volume and actual-native warmup limitations.
- `.tmp/task3-full-suite.log:30` records `2016 passed, 3 skipped in 100.37s (0:01:40)`. `.tmp/task3-schema-line-endings-check.log:2` records `48 passed, 2 skipped in 0.71s`; `.tmp/task3-ruff.log:1` records `All checks passed!`. No new test run was necessary to establish either straight-line validation defect.

### Assessment

**Task quality:** Needs fixes.

**Reasoning:** Bounded acquisition, explicit mapping, immutable revision evidence and journal handoff are well supported by retained native proofs. Approval is blocked by ordinary-gap rejection and the uncovered nonpositive-price input path; passing synthetic contiguous fixtures does not establish reference-compatible market timelines.
