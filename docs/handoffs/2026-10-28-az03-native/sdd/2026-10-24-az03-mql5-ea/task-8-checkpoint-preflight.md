# Task8 pure-strategy checkpoint codec preflight

Read-only implementation support, not a code review, implementation, test result or acceptance proof. Snapshot: `a808dbf654efd7690d679c2ac52de571cc9f2b0f`. Scope is only the typed state saved/restored by Task7, plus baseline Wire/File facilities. Task8's brief and handoff permit a test-only serialized checkpoint; this is distinct from Task9 production journal/state durability.

All line citations below refer to that immutable Git snapshot, not concurrent Task8 edits. The seven inspected working-tree include blobs matched the corresponding baseline blobs when inspected. No tests, native calls, source edits, index changes or branch changes were performed. Only this document is written. Baseline reads used `git show a808dbf:<path>`; concurrent new replay files were not evaluated.

## Exact saved scope

`CAZStrategy.Save(AZState &state, AZError &error)` writes exactly five members: `strategy`, `h1`, `liquidity`, `ifvg`, `order_block` (Strategy.mqh:238). It preserves the caller's other AZState members. Each module Save copies its corresponding typed checkpoint (H1Context.mqh:349; Liquidity.mqh:215; Ifvg.mqh:137; OrderBlock.mqh:242).

`CAZStrategy.Restore(AZState &state, AZError &error)` validates a local copy, restores module states and assigns its internal state only after validation (Strategy.mqh:243,321). Internal struct assignment is the existing transaction mechanism; it does not demonstrate storage round-trip. Task8 must encode actual Save output, close/reopen bytes, decode a fresh AZState and Restore into a fresh CAZStrategy, then compare the entire suffix.

AZState has 13 direct members (Types.mqh:291). The other eight are externally owned or unused by this pure strategy Save: `envelope`, `id`, `positions[]`, `consumed_regions[]`, `attempts[]`, `intents[]`, `last_event_id`, `feed`. Excluding these eight is correct only with an explicit pure-strategy replay scope. It cannot establish feed revision acknowledgement, positions, one-fill execution locks, order intent, money/account state, crash recovery or production durability. `m_stages` is cleared on Restore; OB `raw` parents are also cleared (Strategy.mqh:321; OrderBlock.mqh:291). Neither is a saved subtree. A replay consumer's input cursors and pending journal formatting/sorting buffers are external state and still need binding.

## Saved roots and direct field counts

Counts mean declared direct member names, including an array as one member; constructors and expanded descendants are not counted. The five roots contain **71** direct members. Their complete transitive closure contains **34 distinct struct types / 305 direct member declarations**, with **31 dynamic array declarations** (10 primitive/string, 21 struct) and **two fixed array declarations**. These are schema inventory counts, not serialized byte sizes or maximum allocated elements.

| Saved member / type | Count | Primitive scalar members | Primitive arrays | Direct nested members / struct arrays | Snapshot declaration |
|---|---:|---|---|---|---|
| strategy / AZStrategyCheckpoint | 9 | configured; index; segment | None | spec; map; history[]; opening; pivots[]; selected[] | Types.mqh:285 |
| h1 / AZH1Checkpoint | 14 | configured; symbol; tick_size; decimal_places; segment_hours; atr_observed_hours; prior_atr_places; prior_atr_sum; prior_atr_ready | int range_places[]; long ranges[] | previous[]; closures[]; context | Types.mqh:172 |
| liquidity / AZLiquidityCheckpoint | 25 | configured; day_present; day_published; ambiguous; symbol; map_id; map_version; tick_size; day_low; day_high; index; segment; first_open; day_start; day_end; day_last_close; day_observed; day_gaps | None | previous[]; levels[]; published[]; ifvg_long; ifvg_short; ob_long; ob_short | Types.mqh:250 |
| ifvg / AZIfvgCheckpoint | 10 | configured; symbol; tick_size; index; segment; context_floor | double ranges[] | previous[]; zones[]; context | Types.mqh:261 |
| order_block / AZOBCheckpoint | 13 | configured; symbol; tick_size; index; segment; decimal_places | long ranges[]; int range_places[] | previous[]; zones[]; sweeps[]; used[]; context | Types.mqh:268 |

