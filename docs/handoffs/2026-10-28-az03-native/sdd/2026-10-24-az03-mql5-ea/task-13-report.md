# Task13 implementation report

Worktree: `C:\Dev\indicators\.worktrees\az03-native`.
Branch: `feature/az03-native-mql5`; task base
`dec6ccc873e8411de56e5b1ebfb54ea0ba920039`.

Status: Task13 implementation and scoped verification complete; pending parent
independent review. Production release remains blocked. Commit is recorded
below.

## Scope and safety

Only Task13 EA lifecycle, controls, local service input and publication are
implemented. Production execution remains disarmed; native Request Live is
stored but cannot manufacture the later cutover/release capability. Fixture
activation injection is restricted to protected `AZ03-Test/` Strategy Tester
execution. The actual EA is separately compiled, never installed or attached
to the user terminal. No account order, deployment, companion service/dashboard,
Task14/15, research, Pine or frozen database/reference change is authorized or
performed.

The authoritative frozen121file manifest is
`.tmp/az03-native-reference-final/manifest.json`, SHA256
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
The current implementation consumes the reviewed Task12 shared-state API.

## Implementation

- `AZ03.mq5` provides the real native callbacks. Controller owns feed,
  strategy, executor, bot/manual managers and one authoritative mutable state.
  Staged state replaces the shared root only after Commit+Stamp. Native
  transaction callbacks mark reconciliation dirty; history is authoritative.
- Controller retries are throttled250ms and advance at most8 queued M5 closes
  per pass. The persistent feed backlog and strategy cursor survive restart.
  Startup/backfill cannot send entries or replay old management rejection.
  Entry and BE retain their original15second close windows.
- The panel stages and confirms mode/pause/configuration/baseline/consent/
  release actions, with60second confirmation expiry and fresh account check.
  Typed local files propose evidence; they cannot self-confirm or activate
  production. No close/partial-close/market-entry shortcut exists.
- Local service inputs use a bounded, typed, checksummed committed wrapper.
  No HTTP, Telegram, Python or dashboard dependency exists in EA callbacks.
  Service refresh occurs only on Timer and does not occur in Tick.
- Events join the same journal transaction as requests and broker proof,
  including internal executor reconciliation and manual confirmations with no
  transient returned event. Confirmed native deal IDs/reason/cash/milliseconds
  are retained. SLTP uses explicit native-observation provenance without an
  invented deal or deal time. Initial operational events may have null
  ticket/UTC and retain broker time basis.
- Immutable numbered outbox files and commit markers publish durable pending
  events. Timer pumps at most16 records before journal acknowledgement.
  Append-before-ack replay verifies identity without duplication. Torn stream
  tails are archived and rebuilt only from a proven committed outbox prefix;
  interior corruption or lost acknowledged proof is not reset.
- Snapshot body and separate marker bind schema, sequence and exact UTF8
  SHA256. Native IDs remain strings. The snapshot carries build/reference,
  binding, mode, components, source clocks, account inventory and management.

## TDD and diagnostic record

