# Task 12 independent review

Reviewed HEAD: `443d9780779664d8bfd0a823a5b942c687be1294`.
Base: `9307147e92249357e25dfbca657d64c19b49cb70`.
Worktree: `C:/Dev/indicators/.worktrees/az03-native`.
Date: 2026-10-27.

## Verdicts

- **Spec compliance: CHANGES REQUIRED.** One Important blocker prevents independently eligible later tickets from receiving BE on the same confirming close after an earlier ticket sends successfully.
- **Task quality: CHANGES REQUIRED.** The native evidence is authentic and current-source bound, but its two-ticket controls miss the successful-first-ticket case. There is also one Minor structured-error defect.
- **Critical: 0. Important: 1. Minor: 1.** Approval is withheld for I1. No implementation changes were made during this review.

## Findings

### I1 — Important: an earlier successful BE request consumes later tickets' unsent confirming close

Locations: `mt5/Include/AZ03/Management.mqh:45`, `:57`, `:133`, `:136`, `:139`; `mt5/Include/AZ03/ManualBE.mqh:127`, `:128`, `:129`, `:131`, `:134`; `mt5/Include/AZ03/Execution.mqh:25`, `:236`, `:253`, `:428`, `:445`, `:455`, `:477`.

Both managers commit a ticket's latest `managed_close` before asking the executor to amend it. The executor deliberately leaves every actual send acceptance-unknown until a separate reconciliation. This interaction loses an eligible later ticket's opportunity even when that uncertainty resolves immediately and the original close remains within its 15-second window.

Concrete static trace, with two otherwise valid tickets eligible on close C:

1. Ticket A walks C, commits its management state, then sends its SLTP. The bot intent remains `unknown` (`Execution.mqh:236`–`:253`); the manual record likewise remains `unknown` (`:455`–`:477`). There is no post-send reconciliation inside either submission function.
2. The same manager loop continues to ticket B. `AZBEWalk` sets `managed_close=C` and returns a fresh proposal (`Management.mqh:57`–`:59`). Bot management publishes that state at `:133`–`:136`; manual management publishes `managed_close=C` and `amendment_close=C` at `ManualBE.mqh:129`–`:131`.
3. B has not sent anything. Nevertheless, `Amend` rejects the account-wide unknown at `Execution.mqh:428` before its internal reconciliation. `SubmitManual` rejects it at `:445`. B's management close has already been durably consumed.
4. The controller explicitly reconciles A and calls the manager again at C+1 second. `AZBEWalk` initializes output SL to zero and skips C because `C <= managed_close` (`Management.mqh:38`, `:45`). Bot management therefore does not call `Amend`; manual management returns at `ManualBE.mqh:128`. B never receives this otherwise valid BE. The remaining `be_armed`/`be_signal_close` or `amendment_close` fields are not consumed by these manager retry paths.

This affects two bot tickets and two explicitly adopted manual tickets. It occurs even with immediate simulated broker acceptance because the durable unknown is intentionally not cleared by the Send return. It is not a request to bypass the unresolved-send guard: waiting while a send is uncertain is correct. The defect is consuming B's **unsent** decision before waiting, then making that decision unreachable after reconciliation while it is still fresh. It introduces a de facto first-ticket preference for a shared confirming close, contrary to independent per-position management in approved spec §8 and Task 12's multi-position contract.

The retained controls do not cover this sequence. `AZManagementBotCases` gives only one ticket an eligible original risk/ATR state. `AZManagementIndependentBotCase` invalidates the first ticket's policy before the later ticket succeeds (`ManagementCases.mqh:115`–`:122`). Manual mode31 also invalidates the first policy (`:204`–`:210`, `:249`–`:253`). Those verify a failed first target without a preceding actual send; they do not exercise the unresolved amendment created by a successful first target.

Required correction: retain a provable unsent eligible decision, or defer advancing later tickets while a previous request needs reconciliation, so a still-fresh independent decision can be evaluated once execution is resolved. Preserve all existing freshness, original-policy, target conversion, ownership, journal-before-send and no-resend guarantees. Do not restore a capability for any actually sent unknown request.

Required focused coverage: two eligible bot tickets and two eligible adopted manual tickets; A sends once, B waits without losing C, A reconciles before C+15 seconds, then B sends exactly once. Also prove that unresolved A continues to block B, that B expires after C+15 seconds, and that A is never resent. No new strategy parameters or relaxed guards are needed. The static path establishes this defect; this review did not rerun native suites.

