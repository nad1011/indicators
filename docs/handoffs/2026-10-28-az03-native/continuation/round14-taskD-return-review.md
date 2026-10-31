# AZ03 ROUND14 — Task D whole-return review + Windows execution package

Date: 2026-10-31, Asia/Bangkok. Worker: Task D worker (single worker, no subagents).
Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`,
base commit `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`.
Local tree: `~/workspace/az03/1fee133/`.

**REVIEW + HANDOFF ONLY.** No source, test, or registry file was changed by this
task. No code fix was implemented, even where a fix is recommended below: the
parent assignment for Task D explicitly forbids implementation, so every
recommended fix is owed to the next lane, not applied here. Nothing was pushed,
merged, force-pushed, or PR'd. No Live action, MT5 run, Telegram send,
production attach, migration commit, or private-state handling occurred.
No native case is called passed anywhere in this document: this machine has no
MT5/MetaEditor/PowerShell/Wine/Windows runner, so **every native case remains
NOT RUN until Windows**, including all ROUND14 cases and all re-runs of earlier
suites on the changed closure.

This document is the Task D return review required by the cross-device plan
(`docs/superpowers/plans/2026-10-30-az03-round14-cross-device-completion.md`,
Task D) and the ROUND14 handoff
(`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND14.md`, return
contract). It does not rewrite old evidence: the Task 1, Task A, Task B, and
Task C reports and reviews are preserved by reference (filenames in §1), and
where this review corrects a claim in one of them, the correction is stated
explicitly rather than by editing the original.

## 1. Evidence read (all in this tree unless noted)

ROUND14 handoff `CONTINUE-HERE-ROUND14.md`; repair plan
`docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`;
cross-device plan `docs/superpowers/plans/2026-10-30-az03-round14-cross-device-completion.md`;
operating-clock design spec
`docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md`; and, under
`docs/handoffs/2026-10-28-az03-native/continuation/`:

- `round14-task1-baseline-report.md` (Task 1 baseline)
- `round14-taskA-c1b-report.md`, `round14-taskA-c1b-review.md` (FAIL: F1 Critical),
  `round14-taskA-c1b-fix-report.md`, `round14-taskA-c1b-fix-rereview.md`
  (F1 + F3 accepted)
- `round14-taskB-acquisition-writer-report.md`,
  `round14-taskB-acquisition-writer-review.md` (FAIL: C1 Critical, I1–I5 Important),
  `round14-taskB-fix-report.md`, `round14-taskB-fix-rereview.md`
  (C1/I1/I3/I4/I5 accepted; I2 open)
- `round14-taskC-adoption-certification-report.md`,
  `round14-taskC-adoption-certification-review.md` (PASS WITH LIMITATIONS: I-1–I-4)

Also spot-checked directly by this worker (not copied from any report):
`mt5/Tests/AZ03/suites.json` (total 3581, see §6); raw `AZAssert(` counts
(clock_provisioning 60, clock_producer 57, clock_integration 48); a grep for
`ValidateCandidate` over `mt5/` and `src/` (zero hits); the ceremony fixtures
`tests/test_az03_native_clock_adoption.py:792-815` (hand-built dicts, see §4);
the candidate-request digest recomputation (787 bytes,
`fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93`, matching
the C1b pin); and `mt5/Include/AZ03/Services/Loop.mqh` (operator-provisioned
`clock-policy.bin` read, `confirmed` flag trusted at line 250, see §4).

Note on the pre-existing `round14-return-status.json`: before this task it held
the Windows lane's f1ddeac-era baseline status
(`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`, Windows Python 2770/22, next task
C1b preflight). That file is replaced by this task's deliverable
(`round14-return-status.json`, §9) as the parent assignment requires; its prior
contents are summarized here so the supersession is traceable, and no other old
evidence file was modified.

## 2. Status call — CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING

**Status chosen: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**

Justification against the ROUND14 handoff's rule: the handoff permits
`IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` **only after ALL remaining
implementation and source reviews are genuinely complete**, and requires
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` until then. That condition is not
met. ROUND13's `CODE_COMPLETE_EXTERNAL_GATES_PENDING` is SUPERSEDED and is not
inherited: the ROUND14 handoff itself superseded it on the reproduced
integration findings, and nothing in ROUND14 restores it. Task C's own review
verdict is PASS WITH LIMITATIONS, not a clean pass, and its limitation I-1
establishes that a whole assigned implementation area — the native Task 4
Stage/Confirm/export ceremony — is NOT implemented at all: native
`clock_lease_policy` Confirm commits on guards + build/reference alone, with no
candidate replay, no `ValidateCandidate` function anywhere in `mt5/` or `src/`
(grep-verified by this worker), no current-quote recheck, and no native
authorized-policy export writer, while `Loop` trusts the operator file's
`confirmed` flag; and Python `confirm_policy` likewise omits the
quote/`ValidateCandidate`/replay checks. An implementation area assigned by the
repair plan (Task 4, checkbox 3) is therefore still open, so the "all remaining
implementation complete" precondition for the reviewed-pending status fails on
its face. The Task D worker's scope (review + handoff only, no code fixes)
cannot close that gap, and a status that implied otherwise would misrepresent
the return.

**This is NOT release certification, NOT native acceptance, and NOT real
Observe evidence.** No native suite has been run on this closure on any machine
in this return; no real Observe (≥2 complete broker trading days + rollover +
accepted setup) exists on the final build; the trust pin remains EMPTY; Live
stays disabled; production stays in Observe. The status above is a code-review
status only.

## 3. Repair-plan checkbox table

Status key (applied to implementation + Python tests + independent code review
in this return; native execution is a separate Windows gate for every row and
does not by itself demote a row, because no native case has run anywhere in
this return):

- **IR** = implemented + reviewed (code, Python tests, and independent review
  complete for the checkbox as written).
- **WL** = implemented with limitations (substantive work done and reviewed,
  but a named qualification, gap, or untested path remains inside the checkbox).
- **OPEN** = not implemented, or its pass criterion fails as specified.

Evidence column names the report/review that evidences the row; "NOT RUN"
means the native side of the row has no execution evidence anywhere.

### Task 1 — Contract freeze, C1a/C1b codecs

| # | Checkbox (short) | Status | Evidence / note |
|---|---|---|---|
| T1-1 | Independent contract review: exact bytes/namespaces vs spec, raw-v2 choice, prototype refusal, orphan/idempotent/trailer | IR | C1b review §2 (codecs verified field-by-field); C1a review/evidence is Windows-reported (codec results at f1ddeac). No dependent implementation preceded the gate. |
| T1-2 | Failing tests: 12 named (raw-v2, prototype, 8 ceremony, request/result bytes) | WL | Raw-v2/prototype tests exist (C1a, Windows). The 8 ceremony tests exist in Python and pass, but on hand-built fixtures, NOT producer/store as the plan requires (see §4); native ceremony tests do not exist. Nothing was weakened. |
| T1-3 | Focused contract/Controller cases; failures = missing behavior, not environment refusal | IR | C1b RED was missing-behavior (ImportError/missing codec functions), 6 failed / 1 passed; GREEN 7 passed. C1a per Windows lane. |
| T1-4 | C1a: raw-v2 encoding/digests, wrapper dispatch, prototype rejection, mirrored fixtures, legacy oracles unchanged | IR | Windows-reported GREEN (contracts 135/0 after RED 135/2); legacy bytes unchanged. Revalidation on the changed closure is a Windows gate (OperatingClock changed since). |
| T1-5 | C1b: candidate/export/transition sidecar codecs only, focused bytes/unknown/partial/EOF cases, independent review | IR | Task A report + FAIL review (F1) + fix + fix re-review (F1/F3 accepted). Codecs untouched by the fix. Native 60 NOT RUN. |
| T1-6 | Ceremony cases explicitly named pending until dependencies exist; never weakened to fake codec milestones | WL | Correctly named pending through Task A; in Task C the 8 Python tests were written, but on hand-built fixtures (T1-2/§4), and the native ceremony is still open. Not weakened, but not genuinely closed. |

### Task 2 — Per-request pair acquisition, monotonic renewal

| # | Checkbox (short) | Status | Evidence / note |
|---|---|---|---|
| T2-1 | Failing provider tests (10 named): 4 quote reads/pair, own-quote enclosure, HTTP 200/204/cache, unique 7200/10800 fit, unchanged policy/lease on failed renewal | WL | Python 11 pass (Task B report/review). Qualification: rollover/minute-boundary case is admitted untested in Python (review M6); candidate-fit 2000/2001 boundary tested on the normalizer only, not the fit check. Native NOT RUN. |
| T2-2 | Native source: server/login/symbol, SymbolInfoTick bid/ask/time_msc, independent observation uptime, WebRequest bracketing, raw_body[] incl. empty 204, no Telegram ops | IR | Task B report + review claim-by-claim verification. Production plumbing gap (AZ03Network never calls SetBoundQuote) answered by the per-request SymbolInfoTick provider, not by SetBoundQuote; SetBoundQuote stays harness-only. Native NOT RUN. |
| T2-3 | Exact normalization pins: mid/ref/p projection, \|p0-p1\|≤2000, anchor, observed_utc, candidate-fit per-quote checks, exactly one authorized offset; fixtures pin rollover, 3000 ms duration, 2000/2001 disagreement | WL | Normalization + candidate-fit midpoint fix verified in both languages (Task B review). Qualifications: rollover vector not actually exercised; 2000/2001 boundary not tested on candidate-fit midpoint (M6). Native NOT RUN. |
| T2-4 | Historical mapping only for bootstrap/candidate validation; renewals use prior continuation; gap cannot be reconstructed; provider-uptime scheduling (300/60 s) | IR | Verified in both languages (Task B review). Native NOT RUN. |
| T2-5 | Focused acquisition cases incl. actual empty-204, failed request, offset change with exposure; zero Telegram ops; reviewed commit + source hashes | IR | Python GREEN; zero Telegram references in the producer path verified. Native NOT RUN; commit/hash step is the pushing agent's (no push in this return). |

### Task 3 — Continuous coverage, immutable writer, bounded replay

| # | Checkbox (short) | Status | Evidence / note |
|---|---|---|---|
| T3-1 | Failing writer/replay tests (19 named) + fault injection at artifact/batch/head/frame boundaries; no publication references incomplete evidence | WL | Python 19 + 4 extra pass (Task B review, re-run 34 → 36 after fix). Qualification: native proves the coalescing mechanism at small scale only; 256/512/768/1024 thresholds at full scale are Python-only evidence. Native NOT RUN. |
| T3-2 | Poll every Step incl. calendar/idle; lease-age/monotonic/agreement/staleness/backwards validation; half-open second+1 rows, no seed/backfill; renewal split; fresh produced uptime + head each valid Step; duplicate quote never resets pair age | IR | Implemented in both languages; native C1 split defect found by review and fixed at both sites (fix re-review accepted). Native NOT RUN — the fix's gating native cases are Windows-owed. |
| T3-3 | Marker before any usable frame; writer restores head + verifies full prefix before next sequence; one transaction; flush order artifacts→batch→head→pointer→frame; candidate/transition in sequence without coverage; full retained-byte counting; atomic preflight under lock | IR | Verified in both languages (Task B review); I5 atomic pointer publish fixed (rewrite flag). Separate availability gap — producer *view* restoration after restart — is carried in §5(e), not counted against this writer checkbox. Native NOT RUN. |
| T3-4 | Streaming full replay on startup + incremental replay per head; exact accepted head/batch/coverage/lineages; suffix to exact accepted head; per-lineage validation; frozen comparison; idempotent repeat; bounded slices; new kind/schema/lineage refuses; prefix corruption refuses | WL | Substance verified in both languages, with one divergence: native `ResetAndVerify` folds the whole prefix synchronously (review M1), not in ≤256-record slices as the plan's startup rule states; Python slices. Native NOT RUN. |
| T3-5 | No O(N²): 1200-step instrumentation, multi-renewal, ≥2 complete 1024-step groups; each batch/body read once; raw step in ≤4 coalesces via cached preimage; restart verifies all bytes in ≤256 slices | WL | Python 1200-step instrumentation passes (batch_reads == batches, decode == retained, ≤4 refs, view ≤424, incremental ≤3 batches). Qualification: instrumentation is Python-only; native startup slicing diverges (T3-4/M1). |
| T3-6 | Coalescing: ≤1024 raw refs, never a coalesce as raw step; group coalesces at 256/512/768/1024 naming full prefix; later coalesce removes wholly-covered rows only after proof; seal at 1024; ≤255 tail rows; gaps/offsets/lineages split groups; 512-segment block; record ≤64 KiB, wrapper ≤1 MiB, split never reduce retention | WL | Rules verified in Python at full scale and natively at small scale (3-step coalesce, 1025-ref/nesting refusals) plus native M2/M3 caveats (payload-only record check; multi-batch refusal instead of split, both fail-closed). Native NOT RUN. |
| T3-7 | 48 h capacity evidence: ≤424 view segments, ≤355572 records, ordinary batch ≤4096, retained raw head ≤768, reserve 128 MiB, total 974716928 leaving 99024896 under 1 GiB; failed component bound fails the test | OPEN | See §5(c) (I2). Measured: ordinary batch 1906 ≤4096 ✓; unwrapped head 350 ≤768 ✓; wrapped (stored) head 817 > 768 ✗; recomputed wrapped total 983184128, reserve 90557696 — feasibility stands but the test as specified does NOT pass under the stored-head reading, and the Python test enforces no wrapped-head bound. Decision owed to the design owner / Windows lane. No bound or test was changed to hide this. |
| T3-8 | `AZClockCoverageAdvanceVerified` direct-step validation + cursor `ProvesCoverageAdvance` over every retained intermediate transition in temporary state; never rewrite final C.previous_digest or synthesize C | WL | Verified in substance in both languages (Task B review). Qualification (review M4): neither replay verifies that a transition record's lineage_id suffix equals `transition-<SHA256(descriptor)>`; both accept any `transition-` prefix with field/generation checks only. Transitions install nothing, so this is a completeness gap, not an authority hole. |
| T3-9 | Focused writer/replay + capacity runs with small injected capacities at the harness boundary, production constants exact; commit only after source review of ordering/linear work | WL | Focused Python runs + independent reviews done; small-injected-capacity harness runs are not separately evidenced in the reports; native NOT RUN; no commit in this return (push needs separate go-ahead + real git diff). |

### Task 4 — Service-file-to-Timer adoption before consumption

| # | Checkbox (short) | Status | Evidence / note |
|---|---|---|---|
| T4-1 | Real integration tests (17 named) with real Loop publication, real LoadOperating, real file store, real Controller.Timer; skipped-frame A/B/C conditions (complete evidence, one commit, exact C bytes; tamper leaves state/feed/regions/attempts unchanged) | WL | Native `ClockIntegrationCases.mqh` exists (48 asserts, all straight-line) covering the Timer/component/journal/bar/orphan cases; Python adoption tests use real producer/store and pass. Qualifications: native NOT RUN; marker-after race is review-only (cannot be triggered deterministically from the harness); Timer block must run inside the 3000 ms window (§5(h)); coalesced 300-row / ≥2-batch expectations assume Task B batching. `failed_commit_keeps_coverage_and_regions` as a Timer-level name is not separately evidenced — the journal-level failed-commit cases are. |
| T4-2 | Journal lifecycle/trailer repair: 6 named tests (fresh flags, trailer across ordinary commits, restart, failed stage keeps old authority, abandoned stage lost, legacy no-trailer bytes) | IR | Native cases + Python `OperatingJournal` mirror pass (40 adoption tests incl. journal cases). Native NOT RUN. Latest-tip access sees exactly the committed checkpoint, never a backward search. |
| T4-3 | Stage = pure local validation + evidence-only request publication, frozen map/policy/challenge; Confirm = refresh account, read/replay candidate, `ValidateCandidate`, recheck unique offset/current quote/expiry/full-flat/resolved/consumed-mapping, commit policy/trailer once; Confirm refreshes pair only for identical staged bytes; export only after commit; crash repair; ceremony negatives using Task 2/3 producer/store, not hand-built summaries | OPEN | **This is the status-blocking open item (see §2, §4).** Python models a subset: `stage_candidate`/`confirm_policy`/`export_authorized_policy`/`repair_export` exist and their refusal tests pass, but `confirm_policy` omits current-quote recheck, any `ValidateCandidate` (none exists in `mt5/` or `src/`), and candidate replay, and checks consumed-mapping for presence only. Native: Panel Stage for `clock_lease_policy` is a preview only; native Confirm commits on guards + build/reference alone; no native authorized-policy export writer exists; `Loop` trusts the operator file's `confirmed` flag. The 8 ceremony tests use hand-built fixtures, not producer/store. |
| T4-4 | Marker-before, committed frame, marker-after exact binding/instance/start-uptime compare; independently refreshed bound quote before acceptance; candidate reads use separate file/request; LoadOperating never falls back from invalid v2 to weaker evidence | WL | Native Timer implements the marker bracket + pre-adoption `Now` with the bound quote; Python `adopt_frame` mirrors the marker bracket. Qualifications: marker-after path is review-only (§5(f)); Python `adopt_frame` skips `now()` when `quote is None` (M-1, mirror-only). LoadOperating fallback nuance verified: v1 fallback only on `local_input_header`, never on corrupt v2. Native NOT RUN. |
| T4-5 | Validate authorized policy, exact head, replayed coverage with cursor; `ProvesCoverageAdvance` before any journal/feed mutation; same-coverage frame updates lease/head/cursor without appending; final checkpoint byte-for-byte equal to target C; stage trailer + commit once before exposing service/view/feed; then `MarkAccepted`; post-commit exact C coverage/lease/head + fresh runtime; failed/pending proof or commit cannot advance anything; orphan crash case (transition-head commit, restart, later old-policy append) | WL | Timer adoption order + Python `adopt_frame` order verified (Task C review §2). Qualifications: I-2 lease-id deviation in the `AZServiceClock` equality path needs an explicit decision (§5(a)) — Timer's own post-commit check still includes lease-id equality; M-5 same-sequence renewal frames are exposed without a checkpoint update (fail-closed via later head-equality refusal). Orphan cases exist natively + in Python. Native NOT RUN. |
| T4-6 | Remove historical-only assumptions: MappedNow/readiness/reconciliation/dormant release checks use independently checked runtime + committed effective mapping; historical overload unchanged for v1; each Confirm/readiness/send-time call checks uptime/marker/quote; preserve successful-check uptime across Accept; gap needs fresh pair, stays uncovered; frame refresh cannot revive old pair | IR | Verified by reading (Task C review §1–2): gap preservation, max-uptime watermark, source binding, Tester-only EffectiveLive untouched, 600/300/3000 + 2000 ms rules unchanged. Documented exception: pre-adoption historical path is a bootstrap watermark seed, never operating evidence. Native NOT RUN. |
| T4-7 | Block new time-dependent feed/strategy/BE actions on operating clock failure; continue bound read-only reconciliation/telemetry and broker-side protection; no close/SL widening, no machine-clock fallback; record unavailable normal source-close decisions so later coverage cannot replay them as new signals | WL | Blocking verified by reading (`Drive` blocks on `MappedNow` failure; no `TimeCurrent`/`TimeLocal` in the operating path). Qualification: the explicit unavailable-decision record was NOT added (§5(g)); mitigation is the Drive block + 15 s source-close window + span-coverage requirement, with BE-path windows still to confirm. |
| T4-8 | Real boundary tests: M5 + H1 completed bar beyond map endpoint, complete span + successor opens, internal gap despite equal endpoint offsets, developing-H1 exemption, no late signal; raw flags/bars, consumed regions/attempts/migration bytes exact; affected native suites serially; independent review before pipeline closure | IR | Native bar cases exist (5 cases in `ClockIntegrationCases.mqh`); Python `bar_boundary` wrapper exists. Native NOT RUN; serial-suite execution is the Windows gate (§8). No late-signal behavior verified by reading for the entry path. |

### Task 5 — Truthful Python evidence certification

| # | Checkbox (short) | Status | Evidence / note |
|---|---|---|---|
| T5-1 | Failing tests: absent/non-list/short chain digests, malformed rows, duplicate/reversed/out-of-head refs, wrong binding/generation/digest, missing interior preimage/body/head, unknown lineage, forged replay summary; F-C4 length tests retained | IR | 15 certification tests pass (Task C review re-run). F-C4 retained. |
| T5-2 | `validate_operating_coverage_shape` — complete typed shape, hex64 chain digests, exact array lengths, strictly increasing refs; result is shape validity only | IR | Implemented + reviewed (Task C review §6); shape-valid real coverage explicitly is not evidence. |
| T5-3 | Replace `certify_operating_coverage` with store + lineages required: actual bound store, exact retained head, replay, complete reconstructed-coverage + authorized-lineage comparison; missing store/lineages = failure, never summary pass; 3 adapters forward or fail closed; historical evaluators independent; clock proof cannot renew economics/release authority | IR | Implemented + reviewed; adapters verified by reading; forged `replay_summary` ignored; `None → failure` default is a legitimate fail-closed reading of the plan wording. Minor hardening note M-3 (explicit policy generation/historical comparison) carried in §5(i). |
| T5-4 | Run only matching Python files with the established interpreter + scoped Ruff; pin cross-language bytes for newly introduced sidecars/normalization fixtures; reviewed commit | WL | Matching files run (touched total 294 passed / 24 failed, all environmental — §7). Ruff: default-rule counts only (no project config in tree — §7); no Windows scoped-Ruff pass claimed. No new sidecar/wire format in Task 4/5, so no new bytes to pin (lineage-id string change only; transition digests unaffected). Mirror gap I-3 (§5(i)) sits in a file this checkbox touches. No commit in this return. |

### Task 6 — Native evidence and actual operator gate (Windows lane)

| # | Checkbox (short) | Status | Evidence / note |
|---|---|---|---|
| T6-1 | Guarded native compilation + affected suites serially on current hashes, incl. file/Timer integration + source validation; reuse unaffected evidence only with exact hash scope; frozen codec/legacy vectors byte-identical | OPEN | Windows lane. No native compile/run in this return. |
| T6-2 | Independent final review of retained preimages, incremental work counts, immutable ordering, all new negative assertions, candidate/export authority; record decisions; do not mark Task 2 done from compile/helper tests | WL | This document is the code-level final review for Tasks 1–5; the evidence-level review (actual retained preimages, Windows counts) cannot happen until T6-1 runs. Decisions recorded in §5, not resolved by fiat. |
| T6-3 | Read-only inspection of actual bound account/private continuity + reviewed finite historical evidence through warmup endpoints, successors, migration watermark; preserve pending orders/positions; missing coverage/full-flat = specific blocker, no guessed DST/UTC or silent empty startup | OPEN | Windows lane / operator. No private state exists on this machine. |
| T6-4 | Only under separately confirmed install/start/Review/Confirm authority: new immutable local setup, fresh economics, reconciled ledger, staged candidate request/result, decoded policy/export/head bytes, unchanged risk/BE/SL/locks; plan grants no attach/confirm authority; operator Confirm rechecks current quote/pair/account; stale Stage inapplicable | OPEN | Windows lane / operator. No such authority was granted or exercised in this return. |
| T6-5 | After valid Confirm: new operating frame strictly above retained service floor from current service/consumer/challenge + post-commit fresh pair; candidate/old-map frames cannot satisfy; continuous coverage + real Observe on the Windows host; Live/Telegram off; migration Observe-only; until this + real-input gate pass, Task 2 stays open with native code evidence listed separately | OPEN | Windows lane / operator. Real Observe ≥2 days + rollover + accepted setup still owed on the FINAL build. |

**Repair-plan tally: 37 checkboxes — 14 implemented+reviewed, 17 implemented-with-limitations, 6 open.**
Open: T3-7 (capacity-768 decision), T4-3 (native ceremony/export), T6-1, T6-3, T6-4, T6-5.
The tally counts code/test/review completeness, not native execution: every row's
native side is additionally Windows-pending (§8).

### Cross-device plan Task D checkboxes

| # | Checkbox | Status | Note |
|---|---|---|---|
| D-1 | Review entire change vs spec, every repair checkbox, all runtime findings; fix Critical/Important issues with regressions; make open issues explicit | WL | Review + checkbox table + open issues are in this document. Scope divergence, stated plainly: the cross-device plan's "fix" clause is overridden by this Task D assignment (review + handoff only, no code fixes), so fixes are recommended and owned in §5, not applied here. |
| D-2 | Run `pytest -q -ra`, scoped/full applicable Ruff, `git diff --check`; report failures/skips individually; native selectors separate | IR | Runs in §7. `git diff --check` cannot run meaningfully: the tree has no `.git` metadata (same limit as every prior review); the pushing agent must run a real git diff vs `1fee133` before any push. |
| D-3 | ONE final stable branch commit + manifest (changed sources, protocol bytes, suite counts vs baseline, affected suites, build assumptions, unexecuted cases, frozen-byte checks, exact commands) | OPEN | Manifest is §6/§8 of this review; the commit itself is owed to the pushing agent (separate go-ahead required; this task pushes nothing). |
| D-4 | Return includes implementation for Tasks 1–5, not another codec-only checkpoint; incomplete code stays CODE_INCOMPLETE; no false code-complete | WL | Tasks 1–3 and 5 code plus Task 4 adoption code are in the return; Task 4 native ceremony/export is not (T4-3 OPEN). Status is therefore CODE_INCOMPLETE, not code-complete. |
| D-5 | Use `IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` only after final implementation/review passes | IR | Applied: the precondition fails (T4-3 open), so the status is NOT used. See §2. |

## 4. Corrected ceremony status (Task C report claim corrected)

**The Task C report's claim is FALSE and is corrected here.** The report states
(all eight ceremony tests) "use the Task 2/3 producer/store (real producer
stream, real cursor-replayed coverage), never hand-built success summaries."
That is not true for the ceremony tests. Verified by this worker by reading
`tests/test_az03_native_clock_adoption.py:792-815`: the eight tests build their
inputs from hand-built `_policy_map()` / `_candidate()` dicts — plain Python
dicts, not a booted Task 2/3 producer, not a file proof store, not
cursor-replayed coverage. (The *adoption* tests in the same file do use real
producer/store; the ceremony tests do not. The Task C review established this
first; this worker re-verified it from the file, not from the review's word.)

**True status of the 8 ceremony tests:**

| Test | Python status | Native status |
|---|---|---|
| `candidate_stage_no_authority` | Exists, passes, on hand-built fixtures | Not implemented |
| `policy_confirm_requires_fresh_candidate` | Exists, passes, on hand-built fixtures; only this one asserts full state byte-identity | Not implemented |
| `candidate_replaced_challenge_refused` | Exists, passes, on hand-built fixtures | Not implemented |
| `candidate_stage_valid_confirm_stale_refused` | Exists, passes, on hand-built fixtures | Not implemented |
| `candidate_pending_order_refused` | Exists, passes, on hand-built fixtures | Not implemented |
| `policy_export_requires_committed_journal` | Exists, passes, on hand-built fixtures | Not implemented (no native export writer exists) |
| `policy_same_ids_wrong_build_reference_refused` | Exists, passes, on hand-built fixtures | Not implemented |
| `policy_export_crash_repair_no_reconfirm` | Exists, passes, on hand-built fixtures | Not implemented |

Precision notes carried from the Task C review: the refusal tests (other than
`policy_confirm_requires_fresh_candidate`) assert the committed trailer stays
`None` (and no policy where applicable); they do not and cannot assert "sends
nothing" or "no accepted service floor change," because the Python mirror
models neither sends nor a service floor. Python `confirm_policy` itself omits
three plan checks: it takes no current bound quote (no quote-agreement
recheck), it calls no `ValidateCandidate` (no such function exists anywhere in
`mt5/` or `src/` — grep-verified by this worker), and it does not replay
candidate proof (its docstring says replay is "in the caller," but no caller in
this tree does it); it also checks consumed-mapping for presence only, not
content, and does not refuse a future `produced_uptime_msc`.

**What a genuine closure requires** (owed to the next implementation lane, not
done here): (1) native Panel candidate-request publication; (2) native Confirm
that reads/replays the candidate, calls a real `ValidateCandidate`, rechecks
the current bound quote, unique offset, expiry, full-flat, resolved, and
consumed-mapping content, and commits policy/trailer once; (3) a native
authorized-policy export writer plus authority descriptor, with export only
after a committed journal; (4) `Loop` journal-verified policy loading instead
of trusting the operator file's `confirmed` flag; (5) ceremony tests driven by
real Task 2/3 producer/store (booted producer, file proof store,
cursor-replayed coverage) in both languages, with the native ceremony tests
run on Windows. Until then, Task 4 ceremony/export is OPEN (T4-3) and the
report's producer/store sentence must not be quoted as evidence.

## 5. Carried-forward decisions and gaps (owner + exact evidence owed)

None of the items below is resolved by this review. Each names an owner and the
exact evidence that would close it. The Task D worker recommends nothing as
approved; recommendations are labelled as such.

**(a) Lease-id deviation — I-2 of the Task C review. Owner: Windows lane /
design owner. RECOMMENDATION ONLY (not an approval).**
Facts: Timer's own post-commit check still includes lease-id equality
(`Controller.mqh` ~line 775, `m_operating.lease.id != staged.lease.id`), so
adopted-C exactness is intact. But the `AZServiceClock` equality path
(`OperatingClock.mqh:2278–2286`) no longer requires lease-id equality: it
requires coverage equality, head equality when the checkpoint head is set, and
`AZClockLeaseStructural` + runtime `Now` freshness. The implementer's Drive()
rationale overstates the case (Timer-adopted frames already share ids); the
case actually unlocked is direct `AZServiceClock` callers (Observe, Driver)
and same-sequence repeats. The Task C reviewer's judgement, which this review
adopts as the recorded judgement (not as this worker's approval): bounded
residual — coverage + head still exactly equal, UTC drift bounded by the
2000 ms quote-agreement rule, and `AZClockLeaseStructural` never validated
lease-id format anyway, so id equality was never a format check.
**Recommendation:** approve the deviation naming the Observe/Driver
same-sequence case, PLUS a new same-coverage/different-lease native test
through `AZServiceClock` (no such test exists today;
`new_fresh_frame_same_coverage` reuses the same lease) — OR restore lease-id
equality in the `AZServiceClock` equality path only, leaving Timer's
post-commit check as-is, so renewals must go through Timer adoption first.
**Evidence owed:** the design owner's explicit approve-or-reverse decision in
writing, plus the new native test run on Windows (or the restored-equality
native run) before any claim that the equality path is plan-conformant.

**(b) Registry-count correction — I-4 of the Task C review. Owner: Windows lane.**
Facts: the runtime summary's `case_count` includes the harness's own
`actual_native_version` assert, per the established convention (ROUND7:
broker_sessions 110 = 34 writer + 75 driver + 1 harness; ROUND5: 35 = 34 + 1).
Current registry values (file-assert counts, `suites.json`): `clock_integration`
**48**, `clock_producer` **57**. Expected runtime values under that convention:
`clock_integration` **49**, `clock_producer` **58**. These pairs must never be
conflated: 48/57 are file counts, 49/58 are predicted runtime counts.
**Evidence owed:** the Windows lane must read the actual summary `case_count`
from a real run of each suite and correct `suites.json` to the OBSERVED
runtime count (expected total 3581 → 3582 if only `clock_integration` moves,
3583 if both move) BEFORE claiming either clock suite passes, because
`validate_native_summary` (`fixtures.py:171`) requires exact registry equality
and would otherwise reject the run. This is fail-closed (a validation
rejection, not an unsafe pass), but it blocks any Windows "suite passed" claim
for these two suites until resolved.

**(c) I2 capacity-768 stored-head reading. Owner: design owner.**
Open design decision, unchanged since Task B: wrapped (stored) head is 817
bytes vs the plan's 768 figure; plan total 974716928 vs wrapped total
983184128; reserve 90557696 under 1 GiB on the wrapped total. Bounded 48 h
feasibility stands on the recomputed total, but the capacity test as specified
does not pass under the stored-head reading (T3-7 OPEN). **Evidence owed:** a
design decision in writing — either restate 768 as the unwrapped-payload bound
and re-derive the total with wrapped heads, or raise the stored-head bound to
≥817 with the total recomputed accordingly — plus a capacity test that
enforces the decided bound on the wrapped head (the current test asserts only
`raw_head ≤ 768` plus the wrapped 48 h total `< 1 GiB`).

**(d) F2 absent-optional cross-language divergence. Owner: design owner.**
Open design decision, unchanged since Task A: Python `_enc_optional_text`
omits an absent `Text` field, while native `AZStateCodeAZOptionalText` always
encodes it, so any real candidate request/result/descriptor carrying an absent
optional (envelope `utc` absent, map `evidence_id` absent) is not cross-language
decodable today — it misaligns decodes in both directions, not merely
byte-differs. Task 4 handles present-optional paths only. **Evidence owed:** a
design decision in writing (change the Python encoder to always emit the Text,
or change the native encoder to omit it — both alter frozen bytes and digests,
and the native side is the frozen one), plus cross-language absent-optional
round-trip tests in both languages. Until then, no claim that absent-optional
sidecars round-trip.

**(e) Producer view restoration after service restart. Owner: next implementation lane.**
Fail-closed availability gap, found in Task C, not fixed: Python
`ProofWriter.begin` restores head/next_sequence/last_digest but NOT `_view`,
so a restarted service's `Coverage()` is empty while its head is restored and
Timer refuses its frames by coverage mismatch; the native producer view rows
are likewise in-memory only. Post-restart frames are refused (safe) but the
service cannot resume adoption (unavailable). **Evidence owed:** producer view
restoration from the writer head (replay head → view rows) or an equivalent
recovery step, implemented in both languages, with a restart test (restart,
publish, Timer adopts) run in Python and on Windows.

**(f) Marker-after race. Owner: Windows lane (review-only).**
The Timer marker-after re-read path exists and poisons on mismatch, but no
test exercises it: triggering it requires replacing the marker file between
the two reads inside one `Timer()` call, which the harness cannot do
deterministically. **Evidence owed:** a review-only sign-off of the code path
plus, if the Windows lane finds a deterministic trigger, a test; until then the
path stays review-only and must not be described as tested.

**(g) No unavailable-decision records. Owner: next implementation lane / Windows lane.**
Mitigated, not closed: `Drive` blocks entirely on `MappedNow` failure; the
setup-entry path additionally requires the decision to fall within a 15-second
source-close window (`Controller.mqh:307-308`), so a decision blocked during an
outage cannot later be replayed as new through that path; operating bar
readiness requires complete span coverage (an internal gap refuses despite
equal endpoint offsets). **Evidence owed:** confirmation that the equivalent
window holds for BE/management paths, not just entry, before this item closes;
or implementation of the explicit durable unavailable-decision record the plan
asks for. Until then, do not claim blocked decisions are recorded.

**(h) Timer block 3000 ms freshness window on Windows. Owner: Windows lane.**
The integration Timer block scripts fake uptimes from live `GetTickCount64()`,
so the whole Timer block must execute inside the 3000 ms freshness window; a
slow Windows host could false-fail it. This is inherent to the production rule,
not a test defect to paper over. **Evidence owed:** a Windows Timer-block run
that completes inside the window (or a documented slow-host finding, treated
as a writer/host finding, not a test typo fix).

**(i) Python mirror gaps + Task C minors. Owner: next implementation lane.**
- **I-3 `service_clock_operating` mirror gap:** Python
  `service_contracts.py:3034-3073` calls `coverage_append` for any non-empty
  coverage, which refuses byte-identical coverage (previous_digest must equal
  the original digest, sequence must advance). The native equality path
  (same-coverage frames are equal, not appends) has no Python mirror.
  Fail-closed, test-only impact (the function is used by tests, not by a
  production path). **Evidence owed:** a mirrored equality branch
  (coverage-equal + head-equal + structural lease + runtime `Now`) with a
  same-coverage Python test.
- **Task C minors (all mirror/test-only, production unaffected):**
  `adopt_frame` skips `now()` when `quote is None`; no post-commit re-check in
  Python (native Timer has one); unused `clock_now` parameter; discarded
  poison flag on post-commit `mark_accepted` failure (journal already
  committed, catching caller holds stale state — native poisons the
  controller instead); Python vs native `max_uptime` divergence on gap
  refusal (native updates before the gap check, Python only on success);
  `certify` lineage check could compare generation/`historical_digest`
  explicitly (M-3, defense in depth); Timer same-sequence renewals expose
  `m_service` without a checkpoint update (M-5, fail-closed via later
  head-equality refusal). **Evidence owed:** mirror fixes + tests for each,
  or explicit deferral with reasons; none blocks the Windows lane, but none
  is closed by this review.

Also carried (from Task B/C, unchanged): the frozen-step native case caveat
(`clockprod_unaccepted_old_suffix_never_expands_frozen_lineage` expects
`operating_frozen_lineage`, but by code-reading the step reaches the step-row
check — Windows must confirm what it actually returns); the adopted
checkpoint's lineages remain the policy-authorization lineages (Timer does not
synthesize a producer lineage; replay uses the learn path when checkpoint
lineages are empty — a Task D decision, recorded here as open); generation-only
lineage sites are fixed (Loop records, recovery old/new) and no live checkpoint
exists to migrate, but the "no adoption-path fixture depends on the old form"
check must be scoped to adoption paths (several fixtures still literally use
`"lineage-1"` in view/empty-lineage tests, where the anti-aliasing check is
gated off and the form does not matter).

## 6. Change manifest, frozen-byte checks, suite counts

### Changed files in ROUND14 (from the Task A/B/C reports; no git diff exists in this tree)

Created (native): `mt5/Include/AZ03/ClockProvisioning.mqh`,
`mt5/Tests/AZ03/ClockProvisioningCases.mqh`,
`mt5/Include/AZ03/Services/ClockProducer.mqh`,
`mt5/Tests/AZ03/ClockProducerCases.mqh`,
`mt5/Tests/AZ03/ClockIntegrationCases.mqh`.
Created (Python): `src/az03_native/clock_producer.py`,
`src/az03_native/clock_adoption.py`,
`tests/test_az03_native_clock_producer.py`,
`tests/test_az03_native_clock_producer_extra.py`,
`tests/test_az03_native_clock_adoption.py`,
`tests/test_az03_native_operating_certification.py`.
Modified (native): `mt5/Include/AZ03/OperatingClock.mqh`,
`mt5/Include/AZ03/Services/ClockEvidence.mqh`,
`mt5/Include/AZ03/Services/Transport.mqh`,
`mt5/Include/AZ03/Services/Loop.mqh`,
`mt5/Include/AZ03/ServiceInputs.mqh`,
`mt5/Services/AZ03Network.mq5`,
`mt5/Include/AZ03/Controller.mqh`,
`mt5/Tests/AZ03/ClockMaintenanceCases.mqh`,
`mt5/Experts/AZ03Harness.mq5`,
`mt5/Tests/AZ03/suites.json`,
`scripts/test_az03_mql5.ps1`.
Modified (Python): `src/az03_native/service_contracts.py`,
`src/az03_native/control_pack.py`, `src/az03_native/observe.py`,
`src/az03_native/broker_driver.py`, `src/az03_native/broker_sessions.py`,
`tests/test_az03_native_service_contracts.py`,
`tests/test_az03_native_control_pack.py`,
`tests/test_az03_native_observe.py`,
`tests/test_az03_native_broker_driver.py`,
`tests/test_az03_native_broker_sessions.py`.
Plus this task's three deliverables (review, return-status JSON, ROUND15 handoff
draft) under `docs/handoffs/2026-10-28-az03-native/continuation/` and
`docs/handoffs/2026-10-28-az03-native/` respectively. No other file was changed
by Task D.