Python commands use `C:\Dev\indicators\.venv\Scripts\python.exe` and
`PYTHONPATH=src;tests;scripts`. Every native command uses:

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite controller -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json
```

The private binding is never printed or committed. A first mistaken invocation
used a nonexistent root binding path and failed before native execution; it
was not RED or GREEN evidence.

Initial native RED was accepted by the native validator (`accepted:true`)
with the deliberately failing durable-publication assertion, and propagated
one failure. Initial Python RED was two failures: undeclared
`service_snapshot` and missing `read_committed_snapshot`; implementation
then passed the focused4 tests with2 opt-in skips.

`f552830a0b654da0aa65eb45ab3cfd33`: actual EA and harness MetaEditor
compiles0errors0warnings;52 assertions/10 failures. Parent independently
confirmed exact source/artifact closure, `validate_ea_compile=True` and
unchanged protected metadata. This was genuine assertion RED, not a provenance
defect. Internal batch transactional fills, disk-before-outbox, partial marker,
duplicate publication, exact history-only full exit, manual confirmation and
early no-clock events passed.

`3fc1a32e5e95486bb08fd42a5a7945e5`:52/10 diagnostic repeat. Startup failed
at `strategy_input`. Independent stdlib journal decoding found fixture M5
binding symbols were null; native production reads supply them. Fixture bars
were corrected to NAS100. No strategy rule was relaxed.

`474e688028d844d1a86c5b2aa07a5dc0`: actual EA and harness0/0 compile;
old55second runtime timeout, no summary. It is rejected prerequisite evidence,
not GREEN. At interruption the literal journal had114 committed states,
104 processed M5 closes,120 pending events and17,431,714bytes. The timeout
established that an8bar work cap did not imply short callback latency.

Torn-tail diagnosis: first event line exactly matched its immutable outbox;
the first6 commit markers verified and the deliberately missing seventh did
not. Recovery preserved the torn file but zero-length `FileWriteArray` made
the newly created empty derived file report failure before rebuilding. The
minimal fix skips the zero-length write while still flushing the file.

`09d921cf2e4949eda6a88039aa44874c`: controller-only timeout increased
to240seconds;52 assertions/1 genuine failure. Torn-tail rebuilding and every
startup/fresh-close/empty-rate/service-isolation assertion passed. The
remaining baseline split failed because its long-running fake account retained
an old observation uptime (`snapshot_invalid` in literal committed components).
Fixture snapshots now refresh their native observation uptime, and the
missing-baseline case carries actual complete ledger/position exposure across
midnight. This run took about206seconds, max measured Tick callback
7211.612ms; the small six-event journal restart measurement was1.933ms.
The lifecycle journal contained227 commits/41,612,708bytes. Registry still
held the initial RED3/1 expectation, so generic acceptance was also false.

Focused Python regression before receipt/proof tightening:

```text
pytest tests/test_az03_native_contracts.py tests/test_az03_native_state.py
       tests/test_az03_native_execution.py tests/test_az03_native_management.py
       tests/test_az03_native_runner.py -q
