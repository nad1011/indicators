# ROUND27 Item 1 report — missing generation argument at ControllerCases.mqh:1052

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`
- Local tree: `~/workspace/az03/3f5c321b/` (base remote head `3f5c321b`, parent `cb11d424`)
- Scope: fix-only. No push. No production file changed. No subagents.
- Status after this item: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` (unchanged).
- **Linux cannot prove compilation.** This machine has no MT5, MetaEditor,
  PowerShell, or Wine, so no native code ran here and no Linux or Python
  result below is compile proof. Windows recompile at 0 errors / 0 warnings
  remains the gate.

## 1. Defect (re-verified in-tree, not copied from the brief)

Windows on the ROUND25 closure `cb11d424` (MetaEditor 6230) reported:
EA 0/0, network service 0/0, common harness **1 error / 0 warnings** —
native suites and proof revalidation NOT RUN because compilation blocked.
Full Windows Python 3014 passed / 22 skipped / 0 failed in 154.87 s applies
to `cb11d424` only and does not satisfy the compile/native gates.

Compiler diagnostic:

```text
ControllerCases.mqh(1052,23) : error 199: wrong parameters count, 5 passed, but 6 requires
```

Declaration, `mt5/Include/AZ03/ClockProvisioning.mqh:510` (verified):

```cpp
bool AZReadCommittedOperatingCheckpoint(const string home,AZOperatingClockCheckpoint &checkpoint,long &sequence,long &generation,string &digest,AZError &error)
```

Signature order: home, checkpoint, sequence, generation, digest, error —
six arguments.

Faulty call, `mt5/Tests/AZ03/ControllerCases.mqh:1052` (verified, before fix):

```cpp
bool r25_tip_read2=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_tip_after,r25_seq_after,r25_dig_after,error);
```

It passes five arguments: the `generation` output is missing. The missing
output is `r25_gen_after`, declared immediately above on line 1051:

```cpp
AZOperatingClockCheckpoint r25_tip_after; long r25_seq_after=0,r25_gen_after=0; string r25_dig_after="";
```

and compared by the following assertion on line 1053:

```cpp
AZAssert(r25_tip_read2 && r25_seq_after==r25_seq_before && r25_gen_after==r25_gen_before && r25_dig_after==r25_dig_before && r25_seq_after==tip2_seq && r25_dig_after==tip2_digest,"round25_item2_stale_refusal_leaves_authorization_record_digest_identical");
```

Without the fix, `r25_gen_after` would stay 0 and that assertion could not
pass on a real tip; with the fix it receives the committed tip generation,
as the before-read already does. The variable was already declared in scope
— no variable had to be invented.

## 2. Full call-site sweep across all of `mt5/`

Method: `grep -rn AZReadCommittedOperatingCheckpoint mt5/` plus a
balanced-parenthesis parse of every `*.mqh` under `mt5/` (so a call split
across lines could not hide). Both methods agree.

Total occurrences: 9 — 1 declaration + 8 calls. Short calls before fix: 1.
Fixed: 1. Sites left unfixed: 0. No short call lacked a declared generation
variable in scope, so no sub-case had to be stopped and reported instead.

