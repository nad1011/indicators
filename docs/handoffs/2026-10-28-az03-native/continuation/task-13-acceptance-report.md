# Task 13 acceptance report — exact-source audit (continuation, 2026-10-28)

Working tree only: `/home/hatch/workspace/az03/d769dc3/` (repo
`nad1011/indicators`, branch `feature/az03-native-mql5`, base commit
`d769dc331f2e90d63d9028a2d8dcdec4e329816e`). The old tree
`~/workspace/az03/HEAD/` was not touched. Nothing was pushed, no PR
was created, no merge was done, no Live/AlgoTrading/order/Telegram
action was taken, no MT5 was installed, attached or stopped, and no
synthetic data was presented as Observe evidence. No source or test
file was changed by this stage: no genuine bug was found in the
Task 13 Python scope, so there is no fix and no regression test to
report. Fixed parameters were not changed (NAS100 AZ03, TP 2.25R,
structural SL buffer max(tick, 0.25 original ATR), price risk
near/not over planned 100 USD at entry quote with fees/swap/
slippage separate, no numeric position cap, regional
one-fill/new-structure locks, BE only after a separate earlier
close >1R then sweep/rejection 6 contiguous candles body >=0.25
original ATR, manual orders explicit consent and SLTP only
preserving TP/volume).

## 1. Task 13 criteria (Core plan, `docs/superpowers/plans/2026-10-24-az03-mql5-ea.md`)

Task 13 is "EA event loop, MT5 controls and telemetry publication":
`CAZController::Init/Tick/Timer/TradeChanged/Shutdown` owns
strategy, feed, executor and management; callbacks perform bounded
work and journal state; `CAZTelemetry::Publish/Append`; native panel
supports Observe/Live/pause entries and manual consent/release;
default Observe; no network calls in the EA. Its acceptance checks,
as audited here, are:

1. **Controller integration** — startup skips history
   (`startup_backfill.send_count == 0`), newly closed setups
   processed once, empty rates recover, competing owner fails,
   missing daily baseline blocks only entry
   (`entry_allowed is False`, `eligible_be_allowed is True`),
   network/service delay cannot block Tick, service absent means
   zero EA HTTP calls (`ea_http_calls == 0`), snapshot IDs stay
   strings, partial writes/checksum failures detectable.
2. **Execution acceptance** — native `execution` suite, 197
   assertions, 0 expected failures (see `suites.json`).
3. **Management acceptance** — native `management` suite, 403
   assertions, 0 expected failures; no BE on 1R alone, no
   same-bar earned/rejection, no gap, no old rejection after
   downtime, correct SELL ask accounting, exact tick rounding,
   two-position independence, manual BE SLTP-only.
4. **Contract/vector parity** — Python contracts/compare tests
   against the native wire/schema, including the full committed
   checkpoint shape.
5. **Journal/state codec consistency** — journal commit marker,
   readers never trust a half snapshot; `snapshot.json`,
   `events.jsonl`, durable numbered `outbox/` records in
   `FILE_COMMON/AZ03-Native/<binding-hash>/` with schema1,
   sequence, EA/build/ref hashes, complete binding,
   per-component state and last-good times.
6. **Guard behaviour** — guard-rejected runs are NOT successes and
   are never counted as acceptance. The rejected runs on record
   are `f1b0016` (144/14), `7056e77` (150/4, genuine I3 RED) and
   `669ebe7` (158/6, gate starvation). The accepted controller run
   `8dbb335ddfac434fb60fc71c31a6ab50` (165/0) is a saved result
   from the previous machine, not a rerun here.

## 2. Exact-source audit: SHA256 of the current files

Hashes computed on the current working tree (2026-10-28, this stage):