66 passed, 6 skipped in3.76s
```

Receipt/proof RED:

```text
pytest tests/test_az03_native_controller.py -q
2 failed, 2 passed, 1 skipped in0.12s
```

Failures were `test_entry_result_wire_retains_ambiguous_native_receipt`
(undeclared durable receipt members), and
`test_operational_and_sltp_observation_events_cannot_claim_native_deals`
(explicit native proof could omit identities or add a fabricated SLTP deal).

`50bb48ee96c04aeea94fd9de7cd041a6`:240second cutoff, no summary;
rejected runtime prerequisite, not GREEN. Its nonce-specific early assertion
lines show RED for unmapped snapshot time, absent automatic flat baseline,
incorrect official method and absent durable ambiguous receipt. Startup200
passed at16:07:03 local before cutoff. Older unrelated lines in reused native
journals are not counted as this invocation's failures.

Receipt fields were added explicitly to the independent state inventory,
then codec/vectors were regenerated. Actual native result retcode/comment/
order/deal/request IDs persist even when Send returnsfalse; status remains
unknown until independent broker proof. Explicit native-deal/SLTP schemas
now require their actual identity/basis; operational events cannot borrow
those identities. Focused contracts/controller/state/execution Python run:
`60 passed, 4 skipped in1.34s`.

`8c0aeaccffcd4dda915d0d817b9a8162`:600second controller-only deadline;
70 assertions/2 genuine failures. All previous baseline, receipt, time,
publication and lifecycle assertions passed, including eligible BE with a
missing exposed-midnight baseline. The two REDs are
`stale_caller_time_cannot_extend_actual_send_deadline` and
`order_check_delay_crossing15seconds_is_definitive_no_send`. The separate
actual-send-at15seconds control passed. Max measured callback17415.641ms;
the small publication journal restart measurement was2.444ms. Registry was
still the historical initial RED3/1, so no accepted GREEN is claimed.

Correction to the interpretation of that run: the stale-caller assertion
was defective. Existing `AZAdmission` already checks the actual native sample
and rejects source+16 before any intent/attempt is created. The implementation
never demonstrated a stale caller bypass of that pre-admission guard. That
assertion was corrected to require no intent and no attempt. The separate
OrderCheck delay and later conversion delay are distinct boundary cases.
The earlier blanket claim that amendment paths were fully guarded was also
incorrect: both bot and manual paths converted BE costs after their final
guarded sample. The concrete conversion RED and correction follow below.

`aac5f847b5214fd8be4e57fa88233487`:78/5; included the wrong
pre-admission expectation, reconnect-cutoff/binding defects and two fixture
histories below the feed's200/100 minimum. Fixture history and bootstrap were
corrected without changing strategy or broker binding requirements.

`e7e1aec254e5449c813a6236d5fa30c1`: actual EA/harness0/0 compile;
87 assertions/8 failures. Only nonce-specific16:34:17..16:40:44 journal
lines count: final native conversion crossed entry source+15 and actually
called fixture Send; six independent clock-consumer cases and exact clock
expiry also failed. Bootstrap/baseline/receipt/publication/lifecycle passed.
The source+16 pre-admission case correctly left no intent or attempt. The
literal9730 journal recorded the late conversion's unknown sent receipt.
Max Tick-only callback17567.917ms; six-event restart1.970ms. Earlier bootstrap
failures in the reused journal belong to the preceding nonce, not this run.

`ff475de41f0345b7aad67c0e435c6d51`: genuine management RED, harness
compile0/0,403 assertions/4 failures. Final BE conversion advanced the native
fixture account/quote/history from rejection+14 to+16 after OrderCheck. Bot,
manual and both phase orderings each actually sent late. This proves the
amendment boundary defect without inferring it from caller time.

`78306b3b64764ddf9bd8d75305e23e75`: management GREEN accepted:true,
403/0. A final fresh native sample after all explicit conversions now checks
original source-close expiry, independent live-clock expiry, exact material
state and owner/journal sequence. Definitively unsent requests retain their
attempt/intent or manual amendment as cancelled. Actual sends remain unknown
until broker proof; no sent request is relabelled or retried.

Live clock consumption now requires the trusted independent source/version,
acquisition ID, exact confirmed binding/configuration and exact serialized map,
with original acquisition observed/expiry epochs and a maximum600second TTL.
Calendar production cannot refresh that TTL. Absent/stale/wrong-source/map/
configuration proof forces effective Observe and blocks entry/BE; historical
mapping remains available only for read-only broker-event lineage. Current
operational events and snapshots retain null UTC/broker basis without current
proof. Network acquisition remains a separate, unimplemented companion task.

A direct independent read of retained e7 snapshots failed the new aggregate
risk/headroom assertion because those fields were absent. Snapshots now expose
remaining price loss, future cost reserve, unresolved entry reserve and
separate daily/total/margin headroom; missing valuation/baseline stays null.
Unexplained external SLTP changes now emit a durable ticket-specific blocked
observation with actual/expected values; no synthetic deal is created.

`266fcfc3c52047c8b8a3770936d7b207`: compile-only fixture error from
reserved MQL identifier `input`; corrected to a normal local identifier. This
is neither native assertion RED nor GREEN. The next controller invocation
interleaves real Timer publication with the same200bar startup, preserving
all prior Tick-only stress artifacts and the8feed/16publication work caps.

`a36fe5a2876e429e8d2c9d489976f8a2`: actual EA/harness0/0 compile,
107/1. All deadline/bootstrap/local-input/confirmation/publication/risk/
protection/lifecycle controls passed. The only failure was valid-clock
adoption: the fixture's `Sleep(1001)` advanced simulated Tester time without
crossing the actual `GetTickCount64` service throttle. Thus its passing
invalid-clock cases alone were insufficient coverage of each intended payload.
The final fixture crosses actual monotonic time, proves each load using the
load counter and accepted exact digest/sequence, and checks the precise
component reason. Production throttling was not relaxed. Clock cases isolate
clock readiness with unavailable rates; lifecycle independently proves the
valid-clock/missing-baseline BE split using the full feed.

Its interleaved startup processed the same200bars with14 explicit Tick calls
and13 Timer calls (each Timer may call Tick); max feed work8/publication16,
max measured Tick9428.368ms/Timer8126.979ms, small-journal restart2.263ms,
Tester runtime273.875s. Prior Tick-only artifacts remain unchanged and still
represent delayed-publication backlog risk.

Self-review found that rejecting a service payload could clear the runtime
sequence watermark. Accepted envelope sequence/digest and confirmed
configuration ID/version now commit in the authoritative checkpoint before
capability adoption. Corrupt/future/wrong-bound/differing same-sequence input
cannot advance or reset the floor; lower sequences are rejected across a
literal disk restart. An identical replay retains original acquisition epochs
and expiry. Only a native-confirmed configuration ID/version transition opens
a new sequence scope, recorded in the same durable control transaction.
The independent literal field inventory was explicitly updated; production
codec and nested vectors were regenerated and covered by focused state checks.

## Measurement limits and deferred release gate

Controller work units are capped; synchronous native complete-history scans,
all-position reconciliation and whole-state hashing/serialization remain
proportional to retained data. No hard wall-clock callback bound is claimed.
The measured multi-second fixture callbacks are a material production-release
blocker, not evidence of15second live arrival performance. This task preserves
complete anchored proof and fresh-close admission instead of silently truncating
history. A later reviewed scale/arrival gate must address that cost before
activation. Tester fixtures are neither connected-terminal forward proof nor
independent broker-timezone/market-data certification.

## Final verification and self-review

Final native source freeze passed five focused suites; all current61source
hashes match across these retained proofs. Each compilation has0errors and
0warnings, each saved-evidence validator returns accepted:true. No pure
signal/full replay or full Python suite was rerun.

| Suite | Assertions/failures | Exact retained nonce |
|---|---:|---|
| controller |119/0|`6a5e70bdae3549aebc531ba35800b358`|
| state |75/0|`addfd7c41a9b465b97868f9ce89697bb`|
| execution |197/0|`72307fcd769e41d7be95f1cf672f4fae`|
| management |403/0|`005af12adb824c5abfe02e3db24f72bf`|
| risk |110/0|`ecbaefb7b1c240bfa310abda2b88f8bf`|

Total904 assertions/0failures. Each provenance is
`.tmp/az03-native-tests/<nonce>/provenance.json`. Native commands used the
same guarded command above with the listed `-Suite`; native invocations were
sequential. The controller suite exercises changed event encoders and an
independent Python schema/marker oracle verifies the saved native output, so
no additional Wire-only native rerun was required.

The actual EA compilation is distinct from the harness and binds:

- 61 source closure/build SHA256
 `892caf312e1407032df6a761283e472397de3d2561643d93cb0131dc87bc03e0`;
- actual EA binary SHA256
 `c0c22a07ac1271aa5c764cc094b47bb09ebe12d56a122426a32318ee13532444`;
- harness binary SHA256
 `7f9127d3e6afd912b0fe5491ba15df27641e909cff784d1f058c200dc993996c`;
- unchanged frozen reference manifest SHA256
 `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

