# AZ03 operating clock implementation subplan — not approved for execution

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans
> after the existing independent-review and explicit-user-approval gate. The
> controller owns delegation; this subplan does not authorize extra agents.

**Goal:** Implement the reviewed historical-map/operating-lease separation, then
prove actual configuration coverage without implicit broker DST assumptions.

**Architecture:** Preserve the historical map and original migration projection.
Add a separately confirmed policy, two-source bounded lease and durable observed
coverage. Consumers use an explicit effective view; a service proof cannot
rewrite configuration or grant Live authority.

**Tech Stack:** MQL5 native controller/services/tests; Python typed codec and
read-only proof tooling; Windows PowerShell native harness.

**Spec:** `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md`.
The design is the review input. Apply reviewer decisions to both documents before
execution; no clock code step below is currently authorized. Separate Task D was
approved and implemented in `1fc2e3f`; its completed checks are recorded below.

## Global constraints

- USD1000 price risk based on original100k; costs additional.
- TP2.25/structuralSL/liquidityBE/regions/multiple positions/daily3%/floor90000/buffer200/aggregate guards unchanged.
- Preserve `AZClockMap`, `AZClockAppend` and `AZServiceClock` historical contracts.
- Preserve migration/consumed timestamps, original raw bars/flags and private evidence.
- No trade/SLTP/Telegram, attach/service start, AlgoTrading, migration commit, Live, shutdown, push or production file mutations.
- Never Astra. No subagents within this task.
- Existing ROUND11 baseline commit: `740935c900f54685d6fb1ba2023c5ecbccc8786b`.

## Review focus

1. Normal callback/HTTP latency can exceed the proposed3000ms observation gap;
   prove it records a gap rather than fabricates continuity.
2. A proposal valid at Stage can expire before Confirm; recheck actual quote.
3. Equal-offset endpoints do not prove a continuously covered M5/H1 span.
4. Frozen service/quote, EA-only restart and service-only restart cannot reset
   consumer monotonic freshness or gain permission with exposure.
5. Coalesced coverage needs retained preimages; a historical append must preserve
   old lineage proofs and all consumed mappings in one recoverable transaction.

### Task A: Freeze approved contracts and versioned codecs

**Files:** Modify `mt5/Include/AZ03/{Types,StateCodec,ServiceInputs}.mqh`,
`src/az03_native/{state_codec,replay_codec,service_contracts,control_pack}.py`;
tests `tests/test_az03_native_{state,service_contracts,control_pack}.py` and
`mt5/Tests/AZ03/{StateCases,ServiceCases}.mqh` (use existing suite fixture layout).

**Interfaces:** New structs, record formats and exact public signatures are defined
in the design's API section. Old `AZClockMap` bytes stay identical. Service
wrapper is `az03-service-v2`; acquisition source version is `az03-clock-lease-v1`.
State adds a complete, explicitly versioned optional trailer after migration;
old complete state has operating capability absent.

- [ ] Record independent findings and explicit user approval selecting the option,
  clock option and exposure-refresh rule. If not approved, stop here. Task D's
  separate approval is already recorded and does not approve the clock option.
- [ ] Write failing exact binary tests for v2 roundtrip and v1 rejection as lease
  evidence; state tests cover absent/complete/partial/unknown trailer and old-state
  exact re-encoding, with migration projection bytes unchanged.
- [ ] Run the three focused Python files; confirm the new cases fail for the
  missing contract, not environment errors.
- [ ] Define structs/codecs and explicit `clock_lease_policy` proposal payload;
  reject self-confirmation. Implement the trailer without weakening exact EOF
  checks on legacy payloads. Regenerate `StateCodec.mqh` with existing generator.
- [ ] Add exact encoders/decoders for I1 process/challenge fields and I2 proof
  record/payload/batch/head formats, plus I3 lineage/recovery/transition fields.
  Test digest exclusions, missing/partial wrapper refusal, sequence and array
  bounds; roundtrip actual retained preimages rather than substituting digests.
- [ ] Run focused Python tests and native state/services cases in an isolated
  harness only when its existing production-terminal environment guard permits.
- [ ] Commit only reviewed contract/codec files and tests after secret/diff check.

### Task B: Native independent acquisition and durable lease validation