| File:line | Kind | Arguments before | Count before | Arguments after | Count after |
| --- | --- | --- | --- | --- | --- |
| `mt5/Include/AZ03/ClockProvisioning.mqh:510` | Declaration | home, checkpoint, sequence, generation, digest, error | 6 | unchanged | 6 |
| `mt5/Include/AZ03/ClockProvisioning.mqh:564` | Call (production include) | home, checkpoint, sequence, generation, digest, error | 6 | unchanged | 6 |
| `mt5/Include/AZ03/ClockProvisioning.mqh:623` | Call (production include) | home, checkpoint, sequence, generation, record_digest, error | 6 | unchanged | 6 |
| `mt5/Tests/AZ03/ControllerCases.mqh:886` | Call | controller.Directory(), tip1, tip1_seq, tip1_gen, tip1_digest, error | 6 | unchanged | 6 |
| `mt5/Tests/AZ03/ControllerCases.mqh:982` | Call | controller.Directory(), tip2, tip2_seq, tip2_gen, tip2_digest, error | 6 | unchanged | 6 |
| `mt5/Tests/AZ03/ControllerCases.mqh:1045` | Call (ROUND25 Item 2 stale before-read) | controller.Directory(), r25_tip_before, r25_seq_before, r25_gen_before, r25_dig_before, error | 6 | unchanged | 6 |
| `mt5/Tests/AZ03/ControllerCases.mqh:1052` | Call (ROUND25 Item 2 stale after-read) | controller.Directory(), r25_tip_after, r25_seq_after, r25_dig_after, error | **5 — SHORT** | controller.Directory(), r25_tip_after, r25_seq_after, **r25_gen_after**, r25_dig_after, error | **6 — FIXED** |
| `mt5/Tests/AZ03/ControllerCases.mqh:1068` | Call (ROUND25 Item 2 pending before-read) | controller.Directory(), r25_ptip_before, r25_pseq_before, r25_pgen_before, r25_pdig_before, error | 6 | unchanged | 6 |
| `mt5/Tests/AZ03/ControllerCases.mqh:1075` | Call (ROUND25 Item 2 pending after-read) | controller.Directory(), r25_ptip_after, r25_pseq_after, r25_pgen_after, r25_pdig_after, error | 6 | unchanged | 6 |

Non-call mention excluded from the table (not a call site):
`mt5/Tests/AZ03/ControllerCases.mqh:1037` is a comment line mentioning the
function name in prose ("digest AZReadCommittedOperatingCheckpoint returns").
No other file under `mt5/` (tests, include, services) contains the name.

Summary: **8 calls total, 1 short before fix, 1 fixed, 0 remaining short,
0 sites left out.**

## 3. Exact fix

One file changed, one line changed, insertion only:

File: `mt5/Tests/AZ03/ControllerCases.mqh`, line 1052.

Before:

```cpp
bool r25_tip_read2=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_tip_after,r25_seq_after,r25_dig_after,error);
```

After:

```cpp
bool r25_tip_read2=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_tip_after,r25_seq_after,r25_gen_after,r25_dig_after,error);
```

The inserted argument is `r25_gen_after`, in signature position 4
(between `r25_seq_after` and `r25_dig_after`). No other argument, variable,
order, or text on that line was touched. CRLF line endings preserved
(1211 CRLF lines before and after; line count 1211 before and after).

Hard constraints honoured:

- The six ROUND25 Item 2 recovery assertions are byte-identical (see §4).
- No new asserts added; no assert removed or reworded.
- Registry prediction unchanged: controller 344 / total 3726.
  `mt5/Tests/AZ03/suites.json` was NOT edited; recomputed sum of its
  `case_count` values is 3726 with `controller.case_count` 344.
- No overload and no default argument was added to hide the error.
- No production guard and no production file was changed. The two
  production-include calls (ClockProvisioning.mqh:564, :623) were already
  six-argument and are untouched.
- No other call's semantics changed: every other call is byte-identical.

## 4. Verification

### Pre-fix capture and post-fix diff

- Pre-fix SHA-256 of `mt5/Tests/AZ03/ControllerCases.mqh`:
  `3e12c45cbe375440c6bf1906f6a756a75b0c11364288bb464fb05cb4b6c10719`
  (pre-fix copy held at `/tmp/ControllerCases.pre-item1.mqh` during the work).
- Post-fix SHA-256:
  `17f89630154c666af9e32ee00e5e39ed6383127238ca2df8c88589678cadfc67`
- Diff pre vs post: exactly **1 differing line** (line 1052, the insertion
  above). No other line differs.

### Six Item 2 assertions verbatim

Each assertion name occurs exactly once before and once after, with the
full line byte-identical:

- `round25_item2_exported_policy_decodes_to_committed_policy` (line 996)
- `round25_item2_exported_authority_links_match_committed_tip` (line 1008)
- `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical` (line 1050)
- `round25_item2_stale_refusal_leaves_authorization_record_digest_identical` (line 1053)
- `round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical` (line 1073)
- `round25_item2_pending_refusal_leaves_authorization_record_digest_identical` (line 1076)

