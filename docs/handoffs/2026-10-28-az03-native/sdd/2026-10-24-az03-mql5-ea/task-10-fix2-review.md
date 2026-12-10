# Task 10 fix round 2 review

## Verdict

**Scoped spec compliance: Approved. Code quality: Approved. N1: ADDRESSED.** No new Critical or Important regression found in this fix.

Scope: BASE `3c0837c6ebe16902c416469efa508a6a0a89ad59` to HEAD `71a7323b542149f2a18016c75681b1c28ef2f7d7`. Read the complete 15579-byte `review-task10-fix2.diff` once, the prior N1 finding and appended fix2 report. Only the schema and risk test changed. Original I1/I2/I3/M4 and untouched code were not reopened.

## N1 resolution and strengths

- **Unavailable components have a canonical representation.** Contextual account/per-ticket quote rules at `contracts/az03-native-v1.schema.json:1318` and `:5111`, and the per-ticket spec rule at `:5131`, document projection by the readiness flag. Unavailable native structs project to JSON null; readiness is never inferred from empty IDs/bindings. Native structs and digests are unchanged.
- **Readiness and matching error are enforced together.** Account quote's conditional at `contracts/az03-native-v1.schema.json:1561` and per-ticket conditionals at `:5186` require null when the matching flag is false. The matching quote/spec error must satisfy `broker_component_failure` at `:5933`, requiring nonempty code and message. An entry/valuation error cannot substitute for that component's error.
- **Ready payload validation stays strict.** The true/else branches retain the existing full quote/symbol_spec references, so ready plus null, empty identifiers/bindings and malformed payloads remain invalid. False plus a populated stale payload is also rejected. Global standalone definitions are unchanged.
- **Contract tests cover the actual failure categories.** `tests/test_az03_native_risk.py:157` covers producer modes7/5/6: failed account quote, unrelated manual quote and target management spec. `:167` checks ready-null, empty/wrong matching error and junk/stale payload rejection. `:190` preserves an independently ready owned target when a manual quote is unavailable. `:202` checks strict ready and standalone forms. Existing all-or-none bundle and wholly legacy tests remain at `:222`.

## Findings

- Critical: None.
- Important: None.
- Minor: None in this scoped fix.

## Evidence checked

- Actual `.tmp/task10-fix2-red.txt` ends **6 failed, 18 passed, 38 deselected in 0.21s**. Its named failures include all three new valid null forms, stale manual quote/spec payload rejection and preserved owned-ticket evidence.
- Actual `.tmp/task10-fix2-green.txt` ends **24 passed, 38 deselected in 0.11s**. Actual `.tmp/task10-fix2-scoped-final.txt` ends **116 passed, 5 skipped in 2.89s**, with no reported failure or warning. Ruff/diff checks are reported clean by the implementer; they were not rerun.
- `.tmp/task10-fix2-final-proof.json` records accepted retained native proof, nonce `a25fd97939b246d8abf4e539f15f06c9`, **110/0**, compiler **0/0**, 49 sources. All 49 recorded native source hashes match current bytes. Actual summary/journal/compiler-log/compiled-harness/runtime/compiler artifact hashes match retained provenance. The actual summary reports 110/0 and compiler tail is `Result: 0 errors, 0 warnings`.
- Native source did not change in this two-file fix, so the existing current-source native proof remains applicable. No new native invocation or broad/full regression is claimed. The older 2048/16 full run remains pre-fix evidence.
- No additional probe was needed: the diff and retained targeted results answer the scoped questions. No suite, native account API, MT5 invocation, subagent, Git command or source/index/HEAD mutation was performed. Only this requested report was written.

## Limits

The readiness-based native-to-wire projection is now an explicit schema contract. A serializer is not required by Task 10 and was not added. Future integration must follow that contract and use target-specific stop-improvement guards. Production broker API/runtime/trade evidence and earlier integration/release prerequisites remain outside this scoped approval.
