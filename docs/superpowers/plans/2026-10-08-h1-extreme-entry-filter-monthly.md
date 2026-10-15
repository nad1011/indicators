# H1 extreme entry-shape comparison implementation plan

> Use executing-plans inline and TDD; independent reviewer required.

Goal: measure whether candle-body/close-location exclusions improve net wins and
positive monthly consistency without suppressing daytrade entry capacity.
Spec: docs/superpowers/2026-10-08-h1-extreme-entry-filter-research.md.
Architecture: isolated scanner copy with shape predicates; isolated journal/runner.
Strict controls reuse audited frozen h1extreme_1_reclaim. Account engine untouched.

## Constraints

One completed H1/M5 immediate reclaim; priorATR14; unique consumed physical level.
1%equityrisk/monthly10000reset/floating9000floor; full2.25R or earned4R; liquidityBE
after separate earlier >1R. No partial/timeexit/trailing/clipping. Preserve all2026,
zero days, open positions and partial months. No fitted year/session filters.
8profiles/16paths/976cycles. No live orders/Pine changes/commits/push/merge.

## Review focus

- Relaxed candle shape cannot bypass H1 alignment, warmup or first-level consumption.
- Shared physical signals must have identical execution priority across profiles.
- Exact frozen controls must match every physical trade and monthly monetary field.
- Profile evidence must join by entry_policy because physical IDs intentionally overlap.
- Report must describe optional shape correctly without inventing a directional body.

## Tasks

- [x] RED shape acceptance/strict exact prefix/regionalrisk/priority tests.
- [x] GREEN isolated scanner and journal; RED/GREEN runner16-pathmonthlyexecution.
- [x] Full suite/scopedlint/format and independent preflight review before history.
- [x] One retained historyrun; independent allsource/H1 replay, geometry/account/
  admission/priority/control tests; CSV/HTTP/browser/hash; report all months/trades.

Source ID/hash semantics, gap/ambiguity/context/tick behavior unchanged from frozen
H1 extreme scanner. Four shapes: body_half, half, body, none. Relaxed profile removes
only its named predicate. Controls keep original source/IDs/narrative exactly.