**Files:** Create `mt5/Include/AZ03/OperatingClock.mqh`; modify
`mt5/Include/AZ03/Services/{ClockEvidence,Loop}.mqh`,
`mt5/Include/AZ03/{Controller,Panel}.mqh`; native cases in
`mt5/Tests/AZ03/{ClockMaintenanceCases,ServiceRuntimeCases,ControllerCases}.mqh`.

**Interfaces:** Implement `AZClockLeaseValidate`, `CAZClockRuntime.Init/Accept/Now`,
`IAZClockProofStore.ReadBatch/ReadArtifact`, `AZClockProofReplay`,
`AZClockCoverageAppend` and the new runtime-taking `AZServiceClock` overload
exactly as the approved spec. No caller-supplied `now_utc` is accepted.
`AZOperatingView`/`AZClockRecoveryStage` belong to Task C. Old historical-only
overload remains unchanged.

- [ ] Write native failing cases: two distinct sources/status/cache/3000ms HTTP/
  2000ms normalized skew; unique7200/10800 candidate matching confirmed policy;
 600-second half-open expiry;300-second renewal;60-second failure retry cannot
  extend original expiry; machine-clock jump and changed offset refuse.
- [ ] Add behavioral cases for quote freshness/3000ms sampling gap, duplicate tick
  no advancement, changed offset/repeated wall time, process restart and source
  interruption. Test actual dispatcher selection and HTTP call counts.
- [ ] Write I1 native cases with identical frozen frame+quote and advancing fake
  monotonic time:3000ms allowed/3001ms blocked and600000ms lease expiry; duplicate
  ingestion cannot reset age. Test EA-only restart/new challenge, service-only
  restart/new marker, marker race, old challenge echo and machine-clock jumps.
  Confirm/readiness/send-time each call the actual runtime freshness path.
- [ ] Write I2 replay cases with coalescing over3renewals and complete HTTP/quote/
  lease/step preimages; delete an interior batch/body, corrupt a quote and skip a
  sequence. Crash after batch/head/publication/controller commits; no capability
  before full replay or second consumption after restart. Test record/byte limits.
- [ ] Add controller cases where valid Stage expires before Confirm; pending
  order/position/native exposure and unresolved amendment deny policy/offset
  authorization; same-offset refresh with exposure leaves all old guards/map/
  configuration/risk bytes identical. Rejected proposals leave state identical.
- [ ] Implement acquisition with bound before/after quotes and monotonic anchors,
  one request per Step; process/challenge handshake and EA-local uptime freshness.
  Flush immutable proof records/head before publication; replay actual preimages,
  validate structural append, then atomically checkpoint before consumption.
  Preserve full-flat `clock_extension`; do not route refresh through that action.
- [ ] Run affected native suites through the normal isolated guard. If production
  MT5 is open, report the verification blocker; never close it automatically.
- [ ] Commit only after real native behavioral evidence, current-source validation
  and scoped lint/diff checks. Do not install or attach.

### Task C: Effective mapping, feed and evidence consumers

**Files:** Modify `mt5/Include/AZ03/{Feed,Strategy,Liquidity,Controller,Readiness,
Observe,BrokerSessionsDriver,Telemetry}.mqh` and inspect clock consumers in
`{Risk,Execution,Management,ManualBE,Migration}.mqh` for explicit operating-view
selection; modify `src/az03_native/{observe,broker_driver,broker_sessions,
service_contracts}.py`; tests in the existing matching native/Python suites.

**Interfaces:** `AZOperatingView(historical,lineages,effective,error)` preserves
each original lineage and reports uncovered/ambiguous spans. `AZClockRecoveryStage`
uses the exact I3 proposal/store/runtime signature to construct a pure candidate.
`AZServiceSnapshot`
still carries the original configured map plus separately bound operating proof.
Configuration comparisons never compare that map to the temporary effective view.

- [ ] Write failing native cases for both M5/H1 opens/closes/successor opens,
  an internal coverage hole despite equal endpoint offsets, developing H1 future
  close exemption, changed/repeated wall-time intervals and backward UTC.
- [ ] Add populated restart/torn-write cases: consume only after coverage commit;
  restore watermark/regions/attempts/proof sequence; restart invalidates old
  process anchor; no fresh pair retroactively fills an outage or re-enters a
  missed source-close decision. Segment512 exhaustion blocks without pruning.
