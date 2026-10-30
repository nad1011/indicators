# ROUND8 Stage 4 — O1 verification (INFORMATIONAL, no code change)

- **Tree:** `~/workspace/az03/448dcb2/` (repo `nad1011/indicators`,
  branch `feature/az03-native-mql5`, base `448dcb2`).
- **Scope of this stage:** verification ONLY. No production file was
  changed, no test file was changed, no native suite was run on Linux,
  no push/PR/merge, no Live, no production guard weakening, no strategy
  parameter change, no real Telegram send, no production EA install/attach,
  no MT5 migration commit. `docs/az03-mql5-ea.md`,
  `scripts/migrate_az03_native.py`, and every Python file outside the
  tests were not touched; in the event, no test file was touched either
  (see §4 for why, and for the two proposed — not implemented —
  hardenings).
- **Inputs read first:** `continuation/round8-stage1-pull-verify-report.md`
  (§5 execution 214 = 197 + 17 O1, §8 ROUND7 change list, §11 frozen-closure
  rule), `continuation/round6-stage5-o1-regression-report.md` (the O1
  regression design), `continuation/round6-stage6-whole-branch-final-review-report.md`
  §2.5 and its §3 correction, `continuation/round3-o1-review.md`,
  `CONTINUE-HERE-ROUND7.md` §3, and the execution/management/journal/
  controller sources and cases cited below.
- **Verdict: O1 stays INFORMATIONAL. The receipt publication was NOT
  moved, the 17 native TP-correction journal-failure regression asserts
  are intact in execution 214, and the corrected protection mechanism
  is intact. No genuine coverage gap in the O1 regression required a
  new native assert in this stage, so `suites.json` is unchanged.**

## O1 disposition statement (unchanged)

> **O1 is INFORMATIONAL.** A reconciliation receipt proves that the
> sampled broker observation was durably reconciled and committed — it
> does **not** prove that everything after it succeeded, and in
> particular it does not prove that a post-receipt TP correction was
> applied, sent, or resolved. The receipt is a volatile sequence
> advance naming a durable sample; post-receipt work (unresolved-intent
> and readiness returns, the TP-correction loop, bot/manual management)
> can still fail, and those failures are surfaced by their own error
> codes, by journal poison, and by the durable/live target divergence
> — not by withdrawing the receipt. Moving the increment to the end
> would break the late-readiness recovery contract asserted in
> `mt5/Tests/AZ03/ControllerCases.mqh:597-600`
> (`late_readiness_failure_retains_new_complete_native_receipt`) and
> was not done.

## 1. Receipt publication was NOT moved to the end

All lines in `mt5/Include/AZ03/Execution.mqh`, `ReconcileOne`:

| Step | Lines | What happens |
| --- | --- | --- |
| Reconciliation commit | 524–531 | Broker transition events are queued into the candidate state (524–530); if the candidate differs from shared state it is committed at 531: `if(!AZStateEqualInternal(next,m_state.value)) { if(!Commit(next,error)) return false; }`. A failed reconciliation commit never reaches publication. |
| Events copied out | 532 | `ArrayResize(events,…)` — the durable events, not the receipt. |
| Publication comment | 533–535 | "Volatile receipt progress is separate from later readiness/target work. No early/partial history or failed durable reconciliation advances it." + `LONG_MAX` exhaustion guard at 535. |
| **Single increment** | **536** | `m_reconciled=a; m_reconciliation_sequence++;` — the only occurrence of `m_reconciliation_sequence++` in the file (grep count: 1). It advances exactly once for the validated, durably reconciled sample `a`. A no-change reconciliation legitimately produces a receipt with no journal append (the 531 commit is conditional on a difference). |
| Post-commit returns | 537 | `if(Unresolved()) return AZFail(error,"execution_unknown",…)` — returns **after** publication. |
| Rebind | 538 | `if(!Rebind(a,"","",0,error)) return false;` — also after publication. |
| TP-correction loop | 539–542 | Comment (539): "Correct fixed TP from proven actual fill; no SL, volume or close fallback." Loop (540–542), reached only when `!m_ready.observe`: for each tracked position whose durable target differs from the live broker target, `return SubmitAmend(i, m_state.value.positions[i].current_stop, m_state.value.positions[i].target, true, error);`. The receipt is therefore already advanced when TP-correction work runs — exactly the ROUND6-established order, with the same line numbers as ROUND6 (536 after commit 531, before TP loop 539–542). ROUND7 changed no line here (see below). |

