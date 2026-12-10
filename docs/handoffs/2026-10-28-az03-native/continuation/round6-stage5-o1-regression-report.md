# ROUND6 Stage 5 — O1 TP-correction journal-failure-after-receipt regression (ROUND5 item 6)

- **Tree:** `~/workspace/az03/d226a27/` (ROUND5 head `d226a27e1a5978f381e1af2803358462c8fe24cc`,
  branch `feature/az03-native-mql5`, repo `nad1011/indicators`).
- **Scope:** local tree only. No push, no PR, no merge, no Live, no AlgoTrading,
  no production EA install/attach, no MT5 migration commit, no cutover, no real
  Telegram send, no evaluation orders, no strategy parameter change.
- **Outcome: REGRESSION-ONLY — no production source change was needed.**
  The current code already behaves correctly in the exact failure scenario
  (see §2). What this stage adds is the regression coverage that ROUND3's O1
  review prescribed and that did not exist yet: one native case (17 asserts,
  NOT RUN on Linux) plus three runnable Python tests. No guard was weakened,
  the publication increment was NOT moved, and no schema field was added.
- **O1 status unchanged: INFORMATIONAL.** A receipt proves durable
  reconciliation, NOT that every post-receipt action succeeded. That ruling
  (ROUND3/ROUND4/ROUND5) is confirmed, not revised, by this stage.

## 1. Code paths explored (read first, before writing any test)

All paths below are in the ROUND5 tree; line numbers are from that tree.

### 1.1 Receipt publication — `mt5/Include/AZ03/Execution.mqh`, `ReconcileOne`

- Lines 524–531: broker transition events are queued into the candidate state;
  if the candidate differs from shared state it is committed
  (`Commit(next,error)` at line 531). If that reconciliation commit fails,
  control never reaches publication.
- Line 536: `m_reconciled=a; m_reconciliation_sequence++;` — the volatile
  receipt advances exactly once for the validated, durably reconciled sample.
  A no-change reconciliation legitimately produces a receipt with no journal
  append.
- Lines 537–538: unresolved-intent and readiness failures return after
  publication (the late-readiness contract asserted by
  `ControllerCases.mqh:597–600`, `late_readiness_failure_retains_new_complete_native_receipt`).
- Lines 539–542: the TP-correction loop, reached only when not in Observe
  mode: for each tracked position whose durable target differs from the live
  broker target, `return SubmitAmend(i, current_stop, target, true, error)`.
  The receipt is therefore already advanced when the TP-correction work runs.
  **Moving this increment to the end is prohibited and was not done:**
  it would break late-readiness recovery (a later readiness failure must
  retain the receipt for the complete reconciled observation).

### 1.2 TP-correction commit-before-send — `Execution.mqh`, `SubmitAmend` (line 298)

- Line 306 (`correction` branch): the correction guard requires
  `AZManagementReady` and `sl == p.current_stop` — the stop is unchanged,
  only the TP is corrected from the proven actual fill (line 539 comment:
  "Correct fixed TP from proven actual fill; no SL, volume or close fallback").
- Line 333: the `tp_correction` intent (`status="unknown"`,
  `created_server` = observed broker epoch) is appended to the candidate state.
- Line 336: `if(!Commit(next,error)) return false;` — the intent commit.
- Lines 337–358: fresh snapshot / check / boundary re-samples, each able to
  cancel via a further durable commit; the journal sequence/generation
  captured at line 337 is re-checked at line 357.
- Line 359: `m_broker.Send(request,result,error);` — the SLTP send, reached
  **only after** the line-336 commit succeeded. Executor `Commit`
  (lines 14–80) assigns the shared state only after `m_journal.Commit`
  succeeds, so a failed commit leaves the shared state without the intent.

### 1.3 Journal failure semantics — `mt5/Include/AZ03/Journal.mqh`, `CAZJournal::Commit` (line ~181)

- Line 202: one append is `Write(header) && Write(payload) && Flush() &&
  Write(commit) && Flush()` — header/payload, flush, commit marker, flush.
- Line 203: on any write/flush failure the journal is poisoned and its
  session closed, returning `journal_write`
  ("append/flush/commit failed; acknowledgement forbidden").
