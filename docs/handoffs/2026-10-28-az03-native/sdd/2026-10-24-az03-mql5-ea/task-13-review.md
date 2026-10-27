# Task 13 review

## Spec Compliance

- **Issues found.** The requested EA, Controller, Panel, Telemetry, ServiceInputs, native controller cases and operating document all have corresponding hunks. The Observe runtime, durable publication and local controls are implemented, but configuration adoption can persist an unusable configuration, ordinary heartbeat publication grows the execution journal continuously, and management receives stale phase inputs. These prevent approval of the Task13 integration; see I1–I3.
- **Scope:** reviewed the complete 6,189-line, 322,720-byte supplied diff in bounded passes, BASE `dec6ccc873e8411de56e5b1ebfb54ea0ba920039`, HEAD `6e35b58ea28f9df563656921a655a5f392d1ea23`. No source, index or HEAD edits and no native or Python suites rerun.
- **Cannot verify:** connected-terminal execution, two-terminal ownership behavior, live arrival latency, the future release producer, network acquisition and notification delivery. Task13 deliberately retains production Observe/DISARMED; `Controller.mqh:100`, `Controller.mqh:330` and `docs/az03-mql5-ea.md:3` accurately preserve those limits. The measured current fixture callbacks are not a production latency certificate.
- **Cannot verify:** full unchanged strategy/reference parity from this task diff alone. No TP/SL/BE research or numeric position cap was added. Current source closure and the frozen reference manifest file were verified; this review did not repeat earlier financial or signal replay studies or re-read all frozen reference files.

## Strengths

- The state holder is shared by controller, executor and managers, and controller publication follows journal Commit+Stamp (`Controller.mqh:10`, `Controller.mqh:21`, `Controller.mqh:305`). Executor requests, internal reconciliation fills/exits and observed protection confirmations enter that durable state (`Execution.mqh:15`, `Execution.mqh:272`, `Execution.mqh:499`). Native cases exercise internal batch reconciliation, literal disk recovery before publication, history-only full exits and manual SLTP observation without a fabricated deal (`ControllerCases.mqh:96`, `ControllerCases.mqh:101`, `ControllerCases.mqh:151`, `ControllerCases.mqh:171`).
- Immutable outbox identity, separate snapshot checksum markers and torn-tail recovery are explicit (`Telemetry.mqh:45`, `Telemetry.mqh:70`, `Telemetry.mqh:171`, `Telemetry.mqh:230`). The native publication interruption/replay cases and independent saved-byte oracle cover meaningful persistence boundaries (`ControllerCases.mqh:104`, `ControllerCases.mqh:118`, `tests/test_az03_native_controller.py:193`).
- Current clock proof binds acquisition source/version, original TTL and exact confirmed map bytes (`ServiceInputs.mqh:44`). The accepted service watermark commits before adoption and survives rejected input and restart (`Controller.mqh:418`, `ControllerCases.mqh:376`). Fresh native samples after explicit conversions preserve the original entry/BE deadline, and sent uncertainty remains durable (`Execution.mqh:184`, `Execution.mqh:334`, `Execution.mqh:583`).
- The actual EA compile is separately artifact-bound rather than inferred from the harness (`scripts/test_az03_mql5.ps1:270`, `src/az03_native/fixtures.py:107`). Independent read-only checks confirmed all 61 current source hashes, the exact retained closure, EA artifact hashes, zero-error/zero-warning EA compile log and frozen manifest hash. Closure: `892caf312e1407032df6a761283e472397de3d2561643d93cb0131dc87bc03e0`; EA binary: `c0c22a07ac1271aa5c764cc094b47bb09ebe12d56a122426a32318ee13532444`.
- The saved five-suite proof set reports controller 119/0, state 75/0, execution 197/0, management 403/0 and risk 110/0, totaling 904/0, with identical current source closure and preserved protected metadata (`.tmp/task13-final-controller-validation.json:1`, `.tmp/task13-final-proof-set.json:1`). The controller summary itself confirms the 8-bar/16-publication work caps, startup skip, one fresh close and baseline/BE capability split. Earlier mistaken RED interpretations are explicitly corrected in the report rather than represented as demonstrated bypasses.

## Issues

### Critical

None found.

### Important

**I1 — Validate the complete candidate configuration before durable adoption.**

`mt5/Include/AZ03/Controller.mqh:350`, `:374`, `:398`.

The confirmation checks validate current server mapping, a nonempty economics array and the anchor, then mark and commit the configuration. Only afterward does `ConfigureRuntime` initialize/restore its consumers. A first configuration with valid server rows but no NY rows passes the pre-commit `AZMapTime` call and fails `CAZStrategy::Init`; an unsupported/zero strategy tick also fails downstream initialization. That failure sets `m_poisoned=true` after the bad configuration is already authoritative. Further Apply calls are refused, and restart reloads the same confirmed configuration and fails Init at `Controller.mqh:327`. A mistaken local proposal therefore requires out-of-band journal intervention to recover.

Preflight the complete candidate against the feed/strategy/economics/restore contracts using staged objects before committing or replacing the functioning runtime. A rejected proposal must preserve the prior usable configuration and allow a later valid native confirmation. Preserve genuine journal-corruption failure behavior. Add focused native cases for an invalid first configuration and an invalid replacement, followed by successful correction and disk restart; existing cases confirm only valid configuration adoption (`ControllerCases.mqh:425`).

Focused outside-diff check: `Strategy.mqh:215` requires both mapping arrays and initializes strategy components; `H1Context.mqh:316` rejects unsupported/nonpositive ticks; `Clock.mqh:24` validates server mapping without requiring NY rows; `Feed.mqh:284` resets its configured checkpoint. These establish the failure after the new controller's commit, without assuming undocumented consumer behavior.