**ROUND7 did not move publication or alter this mechanism.** Two
independent checks agree:

1. Stage 1 (§8) lists the files changed between `a4ec73e` (ROUND6 push)
   and `448dcb2` by MCP SHA-256: `BrokerSessionsDriver.mqh`,
   `BrokerSessionsDriverCases.mqh`, `scripts/test_az03_mql5.ps1`,
   `scripts/verify_az03_native_release.py`,
   `scripts/compare_az03_native.py`,
   `src/az03_native/broker_driver.py`, the broker-driver/trust/compare
   Python tests, `docs/az03-mql5-ea.md`, `mt5/Tests/AZ03/suites.json`,
   and `mt5/Include/AZ03/Controller.mqh`. `Execution.mqh`,
   `Journal.mqh`, `Management.mqh`, `Readiness.mqh`, and
   `ExecutionCases.mqh` are **not** in that list.
2. Local corroboration: `Execution.mqh`, `Journal.mqh`,
   `Management.mqh`, `Readiness.mqh`, and `ExecutionCases.mqh` are
   **byte-identical** between the local ROUND6 working tree
   (`~/workspace/az03/d226a27/`, which already contains the ROUND6 O1
   work) and this `448dcb2` tree (e.g. `Execution.mqh` 52,980 bytes,
   LF endings, in both). `Controller.mqh` differs only by its CRLF
   flip and the comment block at 532–534 (Timer/NoteTick wording
   → quote-sampling wording, per Stage 1 Finding F7); its
   CR-stripped diff contains no logic change. `suites.json`
   CR-stripped diff contains exactly one count change:
   `broker_sessions` 92 → 110 (ROUND7 driver growth); execution
   stays 214.

## 2. The 17 native TP-correction journal-failure regression asserts are intact

Function `AZExecutionTPCorrectionJournalFailureCases()`,
`mt5/Tests/AZ03/ExecutionCases.mqh:315-359` (called from
`AZExecutionCases()` at :418, after `AZExecutionReviewCases()`),
contains exactly **17** `AZAssert(` calls — counted directly from the
function body, same range as Stage 1 §5/§10 (315–359; the following
function starts at :360, so no over-count into `AZExecutionCases`):