`validate_ea_compile` and the independent stdlib literal journal decoder both
pass. The oracle checks full framing/sequence/hash/member inventory, immutable
outbox records and markers, exact native event schemas, snapshot commit hashes,
service watermark monotonicity by confirmed configuration scope, persisted
baselines, ambiguous receipt and definitive no-send attempts. Magic9724 has
no intent/attempt;9725/9730 each retain one cancelled intent/attempt and no send
receipt. It also checks364USD combined native position price/future risk in the
publication fixture, and independent daily/total headroom arithmetic.
Audit artifacts: `.tmp/task13-final-literal-audit.json` and
`.tmp/task13-final-proof-set.json`. A separate independent stdlib decode of
all four delayed-conversion management journals (magic9920..9923) verifies
original bot/manual SL, TP, volume, ATR, tick and reserve policy are preserved,
with exactly one definitively cancelled amendment per case. Evidence:
`.tmp/task13-final-management-literal-audit.json`. Parent independently validated the current
controller proof in `.tmp/task13-controller-proof.json`: accepted119/0,
61current source hashes, exact closure/binary/reference, equal protected
metadata and zero private agents remaining. No guarded native invocation remains.

Final controller Tester runtime260.986s (below unchanged600s deadline).
The same200bar startup used14 explicit Tick calls plus13 Timer calls; each
Timer can call Tick. Max observed feed work8/publication16; max measured Tick
8082.531ms, startup Timer7560.661ms; small six-event journal restart2.329ms.
The lifecycle journal has257commits/35,649,854bytes,236events and3pending
publication records at shutdown. This is a finite fixture envelope, not a
hard bound or a working-scale release gate. Earlier Tick-only17567.917ms and
other archived measurements remain valid delayed-publication stress evidence.

Final focused command:

