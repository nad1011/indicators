### Finding Verdicts

- **Restored H1 evidence bypasses causality checks — ADDRESSED.** `mt5/Include/AZ03/Ifvg.mqh:23` adds one shared predicate requiring a causal observed clock, matching direction/active presence, respected active structure, positive formation clock, and formation <= respect <= observation. Both Step (`Ifvg.mqh:131`) and Restore (`Ifvg.mqh:157`) call it before state assignment. The future-respect checkpoint can no longer survive Restore. `mt5/Tests/AZ03/IfvgCases.mqh:163` covers five corruption variants, failed-Restore transactionality, rejection through Step using the same predicate, and exact valid-parent continuation.
- **Invalid retained daily extrema can publish impossible liquidity — ADDRESSED.** `mt5/Include/AZ03/Liquidity.mqh:228` rejects nonfinite/nonpositive/inverted daily bounds and requires them to contain the retained last bar, whose open must belong to the observed day and whose close must match day_last_close. `mt5/Tests/AZ03/IfvgCases.mqh:200` covers eight corruptions, unchanged state after rejection, and exact valid99/101 publication. The new check permits an observed bar whose open belongs to the day but whose close crosses NY17; the regression at `IfvgCases.mqh:231` verifies fresh-instance Restore and next-bar continuation.
- **Source entry quote is absent from the setup schema — ADDRESSED.** `contracts/az03-native-v1.schema.json:962` adds numeric entry and the required list now includes it. `tests/test_az03_native_contracts.py:30` verifies the original101.0 quote survives validator/JSON roundtrip and rejects omission, null, string, bool, Infinity and NaN. No default/zero substitute drops the source quote.

### New Breakage in the Fix Diff

- None identified. The changes address the three findings without changing source thresholds, IDs, source ordering, gap-context replacement rules, generated vectors, or later regional transformation.
- Checked the named new-predicate compatibility risk against existing `mt5/Include/AZ03/H1Context.mqh:286` and `H1Context.mqh:389`: production H1 output and its existing Restore contract already require context direction to equal the respected active direction, or empty when no active structure is present. The new shared IFVG predicate therefore preserves that production interface; empty/pending-only contexts remain accepted.

### Out-of-Scope Observations

- None. Historical clock evidence, native H1 acquisition, durable writing, full composition and live parity remain the prior task/release prerequisites and are not re-reviewed here.

### Checks and Evidence

- Read the seven-file fix diff and appended fix1 report. Review is limited to prior findings and fix-introduced behavior; no untouched-source re-review or suite rerun.
- Read `.tmp/task5-evidence/fix1-focused-final.txt`:69passed,0skips,111.66seconds; scoped Ruff output says `All checks passed!`. The earlier full2026pass run is correctly identified as pre-fix evidence, not a post-fix full run.
- All source hashes in `.tmp/task5-evidence/fix1-final-current-proof.json` match current files. Revalidated all six saved proofs through the repository's current `validate_native_evidence`, with no terminal launch: smoke1/0, deliberateRED1/1(expected1), contracts93/0, feed72/0, H1 118/0, IFVG253/0; all accepted. These checks bind current compiled inputs, immutable artifacts and compiler/runtime snapshots, including compiler0errors/0warnings.
- Inspected actual current native summary observations: every one of five H1 variants reports Restore rejection, unchanged state, Step rejection and exact one-parent continuation; every one of eight daily variants reports rejection, unchanged state and original99/101levels/IDs/clocks; crossing-boundary output reports restored=true,continued=true,open21:57,day_end22:00,close22:02.

### Verdict

**Fix round:** All findings addressed, no new Critical/Important breakage.

**Spec compliance:** Approved within Task5 scope.

**Task quality:** Approved.