### M1 — Minor: new fail-closed branches can return false without a structured reason

Locations: `mt5/Include/AZ03/ManualBE.mqh:90`; `mt5/Include/AZ03/Execution.mqh:222`.

- A valid snapshot and successful time mapping followed by `utc != now_utc` returns false from manual `Process` without setting `AZError`. With a fresh error object, the caller receives no code or message.
- The bot amendment check short-circuits on `live.spec.tick_size != p.original_tick_size` and returns false without setting an error. The earlier successful `Rebind` clears the error. A target tick change between management's original snapshot and the executor's fresh snapshot can therefore produce an empty `be_blocked_` event instead of a reason.

Both paths deny the request, so this is not an unsafe-send issue. It violates the plan's explicit bool-plus-`AZError` contract and weakens the required explanation of operational blocks. Give these predicates explicit error codes and preserve those codes through aggregate reporting. Focused checks should assert both false and a nonempty specific error for each branch.

## Scope and method

Read `task-12-brief.md` first, then `task-12-handoff.md`, `task-12-review-focus.md` and the implementer's `task-12-report.md`. Checked approved design §§7–9 and the main plan's Global Constraints. Read the frozen `management.py:be_stop`, the runtime cost/walk path, and the manual selection/adoption/manage/amend reference.

Read the entire prepared 3,899-line diff in bounded chunks. Its exact byte length is 214,339 and SHA256 is `6cde7a50cf475eac0ed07bdd1e1717772e7bfab7cfc5debf2c16bc3c39f00631`. It contains the stated 21 implementation/test/contract files. Git ranges were not regenerated. Existing files' newline conventions independently match their base bytes; no newline-convention changes were found.

Review was limited to Task 12 additions and changed execution/readiness/broker/persistence interfaces. Untouched strategy and execution core were read only where needed to understand a changed caller or guard. No source/index/branch mutation, test suite execution, native rerun, account API, terminal control, network/Telegram action or subagent was used. Only this review file was written. Python verification disabled bytecode writes.

## Compliance checks

