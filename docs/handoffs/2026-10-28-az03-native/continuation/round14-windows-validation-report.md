# ROUND14 Windows validation — final closure pending

Date:2026-10-30. Workspace `C:\Dev\indicators\.worktrees\az03-native`, branch
`feature/az03-native-mql5`. Initial source `9792c7b8807533f91ef35ccf1879a0f7913fc68c`.
This is Task5's validation lane only. Task5 remains PENDING. No installer,
production configuration, attachment, migration, monitor, real Observe collection,
trust ceremony, certificate, Live activation, Telegram send, or account action
was performed by this lane. Native test capability is restricted to the existing
explicitly approved isolated demo; evaluation accounts are excluded by the runner.

## Protected inputs and runtime

- Frozen reference manifest independently SHA256 checked:
  `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
  All121 files under `.tmp/az03-native-reference-final/bytes/` independently
  match their recorded sizes and hashes. No regeneration or modification.
- One initial scratch check used the wrong layout (root instead of `bytes/`)
  and returned121 missing paths; the corrected check returned0 mismatches,
  exit0. Both logs retained privately.
- Production tools read-only inspection: terminal/metatester/MetaEditor
  `5.0.0.6230`. Terminal SHA256
  `b38c89a602b3ef1eef4fa6a9e157ed277b24dac210f0dd04401c02e372ed1b98`;
  compiler SHA256
  `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`.
- Existing isolated demo terminal/tester are6283. Following the prior approved
  technique, each native invocation backs up these private tools to a fresh
  scratch directory, copies target6230 tools into the isolated demo, and restores
  the originals in `finally`. Production tools are unchanged. No unowned process
  is stopped; no terminal process was present before either initial invocation.
- Existing private demo binding was located by filename; its contents are not
  reproduced here. Credentials, account identity, private journals and binaries
  remain outside the public report.
- Fixed price-SL budget USD1000 per order; separate costs, TP2.25R, structuralSL,
  sweep/rejectionBE, risk/admission and regional locks remain in force.

## Initial closure results

Private raw evidence: `.tmp/round14-validation/` (not committed).

| Check | Command or exact invocation | Result |
|---|---|---|
| Full Python | `$env:PYTHONPATH='src'; & C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q` | Exit1;2740passed,22skipped,3failed;148.91s |
| Scoped Ruff | `$files=@(git diff --name-only eac8318..9792c7b -- '*.py'); & C:\Dev\indicators\.venv\Scripts\python.exe -m ruff check $files` |15files; `All checks passed!`;exit0 |
| Diff whitespace | `git diff --check` | No output;exit0 |
| Native controller initial | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\test_az03_mql5.ps1 -Suite controller -RunRoot "$PWD\.tmp\round14-validation\native-controller-initial" -PrivateDemoBinding "$PWD\.superpowers\native-demo-binding.json"` | Exit1;compile100errors/10warnings;no runtime assertions |
| Native controller02 | Same invocation with fresh RunRoot `native-controller02` | Exit1;compile6errors/0warnings;no runtime assertions |
| Native controller03 | Same invocation with fresh RunRoot `native-controller03` | Exit1;harness/EA/bootstrap compile0errors/0warnings;fatal runtime error;no summary or accepted proof |
| Copied-fixture controller04 diagnostic | Scratch copy of original runner, same guards/mutex/validator; fresh RunRoot `native-controller04-diagnostic` | Exit1;all compiles0/0;238assertions/40failures;`accepted:false` as required for modified copied input;not acceptance evidence |

Python failures:

1. `tests/test_az03_native_service_s2.py::test_services_suite_count_reflects_new_native_assertions`:
   services registry348 versus stale272+optional52=324.
2. `tests/test_az03_native_service_s3.py::test_native_s3_runtime_sources_and_suite_arithmetic`:
   actual151 runtime assertion declarations versus stale131.
3. `tests/test_az03_native_service_s3.py::test_optional_delivery_native_startup_wiring_and_explicit_callers`:
   legacy all-TELEGRAM Configure guard includes the new delivery-disabled operating
   clock fixtures. Native behavior is not established by these static counts.

Initial Python quiet output records22 skipped without detailed reasons; a later
final run must use `-ra` to report them. These skips do not grant native approval.

Initial native nonce `e235e51d3b74458ba0aedbb9536eece7` failed compilation.
First diagnostics: duplicate clock source macros, service snapshot clock types
declared before their definitions, invalid indexes, array reference declarations,
and by-reference constants. Compiler stopped after100 errors; the count includes
cascades. No native assertions, accepted provenance, replay or runtime result
exists for this closure.

Controller02 nonce `aaf610b2b3d44e2489744a1094ba47b9` failed compilation after
the compile implementer's first repair:

