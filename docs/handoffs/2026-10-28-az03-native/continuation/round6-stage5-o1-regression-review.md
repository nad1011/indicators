# ROUND6 Stage 5 REVIEW — O1 TP-correction journal-failure-after-receipt regression

- **Reviewer:** Stage 5 reviewer (different agent from the Stage 5 implementer).
  No subagents spawned.
- **Tree reviewed:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`).
- **Target reviewed:** `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage5-o1-regression-report.md`
  plus, read from code (not trusted from the report):
  `mt5/Tests/AZ03/ExecutionCases.mqh` (new case + seam),
  `mt5/Tests/AZ03/suites.json`, `tests/test_az03_native_execution.py` (3 new tests),
  and the production paths `mt5/Include/AZ03/Execution.mqh`,
  `Journal.mqh`, `Management.mqh`, `Controller.mqh`, `ManualBE.mqh`,
  `Readiness.mqh`.
- **Scope of this review:** local tree only. No push, no PR, no merge, no Live,
  no production EA install/attach, no MT5 migration commit, no real Telegram
  send, no strategy parameter change. No private binding, credential, account
  journal, terminal, or `.superpowers` content was copied or included.
  No native suite was run and no skipped native test is marked PASS (this
  Linux VM has no PowerShell and no MT5/MetaEditor).

## Verdict: PASS (with one report correction, §2, and Windows steps still owed, §8)

The implementer's core claim — **the current code already behaves correctly
in the exact O1 failure scenario, so this stage is regression-only** — is
supported by the code I traced. The new native case is correctly wired, the
seam fails exactly the intended write, the publication increment was not
moved, no production file was changed in this stage, and the 3 new Python
tests genuinely pin source orderings and pass. One mechanism claim in the
implementer's report is **wrong** (§2: the manual phase), but the safety
conclusion survives it because the real guards are downstream of the
receipt, and I verified those guards by reading them. That correction is
recorded here and does not require a code change; it must be carried into
the final whole-branch review so the wrong mechanism is not repeated.
Stage 5 may proceed to the final whole-branch review once the Windows run
in §8 is done (or, per prior-round practice, with the 17 native asserts
explicitly carried as NOT RUN — never as PASS — until that run).

## 1. Path trace — implementer's "already correct" claim: AGREE, with evidence

### 1.1 Receipt publication — `Execution.mqh`, `ReconcileOne`

- `Execution.mqh:531`: `if(!AZStateEqualInternal(next,m_state.value))
  { if(!Commit(next,error)) return false; }` — the reconciliation commit
  happens first, and a failed reconciliation commit never reaches
  publication. Confirmed.
- `Execution.mqh:536`: `m_reconciled=a; m_reconciliation_sequence++;` —
  exactly one volatile receipt advance for the validated, durably
  reconciled sample. This line is the only `m_reconciliation_sequence++`
  in the file (grep confirms a single occurrence).
- `Execution.mqh:539–542`: the TP-correction loop, reached only when not
  in Observe mode, `return SubmitAmend(i, ..., target, true, error)` for
  each tracked position whose durable target differs from the live broker
  target. The receipt is therefore already advanced when TP-correction
  work runs. **The increment was NOT moved** (see §4).

### 1.2 TP-correction commit-before-send — `Execution.mqh`, `SubmitAmend` (line 298)

- Correction guard: `AZManagementReady` and `sl == p.current_stop`
  (stop unchanged, TP only) — confirmed in the `correction` branch.
- Intent append (`tp_correction`, `status="unknown"`,
  `created_server` = observed broker epoch), then
  `if(!Commit(next,error)) return false;` — the intent commit, confirmed
  before any send.
- Only after that commit do the fresh snapshot / check / boundary
  re-samples run, each able to cancel via a further durable commit, and
  only then `m_broker.Send(request,result,error)` (line 359). Executor
  `Commit` (lines 14–80) assigns shared state only after
  `m_journal.Commit` succeeds, so a failed commit leaves shared state
  without the intent. Confirmed.
- Second post-receipt failure point (a later cancellation commit failing
  after the intent commit succeeded): same guarantees — intent stays
  durably `unknown`, send never reached, journal poisons. The
  implementer's statement of this is consistent with `Status()` →
  `Commit()` → journal poison on failure. Not separately cased, which is
  acceptable: the new case targets the ROUND3-specified intent-append
  failure, and the invariant is the same.

### 1.3 Journal failure semantics — `Journal.mqh`, `CAZJournal::Commit`

- Commit chain (line ~202): `Write(header) && Write(payload) && Flush()
  && Write(commit) && Flush()` — exactly **3 writes per commit**.
- On any write/flush failure: journal poisoned, session closed,
  `journal_write` ("append/flush/commit failed; acknowledgement
  forbidden"). Confirmed.
- Cursor (`m_tail_start`, `m_size`, `m_generation`, `m_digest`,
  `m_sequence`) advances only after both flushes succeeded. A failed
  append therefore advances nothing durable. Confirmed.
- A poisoned journal refuses every later commit with
  `journal_unavailable` (the `!m_loaded || m_poisoned` guard at the top
  of `Commit`) until a fresh journal object `Load`s the on-disk records.
  Confirmed.
- Fault-model honesty: the modelled fault refuses a `Write` outright, so
  the disk file still ends at the last complete record. A torn partial
  record is a different failure and is rejected at `Load` by per-record
  digest/marker verification (`journal_corrupt`), covered by existing
  review cases, not this stage. The report states this distinction
  explicitly and it is accurate. The new case therefore does **not**
  prove torn-write recovery, and must not be cited as doing so.

### 1.4 Consumers — controller gate, management guard: AGREE on safety, with §2 correction

- **Controller receipt handling** (`Controller.mqh:193–208`, `Reconcile`):
  `prior` is captured, `Reconcile` runs, and `fresh_receipt` is set
  whenever the sequence advanced **and** `LastReconciled` succeeds — even
  when `Reconcile` itself returned false. The implementer's description
  of this is accurate. `Drive` records reconciliation `waiting` with the
  returned error code, and `RefreshReadiness` runs separately.
- **Bot gate** (`Controller.mqh`, `Drive`): the gate is
  `phase_receipt && ready && EffectiveLive() && m_feed_ready &&
  pending_m5 empty && last feed close > startup_server`. Critically,
  **`settled` (the `Reconcile` return value) is NOT part of the gate.**
  So after a failed TP-correction commit, the bot phase *can* be entered
  on `fresh_receipt == true` + `ready == true`. Safety is therefore
  **not** provided by the controller gate alone, and the report's phrase
  "safety really preserved by the controller gate + management guard"
  overstates the gate's role. Safety is provided by the downstream
  guards, which I verified:
  - `Management.mqh` phase snapshot (lines 102–113) only checks identity
    (digest equality, sequence/generation equality) and **passes** after
    the failure — the report is right that it passes and does not
    authorise a send by itself.
  - `Management.mqh:168` (`ProcessOne`): `live.target != p.target`
    (with exact stop, entry, lots, ticket, identifier) fails with
    `be_position_changed`. After the failure the durable target is
    1112.60 and the live target is still 1112.5, so the bot send is
    blocked. Confirmed by reading `ProcessOne` (lines 165–180).
  - `Management.mqh:180`: a blocked position's `Amend` is reached only
    after the exact guard passes, so no BE/amendment send escapes for
    the divergent position. Other (non-divergent) positions sending is
    intended behaviour, not a leak.
- **New-entry path:** `EnterOne` (`Execution.mqh:149`) runs `ReconcileOne`
  first, which would hit the same TP loop and fail before any entry
  commit; with a poisoned journal the entry commit itself fails with
  `journal_unavailable`. No new entry can slip past the divergence.
- **Readiness pending intent** (`Readiness.mqh:65–81`): the report is
  right that after this failure there is **no** pending `tp_correction`
  intent at all — the intent was never persisted — so a consumer looking
  only for an unknown intent would see nothing wrong. Visibility comes
  from (a) `Reconcile` false with `journal_write`, (b) poison
  (`journal_unavailable` on retry), and (c) the durable/live target
  divergence, which is exactly what the management guard and the next
  `Reconcile`'s TP loop key on. Confirmed.

## 2. CORRECTION (report mechanism wrong, safety conclusion unchanged): the manual phase

**The implementer's §1.4 claim that "with a poisoned journal that
reconcile fails and `manual_receipt` is false, so the manual phase is not
entered" is incorrect, and must not be carried forward.**

Trace of the between-reconcile in `Controller.mqh:330–334` (`Drive`) with
a poisoned journal:

1. `ReconcileOne` builds the candidate from already-reconciled shared
   state. It is equal (no new observation), so **no journal commit is
   attempted** at the reconciliation stage.
2. The receipt still advances (`Execution.mqh:536`) **before** the TP
   loop — the same ordering as the first failure.
3. The TP loop then calls `SubmitAmend`, whose `Commit` fails with
   `journal_unavailable` (poison guard), so `ReconcileOne` returns false.
4. But `Controller.mqh:193–208` sets `manual_receipt = true` anyway,
   because the sequence advanced and `LastReconciled` succeeds. The
   `settled` value is not consulted for `manual_receipt` either.
5. `manual_ready = RefreshReadiness(fresh) && manual_receipt`
   (`Controller.mqh:332`). `RefreshReadiness` (`Controller.mqh:139+`)
   does **not** check journal poison; it rebuilds readiness from
   `LastReconciled` digest == account digest, which holds here. So
   `manual_ready` **can be true** and the manual phase **can be
   entered** after a poisoned TP failure.

**Why no manual send escapes anyway (verified, not assumed):**

- Manual records are separate positions (magic differs from the bot
  binding); the bot divergent position is not a manual record, so the
  manual phase never sends for it.
- `ManualBE.mqh` `ProcessOne`: before any `AmendManual`, it performs
  `AZManagementCommit` — which fails with `journal_unavailable` on a
  poisoned journal — and returns false before reaching the send.
  If the BE signal is absent (`sl == 0` / managed close unchanged) it
  returns true with no send at all.
- `Executor::Amend`/`AmendManual` themselves run an internal
  `ReconcileOne` first, which fails on the poisoned journal before any
  send.

**Reviewer judgement:** this is a genuine semantic looseness —
`fresh_receipt`/`manual_receipt` mean "a reconciled sample was observed
and receipted", **not** "reconciliation succeeded" — and any future
consumer that treats a receipt as a success signal would be unsafe.
In the current code, however, every send path re-checks either the
exact target (`Management.mqh:168`), a journal commit
(`ManualBE.mqh` `ProcessOne`, `SubmitAmend`), or both, so no send can
escape through the receipt alone. **Not a code blocker for Stage 5.**
It is a documentation blocker for the final review: the final
whole-branch review must describe the manual protection as
"commit-before-amend + poison", not as "`manual_receipt` is false".
No code change is required for this stage, and I made none.

## 3. Fresh-Load recovery is exactly-once: AGREE

- Failed attempt: never persisted (shared state assigned only after
  successful journal commit; the failed header write poisons before any
  cursor advance). Poisoned retries commit nothing and send nothing.
  No duplicate intent can arise from the failed attempt or the retries.
- Fresh `Load`: disk holds exactly the reconciled state (one filled
  entry intent, target 1112.60, journal sequence = reconciliation
  sequence). On that session the TP loop fires again from the same
  divergence, commits one `tp_correction` intent (id
  `"AM"+identifier+"-"+(sequence+1)`, unique because the failed attempt
  left no intent), sends once, and a following reconcile resolves it to
  `filled`. No re-application of the reconciliation itself (the
  candidate on the recovered session is already equal, so no second
  reconciliation commit).
- The native case asserts each link of this chain (asserts 15–17, §5),
  and the Python model mirrors it (§6). The recovery path's dependence
  on `Rebind` refreshing readiness before the TP loop
  (`Execution.mqh:538`, before the loop) is the reason the recovered
  session's `AZManagementReady` guard can pass; this is also the
  Windows watchpoint in §8 (asserts 16–17).

## 4. Publication increment NOT moved: VERIFIED

- Grep of `Execution.mqh`: a single `m_reconciliation_sequence++`, at
  line 536, before the TP loop (lines 539–542). No second increment, no
  increment after the loop.
- No production file was changed in this stage, as far as this tree
  copy can show: this tree is a plain copy (no `.git`), so I verified
  by (a) the stage's file list (only the 3 test/count files plus the
  report), (b) file timestamps — `Execution.mqh`, `Journal.mqh`,
  `Management.mqh` predate the stage edits (2026-10-29 16:54 vs stage
  files 18:10–18:11), and (c) the ordering greps above. The
  `Controller.mqh` timestamp (17:40) reflects earlier ROUND6 stage work,
  not Stage 5, and its receipt logic matches the report's citations.

## 5. Native case: VERIFIED (17 asserts, seam, fixture, wiring)

Counted myself from `ExecutionCases.mqh` (function body
`AZExecutionTPCorrectionJournalFailureCases()` up to
`AZExecutionCases()`): **17 `AZAssert(` calls**, matching the claim.
They are, in order: owner, journal, entry, entry-send-only (sends==1),
reported (`!reconciled && error.code=="journal_write"`),
receipt-advanced-once (`ReconciliationSequence()==prior_receipt+1`,
prior captured after `Enter`, no hardcoded receipt number),
receipt-identifies-sample (`LastReconciled` digest == broker snapshot
digest), no-correction-send (sends still 1), no-TP-intent-persisted
(exactly 1 intent, filled entry), not-applied (durable 1112.60, live
1112.5), only-reconciliation-durable (journal == prior+1 and shared
sequence matches), retry-poisoned (`journal_unavailable`),
retry-no-send-no-duplicate, amendment-cannot-send-through-poison
(`Amend("901",1000,1112.5)` fails, sends still 1),
disk-is-reconciled-only (fresh `Load`: 1 intent, target 1112.60,
sequence prior+1), recovery-sends-correction-once (sends==2,
`TRADE_ACTION_SLTP`, TP 1112.60, SL 950),
recovery-resolves-exactly-once (2 intents, second `tp_correction`
`filled`, sends still 2, live and durable targets both 1112.60).

### Seam extension — fails exactly write 4, cannot fail the reconciliation commit itself

- `CAZExecutionFile::Write` (lines 58–72): when `fail_write_index > 0`,
  `write_index++`; on equality it resets `fail_write_index = 0` and
  returns false **without calling the base Write** — a refused write,
  not a partial write. Existing `armed`/`change` behaviour follows
  unchanged, and is inert here (`armed` never set, `change == 0` in the
  new case; default `fail_write_index == 0` in all other cases, so the
  new branch cannot affect them).
- Write counting for the failing `Reconcile` call: `Journal::Commit`
  performs exactly 3 writes (header, payload, commit marker). Within
  that call, before the TP loop, there is exactly one commit — the
  reconciliation commit (quarantine/events only mutate the in-memory
  candidate; `AZQueueEvent` writes nothing to the file; the fake
  broker's snapshot/history are in-memory). So writes 1–3 are the
  reconciliation commit and write 4 is the TP-correction intent commit
  header. The test sets `write_index = 0; fail_write_index = 4`
  immediately before the failing `Reconcile` (after `Enter`, so journal
  `Create` writes are not counted), and the recovered session uses a
  fresh default journal (no seam), so recovery writes cannot be failed
  by a stale seam value (the seam also self-resets on firing).
- Residual risk, honestly stated: if the fixture ever changed so the
  failing `Reconcile` performed zero or two commits before the TP loop,
  write 4 would hit the wrong commit. As written, assert 11 (journal ==
  prior+1) pins the one-commit assumption post-hoc: a mis-targeted
  seam would fail that assert rather than silently passing. This is
  acceptable for a test-only seam, and is a reason the Windows run (§8)
  is authoritative, not the counting argument alone.

### Fixture and wiring

- Fixture: `AZRiskFixture` slippage setup, fresh binding magic `9700`,
  `auto_fill=true`, `slippage=0.03`. Magic `9700` is unused by the
  other execution fixtures (9200+ mode loop, 9300+ reconciliation loop,
  9500+ review loop — grep confirms no other `9700`). Plan TP 1112.5 /
  actual-fill TP 1112.60 matches the existing mode-1 slippage case's
  numbers. The `1112.60` equality asserts are consistent with the
  existing review cases' use of `1112.60` for the slippage mode.
- Wiring: `AZExecutionTPCorrectionJournalFailureCases()` is called from
  `AZExecutionCases()` (line 418) after `AZExecutionReviewCases()`, so
  the suite count includes it. The early-return convention (`if(!loaded)
  return;` before asserts 16–17) matches the existing review cases'
  convention and is disclosed in the report; on Windows a recovery-load
  failure would therefore under-count rather than falsely pass, and
  the suite summary (214) would not be reached — the Windows checker
  must confirm the summary, not just "no failures" (see §8).
- No production code is touched by the seam: it lives entirely in the
  test file's `CAZExecutionFile` class.

## 6. Python tests: VERIFIED — they pin source, and they pass

New tests in `tests/test_az03_native_execution.py` (lines 217–413):

1. `test_o1_native_source_ordering_pins_receipt_commit_and_guards` —
   reads the actual `.mqh` sources and pins by string index:
   receipt increment before the TP-loop `SubmitAmend` return;
   `SubmitAmend`'s `Commit` before `m_broker.Send`; journal
   `journal_write` + `m_poisoned=true` with `Write(commit)` before
   `m_sequence=next;`; management `live.target!=p.target`; controller
   `if(phase_receipt && ready && EffectiveLive()`. These are real
   source pins, not a disconnected model — if the orderings moved, the
   test fails. **Pin gap noted (not a blocker):** the controller pin
   asserts the gate string exists but does not pin that `settled` is
   *absent* from the gate, nor that `fresh_receipt` is set on failure.
   A future hardening pass could pin `fresh_receipt=true` coexisting
   with a false return, but the current pin is accurate as far as it
   goes and the native case covers the behaviour.
2. `test_o1_tp_correction_journal_failure_after_receipt` — abstract
   model (`_O1Journal` 3-write commits, poison, `journal_unavailable`
   retry; `_O1Executor` receipt-before-TP-loop, commit-before-send)
   labelled TEST FIXTURE, running the full scenario: receipt once,
   `journal_write`, no send, no intent, target divergence, management
   blocked, poisoned retry, fresh-Load recovery sending and resolving
   exactly once. Model fidelity checked: the model's retry path skips
   the reconciliation commit (mirroring the native no-change path) and
   then fails at the TP commit with `journal_unavailable`, matching
   the native trace in §1.4/§2. The model is explicitly not a substitute
   for the native case, and the report says so.
3. `test_o1_native_case_count_matches_suites_json` — counts `AZAssert(`
   in the new native function (17, independently recomputed by me in §5)
   and pins `suites.json` against it (execution 197+17, total 3021+17).

**Runs I actually performed** (from the tree root,
`/tmp/pytest-of-root` cleaned first, `PYTHONPATH=src:tests:scripts`,
`/tmp/az03-venv/bin/pytest`):

- New O1 tests only (`-k "o1"`): **3 passed, 8 deselected, 0 failed.**
- Full `tests/test_az03_native_execution.py`: **1 failed, 9 passed,
  1 skipped.** The single failure is the pre-existing environmental
  `test_execution_tester_requires_explicit_capability_before_launch`
  failing with `FileNotFoundError: 'powershell'` (no PowerShell on
  this Linux VM) — the same failure the implementer reports, unrelated
  to this stage. The 3 new tests are among the 9 passed.
- Lint: `ruff check tests/test_az03_native_execution.py` → **All checks
  passed**; `ruff format --check` → **1 file already formatted**.
- I did **not** re-run the full migration scopes (the implementer's
  48-failed environmental baseline); this stage changed no migration
  code and no production code, so that baseline is unaffected by Stage 5
  and remains owed only as the pre-existing Stage 4 condition before
  release certification, not as a Stage 5 gate.

## 7. Suites.json arithmetic + guards/parameters: VERIFIED

- Recomputed from the file: execution **214** (197 + 17), all other
  suites **2824**, total **3038** (3021 + 17). No other suite changed;
  `expected_failures` unchanged (execution stays 0; only `smoke-red`
  has `expected_failures == 1` in the whole file). The new case is
  correctly NOT an expected failure on Linux — it is NOT RUN, and the
  Windows run must replace that label for this case only.
- EffectiveLive Tester-only: `Controller.mqh:133` requires
  `MQLInfoInteger(MQL_TESTER)` **and** root `AZ03-Test/` **and**
  verified activation, binding, config, build/reference hashes, owner
  generation, expiry, requested Live mode, confirmed config, runtime
  ready, connected, unpoisoned. Unchanged.
- `InstallActivationEvidence` (`Controller.mqh:388–392`): refuses
  outside Tester / protected test root
  (`release_producer_unavailable`). Unchanged.
- `live_activation_allowed` exactly `status == "passed"`:
  `src/az03_native/certificate.py:1073`. Unchanged.
- Trust pin EMPTY: `src/az03_native/observe.py:154`
  `TRUSTED_REVIEW_KEYS = MappingProxyType({})`. Unchanged.
- No strategy change: no production file changed in this stage (§4);
  TP/SL/BE/risk parameters untouched.

## 8. Windows steps still owed (before any release claim)

1. Compile the execution suite in MetaEditor and run it in the MT5
   Tester lane; all 17 new asserts in
   `AZExecutionTPCorrectionJournalFailureCases` must pass, and the
   execution suite summary must report `case_count` **214** with
   0 failed. Confirm the summary count, not just absence of failures:
   the case's early-return on recovery-load failure would under-count
   rather than fail loudly.
2. Watch asserts 16–17 (recovery) in particular: they depend on the
   recovered session's `SubmitAmend` boundary re-samples passing
   against the fake broker, as the existing mode-1 correction does.
   If any new assert fails on Windows, that failure — not this Linux
   trace — is authoritative: do not mark the case PASS, do not adjust
   the asserts to fit, and return the failure for a fix round.
3. Carry the §2 correction into the final whole-branch review: describe
   manual-phase protection as commit-before-amend + journal poison,
   never as "`manual_receipt` is false". Consider pinning in a future
   (non-blocking) test that `fresh_receipt` can be true while
   `Reconcile` returns false, so the looseness is explicit rather than
   re-discovered.
4. No other lane is owed by this stage: no production code changed, so
   no re-certification of Tasks 1–12, broker sessions, or Observe
   evidence is triggered by this change beyond the execution suite
   itself. Release certification remains pending (as before): real
   Observe, monitor, and Telegram evidence, and the pre-existing
   migration `.tmp/` lane condition, are still outstanding and are not
   satisfied by this review.

## 9. Blockers: none open

- Increment moved: no (§4). Production behaviour changed unsafely: no
  (§4, §7). Seam failing the wrong write: no, verified in §5 with the
  stated residual fixture-sensitivity. Case not wired: no (§5). Test
  pinning nothing: no (§6). Report mechanism error (§2): corrected in
  this review; it changes no code and no safety conclusion, so it is
  not an open blocker — but it must be carried into the final review
  as stated in §8.3.

## 10. Files

- This review:
  `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage5-o1-regression-review.md`
- Reviewed, not modified: the implementer's report, `ExecutionCases.mqh`,
  `suites.json`, `test_az03_native_execution.py`, and all production
  `.mqh` files. No prior-round report was edited.