- Lines 204–206: the cursor (`m_tail_start`, `m_size`, `m_generation`,
  `m_digest`, `m_sequence`) advances **only after both flushes succeeded**.
  A failed append therefore advances nothing durable.
- A poisoned journal refuses every later commit with `journal_unavailable`
  (the `!m_loaded || m_poisoned` guard at the top of `Commit`) until a
  fresh journal object `Load`s the on-disk records. The disk file after a
  refused (not torn) write still ends at the last complete record, because
  the fault modelled here refuses a `Write` call outright; a torn partial
  record is a different failure and is rejected at `Load` by the
  per-record digest/marker verification (`journal_corrupt`), which is
  already covered by existing review cases, not by this stage.

### 1.4 Consumers that see (or do not see) the failure

- **Controller receipt handling — `Controller.mqh:191–209` (`Reconcile`).**
  `prior` is captured, `m_executor.Reconcile` runs, and `fresh_receipt`
  is set whenever the sequence advanced **and** `LastReconciled` succeeds
  — even when `Reconcile` itself returned false. So after a failed
  TP-correction commit, `fresh_receipt == true` coexists with
  `settled == false`. The controller records reconciliation status as
  waiting with the returned error code (`Drive`, status
  `reconciliation`/`waiting`, reason `journal_write`), and `RefreshReadiness`
  runs separately. `fresh_receipt` alone never authorises a send: the bot
  gate at `Controller.mqh:322` additionally requires `ready`,
  `EffectiveLive()`, feed readiness and an empty pending queue, and
  `EffectiveLive()` itself remains Tester-only (protected test root,
  verified activation, unpoisoned controller).
- **Bot management exact sample — `Management.mqh:102–113`
  (`AZManagementPhaseSnapshot`) and line 168 (`ProcessOne`).**
  The phase snapshot only checks identity: `LastReconciled` digest equals
  the sample digest and readiness state sequence/generation equal the
  current journal values. Those checks **pass** after the failure (the
  receipt does name the reconciled sample). The send is nevertheless
  blocked at line 168: `ProcessOne` requires
  `live.target == p.target` (with exact stop, entry, lots, ticket,
  identifier). After the failure the durable state target is the
  actual-fill target (1112.60 in the fixture) while the live broker
  target is still the plan target (1112.5), so `ProcessOne` fails with
  `be_position_changed` and no BE/amendment send occurs. The receipt is
  not, by itself, a send boundary.
- **Readiness pending intent — `Readiness.mqh:65–81`
  (`AZReadinessComponents`).** The unresolved-intent check denies any
  non-filled/non-rejected/non-cancelled intent unless it is exactly the
  authorised send token. Crucially, after this failure there is **no**
  pending `tp_correction` intent at all — the intent was never persisted —
  so a consumer that only looked for an unknown intent would see nothing
  wrong. Visibility instead comes from three other facts, all asserted by
  the new case: (a) `Reconcile` returns false with `journal_write`,
  (b) the journal is poisoned (`journal_unavailable` on retry), and
  (c) the durable/live target divergence persists, which is what the
  management exact-target guard and the next `Reconcile`'s TP loop both
  key on. The divergence itself is the retry trigger: on a fresh `Load`
  session the TP loop fires again and completes the correction exactly once.
- **Manual phase — `Controller.mqh:318–322` (between-reconcile).**
  Between bot and manual phases the controller reconciles again; with a
  poisoned journal that reconcile fails and `manual_receipt` is false, so
  the manual phase is not entered. A following `Amend` likewise fails at
  its internal reconcile before any send.

## 2. Exact failure scenario and verdict: already correct

**Scenario (TEST FIXTURE, same numbers as the existing slippage case
`AZExecutionReconciliationCases` mode 1).** Entry at plan 1000 / stop 950 /
plan TP 1112.5 fills with 0.03 slippage, so the proven actual-fill target
is 1112.60 while the live broker position still carries TP 1112.5.
`Reconcile` commits the reconciled position (journal sequence +1),
advances the receipt once, then enters the TP-correction loop.
The TP-correction intent commit fails — in the native case, exactly its
header write is refused (see §3.1 for why a new seam was needed).

**What happens today (traced, not assumed):**

