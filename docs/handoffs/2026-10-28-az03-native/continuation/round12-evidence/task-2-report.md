# Task 2 — optional companion Telegram delivery

Status: **Task 2 implementation and native validation PASS.** Final native
services invocation ran324assertions with0failures; current-source provenance
accepted. This does not approve Task1 clock architecture or rollout milestone A.
The initial WIP phase and environment refusal remain recorded below.

Base: `740935c900f54685d6fb1ba2023c5ecbccc8786b`.
WIP commit: `5f6d554` (`WIP: make AZ03 companion Telegram delivery explicitly optional`).
Final commit: `1fc2e3f` (`feat(mt5): make AZ03 companion Telegram delivery explicitly optional`),
amending only this task's WIP message after native acceptance; source bytes are
unchanged. The user baseline and all older commits were left intact.
Workspace: `C:/Dev/indicators/.worktrees/az03-native` only.
Authority: controller dispatch and explicitly approved Task 2 proposal subsection
of `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md`.
The rest of that proposed clock design remains unapproved and unimplemented.

## Implementation and files

- `mt5/Services/AZ03Network.mq5`: explicit enum input
  `InpDeliveryMode=AZ_DELIVERY_DISABLED`; common clock/calendar setup stays
  mandatory; shared delivery startup helper is invoked before the explicit-mode
  loop configuration. Default startup does not configure the Telegram host,
  credentials, session or outbox baseline.
- `mt5/Include/AZ03/Services/DeliveryMode.mqh` (new): two-value enum and shared
  `AZConfigureServiceDelivery` entry point. Disabled returns before any pointer
  inspection or dependency call. Enabled retains the actual transport,
  credentials, baseline and session implementations and their failure checks.
  Invalid modes are refused.
- `mt5/Include/AZ03/Services/Loop.mqh`: every Configure caller must select mode;
  exact bound home and clock/calendar pointers are validated in both modes.
  Disabled stores NULL delivery pointers and never reloads credentials, probes
  the outbox, delivers or reads its status. Existing schema-1 committed display
  status adds `delivery_mode` and uses `outbox="disabled"`. Clock/calendar
  request rotation, clocks, TTLs, checkpoint codec and publication recovery
  implementations remain unchanged.
- `mt5/Include/AZ03/Services/Telegram.mqh`: enabled loop validation additionally
  verifies the configured session has the exact supplied credential and outbox
  objects and their binding. An unconfigured or substituted session is refused.
- `Credentials.mqh`, `Outbox.mqh`, `Telegram.mqh`, `Transport.mqh`: minimal
  virtual seams only for methods overridden by concrete native counters.
  Implementations/signatures otherwise unchanged: WebRequest Configure;
  Credentials Configure/Load/Reload; Outbox Configure/Next/Begin/Ack; Telegram
  Configure/DeliverAt. No test hooks or counters exist in production classes.
- `mt5/Tests/AZ03/ServiceOptionalDeliveryCases.mqh` (new): **52 straight-line
  assertions**, no assertions in a loop, deterministic HTTP adapter only.
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`: all nine existing callers explicitly
  select Telegram; the retained 131 enabled-path assertions are unchanged.
- `mt5/Tests/AZ03/ServiceCases.mqh`: invokes and returns optional-delivery cases.
- `mt5/Tests/AZ03/suites.json`: expected services count derives from retained
  141 + 131 plus 52 new straight-line assertions = **324**, expected failures0.
  This is the declared count; actual executed count is still pending native run.
- `tests/test_az03_native_service_s2.py`: suite arithmetic accounts for the new
  fixture. `tests/test_az03_native_service_s3.py`: explicit wiring guard, registry
  arithmetic, existing binary/checkpoint mirror checks, and real status-reader
  compatibility for old status without mode and both new mode values.
- `docs/az03-mql5-ea.md`: guide plus P2 operator runbook now skip credentials and
  Telegram URL for disabled clock/calendar. Enabling needs separate permission,
  local provisioning and an explicit service restart. Historical baseline
  behavior still governs old events; accumulated messages are not promised replay.

No lease, service-v2, state trailer, clock rule, price-risk, TP2.25, SL, BE,
account admission or trading changes. No financial research, production writes,
service attachment, installer, real HTTP/Telegram or account mutations occurred.
Untracked designs/plans from other work remain untouched and unstaged.

## Native validation after explicit operator closure

User subsequently instructed: `Đã đóng MT5 — chạy kiểm thử`.
An independent `Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'"`
query returned no processes before the first invocation. The wrapper independently
checked closure again before every run. No production process was stopped.