### Post-fix sweep

Re-running the grep + balanced-parenthesis sweep after the fix shows all
8 calls at 6 arguments and the declaration at 6 parameters (table in §2,
"after" column). No 5-argument call remains anywhere under `mt5/`.

### Targeted Python tests (controller / sectionC-related)

Command: `PYTHONPATH=src:tests python3 -m pytest -q` on the four files
below. These are Python mirrors/guards for the touched native area only;
they do not execute MQL5 and do not prove compilation.

| File | Result |
| --- | --- |
| `tests/test_az03_native_controller.py` | 7 passed, 1 skipped |
| `tests/test_az03_native_sectionC.py` | 32 passed |
| `tests/test_az03_native_controller_recovery_p2p4.py` | 3 passed |
| `tests/test_az03_native_clock_adoption.py` | 41 passed |
| **Combined** | **83 passed, 1 skipped, 0 failed** (0.68 s) |

The single skip is `tests/test_az03_native_controller.py:386`, reason
"guarded native fixture lane" — a pre-existing guard skip, not a failure
and not an environmental pass claim. No test in this targeted run failed,
and no failure was classified environmental (no missing-PowerShell or
frozen-reference-manifest failure occurred in this run).

### Ruff

No Python file was touched by this item, so there is no scoped Ruff run
to report. (Ruff 0.17.3 is present in the environment; nothing was run
against an unchanged file to manufacture a result.)

### Not verified here (explicitly out of Linux reach)

- MetaEditor compilation of EA, network service, and common harness.
- Any native suite count, including controller 344 and clock_integration 97.
- The ROUND25 Item 2 assertions executing against a real committed tip.
  The fix makes the stale after-read actually populate `r25_gen_after`;
  only a Windows native run can observe it passing.

## 5. Files changed

1. `mt5/Tests/AZ03/ControllerCases.mqh` — 1 line (1052), insertion of
   `r25_gen_after` only.
2. `docs/handoffs/2026-10-28-az03-native/continuation/round27-item1-report.md`
   — this report.

No other file was changed. No push was made. Older trees were not touched.

## 6. What Windows still owes (in order)

1. **Recompile FIRST: EA, network service, and common harness — require
   0 errors / 0 warnings on all three.** If any other compilation defect
   appears, stop there and return its diagnostic; do not proceed to suites.
2. Run `clock_integration` (97 cases) with the unchanged guarded runner:
   require real Confirm `ok=true`, both policy/authority exports, and the
   two `AZ03 item6 timing` lines. Judge the lease/diff from the printed
   values, not from an assumed anchor.
3. Run controller (344 cases): require no regression in both management
   orders / recovery neighbours, and all six Item 2 assertions by name
   (listed in §4), including
   `round25_item2_stale_refusal_leaves_authorization_record_digest_identical`
   — the assertion directly downstream of the fixed call.
4. On the resulting source closure, run the full serial native matrix,
   compare summaries with registry 3726, revalidate current-source proofs,
   and run full Windows Python. The `cb11d424` Python result
   (3014 / 22 / 0) does not transfer to this closure.
5. Preserve failures and return diagnostics. The callback-latency §6
   decision from ROUND25/ROUND27 (measurement before any 30,000 ms
   fixture-only bound ratification) is unchanged by this item and is not
   settled here.

Live, real Telegram send, migration commit, EA attach, operator
Import/Commit, and C1–C8 remain pending and are not authorized by this item.

## Task D addendum (2026-11-02, Task D only — not an edit to §§1–6 above)

Correction to §5's sentence "No other file was changed": the full-tree
check also shows 4 regenerated `__pycache__/*.pyc` files (bytecode
produced by the implementer's own Python run; no `.py` file changed)
plus the 2 overlaid Step-0 Windows docs
(`CONTINUE-HERE-ROUND27.md`, `round26-windows-results.json`), and a
`.pytest_cache` nodeids file from the same Python run. These are cache
noise / Step-0 overlays, not round changes, and they do not affect the
fix, the counts, or any disposition. The implementer's §§1–6 text above
is otherwise unchanged.