- `Controller.mqh:143`: `CAZTelemetry::SetOperatingView` private member.
- `ClockMaintenanceCases.mqh:142,144,146,148,150`: constant structure passed to
  mutable by-reference quote/http/lease/step/coalesce encoders.

The lane stopped after each compile failure and reported diagnostics to the
controller. No product source or test edits were made by this validation lane.

Controller03 nonce `8e5e49c5267e469990516228f534345d` compiles harness
(22.721s), production EA (17.470s), and fixture bootstrap (0.397s), each with
genuine0errors/0warnings. The full agent journal records189 assertions before
fatal termination:153passed/36failed; this is incomplete against329 required.
Failures include12 manual-consent/management-phase cases, all9 independent clock
capability modes, service durability/replay cases, absent-service Timer handling,
daily baseline, pause management, and clock-extension startup/configuration.
At19:39:14 local, MQL reports `array out of range in 'ClockMaintenanceCases.mqh'
(7,29)`, `OnInit critical error`, then shutdown. No summary was produced; the
runner refused after its600s bound. Private originals were restored and hashes
checked. Retained full agent journal SHA256:
`f648c170ec956fb286e4b58961a3cbcd9cb4c64dc76c52ee8060045dcf1b20ec`.

The fatal helper reads `map.rows[n-1]` after `clock_extension_init` and
`clock_extension_initial_configuration` failed and left an empty map. The actual
Init error is being gathered by copied-fixture diagnostics. Earlier apparent
lack of progress was buffered logging; the busy-loop-hang hypothesis was
withdrawn, and the prepared standalone timing diagnostic was never run.

Static tracing also identifies a fixture seam mismatch: Timer calls
`LoadOperating`, while legacy `CAZControllerService` overrides only `Load`.
The base reader falls back to `Load` only on a v2 header mismatch; an unconfigured
injected fake's absent path does not reach that fallback. Production corrupt-v2
refusal must remain unchanged. A causal native diagnostic remains owed before
claiming the fixture repair resolves failures.

Copied-fixture diagnostic nonce `c30df8a5239d40b3afde5a79f81a2df4` retained
the original failed assertions and printed the exact extension Init error:
`operating_trailer_partial: journal trailer must decode as a present operating
trailer`. Subsequent configuration error: `panel_request`. The diagnostic returns
on the empty prerequisite map, installs no substitute map, and therefore omits
the remaining extension cases. It reports238 assertions/40 failures, including
four later recovery failures. Its source mismatch was rejected by the unchanged
independent validator; no accepted latest proof was produced. Private provenance
SHA256 `97e29bf38bf125263de56be72e8da50897d47adb977597acd013996cd6f5b8be`.
Isolated originals were restored and independently hash checked.

Static journal tracing finds the new trailer booleans/buffers absent from the
constructor and Configure/Create reset paths. An uninitialized trailer-present
flag explains a fresh journal attempting to decode an empty trailer. This is a
root-cause hypothesis supported by the exact native error; a deterministic
fresh/reconfigured-journal regression and genuine repaired closure run are owed.
No product patch had been made by this validation lane at that point.

## Authorized narrow journal repair and current limits

The controller subsequently authorized a narrow repair, independently reviewed
PASS and committed as `f0c185b69c9994ae7aa352b68662ad6f54f43a5e`:

- Initialize/reset journal trailer lifecycle; preserve exact committed trailer
  on ordinary commits/restart; consume pending authority on refused commit or
  invalid replacement; publish current cache only after durable flushes.
- Correct two reproduced `ArrayCopy` extraction source offsets and matching
  fixture extraction. Encoder/schema/frozen reference bytes unchanged.
- Bridge the legacy service fake's `LoadOperating` to `Load`; production reader
  fallback remains unchanged.
- Add17 native lifecycle assertions, state86+17=103. Registry formatting retained;
  current19-suite total3371 assertions, one expected smoke-red failure.

Fresh narrow evidence, all retained under private `.tmp/round14-validation/`:

| Gate | Nonce / exact root | Result |
|---|---|---|
| Initial lifecycle RED |5714db28bdaf49b485ffb3cb2edaf70f / `native-state-lifecycle-red` | Exit1;compile0/0;102assertions/14failures;initial registry103 counting error retained |
| Lifecycle RED after extraction only |a7e6617805a64302b8667a98bd240cbd / `native-state-lifecycle-red02` | Exit1;compile0/0;102/10;registry corrected by86+16 arithmetic |
| Lifecycle GREEN before J1 |913e375fe82d428eb94c522efdbba2d6 / `native-state-lifecycle-green` | Exit0;compile0/0;102/0;independent verify accepted;superseded by103-state gate |
| J1 invalid replacement RED |504892e2bf044725a03be2ad8b1e0b69 / `native-state-j1-red` | Exit1;compile0/0;103/6;new failure plus five cache cascades |
| J1 current state GREEN |24f9f790d0904b75b622f4aadb44e102 / `native-state-j1-green` | Exit0;compile0/0;103/0;runner and separate actual-checkout validator `accepted:true` |