| File | SHA256 |
|---|---|
| `mt5/Include/AZ03/Controller.mqh` | `2fbfb9c816c0b0720669eaa0aca97873ceff3c881cdfedbdfc69447addf80978` |
| `mt5/Include/AZ03/Execution.mqh` | `c9e084ddb5f8dd9a2d3545c01f6299981a58c544832e678a7a222b9ef0bb1238` |
| `mt5/Include/AZ03/Management.mqh` | `c423fb2343c6f7390b17628bca304d45b12d959008d9fed7a54784cf545772d6` |
| `mt5/Include/AZ03/Types.mqh` | `b7de4ddca715937974885d6b405e45036e0e065bb589c8e7cfa7067ec41b10ad` |
| `mt5/Include/AZ03/StateCodec.mqh` | `b7332b281c44e21ea1499e0cf48012a6879efa586dee5466afd5e7f08646f6ee` |
| `mt5/Include/AZ03/Journal.mqh` | `c3cfe70bb2696ee67e8d8efc25f18894d39dcc29f06060c0012d23c88182184a` |
| `mt5/Include/AZ03/ManualBE.mqh` | `67159a7d5b9b4415a313287f88d8a0297c5fc8c7ee301559b4dd663eb8dc0253` |
| `mt5/Include/AZ03/Telemetry.mqh` | `e8ba439e5f354a19b377ed1482f3c001ba79380b1a6bb1b59398274b72948a04` |
| `mt5/Tests/AZ03/ControllerCases.mqh` | `94639928acfcf1d9eba2f3b33cf9a55eb792073d8e3bbbf7fa0289cd7844b719` |
| `mt5/Tests/AZ03/ExecutionCases.mqh` | `5698c7245731805266177d977b42609710b84489be2c9b01ddca272c49802fb0` |
| `mt5/Tests/AZ03/ManagementCases.mqh` | `8401f11386875c337e395c65d49df0f5620192db94336aa8f22a577cba271b59` |
| `mt5/Tests/AZ03/suites.json` | `38b46970740740b870516f1d67bb58242b0bf39d4b022d36ce0fe836f264a526` |
| `mt5/Experts/AZ03Harness.mq5` | `8281e786fe9cc6dbc3768a5378f0e6b5932377e7d1d891c380cebf69bff74a81` |
| `scripts/test_az03_mql5.ps1` | `0e9b984ea67a49242a94a59fdef15f26d1c0cea8e0d5147da059700a7c05b1c8` |

## 3. What changed since the last accepted proof

The only hash set recorded for an accepted proof is the 61-file
source closure in
`docs/handoffs/2026-10-28-az03-native/verification-summary.json`
(controller nonce `8dbb335ddfac434fb60fc71c31a6ab50`, 165/0,
accepted). Recomputing all 61 hashes against the current tree:
**56 match, 5 differ, 0 missing.** The 5 differing files are:

| File | Old (accepted-proof) hash prefix | Current hash prefix | Nature / coverage |
|---|---|---|---|
| `mt5/Include/AZ03/Execution.mqh` | `322913a9ca1e` | `c9e084ddb5f8` | **S2 producer guards** (fail-closed `execution_request_time` at lines 34, 50, 72; `server_msc = created_server*1000` / `amendment_close*1000`). Covered by a current Python source check: `tests/test_az03_native_service_s2.py` reads the current `Execution.mqh` and asserts the guards, plus the Python execution mirrors. **Native-only gap remains: native `execution` 197 has NOT been rerun on this Execution.mqh** — see §6. |
| `mt5/Include/AZ03/Types.mqh` | `9cc53cc7a088` | `b7de4ddca715` | **Unattributed in the available reports.** Neither the Task 13 fix-1 re-review diff list nor the S2 report lists `Types.mqh` as changed, so this stage cannot itemise the change from those reports alone. No Python test in the Task 13 scope reads `Types.mqh` source directly (only `Execution.mqh` is source-checked, by the S2 test). **Therefore this change is native-only for Task 13 purposes and is pending Windows verification** (compile + controller/execution/management suites on the exact current source). It is flagged, not explained away. |
| `mt5/Tests/AZ03/suites.json` | `43d9099c31bf` | `38b469707407` | Task 13 counts **unchanged**: controller 165, execution 197, management 403, all 0 expected failures. The difference is the added `services` suite (141). This is a registry change, not a Task 13 case change. |
| `mt5/Experts/AZ03Harness.mq5` | `d0b1555d1e21` | `8281e786fe9c` | Harness now includes/dispatches `ServiceCases.mqh` (`AZServiceCases()`); the controller/execution/management dispatches are retained. Registry/harness change, pending native rerun like the rest. |
| `scripts/test_az03_mql5.ps1` | `5e108924c318` | `0e9b984ea67a` | Runner now accepts the `services` suite in its `ValidateSet` and handles it; Task 13 suite handling retained. Runner change, pending native rerun. |

