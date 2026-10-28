# Task 13 native closure attempt — 2026-10-28

Status: **pending; native approval remains withheld**. Current source HEAD was
`3edad7260b17ea4fc43d374e35c8d714a569d480`, with a clean working tree before
the invocation. No implementation source, guards, registry, credentials or
account settings were edited by this task. Native invocations were serial.

Read the Task 13 brief, scoped fix re-review, independent delta review and
the full guarded runner before running. The existing private binding passed
the runner's isolated-root/demo/forbidden-evaluation checks. No
`ExecutionTestTrading` opt-in was supplied. This was the fake-broker
`execution` suite, not `execution_tester` and not a live/account order run.

## Actual command and outcome

Working directory: `C:/Dev/indicators/.worktrees/az03-native`.

```powershell
& ./scripts/test_az03_mql5.ps1 -Suite execution -RunRoot 'C:/Dev/indicators/.worktrees/az03-native/.tmp/task13-current-20261028' -PrivateDemoBinding 'C:/Dev/indicators/.worktrees/az03-native/.superpowers/native-demo-binding.json'
```

- Nonce: `a7e2c77cce144579a9528d621d48c337`.
- Native summary: **197 cases, 0 failed**, Tester context, build **6283**.
- Harness and fixture bootstrap compilation: **0 errors, 0 warnings**;
  compiler file version `5.0.0.6230`.
- Runner exit: **1**; validator returned **`accepted: false`**.
- Rejection: `Native evidence failed complete current-source validation`.
- Evidence: `.tmp/task13-current-20261028/a7e2c77cce144579a9528d621d48c337/provenance.json`.
- Summary: same run directory, `state/native_summary.json`.
- Rejection retained in `rejected.json`; compile logs, binary, nonce-specific
  native journal and state artifacts remain in the run directory.

This run is **not accepted evidence**. It was not retried on unchanged source.
Management 403 and controller 165 were **not invoked** in this attempt because
the shared compile-closure guard would reject the same known gap. The older
accepted controller proof remains historical; no fresh controller pass is
claimed here.

## Exact blocker

A read-only Python trace of the actual validator identified its rejection at
`src/az03_native/fixtures.py:284`, the `_compile_closure` check. All **65**
recorded source hashes match the current source set, and there are no
unexpected compiler includes. These copied/hashed required headers were
absent from the compiler's actual include log:

- `mt5/Include/AZ03/Migration.mqh`
- `mt5/Tests/AZ03/MigrationCases.mqh`
- `mt5/Tests/AZ03/FakeTransport.mqh`
- `mt5/Tests/AZ03/ServiceCases.mqh`

The runner currently copies those headers without wiring them into the
harness. Its nonrecursive copy also omits `Services/*.mqh`; existing service
test relative includes cannot be resolved from the flattened compile layout.
The existing unrelated `AZServiceSnapshot` collision in `Services/Loop.mqh`
remains outside the current core controller include closure, so the successful
core compilation does not prove that service code compiles.

Required next action: implement the actual companion suite registration,
layout-preserving native source copy and matching provenance closure, and
resolve the service type collision. Keep full guards; do not exclude required
headers to relabel this run. Then run execution 197 and management 403 against
the genuinely changed source and obtain `accepted: true`; refresh controller
165 if the integrated closure changes require it. Parent acknowledged this
dependency and stopped further native invocations until that source fix.

## Protected metadata and isolation

The full runner completed its protected metadata checks before provenance
validation. No protected-change exception occurred.

- Installed protected metadata before and after were identical:
  `b2f252dae7488b018826087b45c0b32e5a49d714a9e5349ef6382e69fe9966d7`.
- Evaluation origin-mapped data root:
  `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\10CE948A1DFC9A8C27E56E827008EBD4`.
  Metadata hash recorded before and verified unchanged after:
  `c1d0f8ad32d18219627a4e7af18185b4a853ff8ca1c218626390ac4cc8f8c6be`.
- Invoked private terminal PIDs: `21112`, `22284`.
- Remaining private tester agents: **0**.
- Private terminal path:
  `.tmp/az03-native-demo-setup/portable/terminal64.exe`.
- Common-file writes were under the nonce namespace
  `AZ03-Test/a7e2c77cce144579a9528d621d48c337/`; production `AZ03-Native`
  namespaces were not targeted.

No evaluation terminal was launched or stopped. No real orders, installation,
cutover, service provisioning, Telegram delivery, financial research or Live
activation occurred. Production remains Observe/DISARMED. No source fix or
commit was made. Task 13 is not closed by this rejected native result or by
offline checks.