| # | Line | Assert (name) | What it pins |
| --- | --- | --- | --- |
| 1 | 324 | `tp_correction_journal_failure_owner` | Owner acquired. |
| 2 | 326 | `tp_correction_journal_failure_journal` | Journal configured/created through the fault seam. |
| 3 | 332 | `tp_correction_journal_failure_entry` | `Enter` succeeds. |
| 4 | 333 | `tp_correction_journal_failure_entry_send_only` | `broker.sends == 1` after entry. |
| 5 | 337 | `tp_correction_journal_failure_reported` | Failing `Reconcile` returns false with `error.code == "journal_write"`. |
| 6 | 338 | `tp_correction_journal_failure_receipt_advanced_once` | `ReconciliationSequence() == prior_receipt + 1` (prior captured after `Enter`; no hardcoded receipt number). |
| 7 | 340 | `tp_correction_journal_failure_receipt_identifies_sample` | `LastReconciled` succeeds and its digest equals the broker snapshot digest. |
| 8 | 341 | `tp_correction_journal_failure_no_correction_send` | `sends` still 1. |
| 9 | 342 | `tp_correction_journal_failure_no_tp_intent_persisted` | Exactly one intent, the filled entry intent — no `tp_correction` intent persisted. |
| 10 | 343 | `tp_correction_journal_failure_not_applied` | Durable target 1112.60, live broker target still 1112.5 (the divergence). |
| 11 | 344 | `tp_correction_journal_failure_only_reconciliation_durable` | `journal.Sequence() == prior_journal + 1` and shared-state journal sequence matches it. |
| 12 | 346 | `tp_correction_journal_failure_retry_poisoned` | Retry `Reconcile` fails with `journal_unavailable`. |
| 13 | 347 | `tp_correction_journal_failure_retry_no_send_no_duplicate` | Retry leaves sends, journal sequence, and intent count unchanged. |
| 14 | 348 | `tp_correction_journal_failure_amendment_cannot_send_through_poison` | Following `Amend("901", 1000, 1112.5)` fails (at its internal reconcile) with `sends` still 1. |
| 15 | 351 | `tp_correction_journal_failure_disk_is_reconciled_only` | Fresh journal `Load` yields exactly one intent, position target 1112.60, journal sequence `prior_journal + 1`. |
| 16 | 356 | `tp_correction_journal_failure_recovery_sends_correction_once` | Recovered session `Reconcile` succeeds, `sends == 2`, last request `TRADE_ACTION_SLTP` with TP 1112.60 and SL 950. |
| 17 | 358 | `tp_correction_journal_failure_recovery_resolves_exactly_once` | Final `Reconcile` succeeds with exactly two intents, the second a `tp_correction` in `filled` status, `sends` still 2, live and durable targets both 1112.60. |

Fixture and seam, unchanged from ROUND6: binding magic `"9700"`
(:319), `file.write_index=0; file.fail_write_index=4` (:335) — writes
1–3 are the reconciliation commit, write 4 is the TP-correction intent
commit header (see §3). The seam itself is at
`ExecutionCases.mqh:55-69`: when `fail_write_index > 0`, exactly that
numbered `Write` returns false **without calling the base Write** (a
refused write, not a partial write) and self-resets on firing; existing
armed/change behaviour is untouched and inert in this case. The
recovered session uses a fresh default journal, so no stale seam value
can fail recovery writes. Header comment :307-314 states the
publication increment is NOT moved and that the case is NOT RUN on
Linux; Windows lane owed (§6).

Registry arithmetic, recomputed (not copied): `suites.json`
execution `case_count` = **214** = 197 + 17, `expected_failures` = 0;
sum over all 19 suites = **3056**. The Python count pin
(`tests/test_az03_native_execution.py:404-413`,
`test_o1_native_case_count_matches_suites_json`) recomputes the same
17 and the same 197 + 17 equality from the files on disk, and it
passed (§5).

### The corrected protection mechanism (verified, not the ROUND6 misstatements)

The protection is **commit-before-amend + journal poison + management
exact-target guard**. Each leg was re-verified in this tree:

- **Commit-before-amend** — `Execution.mqh:298` `SubmitAmend`
  (correction branch :306-308: `AZManagementReady` and
  `sl == p.current_stop`, stop unchanged, TP only; exact owned
  position :312-314; original entry proof :322; live-vs-expected
  requested protection :324-330, quarantine + fail with no send on
  unexplained change). The `tp_correction` intent
  (`status="unknown"`, `created_server` = observed broker epoch) is
  appended at :331-335, committed at :336
  (`if(!Commit(next,error)) return false;`), and only then do fresh
  snapshot / check / boundary re-samples run (:337-358, each able to
  cancel via a further durable commit); `m_broker.Send` is at :359,
  reached only after the :336 commit succeeded. Executor `Commit`
  (:14-80) assigns shared state only after `m_journal.Commit`
  succeeds (:79-80), so a failed commit leaves shared state without
  the intent. Expected protection (`ExpectedProtection`, :242-251)
  comes only from saved requests and matched durable amendments
  (entry `requested_tp`, updated only by a `filled` `sltp` /
  `tp_correction`) — which is why the correction case is *not*
  blocked by :325-330: live 1112.5 still equals the entry's requested
  TP, while the durable owned target (actual-fill 1112.60) differs.
