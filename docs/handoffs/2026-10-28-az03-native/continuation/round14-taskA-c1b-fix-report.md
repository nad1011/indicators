# ROUND14 Task A / C1b — FIX report (F1 Critical + F3 Minor)

Date: 2026-10-30. Worker: C1b fix worker (single worker, no subagents).
Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`,
base commit `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`.
Local tree: `~/workspace/az03/1fee133/`. Status: **FIX ONLY, NOT RUN
natively, NOT release certification.** Live stays disabled. Nothing was
pushed, merged, force-pushed, or PR'd. No Live, MT5, Telegram, production
attach, migration commit, or private-state handling occurred. No private
values appear in this report or in any changed file.

This report answers the FAIL independent review
(`round14-taskA-c1b-review.md`): exactly ONE Critical defect (F1) plus
one Minor test-strength item (F3, same file, done because it proved
safe). The codecs themselves verified cleanly in that review and were
NOT changed. All 60 native cases remain NOT RUN until Windows — this
fix is static-reading verification only, and the Windows lane must still
recompile and run the suite.

## 1. Files changed

Exactly ONE file was changed in this fix:

- `mt5/Tests/AZ03/ClockProvisioningCases.mqh` — F1 signature/fragment
  fix + F3 digest pins (details below).

NOT touched: `mt5/Include/AZ03/ClockProvisioning.mqh` (all C1b codecs),
`clock-policy-v1` bytes, legacy codecs, `StateCodec`,
`mt5/Tests/AZ03/suites.json`, `mt5/Experts/AZ03Harness.mq5`, the 8 Task 4
ceremony tests (still pending, not stubbed), `_enc_optional_text` /
`AZStateCodeAZOptionalText` (F2, see §4), and every other file in the
tree. No Python file was changed by this fix. Pytest/Ruff caches created
during verification were removed afterwards.

## 2. F1 fix (Critical, registration defect) — DONE

### Defect (as reviewed)

`mt5/Tests/AZ03/ClockProvisioningCases.mqh:146` declared
`void AZClockProvisioningCases()`, but
`mt5/Experts/AZ03Harness.mq5:221` uses it in a string expression:
`extra_cases=","+AZClockProvisioningCases();`. A void function cannot be
an expression operand in MQL5, so MetaEditor compilation failed exactly
when `AZ03_CLOCK_PROVISIONING_SUITE` is defined (i.e. exactly when the
Windows runner invokes this suite). The harness is otherwise untouched:
it is the only caller of this function in the tree (verified by grep
over `*.mqh`, `*.mq5`, `*.ps1`).

### Exact change

File: `mt5/Tests/AZ03/ClockProvisioningCases.mqh`.

- Old signature (line 146): `void AZClockProvisioningCases()`
- New signature (line 146): `string AZClockProvisioningCases()`
- Function head: `int before=az_failures; AZError error;` — the
  `before` snapshot is the first statement, exactly as in the sibling
  suites below (`az_failures` is the global in `Assert.mqh:4`).
- New return, last statement of the function (line 395):
  `return "\"clock_provisioning\":{\"passed\":"+(az_failures==before ? "true" : "false")+"}";`

This is NOT a bare signature change returning `""`: the fragment is a
real JSON member, so `extra_cases` becomes
`,"clock_provisioning":{"passed":true}` (or `false`), which slots into
the harness summary at `AZ03Harness.mq5:232-235`
(`"cases":{"actual_native_version":%d%s}`) as a valid member after
`actual_native_version`, with no trailing-comma invalid JSON. The 60
case bodies, their assertions, and their names are unchanged; the
`before` snapshot and the `passed` computation use `az_failures`
accounting identical to the siblings.

### Sibling suites used as the pattern (all verified by reading)

- `AZObserveCases` (`mt5/Tests/AZ03/ObserveCases.mqh:42,135`):
  `string`, `int before=az_failures;` first, returns
  `"observe_writer":{...,"passed":(az_failures==before ? "true" : "false")}`.
- `AZBrokerSessionsCases` (`BrokerSessionsCases.mqh:23,85`): same shape,
  returns `"broker_sessions_writer":{...,"passed":...}`.
- `AZBrokerSessionsDriverCases` (`BrokerSessionsDriverCases.mqh:44,323`):
  same shape, returns `"broker_sessions_driver":{...,"passed":...}`.
- `AZContractCases` (`ContractCases.mqh:9,148`): same shape, returns a
  `"clock_contract":{...}` fragment.
- Every other harness suite block (`AZ03Harness.mq5:183-221`) calls a
  string-returning function into `extra_cases` the same way; the clock
  provisioning block now matches them all.

### Static type-check confirmation (as far as static reading allows)

- Return type is now `string`, so `"," + AZClockProvisioningCases()`
  is a string concatenation, type-correct by MQL5 rules.
- Fragment format matches the sibling fragments character-for-character
  in structure (quoted key, object, `"passed":true/false` boolean, no
  trailing comma, no leading comma — the harness supplies the comma).
- `az_failures` accounting is identical to siblings: `before` is
  captured before the first `AZAssert` in the function, and `passed`
  compares `az_failures==before` after the last case.
- No native compile or run is claimed: MetaEditor verification on
  Windows is still required before Task B accepts this suite.

## 3. F3 fix (Minor, same file) — STRENGTHENED with pinned digests

The review noted the native `python_bytes_exact` cases checked length
only for the candidate result and policy authority payloads (request
and descriptor were already digest-pinned). Both cases are now
byte/digest-pinned; no codec byte was changed to accommodate this.

### Digests computed from the Python mirror encoders

Run from the tree root with `PYTHONPATH=src`, using the C1b test
fixtures (`_c1b_request`, `_c1b_candidate_frame`, `_c1b_map`,
`_c1b_policy`) and the mirror encoders (`encode_candidate_result`,
`encode_policy_authority`):

| Payload | Bytes | SHA256 (pinned) |
| --- | --- | --- |
| Candidate result | 1321 | `65376130bac4d01683a8d297a7a622dfd5452c00ad6137759d7a66c93d4f030b` |
| Policy authority | 186 | `b4feaef57e462665fd2998e0a9dbbe89ab1b18ae2e40882d643dad155ce2409a` |

### Cross-check before pinning (why these pins are safe to assert natively)

Before editing, the mirror payloads were compared byte-for-byte
against the Python hex already embedded in the native cases (extracted
by parsing the adjacent-literal `AZOperatingHexToBytes` blocks for
`python_result` and `python_authority`): both matched exactly
(`mirror==native: True`, same lengths 1321/186, same SHA256s). The pins
therefore assert the same independent bytes the native cases already
decode; they are not self-encoding oracles, and no codec change was
needed or made.

### Exact native change (same case names, same case count)

- `c1b_candidate_result_python_bytes_exact`: now also requires
  `AZBinaryDigest(result_reencoded,result_digest)` and
  `result_digest=="65376130bac4d01683a8d297a7a622dfd5452c00ad6137759d7a66c93d4f030b"`
  (in addition to the unchanged length check). `AZBinaryDigest` is the
  existing helper already used for the request/descriptor pins
  (`BinaryIO.mqh:106`, already in scope via `ClockProvisioning.mqh`,
  which calls it).
- `c1b_policy_authority_python_bytes_exact`: now also requires
  `AZBinaryDigest(authority_reencoded,authority_digest)` and
  `authority_digest=="b4feaef57e462665fd2998e0a9dbbe89ab1b18ae2e40882d643dad155ce2409a"`
  (in addition to the unchanged length check).
- The request and descriptor `python_bytes_exact` cases were already
  digest-pinned (`fbd67e…`, `d9d0fd…`) and were left unchanged.

## 4. F2 — still OPEN (Important, pre-existing, NOT fixed here)

The absent-optional encoding divergence between Python
`_enc_optional_text` (omits the `Text` field when absent) and native
`AZStateCodeAZOptionalText` (always encodes it) is real, pre-existing,
and NOT changed by this fix, per the task instruction: either fix
changes frozen bytes and needs a design decision before Task 4/5, which
this fix worker does not make. It remains an open design decision for
Task 4/5. C1b fixtures continue to use present optionals only, so the
vectors in §3 remain exactly comparable.

## 5. Verification

### Focused Python tests (this machine only)

Command, from the tree root:
`PYTHONPATH=src python3 -m pytest -q -k c1b tests/test_az03_native_service_contracts.py tests/test_az03_native_control_pack.py`

- Result: **7 passed, 84 deselected.** Identical to the C1b GREEN count
  (7 passed, 84 deselected); no Python file was changed, so no count
  change was expected. A full-pytest pass was NOT attempted (Task 1
  baseline: environmentally blocked on this partial tree).

### Recounts

- `AZAssert(` occurrences in `ClockProvisioningCases.mqh`: **60**
  (unchanged — the F1 return and F3 digest calls sit inside existing
  `AZAssert` expressions and add no new assertions).
- `suites.json`: `clock_provisioning` case_count **60**,
  expected_failures 0; **total unchanged at 3473** (sum of all suite
  counts recomputed from the file).
- Brace/paren balance in the changed file: **13/13 braces, 282/282
  parens** (was 12/12, 279/279 before this fix; the deltas are the
  return-statement object literal and the added digest-call parens,
  all balanced).

### Scoped Ruff

This fix changed no Python file, so there is no changed Python file for
Ruff to check (the one changed file is MQL, not lintable by Ruff).
For sanity, Ruff was run on the two C1b Python test files (unchanged by
this fix) with default rules and no project config in this tree:

- Command: `python3 -m ruff check tests/test_az03_native_service_contracts.py tests/test_az03_native_control_pack.py`
- Raw result: **5 errors**, all pre-existing and already listed in the
  C1b report §5 as outside C1b code: PLW1510 at
  `test_az03_native_control_pack.py:223` and
  `test_az03_native_service_contracts.py:189`/`226`; RUF059 at
  `test_az03_native_service_contracts.py:532`/`1263`. No `--fix` was
  applied and no tree-wide lint was chased. This is NOT a claim of a
  Windows scoped-Ruff pass under the project's own config.

### What was NOT verified (still Windows-pending)

- No MetaEditor compile or native run was possible on this Linux
  machine (no MT5/MetaEditor/PowerShell/Wine). The F1 type fix is
  verified by static reading only, as described in §2.
- The new digest pins in §3 will be exercised only by the Windows
  native run; they are expected to pass because the native re-encode
  already length-matches and decodes the same Python bytes, but that
  expectation is not a native result.

## 6. Confirmation of non-changes

- No codec or frozen byte was touched: `ClockProvisioning.mqh`,
  `clock-policy-v1` bytes, legacy codecs, `StateCodec` are byte-untouched
  by this fix (only `ClockProvisioningCases.mqh` was edited).
- No ceremony test was touched, stubbed, weakened, or marked pending
  differently: all 8 Task 4 ceremony tests remain pending as recorded in
  the C1b report §7.
- No suite count changed: total stays 3473, `clock_provisioning` stays 60.
- Nothing was pushed. No Live, MT5, Telegram, production attach,
  migration commit, or private-state handling occurred.
- F2 remains an open design decision for Task 4/5 (see §4).

## 7. Remaining for the Windows lane / Task B

- Recompile the harness with `AZ03_CLOCK_PROVISIONING_SUITE` defined
  (MetaEditor) — this is the first compile that can actually exercise
  the F1 fix; without the define the defect was silent.
- Run the `clock_provisioning` suite and confirm runtime count exactly
  60 with 0 failures, including the two new digest pins.
- Task B must still wait for that recompile/run, per the FAIL review §5.