### Frozen-byte checks performed by this worker

- Recomputed the C1b candidate-request payload from the Python mirror:
  787 bytes, SHA256 `fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93`
  — MATCHES the C1b pin. (Request/descriptor/result/authority pins were
  independently recomputed in the Task A fix re-review; result 1321 /
  `65376130…`, authority 186 / `b4feaef5…`, descriptor 2216 / `d9d0fdf9…`.)
- `clock-policy-v1` bytes: no Task A/B/C change touches the confirmed-policy
  payload encoder; the C1b native case pins its digest/length, and no report
  records a change. No byte change claimed beyond the reports' statements.
- No legacy codec, StateCodec, migration byte, frozen evidence, trading rule,
  risk (USD1000/order on original USD100000 for this plan), TP 2.25R, SL, BE,
  regional lock, daily 3%, floor 90000, or buffer 200 change is recorded in any
  Task A/B/C report or review, and none was made by Task D. The one deliberate
  string change is the lineage-id form for newly created recovery checkpoints
  (`lineage-<generation>-<policy_digest>`); transition digests and lineage
  roots are unaffected (computed from map/policy/consumed digests, not ids).
- No git diff was possible in this tree (no `.git` metadata). The pushing
  agent must run a real git diff vs `1fee133` before any push and must confirm
  the changed-file list above against it; a blob-SHA comparison is not a diff.

