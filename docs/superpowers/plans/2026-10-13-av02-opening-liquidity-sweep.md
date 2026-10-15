# AV02 opening sweep implementation plan

> Inline executing-plans/TDD; independent requesting-code-review.

Goal: test existing known-liquidity sweep prerequisite on AV02 opening sources.
Architecture: original source-close sweep snapshot, full protective union of
opening and sweep-to-source leg, unchanged originaltokens/ATR/priority and AV
helper; two profiles AY01exactAV02/AY02openingrequiredsweep.
Spec: ../specs/2026-10-13-av02-opening-liquidity-sweep-design.md.

- [x] RED→GREEN source adapter/rule: controlsameobjects, valid mirrorDecimal
  sweep/levelknown/current snapshot, fullcontiguousleg/region/ATR/tokens/priority,
  absent/ambiguous/gap/future/stale/duplicatevalidation, collision/prefix.
- [x] Runner preserves parents/daily/native sweeptimeline/journals/implementation/
  spec/two realprefix, exactAV02source22cycles/S04/freshdiagnostic/native69/flags;
 44newmonthlycycles once after independentpre-run/fullsuite/Ruff.
- [x] Stable actualindependentaudit/primaryrerun, financialcriteria/quality and
  >40goal truthful; publication/browser/finalreview/primary/bindings/docs/ledger.