Commands from this worktree, preserving immutable tags:

```powershell
& ./.tmp/task2-runtime6230-services.ps1 -Tag task2-optional-delivery-green-01
& ./.tmp/task2-runtime6230-services.ps1 -Tag task2-optional-delivery-sensitivity-red-01
& ./.tmp/task2-runtime6230-services.ps1 -Tag task2-optional-delivery-sensitivity-red-02
& ./.tmp/task2-runtime6230-services.ps1 -Tag task2-optional-delivery-green-02
```

Actual results (the misleading red-01 name is explicitly explained below):

| Tag | Native nonce | Actual assertions/failures | Provenance / exit |
| --- | --- | --- | --- |
| green-01 | `154b9379b48b4b829e1ee1b577465979` | 324 / 0 | accepted true / 0 |
| sensitivity-red-01 | `0e9e5f84477247998796f8d6ee329ec1` | 324 / 0 | accepted true / 0; duplicate unchanged GREEN |
| sensitivity-red-02 | `5a9c07b176eb4bd1b49d19edbf79460c` | 324 / 2 | accepted false / 1; intentional sensitivity RED |
| green-02 | `dda24d3077e74e11b069992d15f24b30` | 324 / 0 | accepted true / 0; final restored source |

The first standalone provenance recheck command omitted PYTHONPATH and failed
with `ModuleNotFoundError: No module named 'az03_native'`. That exception occurred
before the planned mutation was applied. The PowerShell command then continued
to launch red-01 against **unchanged production source**. Therefore red-01 is
only an unnecessary duplicate GREEN; it is not sensitivity evidence. The
controller was notified immediately. Subsequent mutation/launch commands checked
the prior exit code before launching; no further duplicate run occurred.
The missing-environment verifier invocation was corrected and accepted.

The genuine red-02 changed only the disabled startup helper's early successful
return into `AZFail(error,"sensitivity_disabled_startup_refused",...)`. All52
new native assertions still executed alongside the retained272. Current-run
journal lines were:

```text
AZ03 ASSERT FAILED: optional_disabled_startup
AZ03 ASSERT FAILED: optional_disabled_null_dependencies
AZ03 NATIVE COMPLETE nonce=5a9c07b176eb4bd1b49d19edbf79460c failed=2
```

Compiler errors/warnings were0/0, runtime6230. The runner printed
`{"accepted": false}` and failed with
`Native evidence failed complete current-source validation`, as expected for
2failures against the unchanged0failure registry. The source was restored
byte-for-byte immediately before the final GREEN. Retained source backup:
`.tmp/task2-sensitivity-deliverymode-original.mqh`, SHA256
`0b835717ddbdf4562ff224d1156702dc7229961362956518efcae3aaa1b36442`.
This is a **post-implementation native sensitivity RED**, not a claim that the
original pre-implementation native RED ran; its environment refusal remains below.

Final exact output:

```text
{"accepted": true}
Native services passed nonce=dda24d3077e74e11b069992d15f24b30 evidence=C:\Dev\indicators\.worktrees\az03-native\.tmp\round11-task2-optional-delivery-green-02-services\dda24d3077e74e11b069992d15f24b30\provenance.json
Accepted matching production runtime: services nonce=dda24d3077e74e11b069992d15f24b30
Restored original isolated demo binaries; production binaries unchanged.
```

Final native summary decoded directly from the provenance-bound artifact:
`nonce=dda24d3077e74e11b069992d15f24b30`, `case_count=324`, `failed=0`,
`execution_context="tester"`, `actual_native_version=6230`,
`durable_delivery.remote_http=false`,
`optional_delivery={"disabled":true,"restart":true,"binding":true}`.
No compiler or behavior defect was observed; no final source adjustment was
needed after the WIP commit.

Final compile logs, exact Result lines:

```text
compile.log: Result: 0 errors, 0 warnings, 12042 ms elapsed, cpu='X64 Regular'
service-compile.log: Result: 0 errors, 0 warnings, 3471 ms elapsed, cpu='X64 Regular'
bootstrap-compile.log: Result: 0 errors, 0 warnings, 417 ms elapsed, cpu='X64 Regular'
```

Independent final current-source closure validation:

```powershell
$env:PYTHONPATH='C:/Dev/indicators/.worktrees/az03-native/src'
& C:/Dev/indicators/.venv/Scripts/python.exe scripts/export_az03_native_reference.py verify .tmp/round11-task2-optional-delivery-green-02-services/dda24d3077e74e11b069992d15f24b30/provenance.json C:/Dev/indicators/.worktrees/az03-native
```

EXIT0: `{"accepted": true}`. The first GREEN was also independently revalidated.
The native runtime is5.0.0.6230, terminal SHA256
`b38c89a602b3ef1eef4fa6a9e157ed277b24dac210f0dd04401c02e372ed1b98`.
Each invocation's original private binaries were restored in the wrapper's
finally block. Explicit post-run hashes match the retained per-run backup
after the first GREEN, genuine RED and final GREEN:

- `terminal64.exe`: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`.
- `metatester64.exe`: `c49f634d8565052c3b07755e2ed7e38cc05a53b37e61d3b571b15e7bc6ee8217`.

Final provenance reports `protected_before == protected_after` and
`remaining_private_agent_count=0`. Final CIM query returned no terminal processes.
The private demo fixture ran no real HTTP/Telegram and no account/trading API.
No production installation, attachment, configuration or trading action followed.

Native source ownership is released back to the controller. Fresh native
services proof is available for review; full baseline-suite reruns remain outside
this task. Future source changes invalidate the relevant current-closure claim.

## Native fixture acceptance coverage

The fixture calls the same startup helper as OnStart. Delivery adapters count
actual method entry and delegate to the real implementations when enabled.
It checks zero Telegram Configure and HTTP, credentials Configure/Load/Reload,
outbox Configure/Next/Begin/Ack, and Telegram Configure/DeliverAt in disabled
operation; NULL delivery pointers; pending real producer outbox bytes unchanged;
clock pair/calendar publication without a credential file; malformed credentials
and valid file replacement cannot enable delivery during reload; restart with
NULL pointers; stop without request; exact snapshot digest across restart,
missing/corrupt publication repair and mode switch; exact checkpoint bytes after
repair; mandatory bound home/transports; enabled missing dependencies,
wrong-bound credentials, unconfigured session and successful explicit setup.
Retained enabled-path cases cover real fake-HTTP send/retry/uncertain recovery,
credential rotation, fairness and one-request-per-Step.

At the initial WIP handoff these were prepared native tests without observed
native behavior. The final invocation above now supplies that native evidence.

## Initial RED and GREEN evidence before operator closure

Native fixture and Python wiring assertions were written before production code.
TDD/verification skills were read. Native behavioral RED could not be observed
because the production-close guard refused. The following Python RED is only
source wiring/registry evidence, not a substitute for native behavior.

Command (from this worktree):

```powershell
$env:PYTHONPATH='C:/Dev/indicators/.worktrees/az03-native/src'
& C:/Dev/indicators/.venv/Scripts/python.exe -m pytest tests/test_az03_native_service_s3.py -q
```

Initial RED, EXIT1:

```text
......FF. [100%]
FAILED tests/test_az03_native_service_s3.py::test_native_s3_runtime_sources_and_suite_arithmetic
E assert 272 == ((141 + 131) + 48)
FAILED tests/test_az03_native_service_s3.py::test_optional_delivery_native_startup_wiring_and_explicit_callers
E assert 'input AZDeliveryMode InpDeliveryMode = AZ_DELIVERY_DISABLED;' in network
2 failed, 7 passed in 0.13s
```

The fixture subsequently gained four explicit checkpoint/restart checks, hence
the final 52 new assertions and expected count324; it was not reduced to hide
any assertion failures.

First Python GREEN after implementation, EXIT0:

```text
......... [100%]
9 passed in 0.14s
```

Final focused Python command (after adding real status-reader compatibility):

```powershell
$env:PYTHONPATH='C:/Dev/indicators/.worktrees/az03-native/src'
& C:/Dev/indicators/.venv/Scripts/python.exe -m pytest tests/test_az03_native_service_s2.py tests/test_az03_native_service_s3.py tests/test_az03_native_service_contracts.py tests/test_az03_native_monitor_integrity.py tests/test_az03_native_runner.py -q
```

EXIT0: **67 passed, 3 skipped in 11.62s**. The skipped opt-in tests are
`test_native_smoke_has_fresh_real_assertions`,
`test_native_deliberate_failure_reaches_python`,
`test_native_broker_sessions_literal_bytes`; no native opt-in environment was
set. Full baseline suites were deliberately not rerun per dispatch.

Scoped Ruff:

```powershell
& C:/Dev/indicators/.venv/Scripts/python.exe -m ruff check tests/test_az03_native_service_s2.py tests/test_az03_native_service_s3.py
```

EXIT0: `All checks passed!`. `git diff --check`: EXIT0, no output.
Scoped secret pattern scan of all14 task files: PASS; no realistic Telegram
token, private-key or API-token pattern. Only existing synthetic fixture tokens
such as `123:SECRET` appear. No private binding/configuration contents were read
or copied into committed sources.

## Initial native environment refusal and then-pending commands

Attempt before production implementation:

```powershell
& ./.tmp/round11-runtime6230.ps1 -Tag task2-optional-delivery-red
```

EXIT1, exact rejection:

```text
Close production MT5 manually before this exact-runtime verification. No files changed.
At C:\Dev\indicators\.worktrees\az03-native\.tmp\round11-runtime6230.ps1:8 char:5
FullyQualifiedErrorId : Close production MT5 manually before this exact-runtime verification. No files changed.
```

This is an environment refusal, **not native compilation or behavioral RED**.
No terminal was stopped. Controller was notified when the concrete fixtures
were ready and requested operator closure. Closure answer remained pending at
the WIP handoff.

Prepared local wrapper: `.tmp/task2-runtime6230-services.ps1`, copied from the
retained helper with only the default tag and suite list changed to services.
All production-open/private-running guards, exact private demo binding,
temporary binary backup, production-binary read-only copy, runtime hash check
and final restore logic are retained. The original helper/evidence is untouched.
Wrapper SHA256:
`7bf9dd98bfdc4b3432802376a73e0dc196668671214bd9eb2ab3d3fd97c45bcb`.
Original helper SHA256:
`b65c533a1a4c3f049b0803e0308179ce84d96a3a0046c69af10aeac98ec5e610`.

After operator closure, run once with a new immutable tag:

```powershell
& ./.tmp/task2-runtime6230-services.ps1 -Tag task2-optional-delivery-green-01
```

It invokes the existing guarded runner:

```powershell
& ./scripts/test_az03_mql5.ps1 -Suite services -RunRoot .tmp/round11-task2-optional-delivery-green-01-services -PrivateDemoBinding .superpowers/native-demo-binding.json
```

The wrapper is required for matching production runtime6230; direct runner use
alone may use the old private runtime. Inspect the retained fresh compile log,
native summary and provenance. Required actual native result:324assertions,
0failures, accepted provenance with exact current sources and runtime hash.
Do not call Task2 complete before this. Native regression RED also remains to
be established honestly, for example an explicitly recorded controlled
disabled-startup-rejection mutation followed by restoration and a fresh GREEN;
such a mutation run is not a pre-implementation native RED.

## Compatibility checks and self-review

Read-only base/current comparisons found:

- `ServiceInputs.mqh` byte-identical; SHA256
  `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6`.
- CalendarStatusNow through BuildSnapshot block unchanged after newline
  normalization; SHA256
  `7b01ab2d3dc02b0081ef87d8f86b60c86b55e6a01aab7b82209997a14b0f9052`.
- CheckpointJson/SaveCheckpoint/LoadCheckpoint block unchanged after newline
  normalization; SHA256
  `b529906c8b469585994628423117f8249acd33aa6fe237f78307941acbb0a3e2`.

No native codec/schema changed. The status reader already allows additive
metadata and its real read path passes for both old and new status forms.
Disabled pointer branches are guarded before dereference, including status
publication. Every existing loop caller explicitly chooses Telegram; new
disabled fixtures use both NULL and unconfigured actual dependency objects.
Minimal virtual seams are present only where native counters override methods.
Source line endings were preserved to avoid whole-file rewrites.

Initial WIP concern (resolved by the native validation section above): MQL5 compiler acceptance, actual native assertion count and
behavior have not been observed after this source change. Python mirrors and
source comparisons cannot prove native correctness or installed readiness.
Source closure changed, so retained baseline proofs remain historical; release
provenance must be rebuilt/validated from the final source. No old provenance,
archive, ledger, attempts, watermarks, outbox or halt state was rewritten.

Self-review completed without subagents. The initial commit was explicitly WIP
while native evidence was pending; the final evidence above resolves that gate.
