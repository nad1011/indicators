# Spec Compliance

- ❌ Issues found: the OB scanner, source merge, S04 regionalize/widen and separate annotation satisfy the scoped frozen-stage requirements, but Restore accepts impossible original evidence in two fields. See Important findings I1–I2 at `mt5/Include/AZ03/OrderBlock.mqh:247` and `:250`.
- ✅ The explicit symbol-spec argument and widened pre-annotation `AZPrepareS04` boundary match the documented interface rulings; final shared prepare_source identity/stop remains Task7 (`mt5/Include/AZ03/S04Regions.mqh:96`, `mt5/Tests/AZ03/OrderBlockCases.mqh:123`). Diagnostic stop assertions compare actual native outward-rounded values to frozen prepare_source results rather than changing intermediate stops.
- ⚠️ Cannot verify from this Task6 diff: Task7 final wrapper/shared physical-priority merge and Task9 durable wire encoding/admission. Later executable stages must require the actual nonempty physical priority and original structure evidence; nullable raw-stage fields do not authorize missing executable identity (`mt5/Include/AZ03/Types.mqh:139`, `mt5/Include/AZ03/S04Regions.mqh:137`). Historical broker-clock correctness, release H1 acquisition and live execution parity remain external gates, not established by synthetic source tests.

# Strengths

- Decimal28 prior-ATR text and selected true-range exponent are preserved separately from binary ATR; gap handling retains OB H1 context while resetting raw source state (`mt5/Include/AZ03/OrderBlock.mqh:50`, `:65`, `:71`). Focused frozen-reference checks covered `order_block.scan` arithmetic/gap policy against these native paths.
- Raw range6 sweeps and decisions remain distinct from external `View(true)` wrapper sweeps. Raw setups sort by original zone ID before wrapper decisions; source-stage merge implements independent IFVG/OB precedence (`mt5/Include/AZ03/OrderBlock.mqh:184`, `:190`, `mt5/Include/AZ03/S04Regions.mqh:146`). Focused frozen checks used `order_block.scan`, `ob_pdh_ifvg.order_block_source` and `merge_sources`, not implementation rationale.
- Regional components preserve the complete block/origin/sweep union. Annotation verifies original forming candles and preserves their extrema clocks and campaign evidence (`mt5/Include/AZ03/S04Regions.mqh:46`, `:118`, `:137`). Focused frozen checks used `regional_stop.transform`, `ob_pdh_ifvg.regionalize`, `s04.widen` and `new_zone_structure.annotate`.
- Step and Restore commit accepted state only after validation; guard tests verify rejection, unchanged saved state and exact valid continuation (`mt5/Include/AZ03/OrderBlock.mqh:210`, `:268`, `mt5/Tests/AZ03/OrderBlockCases.mqh:180`).
- Expected export calls untouched frozen functions in an isolated interpreter, verifies all manifest files and loaded indicator imports, and contains no substitute expected scanner (`src/az03_native/order_block_vectors.py:80`, `:103`, `:226`). Native summaries serialize actual production observations; expected literals are compared separately (`mt5/Tests/AZ03/OrderBlockCases.mqh:217`, `:224`).

# Issues

## Critical

- None.

## Important

- **I1 — Validate retained exact ATR text as exact decimal evidence.** `mt5/Include/AZ03/OrderBlock.mqh:247` only checks nonempty text and `StringToDouble(z.atr_exact)==z.atr`. That establishes binary conversion equality, not a valid original Decimal28 lexeme. Starting from the valid pending `ob_union` zone, its exact text is `2.107142857142857142857142857` and binary ATR is `2.107142857142857`; adding leading whitespace or an accepted numeric-prefix suffix leaves that conversion unchanged, so this predicate admits text the scanner never emits. The new schema likewise uses an unanchored pattern (`contracts/az03-native-v1.schema.json:3569`). Successful continuation carries the altered exact string into raw/setup evidence (`mt5/Tests/AZ03/OrderBlockCases.mqh:28`), breaking the exact-evidence contract. Add strict whole-string validation for the supported Decimal28 representation at Restore and the wire boundary, and a regression using malformed numeric text that still converts to the original double. Preserve valid recurring/terminating/scientific forms and exact exponent text. The existing `"garbage"` guard (`mt5/Tests/AZ03/OrderBlockCases.mqh:172`) only exercises a conversion mismatch for this nonzero ATR; it does not cover this case. This finding is by source inspection; no new native execution was launched.
- **I2 — Require the original origin-open clock, rather than any earlier clock.** `mt5/Include/AZ03/OrderBlock.mqh:250` rejects only `z.origin.first_open > z.block.candle_time-300`. Every accepted M5 candle has exactly300seconds duration (`mt5/Include/AZ03/Liquidity.mqh:10`), and formation sets `origin.first_open` from the same opposing candle whose close is `block.candle_time` (`mt5/Include/AZ03/OrderBlock.mqh:164`). Therefore equality is mandatory. In the pending `ob_union` checkpoint, change only origin.first_open from `2026-01-06T01:25:00+00:00` to `2026-01-06T01:20:00+00:00`, leaving block.candle_time=`01:30`, geometry and all IDs unchanged. Every current Restore condition still passes. Reclaim/regionalization then propagates a fictitious original-leg clock into the full component evidence. Replace the inequality with exact equality and add rejection/unchanged-state/valid-continuation coverage for this one-field corruption. This does not require a new history-retention policy or reconstructing unavailable bars. This finding is by source inspection; no new native execution was launched.

## Minor

- None.

# Checks

- Read the complete source projection once, including every source, generator, schema, harness, runner and test hunk. The only omitted portion was the generated literal body under the documented deterministic-regeneration ruling; inspected its header/representative structure and regenerated the whole payload outside the checkout.
- Read-only regeneration independently reproduced26vectors,542 M5 inputs,12 raw parents and11 selected stage parents; header380961bytes, SHA256 `bc10791fcbc6d7a6a7bb00a853b39fac51ff7ded16902143442bf243d2be6ff0`, byte-for-byte equal to the checked-in header. All121 frozen files verified; manifest SHA256 `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`. Loaded indicator imports all resolve to manifest-bound frozen source (`src/az03_native/order_block_vectors.py:87`, `:220`, `:239`). Coverage observations confirm opposing-candle rejection, used identity, exact/below tick and body boundaries, both OB directions, raw ambiguity, external-sweep rejection,12/13-bar retests, H1 freshness/24h, retained pre-gap context, simultaneous confirmations and original IFVG region control.
- Independently revalidated all seven retained provenance records through `validate_native_evidence` against complete current source hashes, immutable compiled inputs, artifact hashes and compiler/runtime snapshots. All accepted: smoke1/0, deliberate RED1/1 with expected1, contracts93/0, feed72/0, H1118/0, IFVG253/0, OB387/0; every compile0errors/0warnings. This is provenance validation, not a new native run (`.tmp/task6-evidence/final-current-proof.json:1`).
- Read retained full output:2030passed,3skipped,178.33seconds; no warning/error output. No suite rerun, terminal launch, order, evaluation-account action, financial calculation, source/index/HEAD mutation or subagent dispatch. Only this report was written.

# Assessment

**Task quality: Needs fixes.**

The source-stage port has strong independent oracle and actual-native coverage, and the principal OB/S04 semantics match the frozen implementation. The two accepted checkpoint corruptions undermine the required preservation of exact original evidence; fix and cover those focused cases before approval. No broad rerun or optional feature expansion is requested by this review.