Every named field must be represented, including apparently redundant clocks, flags, source evidence, original bars, and inactive/absent values under a declared exact representation. A state fingerprint built from observation JSON is not an inventory of all saved members.

## Transitive dependency / count table

The root table above plus this table covers all 34 types. The nested-member column lists struct dependencies only; scalar/string fields still count and must be retained.

| Dependent type | Direct fields | Nested members | Snapshot declaration |
|---|---:|---|---|
| AZSymbolSpec | 10 | `envelope: AZEnvelope` | Types.mqh:40 |
| AZEnvelope | 5 | `binding: AZBinding`; `utc: AZOptionalText` | Types.mqh:14 |
| AZBinding | 4 | None | Types.mqh:8 |
| AZOptionalText | 2 | None | Types.mqh:12 |
| AZClockMap | 10 | `envelope: AZEnvelope`; `evidence_id: AZOptionalText`; `rows: AZClockRow[dynamic]`; `ny_rows: AZNYRow[dynamic]` | Types.mqh:55 |
| AZClockRow | 7 | None | Types.mqh:48 |
| AZNYRow | 5 | None | Types.mqh:53 |
| AZBar | 14 | `envelope: AZEnvelope`; `utc_open: AZOptionalText`; `utc_close: AZOptionalText`; `spread: AZOptionalNumber` | Types.mqh:29 |
| AZOptionalNumber | 2 | None | Types.mqh:10 |
| AZOpeningCheckpoint | 4 | `windows: AZOpeningWindow[3]` | Types.mqh:280 |
| AZOpeningWindow | 3 | `range: AZOpeningRange` | Types.mqh:275 |
| AZOpeningRange | 7 | None | Types.mqh:146 |
| AZProtectPivot | 9 | None | Types.mqh:136 |
| AZSetup | 25 | `envelope: AZEnvelope`; `fvg_time: AZOptionalText`; `h1_evidence: AZEvidence[dynamic]`; `sweep_evidence: AZEvidence[dynamic]`; `region_evidence: AZEvidence[dynamic]`; `protection_evidence: AZEvidence[dynamic]`; `ifvg: AZIfvgEvidence`; `ob: AZOBEvidence`; `s04: AZS04Evidence`; `opening: AZOpeningRange`; `shared: AZSharedEvidence` | Types.mqh:156 |
| AZEvidence | 9 | `low: AZOptionalNumber`; `high: AZOptionalNumber`; `price: AZOptionalNumber`; `atr: AZOptionalNumber`; `original_id: AZOptionalText` | Types.mqh:21 |
| AZIfvgEvidence | 6 | `zone: AZSourceZone`; `sweep: AZSweep`; `context: AZH1Context`; `origin: AZEvidence`; `ifvg_region: AZEvidence`; `sweep_region: AZEvidence` | Types.mqh:106 |
| AZSourceZone | 6 | None | Types.mqh:79 |
| AZSweep | 6 | `level: AZLiquidityLevel` | Types.mqh:74 |
| AZLiquidityLevel | 10 | None | Types.mqh:67 |
| AZH1Context | 10 | `active: AZH1Zone`; `pending: AZH1Zone`; `closure: AZH1Closure` | Types.mqh:98 |
| AZH1Zone | 16 | `formation_bars: AZBar[3]`; `respect_bar: AZBar` | Types.mqh:81 |
| AZH1Closure | 5 | None | Types.mqh:92 |
| AZOBEvidence | 19 | `block: AZSourceRegion`; `origin: AZSourceRegion`; `raw_sweep: AZSweep`; `sweep: AZSweep` | Types.mqh:117 |
| AZSourceRegion | 7 | None | Types.mqh:112 |
| AZS04Evidence | 19 | `components: AZSourceRegion[dynamic]`; `regional: AZSourceRegion`; `campaign: AZSourceRegion` | Types.mqh:125 |
| AZSharedEvidence | 4 | `protection: AZProtectionEvidence` | Types.mqh:151 |
| AZProtectionEvidence | 6 | `pivot: AZProtectPivot` | Types.mqh:141 |
| AZClosureCount | 2 | None | Types.mqh:97 |
| AZOBUsed | 2 | None | Types.mqh:267 |