| Requirement | Result and line evidence |
|---|---|
| Frozen pure liquidity BE | Matches the inspected reference: previous earned flag controls the proposal; earned requires strictly greater than1R; six previous contiguous M5 bars; tick sweep; opposite body at least0.25 original ATR; improving outward-rounded stop. `Management.mqh:5`–`:33`. Seventeen actual native reference-vector assertions passed. |
| SELL semantics | Earned uses bid close plus closing spread; rejection geometry and final pure distance retain bid OHLC. `Management.mqh:12`–`:31`. Historical missing SELL spread blocks explicitly, and the latest close uses live spread (`:47`–`:51`). Native ask-equality/next-tick, bid-distance, historical-spread and short cost-level controls passed. |
| Formation clocks and downtime | Bot containing-fill bar follows close-time cutoff; manual walk additionally skips bars opening before adoption (`Management.mqh:45`; `ManualBE.mqh:125`, `:127`). Earlier downtime bars can reconstruct earned state, but only the latest close within15 seconds proposes (`Management.mqh:55`–`:59`). Actual native containing-bar and downtime/no-replay assertions passed. I1 separately concerns a fresh unsent later target. |
| Independent original state | Original entry/SL/ATR/tick/policy remain per ticket (`Types.mqh:329`–`:336`; `Execution.mqh:375`–`:390`). No position-count cap was added. Distinct risk/ATR native controls passed. Same-close multiple eligible targets remain blocked by I1. |
| Explicit original BE reserve | `AZBEPolicy` has binding, ID, source, version and explicit optional reserve. The prepared entry intent captures it before send (`Execution.mqh:94`); new position state takes only that saved intent policy (`:377`–`:379`). `SetBEPolicy` does not refresh existing positions. All four original-policy/change/restart controls actually passed. No production10USD or0USD reserve default was introduced. |
| Current native cost conversion | Preserves `(max(0,-swap)/lots + original reserve) / current native money-per-price-unit`. Uses a strictly adverse native one-price-unit/tick probe and validates representable distance/sign; no NAS value substitutes for missing conversion (`Readiness.mqh:153`–`:174`). The exact cost-aware stop is recomputed after OrderCheck for bot and manual requests (`Execution.mqh:246`–`:251`, `:472`–`:475`). Literal bot1010/manual1012 assertions passed, as did the changed-conversion control. |
| Component readiness | Common binding, ownership, input/time/calendar, broker permissions and execution uncertainty remain guards. Daily baseline and entry-economics expiry do not blanket-block BE. Actual manual Observe, AlgoTrading-off, news and expired-entry-evidence controls passed. Pause-entry gating belongs to the Task13 controller; it must keep management request capability enabled while gating only entries. |
| Explicit manual consent | Exact account/symbol/ticket/stable identifier/original native magic/direction/lot/entry/current SL/TP selection; separately confirmed initial SL; age0–60seconds; fifteen completed contiguous bars and ATR14; close age at most315seconds. `ManualBE.mqh:29`–`:74`, `Broker.mqh:32`–`:45`. Current SL may differ from original SL, TP0 remains valid, and unadopted trades remain unmanaged. Native boundary/reconfirmation controls passed. |
| Manual release/re-adoption | Registry retains prior released consent; unknown amendments prevent release and re-adoption. Release commits consent state only and leaves server protection unchanged (`ManualBE.mqh:51`–`:56`, `:76`–`:85`). Native release/re-adoption/unknown-release controls passed. |
| Narrow manual SLTP | `AmendManual` plus typed `CheckManual`/`SendManual` retain exact consent selection and original magic/TP; request action is SLTP, volume0, no entry/close/partial-close path. Generic bot magic/entry-history checks remain in place. `Broker.mqh:32`–`:45`, `:223`–`:230`, `:251`–`:267`; `Execution.mqh:225`–`:232`, `:443`–`:477`. No fabricated setup, consumed region or bot entry history accompanies adoption. |
| Shared state and journal-before-send | Managers and executor use the same `CAZMutableState`; mutations stage a state copy, commit/flush, Stamp and publish. Bot unknown intent and manual unknown record are committed before Check/Send. Native disk-seam and failed-commit controls passed. |
| Durable uncertainty | Default readiness rejects unknown manual amendments without the exact active-stack token/sequence/generation. Token is not persisted or recreated after restart. Exact server tuple/SL/TP confirms a manual unknown; absent/changed position does not establish nonacceptance. `Readiness.mqh:68`–`:76`; `Execution.mqh:285`–`:299`, `:455`–`:477`; `ManualBE.mqh:81`. Actual literal disk recovery, restart no-resend and exact-server-proof assertions passed. |
| Per-target failures | First aggregate error plus ticket-specific events allow later tickets after a local policy/conversion failure. Snapshot identifiers avoid an earlier reconciliation shifting bot indices (`Management.mqh:103`–`:119`). The successful-first-send interaction is not covered correctly; see I1. |

## Persistence: independent declaration, byte and actual-disk checks

Independently parsed field declarations from `Types.mqh` without using the production codec generator/parser. The complete reachable `AZState` declaration closure equals the hand inventory: **49 structures, 461 members, no missing/extra/reordered members**. This covers new `AZBEPolicy`, `AZManualConsent`, `AZManualRecord`, five new position members, intent policy and the state manual registry. The literal new-member contract in `tests/test_az03_native_management.py:84` onward agrees with the declarations.

Inspected the independent stdlib oracle (`tests/az03_native_state_vectors.py`): it imports only hashlib/json/struct/Path, reads the reviewed inventory, and packs primitive bytes without the production codec generator/parser. Independently generated its in-memory expected bytes and compared its exact fixture text with `StateVectors.mqh`: **35,144 bytes**, SHA256 `4356407db56251d0f2cb14b92e5840bd4f2393f7e3f705fe8256802427179c58`. Native state assertion `full_member_independent_binary_oracle` actually passed. `StateCases.mqh:127` checks both size and digest, not merely a self-roundtrip.

Independently decoded the actual retained management journal with Python stdlib and the reviewed inventory; checked each frame's tag, sequence, generation, SHA256 and commit marker, plus complete payload consumption. No production decoder was used. Consent16 evidence is:

`54214be399ff42feb7cce36d59445d64/state/0fc0d71b4722a5d2320e2b6e5d5d1d75367bcee4995732a22a61b2c59130d1ed/journal.bin`

Journal SHA256: `a0ea8c11e0a945c9c92f5f8c47f8a7bb21b3e4290caa211afef40ef2d0421c09`. All six frames decoded completely.