| Question | Answer (code path) |
|---|---|
| Is the receipt still durable and identifiable? | The receipt is volatile, but the observation it names is durable: the reconciliation commit (journal +1) is on disk, `LastReconciled` returns the reconciled sample, and its digest equals the broker snapshot digest. The receipt advanced exactly once, not zero and not twice. |
| Is the failure surfaced to consumers? | Yes, three ways: `Reconcile` returns false with `journal_write`; the controller records reconciliation `waiting` with that code; the journal is poisoned, so any later commit attempt fails with `journal_unavailable`. Nothing is silently swallowed. |
| Can a consumer mistake the failed correction for applied? | No. No `tp_correction` intent is persisted (shared intents stay at the single filled entry intent), the live target stays 1112.5 while the durable target is 1112.60, and `Management.mqh:168` blocks any management send on exactly that divergence. The phase snapshot passing does not authorise a send. |
| Can the system recover without duplicating or losing the reconciliation? | Yes, only via a fresh `Load` session: disk holds exactly the reconciled state (one filled entry intent, target 1112.60, journal sequence = reconciliation sequence). On that session the TP loop fires again from the same divergence, commits one `tp_correction` intent, sends once, and a following reconcile resolves it to `filled`. No duplicate intent is created by the failed attempt or by the poisoned retries, and the reconciliation itself is never lost or re-applied. |

**Verdict: behaviour was already correct; no production fix was made.**
The second post-receipt failure point inside `SubmitAmend` (a later
cancellation commit failing after the intent commit succeeded) has the
same guarantees — intent stays durably `unknown`, the send is never
reached, the journal poisons — and is covered by the same
commit-before-send + poison invariants, though the new native case
targets the intent-append failure that ROUND3's O1 review specified
("fail the *next* correction-intent append").

## 3. Regression tests added

### 3.1 Native case — `mt5/Tests/AZ03/ExecutionCases.mqh` (NOT RUN on Linux)

New function `AZExecutionTPCorrectionJournalFailureCases()`, called from
`AZExecutionCases()` after `AZExecutionReviewCases()`. Fixture: the
`AZRiskFixture` slippage setup with a fresh binding magic `9700`
(unused by the other execution fixtures: 9200+, 9300+, 9500+), journal
created through the fault seam, `auto_fill=true`, `slippage=0.03`.

**Why a test-only seam extension was needed.** The existing
`CAZExecutionFile` seam can only fail the *first* write/flush after
arming (`change==6` fails the first `Write`, `change==5` the first
`Flush`). Arming it before `Reconcile` would fail the reconciliation
commit itself — the already-covered review mode 4/5 case — not the later
TP-correction commit. The seam therefore gains two test-only fields,
`write_index` / `fail_write_index` (0 = disabled): when set, exactly
that numbered `Write` call fails. Existing armed/change behaviour is
unchanged. The case sets `write_index=0; fail_write_index=4` immediately
before the failing `Reconcile`, so writes 1–3 are the reconciliation
commit and write 4 is the TP-correction intent commit header. Production
code (`Journal.mqh`, `Execution.mqh`) is untouched.

**The 17 asserts (success-path count, same convention as the existing
review cases, which early-return/continue when a recovery load fails):**

1. `tp_correction_journal_failure_owner` — owner acquired.
2. `tp_correction_journal_failure_journal` — journal configured/created
   through the seam.
3. `tp_correction_journal_failure_entry` — `Enter` succeeds.
4. `tp_correction_journal_failure_entry_send_only` — `sends == 1`.
5. `tp_correction_journal_failure_reported` — `Reconcile` false with
   `error.code == "journal_write"`.
6. `tp_correction_journal_failure_receipt_advanced_once` —
   `ReconciliationSequence() == prior_receipt + 1` (prior captured after
   `Enter`, which itself runs an internal reconcile, so no hardcoded
   receipt number is assumed).
7. `tp_correction_journal_failure_receipt_identifies_sample` —
   `LastReconciled` succeeds and its digest equals the broker snapshot digest.
8. `tp_correction_journal_failure_no_correction_send` — `sends` still 1.
9. `tp_correction_journal_failure_no_tp_intent_persisted` — exactly one
   intent, the filled entry intent.
10. `tp_correction_journal_failure_not_applied` — durable target 1112.60,
    live target still 1112.5.