The primitive arrays below are easy to miss because they occur inside nested structs:

- `AZBar.quality_flags[]`: string, order and original spelling preserved.
- `AZSetup.parent_ids[]`, `original_times[]`, `region_ids[]`: string, original order/identity preserved.
- `AZOpeningCheckpoint.ranges[]`, `AZIfvgCheckpoint.ranges[]`: binary double ranges.
- `AZH1Checkpoint.ranges[]`, `AZOBCheckpoint.ranges[]`: signed64 integer decimal coefficients, not double ranges.
- `AZH1Checkpoint.range_places[]`, `AZOBCheckpoint.range_places[]`: integer decimal lineage.

The two fixed arrays are `AZOpeningCheckpoint.windows[3]` and `AZH1Zone.formation_bars[3]`. Repeated AZH1Context trees occur in H1, IFVG, OB and selected setup evidence; each must survive, rather than being reconstructed from another context that happens to agree on one fixture.

## Complete direct-member inventory

This inventory is documentation of the baseline declarations, not codec code or an expected strategy algorithm. It permits field-by-field coverage checking without relying on the encoder's own selected-field list. Expand every struct member recursively and every actual array element; empty arrays still require their zero length.

| Type | All direct members, declaration order |
|---|---|
| AZStrategyCheckpoint | `bool configured`; `AZSymbolSpec spec`; `AZClockMap map`; `long index`; `long segment`; `AZBar history[]`; `AZOpeningCheckpoint opening`; `AZProtectPivot pivots[]`; `AZSetup selected[]` |
| AZSymbolSpec | `AZEnvelope envelope`; `double tick_size`; `double tick_value`; `double point`; `double contract_size`; `double volume_min`; `double volume_max`; `double volume_step`; `int digits`; `string currency` |
| AZEnvelope | `string version`; `string kind`; `string time_basis`; `AZBinding binding`; `AZOptionalText utc` |
| AZBinding | `string server`; `string login`; `string symbol`; `string magic` |
| AZOptionalText | `bool present`; `string value` |
| AZClockMap | `AZEnvelope envelope`; `string id`; `long server_from`; `long server_until`; `int offset_seconds`; `bool verified`; `AZOptionalText evidence_id`; `string map_version`; `AZClockRow rows[]`; `AZNYRow ny_rows[]` |
| AZClockRow | `long server_from`; `long server_until`; `long utc_from`; `long utc_until`; `int offset_seconds`; `string provenance`; `string version` |
| AZNYRow | `long utc_from`; `long utc_until`; `int offset_seconds`; `string provenance`; `string version` |
| AZBar | `AZEnvelope envelope`; `string id`; `string timeframe`; `long server_open`; `long server_close`; `AZOptionalText utc_open`; `AZOptionalText utc_close`; `double open`; `double high`; `double low`; `double close`; `double volume`; `AZOptionalNumber spread`; `string quality_flags[]` |
| AZOptionalNumber | `bool present`; `double value` |
| AZOpeningCheckpoint | `long day`; `long last_close`; `double ranges[]`; `AZOpeningWindow windows[3]` |
| AZOpeningWindow | `int phase`; `int count`; `AZOpeningRange range` |
| AZOpeningRange | `string id`; `long start`; `long known_at`; `long low_at`; `long high_at`; `double low`; `double high` |
| AZProtectPivot | `string id`; `string side`; `double price`; `double center_low`; `double center_high`; `long index`; `long formed_at`; `long known_at`; `long center_open` |
| AZSetup | `AZEnvelope envelope`; `string id`; `string source`; `string family`; `string parent_ids[]`; `string priority`; `string direction`; `string original_times[]`; `string inversion_time`; `string structure_id`; `string region_ids[]`; `AZOptionalText fvg_time`; `AZEvidence h1_evidence[]`; `AZEvidence sweep_evidence[]`; `AZEvidence region_evidence[]`; `AZEvidence protection_evidence[]`; `double atr`; `double stop`; `double target`; `double entry`; `AZIfvgEvidence ifvg`; `AZOBEvidence ob`; `AZS04Evidence s04`; `AZOpeningRange opening`; `AZSharedEvidence shared` |
| AZEvidence | `string id`; `string kind`; `string known_at`; `AZOptionalNumber low`; `AZOptionalNumber high`; `AZOptionalNumber price`; `AZOptionalNumber atr`; `AZOptionalText original_id`; `bool allowed` |
| AZIfvgEvidence | `AZSourceZone zone`; `AZSweep sweep`; `AZH1Context context`; `AZEvidence origin`; `AZEvidence ifvg_region`; `AZEvidence sweep_region` |
| AZSourceZone | `string id`; `string direction`; `double low`; `double high`; `long known_at`; `long index` |
| AZSweep | `bool present`; `AZLiquidityLevel level`; `long known_at`; `long index`; `double low`; `double high` |
| AZLiquidityLevel | `string id`; `string side`; `double price`; `long known_at`; `long pivot_time`; `long index`; `long valid_until`; `long range_first_open`; `int observed_bars`; `int internal_gaps` |
| AZH1Context | `AZH1Zone active`; `AZH1Zone pending`; `AZH1Closure closure`; `long observed_at`; `long observed_hours`; `double ema20`; `double ema50`; `string direction`; `string dual_direction`; `string slope_direction` |
| AZH1Zone | `bool present`; `bool respected`; `string id`; `string direction`; `string middle_prior_atr_exact`; `double low`; `double high`; `double far_edge`; `double near_edge`; `long formation_known_at`; `long respect_known_at`; `long middle_atr_sum`; `int middle_atr_scale`; `int middle_atr_places`; `AZBar formation_bars[3]`; `AZBar respect_bar` |
| AZH1Closure | `bool present`; `bool recognized`; `long start`; `long end`; `long known_at` |
| AZOBEvidence | `bool present`; `string id`; `string direction`; `string atr_exact`; `long index`; `long formation`; `long touch`; `long confirmation`; `AZSourceRegion block`; `AZSourceRegion origin`; `double displacement_close`; `double atr`; `double body`; `double entry_level`; `double break_price`; `long break_known_at`; `long range_first_open`; `AZSweep raw_sweep`; `AZSweep sweep` |
| AZSourceRegion | `string name`; `string id`; `double low`; `double high`; `long known_at`; `long candle_time`; `long first_open` |
| AZS04Evidence | `string parent_id`; `string original_regional_id`; `bool regional_present`; `bool annotated`; `AZSourceRegion components[]`; `AZSourceRegion regional`; `AZSourceRegion campaign`; `double buffer_atr`; `double tick_size`; `string structure_id`; `string structure_kind`; `string evidence_id`; `string campaign_policy`; `long structure_known_at`; `long broken_at`; `long protected_at`; `long campaign_known_at`; `double broken`; `double protected_price` |
| AZSharedEvidence | `string family`; `string parent_id`; `string regional_mode`; `AZProtectionEvidence protection` |
| AZProtectionEvidence | `bool present`; `double low`; `double high`; `long first_open`; `long known_at`; `AZProtectPivot pivot` |
| AZH1Checkpoint | `bool configured`; `string symbol`; `double tick_size`; `int decimal_places`; `int segment_hours`; `int atr_observed_hours`; `int range_places[]`; `int prior_atr_places`; `long ranges[]`; `long prior_atr_sum`; `bool prior_atr_ready`; `AZBar previous[]`; `AZClosureCount closures[]`; `AZH1Context context` |
| AZClosureCount | `string signature`; `long count` |
| AZLiquidityCheckpoint | `bool configured`; `bool day_present`; `bool day_published`; `bool ambiguous`; `string symbol`; `string map_id`; `string map_version`; `double tick_size`; `double day_low`; `double day_high`; `long index`; `long segment`; `long first_open`; `long day_start`; `long day_end`; `long day_last_close`; `int day_observed`; `int day_gaps`; `AZBar previous[]`; `AZLiquidityLevel levels[]`; `AZLiquidityLevel published[]`; `AZSweep ifvg_long`; `AZSweep ifvg_short`; `AZSweep ob_long`; `AZSweep ob_short` |
| AZIfvgCheckpoint | `bool configured`; `string symbol`; `double tick_size`; `double ranges[]`; `long index`; `long segment`; `long context_floor`; `AZBar previous[]`; `AZSourceZone zones[]`; `AZH1Context context` |
| AZOBCheckpoint | `bool configured`; `string symbol`; `double tick_size`; `long index`; `long segment`; `AZBar previous[]`; `long ranges[]`; `int range_places[]`; `int decimal_places`; `AZOBEvidence zones[]`; `AZSweep sweeps[]`; `AZOBUsed used[]`; `AZH1Context context` |
| AZOBUsed | `long candle_time`; `string direction` |