| Sequence | Actual persisted state |
|---|---|
| 2 | Explicit consent16 adopted; ticket3000, identifier4000, original Position Sizer magic987654321, lots2, entry1000, independently confirmed initialSL990, selected currentSL995, TP0, frozen ATR4, tick0.01, explicit reserve10 with provenance/version. |
| 4 | Earned true; managed_close and amendment_close1767674100; expectedSL995. |
| 5 | Amendment `MBconsent-16-5`, phase `unknown`, pendingSL1012; all original consent fields preserved. |
| 6 | Exact server proof changes phase to `filled`, status `be_set`, expectedSL1012; original SL990/ATR4/lots2/magic/TP0 remain preserved. |

The native journal independently records passing literal recovery, restart refusal to resend and exact server reconciliation assertions (`ManagementCases.mqh:262`–`:268`). Changed pre-release layouts fail closed through whole-payload decoding and journal validation; importing old journals still requires a separately reviewed migration. No silent migration/empty-ledger path was added.

## Current-source native evidence independently checked

Read each original retained `provenance.json`, summary, compile log, binary/compiled inputs and journal/state artifacts. Recomputed source/artifact hashes and invoked the complete current-source evidence validator against those existing artifacts. This did **not** compile or run a native suite.

All five have exactly55 current source inputs and56 retained compiled inputs. Sorted compact JSON source-hash closure:

`ded043bbf27ef5f7e995a331b0e6e55efe76076f98263bff1292eb303831ccd6`.

All five validators returned `accepted: true`. Each compile log reports0errors/0warnings, compiler5.0.0.6230, terminal5.0.0.6283. Retained protected-before/after metadata is equal for each; one origin-mapped evaluation root is recorded unchanged, and remaining private agents is0. These are checks of retained provenance, not new account/terminal observations.

The copied tester journal contains earlier invocations and historical failures. Actual assertion counts below are scoped from this nonce's `testing of ... started` through its matching `AZ03 NATIVE COMPLETE`, not counted across the entire daily log.

| Suite | Nonce | Native summary / actual scoped passed / failed | Scoped journal lines |
|---|---|---|---|
| management | `54214be399ff42feb7cce36d59445d64` |235 /235 /0|8355–8591|
| execution | `d4da2f3c198f43319425dff2ac642f05` |197 /197 /0|8631–8830|
| risk | `c5044d8cee214f50a23a7c739779878d` |110 /110 /0|8869–8980|
| state | `62f1fa22e31c477da6379d14cf43ef7b` |75 /75 /0|9020–9097|
| execution_tester | `672acc50019d4208b4e1e25508c764e5` |64 /64 /0|8198–8312|

Exact independently recomputed artifact hashes:

| Suite | Summary SHA256 | Binary SHA256 |
|---|---|---|
| management |`4312eb5a961bf0600347f8faab2bcec4d0719c8c58b0465ceb3fe6e61a73acbc`|`78189b367cbe89a11a0f9b18777896545f54261a2495d8a26b1f9e3ccfbe12b7`|
| execution |`ffa69034df99f0c44dd8d0f9fd5d20948fe2982a2bdc3d5c7ff905a5d5319270`|`67a860746552912c505664bd564b7da9a8c98819bcb5681ea419fa252d12937f`|
| risk |`47a85ff50de435fb2d7fa7cc270895010e1014f097e094380b84152bec25341e`|`11248fcc53c73035d7a3d17587bf2dc8a84dea3884fc688a593cc5afe1143f88`|
| state |`2de54829bfacdcfb12edb4d967caebf55a88f96122f403645821d0727096cea7`|`a1888c40ab6120ab142a61be885b824caf411c7f6ce2f3e4c9b087884db1a7a7`|
| execution_tester |`930df978c9a1403072e6458844b288b8a32585db9ffe990e9786d18f2562f1d3`|`72564f22cda221630b2c0ce321d2fc0407c6f675b52827100a760b78831e90d6`|

| Suite | Compile SHA256 | Journal SHA256 |
|---|---|---|
| management |`9006a97f7d76a75ac9ad970304d22b0e15841e7dbaa13e965edc2baf3f252a10`|`8736c62480a41b2ea8968150a2d6f3ba5ca9d241a083fb2b0a7b5d22fb6f2b1f`|
| execution |`1227092aee16e18bf567edfbbbb5dbb0ae9eaaaf5da93dad3807bae9ee9986a7`|`7cf9ae72ddb353aa7d950f48f21e2ba3b111d8b87592fc59b2e66de8d7a9dd21`|
| risk |`eda9e256bb96d111f958956ecf5be1ccef00750a477529fdd87f8c91928721e1`|`5cb1c13cc49a586e440ef3200efae2ff9bf4a77a9e1aa542bb69cdab85a17c09`|
| state |`944ca702c08fb2ddf789152f2e75d4c4a5ef47ecfcf2c5927ef106894f770f1e`|`8c146bfe11fba496e784c286e0faed0ac34078fe9d693979a052bd5f5b90fd7e`|
| execution_tester |`d7d449b319399eb64b7fb71e1fb813852deb085b9c37ff0e8f80da58d7506eb7`|`441a060b093e4d61f7366cd30871cc5a365f4761f3b58feb1c69bebfea380efc`|

