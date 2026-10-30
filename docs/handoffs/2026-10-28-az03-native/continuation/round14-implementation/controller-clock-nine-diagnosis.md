# Controller05: nine operating-clock failures

Read-only diagnosis, 2026-10-30. No production or fixture changes, native runs, broad tests, services, account actions, or additional agents. This report is the only written output.

## Evidence boundary

- Exact run: `.tmp/round14-validation/native-controller05-journal-green/d91df93128e5468ba583a457a587c1bb/`.
- `state/native_summary.json`: matching nonce, controller suite, **329 assertions / 9 failures**, native build 6230. `rejected.json` says `accepted:false`. This remains RED evidence.
- Fresh assertions are in `native-journal.log` at local **20:05:49.901–20:05:51.022**, lines 13186–13250. Completion at line 13292 names this nonce and `failed=9`. Earlier failures at 19:50 belong to an earlier execution and were excluded.
- The recorded compiled copies of `OperatingClock.mqh`, `Types.mqh`, `ClockMaintenanceCases.mqh`, and `ControllerCases.mqh` match their provenance SHA256 values and match `git show f0c185b:<path>` after CRLF/LF normalization. Line numbers below refer to these recorded copies, not the concurrently edited working files. Harness copies are under `compile-portable/MQL5/Experts/`; includes under `compile-portable/MQL5/Include/AZ03/`.
- This is a source/fixture trace against existing native failures. The journal prints assertion outcomes, not the recovery error code or CryptEncode return value. The diagnoses below are strongly supported by the exact inputs, control flow, and the repository's documented MQL semantics; corrective native confirmation remains pending with the validation lane.

## All nine failures

| Assertion | Recorded source | Failure class and immediate cause |
|---|---|---|
| `operating_runtime_now_3000_allowed` | `ClockMaintenanceCases.mqh:188` | Fixture: uptime advances 3000 ms, but the quote stays at the anchor epoch. Correct 2000 ms quote-agreement guard rejects it. |
| `operating_runtime_fresh_frame_refreshes` | `ClockMaintenanceCases.mqh:192` | Fixture: fresh frame refreshes check/frame age, but the same quote is now 6001 ms behind derived UTC. |
| `operating_recovery_stage_candidate` | `ClockMaintenanceCases.mqh:374` | Production hashing defect: empty consumed coverage produces empty UTF8 bytes; native SHA256 helper rejects that valid preimage. |
| `operating_recovery_stage_lineage` | `ClockMaintenanceCases.mqh:375` | Same failed stage call as the preceding assertion; candidate/lineage assignment is never reached. |
| `operating_fix_recovery_stage_five_arg_refuses` | `ClockMaintenanceCases.mqh:480` | Fixture: untouched default configuration ID is NULL; assertion assumes explicit `""`. Refusal helper itself returns the required error without touching the candidate. |
| `operating_fix_consumed_region_inside_view_passes` | `ClockMaintenanceCases.mqh:515` | Same production empty-input hash defect after the valid consumed region passes coverage checks. |
| `operating_fix_first_recovery_single_lineage` | `ClockMaintenanceCases.mqh:552` | Same production empty-input hash defect before first-lineage construction; no evidence that the no-lineage-0 rule itself is broken. |
| `clock_recovery_confirm_success` | `ControllerCases.mqh:780` | Same production empty-input hash defect in Confirm's candidate-construction call; initial policy has no consumed coverage. |
| `clock_recovery_confirm_stale_refused_without_mutation` | `ControllerCases.mqh:803` | Cascade: preceding generation-2 recovery did not commit, so current generation remains 1. The generation-3 proposal fails generation validation before reaching the intended stale-quote check. |

## Runtime fixture correction, retaining every guard

`OperatingClock.mqh:367–388` derives UTC from lease observation plus monotonic elapsed time. The check interval permits exactly 3000 ms (`:375`); independent absolute quote disagreement permits at most 2000 ms (`:384–387`). A fresh frame resets the check/frame age through Accept (`:363–365`), not the quote epoch or lease observation.

