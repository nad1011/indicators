# ROUND31 — Windows return on ROUND29 source: recovery failures and monitor wiring

Tested source: **`83d4d4e57cf5382960e8985fe6e994441937bc83`**, parent
`f6c64e133f0e2f61635369229bac1661ecf9a3d5`, branch
`feature/az03-native-mql5`. This return changes documentation only. No tracked
source, test, registry, runner, strategy, configuration or account changes.

**Result: not ready to hand over as a working Live bot.** All three products
compile 0/0; controller finishes **401 cases, 394 passed, 7 failed**. All
**57 new production activation pure-seam assertions pass**. This is a completed
failure result, not a timeout. The actual monitor still lacks activation/expiry
wiring. Status remains `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

The user's priority is usable Live plus monitoring, with deeper callback scratch
diagnostics deferred. Resolve the functional failures and missing UI integration
first. Do not restart the whole historical plan or add speculative features.
Windows is review/testing only; implementation belongs to the other machine,
which has no Windows/MT5. No production Live was enabled by this return.

## Evidence

- [Machine-readable results and all 28 checklist statuses](continuation/round30-windows-results.json)
- [Current-invocation diagnostic extracts](continuation/round30-windows-diagnostics.json)
- Execution order and criteria: [ROUND30](CONTINUE-HERE-ROUND30.md).

Raw journals, provenance, account bindings, generated RunBinding and local paths
stay in ignored local storage; they are not part of this return. Diagnostic
messages saying `mode=Live` refer to synthetic Tester fixtures, not the account.

### Compile evidence — DONE

MetaEditor **5.0.0.6230**, compiler SHA256
`cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`.
All three builds are isolated compile checks, not production installations.

| Product | Result | Compile-log SHA256 |
| --- | --- | --- |
| EA `AZ03.mq5` | 0 errors / 0 warnings | `5e33d1578535d75405c3d19ad4aae3078e7c23b9062e87281c06220121619072` |
| Service `AZ03Network.mq5` | 0 / 0 | `cf7b785dd5d823501232243ffa7641e217479e441fb77c8191e295ae30e1bd1f` |
| Common harness | 0 / 0 | `8a3bbb57a3901787b909cc2035f97d482cf799918dfc0a75fc048ccdf753f5df` |

Reference manifest SHA256:
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
Compile-only generated identities do not authorize production activation.

### Affected suite — FAILED; later execution stopped

Run `round30-affected-controller01`, nonce
`920ddcc4b4b9483eaaea65af972a9da7`, native build6230. Wrapper ran from
`2026-11-02T10:14:58.4759401Z` to `2026-11-02T10:24:12.5915056Z`
(554.116 seconds including compile/setup/teardown). Configured controller
runtime limit stayed600s; runner exited1 with a complete401/7 summary, no fatal
error. Current-source proof revalidation rejected this single invocation, as it
should. No proof pass is claimed.

Journal SHA256:
`7dc30dedb332d1b943ffae8e68b07e3288747104f2fb463ff1c3c0c484b0c0ef`.
Summary SHA256:
`55f2ffa56248ab498f0c8f662da746969fde87d7edfc1a702132b931b61d3804`.

Seven failed assertions:

1. `operating_fix_first_recovery_single_lineage`
2. `clock_recovery_confirm_success`
3. `round20_item3_recovery_checkpoint_lineages_committed`
4. `round25_item2_exported_policy_decodes_to_committed_policy`
5. `round25_item2_exported_authority_links_match_committed_tip`
6. `clock_recovery_confirm_stale_refused_without_mutation`
7. `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical`

The six ROUND25 Item2 checks split 3failed/3passed: exported policy, exported
authority and stale-refusal journal invariance failed; stale-refusal authority
digest, pending-refusal journal invariance and pending-refusal authority digest
passed. Full named results, including all57 new activation cases, are in JSON.
There are401 assertion executions but400 unique labels: the existing
`clock_extension_populated_literal_restart` label appears twice, both passed.
Do not de-duplicate executions or lower registry counts.

ROUND30 item0 says stop at the first failure. Accordingly **clock_integration,
full matrix and full Windows Python were NOT RUN on this source**. Older green
evidence does not certify this closure. No timeout extension, scratch patch or
extra diagnostic native run was attempted.

## Implementation-machine work, in priority order

### A. Establish and resolve the recovery failure

Root cause is **not established** by the retained diagnostics. Do not label it a
freshness regression caused by the selector without evidence. The first failure
calls a pure helper directly, outside `Controller::ClockAuthorized`; all seven
failures need not have one cause. Later export/invariance failures may be
downstream of failed recovery, but that remains to be established.

Read these exact sites on the tested source:

- `mt5/Tests/AZ03/ClockMaintenanceCases.mqh:564–572`:
  `AZOperatingFixCases`, generation0 first recovery. It calls
  `AZClockRecoveryStageWithCheckpoint(...)` and checks exactly one lineage.
  Both this file and `OperatingClock.mqh` are unchanged versus parent `f6c64e1`.
  Nearby consumed-region-inside/outside tests passed. Current logs do not
  distinguish helper refusal from the lineage-count/id conjunct failure.
- `mt5/Include/AZ03/OperatingClock.mqh:2448`:
  checkpoint recovery validates append/policy/lease/challenge, constructs old
  lineage, conditionally appends it, validates consumed coverage and produces
  the candidate/checkpoint. No stage-specific error was emitted for the failed
  call. The deprecated five-argument form intentionally refuses and is not the
  positive fixture's call.
- `mt5/Tests/AZ03/ControllerCases.mqh:977–978`:
  `Stage && Confirm` is a single boolean; the log lacks the failed stage and
  error.code. Policy authorization, challenge, published marker, verified proof
  head and Timer operating-frame acceptance all passed before this failure.
- `mt5/Include/AZ03/Controller.mqh:785–843`:
  recovery Confirm checks candidate, quote, anchored runtime identity,
  runtime.Now and lease window before commit. Identify the actual failed guard.
- `Controller.mqh:219`, `ClockAuthorized`, and
  `OperatingClock.mqh`, `CAZClockRuntime::Now`: extra evaluations can mutate
  runtime freshness/gap state. This is the L2 investigation hypothesis, not a
  proven diagnosis. A fixture intentionally publishes `clock-process.bin` in
  the recovery home; do not call that marker unexplained contamination.

If read-only source analysis cannot determine the failure, add narrow fixture
diagnostics on the implementation machine: helper boolean/error.code plus
candidate lineage count/id comparison; separate controller Stage and Confirm
booleans/error.code captured immediately before subsequent calls overwrite it.
Return that runnable change for one Windows attempt. Avoid another round of
unproven broad production fixes. Keep assertions/counts/clock limits intact;
if a fixture is wrong, explain the violated contract before changing it.

Daily native journals contain old invocations. Only the current nonce's span
between its `actual_native_version` assertion and completion marker was counted.
Do not use an older PASS printed earlier in the same journal as current proof.

### B. Wire the actual monitor

Concrete static finding on this source:

- `src/az03_native/monitor_activation.py` has **no production callers** in
  `src/` or `scripts/`; it is a pure mirror/helper.
- `monitor_service.py`, `monitor_web.py` and the launcher have no new activation
  integration. `ui/monitor.html` lacks activation-state/pre-expiry display.
- `mt5/Include/AZ03/Telemetry.mqh` lacks an activation-expiry field. Generic
  mode/release health is present, but cannot supply the missing expiry alert.

Therefore checklist27/28 cannot be closed merely by supplying trust material.
Implement read-only telemetry-to-monitor activation state, reason, expiry and
the operator-selected warning threshold; preserve the monitor's inability to
activate, confirm, revoke, place orders or write to the execution owner home.
Provide a usable launch command and focused integration tests. A helper-only
unit-test pass is not dashboard liveness proof. Keep real Telegram off.

### C. Return a focused candidate for practical deployment

Other-machine completion criteria: recovery diagnosis/fix or narrow runnable
diagnostics, monitor wiring, Python tests appropriate to the changed code,
updated expected counts only when actual assert inventory changes, and a clear
single-start/monitor/operator procedure. Do not claim native PASS on Linux.
Do not enlarge the scope with the deferred scratch callback package.

Windows then compiles all three0/0, reruns controller and clock_integration,
and resumes the matrix/proof/Python sequence after affected suites pass. Real
monitor liveness needs actual native telemetry. The user's preference for early
Live should guide deployment-policy decisions; do not silently waive account
identity, SL/risk checks or conceal incomplete production-path validation.

## ROUND30 checklist return — all28 items

| Item | Status | Evidence / limitation |
| --- | --- | --- |
| 1 | DONE | Three compile checks0/0 on6230. |
| 2 | FAILED | Controller401/7; new57/57 pass. Integration stopped. |
| 3 | NOT RUN | Full matrix/Python stopped. Attempted controller proof rejected1/1. |
| 4 | PARTIAL | Controller401 matches;3783 total remains unobserved prediction. All22 rows below/in JSON. |
| 5 | PARTIAL | Static non-clock conjuncts preserved; Tester-first branch; install method byte-identical to parent; Tester loader refusal passes. Overall behavioral gate fails. |
| 6 | OPEN | Recovery failures observed; exact cause and relation to extra clock evaluations unknown. |
| 7 | OPEN | Trust/capability provisioning not run. |
| 8 | OPEN | Production Review/compare/Confirm/consume not run. |
| 9 | OPEN | Production revocation latch/restore/fresh-install not run. |
| 10 | OPEN | Missing/malformed-trust latch not run in production. |
| 11 | OPEN | Failed re-read latch not run in production. |
| 12 | OPEN | Production explicit Revoke/no-op/reinstall not run. |
| 13 | OPEN | Production expiry/Observe/protection behavior not run. |
| 14 | OPEN | Production active-slot refusal not run. |
| 15 | OPEN | Production unconfirmed-stage behavior not run. |
| 16 | OPEN | Production60s Confirm expiry not run. |
| 17 | OPEN | Production Apply revalidation codes not run. |
| 18 | OPEN | Production consume-rename failure not run. |
| 19 | OPEN | Production unbound-install/binding-retry not run. |
| 20 | RECORDED | L1 proof limit below. |
| 21 | OPEN | Stored setup Observe/live=false only; no fresh terminal config/economics/clock proof. |
| 22 | OPEN | Execution owner/current generation not freshly verified. |
| 23 | OPEN | Native migration phase not verified; no Import/Commit attempted. |
| 24 | NOT RUN | No production installer/frozen-build verification. Compile-only identity is insufficient. |
| 25 | NOT RUN | No production publication/uniqueness receipt. |
| 26 | NOT RUN | No actual native monitor launch/liveness; stored telemetry home absent. |
| 27 | OPEN | Production transitions untested; runtime/UI activation wiring also missing. |
| 28 | OPEN | Runtime expiry/alert wiring missing; no threshold/real alert observed. |

Items7–19 were not exercised because trust/capability material is absent and the
earlier suite gate failed. Pin remains empty; no material was fabricated.

**L1 proof limit:** the harness proves only pure predicate, flip classification,
trust parser, selector and Panel seams, plus production-loader refusal in
Tester. It cannot execute `MQL_TESTER == 0` production Review, production
EffectiveLive, Apply activation, preview-builder output, C6 consume rename or
Drive latch. Passing57 pure-seam assertions is not production-path proof.

D1 static review preserved every old non-clock conjunct token after whitespace
normalization: `AZ03-Test/` root, Tester activation slot, non-empty id/evidence,
binding, config id/version, build, reference, generation, expiry, requested
Live, confirmed, runtime readiness, not waiting, connected and not poisoned.
Only the clock element changed from legacy-only to `ClockAuthorized`.
Production slot/trust/latch/staged state is ignored by the Tester branch.
Recovery failures prevent claiming overall Tester behavioral parity.

## Registry reconciliation

| Suite | Expected | Observed | Unexpected failures |
| --- | ---: | ---: | ---: |
| smoke | 1 | — | — |
| smoke-red | 1 | — | — |
| contracts | 135 | — | — |
| feed | 72 | — | — |
| h1 | 118 | — | — |
| ifvg | 253 | — | — |
| strategy | 588 | — | — |
| order_block | 431 | — | — |
| state | 103 | — | — |
| risk | 112 | — | — |
| replay | 13 | — | — |
| execution | 234 | — | — |
| execution_tester | 64 | — | — |
| controller | 401 | 401 | 7 |
| management | 403 | — | — |
| services | 372 | — | — |
| migration | 33 | — | — |
| observe | 52 | — | — |
| broker_sessions | 134 | — | — |
| clock_provisioning | 81 | — | — |
| clock_producer | 85 | — | — |
| clock_integration | 97 | — | — |
| Registry total | 3783 | Not established | Not established |

— means NOT RUN, not zero. Smoke-red's intentional expected failure is inside
the3783 executions, not an extra case. Registry unchanged.

## Local preservation and scope

Protected installed metadata matched before/after the guarded run; isolated
demo tools were restored and hashes rechecked. No production EA/service was
installed or attached. Stored local setup says Observe/live_enabled=false;
the bound native home, snapshot/commit, trust and capability files were absent.
This is stored-file inventory only, not fresh account/owner/liveness evidence.
Final process check found no `terminal64`, `metatester64` or `metaeditor64`
process remaining.

Research database `data/processed/nas100.sqlite` remains SHA256
`bd9cd1a67dcf43df1c18aa75ab7cc52123ea9d7afc60aea6e7dd4690a21baac4`.
No financial research or Python financial replay was run here. USD1000 planned
price risk (1% original100000), costs separate, TP2.25R, structural SL,
sweep/rejection BE, regional/exposure and account loss guards were not changed.

No orders, Live activation, operator Import/Commit, trust provisioning or real
Telegram sends. Activation does not authorize migration Import/Commit or alter
its phase. Deferred scratch callback diagnostics and the unratified30000ms
fixture bound remain deferred/unratified; no production bound inferred.