Management summary actual observations are `one_r_without_sweep.amendments=[]`, `two_position_be.amended_position_ids=["901"]`, `manual_be.request_actions=["TRADE_ACTION_SLTP"]` and `management_guards.passed=true`. The scoped journal also records the17 pure reference controls, original-policy capture/restart cases, historical SELL spread refusal, bot/manual containing-bar distinction, literal original fields, unknown no-resend, failed-commit publication refusal, native-adapter disarm and conversion-change denial.

Native tester64 actually records4 SLTP Check calls,2 denied at-market requests,2 accepted exact-one-tick checks,2 unchanged-server-protection observations, and actual stops_level0/freeze_level0. Its native execution observations are2 completed simulated exits,12 direct API calls,8 snapshot probes,7 history probes,1 final executor position, hedge_mode2,1 history wait,2 executor entries,1 margin denial and2 reconciliation callbacks. There is **no SLTP Send or native manual adoption/send proof** in these controls. The ordinary native broker remains disarmed. This evidence does not certify live readiness, nonzero broker freeze behavior, feed parity or live fees/fills.

## Precursors and evidence limits

Independently read the named precursor summaries and nonce-scoped failure names:

- Initial management RED `4d6e47df4cf543dba90624379a6f3fc3`:5assertions/2failures, including cost-rounded rejection and same-bar-earned behavior.
- Conversion RED `c896314d8b1c4180840997842ca78760`:186/7, including exact bot/manual cost stops and dependent disk/reconciliation assertions.
- `714db7baa29f4dd38d7009f7b5dd2413`:202/0 under a different source closure; not accepted as current proof or substituted for the final registry.
- Regression RED `82b9f7d55a094284a34ecd54081d01e7`:234/6, specifically containing-fill-bar earning, missing-first-policy starvation and post-Check conversion cases.
- Interim GREEN `f7c51a2c5d954a68a63e6aec8c3365fa`:235/0, source closure `30195793730bae94abbd60544651d718548a8d465249694fd8f5d48686dc24e3`; historical only.
- Tester58 `dbb81d8f5f45450fafeba30dd7be53bc`:58/0 under another closure; historical only, superseded by current tester64.

Offline covering result supplied with the handoff is128passed/7skipped; opt-in native pytest entry points account for the skips. This review did not rerun that command or claim a fresh/full test suite result. The native proof checks above are independent checks of actual retained current-source artifacts. No financial/research run or reference/Pine/database/production change is part of this task or review.

## Task13 integration obligations

These remain later work and are not additional Task12 blockers:

- Supply independently acquired readiness and explicit versioned BE policy before original entry/adoption. Missing original policy must stay missing across restart or later configuration.
- Bind feed, both managers and executor to one authoritative holder and one serialized journal path; reconcile durable unknowns before new requests. Resolve I1 in Task12 before relying on this management API.
- Consume manager events even on aggregate false, since a later independent target can succeed after an earlier local failure. A false aggregate is not proof that no request was sent.
- Distinguish pending requests from confirmed protection. Current manual reconciliation updates durable `status`/`amendment_phase` (`Execution.mqh:285`–`:299`) without appending a manual confirmation event to returned `pending`. Task13 must derive and durably record confirmation transitions/outbox records from committed state, including recovery after a crash; it cannot rely solely on manager pending events or transient return arrays.
- Keep pause-entry and daily-entry expiry separate from BE request capability; Observe and AlgoTrading-off remain no-request modes. Retain news/time/input/ownership/current-target/unknown guards.
- Do not reconstruct active-stack send tokens from disk. Preserve exact server proof and original manual SL/ATR/lot/TP/magic when reconciling or presenting confirmations.
- Add no network work to the EA thread and no dashboard mutation capability. Durable outbox/controller/panel/forward Observe and activation certification are outside Task12.

The worktree was clean at the reviewed implementation HEAD before this scratch review file was created. Task12 is not approved until I1 is corrected and independently reviewed with focused evidence.