Everything else in the Task 13 core is byte-identical to the
accepted controller proof: `Controller.mqh`, `Management.mqh`,
`StateCodec.mqh`, `Journal.mqh`, `ManualBE.mqh`, `Telemetry.mqh`,
`ControllerCases.mqh`, `ExecutionCases.mqh`, `ManagementCases.mqh`
all match their accepted-proof hashes exactly. That is why the
saved controller 165/0 result still describes the current
controller source and case files — but it does **not** describe
the current `Execution.mqh`, `Types.mqh`, harness, runner or
`suites.json`, and it never covered native execution 197 or
management 403 on the fix source in the first place (see the fix-1
re-review: those two were already NOT RUN at that point).

## 4. Python parity scope — exact commands and counts

Test prefix (all runs, this stage, Linux VM, local venv):

```
cd /home/hatch/workspace/az03/d769dc3 && PYTHONPATH=src:tests:scripts /home/hatch/workspace/az03/.venv/bin/python -m pytest -q <files>
```

No file was changed before or after these runs (there was nothing
to fix), so "before" and "after" counts are identical by
construction; they are reported once, per file, from individual
per-file runs (the combined run totals agree):

| Test file | Result |
|---|---|
| `tests/test_az03_native_controller.py` | 7 passed, 1 skipped |
| `tests/test_az03_native_execution.py` | 6 passed, 1 failed, 1 skipped |
| `tests/test_az03_mt5_execution.py` | 5 passed |
| `tests/test_az03_native_management.py` | 4 passed, 1 skipped |
| `tests/test_az03_native_contracts.py` | 47 passed, 1 skipped |
| `tests/test_az03_native_compare.py` | 18 passed |
| **Task 13 core Python subtotal** | **87 passed, 1 failed, 4 skipped** |
| `tests/test_az03_native_service_contracts.py` | 13 passed, 3 failed |
| `tests/test_az03_native_service_s2.py` | 7 passed |
| **S2 Python scope** (service_contracts + service_s2 + native_execution + mt5_execution) | **31 passed, 4 failed, 1 skipped** — identical to the S2 stage report; no regression |
| `tests/test_az03_native_control_pack.py` | 39 passed |
| `tests/test_az03_native_migration.py` | 3 passed |
| `tests/test_az03_native_migration_strict.py` | 43 passed |
| `tests/test_az03_native_migration_receipt.py` | 8 passed |
| `tests/test_az03_native_legacy_ownership.py` | 6 passed, 1 skipped |
| `tests/test_az03_native_send_exclusion.py` | 8 passed |
| `tests/test_az03_native_installer.py` | 7 skipped |
| **RED 7-file scope** (the 7 files above) | **107 passed, 8 skipped, 0 failed, 0 errors** — identical to the RED-fix review PASS (107/8/0/0); no regression |
| **Combined 15-file run** | 214 passed, 4 failed, 12 skipped |

The 4 failures are environment failures, not genuine bugs, and
were already recorded as such by the S2 stage:

- `test_execution_tester_requires_explicit_capability_before_launch`
  (native_execution) and the 3 provisioner tests in
  `test_az03_native_service_contracts.py` all fail with
  `FileNotFoundError: [Errno 2] No such file or directory:
  'powershell'` — they shell out to `powershell`, which does not
  exist on this Linux VM. No assertion about Task 13 logic fails.
  They must be rerun on Windows; they are not waived here, they
  are reported as outstanding environment failures.
- The skips are the opt-in native gates
  (`AZ03_NATIVE_INTEGRATION != "1"`: controller, management,
  contracts, execution) and the Windows-installer tests. Skips are
  not passes and are not counted as native evidence.

No genuine bug was found in this scope, so no source change, no
weakened assertion and no deleted test resulted from this stage.
The S2 guard behaviour was re-verified by reading the current
`Execution.mqh`: undated request/conflict/manual events fail
closed with `execution_request_time` before any journal commit,
and dated events carry the observed broker time
(`created_server*1000`, `amendment_close*1000`); no clock is
invented. The prior fix-1 observation O1 (reconciliation sequence
increments after durable commit but before post-commit returns)
remains recorded and unaddressed, as before — it is not a new
finding of this stage and was deliberately not changed without a
guarded MT5 lane.

## 5. Criterion-by-criterion verdict (Python evidence only)

