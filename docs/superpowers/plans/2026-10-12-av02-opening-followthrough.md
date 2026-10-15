# AV02 opening follow-through implementation plan

> Inline executing-plans/TDD; independent requesting-code-review.

Goal: evaluate an exact next-M5-bar held breakout on user-selectedAV02.
Architecture: transform only original opening prepared parents, union complete
follow-through OHLC, preserve original extrema/ATR/priority, unchanged AV helper.
Spec: ../specs/2026-10-12-av02-opening-followthrough-design.md.

- [x] RED tests then helper GREEN: mirrored tick/body boundary, rejection/gap/
  missingnextbar/prefix journal/no retries, fullunion/ATR/tokens/priority,
  control exactAV02, collision+required refusal, validation/duplicateparents.
- [x] AX01/02 runner freezes imported AVhelper/newhelper/spec/code, exports
  hold+required+protection+merge journals, two realprefix, exactcontrol/S04,
  fresh recent diagnostic/native69/flags/overwriteguard;44cycles once.
- [x] Independent pre-run/fullsuite/Ruff, stable full actual audit and primary.
- [x] Report direct AV02 comparison, actualfloor/TRUEmargin/quality and selected
  base; browser/frozenhash/publicationreview/primaryrerun/bindings/docs/ledger.