```text
pytest tests/test_az03_native_controller.py tests/test_az03_native_contracts.py
       tests/test_az03_native_state.py tests/test_az03_native_execution.py
       tests/test_az03_native_management.py tests/test_az03_native_runner.py -q
71 passed,7 skipped in4.01s
```

The seven native opt-in tests remain skipped in that offline command; they
are not counted as additional native runs. Scoped Ruff passes for changed
Python files, and `git diff --check` passes. Production OrderSend references
remain only the two pre-existing adapter sites in `Broker.mqh`; no EA/Include
network API call was found. No source, account, deployment, research, Pine,
frozen data/reference or companion-service work was added after this freeze.

Residual limits for independent review: synchronous O(history)/O(positions)
work and full-state serialization remain material latency/storage costs;
real connected-terminal/two-day forward observations and the trusted release
producer remain external later gates. Snapshot callback timing is Tick timing;
full startup Timer time is measured separately in native summary. Tests prove
native fixture/persistence behavior, not market clock truth or production
execution readiness. No additional optional behavior was implemented after
the service-watermark self-review correction.

Commit: `6e35b58ea28f9df563656921a655a5f392d1ea23`
`feat: integrate native AZ03 observe runtime controls and telemetry`.
Exactly28Task13 files were explicitly staged. Worktree is clean; ignored
report/audit evidence remains available at the paths above.


## Task13 fix round1/5 ? 2026-10-27

Reviewed base: `6e35b58ea28f9df563656921a655a5f392d1ea23`.
Scope is reviewer I1?I3 only, plus M1 synchronized in I2's schema change.
Production remains Observe/DISARMED. No account orders, user-terminal control,
installation/attachment/deployment, network/credential work, research, replay,
Pine, frozen input or state-codec/layout change was performed. The controller
runner deadline remains600seconds; no guard, timeout or protected namespace
was weakened. No subagent was used in this fix round.

I1 now validates the candidate using staged native broker/feed/strategy objects
before durable adoption or active-runtime mutation. It checks all current bound
economics, duplicate/primary symbols, complete strategy clocks/tick initialization
and feed/strategy restoration. Invalid first and replacement proposals remain
uncommitted; prior runtime, correction and literal disk restart stay usable.
Genuine journal/ownership failures still fail closed.

I2 removes the unconditional Timer full-state append. Feed checkpoint comparison
ignores only last_server_epoch when deciding whether a real transition occurred;
any commit still contains the complete original checkpoint. Current component
observations come from volatile health. Owner heartbeat remains separate.
Snapshots bind owner_generation/publication_sequence in both exact body and
commit marker, include local published_uptime_msc, and increase the publication
counter even across a failed attempt. Central schema/docs and Python reader
reject mixed publication identity, replay/regression, journal rollback, binding
change and same-generation uptime regression. Monitor freshness is more than
10seconds without identity progress measured by reader-local receipt time;
local uptime is not certified UTC. Outbox/event markers remain unchanged.

I3 adds exact independently reconciled manager phase/adoption inputs while
preserving direct Process/Adopt APIs and their existing checks. Controller derives
processing time from the exact receipt, refreshes readiness between phases and
retains executor errors. A narrow volatile executor receipt serial advances only
at the existing complete native reconciliation assignment after OwnHistory,
full state reconciliation and durable commit. Early/partial failures cannot
requalify an old receipt. Later readiness/target failure does not erase acquired
native broker proof; independent refreshed readiness and all unknown/material
quarantine guards still apply. No normalization creates a receipt or sent token.
Executor final native samples and original15second/source/clock/consent/policy
checks are unchanged.

M1 is addressed: controller_checkpoint requires service_sequence, service_digest,
service_config_id and service_config_version. Focused complete checkpoint shape
and saved empty-queue checkpoint projections are checked independently.

### RED chronology and corrections