The final state GREEN uses native6230 and all88 current source hashes. Exact
command for each state invocation:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .tmp\round14-validation\run-native.ps1 -Suite state -Tag <exact-root-above>
$env:PYTHONPATH='src'
& C:\Dev\indicators\.venv\Scripts\python.exe scripts\export_az03_native_reference.py verify .tmp\round14-validation\native-state-j1-green\24f9f790d0904b75b622f4aadb44e102\provenance.json $PWD
```

The wrapper invokes the original guarded runner with fresh RunRoot and existing
private binding, preserves isolation/mutex checks, and restores private tools
with an independent hash check. The coordinator independently repeated final
103-state provenance verification.

Affected Python on the current narrow fix:

```powershell
& C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q -ra tests\test_az03_native_state.py tests\test_az03_native_execution.py tests\test_az03_native_controller.py tests\test_az03_native_management.py tests\test_az03_native_runner.py
```

Exit0;42passed/7skipped in7.70s. Skips are default opt-in native integration
cases; actual state native proof is separate above. Latest scoped Ruff over17
changed Python files since `eac8318`:exit0, `All checks passed!`. Latest
`git diff --check`:exit0. Frozen manifest SHA256 remains exact.

Controller05 on real source before J1, without diagnostic guard, completed exact
329assertions/9failures, exit1; harness/EA/bootstrap compiles0/0; native6230;
nonce `d91df93128e5468ba583a457a587c1bb`. This full RED baseline cleared prior
36 failures and fatal crash, but is not accepted proof. Open clock failures:

- `operating_runtime_now_3000_allowed`
- `operating_runtime_fresh_frame_refreshes`
- `operating_recovery_stage_candidate`
- `operating_recovery_stage_lineage`
- `operating_fix_recovery_stage_five_arg_refuses`
- `operating_fix_consumed_region_inside_view_passes`
- `operating_fix_first_recovery_single_lineage`
- `clock_recovery_confirm_success`
- `clock_recovery_confirm_stale_refused_without_mutation`

No repair or weakening of those nine gates in the journal scope. Full final
native suites/replay, final full Python, installation/Observe and certificate
gates remain pending. Earlier proof identities do not certify later changes.
Native lane is idle and private tools restored after the narrow commit; source
implementation ownership returned to the controller.

First-header refused-write regression preserves prior disk/cache. A second-flush
failure may leave a complete disk record with old live cache and poisoned
session. No universal disk rollback or resumed runtime authority is claimed.

## Owed final closure gates

No successful final native result is claimed. After fixes and source freeze,
run sequentially with a fresh RunRoot for every suite:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\test_az03_mql5.ps1 `
  -Suite <suite> -RunRoot "$PWD\.tmp\round14-validation\<fresh-tag>" `
  -PrivateDemoBinding "$PWD\.superpowers\native-demo-binding.json"
```

Use `-InputPack "$PWD\.tmp\task8-pack-final"` for replay. Use
`-ExecutionTestTrading` only for `execution_tester`, with the approved isolated
binding. Native runners must never overlap because their mutex is shared.
Smoke-red must exit nonzero solely for its one expected assertion; the independent
proof validator must still accept its expected failure count.

For every genuine provenance file, independently revalidate actual checkout:

```powershell
$env:PYTHONPATH='src'
& C:\Dev\indicators\.venv\Scripts\python.exe scripts\export_az03_native_reference.py `
  verify <fresh-provenance.json> $PWD
```

Require exit0 and `accepted:true`, current complete source hashes, exact registry
counts, genuine compile0errors/0warnings, retained runtime/compiler hashes and
fresh nonce/runtime journals. Never substitute previous closure proofs or alter
the frozen manifest. Independently compare the native replay journal with its
hash-bound existing input pack:

```powershell
& C:\Dev\indicators\.venv\Scripts\python.exe scripts\compare_az03_native.py `
  --pack "$PWD\.tmp\task8-pack-final" --native <fresh-replay-incremental.jsonl> `
  --report "$PWD\.tmp\round14-validation\replay-comparison.json"
```

Require exit0 and no unexplained mismatch. Fresh full Python with `-q -ra`, scoped
Ruff, `git diff --check`, frozen manifest recheck, source identity and runtime
hash checks remain owed after the final source freeze. This report remains
uncommitted pending the controller's review and completed lane.