**I2 — Keep the telemetry heartbeat out of the full execution-state journal.**

`mt5/Include/AZ03/Controller.mqh:443`, `:65`, `:73`.

Every Timer calls `FlushStatus(error,true)`. The `heartbeat` argument bypasses the unchanged-status guard, copies the full authoritative state and unconditionally commits it. This occurs during quiet Observe operation as well as trading, so wall-clock heartbeat count alone grows the execution journal and its full-chain startup workload. The retained lifecycle artifact has 257 commits/35,649,854 bytes; an independent frame scan found a final full-state frame of 132,062 bytes. At one Timer per second, that frame size projects to **86,400 additional records and 11.41 GB/day**, before any trading growth. This is arithmetic from the fixture, not a production measurement.

The existing ruling permits proportional costs for necessary exact proof; it does not make these no-transition full-state appends necessary. Separate current telemetry/component observation times and snapshot freshness from execution-journal commits. Journal actual control, state, event and acknowledgement transitions; retain the owner heartbeat separately. Demonstrate that repeated idle Timer publication leaves the execution journal unchanged while snapshots remain detectably fresh, and retain the existing interruption/replay guarantees.

Focused outside-diff check: `Journal.mqh:176` serializes and durably appends the entire `AZState` for every Commit; `Journal.mqh:140` walks and validates the retained chain on Load. No compaction or truncation is proposed. The reported multi-second callback/restart limits remain separate release gates and do not eliminate this avoidable storage defect.

**I3 — Refresh management phase observations instead of reusing the pre-work clock.**

`mt5/Include/AZ03/Controller.mqh:267`, `:282`, `:287`, `:288`.

`utc` is mapped once before feed processing and reconciliation, then supplied unchanged to both managers. Reconcile can replace `m_account` with a newer native snapshot, and the bot phase plus another full reconciliation precede the manual call. Both managers take their own snapshot and require its mapped epoch to equal this old caller value. A one-second advance can therefore reject an otherwise eligible rejection before target processing; repeated slower passes can miss its entire 15-second window. This is a phase-input correctness problem even when the rejection remains fresh, separate from the maximum callback-latency release gate.

The manual path also requires its readiness reconciliation digest to equal the new snapshot exactly. Native snapshot digests include observation uptime, so integration must account for a new observation of unchanged material state rather than relying on the fixture broker's fixed timestamp. The current lifecycle assertion checks `AZManagementReady` directly (`ControllerCases.mqh:467`); it does not prove an actual controller-managed bot/manual opportunity across advancing native observations.

Align each manager invocation with its current independently reconciled material snapshot and mapped processing time, or derive the processing time inside the manager from its fresh native sample. Keep original rejection closes, acquired clock expiry, complete broker proof and the 15-second send guard unchanged. Add one controller integration fixture where native time/uptime advances during reconciliation and between phases while the rejection is still eligible; verify actual bot/manual processing and independent target progress.

Focused outside-diff check: `Management.mqh:112` rejects a mapped epoch unequal to `now_utc`; `ManualBE.mqh:13` requires the exact reconciliation digest and `ManualBE.mqh:88` rejects unequal mapped processing time; `Broker.mqh:85` includes server epoch and observation uptime in that digest, and `Broker.mqh:325` supplies fresh native observations. The new controller wiring must satisfy these existing contracts.

### Minor

**M1 — Add the persisted service watermark to the v1 checkpoint contract.**

`contracts/az03-native-v1.schema.json:7379`.

`controller_checkpoint` lists only pending bars, startup epoch and strategy cursor, with `additionalProperties:false`. It omits `service_sequence`, `service_digest`, `service_config_id` and `service_config_version`, which are now persisted in `Types.mqh:461` / `StateCodec.mqh:927` and declared in the independent inventory. A focused read-only call to the existing schema validator with those actual checkpoint members returns `controller_checkpoint: undeclared fields`. Binary persistence works, but the advertised JSON state contract rejects a complete projection and permits one that omits the accepted replay floor.

Add the four members with appropriate required/type rules and a focused schema compatibility test using the complete checkpoint shape. This does not require another native suite.

## Checks and evidence limits

- Inspected the saved current controller summary, final literal/protection audit indices and final five-suite validation index. Verified current controller source/artifact hashes and the actual EA compile identity directly; did not regenerate their results.
- Scanned the approved EA/Include source set for production request/network/wait calls. Only the two pre-existing `OrderSend` sites in `Broker.mqh:511` and `Broker.mqh:528` matched; no `WebRequest`, `SocketConnect` or `Sleep` call matched that set.
- Ran only the new focused checkpoint-schema compatibility probe and read-only hash/frame inspections. No compilation, suite, terminal lifecycle, account, network or credential action occurred.
- Additional named cross-cutting check: `Execution.mqh:236` updates protection-conflict snapshot evidence only when the observed SL/TP changes, so the new conflict-event comparison does not itself emit on every clock refresh. No finding there.
- The controller fixture's saved measurements remain 8,082.531 ms max Tick, 7,560.661 ms max startup Timer and 2.329 ms for the small six-event restart. The 35.65 MB lifecycle journal and the archived larger Tick-only timings remain disclosed. No hard wall-clock or working-scale claim is accepted.

## Assessment

**Task quality: Needs fixes.**

The transaction/publication design and retained native evidence are substantial, but configuration recovery, heartbeat storage and management phase handoff need correction before this integration can be trusted. Keep production Observe/DISARMED and the later release/forward gates intact while addressing I1–I3.
