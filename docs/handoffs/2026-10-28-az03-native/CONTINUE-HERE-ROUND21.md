# ROUND21 — after ROUND20 Task D whole-return review

Start here. Base: **this ROUND20 local-tree state** (`~/workspace/az03/d4f497c/`), **NOT a pushed
commit — no push is authorized by the ROUND20 Task D review, and none was made.** The ROUND20 return
lives only in this tree until the user confirms the push (FIRST among confirmations, §4). Do not start
from any older tree, and do not treat any ROUND20 count, fix, or Python result as Windows proof.

Status remains **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING**. This return contains code review plus
Linux Python results, not release acceptance. Live/Telegram stay disabled; no production install/attach,
operator Commit, trust action, or real trade/SLTP was performed. Risk remains USD1000 price loss, costs
separate. Guards unchanged: 258 bound, 600/300/3000 clock limits, 2000 ms agreement,
`release_producer_unavailable` refusal, Tester-only EffectiveLive, 1 GiB/record/batch limits, TP 2.25R,
structural SL, liquidity BE, regional locks, daily 3%, floor 90000, buffer 200. Never loosen a guard or
production bound to make something pass. Never mark a native case as passed on Linux evidence. Never
describe code review or Python mirror tests as Windows/MT5 proof or release certification. Never guess
DST or manufacture receipts. Never self-ratify latch semantics.

Read first, in full: [`continuation/round20-taskd-review.md`](continuation/round20-taskd-review.md)
(the whole-return review — §4 is the complete 58-row disposition table),
[`continuation/round20-return-status.json`](continuation/round20-return-status.json),
[`continuation/round20-final-tree-hash.md`](continuation/round20-final-tree-hash.md) (the recomputed
post-write hash — it supersedes the hash quoted inside the JSON),
[`CONTINUE-HERE-ROUND20.md`](CONTINUE-HERE-ROUND20.md), and
[`continuation/round19-windows-results.json`](continuation/round19-windows-results.json) (the
authoritative ROUND19 failure list — work from the JSON, not from summaries). All ROUND20 item reports,
reviews, and fix notes are under `continuation/round20-item*.md`; no earlier report was edited in ROUND20
or by Task D.

## What ROUND20 changed and reviewed

- **Registry prediction 3677 → 3720** (Task D recount confirms; see the review §1 for the literal /
  harness / loop-derived table and the per-item chain). Changed suites: services 357→372 (Item 1 +11,
  Item 2 fix +4), clock_integration 84→97 (Item 1 +3, Item 2 +9, Item 8 +1; Item 2 fix corrected the
  registry off-by-one 95→96), controller 334→338 (Item 3 +4), strategy 578→588 (Item 4 +10),
  broker_sessions 133→134 (Item 5 +1). Unchanged: smoke, smoke-red, contracts, feed, h1, ifvg,
  order_block, state, risk, replay, execution, execution_tester, management, migration, observe,
  clock_provisioning, clock_producer. 3720 is a PREDICTION, not a completed/accepted total.
- **Item 1 — producer candidate mode: FIX-ACCEPTED.** Loop Step candidate branch →
  `CandidateProducerStep` → `BuildCandidateResult` → gated `PublishClockCandidateResult`; controller
  Confirm → `ClockCandidateCheck` → `AZValidateClockCandidate` (already wired). Three services negatives
  corrected test-only (the `!s2` deletions; Step never returns false). Python mirror I1/I2/I3 fixed.
  Candidate mode and wiring are verified PRESENT in code (review §7.1) — not accepted on Windows.
  Operating-home recovery still refused fail-closed (`operating_candidate_transition_required`).
- **Item 2 — operating replay/restart: FIX-ACCEPTED.** D1 `Advance` scratch-reset product fix;
  D2 fixture redesign (renewal pairs, marker pairs, frame3 comparison target); D3 restart helper;
  I1 print-only stage-tag diagnostics (`advance_manifest` / `advance_chain_end` / `timer_advance_error
  phase=`) in production code; I2 legacy-minting coverage asserts (pinned fail-closed, NOT a
  production-restart claim).
- **Item 3 — controller startup/service/recovery: FIX-ACCEPTED.** F1 Timer non-operating floor commit
  (21 asserts), F2a/F2b/F3 recovery path + C1 confirmed-flip fix (4 asserts). 11 lifecycle items carried
  OPEN (see §2).
- **Item 4 — strategy guards: PASS WITH LIMITATIONS.** 10 isolated asserts + `good_target_error` /
  `good_clean_error` now flowing to Print + `steps[]` JSON. The 4 guard failures are DIAGNOSTIC-CARRY,
  not fixed; clean Restore is the conditional first suspect WITH the determinism paradox (§2).