## Bounds that can be enforced before allocation

These are existing Restore limits, not new strategy filters. Also bound every element count by remaining payload bytes and checked integer arithmetic before resize/read.

| Array / scalar | Existing semantic bound or invariant | Snapshot guard |
|---|---|---|
| strategy.history | size = min(200,index+1); index >= -1; 0 <= segment <= index+1 | Strategy.mqh:247 |
| strategy.pivots | <=26; full actual active pivot inventory reconstructed and compared | Strategy.mqh:248,295,311 |
| strategy.selected | <=2, final physical merge evidence at current close; not a position cap | Strategy.mqh:263 |
| opening.ranges | <=14 and exact original binary true-range lineage | Strategy.mqh:248,278 |
| opening.windows | exactly3 by type; phase0..3, count0..3; actual lifecycle validation | Types.mqh:282; Strategy.mqh:286,294 |
| h1.previous | exactly min(2, observed_hours) | H1Context.mqh:360 |
| h1.ranges / range_places | <=14, equal lengths, size=min(14,atr_observed_hours) | H1Context.mqh:359 |
| H1 decimal lineage | decimal_places0..17; atr_observed_hours0..15; prior_atr_ready iff15; nonnegative sums and bounded places | H1Context.mqh:357,361,365,369 |
| liquidity.previous / levels / published | <=4 / <=150 / <=4 | Liquidity.mqh:221 |
| liquidity daily state | observed/gap/extrema/last-close lineage retained and validated | Liquidity.mqh:222,229 |
| ifvg.previous / ranges / zones | <=3 / <=14 / <=31; valid index/segment/context_floor | Ifvg.mqh:143 |
| order_block.previous / ranges | <=6 / <=14; range_places same length | OrderBlock.mqh:249 |
| order_block.zones / sweeps / used | <=13 / <=13 / <=7 | OrderBlock.mqh:250 |
| OB decimal lineage | decimal_places0..17; places within scale; checked accumulated coefficient | OrderBlock.mqh:249,255,257 |

