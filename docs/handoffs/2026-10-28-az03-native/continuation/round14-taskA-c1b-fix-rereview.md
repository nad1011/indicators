# ROUND14 Task A / C1b — FIX RE-REVIEW (F1 + F3 only)

Date: 2026-10-30. Reviewer: independent re-reviewer for the C1b fix ONLY
(single worker, no subagents). Scope: the fix report
`round14-taskA-c1b-fix-report.md` against the original FAIL review
`round14-taskA-c1b-review.md` (F1 Critical, F3 Minor) and the code in
the tree. Repo `nad1011/indicators`, branch `feature/az03-native-mql5`,
base `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`, local tree
`~/workspace/az03/1fee133/`. REVIEW ONLY: no source, test, or registry
file was modified, and nothing was pushed. Pytest caches created by
this review's own runs were removed afterwards. Live stays disabled.
All 60 native cases remain NOT RUN — none is called passed here.

## Verdicts

- **F1: FIX ACCEPTED.**
- **F3: FIX ACCEPTED.**

## 1. F1 — registration defect fixed (verified by reading)

- `mt5/Tests/AZ03/ClockProvisioningCases.mqh:146` now reads
  `string AZClockProvisioningCases()`, not `void`.
- First statement is `int before=az_failures; AZError error;` —
  `before` is captured before the first `AZAssert`, exactly as in the
  siblings.
- Last statement (line 395) is a real JSON member, not `""`:
  `return "\"clock_provisioning\":{\"passed\":"+(az_failures==before ? "true" : "false")+"}";`
- `mt5/Experts/AZ03Harness.mq5:221` is unchanged:
  `extra_cases=","+AZClockProvisioningCases();`, and the summary at
  `:232-235` interpolates `extra_cases` after
  `actual_native_version`. The result is therefore
  `,"clock_provisioning":{"passed":true}` (or `false`) — a valid
  member, no trailing-comma invalid JSON, and no leading comma from
  the fragment itself (the harness supplies it).
- Sibling comparison (both read directly, same shape):
  `AZObserveCases` (`ObserveCases.mqh:42,44,135`) returns
  `"observe_writer":{...,"passed":...}`; `AZBrokerSessionsCases`
  (`BrokerSessionsCases.mqh:23,25,85`) returns
  `"broker_sessions_writer":{...,"passed":...}`. The clock fragment
  slots into `extra_cases` identically, differing only in key name
  and in omitting the siblings' `synthetic_fixture`/`retained`
  fields, which are not required by the harness format.
- No case body or assertion changed on this point: `AZAssert(`
  occurrences in the file are still **60**, and the distinct
  `c1b_*` case names are still 60, including the two F3 cases below
  under their original names. Brace/paren balance is 13/13 and
  282/282 (fix-report deltas — the return object literal and the
  digest-call parens — confirmed balanced).
- Limit: this is static-reading verification only. No MetaEditor
  compile was possible on this Linux machine, so the type fix is
  accepted as a code fix, not as a compiled result.

## 2. F3 — digest pins verified by independent recomputation

Recomputed from the Python mirror encoders in this tree (fixtures
`_c1b_request` / `_c1b_candidate_frame` / `_c1b_map` / `_c1b_policy`
from `tests/test_az03_native_service_contracts.py`, encoders
`encode_candidate_result` / `encode_policy_authority` from
`src/az03_native/service_contracts.py`), not copied from the fix
report:

| Payload | Bytes | SHA256 recomputed | Native pin |
| --- | --- | --- | --- |
| Candidate result | 1321 | `65376130bac4d01683a8d297a7a622dfd5452c00ad6137759d7a66c93d4f030b` | MATCH |
| Policy authority | 186 | `b4feaef57e462665fd2998e0a9dbbe89ab1b18ae2e40882d643dad155ce2409a` | MATCH |

- `c1b_candidate_result_python_bytes_exact` (line 242) now requires
  `AZBinaryDigest(result_reencoded,result_digest)` and
  `result_digest` equal to the recomputed digest above, in addition
  to the unchanged length check. `AZBinaryDigest` is the existing
  helper at `BinaryIO.mqh:106`, already used for the other pins.
- `c1b_policy_authority_python_bytes_exact` (line 285) is
  strengthened identically, with the recomputed authority digest,
  in addition to the unchanged length check.
- Request/descriptor pins untouched: `c1b_candidate_request_python_bytes_exact`
  remains length-only but its digest is still pinned in the adjacent
  `c1b_candidate_request_python_digest` case (`fbd67e…`, recomputed
  request digest `fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93`,
  787 bytes, matches); `c1b_transition_descriptor_python_bytes_exact`
  remains length-only with its digest still pinned in the adjacent
  lineage case (`d9d0fd…`). No request/descriptor case text was
  altered to accommodate the new pins.

## 3. Scope discipline

- `mt5/Tests/AZ03/suites.json`: `clock_provisioning` case_count **60**,
  expected_failures 0; recomputed total across all suites is still
  **3473**.
- F2 deliberately left open: Python `_enc_optional_text`
  (`service_contracts.py:489-491`) still omits the `Text` field when
  absent, while native `AZStateCodeAZOptionalText`
  (`StateCodec.mqh:15-20`) still always encodes it. No silent fix,
  and C1b fixtures still use present optionals only. F2 remains an
  open design decision before Task 4/5 (see §5).
- Untouched-by-fix evidence: this tree carries no `.git` metadata,
  so a diff against base `1fee133` was impossible (same limit as the
  original review). What was checked instead: `ClockProvisioningCases.mqh`
  is the only relevant file with a post-C1b mtime (16:27, vs 16:17–
  16:20 for `ClockProvisioning.mqh`, the harness, `suites.json`, and
  the Python test files); the harness block, `suites.json` counts,
  codec files, and clock-policy-v1 bytes read as described in the
  original review; and a grep over `tests/`, `src/`, and `mt5/` finds
  none of the 8 Task 4 ceremony test names — they remain absent as
  behavior, not stubbed. A pushing agent must still run its own git
  diff before any push.

## 4. Focused Python tests (run by this reviewer)

Command, from the tree root:
`PYTHONPATH=src python3 -m pytest -q -k c1b tests/test_az03_native_service_contracts.py tests/test_az03_native_control_pack.py`

- Result: **7 passed, 84 deselected.** Identical to the fix report
  and to the original C1b GREEN count; expected, since no Python
  file was changed by this fix. No full-pytest run was attempted
  (environmentally blocked on this partial tree, per the Task 1
  baseline).

## 5. Task B proceed-or-wait statement

**Task B may now proceed on the fixed C1b code** — the F1 compile
blocker and the F3 test-strength gap that caused the FAIL are both
closed in code. That is a proceed-to-work statement, not an
acceptance statement. Two gates remain before Task B (or the suite)
can be treated as accepted:

1. Windows must still recompile the harness with
   `AZ03_CLOCK_PROVISIONING_SUITE` defined and run the
   `clock_provisioning` suite, confirming runtime count exactly 60
   with 0 failures, including the two new digest pins. Until then
   all 60 cases stay NOT RUN.
2. F2 remains an open design decision before Task 4/5. Task B may
   proceed on present-optional paths, but it cannot be accepted as
   complete for general maps (absent optionals) until that decision
   is made, and Task 4/5 must not assume absent-optional sidecars
   round-trip across languages.