### Suite counts (registry, `suites.json`, recomputed by this worker)

Baseline at `1fee133` (Task 1): total 3413. ROUND14 deltas:
`clock_provisioning` +60 (Task A), `clock_producer` +57 (Task B: 56 + 1 lineage
case in the fix), `controller` 329 → 332 (+3, Task C corrected fixture segment),
`clock_integration` +48 (Task C). All other suites unchanged (spot-checked:
contracts 135, state 103, services 348, broker_sessions 133, execution 234).
**Current registry total: 3581** (3412 expected pass + 1 expected failure in
smoke-red, on the registry's own arithmetic; the 3581 sum is exact).
Predicted runtime totals under the I-4 convention: 3582 if only
`clock_integration` corrects to 49, 3583 if `clock_producer` also corrects to
58 — to be set from OBSERVED runtime counts, never asserted in advance.
Raw `AZAssert(` counts re-checked by this worker: clock_provisioning 60,
clock_producer 57, clock_integration 48 — matching the registry file counts,
not the predicted runtime counts.

### Build assumptions

No MT5/MetaEditor/PowerShell/Wine/Windows runner exists on this machine; no
native compile or run is possible here. Python 3.12.3, pytest 9.2.0,
cryptography 50.0.2 (matches the ROUND6 lock), Ruff 0.17.3 (user-site installs
outside the tree). The tree is partial by fetch rule (no `.tmp`, no contracts/
directory, no oversize vector files, no legacy test modules outside the
allow-list) — see §7 for how that bounds every Python number below.

## 7. Verification runs by this worker (exact counts, never copied Windows numbers)

All commands run from `~/workspace/az03/1fee133/`. No source/test/registry file
was modified for these runs. Pytest/Ruff caches created by the runs were removed
afterwards (the tree hash in §9 excludes cache directories regardless).

### 7a. Full pytest — environmentally BLOCKED, NOT passed

Command: `PYTHONPATH=src python3 -m pytest -q -ra` (the tree has no pytest
config and no venv; `PYTHONPATH=src` is the documented invocation).

Result: **collection INTERRUPTED: 2 skipped, 12 errors, 0 tests run.**
The 12 collection errors are all the same root cause, identical to the Task 1
baseline: `ModuleNotFoundError: No module named 'test_h1_m5_structure'` (and,
via the same chain, `test_h1_m5_account`) — legacy test modules outside the
fetch allow-list, imported via the `test_az03_mt5_*` chains. The 12 files:
`test_az03_mt5_account_reconnect`, `test_az03_mt5_clock_recovery`,
`test_az03_mt5_closed_trade`, `test_az03_mt5_execution`,
`test_az03_mt5_manual_be`, `test_az03_mt5_price_risk`, `test_az03_mt5_risk`,
`test_az03_mt5_runtime`, `test_az03_mt5_safety`, `test_az03_mt5_strategy`,
`test_az03_mt5_volume_recovery`, `test_az03_native_send_exclusion`.
The 2 skips are the Playwright-gated browser tests (`test_az03_mt5_web_browser`,
`test_az03_native_monitor_browser`; `playwright` not installed).
**A full-suite pass is NOT claimed.** The Windows 2770 passed / 22 skipped
figure (at f1ddeac, a different closure) is NOT reproduced here and must not
be quoted as this machine's result.

### 7b. Scoped full run (12 collection-error files ignored) — for triage only

Command: same as §7a plus `--ignore` for each of the 12 files above, with
`PYTHONPATH=src:tests` (needed because `test_az03_native_clock_producer_extra`
imports helpers from the main producer test file).

Result: **258 failed, 703 passed, 34 skipped, 22 errors** (28.67 s).
Against the Task 1 baseline scoped run (257 failed, 606 passed, 34 skipped,
22 errors): passed +97, which is the net ROUND14 test growth (C1b 7, producer
36, adoption 40, certification 15, minus expectation changes that moved
summary-pass cases to fail-closed); failed +1, not isolated to any ROUND14
file. The failure bulk is the known environmental set: missing
`contracts/az03-native-v1.schema.json` /
`contracts/az03-verifier-dependencies.json` (e.g. all 14
`test_az03_native_trust_record` failures are that missing file, verified by
failure text), missing `.tmp/az03-native-reference-final/manifest.json`,
missing migration inputs, missing legacy vector modules, `powershell` not
found, and `ctypes.windll` absent on Linux. The 8 untriaged assertion/regex
diffs and unclassified nodes from the Task 1 baseline were not re-triaged
here; they are NOT called environmental and NOT called passes. This scoped
run is a triage aid, not a pass: **do not quote 703 passed as a suite result.**

### 7c. ROUND14 touched-file run — matches the Task C review exactly

Command: `PYTHONPATH=src:tests python3 -m pytest -q` on the 9 touched test
files (adoption, certification, producer, producer_extra, service_contracts,
control_pack, broker_driver, broker_sessions, observe).

Result: **294 passed, 24 failed — identical to the Task C review's own
re-run** (196 passed first command + 98 passed / 24 failed second command).
The 24 failures, verified by node name and cause, are all environmental /
pre-existing and zero are on Task C paths:
- `service_contracts` (4): 3 × `powershell` not found (provisioner tests),
  1 × missing contracts schema.
- `broker_sessions` (1): contracts schema + frozen reference absent (valid
  manifest pending branch).
- `observe` (19): 17 × missing `.tmp` manifest, 2 × pre-existing untriaged
  adapter asserts (`test_migration_adapter_passes_real_receipt_and_refuses_tamper`,
  `test_monitor_adapter_passes_fresh_and_refuses_stale_and_tamper`), neither
  calling any Task C function.
Focused ROUND14 groups inside that total, all passing: adoption 40,
certification 15, producer 32 + extra 4 (= 36), C1b 7 (inside
service_contracts/control_pack files), control_pack 44, broker_driver 61.

### 7d. Ruff — raw default-rule results, no project config

No `pyproject.toml`, `ruff.toml`, or `setup.cfg` exists in this tree, so every
Ruff number below is a DEFAULT-rule diagnostic count, not a project-config
pass, and nothing was auto-fixed (`--fix` never applied).

- Scoped Ruff on the 16 changed Python files (7 `src/az03_native/` modules +
  9 test files listed in §6): **83 errors.**
- Full applicable Ruff (`python3 -m ruff check src/az03_native/ tests/`):
  **518 errors** (vs the Task 1 baseline's 461 on the same directories — the
  increase is new ROUND14 code measured under default rules, not a regression
  claim under any project config).
- The Task C report's scoped counts (12 new-file / 40 touched-file) were NOT
  independently re-run by the Task C review and are neither confirmed nor
  disputed here; the 83-error scoped count above is this worker's own run over
  a wider file set (all 16 changed Python files) and is not comparable to
  either Task C figure. No Windows scoped-Ruff pass under the project's own
  config is claimed.

### 7e. `git diff --check` — cannot run meaningfully

The tree has no `.git` metadata, so neither `git diff` nor `git diff --check`
can run against `1fee133` here. This is the same limit recorded by every prior
review. **The pushing agent must run a real git diff vs
`1fee1330b9ae42e6d9ed34d36ef928b798b5ef80` before any push** and confirm the
§6 file list against it. A blob-SHA comparison is not a substitute.

### 7f. Secret scan

Scanned the new/changed files referenced in §6 for private bindings,
credentials, account numbers, keys, fingerprints, ledger content, and binary
blobs. Result: **CLEAN.** The only keyword hits are `import secrets` and a
test-fixture nonce generated by `secrets.token_hex(16)` in
`src/az03_native/service_contracts.py` (test code, not a credential), plus the
placeholder digests `a`×64 / `b`×64 / `c`×64 in fixtures (not keys). No private
value appears in this review, the return-status JSON, or the ROUND15 handoff
draft. No `.tmp`, binding, credential, account journal, or terminal file
exists in this tree.

## 8. Minimal ordered Windows acceptance run (exact commands/selectors in order)

Run serially through `scripts/test_az03_mql5.ps1` — never two native validators
together, never reuse pre-change proofs for changed code. Start with the
dependency-order suites, then the rest as dependency changes require. Exact
suite selectors are the `suites.json` keys.

1. **Compile the harness with every new define** (MetaEditor): confirm
   `AZ03_CLOCK_PROVISIONING_SUITE`, `AZ03_CLOCK_PRODUCER_SUITE`, and
   `AZ03_CLOCK_INTEGRATION_SUITE` all compile — the C1b F1 defect was silent
   without its define, so an uncompiled define is not evidence.
2. **Affected native suites serially, in this order:**
   `contracts`, `state`, `services`, `controller` — then `clock_provisioning`
   (expect file count 60; correct the registry to the OBSERVED runtime count
   per §5(b) before claiming a pass), `clock_producer` (file count 57;
   gating cases `clockprod_renewal_split_shared_quote` and
   `clockprod_renewal_split_replay_ready` must pass; confirm the frozen-step
   case's actual return code), `clock_integration` (file count 48; Timer
   block inside the 3000 ms window per §5(h)) — then `feed`, `replay`,
   `risk`, `management`, `execution`, `observe`, `broker_sessions` as
   dependency changes require. Confirm the registry total (3581, or the
   I-4-corrected total) and 0 unexpected failures per suite; the single
   expected failure is smoke-red only.
3. **Proof revalidation:** re-run the current-source validator on the final
   bytes; confirm frozen generated codec + legacy vectors byte-identical;
   confirm the I-4 registry correction (§5(b)) is in the validated closure;
   confirm no suite count is claimed from file asserts alone.
4. **Full pytest on the frozen source** (Windows, full tree incl. contracts/
   and `.tmp` reference inputs that this machine lacks): the frozen-source
   result, with failures/skips by node, replaces every Linux number in §7.
   Do not carry the Linux 294/24 or 703 numbers forward as Windows evidence.
5. **Installer / monitor:** run the real PowerShell installer and the real
   monitor (read-only checks) on the final build; record actual outputs.
6. **Operator Confirm:** fresh bound config with valid historical warmup and
   successors, fresh economics, reconciled ledger — then operator native
   Confirm (rechecking the actual current quote/pair/account; a stale Stage
   is inapplicable). This step requires its own separately confirmed
   authority; the repair plan grants no attach/confirm authority by itself.
7. **Migration Import/Commit:** producing a real `committed_native` receipt
   read from MT5, never fabricated. Until this receipt exists, migration is
   not committed and Task 14 is not complete.
8. **Real Observe on the FINAL closure/config identity:** ≥2 complete broker
   trading days + 1 rollover + 1 real accepted setup. Any change to final
   source/config after Observe starts requires an explicit affected-evidence
   assessment and recollection; Observe on an earlier closure does not count.
9. **Trust ceremony C1–C8:** real independent reviewer/key owner/channel;
   certify only genuine final evidence. The production trust pin is EMPTY
   today; no fixture key may be created or pinned.
10. **Signed review / trust / certificate:** independent final review of the
    actual Windows evidence (retained preimages, incremental work counts,
    immutable ordering, all new negative assertions, candidate/export
    authority), signed review record, trust record, and certificate — only
    after steps 1–9 pass.
11. **User Live decision:** separate user decision in MT5. Live stays disabled
    until then, regardless of steps 1–10.
12. **Telegram:** only with separate permission. Telegram stays disabled
    otherwise; no real send is authorized by this return.

If any step finds a fresh runtime defect: fix, independently review, and
retest the affected suites — never weaken a test to avoid a handoff, never
relax a guard (600/300/3000, 2000 ms agreement, 3000 ms freshness, full-flat
Confirm) to make a fixture pass.

## 9. Final tree SHA-256 (NOT-FINAL) + method + return-status pointer

Method (ROUND13 method, as instructed): SHA-256 over the sorted list of
per-file SHA-256 lines (`<hex>  <relative path>`, one line per file, sorted by
relative path) for all files under `~/workspace/az03/1fee133/`, excluding
`__pycache__/` directories, `.pytest_cache/`, `.ruff_cache/`, `.tmp/`, and
`*.pyc` files. Computed AFTER writing this review and the ROUND15 handoff
draft, and BEFORE writing `round14-return-status.json` (so the JSON itself is
not in the hashed set — see the recompute note below).

- **Final tree SHA-256 (NOT-FINAL):**
  `0d36ad50eb8bd8301a0bf2e6a0e3d494e4b451c61be51e6a12c3afbf6986f1dc`
  (1079 files in the hashed set).
- **Label: NOT-FINAL until Windows closure runs.** Hash provenance, stated
  exactly so it is verifiable: this value was computed by the ROUND13 method
  over the tree in which this review carried the previous hash value
  (`789cd989…`, itself computed the same way one step earlier) and the
  ROUND15 draft was final, but before the return-status JSON was replaced —
  so the hashed set contains the PRIOR (f1ddeac-era)
  `round14-return-status.json`, not the new one, and inserting this hash
  string into the review itself postdates the computation. The recorded
  value is therefore the pre-insertion, pre-JSON hash. After the new JSON is
  written, the pushing/Windows agent must recompute the hash over the full
  tree (including the new JSON) and record that recomputed value as the
  frozen-source hash. Any later file change invalidates this hash.
- **Source commit:** `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`
  (branch `feature/az03-native-mql5`, repo `nad1011/indicators`).
- **Machine-readable companion:**
  `docs/handoffs/2026-10-28-az03-native/continuation/round14-return-status.json`
  (status, reason, source commit, tree hash + label + method, target runtime,
  gate results, remaining operator actions with owners, raw evidence
  inventory, rollback, `live_enabled: false`, `production_mode: "Observe"`,
  skips/refusals/open reviews, secret-scan result, and the recipient
  acceptance runbook with an explicit statement that the runbook is NOT
  sufficient today).
- **Next handoff draft:**
  `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND15.md`
  (Windows lane first, then any further implementation).

## 10. Task D integrity statement

- Only three files were written by this task: this review, the return-status
  JSON (§9), and the ROUND15 handoff draft. No source, test, or registry file
  was modified; no file outside those three was created or edited in the tree
  (pytest/Ruff caches were removed after the runs).
- Nothing was pushed, merged, force-pushed, or PR'd. No Live action, MT5 run,
  Telegram send, production attach, migration commit, or private-state
  handling occurred. No private value appears in any deliverable.
- Every native case in this return is NOT RUN. Every Python number in §7 is
  this worker's own run on this partial Linux tree, not a Windows number.
- **Task 15 / release is NOT complete. Live stays disabled. Production stays
  in Observe. Windows gates remain pending until real Windows runner/operator
  execution provides them.** A chat permission alone does not satisfy any
  Windows or MT5 gate.