- [ ] Add I3 successful full-flat restart-gap recovery after consumed operating
  M5/H1 bars; independently evidenced new history overlaps old coverage exactly.
  Confirm next generation/new digest while old proofs retain original bindings.
  Assert regions/attempts/watermark/collection and service sequence floor unchanged.
- [ ] Reject a conflicting earlier consumed interval even when the final watermark
  agrees. Test Stage-valid/Confirm-expired candidate and pending order refusal.
  Crash before/after transition-proof and controller commit; former state remains
  exact on refusal, new complete lineage restores after success, no old frame
  grants capability and no outage is inferred from matching endpoints.
- [ ] Implement explicit effective-view propagation while keeping historical
  configuration bytes and migration projection immutable. Audit every clock
  consumer listed above; no fallback to machine time or service TTL alone.
- [ ] Implement `clock_recovery`: stage/restore to locals, write immutable
  transition/preimages, revalidate fresh Confirm then commit map/policy/lineages/
  derived view together. Bare `clock_extension` with operating history refuses
  `clock_recovery_required`. Require subsequent matching frame above old service
  floor, fresh process challenge/pair, and full replay before new capability.
- [ ] Add Python evidence tests proving old source versions cannot certify new
  coverage, clock gaps disqualify affected Observe/broker days, economics expiry
  remains denied and signed/release authority is unchanged.
- [ ] Run affected focused Python and native suites; refresh proof registry only
  to actual assertion counts. Commit reviewed source/tests, never production files.

### Task D: Optional delivery — completed separately in `1fc2e3f`

**Files:** `mt5/Services/AZ03Network.mq5`,
`mt5/Include/AZ03/Services/Loop.mqh`, native service cases,
`tests/test_az03_native_service_s3.py`, `docs/az03-mql5-ea.md`.

**Interfaces:** enum `AZDeliveryMode`, default input `AZ_DELIVERY_DISABLED` and
mode as first `CAZServiceLoop.Configure` parameter, as specified in the design.
Controller reported explicit user approval of this isolated behavior on
2026-10-30. Independent final review approved spec and quality; controller validated
324native assertions/0failures against86current sources. Telegram remains off.
This Task1 worker makes no Task2 source changes.

- [x] Add native cases with pending outbox and absent credentials: zero
  Telegram transport configure/HTTP, credential read/reload, claim/ack and
  `Outbox.Next` calls; immutable outbox bytes through restart/config reload.
- [x] Require all callers to pass an explicit mode. Disabled skips delivery
  dependencies and reports disabled status while clock/calendar publish normally.
  Enabled preserves binding checks, claim/retry/ack and one-request-per-Step.
- [x] Native final324/0, Python67passed/3skipped and scoped Ruff/diff checks;
  commit `1fc2e3f`. Initial native RED was environment-refused, not behavioral
  evidence. Post-implementation sensitivity mutation produced324/2, followed by
  restored-source324/0. A passing fake transport grants no permission for a send.

### Task E: Coverage and operator handoff — real external gates

**Files:** A new immutable private setup version and redacted Task1 report; no
reuse/overwrite of the expired ROUND11 proposal or migration artifacts.

- [ ] Revalidate current-source proofs/build/runtime after all approved changes.
  Reuse unaffected evidence only under exact hash scope. Do not rerun old baseline
  suites merely to reproduce unchanged assertions.
- [ ] Require operator-resolved full-flat account; independently evidence actual
  bootstrap span, warmup, all required successors and migration watermark. Capture
  fresh economics/complete ledger and two UTC sources. If any interval cannot be
  proved, record a blocker and stop milestone A.
- [ ] Prepare an unconfirmed proposal only when coverage can still be valid at
  actual Confirm; independently decode every field/checksum. Do not call an
  expired proposal applicable. No date estimate overrides this gate.
- [ ] Controller handles separate installation/attachment/Review/Confirm and real
  runtime evidence gates under existing authorization; this subplan performs none.

Self-review: every design behavior has a contract or behavioral test owner above;
the full-flat/bootstrap/independent-review/user-approval gates remain explicit.
Clock task boxes remain unchecked because no operating-clock behavior has been
approved or implemented. Task D records only separately completed delivery work.