- **Journal poison** — `Journal.mqh:181-206` `CAZJournal::Commit`:
  one append is `Write(header) && Write(payload) && Flush() &&
  Write(commit) && Flush()` (:202); on any failure the journal is
  poisoned, the session closed, and `journal_write` returned (:203,
  "append/flush/commit failed; acknowledgement forbidden"); the
  cursor advances only after both flushes succeeded (:204-206). A
  poisoned journal refuses every later commit with
  `journal_unavailable` (:183-185, `!m_loaded || m_poisoned` guard)
  until a fresh journal object `Load`s the on-disk records.
- **Management exact-target guard** — `Management.mqh:168-169`
  `ProcessOne`: `if(!found || … || live.target!=p.target || …)
  return AZFail(error,"be_position_changed","exact original owned
  position required");` — live stop, entry, lots, ticket, identifier
  must also match exactly. After the O1 failure the durable target is
  1112.60 while live is 1112.5, so this guard blocks any management
  send on exactly that divergence. Note the division of labour:
  `AZManagementPhaseSnapshot` (:102-113) checks identity only
  (`LastReconciled` digest equals sample digest, readiness sequence/
  generation equal current journal values) and therefore **passes**
  after the failure — the receipt does name the reconciled sample —
  but passing the phase snapshot does not authorise a send; the
  :168-169 guard is the send boundary for management.

**What the mechanism is NOT** (ROUND6 §3 correction, re-confirmed
here):

- **NOT "manual_receipt is false".** `manual_receipt` is the
  between-phase variable at `Controller.mqh:330`
  (`bool manual_receipt=false; bool between_settled=Reconcile(…)`),
  and it gates only the manual phase at :332-334
  (`manual_ready = RefreshReadiness(fresh) && manual_receipt`).
  It says nothing about the bot phase and nothing about the
  TP-correction loop inside `ReconcileOne`.
- **NOT the bot gate alone, and NOT "settled".** The Drive bot gate
  is `Controller.mqh:322-323`: `if(phase_receipt && ready &&
  EffectiveLive() && m_feed_ready &&
  ArraySize(m_state.value.controller.pending_m5)==0 && …)` — the
  receipt is one conjunct among five-plus, and `ready` comes from a
  separate `RefreshReadiness` call (:318). `settled` (Drive :316:
  `bool settled=Reconcile(reconciled,phase_receipt)`) is the
  `Reconcile` return value (`ok`), distinct from `phase_receipt`,
  and **does not appear in the :322-323 gate at all** (verified by
  slicing the gate text: no `settled` token). `settled` *is* used
  elsewhere — status reporting at :317 and, in the separate adopt
  path, :462-469 (where `!fresh_receipt` returns early at :463 and
  `!settled` only triggers a waiting status + readiness refresh at
  :465-468 before manual-consent processing continues) — and that
  adopt-path use must not be conflated with the bot gate.
- **RefreshReadiness has no journal-poison check.** Slicing
  `Controller.mqh:139-192` (`RefreshReadiness`) and searching it
  gives: `m_poisoned` absent, `journal_write` absent,
  `journal_unavailable` absent, `settled` absent. Its only journal
  references are copies of the current sequence at :160 and :187
  (`r.reconciliation.state_sequence = m_state.value.journal.sequence`).
  Poison is surfaced elsewhere: by the `Reconcile` return code, by
  `journal_unavailable` on the next commit attempt, and by the
  controller's own `m_poisoned` flag on its `Commit` path
  (`Controller.mqh:26`), never by `RefreshReadiness` itself.