No hard module count cap was found for `AZClockMap.rows[]`, `ny_rows[]`, `h1.closures[]`, nested `AZBar.quality_flags[]`, setup string/evidence arrays, or S04 components. The codec must declare a separate storage budget tied to the input pack/schema and reject oversized input, never silently trim. Clock row counts can be exactly bound to the pack's declared map. Closure signatures accumulate distinct actual observed gaps; a conservative pack-specific cap can derive from supplied H1 observations/gaps, not an invented lifetime strategy cap (ObservedCalendar.mqh:26). String budgets must admit every declared original ID, flag and decimal lexeme, with checked code-unit/byte length conversions.

Hard count guards do not validate nested contents or external bindings by themselves. Continue calling actual Restore; do not duplicate its strategy validation in a new algorithm.

## Exact numeric and optional-value preservation

1. `AZH1Zone.middle_prior_atr_exact` is a string in every active/pending/context occurrence, including selected setup IFVG context. Empty means unavailable; `"0"` means measured zero (Types.mqh:83). Its text and `middle_atr_sum`/`middle_atr_scale`/`middle_atr_places` lineage must all survive. H1 Restore checks exact generated text equality (H1Context.mqh:302).
2. `AZOBEvidence.atr_exact` occurs in retained OB zones and selected setup OB evidence. Preserve the original decimal text including exponent case and trailing zero evidence; never parse to double and format it back. The existing validator explicitly avoids narrowing its coefficient or rewriting precision (OrderBlock.mqh:4). Retained OB Restore checks grammar and double agreement (OrderBlock.mqh:270).
3. H1/OB `ranges[]`, sums, indices, epoch clocks and closure counters are signed64 integers. Encode/read full width; an intermediate JSON/JavaScript double loses values above2^53. Binding login/magic, original row IDs and all IDs are strings even when numeric-looking; preserve their full string form.
4. All `double` members require exact binary round-trip, including EMA and opening/IFVG ranges; coarse decimal formatting is unsafe. Strategy Restore reconstructs opening range history and compares with `!=` (Strategy.mqh:280). A binary codec needs explicit double representation; a text codec needs verified round-trip representation/parser. Raw-float comparison tolerance is irrelevant to checkpoint integrity and cannot excuse a changed gate or tick.
5. Retain every `AZOptionalText`/`AZOptionalNumber` presence bit separately from its stored value. Empty string, zero, absent, and present-empty are distinct typed representations. Default nested bars/zones may have zero-valued inactive fields; do not validate them as observed positive-price bars merely because the codec walked them.
6. `priority`, structure IDs, parent IDs, original times and region IDs remain literal strings; do not recreate identities by recomputing the strategy. Preserve explicit null conventions used by source observation serialization separately from checkpoint storage.
7. Strings are typed MQL strings, not delimiter-free ASCII. Declare encoding and units; preserve quotes, backslashes, control characters, Unicode and empty strings. Length-prefixing is useful only with validated count/encoding and complete reads. JSON needs whole-string escape handling and duplicate/unknown/missing-field policy.