All native invocations used exactly:

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite controller -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json
```

The private binding contents were never printed or committed.

- `f1b0016b378f4032b9001e676534c4d2`, session97694: native144/14. I1 invalid
  adoption/correction/restart and I2 idle heartbeat cases demonstrated RED.
  Initial I3 seeding passed but its completed rejection never reached either
  manager: a following developing M5 bar was missing. Those four I3 failures
  are fixture defects, not genuine phase RED. Retained literal journals show
  last close1767666600 before startup1767666899 and no bot/manual components.
  Runner rejected provenance because protected terminal.ini and Position Sizer
  NAS100 Ini.dat timestamps changed at unchanged sizes. Preserve rejected.json,
  protected-metadata-delta.json, native-journal.log and state/ under that nonce.
- `7056e77a77bd48e4a3d96b4421dcadc1`, session62430: I1/I2 implementation plus
  corrected I3 fixture produced native150/4. Both completed-phase controls passed
  and literal journals show close1767666900 after startup1767666899; bot_be is
  management_clock_or_snapshot and manual_be is manual_clock_mismatch in both
  inventory orders, with zero protection sends. These are genuine I3 RED.
  Runner again rejected protected terminal.ini same-size timestamp change only.
- `669ebe7bfe5e40c3ae75198797d4106e`, session49558: native158/6 after the first
  receipt API implementation. Adopt success with advancing uptime, stale consent
  and changed-selection refusal passed in both orders. Added settled&&ready gate
  was too strong: full native proof had been acquired, then old feed-readiness
  returned input_evidence_missing_or_stale. Both managers were gated out. This
  is a new integration failure from this fix attempt, not a successful I3 GREEN.
  Runner also rejected protected metadata. The following source change adds the
  explicit complete-receipt stage serial and its focused controls; this is not
  an unchanged retry of external interference.

Controller rulings explicitly authorized the same exact receipt helper for
existing Apply(adopt), retaining all60second/full tuple/policy/ATR/feed/owner/
material/clock checks, and the later narrow complete-receipt serial with early/
partial and late-readiness controls. Execution regression is consequently
required; no binary state layout change is needed.

Offline first RED was2failed/5passed/1skipped in0.19s for missing snapshot
identity and omitted checkpoint watermark. A focused uptime regression control
then demonstrated1failed/6passed/1skipped in0.17s before its correction.
Final focused offline command (after current source/contract changes):

```powershell
$env:PYTHONPATH='src;tests;scripts'
& 'C:\Dev\indicators\.venv\Scripts\python.exe' -m pytest tests/test_az03_native_controller.py tests/test_az03_native_contracts.py tests/test_az03_native_management.py -q
# 58 passed,3 skipped in1.66s
& 'C:\Dev\indicators\.venv\Scripts\python.exe' -m ruff check src/az03_native/contracts.py tests/test_az03_native_controller.py
# All checks passed!
git diff --check
# exit0
```

An earlier relevant interface/runner check also passed71/6skipped in4.33s;
it included execution and runner offline contracts, not whole Python, signal,
financial or replay suites. Native opt-in skips are not extra native executions.

### Current final verification

Final corrected controller invocation `8dbb335ddfac434fb60fc71c31a6ab50`, session76628,
is pending at this report checkpoint. Expected165 assertions. Native source
is frozen while it runs. Management403 and execution197 are the remaining
changed-interface regressions; state/risk/pure strategy suites are not being
repeated automatically. Exact raw outcomes, acceptance/guard status, source/EA/
reference hashes, literal audit and commit will be appended below.


## STOP CHECKPOINT — 2026-10-28 Asia/Bangkok

User explicitly requested STOP, commit/push all WIP and portable device handoff.
No agents or native terminal/compiler processes remain active at checkpoint.
Implementation is STOPPED, not complete. Do not resume without a user continuation.
Core1-12 complete;9tasks remain:13,S1-S3,M1-M3,14,15. Task13 fixround1/5 source
is checkpointed, not independently re-reviewed. Final controller8dbb335ddfac434fb60fc71c31a6ab50
completed165assertions/0failures, accepted runner evidence. Controller validated
saved proof against CURRENT61source hashes/artifacts (no new native invocation).
Execution197 and management403 covering current fix remain NOT RUN; fix report
closure and scoped re-review from6e35b58 remain pending. Historical proofs do not
cover current changed Execution/Management/ManualBE. No Task13completion/S1dispatch.
See docs/handoffs/2026-10-28-az03-native/README.md and verification-summary.json.
Portable sdd Markdown and exact121file frozen reference archive are tracked there;
raw native artifacts, market DBs, account state and credentials are NOT transferred.
Legacy checkout saved separately at1752926ccf8e01b218ecf763566dfc7f761f0f1d.
No Live activation/installation/cutover/account writes/research performed at stop.