- **`fresh_receipt` means "sample receipted", not "reconciliation
  succeeded".** `Controller.mqh:193-207` (`Reconcile`): `prior` is
  captured (:195), `m_executor.Reconcile` runs (:201), and
  `fresh_receipt` is set at :204-205 whenever the sequence advanced
  **and** `LastReconciled` succeeds — regardless of `ok`, which is
  returned separately at :206. After a failed TP-correction commit,
  `fresh_receipt == true` therefore coexists with `settled == false`
  and error `journal_write`; Drive records reconciliation as
  `waiting` with that code (:316-317) and refreshes readiness
  separately (:318). The Python ordering pin
  (`test_az03_native_execution.py:325-352`) pins the gate string and
  the three orderings, but — as the ROUND6 reviewer noted — it does
  **not** pin `settled`'s absence from the gate, `fresh_receipt`
  set-on-failure, or the RefreshReadiness no-poison fact; see
  proposed hardening P1 in §4.

## 3. Guards verified, point by point

| Guard (task §3) | Production evidence | Native regression evidence |
| --- | --- | --- |
| Commit-before-send for TP-correction intents; no `tp_correction` intent persists on journal failure | `Execution.mqh:331-336` (append, then commit) before `:359` send; executor `Commit` :79-80 assigns shared state only after journal success | `ExecutionCases.mqh:342` (exactly one intent, the filled entry intent), :347 (retry leaves intent count at 1), :351 (fresh `Load` disk state also has exactly one intent) |
| Journal poison surfacing as `journal_write` failure (first failure) and `journal_unavailable` (poisoned retry) | `Journal.mqh:202-203` (`journal_write` + poison + session close); :183-185 (`journal_unavailable` while poisoned) | :337 (`journal_write` on the failing `Reconcile`), :346 (`journal_unavailable` on retry), :348 (an `Amend` through the poisoned journal also fails, `sends` still 1) |
| Management exact-target guard blocking sends on divergence | `Management.mqh:168-169` (`be_position_changed` on `live.target!=p.target`, plus exact stop/entry/lots/ticket/identifier); `Readiness.mqh:125-129` `AZManagementReady` (components + not Observe) for the correction branch at `Execution.mqh:308` | Divergence itself asserted at :343 (durable 1112.60 vs live 1112.5); no correction send at :341; Python model asserts `management_blocked()` on the same divergence (`test_az03_native_execution.py:378`, and unblocked after recovery at :401) and the source pin at :348 (`"live.target!=p.target" in management`). See §4/P2 for the one direct-native-assert limitation, which does not change the outcome verdict. |
| Fresh-Load recovery re-firing the correction exactly once | Fresh journal `Load` restores only the reconciled state (see :351); on the recovered session the TP loop fires again from the same divergence, commits one intent, sends once | :356 (`sends == 2`, `TRADE_ACTION_SLTP`, TP 1112.60, SL 950); :358 (second `Reconcile` resolves: exactly two intents, second `tp_correction` `filled`, `sends` still 2, live and durable targets both 1112.60 — no duplicate send, no duplicate intent) |

**Fault model — refused write, not torn partial write.** The O1 seam
refuses a `Write` call outright (`ExecutionCases.mqh:67`: returns
false without calling the base `Write`), so the on-disk file still
ends at the last complete record and the reconciliation commit is the
only durable advance (:344, :351). A torn partial record is a
*different* failure and is **not** proved by this case (ROUND6 Stage 5
§1.3 / Stage 6 §2.5, agreed here): it is rejected at `Load` by
per-record verification in `Journal.mqh:145-165` (short header < 92
bytes, tag / sequence / generation / size checks, payload digest and
commit-marker match at :157, decode + sequence/generation/validity at
:159-160), returning `journal_corrupt` with the journal poisoned and
sequence 0 (:164-165). Existing coverage for that path, separate from
O1: `StateCases.mqh:188-213` fault modes (mode 1 partial write →
`Load` refused and prior state preserved; mode 0 refused write →
`Load` yields the pre-fault state; all modes poison the session
cursor), :225-232 (corrupted byte → `corrupt_checksum_load_transactional`,
failed load preserves the committed cursor), and
`MigrationCases.mqh:573-576` (schema-1 journal rejected with
`journal_corrupt`, target untouched, reader sequence 0). The O1 case
must not be cited as torn-write recovery evidence.