## Lexeme and canonical-form constraints

The codec must preserve text as text; grammar validation is not permission to canonicalize it.

| Stored value | Exact form / constraint from baseline |
|---|---|
| AZH1Zone.middle_prior_atr_exact | Empty is unavailable. Present valid-zone text must equal AZH1ATRText(sum,scale,places) byte-for-byte. The helper documents Decimal(sum/14), precision28, ROUND_HALF_EVEN, preserving inherited range exponents for terminating division (H1Context.mqh:75). It emits uppercase E with negative exponent only when adjusted exponent < -6; otherwise fixed decimal text, retaining the helper's inherited places (H1Context.mqh:97). Do not replace it with a numerically equivalent shorter string. |
| AZOBEvidence.atr_exact | Whole-string grammar equivalent to `[0-9]+(?:\.[0-9]+)?(?:E[+-]?[0-9]+)?`; no leading mantissa sign, lowercase e, whitespace, partial-prefix match or trailing decimal point. Coefficients are deliberately not narrowed to signed64 (OrderBlock.mqh:4). Numerically equal forms such as 1.0, 1.00 and 1.00E+0 are distinct stored text; preserve whichever actual Save emitted. |
| IDs, priority, binding login/magic, closure signature | Literal strings. No integer coercion, trim, case-fold, Unicode normalization, rehash or split/rejoin. Empty string remains empty where the source representation uses it. |
| Original UTC labels / AZOptionalText | Preserve original text, presence bit and stored value. Native helper ISO forms are not permission to rewrite pack labels, convert Z/+00:00, or infer an absent UTC value. |
| Binary double | Preserve its original64bit value through storage. Numeric equality and a display string are weaker evidence, especially signed zero. A binary format must declare representation/width; bit-preserving transport is separate from actual Restore's semantic validation. |
| bool / int / long | Explicit0/1 and signed32/signed64 ranges in a declared binary format; no floating intermediary for integer fields. Signed64 decimal coefficient lineage is retained even if a related double has the same display value. |

