# Task13 fix round1 requirements

Base reviewed HEAD:6e35b58ea28f9df563656921a655a5f392d1ea23. Original task-13-brief.md remains binding. This file contains the original reviewer I1-I3 verbatim below; task-13-review.md is the complete review. Fix all three Important findings, append fix report to task-13-report.md and commit only scoped files. No subagents. No production/deployment/account/network/credential actions. Never gpt-6-astra.

## Controller rulings and constraints

I2 does not conflict with prior exact-proof/performance ruling: no-op heartbeat is not an execution transition. Keep financial/control/event/acknowledgement transitions in the authoritative complete journal; separate telemetry freshness/publication sequencing/current observation times and owner heartbeat, without truncation/compaction, invented history or stale state overwrite. Add meaningful native idle Timer file-size/journal-sequence and fresh committed-snapshot/restart/interruption coverage. Preserve existing local publication guarantees.

I1 must leave invalid first/replacement proposal uncommitted and keep correction/restart possible. Stage complete feed/strategy/economics/restore validation without mutating functioning runtime on rejected proposal. Genuine corruption/ownership uncertainty retains failclosed behavior.

I3 must use current independently reconciled phase/target evidence and native processing time; metadata-only observation epoch/uptime refresh cannot manufacture a new broker transaction or permanently starve eligible bot/manual opportunities. Do not ignore material balance/position/order/SLTP/history changes, invent exact reconciliation, reconstruct sent tokens, widen original15second/source/clock expiry or relax manual consent/policy checks. Actual controller integration must prove both managers progress across advancing observations and phase order, not only AZManagementReady in isolation.

M1 is recorded as Minor/deferred, not an additional fix-loop gate. If I2's contract updates touch the checkpoint schema, synchronizing the four watermark fields plus focused actual-shape compatibility is appropriate in that same schema change; report whether addressed, with no separate optional feature dispatch.

## Covering verification

Use genuine native RED/GREEN for I1-I3 and focused offline tests. Relevant files: mt5/Tests/AZ03/ControllerCases.mqh; tests/test_az03_native_controller.py; tests/test_az03_native_contracts.py. Run management/execution/state/readiness-risk native regression only as actual amended contracts require; preserve all source-bound proof identities and runner guards. No whole Python/pure signal/full replay reruns. Keep bounded600sec controller deadline; any unavoidable task/test architecture conflict needs context, no blind increase. Preserve newline conventions. Append exact commands/output/proofs/self-review/fix scope to existing report; no completion claim until evidence, then return commit+short results.

## Reviewer Important findings (verbatim)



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