| Criterion | Status on current source |
|---|---|
| Controller integration (Python parity) | PASS — controller 7/1 + contracts 47/1 + management 4/1 reproduce the fix-1 offline counts (58 passed, 3 skipped for those three files); plan assertions (startup backfill, baseline gating, service-absent zero HTTP) are covered by the saved native controller cases whose source/case files are byte-identical to the accepted proof. |
| Execution acceptance | **PENDING (native)** — Python mirrors pass except the PowerShell-environment failure; native `execution` 197 on the current (S2-guarded) `Execution.mqh` has never run. |
| Management acceptance | **PENDING (native)** — Python management 4/1 pass; `Management.mqh` and `ManagementCases.mqh` are byte-identical to the accepted-proof hashes, but native `management` 403 on the current full closure (changed `Types.mqh`/harness/runner) has never run. |
| Contract/vector parity | PASS (Python) — contracts 47/1, compare 18/0. |
| Journal/state codec consistency | PASS (Python parity) — controller/contracts/management mirrors pass; `StateCodec.mqh` and `Journal.mqh` are byte-identical to the accepted-proof hashes. Native journal behaviour is part of the pending native suites. |
| Guard behaviour | PASS (as a rule, not as a rerun) — guard-rejected runs `f1b0016`, `7056e77`, `669ebe7` are not counted anywhere in this report; the only accepted run cited is `8dbb335ddfac434fb60fc71c31a6ab50` (165/0), and its scope limits are stated in §3. |

## 6. Honest acceptance verdict

**Python parity PASS on exact current source; native exact-source
acceptance PENDING Windows. Task 13 is NOT accepted unqualified.**

What is proven here: the full Task 13 Python parity scope passes
on the exact current tree (87 passed / 1 environment failure /
4 skipped in the core scope), the RED 7-file scope is unchanged
at 107 passed / 8 skipped / 0 failed / 0 errors, the S2 Python
scope is unchanged at 31 passed / 4 environment failures /
1 skipped, and 56 of the 61 accepted-proof source hashes still
match, with the 5 differences identified and their coverage
stated in §3.

What is NOT proven and blocks unqualified acceptance:

1. Native `controller` 165 on the exact current closure
   (changed `Types.mqh`, harness, runner, `suites.json`) — the
   saved 165/0 proof covers the current controller/management/
   codec/journal/case files but not the changed closure files.
2. Native `execution` 197 on the current S2-guarded
   `Execution.mqh` — never run.
3. Native `management` 403 on the current closure — never run
   on the fix source.
4. The 4 PowerShell-environment Python failures (provisioner +
   execution-tester capability) on Windows.
5. The unattributed `Types.mqh` change (§3): until its diff
   against the accepted-proof source is itemised or the native
   suites pass on it, it is a native-only open item, not a
   Python-verified change.

## 7. Outstanding Windows native evidence (exact)

This VM has no PowerShell, no MT5/MetaEditor, so none of the
following was run here. Each must be run in a guarded MT5 /
private-demo Tester lane (never on a live/evaluation account,
never by stopping an existing terminal, never with AlgoTrading
or Live enabled), on the exact hashes in §2, with the runner
rejecting any guard-rejected run as a failure:

```
scripts/test_az03_mql5.ps1 -Suite controller   -RunRoot <run-root>
scripts/test_az03_mql5.ps1 -Suite execution    -RunRoot <run-root>
scripts/test_az03_mql5.ps1 -Suite management   -RunRoot <run-root>
```

(Paths/symbols per the runner defaults: MetaEditor/Terminal
under the MT5 install; `execution_tester` additionally requires
`-ExecutionTestTrading` plus a private demo binding and is a
separate 64-assertion suite, not a substitute for `execution`.)

Expected results for acceptance (from `mt5/Tests/AZ03/suites.json`,
current tree):

| Suite | Expected case_count | Expected failures |
|---|---|---|
| `controller` | 165 | 0 |
| `execution` | 197 | 0 |
| `management` | 403 | 0 |

Acceptance additionally requires: compile 0 errors / 0
unexplained warnings for the approved set, the runner's
`accepted` verdict (not merely assertion counts), a fresh
source-hash closure matching §2, and a re-check that no
guard-rejected run is counted. The old rejected runs
(`f1b0016`, `7056e77`, `669ebe7`) and the old S2 117/0 proof
(which does not cover the current `Execution.mqh`) must never
be substituted for these results.

## 8. Files changed by this stage

None. The only file written is this report itself:
`docs/handoffs/2026-10-28-az03-native/continuation/task-13-acceptance-report.md`.