For the exact fixture:

- At uptime 500000, derived UTC is 1699989200000 and the server quote 1700000000 maps exactly to it.
- At uptime 503000, derived UTC is 1699989203000, while the unchanged quote still maps to 1699989200000. Difference 3000 exceeds 2000. Expected refusal is `operating_quote_stale`.
- At uptime 506001, fresh-frame Accept can succeed, but derived UTC is 1699989206001. The unchanged quote differs by 6001 ms. Expected Now refusal is again `operating_quote_stale`.
- The currently passing `operating_runtime_now_3001_blocked` is misleading: because the preceding success failed, its elapsed check interval is actually 6001 ms. Fixing the preceding quote makes that interval the intended 3001 ms.

For the isolated check-boundary fixture, use server quote **1700000003** at `:188` and **1700000006** at `:190`. Preserve the **2000 ms agreement / 3000 ms check / 600000 ms pair** bounds and an explicit frozen-quote negative case.

**Task 4 caveat:** merely advancing the quote to **1700000006** at `:192` would explain and remove the immediate quote mismatch under the baseline implementation, but would not make that positive spec-conforming. The preceding observed 3001 ms check gap must remain a gap. Baseline Accept resets `m_last_check` using a fresh publication from the **old pair**, thereby masking the gap. This is the separately known Task 4 production defect. Repair the runtime fixture alongside Task 4 gap preservation: require refusal/no operating coverage across the observed gap, and require the approved fresh-pair/recovery semantics for a subsequent positive case. Do not use quote advancement plus old-pair Accept as final proof that a gap was safely recovered. The narrow M4 empty-SHA256 and NULL-fixture corrections may proceed independently; final runtime-fixture correction belongs with Task 4.

## Empty consumed coverage is valid; its hash must be standard SHA256(empty)

`AZClockRecoveryStageWithCheckpoint` reaches this sequence at `OperatingClock.mqh:1209–1215`:

1. Hash nonempty canonical preserved-state text.
2. Initialize `consumed_text=""`.
3. Append text only for `checkpoint.coverage.rows`.
4. Hash `consumed_text`.

All four pure stage-success assertions above use a checkpoint with zero coverage rows. The controller policy authorization also creates an initial checkpoint with no coverage (`Controller.mqh:478–481`), and baseline Timer does not adopt coverage into it. Therefore their consumed mapping preimage is correctly empty.

`AZOperatingTextDigest` (`OperatingClock.mqh:30–33`) removes the UTF8 terminator and passes a zero-length array to `AZBinaryDigest`. `BinaryIO.mqh:99–102` accepts only a 32-byte CryptEncode result and has no zero-input handling. The repository already documents the platform behavior in `Identity.mqh:235`: **“CryptEncode rejects empty input”**. The resulting source-traced error is `operating_encode` / `consumed digest failed` at `OperatingClock.mqh:1215`; candidate and lineage assignment occurs later at `:1229–1236`.

The inside-view/outside-view pair further localizes this: the outside case passes with `operating_recovery_consumed_region` (`ClockMaintenanceCases.mqh:518`) because it exits before hashing; the inside case advances beyond that check and fails later. The generic conflict negative at `:384` has no error-code assertion, so its PASS alone does not certify which rejection guard fired.

Smallest production correction for the separate M4 follow-up: make generic `AZBinaryDigest` return the canonical digest for **exactly zero bytes**:

`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

Keep native CryptEncode for nonempty inputs and retain failure behavior there. This preserves the exact preimage and Python `hashlib.sha256(b"")` semantics. Do not add a terminator/sentinel, skip consumed mapping commitment, fabricate a coverage row, or reject legitimate empty coverage. Leave the historical stable-ID zero-parts guard unchanged; hash support for a valid empty byte sequence does not authorize a previously unsupported identity shape. Coordinate this follow-up after C1a freezes; this report makes no BinaryIO edit.

## Five-argument refusal fixture

`AZClockRecoveryStage` at `OperatingClock.mqh:1239–1251` unconditionally calls AZFail with `clock_recovery_checkpoint_required`. AZFail at `Types.mqh:4–5` sets the error and returns false. Neither function assigns the candidate.

The assertion's extra requirement is `fix_candidate.controls.configuration.id==""`, but `fix_candidate` is freshly declared at `ClockMaintenanceCases.mqh:479`. `AZLocalConfiguration` initializes only `confirmed` (`Types.mqh:462–467`). `ReplayIO.mqh:40–42` explicitly documents that default MQL NULL strings are distinct from explicit empty strings, and both binary codecs preserve the distinction.

Smallest fixture correction: set the candidate ID to a nonempty sentinel before calling, then assert that exact sentinel remains; retain false return and exact error assertions. A before/after state digest adds stronger no-mutation evidence if the existing state serializer supports this fixture. Explicitly initializing the ID to `""` also fixes the immediate assumption, but a sentinel checks preservation more directly. Do not clear the candidate in production or normalize NULL/empty globally.

## Controller cascade and repair Tasks 2–4

`ControllerCases.mqh:769` passes: Timer accepted service sequence 1 in this exact run. At `:779`, Confirm calls `Controller.mqh:516` and encounters the empty consumed hash before runtime Now. Consequently generation 2 and the new map are never committed. The generation-3 proposal at `:795–803` then meets the exact-increment check at `OperatingClock.mqh:1145`: 3 is not 1+1. It cannot produce the expected `operating_quote_stale` at this point. The pending-order negative still passes because `Controller.mqh:509–511` rejects it before candidate construction.

Controller Stage itself only stages the panel request (`Controller.mqh:622`); candidate construction occurs during Confirm/Apply (`:623`, `:516`). Fixture comments saying Stage builds the candidate should be corrected when these fixtures are next touched.

These nine failures do not excuse the independently documented integration gaps. The baseline fixture uses a fabricated syntactic proof head (`ControllerCases.mqh:759`) and an empty recovery head (`:777`), not a retained proof chain. Baseline recovery takes a proof store but does not replay a candidate's retained evidence. Under repair Task 4, replace the authority-path fixture with real retained raw-v2 proof/artifact/head and transition evidence, then exercise the actual reader/Timer/Confirm path. Preserve full-flat Observe, generation, binding, challenge, monotonic freshness, retained proof, no-gap mapping, no-self-confirmation and durable-commit guards. Tasks 2–3 must still provide real per-request acquisition, continuous coverage, immutable writer and bounded replay. Passing these nine narrow regressions would not complete those tasks or establish production readiness.

## Smallest separate native RED/GREEN follow-up

1. After C1a is frozen, record native RED for a zero-length `uchar[]` hash and `AZOperatingTextDigest("")`, each against the exact standard digest. Include a nonempty known SHA256 vector to prove that path remains unchanged. Existing first-recovery failure remains the meaningful integration RED; capture its error code separately before a later assertion overwrites it.
2. In narrow M4, correct the generic zero-byte hash and initialize the five-argument candidate sentinel. Keep runtime fixture/Accept gap behavior for Task 4: advancing an isolated boundary quote is sound, but a fresh old-pair frame after the observed gap must not authorize seamless recovery. Add no guard relaxation or research/account change.
3. Native confirmation must show first recovery succeeds with exactly one `lineage-1`, the generation-2 recovery commits, and the subsequent stale candidate refuses with exact `operating_quote_stale` plus unchanged state/checkpoint. Keep consumed-outside-view and pending-order refusal checks. Distinguish successful panel Stage from successful Confirm.
4. Rerun the relevant suites through the authorized validation lane after their respective changes. The three immediate cause classes explain the nine baseline assertion failures; this is not a prediction that narrow M4 alone should yield zero controller failures. Full completion also needs Task 4 gap-preserving runtime semantics and real proof fixtures. Report the actual updated assertion count, exact nonce, source hashes, compile outputs and journal. Investigate residual failures without weakening the guards.

No corrective native execution has been performed for this report. No claim of a fixed or passing controller is made.