11. `tp_correction_journal_failure_only_reconciliation_durable` —
    journal sequence is exactly `prior_journal + 1` and the shared
    state's journal sequence matches it.
12. `tp_correction_journal_failure_retry_poisoned` — a second `Reconcile`
    fails with `journal_unavailable`.
13. `tp_correction_journal_failure_retry_no_send_no_duplicate` — retry
    leaves sends, journal sequence and intent count unchanged.
14. `tp_correction_journal_failure_amendment_cannot_send_through_poison` —
    a following `Amend("901", 1000, 1112.5)` fails (at its internal
    reconcile) with `sends` still 1.
15. `tp_correction_journal_failure_disk_is_reconciled_only` — a fresh
    journal `Load` yields exactly one intent, position target 1112.60,
    journal sequence `prior_journal + 1`.
16. `tp_correction_journal_failure_recovery_sends_correction_once` —
    on the recovered session, `Reconcile` succeeds, `sends == 2`, last
    request is `TRADE_ACTION_SLTP` with TP 1112.60 and SL 950
    (the fake broker's `DurableIntent` check additionally proves
    commit-before-send for the recovered correction).
17. `tp_correction_journal_failure_recovery_resolves_exactly_once` —
    a final `Reconcile` succeeds with exactly two intents, the second a
    `tp_correction` in `filled` status, `sends` still 2, and live and
    durable targets both 1112.60.

**Status: NOT RUN.** This Linux VM has no PowerShell and no MT5/MetaEditor,
so no native suite was run and no skipped native test is marked PASS.
Windows steps owed are listed in §6.

### 3.2 Python tests — `tests/test_az03_native_execution.py` (3 new, all run)

There is **no Python mirror** of the executor/journal logic in
`src/az03_native` (execution stays native-only; the file's other tests
cover wire/contracts), so no adapter was invented. Instead:

- `test_o1_native_source_ordering_pins_receipt_commit_and_guards` —
  reads `Execution.mqh`/`Journal.mqh`/`Management.mqh`/`Controller.mqh`
  and pins the orderings of §1: receipt increment before the TP loop,
  intent commit before send inside `SubmitAmend`, journal poison +
  `journal_write` with cursor movement only after the commit-marker
  write, the `live.target != p.target` management guard, and the
  controller `phase_receipt && ready && EffectiveLive()` gate.
- `test_o1_tp_correction_journal_failure_after_receipt` — a small
  abstract model (`_O1Journal`, `_O1Executor`) following exactly those
  orderings, labelled TEST FIXTURE, running the full scenario of §2:
  receipt once, `journal_write`, no send, no intent, target divergence,
  management blocked, poisoned retry, fresh-Load recovery sending and
  resolving exactly once.
- `test_o1_native_case_count_matches_suites_json` — counts the
  `AZAssert(` calls in the new native function (17) and pins
  `suites.json` against it (see §4).

**Python RED demonstration (model only, not native).** The model was
temporarily mutated in a scratch copy to send before commit and swallow
the commit failure; the behavioural test then failed with
`DID NOT RAISE _O1Error` at the `pytest.raises` for `journal_write`.
The mutation was reverted and the tests re-ran green (see §5). The
native RED could not be run on Linux (no MT5/MetaEditor) and is not
claimed.

## 4. `suites.json` arithmetic (recomputed, not copied)

`case_count` per suite is the harness `az_assertions` count for that
suite's run (see `mt5/Experts/AZ03Harness.mq5`: the execution suite
count is 1 `actual_native_version` assert plus every `AZAssert` executed
by `AZExecutionCases()`). The new native function executes 17 asserts
on its success path (verified by counting `AZAssert(` in the function
body, and pinned by the Python test in §3.2).

| Suite | Before | Added | After |
|---|---|---|---|
| execution | 197 | 17 | **214** |
| all other suites | 2824 | 0 | 2824 |
| **Total** | **3021** | **17** | **3038** |

Check: 3021 + 17 = 3038; 197 + 17 = 214; the Python
`test_o1_native_case_count_matches_suites_json` test recomputes both
sums from the file on disk. Only `mt5/Tests/AZ03/suites.json` was
changed for counts; no `expected_failures` value changed (execution
stays 0 — the new case asserts success-path behaviour on Windows, and
is NOT RUN, not expected-failure, on Linux).