**Readiness subtlety worth stating plainly.** After the O1 failure
there is *no* pending `tp_correction` intent at all, so a consumer
that only looked for an unknown intent would see nothing wrong
(`Readiness.mqh:64-74`: the unresolved-intent check denies
non-filled/non-rejected/non-cancelled intents unless exactly the
authorised send token — and here there is no such intent to deny).
Visibility comes instead from the three facts the case asserts:
(a) `Reconcile` false with `journal_write`, (b) poison
(`journal_unavailable` on retry), (c) the durable/live target
divergence that both the management guard and the next `Reconcile`'s
TP loop key on.

## 4. Gap analysis — no native assert added; two proposed hardenings

**No native assert was added, and `suites.json` is unchanged
(execution 214, total 3056).** Reason: the O1 regression is complete
for its stated fault model (refused TP-intent header write after a
durable reconciliation commit). Every outcome the mechanism promises
— receipt once, failure surfaced, no send, no persisted intent,
divergence preserved, poisoned retry inert, fresh-Load recovery
exactly once — has a native assert in :315-359 (§2 table), and the
guard code paths are pinned by the Python source-ordering test
(:325-352) and the Python abstract model (:354-402, labelled TEST
FIXTURE; execution stays native-only, no adapter was invented).
Adding a native assert would change execution 214 → 215+, change
`suites.json`, and — per Stage 1 §11 — invalidate the ROUND7 native
evidence for the changed closure until the execution suite re-runs on
Windows. That cost is not justified for a verification stage with no
failing outcome to pin.

Two limitations were found and are **proposed, not implemented**,
for a future fix round (each would need its own Windows re-evidence
if adopted; neither blocks the O1 INFORMATIONAL verdict):

- **P1 — Python pin looseness (pre-identified by the ROUND6 reviewer,
  still open).** `test_o1_native_source_ordering_pins_receipt_commit_and_guards`
  (:325-352) pins that the bot-gate string exists, but does not pin
  (a) `settled` absent from the Drive gate (`Controller.mqh:322-323`,
  verified absent in §2), (b) `fresh_receipt` set on a failed
  `Reconcile` (`Controller.mqh:193-207`, set at :204-205 on sequence
  advance + `LastReconciled` regardless of `ok`), or (c)
  `RefreshReadiness` containing no `m_poisoned` / `journal_write` /
  `journal_unavailable` check (`Controller.mqh:139-192`, verified
  absent in §2). Proposed: extend that one Python test with three
  source-slice asserts for (a)–(c). Impact if implemented: Python-only
  (no native count, no `suites.json` change); the execution Python
  file would gain one assert block inside an existing test, and the
  full-branch Python total would need re-establishing on the Windows
  lane — it must not be quoted as 2611 after such a change without
  that re-run.
- **P2 — No native assert literally checks
  `error.code == "be_position_changed"` from a management call after
  the O1 failure.** `be_position_changed` appears in no native test
  file (only at `Management.mqh:169`); the management suite covers
  exact-position divergence indirectly (e.g. edited-position
  reconfirmation cases in `ManagementCases.mqh`), the O1 case asserts
  the *outcome* (divergence + no send, :341/:343/:348), and the
  Python model asserts `management_blocked()` on the same divergence.
  A direct native assert would require wiring a management
  `ProcessReconciled` call into `ExecutionCases.mqh` after the
  poisoned failure — a cross-suite case that changes the execution
  count and the frozen closure. Deferred: adopt only in a round that
  regenerates Windows execution evidence anyway, not smuggled into a
  verification stage.

**Pre-existing caveat carried forward (not a new gap).** The O1 case
early-returns if the recovery `Load` fails (`ExecutionCases.mqh:352`:
`if(!loaded) return;`), matching the existing review-case convention:
on Windows a recovery-load failure would *under-count* rather than
falsely pass. The Windows checker must therefore confirm the summary
`case_count` 214, not merely the absence of failures (§6, item 1).