- **Item 5 — broker days: PASS WITH LIMITATIONS.** Fixture H shifted Wednesday → Tuesday + retained
  Wednesday-bound refusal assert; old Wednesday names superseded. Production bound untouched; no DST guessed.
- **Item 6 — contracts: PASS WITH LIMITATIONS.** Fill 169→168, 167→166; production 258 bound unchanged.
  Push-time diff check owed (M1).
- **Item 7 — timeouts: PASS WITH LIMITATIONS.** Print-only instrumentation in all three timeout suites;
  all three FINITE in step count, wall time unpredictable; NO permanent timeout change justified.
  The 600 s diagnostic rerun needs a user authorization decision (§2, I-1).
- **Item 8 — carried items: PASS WITH LIMITATIONS.** Mirror transition-digest recompute + candidate
  segment CLOSED (mirror only); journal-absent OPEN fail-closed; latch L5 CLOSED by 1 new native assert
  (NOT RUN), L6/L7 OPEN, semantics NOT ratified; 768/budget NOT adopted (OPEN); M-2 descriptor gap
  carried — do NOT describe mirror `validate_candidate_proof` as fully native-equivalent.
- **Task D — whole-return review: status RETAINED as `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
  Targeted Python: 354 passed / 4 failed (environmental) / 1 skipped / 2 errors; scoped Ruff: all checks
  passed. Full Linux venv Python: 2863 passed / 108 failed / 36 skipped / 22 errors — of which **4 failures
  are GENUINE stale Python count pins caused by ROUND20** (s2, s3, activation, p4_diag — see §3, fix
  test-only in ROUND21; registry values confirmed correct, do NOT move the registry to meet the pins).
  All other full-run failures/errors are environmental (missing `.tmp` reference manifest, missing
  `powershell`, Windows-only `ctypes.windll`, missing `MetaTrader5` / `cross_asset_sources` modules).
  **All native cases remain NOT RUN on this closure and compilation is unproven here** — the ROUND19
  compile 0/0 and 2930 observed cases belong to the old closure and are not inherited.

## 1. Next work on the Linux side (ROUND21 implementer, before or alongside the Windows lane)

1. **Fix the 4 stale Python pins (test-only; Critical F-TD1).** No registry, guard, or production change.
   - `tests/test_az03_native_service_s2.py`: `(145 + 175) == 320` (was 305) and services `== 372`
     (was 357-derived); update the comment arithmetic (base 145 unchanged; runtime 175 = 160 + 11 Item 1
     + 4 Item 2 fix).
   - `tests/test_az03_native_service_s3.py`: `runtime.count("AZAssert(") == 175` (was 160); update the
     comment (145 + 175 + 52 = 372).
   - `tests/test_az03_native_activation.py`: controller `== 338` (was 334); recompute the formula comment
     (333 executed-in-file + 4 new straight-line Item 3 asserts = 337, + 1 harness = 338). The dormant
     `count == 40` pin is unchanged and passing — do not touch it.
   - `tests/test_az03_native_controller_p4_diag.py`: controller `== 338` (was 334), total `== 3720`
     (was 3677). The test's intent (P4 diagnostics add no cases) is unchanged — only the pinned values
     move.
   - Then re-run the FULL suite (same commands as the review §2) and confirm these 4 pass with no new
     failure. Until then, no full-Python pass claim may be made for this closure.
2. **Do not rework Items 1–8 logic.** If the Windows lane returns a new failure that contradicts a
   FIXED disposition, treat it as a new defect with the returned evidence — do not silently adjust a
   fixture expectation or loosen a gate to make it pass.
3. **Keep the push-time diff artifact ready:** the pre-ROUND20 `suites.json` / base-tree hash (or the
   remote diff at push time) must confirm only the review §5.1 files differ, and Item 6 changed only
   two fill literals.

## 2. Next Windows checklist (Windows lane, in order — each step gates the next)

1. **Compile 0/0** on this FINAL changed closure: EA, service, common harness, MetaEditor build 6230.
   The ROUND19 0/0 was for the old closure; it does not cover this one (new candidate code, `Advance`
   fix, diagnostics, controller changes, fixture edits, +1 latch assert, M-3 comment edit).
2. **Guarded serial native matrix on the changed gates** (all serial, isolated demo, build 6230, as in
   ROUND19; preflight disk space and wait for late tester exit before tool restoration — see the
   ROUND20 handoff's storage/runner note):
   - Candidate mode: Item 1 services negatives (corrected `!s2` asserts: stale-challenge, wrong-marker,
     substituted-digest, plus the expired assert) + integration Loop→Confirm block (3 Loop Steps publish
     the result; result NOT hand-published).
   - Replay/restart: Item 2 D1 5-call adoption assert, D2 renewal/marker timelines, D3 restart asserts,
     I2 legacy asserts (fail-closed outcome: restart Step true AND `ProducerConfigured()==false` AND
     `LastError()=="operating_http_proof"` AND `ProducerCoverage()` fails).
   - Controller startup/service/recovery: Item 3 F1 groups (committed sequences/digests + capability
     `ready.clock.id` 0 for refused / > 0 for good), F2/F3/C1 recovery asserts, and the 4 new asserts
     (any failure is a new defect, not a fixture adjustment, unless the log proves the expectation itself
     wrong; assert `:912` must pass with its `tip2.policy.confirmed` conjunct intact).
   - Strategy guards: Item 4 isolated asserts (all 10) + original guard asserts.
   - Broker days: Item 5 new names (`g3_tuesday_finalized`, `g3_monday_ticks_exact_boundaries_only`,
     `g3_tuesday_quote_counted_for_tuesday_only`) + new `g3_wednesday_finalize_still_bound_refused`;
     the old Wednesday names must NOT be expected in the new journal.
   - Contracts bounds: Item 6 corrected positives accept + `_plus_one` negatives still refuse.
   - Latch: the new `round18_item3_panel_success_clears_latch` assert (state the reporting machine's
     Common length with the result; on a longer-Common machine it fails closed rather than passing
     vacuously).
   - Instrumented timeout suites: clock_producer, clock_integration, strategy (see diagnostics below).
3. **Observed counts / proof revalidation:** per-suite observed vs registry (3720 prediction); every
   suite summary-complete; partial journals are diagnostics, NEVER passing suites. Revalidate proofs
   after any tool dedup/restoration, as in ROUND19.
4. **Exact diagnostics Windows must return per item** (no row may be closed without its evidence):
   - **Item 2:** every `AZ03 replay diagnostic` stage tag (`advance_manifest` = manifest-gate mismatch;
     `advance_chain_end` with no `advance_manifest` = chain-end mismatch after all batches folded;
     `timer_advance_error` with neither Advance line = origin outside `Advance` — report the phase value;
     phase 1 = committed-head replay, phase 2 = staged-head replay) + the restored-loop commit offset
     (Item 2 fix I3: commit near produced+1150–1200 is plausible from code, not proven).
   - **Item 4:** per variant 5/6, the full `strategy_guard_diag` (ready, target_restored, clean_restored,
     bad_ok, bad sizes, bad_error, good_target, good_clean, step_equal, state_equal, seed_index, AND the
     now-flowing `good_target_error` / `good_clean_error`) + the isolated-retry Print/JSON. Reading
     order: confirm `clean_restore` for 5/6 FIRST with the determinism caveat — if `clean_restore=true`,
     re-derive the component from the full diagnostic set; do not quote "clean Restore" as a finding and
     do not look at bad-Step/Step code first.
   - **Item 3:** lifecycle (11) — per assert, the failing conjunct + error code, priority on the
     first-loop-Tick Step error code (the `pass=0` / "Task13 first startup failure" print) + the idle
     failing conjunct if it still fails. Recovery — Timer acceptance (sequence 1; attribution to F2a
     unproven — if it still fails, diagnose from the Item 2 prints, not from F2a); Confirm success
     (new map rows, sends 0, journal tip exactly `[policy-1, policy-2]`); stale refusal
     `operating_quote_stale` + pending refusal `clock_recovery_guard`, EACH with BOTH state-digest
     equality AND journal sequence/record-digest unchanged before/after; export-content verification
     (`clock-policy.bin` carries policy-2 bytes + authority descriptor matches the journal tip, e.g.
     `AZVerifyCommittedPolicyAuthority` against policy-2). Interim rule: do NOT treat operating-home
     authorization as working; report any `operating_replay_lineage` refusal on a policy-2 frame after
     an operating-home authorization as the known strand, not a new defect.
   - **Item 7:** every `AZ03 item7` print from all three timeout suites + last logged assert + runner
     wall time + tester-process state (including the script's post-run metatester check outcome) +
     confirmation of which runner/timeout actually applied in ROUND19 + the Tick2 22 s run attribution
     + the Item 4 fix §3.3 owed list (timeout configuration source/owner, cross-suite correlation,
     longer-timeout-rerun decision, per-assert-timestamp fallback).
   - **Item 8:** M-2 descriptor-gate residual carried (mirror `validate_candidate_proof` is header-only
     on descriptors — do not report it as fully native-equivalent); latch L6/L7 end-to-end results
     (ChartEvent-fail → Confirm-refused with absent file; present file validates in full despite the latch).
   - **P4 diagnostics if still needed:** management phases already pass in both orders — do not
     re-litigate them. Keep the Tick2 callback times (~22.025 s / ~21.870 s) distinct from the controller
     summary `processing_latency.max_callback_ms` (906.571 ms, scoped differently, does NOT bound those paths).
5. **Full Python on Windows** on the FINAL build (after the §1 pin fixes land, so the Linux full run
   can also be re-checked). The Linux venv numbers are not a substitute.
6. **Then, and only then, and only if separately authorized:** installer/monitor work (gates must have
   passed first); operator Import/Commit producing a real `committed_native` receipt (user-only);
   real Observe ≥ 2 complete broker trading days + 1 rollover + 1 accepted setup on the FINAL build;
   C1–C8 trust ceremony with a real reviewer/key owner; final freeze / independent final review /
   certificate; user Live decision. Synthetic Observe PASS does not satisfy real Observe.

## 3. Design-owner questions (all OPEN — the Windows lane must not decide these by editing code)

- **Latch Q1–Q3 + latch semantics ratification.** Semantics are NOT ratified by ROUND20 or by Task D
  (never self-ratified). L1–L4, L8, L9, L11 are covered/code-reviewed as in Item 8 §2.2; L5 closed by the
  new native assert (NOT RUN); L6/L7 end-to-end owed (§2.4); L10 unasserted boundary observation.
  The design owner owns Q1–Q3 and any ratification statement.
- **768 / stored-head budget.** Proposals 1024 / 126 / 1,018,953,728 are NOT adopted. Binding arithmetic
  (Item 8 §3): wrapped head measures 817 bytes for the fixture binding (`739 + 2 × binding_bytes`,
  `771 + 2N` for N binding characters), so 768 fails DEFINITIONALLY as a wrapped-head bound (817 > 768),
  while the 1 GiB total still fits at 817; 126 chars is arithmetically correct AS a consequence of a
  1024 allowance, but the 1024 allowance itself is not enforced anywhere (production `AZBindingValid`
  checks only server/symbol non-empty and decimal login/magic — no length cap). Adopting a limit needs
  a new production enforcement point, which is a design decision, not arithmetic. This covers Item 2's
  wrapped-head 768/48h decision (same decision, one disposition).
- **Operating-home policy-lineage append vs refuse.** Does the authorization path APPEND a lineage on
  an operating home (with coverage/head semantics for the new lineage), or REFUSE authorization on an
  operating home (e.g. `clock_recovery_required`, as bare extension already does)? Interim rule (§2.4)
  stands until decided.
- **Transition-commit method.** Does Loop gain a transition-commit method fed by the recovery proposal,
  or does the EA publish the transition record first? Must be decided together with the append question,
  since recovery on an operating home needs both. Until decided, operating-home recovery stays refused
  fail-closed and must never be silently downgraded.
- **`TryOperatingAcquire` retirement vs upgrade.** Production Loop Step still mints pairs via
  `TryOperatingAcquire` (Loop.mqh:1514). Retire the legacy minting path, or upgrade it to restore under
  current gates (and with what gate change, if any — no gate may be loosened silently)? The D3/I2 restart
  asserts must not be reported as proving production service restart until this is decided.

## 4. User decisions still needed (in order)

1. **Push — FIRST among confirmations.** No push is authorized by the ROUND20 Task D review. When the
   user confirms, push this ROUND20 tree state to `feature/az03-native-mql5` and verify remotely (new
   head + parent + handoff blob), as in prior rounds. At push time, the remote diff against the
   pre-ROUND20 head must confirm only the review §5.1 files differ, and Item 6 changed only two fill
   literals (Item 6 M1 closure). Do not push, enable Live, attach the EA, commit a migration, or send a
   real Telegram message without a separate go-ahead for that step.
2. **Item 7 I-1 decision** for the 600 s diagnostic rerun: go-ahead for a temporary tracked-script
   timeout change (reverted after the diagnostic, or converted to a permanent change only on Item 7
   §5.2 evidence) OR explicit approval of an untracked invocation. The Windows lane cannot authorize
   this on its own, and the tracked script offers no timeout parameter for these three suites.
3. **Telegram separate permission.** No real Telegram send has been performed or is authorized.
4. **Live decision.** Only after acceptance, operator Commit, real Observe, C1–C8, final freeze/review/
   certificate — none of which has happened. Live stays disabled until the user decides otherwise.

## 5. Return contract for ROUND21

Return: the §1 pin fixes (test-only) with a full-Python re-run; the Windows matrix + observed counts +
proof revalidation on the FINAL build; a disposition for every still-open row in the review §4
(lifecycle 11, strategy component, 3 timeout causes, plus any new failure the matrix returns — each with
its evidence, not a status word); and an updated return-status JSON + ROUND22 handoff. Native results
for changed source stay NOT RUN on any Linux machine. Do not label source complete while the review §7.2
unknowns (lifecycle, guard component, timeout causes, unproven native execution/compilation, stale pins
until §1 lands) remain open. Do not erase Windows failures, count partial journals as passing suites, or
inherit old proofs for a changed closure. All raw logs stay private; use sanitized fixture diagnostics.