## 5. Python tests actually run (Linux)

Command (from the tree root, `/tmp/pytest-of-root` cleaned before each
run; venv `/tmp/az03-venv/bin/pytest`, the venv previous stages used):

```
PYTHONPATH=src:tests:scripts /tmp/az03-venv/bin/pytest <files> -q
```

- **New O1 tests only:** `tests/test_az03_native_execution.py -k "o1"` →
  **3 passed, 8 deselected, 0 failed.**
- **Full touched scopes** (`test_az03_native_execution.py`,
  `test_az03_native_migration.py`, `test_az03_native_migration_native.py`,
  `test_az03_native_migration_receipt.py`,
  `test_az03_native_migration_strict.py`) →
  **48 failed, 19 passed, 1 skipped, 8 errors.** Per file:
  execution 1 failed / 9 passed / 1 skipped; migration 2 failed /
  1 passed; migration_native 8 failed / 2 passed; migration_receipt
  8 errors; migration_strict 37 failed / 7 passed.
- **All failures/errors outside the new tests are pre-existing and
  environmental, not caused by this stage:**
  - The execution failure is
    `test_execution_tester_requires_explicit_capability_before_launch`
    failing with `FileNotFoundError` because PowerShell is absent on
    this Linux VM. The 3 new tests are among the 9 passed.
  - Every sampled migration failure/error traces to the known `.tmp/`
    gap documented in the Stage 4 report §5: the `book`/`build`
    fixture fails reading the provisioned reference
    (`ValueError: missing or oversized migration input` at
    `migration.py:99`) before any `apply_observe` call, and one
    migration failure additionally traces to `numpy` missing from
    `/tmp/az03-venv`. The strict file's 37 failed / 7 passed exactly
    matches its Stage 4 baseline on the same gap. No failure names the
    O1 change, and this stage changed no migration code and no
    production code at all.
- **Lint:** `ruff check tests/test_az03_native_execution.py` →
  **All checks passed**; `ruff format --check` on the same file →
  **1 file already formatted**.

## 6. Windows steps still owed (before any release claim)

1. Compile the execution suite in MetaEditor and run it in the MT5
   Tester lane; the 17 new asserts in
   `AZExecutionTPCorrectionJournalFailureCases` must all pass, and the
   execution suite summary must report `case_count` 214 with 0 failed
   (replacing the NOT RUN label for this case only).
2. If any new assert fails on Windows, the failure — not the Linux
   trace in §2 — is authoritative: do not mark the case PASS, do not
   adjust the asserts to fit, and return the failure to the parent
   agent for a fix round. In particular, watch the recovery asserts
   (16–17): they depend on the recovered session's `SubmitAmend`
   boundary re-samples passing against the fake broker, as the
   existing mode-1 correction does.
3. Re-run the Python migration scopes on a lane with the provisioned
   `.tmp/` reference (Stage 4 §5 condition) — unchanged by this stage,
   but still owed before release certification, which remains pending.
4. No other lane is owed by this stage: no production code changed, so
   no re-certification of Tasks 1–12, broker sessions, or Observe
   evidence is triggered by this change beyond the execution suite
   itself.

## 7. Files changed in this stage

| File | Change |
|---|---|
| `mt5/Tests/AZ03/ExecutionCases.mqh` | Test-only seam fields `write_index`/`fail_write_index` on `CAZExecutionFile`; new `AZExecutionTPCorrectionJournalFailureCases()` (17 asserts); call from `AZExecutionCases()`. No production file touched. |
| `mt5/Tests/AZ03/suites.json` | execution 197 → 214; total 3021 → 3038 (§4). |
| `tests/test_az03_native_execution.py` | 3 new O1 tests (§3.2); no existing test modified. |
| `docs/handoffs/2026-10-28-az03-native/continuation/round6-stage5-o1-regression-report.md` | This report. |

Guards re-checked and intact (no change): EffectiveLive Tester-only,
`InstallActivationEvidence` production refusal,
`live_activation_allowed` exactly `status == "passed"`, production
trust pin EMPTY, publication increment ordering unmoved, Observe-only
migration, Live disabled. All evidence in this report from the new
tests is labelled TEST FIXTURE; no real Observe, monitor, or Telegram
evidence is claimed.