## 5. Python tests run on Linux (exact counts)

Run from the tree root with the pre-existing venv (no `PYTHONPATH`
environment variable set; `pyproject.toml` already sets pytest
`pythonpath = ["src"]`):

```
cd ~/workspace/az03/448dcb2
/tmp/az03-venv/bin/pytest tests/test_az03_native_execution.py -q
/tmp/az03-venv/bin/pytest tests/test_az03_native_execution.py -k o1 -q
```

| Run | Result |
| --- | --- |
| Full `tests/test_az03_native_execution.py` | **1 failed, 9 passed, 1 skipped** (11 tests) |
| O1 subset (`-k o1`) | **3 passed, 8 deselected, 0 failed** — `test_o1_native_source_ordering_pins_receipt_commit_and_guards`, `test_o1_tp_correction_journal_failure_after_receipt`, `test_o1_native_case_count_matches_suites_json` |

The single failure is `test_execution_tester_requires_explicit_capability_before_launch`,
failing with `FileNotFoundError: 'powershell'` (PowerShell is absent
on this Linux VM, so the subprocess invocation itself raises instead
of returning the expected non-zero exit code). It is pre-existing and
environmental, identical to the ROUND6 baseline for this file
(1 failed / 9 passed / 1 skipped), and it names no O1 code. The
remaining 9 passed include all 3 O1 tests. No other Python scope was
run in this stage; the ROUND7 full-branch figure (2611 passed /
22 skipped / 0 failed) is a Windows claim and is **not** re-claimed
here.

**Native NOT RUN — never claimed as PASS.** This Linux VM has no
MT5/MetaEditor, so the 17 native asserts in
`AZExecutionTPCorrectionJournalFailureCases` were verified by
reading and counting, not by execution. Nothing in this report marks
a skipped native test as PASS.

## 6. Windows re-run evidence needed (before any release claim)

1. Compile the execution suite in MetaEditor and run it in the MT5
   Tester lane; the 17 asserts in
   `AZExecutionTPCorrectionJournalFailureCases` must all pass, and
   the execution suite summary must report `case_count` **214** with
   0 failed — the count, not just the absence of failures, because
   of the early-return caveat in §4. This replaces the NOT RUN label
   for this case only.
2. If any of the 17 asserts fails on Windows, the failure — not the
   Linux trace in §2–§3 — is authoritative: do not mark the case
   PASS, do not adjust the asserts to fit, and return the failure for
   a fix round. Watch in particular asserts 16–17: they depend on
   the recovered session's `SubmitAmend` boundary re-samples passing
   against the fake broker, as the existing mode-1 correction does.
3. If proposed hardening P1 or P2 (§4) is adopted in a later round,
   re-run the affected lane (Python execution file for P1; Windows
   execution suite for P2) and re-establish the affected totals
   before quoting them; do not carry the ROUND7 totals across such a
   change.
4. No other lane is owed by this stage: no production code changed,
   so no re-certification of other tasks, broker sessions, or Observe
   evidence is triggered by this stage. Release certification remains
   pending; Live remains disabled; the production trust pin remains
   empty; the native activation reader remains DESIGN-ONLY.

## 7. Files changed

| File | Change |
| --- | --- |
| `docs/handoffs/2026-10-28-az03-native/continuation/round8-stage4-o1-report.md` | This report (the stage deliverable). |
| *(none)* | No production file, no test file, no `suites.json`, no EA guide, no migration script changed. The pytest run's cache directory (`.pytest_cache`) was removed after the run; it is not a source change. |

Guards re-checked and intact (no change): publication increment
ordering unmoved (§1), commit-before-send (§2–§3), journal poison
(§3), management exact-target guard (§2–§3), Observe-only migration,
Live disabled, EffectiveLive Tester-only (unchanged production code;
see Stage 1 §7 for the standing guard audit, which this stage did not
need to re-prove because the guarded files are byte-identical to the
ROUND6 tree for the O1-relevant set).
