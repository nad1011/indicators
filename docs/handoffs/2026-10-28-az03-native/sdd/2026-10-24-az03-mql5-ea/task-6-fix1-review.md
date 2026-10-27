# Finding Verdicts

- **I1 — Validate retained exact ATR text as complete decimal evidence — ADDRESSED.** `AZOBATRTextValid` checks every character of the nonnegative integer/fraction/uppercase-E grammar before the existing finite/binary-equality guards, without coefficient narrowing or text normalization (`mt5/Include/AZ03/OrderBlock.mqh:6`, `:270`). The published wire pattern now anchors both ends and explicitly excludes a terminal newline (`contracts/az03-native-v1.schema.json:3571`). Seven malformed same-double variants exercise native rejection, unchanged state and whole-frozen-parent continuation; four valid recurring/terminating/scientific lexemes survive Restore/Save/raw output unchanged (`mt5/Tests/AZ03/OrderBlockCases.mqh:220`, `:234`, `:243`). Python assertions inspect actual native observations and test the published pattern using substring-search semantics as well as the offline validator (`tests/test_az03_native_order_block.py:71`, `:157`, `:184`).
- **I2 — Require the original origin-open clock — ADDRESSED.** Restore now requires `origin.first_open == block.candle_time-300`, so an earlier invented clock cannot pass (`mt5/Include/AZ03/OrderBlock.mqh:273`). Native variant7 changes only the saved origin-open clock by minus300seconds and checks rejection, unchanged state and exact valid continuation (`mt5/Tests/AZ03/OrderBlockCases.mqh:226`, `:234`). Independently inspected retained actual output: the `01:20` corruption rejects, while the returned whole frozen parent retains origin-open `01:25` and block-close `01:30`.

# New Breakage in the Fix Diff

- None. The five-file fix changes only the lexical predicate, wire anchoring, origin equality, focused regression observations/assertions and the required assertion count. Native and schema grammars agree; original source-stage algorithms, thresholds, IDs, generated vectors and stage boundaries remain outside the fix.

# Out-of-Scope Observations

- None newly identified. Previously recorded broker-clock, Task7 composition, Task9 durable wire/admission and live-parity release prerequisites remain separate from this scoped approval.

# Checks

- Read the supplied `431c6e4..e991681` fix diff once and the appended Task6 fix1 report; inspected only the five-file fix scope for new breakage. No git command, suite rerun, terminal launch, order, evaluation-account action, financial run, helper dispatch or product/source/index/HEAD mutation.
- Read `.tmp/task6-evidence/fix1-focused-final.txt`:72passed,0skips,140.84seconds; pristine output. The report names the exact covering six-test-module command. Read scoped Ruff output:all checks passed. The pre-fix2030pass full-suite result is correctly distinguished from post-fix evidence.
- Independently revalidated `.tmp/task6-evidence/fix1-final-current-proof.json` current source hashes and all seven retained provenance records through `validate_native_evidence`: smoke1/0, deliberate RED1/1 expected1, contracts93/0, feed72/0, H1118/0, IFVG253/0, OB431/0; all accepted with compiler0errors/0warnings. This was read-only artifact validation, not a native rerun.
- Independently checked all eight actual corruption observations have same_double/rejected/unchanged/continued=true and each emitted setup equals the complete unchanged frozen `ob_union` expected parent. Checked all four valid observations preserve exact input text through actual continuation. All121 frozen source hashes remain exact; generated header SHA256 remains `bc10791fcbc6d7a6a7bb00a853b39fac51ff7ded16902143442bf243d2be6ff0`.

# Verdict

**Fix round: All findings addressed, no new Critical/Important breakage.**

**Task6 spec compliance: Approved within the documented Task6 stage rulings. Task quality: Approved.**

The added guards close both specific accepted-corruption paths and preserve valid Decimal evidence without introducing a precision limit or normalization. Retained actual-native evidence covers rejection, transactionality and exact valid continuation; no broader review or new validation run is required for this fix gate.