## Independent complete-member coverage recommendation

Re-encoding decoded bytes is insufficient: an encoder and decoder generated from the same accidentally shortened list can omit the same member and still reproduce identical bytes. Suffix parity can also miss fields not exercised by one cut.

Use the baseline Types declarations and five Save roots as an independent inventory. Compare the generated encoder and decoder's visited (type,field,type/array-shape) sets against this inventory, including **34 types / 305 declarations / 31 dynamic and 2 fixed array declarations**. Check set equality, not only aggregate totals: a duplicate field can hide an omission. Ensure matching schema/type-inventory hashes bind that exact declaration set.

Separately compare the pre-encode actual Save graph to the decoded graph at every member path, with exact string/optional/array-order/integer equality and double-bit equality. That equality traversal must not obtain its field list from the encoder/decoder output or their common filtered registry. Otherwise the same omission can also vanish from the checker. A preserved independent inventory review is still needed if both traversals are mechanically derived from Types.

Include a focused codec-only member-coverage check that uses distinguishable values/lengths/optional flags in each reachable member, including nested contexts and inactive payloads. Such storage examples need not pass strategy Restore because their purpose is lossless transport, not strategy validity. For actual Restore acceptance, use only actual Save output and unchanged native validation. A mutation that changes one original member must change the independently observed decoded member or fail decoding; byte equality alone is not the assertion. No tests or test code were authored or run in this preflight.

Continue full actual Save/reopen/decode/fresh Restore suffix comparisons at meaningful cuts as the behavioral proof. The independent member check and actual suffix comparison answer different questions and both are needed before claiming complete serialized strategy state.

## Baseline Wire/File limitations and codec pitfalls

`Wire.mqh` provides JSON escaping, digit checks and **AZEncodeEvent only** (Wire.mqh:5,25). It is not a typed AZState serializer/decoder. The baseline `contracts/az03-native-v1.schema.json` `$defs.state` includes feed/h1/liquidity/ifvg/order_block but **does not include strategy** or an AZStrategyCheckpoint definition. Consequently neither that schema nor `AZStrategyStateText` establishes complete Task8 checkpoint coverage.

`AZStrategyStateText` is a test comparison fingerprint that omits numerous saved fields (StrategyCases.mqh:125). Its midpoint restart currently passes an AZState directly in memory (StrategyCases.mqh:101). Reusing that fingerprint or struct assignment as the persisted payload would miss the handoff requirement.

Baseline harness files are UTF-8 text under the isolated per-run test namespace with FileOpen/FileWriteString/FileFlush/FileClose (AZ03Harness.mq5:128). They are summary writers; they do not supply complete checkpoint reads, hashes, framing or atomic production journal semantics.

For binary storage, avoid raw FileWriteStruct/read or memory dumping of these nonprimitive graphs: strings/dynamic arrays need explicit traversal and lengths, fixed arrays need all elements, and struct padding/ABI is not a portable wire contract. Declare integer widths, bool0/1, endian/order, double representation and string encoding. Check every primitive/string read/write count; EOF/default zero is never success. Explicit low-level primitives do not by themselves solve truncation or allocation overflow.

For text storage, use a declared complete schema with all fields and exact types; reject truncated JSON/records, duplicate keys, missing required fields, unexpected fields/version, invalid optional flags and trailing garbage. Generic numeric parsing must reject overflow, nonfinite doubles and malformed lexemes rather than accepting a prefix/default zero. Do not coerce bool/string/integer types. This storage validation is separate from calling production Restore.

## Required artifact and stream binding

The test-only checkpoint envelope should identify its own codec/schema version, exact encoded scope and schema/type inventory hash. `az03-native-v1` on AZEnvelope alone does not describe the added strategy graph or binary field order. Bind the exact Types/module closure and wrapper/harness/codec sources, accepted build/runtime provenance, pack manifest identity, original/derived DB/derivation hashes, complete normalized bar inputs, quality companion/mapping, symbol spec and complete clock-map assumption/version. The existing immutable Task7 baseline does not automatically bind concurrent Task8 codec edits.

Bind payload byte length + SHA256 independently to the immutable run manifest and checkpoint metadata. A checksum saved next to a mutable payload alone does not bind its interpretation or provenance. Include the checkpoint cut and the consumed/output prefix identities so an otherwise valid checkpoint from another run, map, close or cursor cannot be swapped.

The strategy does not save replay stream offsets. Bind both next M5 cursor and next H1 cursor to original row identity, order and cutoff; strategy.index counts processed M5 only. Include last processed close ID/times and last consumed H1 identity/time; enforce no skipped, duplicated or future H1 input on resume. Bind the journal prefix count/hash (and any output byte offset used); a strategy restore with a stale output cursor can duplicate or omit no-trade rows. If replay output buffers delayed/sorted opening absence evidence or other pending records, their replay-level state must also be saved/bound or handled by a documented deterministic complete-output comparison.

A fresh reader must be able to select the exact next inputs and suffix with only the manifest, checkpoint and declared replay metadata. Replaying from zero or using preexisting in-memory pointers fails the requested restart proof. Preserve full suffix comparison, every processed no-trade close and all emitted stages; a final aggregate or setup-only comparison is insufficient.

## Malformed/truncated decode guards

- Open/read/decode into fresh temporary state. Failed read, hash check, schema check or Restore must not replace an accepted engine/checkpoint or produce an empty successful trace.
- Require exact magic/schema/codec version/scope, expected source/pack/binding hashes, length and complete consumption. Reject swapped checkpoint/cursor, wrong map/spec, wrong original ID and appended/truncated payload.
- Validate count sign/range before allocation or multiplication, checked nested byte budgets/depth, valid bool encodings and fixed-array lengths. Check ArrayResize success, read/write byte counts and end-of-file boundaries at each step.
- Reject truncated primitive/string/array elements, malformed encodings/escapes, invalid signed64/int32 conversion, nonfinite doubles and wrong lexeme types; never replace failures with constructor defaults. Decode optional payloads consistently even when absent.
- Require complete type/field coverage. Preserve array order and duplicates exactly as stored, leaving semantic duplicate validation to actual Restore. Do not silently deduplicate levels, closures, flags or evidence.
- Close the writer, reopen the saved artifact and verify what was read; decode a fresh AZState and Restore into a fresh engine. Compare Save-after-Restore coverage and entire resumed suffix against the uninterrupted trace. Checkpoint cuts should expose initialized state, partial/ready/consumed opening lifecycle, real selected setup, active H1/OB/IFVG evidence, gaps and the200-bar retention boundary where available.
- Retain failed artifacts and mark proof rejected. Task7's seven accepted current proofs and unaccepted IFVG environment refresh remain separate; this preflight adds no native acceptance proof.

These recommendations concern finite offline replay serialization. They do not establish Task9 crash-consistent journal commits, exactly-once execution, account reconciliation, migration or forward Observe readiness.

