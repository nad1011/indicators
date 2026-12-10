# ROUND16 P2 + P4 — INDEPENDENT REVIEW of the coalesce digest fix and the controller recovery/phase/latency items

Date: 2026-10-31, Asia/Bangkok. Reviewer role: independent reviewer only.
Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
`2c8e2909afedfbe9aaba58f49827a68fdd8e427a`. Local tree reviewed:
`~/workspace/az03/2c8e290/` (the implementer's P1+P3-reviewed + P2+P4
tree). **This review modified no source, test, or registry file; the
only file written by the reviewer is this report. No push was made.**
Live DISABLED, production Observe-only, migration Observe-only, Telegram
disabled, no production EA install/attach, no MT5 migration commit, no
cutover, no real Telegram send, no evaluation test trades, no deleting
halt/ledger, no weakening any guard, no loosening the 258 bound, no
fake/synthetic Observe evidence, no fabricated receipt/key/reviewer
identity, no self-approved trust, no changing proof/hash/nonce, no
native approval inferred from Python/static tests, no optimisation, no
financial rerun, no Pine/frozen-data edits, no gpt-6-astra, no private
data in this report.

Read in full before reviewing: the implementer's report
(`round16-taskP2P4-coalesce-controller-report.md`), the ROUND16 handoff
(`CONTINUE-HERE-ROUND16.md`, First priorities 2 and 4), the Task 1
baseline report, and the P1P3 implementer report and its review
(`round16-taskP1P3-path-review.md` — verdict ACCEPT WITH LIMITATIONS;
its counting convention and its services-fixture OPEN item bind this
review). Every claim below was checked by direct inspection of the
changed code and by real diffs against the remote 2c8e290 blobs
(GitHub MCP `get_file_contents`), not by trusting the implementer's
paraphrase.

## VERDICT: FAIL — on one narrow, easily fixed registry finding

**No Critical safety issue was found.** The P2 native fix is correct
as written (§1), the Python mirror fix is correct (§2), the P4
recovery fix is fixture-only and correct at code level (§4), the two
decisions owed are both APPROVED (§1.5, §4.5), and leaving the phase
failures and the latency gap OPEN is correct (§5, §6). **There is no
code defect in P2 or P4 that requires rework.**

The FAIL rests on exactly one Important finding, **I1 (§7)**: the
implementer's recount is wrong. `suites.json` says `clock_producer`
77, but under the counting convention established by the P1P3 review
(literal asserts + 1 harness runtime assert) the correct value is
**78**, and the correct total is **3610, not 3609**. The implementer's
"pre-existing off-by-one" correction is a misreading: 73 literal + 1
harness = 74 was correct, not an error. A wrong registry count will
trip the Windows runner's count gate for the producer suite, so a fix
worker must correct that one number (and the report's recount
paragraph) before the next implementer or the Windows lane uses this
tree. Nothing else in this review blocks that fix worker, and no
further full review is needed after it: the fix worker verifies the
single number and the recomputed total, and the tree then stands as
reviewed here.

**All 6 new native assertions and the changed recovery case are NOT
RUN on this Linux machine (no MT5/MetaEditor) and must never be
reported as passed; they are WINDOWS-PENDING.** Native compilation is
likewise unproven here (brace/paren balance was checked by a scanner
in §8, which is not compilation). Status remains
CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING: P2+P4 do not complete
coalesce-adjacent work beyond this fix, ceremony/export, or any
external gate.

## 1. P2 native fix — VERIFIED CORRECT, with one report-precision correction

File: `mt5/Include/AZ03/Services/ClockProducer.mqh`, `Poll`, step path.
The real diff against the remote 2c8e290 blob is a **single hunk**
(old lines 438–442 → new lines 438–450). Everything else in the file
is byte-identical to base, which proves the scope claims directly:

- **Post-commit rebuild removed.** The old code called
  `BuildRecords(kinds,lineages,payloads,full_records,error)` after
  `CommitBatch` and published `full_records[2].digest`. That call is
  gone. Remaining `BuildRecords` calls on the Poll path are only the
  definition (line 92), the pre-commit call inside `CommitBatch`
  (line 107), and the pre-commit step-digest call (line 406). No
  `BuildRecords` call remains on the Poll path after commit.
- **Published digest is the committed writer digest, not a rebuild.**
  New code (lines 447–450) reads `m_writer.Head(committed_head)` and
  sets `m_pending_view_digest = committed_head.last_digest`, and
  `ApplyCoalesceToView` (lines 139–143) publishes exactly
  `m_pending_view_digest` as the coalesce view digest. Writer
  `CommitInner` (`OperatingClock.mqh` lines 2126–2136) sets the staged
  head's `last_sequence`/`last_digest` to the final committed
  record's sequence/digest and advances `m_head` only after the
  pointer publish, so the head digest IS the coalesce record digest
  when the coalesce is the final record of the batch.
- **Sequence requirement is real and exact.** Line 448 requires
  `committed_head.last_sequence == coalesce_seq`, where
  `coalesce_seq = base+2` was fixed pre-commit (line 422) from the
  pre-commit writer sequence. On mismatch (or a failed head read)
  Poll returns `AZFail(error, "operating_coalesce_commit", ...)`
  (line 449): Poll returns false, `stepped` is not set,
  `m_last_quote` is not advanced, and `ApplyCoalesceToView` is not
  called — fail-closed, no coalesced view row published.
- **Pre-commit code and commit-failure rollback are untouched.** The
  diff contains no change to the tentative view append, the
  pre-commit `BuildRecords` for the step digest, the
  `CoverageDigestNow` prior-digest computation, or the
  `CommitBatch`-failure block that resizes the view arrays back to
  `vn` and returns false. Behaviour on commit failure is identical
  to before.
- **Report-precision correction M1 (non-blocking).** The report says
  the capture happens "immediately after successful commit and before
  any further mutation". Literally, the group append (lines 433–434:
  `m_group_steps`/`m_group_rows` grown by one) happens BEFORE the
  head capture (line 448), in both the old and the new code. The
  capture is therefore immediately after commit *and the
  writer-independent group append*, not before any mutation at all.
  This is harmless — the writer head cannot be affected by producer
  group arrays — and it matches the report's other, accurate
  statement that the new error sits in the same structural position
  as the old post-commit `BuildRecords` failure (after the group
  append). The fix worker should correct the wording; no code change
  is needed. A related consequence, also shared with the old code and
  therefore not a regression: on a head-capture failure the group is
  already appended and the tentative view row remains un-coalesced,
  exactly as on an old post-commit `BuildRecords` failure.

### 1.5 Decision owed: `operating_coalesce_commit` — APPROVED, keep it

The new defensive error is genuinely unreachable in practice and its
introduction is justified; it does **not** add a reachable failure
mode and must **not** be removed:

- After a successful `CommitBatch` of exactly three records,
  `CAZClockProofWriter` has `m_has_head == true` (set only after
  pointer publish) and `m_head.last_sequence` equal to the final
  record's sequence, which is `base+2 == coalesce_seq` by
  construction of the batch (`CommitBatch` builds records from
  `NextSequence()` and `CommitInner` enforces consecutive sequences
  and the previous-digest chain). `Head()` (line 2057) returns that
  head whenever `m_has_head` is true.
- A mismatch would require a second writer mutating the same writer
  between `CommitBatch` and `Head` in single-threaded MQL flow, or a
  writer subclass overriding `Head` — `m_writer` is a concrete
  `CAZClockProofWriter*` (line 65), and no such subclass exists in
  this tree. The only remaining theoretical trigger is memory
  corruption, which no error code could handle better.
- The error replaces, in the same position, the old post-commit
  `BuildRecords` encode-failure path (also unreachable in practice:
  the same records had just encoded successfully pre-commit), with
  the same partial-state shape on failure (see §1). A dedicated code
  is strictly more diagnosable than reusing `operating_encode` for a
  head mismatch. **Decision: APPROVED.**

## 2. Python mirror fix — VERIFIED CORRECT, RED→GREEN independently confirmed

File: `src/az03_native/clock_producer.py`. The real diff against the
remote 2c8e290 blob shows the P2 hunks exactly as claimed (the other
hunks in that diff are the P1P3 changes, already reviewed):

- **Old behaviour confirmed from the base code.** Old
  `_maybe_coalesce` installed group state before commit: on a
  non-threshold step it set `self._group_steps = group` and returned
  `None`; on a threshold step it set
  `self._pending_coalesce = (group, row)` and
  `self._group_steps = group` before returning the coalesce record.
  `poll()` therefore consumed the step's group slot even when the
  following `writer.commit` raised.
- **New behaviour.** `_maybe_coalesce` (lines 1889–1933) now computes
  but never installs: it returns
  `(record-or-None, group, coalesce-row-or-None)`. `poll()` (lines
  1785, 1802–1804) installs `_group_steps = coalesce_group` and, in
  the coalesce branch, `_pending_coalesce` only after
  `writer.commit` succeeds, and before `_apply_step_view` — which is
  required because `_apply_step_view` (line 1940) reads the group
  length to set the group's first row. `_pending_coalesce` is
  initialised in `__init__` (line 1457).
- **520-vs-521 mechanism checks out, and was re-proven.** After a
  failed 256th-step commit under the old code, the group already held
  256 entries including the failed step's sequence; the retry
  recomputed the same step sequence (writer never advanced), grew the
  group to 257 entries with a duplicate, hit no threshold (257 is not
  in 256/512/768/1024), and committed only quote+step (2 records)
  instead of quote+step+coalesce (3), landing at 520 instead of 521.
  This reviewer reproduced it: the retry test run against a scratch
  copy with only the P2 hunks reverted to the old installing
  behaviour FAILED with `assert 520 == 521`, exactly as claimed;
  against the fixed tree it passes, with exactly 256 distinct step
  references. The failure-preservation test passes under both
  versions, as expected (it does not retry).
- **Gap-reset parity preserved.** The gap reset in `poll()` (lines
  1781–1784: `_group_steps = []`, `_group_start_row = None` before
  counting the step) still mutates pre-commit, exactly as native
  does (native resets `m_group_steps`/`m_group_rows`/`m_group_coalesce_proof`
  pre-commit at lines 373–380, and its commit-failure rollback
  restores only the view arrays). That pre-commit loss on a failed
  commit after a gap is native parity, not a new divergence, and the
  implementer correctly did not "fix" it.
- **No other producer behaviour changed.** The P2 hunks touch only
  `_maybe_coalesce`, its call site, and the `__init__` line. All
  other poll state advances (`_last_observation_uptime`,
  `produced_uptime_msc`, `_last_quote`, split handling) still happen
  only after commit success.
- Minor observations (non-blocking, no fix demanded): (a) new
  `_maybe_coalesce` no longer clears a stale `_pending_coalesce` at
  entry as the old code did — there is no reachable stale path,
  because `_apply_coalesce_view` consumes the pending value in the
  same poll that installs it, so this is recorded for the next
  Python worker only; (b) `poll()` line 1805–1806 carries a dead
  expression (`chained[...] if False else self._step_digest(...)`) —
  harmless, readability only, optional cleanup.

## 3. RED demonstration honesty — LEGITIMATE, with Windows work still owed

- The Python producer never had the native defect (it chains and
  commits the same records it applies to the view), so the Python
  256-step test is a regression guard, not the RED case. The
  implementer says so explicitly, and this review agrees.
- The RED mirror (`test_old_postcommit_rebuild_digest_differs_from_committed`)
  is a legitimate algorithm demonstration, not an overclaim: it
  builds a real 3-record batch with the real record builders
  (`quote_record`, `step_record`, `coalesce_record`), the real
  encoder (`encode_proof_record`), and a real `ProofWriter` on a real
  `MemoryProofStore`, then re-runs the same builder logic from the
  advanced writer state (next sequence, last digest) exactly as
  native `BuildRecords` does (base from `NextSequence()`, chain from
  `LastDigest()`). The rebuilt coalesce record necessarily differs
  (sequences shifted by +1/+2/+3, chain rooted at the committed
  digest), so its digest differs from the committed digest and from
  the head digest short of a hash collision. What the mirror does
  NOT prove — and does not claim to prove — is any native binary
  digest value; it proves the algorithm-level mismatch.
- **Native RED→GREEN still owed on Windows, in full:** compile, then
  run the four new `clockprod_coalesce256_*` cases against the OLD
  native code (expect the digest and replay-equality asserts to fail
  while polls succeed and head still reaches 521) and against the
  FIXED code (expect all four to pass). Until that run exists, the
  native fix is code-reviewed only. The companion fix-algorithm
  mirror (`test_fixed_head_digest_equals_committed_coalesce_digest`)
  is the same class of evidence: algorithm proof, not native proof.

## 4. P4 recovery case — VERIFIED FIXED AT CODE LEVEL (Windows run still owed)

### 4.1 Layer 1 (baseline): fake head refused — CONFIRMED

- Old fixture (remote diff, one line): `frame.proof_head` set only
  `binding`, `last_sequence = 1`, `last_digest = AZOperatingTestHex("a")`
  (64x "a"); all other head fields default (`first_sequence = 0`,
  `manifest_digest = ""`, `last_batch_name = ""`,
  `last_batch_sha256 = ""`).
- `VerifyHeadBasics` (`OperatingClock.mqh` lines 1654–1666) computes
  the head manifest digest and refuses first on mismatch (computed
  digest != ""), with error `operating_head_digest`; it would also
  refuse `first_sequence != 1` at the next check. `WalkBack` (line
  1670) would additionally refuse the empty batch name. `ResetAndVerify`
  calls `VerifyHeadBasics` before `WalkBack`, so the baseline failure
  was the unverifiable head.
- Ordering precision the implementer gets right, stated here to
  prevent misreading: at BASE 2c8e290 the store `Configure` did NOT
  enforce the bound (Task 1 §9: it checked only a nonempty string),
  so the baseline Timer reached replay and failed on the head. On
  the CURRENT tree (post-P1), `Configure` enforces the resolved 258
  bound, so the current-tree reason becomes the path refusal (layer
  2) before replay is ever reached. The P1P3 review's
  "reason changes to operating_path_capacity" was a prediction about
  the current tree, not a claim about the baseline root cause — the
  implementer's correction on that point is accurate.

### 4.2 Layer 2 (current tree): path arithmetic + Timer ordering — CONFIRMED

- Timer (`Controller.mqh` lines 702–705) configures its proof store
  on `m_owner.Directory()` BEFORE `ResetAndVerify`. On a 58-unit
  Common path, the long-root owner directory (43 + 64 + 1 = 108
  relative characters) resolves to 58 + 7 (`\Files\`) + 108 = 173,
  and its artifact destination is 173 + 86 = 259 > 258, so
  `Configure` refuses with `operating_path_capacity` before replay.
- Short root: 40 + 64 + 1 = 105; resolved 58 + 7 + 105 = 170;
  destination 170 + 86 = 256 ≤ 258, accepted with 2 units of margin.
  General ceiling: resolved = Common + 112, destination =
  Common + 198 ≤ 258, so the short root fits while Common ≤ 60.
- The Python mirrors (3 tests, passing in §8) match: the fake head
  is refused (Python refuses at the batch-name walk where native
  refuses at the manifest digest first — same head refused, different
  first gate, stated honestly in the test docstring); the genuinely
  published single-quote head verifies READY with empty coverage
  under both empty checkpoint lineages (Timer's case) and a matching
  lineage array (fixture cursor's case); the 108→173→259 vs
  105→170→256 arithmetic is exact.

### 4.3 Fix is fixture-only — CONFIRMED by blob diff

- Remote diff of `ControllerCases.mqh` vs 2c8e290 contains ONLY:
  the `AZControllerShortRoot()` helper + decision comment, the
  recovery `Init` switch from `AZStateRoot()` to
  `AZControllerShortRoot()`, and the genuine-head block replacing the
  fake-head line (plus the two new asserts). No other assert, line,
  or case in the file changed.
- Production files are untouched by P4: `Controller.mqh`,
  `Services/Loop.mqh`, `Services/Credentials.mqh`, `Feed.mqh`,
  `Execution.mqh`, `Management.mqh`, `ManualBE.mqh`,
  `ServiceInputs.mqh`, `Types.mqh` all MATCH their remote 2c8e290
  blobs (§8). The only production file changed in this round is
  `Services/ClockProducer.mqh`, and that is the intended P2 fix (§1).
- `AZControllerShortRoot` is referenced nowhere else in the tree
  (grep: definition line 747 + use line 753 only). Every other case
  in the file still uses `AZStateRoot()`.

### 4.4 Genuinely published fixture — CONFIRMED, downstream asserts safe on paper

- Publication path: `rec_store.Configure(controller.Directory())`
  → `rec_writer.Configure(rec_store, controller.Directory(), b, ...)`
  → `rec_writer.Begin(rec_lineages, ...)` on a fresh owner directory
  (no retained head, so `Begin` succeeds with no head) →
  `rec_writer.Commit` of one quote record (sequence 1, previous
  digest "", lineage id from `AZClockLineageId(controller_policy)`,
  payload = encoded `AZClockQuoteProof`, digest via
  `AZOperatingProofRecordDigest`) → `rec_writer.Head` →
  `frame.proof_head`, and fixture cursor `ResetAndVerify` (must be
  READY) + `VerifiedCoverage` → `frame.coverage`. Timer's proof
  store reads the same `m_owner.Directory()` (line 702), so Timer
  replays exactly this batch. `PutBytesAtomic` creates the
  `clock-proof` subdirectories on write (`OperatingClock.mqh`:
  `FolderCreate` calls), so no separate MakeDirs step is needed.
- Coverage equality holds by construction, verified in code (not
  assumed): a quote-only fold touches neither
  `m_cov_historical` nor `m_cov_generation` (only a lease install or
  a transition sets them — `OperatingClock.mqh` lines 1519, 1641),
  so both the fixture cursor (one retained lineage) and Timer's
  cursor (empty checkpoint lineages, learn mode) build coverage
  with 0 rows, historical digest "", generation 0, and the same
  digest. `AZClockCoverageEqual` (lines 2379–2387) compares exactly
  those fields plus rows/proofs/digests.
- The confirmed-flag lineage note is immaterial, as the report
  states: the lineage id is computed from the case's local policy
  (`confirmed=false`) while the checkpoint policy is stored with
  `confirmed=true`, and the policy digest does encode `confirmed` —
  but quote records are never checked against a policy digest (only
  lease records face `AZClockLineageIdMatchesPolicy`), and Timer's
  cursor learns the id from the record itself. No verification step
  compares the two policies' digests.
- Downstream recovery asserts verified safe by reading, not by
  trust: (a) generation — checkpoint policy generation is 1 in both
  the old (blocked) and new (adopted) cases, so the recovery
  proposal's generation 2 satisfies the exactly-one gate in
  `AZClockRecoveryStageWithCheckpoint`; (b) coverage rows are empty
  in both cases, so the consumed-span loops are no-ops and the
  frozen old lineage stores the genuine head without validating it
  against the proposal (pre-existing Stage design, unchanged);
  (c) the anchor check compares the staged lease to the runtime
  anchor installed by Timer `Accept` (same service instance,
  consumer, nonce, pair uptime — the candidate lease reuses the
  service lease's pair fields); (d) recovery `Apply`
  (`Controller.mqh` line 534) also calls
  `store.Configure(m_owner.Directory())`, so the short root fixes
  recovery Confirm on Common ≥ 58 machines too, not just Timer.
- Timing sensitivity (Minor M8, Windows lane to note, not a
  defect): the genuine-head publication now sits between the
  `pair_uptime` capture and `AZControllerRefreshService`. The
  candidate lease's observation is 1 s after the bound quote's UTC
  image, so recovery Confirm's `Now` 2000 ms agreement bound leaves
  roughly 999 ms of budget for (build→Refresh delay + Timer→Confirm
  delay). Publication is file I/O of milliseconds, so margin
  remains, but if `clock_recovery_confirm_success` ever fails with
  `operating_quote_stale` on Windows, timing — not the head fix —
  is the first suspect.
- The two new asserts are straight-line (lines 811, 813, outside
  any loop): `clock_recovery_fixture_head_verified` (setup, commit,
  head, cursor READY, head sequence 1, verified rows 0) and
  `clock_recovery_short_root_home_fits_bound` (directory length
  105, resolved home, capacity accepts). On a Common > 60 machine
  the capacity assert fails fail-closed, as do the fixture-head
  setup (store `Configure` refuses) and the Timer assert — no
  silent pass.

### 4.5 Decision owed: `AZControllerShortRoot` — APPROVED as a P3-pattern extension

- **Genuinely tester-only.** `Ownership.mqh` accepts the 40-char
  short root only in the Tester branch (`MQLInfoInteger(MQL_TESTER)
  ? !fixture_any : root != "AZ03-Native/"`, line 56); the
  production branch still requires exactly `AZ03-Native/`.
  `EffectiveLive` (`Controller.mqh` line 179) and
  `InstallActivationEvidence` (line 449) both require the
  `AZ03-Test/` prefix, which `AZ03-T/` fails at character 6 — so
  under the short root Live is impossible and activation install is
  refused, exactly as the P1P3 review established for the Timer
  block. The recovery case uses neither.
- **Init-only for the recovery case, with derived scope understood.**
  The single explicit switch is the recovery case's `controller.Init`
  (line 753). Everything else in that case (challenge read, marker
  publish, journal, telemetry, panel, Timer proof store) derives
  from `controller.Directory()` and is therefore root-agnostic —
  the same derivation the P1P3 review verified for the Timer block.
  The short root does not leak into any other case (single use site)
  and does not touch Loop/Credentials (the recovery path never
  calls them), so the services-fixture OPEN item (§9) is not widened
  or narrowed by this change.
- **Fails closed above Common 60** (arithmetic in §4.2), bound NOT
  loosened, complete 32-hex nonce kept and validated character by
  character, distinct `AZ03-T/` prefix plus nonce plus binding hash
  for isolation, recovery binding magic 9821 unique among cases.
- **One documentation debt (Minor M3, fix worker):**
  `Ownership.mqh`'s P3 comment still says "ONLY the positive Timer
  block uses it". That is now false — the recovery case uses it
  too. The fix worker must update that comment to "Timer block and
  recovery case". This is a comment fix, not a code or decision
  change.
- **No separate design decision is required.** This extension has
  the same namespace, the same safety properties, the same
  fail-closed ceiling, and the same production-root invariance as
  the reviewed P3 decision; it applies the pattern to one more
  positive case with the same justification (no fixture-side change
  under the long root can move the 108-char owner directory).
  **Decision: APPROVED.** (A related note, Minor M9: unlike the
  Timer block, the recovery case has no explicit long-root-refusal
  assert of its own; the refusal is covered by the Timer block's
  `timer_original_home_bound_consistent` case and the same
  arithmetic. Acceptable; no new case is demanded.)

## 5. Six phase failures — correctly left OPEN; no fixable defect visible

### 5.1 What was spot-verified (not taken on trust)

- **BE math (1010) checks out.** `AZManagementPolicy` sets
  `reserve_per_lot = 10`; `AZBECostPoints` converts that reserve
  (plus accrued swap, 0 here) through the fake broker's conversion
  (tick value 0.01 per 0.01 tick → 1 USD per price unit), giving
  cost points 10; `AZBEProposal` proposes `entry + 10 = 1010` for
  the long bot position (entry 1000, initial stop 950, ATR 4).
  Ruled out as a cause, as claimed.
- **ReconcileOne increment — confirmed with one precision
  correction.** `Execution.mqh` line 536 increments
  `m_reconciliation_sequence` after the state-equality commit
  check, before the `Unresolved`/`Rebind`/TP-correction checks; and
  Controller `Reconcile` (`Controller.mqh` lines 245–260) sets
  `fresh_receipt` whenever the sequence exceeds the prior sequence
  and `LastReconciled` succeeds — even when `ReconcileOne` itself
  later returns false. The report's word "unconditionally" is
  therefore slightly too strong (an early false return before line
  536 does not increment), but the conclusion stands: on the
  success path the second Tick DOES get a fresh receipt, and the
  earlier "no fresh receipt at the second Tick" hypothesis is
  REFUTED and must not be reused. (Minor M6 precision note.)
- **First-final-Tick feed finding — deterministic and supported.**
  At the first final Tick the closed M5 set grows from 200 bars
  (rejection bars 1–6 closed, the 7th unclosed for lack of a
  successor) to 201 bars (the 7th rejection bar closed once the
  developing bar is observed as its successor). `Stable`
  (`Feed.mqh`: equal size plus identical id/price per bar) is
  therefore false, `Poll` returns Wait ("stabilizing"), and
  `CaptureFeed` sets `m_feed_ready = false`, so Drive's management
  gate (line 372: `phase_receipt && ready && EffectiveLive() &&
  m_feed_ready && pending empty && last feed close > startup`)
  fails at the first final Tick. The developing-bar decoy analysis
  is also correct: `Closed` excludes the developing bar itself
  (no successor) while admitting the 7th rejection bar (successor
  open == its close, ≤ observation epoch close+1).
- **Other ruled-out items hold on the fixture's terms.**
  Activation expiry: `EffectiveLive` requires
  `server_epoch < expires_server` (close+60) and the final Ticks
  run at close/close+1. Pending drain: Tick #1 leaves pending
  empty (Wait path emits nothing) and Tick #2 emits exactly one
  new bar (rejection #7, the only bar with open beyond the
  restored checkpoint's last open), which the Step loop (up to 8
  per Drive) consumes — though, as the report honestly notes, the
  drain itself is not directly evidenced in surviving logs.
  Selection order: bot `ProcessSample` iterates state positions by
  identifier and manual `ProcessOne` matches by
  ticket/identifier/stop, so the broker-position swap (order 0/1)
  does not by itself explain anything, and both variants failing
  identically is consistent with a shared gate.
- **Second-Tick feed path holds on paper**, as claimed: same 201
  closed bars now stable, successor rule admits both rejection
  bars, `CompareOriginals` skips bars new to the checkpoint,
  `H1AvailableThrough` is satisfied (last hour bar open = the
  hour floor of close−1, close = floor+3600 > close−2100… precisely:
  close = hour-aligned opened + 2100 < opened + 3600, so the hour
  bar covers through the M5 cutoff), and the strategy cutoff /
  observation checks pass. `AZBEWalk` arms only on the final bar
  and `AZBEProposal`'s sweep+rejection window is satisfied on
  paper by the shifted rejection bars (highs 1110 ×6 then 1112,
  last close 1108, open 1111, per `AZManagementBars` +90 shift).

### 5.2 Why OPEN is correct, and what the diagnostics list still needs

No single code defect is confirmed by the static trace. The
remaining gate set at the second Tick is genuinely wide:
`phase_receipt` via `ReconcileOne` reaching line 536,
`ready` via `AZReadinessComponents` (each component with its own
reason), `feed_ready`, `Step`/`strategy.Step` success, and
`Amend`/`AmendManual` success including the TP-correction loop and
`SubmitAmend`/`SubmitManual`. The leading unproven suspect — a
`ConfigureRuntime`/`Restore` bounds failure (e.g. strategy `Restore`
pivot/count bounds against the 200-bar history, which `Step` itself
never checks, `Strategy.mqh` lines 258–335: history count, pivot
count ≤ 26, opening ranges ≤ 14, rebuilt-pivot equality) — is
plausible precisely because a Restore failure at Init would still
leave the earlier Apply-only asserts (adoption, stale, changed,
release) passing while every Drive fails, but pivot counts cannot be
computed without running the strategy, and no Python strategy engine
exists to count them. It stays a hypothesis, NOT a finding, and no
code was changed on its basis — correctly.

The Windows diagnostics list (§3 of the implementer's report) is
actionable — a Windows engineer can collect exactly what is listed,
per variant, in one run of `AZControllerManagementFixCases` — with
these additions (Minor M6, for the Windows lane, not a reason to
hold this review):

1. Health reasons at BOTH final Ticks, not just "the final Tick"
   (Tick #1's inputs-waiting reason vs Tick #2's gate state differ).
2. Gate inputs at Tick #2 separately: `m_feed_ready`, pending_m5
   size, last feed close, `startup_server`, `EffectiveLive()`,
   and the `phase_receipt`/`ready` booleans — so a gate failure is
   distinguished from a walk/amend failure without inference.
3. Per-ticket `ProtectionSends` (the diagnostic prints only the
   total `phase_sends`, while the assert checks "1001" and "3000"
   separately) and the phase broker's `remaining_history_advances`
   consumption plus account epoch/digest at each `Reconcile`
   (History advances re-seal the snapshot, so digest-sensitive
   reconciliation checks depend on it).
4. The strategy `Step` error distinct from the Tick error code,
   and the Init error code (not just the final Tick's code), so a
   `ConfigureRuntime`/`Restore` failure is named rather than
   inferred from `started=false`.

**Judgment: leaving the six failures OPEN is correct. No fixable
defect visible from the presented evidence was missed by the
implementer** — this reviewer found no defect to promote to an
Important finding. The one candidate class not discussed in the
report (phase-broker History-advance/digest interaction, item 3
above) is a diagnostic to collect, not a confirmed defect.

## 6. Latency (~299 s gap) — correctly left OPEN; probe spec adequate

- **Gap localisation verified.** `AZAssert` (`Assert.mqh` lines
  5–12) prints EVERY assertion, passed and failed. Between
  `local_input_bound_directory` (`ControllerCases.mqh`: the
  `service.Configure` assert) and
  `missing_service_cannot_supply_capability` (the next assert) the
  only call is `service.Load(output, error)` (the assert expression
  itself). The gap therefore sits inside that single `Load` call or
  in log flushing between the two prints — there is no other code
  between them.
- **Absent-file path has no loop/Sleep/network — verified.**
  `Load` (`ServiceInputs.mqh` lines 164–177) assigns an empty
  snapshot, then calls `AZReadCommittedBinary`, which returns
  `AZFail(local_input_absent)` immediately when `FileOpen` returns
  `INVALID_HANDLE` (lines 6–10). The only loop on the present-file
  path is the bounded hex decode (payload ≤ 1 MiB), which cannot
  explain 299 s. The 1001 ms busy-wait in
  `AZControllerRefreshService` lives in the later Clock cases, not
  in this gap, and the suite dispatch order in `AZControllerCases`
  (line 991: …, Bootstrap, LocalInput, Clock, …) matches the
  report. The implementer's statement that `Load`,
  `AZReadCommittedBinary`, and `Types.mqh` are unchanged across
  1fee133/dcab4df/current is consistent with the blob check in §8
  (`ServiceInputs.mqh` and `Types.mqh` MATCH base; the
  1fee133→dcab4df `stg.tmp` staging change is not on the
  missing-service read path).
- **Probe spec judgment: adequate, with two small additions
  (Minor M7).** Timestamped Load/FileOpen boundaries with
  path/handle/`GetLastError`/`FileIsExist`, standalone vs
  full-order runs, agent-log check, and service.bin existence are
  exactly the right probes. Add: (a) the `Load` return code itself,
  and (b) service.bin existence checked BOTH before and after the
  gap (a creation race mid-gap would look identical to absence at
  a single check). **Judgment: leaving this OPEN with no `Load`
  fix is correct** — the evidence does not support an algorithm
  fix, and an environmental/scheduling stall inside `FileOpen` or
  in log flushing remains a hypothesis, not a finding.

## 7. COUNTING RESOLUTION — the FAIL finding (I1) and the correct values

### 7.1 The established convention (binding from the P1P3 review)

Registry value = literal `AZAssert(` occurrences in the suite's
case file(s) + 1 unconditional harness runtime assert
(`AZ03Harness.mq5` OnInit: `actual_native_version`). Proof from
base: Task 1's reconciliation — literal counts 60 provisioning /
59 producer / 48 integration + 1 each = registry 61/60/49, matching
the Windows runtime counts exactly. The P1P3 review §7 recount
confirms the same convention after P1P3 (producer 73 + 1 = 74,
integration 52 + 1 = 53).

### 7.2 Mechanical counts (this review, occurrences — not lines)

| Suite | Remote 2c8e290 literal | Current literal | + harness | Correct registry | suites.json now | Status |
| --- | --- | --- | --- | --- | --- | --- |
| clock_producer | 59 | 77 | 78 | **78** | 77 | **WRONG (−1)** |
| clock_integration | 48 | 52 | 53 | 53 | 53 | ✓ |
| clock_provisioning | 60 | 60 | 61 | 61 | 61 | ✓ |
| controller | (runtime-verified base 332) | +2 straight-line | — | **334** | 334 | ✓ |

Notes on method: occurrence counts (a multi-line assert counts
once) — line-based grep gives 79 lines for the producer file
because two new asserts span two lines, which is why occurrence
counting matters. The producer delta from base is exactly 18
occurrences: 14 P1P3 `path_bound_*` asserts + 4 P2P4
`clockprod_coalesce256_*` asserts (remote diff confirms both sets,
nothing else added or removed). The controller delta is exactly +2
straight-line asserts (remote diff, §4.3), so 332 → 334 holds
regardless of the controller suite's internal loop accounting,
because the base 332 is itself a Windows runtime count (332
assertions executed, 7 failed).

### 7.3 Finding I1 — IMPORTANT (the sole FAIL item)

- **File/line:** `mt5/Tests/AZ03/suites.json`, `clock_producer`
  `case_count` (currently 77).
- **Error:** the implementer's §6 claims the pre-P2P4 state was
  "73 calls vs suites.json 74, a pre-existing off-by-one", then
  computes 74 − 1 + 4 = 77. That premise is false: 73 literal + 1
  harness = 74 was the CORRECT registry value under the
  established convention, not an off-by-one. The correct
  computation is 73 literal + 4 new = 77 literal, + 1 harness =
  **78 registry**. The implementer counted literals as the registry
  and dropped the harness assert.
- **Consequence:** the Windows runner's evidence selector compares
  executed counts against `suites.json`; a producer run executing
  78 assertions against a registry of 77 will be flagged as a
  count mismatch, blocking producer-suite acceptance for reasons
  unrelated to the code. The total is likewise wrong:
  **3609 → 3610** (3604 + 4 producer + 2 controller; equivalently
  3609 + 1 correction).
- **Required fix (fix worker, not this reviewer):** set
  `clock_producer.case_count` to 78 in `suites.json` (total then
  recomputes to 3610); correct the recount paragraph in
  `round16-taskP2P4-coalesce-controller-report.md` §6 to state
  77 literal + 1 harness = 78 and total 3610, and remove the
  "pre-existing off-by-one" claim. No source or test file changes.
  Verify by recounting occurrences (77) and recomputing the
  `suites.json` sum (3610).
- **What is NOT wrong:** controller 334, integration 53,
  provisioning 61, and every other suite value are confirmed
  correct; the total error is exactly the single producer unit.

## 8. Re-runs, recounts, balance, scope, guards — all re-checked by the reviewer

- **Focused Python (implementer's exact 8-file list, this
  reviewer, Linux, Python 3.12.3, `PYTHONPATH=src`):**
  `tests/test_az03_native_clock_adoption.py`,
  `test_az03_native_clock_producer.py`,
  `test_az03_native_clock_producer_extra.py`,
  `test_az03_native_coalesce_digest_p2.py` (5 tests),
  `test_az03_native_controller_recovery_p2p4.py` (3 tests),
  `test_az03_native_operating_certification.py`,
  `test_az03_native_path_bound_p1p3.py`,
  `test_az03_native_controller.py` →
  **125 passed, 1 skipped (pre-existing), 0 failed — exact match
  to the implementer's claim.**
- **Scoped Ruff (ruff 0.17.3, project config):**
  `python3 -m ruff check src/az03_native/clock_producer.py
  tests/test_az03_native_coalesce_digest_p2.py
  tests/test_az03_native_controller_recovery_p2p4.py` →
  **All checks passed!** Touched Python files also pass
  `py_compile`.
- **Native brace/paren/bracket balance (proper scanner stripping
  strings and comments; NOT compilation — compilation remains
  unproven):** `Services/ClockProducer.mqh` 61/61, 296/296,
  161/161; `ClockProducerCases.mqh` 39/39, 574/574, 111/111;
  `ControllerCases.mqh` 93/93, 1320/1320, 128/128 — all balanced.
  (A naive regex stripper first reported a spurious 18/19 for the
  producer cases; the scanner result above supersedes it.)
- **Changed-file scope (blob-SHA vs the Task 1 manifest, 1424
  files checked): exactly 9 differ from base**, exactly the union
  of the P1P3 set and the P2P4 set (`OperatingClock.mqh`,
  `Ownership.mqh`, `Services/ClockProducer.mqh`,
  `ClockIntegrationCases.mqh`, `ClockProducerCases.mqh`,
  `ControllerCases.mqh`, `suites.json`, `service_contracts.py`,
  `clock_producer.py`); 236 manifest files are absent from disk,
  exactly the Task 1 fetch-gap total (128 policy-skipped + 108
  unfetchable) — no fetched file was deleted. On-disk extras are
  exactly the 3 new Python test files and the 4 reports (Task 1,
  P1P3 report, P1P3 review, P2P4 report). The P2P4 "7 + report"
  claim is consistent with this union (the other 4 differing files
  are P1P3-only and were not re-touched: their P2P4 markers are
  absent and, tellingly, the Ownership comment was NOT updated —
  see M3).
- **Guards, limits, bound, production roots (checked, unchanged
  except the intended P2 fix):** 600/300/3000 policy limits,
  2000 ms agreement, `release_producer_unavailable`, Tester-only
  `EffectiveLive`, 258 bound, non-Tester `AZ03-Native/` branch —
  all intact; `Loop.mqh`/`Credentials.mqh` untouched (MATCH base),
  so the services-fixture OPEN item is unmoved. Trust pin remains
  EMPTY (no activation file in the diff set).
- **Secret scan over all touched files** (private-key headers,
  token formats, credential assignments): **CLEAN** — only
  synthetic fixture values (fake bindings, 64-hex fixture digests,
  `nonce-test`/`nonce-1` challenges).

## 9. Findings and limitations (complete list)

### Important finding (requires a fix worker before the next implementer — the FAIL)

- **I1 — suites.json producer count wrong (77, must be 78; total
  3609, must be 3610).** See §7.3 for file, evidence, consequence,
  and the exact fix. Severity: Important (blocks the Windows
  count gate; not a safety defect — no guard, bound, or proof is
  affected).

### Minor findings (non-blocking; owner + fix stated)

- **M1 — P2 report wording: capture is after the group append, not
  "before any further mutation".** `ClockProducer.mqh:433–434`
  precede the line-448 capture. Fix: correct the report wording
  (fix worker). Blocks next implementer: NO.
- **M2 — `operating_coalesce_commit` failure leaves the old
  partial state (group appended, tentative view row un-coalesced,
  last quote unadvanced).** Same shape as the old post-commit
  failure; not a regression. No fix; recorded so the Windows lane
  recognises the (unreachable) failure signature. Blocks: NO.
- **M3 — Ownership P3 comment stale ("ONLY the positive Timer
  block uses it").** The recovery case now uses the short root
  too. Fix: update `Ownership.mqh` comment (fix worker). Blocks: NO.
- **M4 — Python `_maybe_coalesce` no longer clears stale
  `_pending_coalesce` at entry.** No reachable stale path (see
  §2). Owner: next Python worker; no fix demanded. Blocks: NO.
- **M5 — Dead expression in Python `poll()`** (`... if False else
  self._step_digest(...)`). Harmless; optional cleanup. Blocks: NO.
- **M6 — Phase diagnostics gaps + ReconcileOne wording.**
  Diagnostics need the §5.2 additions (both Ticks' health reasons,
  gate inputs, per-ticket sends, History-advance consumption,
  strategy Step error, Init error code); "unconditionally" should
  read "once past the validation/commit section (line 536)".
  Owner: Windows lane / next phase worker. Blocks: NO (the OPEN
  item already blocks any phase claim).
- **M7 — Latency probe additions.** Record the `Load` return code
  and service.bin existence before AND after the gap. Owner:
  Windows lane. Blocks: NO.
- **M8 — Recovery Confirm timing sensitivity (~999 ms budget
  from the candidate lease's +1 s design).** Windows lane to note
  if `clock_recovery_confirm_success` ever fails with
  `operating_quote_stale`. Blocks: NO.
- **M9 — Recovery case has no own long-root-refusal assert.**
  Covered by the Timer block's case and the same arithmetic.
  Acceptable; no new case demanded. Blocks: NO.

### Report-precision corrections (not code defects)

- **R1 — Two-layer ordering must be stated with the P1 gate.**
  Baseline (pre-P1) Timer failed on the head because store
  `Configure` did not yet enforce the bound; current-tree Timer
  fails on the path before replay. The implementer's account is
  correct once that ordering is explicit (§4.1).
- **R2 — P1P3 prediction characterisation.** The P1P3 review
  labelled the `operating_path_capacity` statement a prediction
  (R2), not an observed reason; the implementer's "reason-change
  statement, not the root cause" phrasing is consistent with that.

### Limitations (owner + blocking status)

- **L1 — Native compilation and execution entirely unproven.**
  All 6 new native asserts plus the changed recovery case are NOT
  RUN; balance checks in §8 are not compilation. Owner: Windows
  lane. Blocks: any native pass claim, any release/acceptance
  claim. Does NOT block the fix worker's I1 correction.
- **L2 — Short-root fit ceilings.** Recovery positive case fits
  only while Common ≤ 60 units; long-root publication fits only
  while Common ≤ 57. Owner: Windows lane (record Common path
  length with every controller/integration report). Blocks:
  green claims on longer-Common machines. Does NOT block the fix
  worker.
- **L3 — Services fixture decision OPEN (unchanged, P1P3 §6).**
  Owner: services owner / next services worker. Action: option
  (a) short-root migration WITH Loop/Credentials segment-parsing
  fix first, or option (b) Common ≤ 57 machine + recorded Common
  length; never a bound loosening. Blocks: services-suite green
  claims on Common ≥ 58 machines. Does NOT block the fix worker
  or the coalesce work.
- **L4 — Phase failures (6) OPEN, latency OPEN.** Owner: Windows
  lane (diagnostics/probes in §5.2/§6) + next controller worker
  once a gate is identified. Blocks: any controller-green claim.
  Does NOT block the fix worker.
- **L5 — Full Python suite not re-run by this reviewer.** Only
  the focused 8-file set (§8) was re-run and confirmed exactly;
  the Windows 2880/22 figure is NOT inherited as validation of
  this closure. Owner: none (informational). Blocks: any claim by
  this review about the full suite.

## 10. What the next steps inherit

- **Fix worker (first, before anything else):** apply I1
  (suites.json producer 77 → 78; total 3610; correct the P2P4
  report §6 paragraph) and M3 (Ownership comment). Verify by
  recount (77 literal occurrences + 1 harness = 78) and by
  recomputing the `suites.json` sum (3610). No source, test, or
  guard change is needed for this fix round.
- **Decisions settled by this review (no re-approval needed):**
  `operating_coalesce_commit` KEPT; `AZControllerShortRoot`
  extension to the recovery case APPROVED as a P3-pattern
  extension; counting convention REAFFIRMED (literal + 1 harness).
- **Windows lane checklist for this closure:** compile first (any
  compile error is a blocker, not a test failure to work around);
  run clock_producer (expect **78**, corrected) and controller
  (expect 334) and report Common path length with every result;
  run the coalesce256 cases on old code (RED) and fixed code
  (GREEN) per §3; run the recovery case (expect
  `clock_recovery_timer_accepts_operating_frame` 0 → 1 and the
  downstream recovery asserts still passing); collect the §5.2
  phase diagnostics and the §6 latency probes in one run each;
  on Common > 60 expect the recovery fits-bound assert to fail
  fail-closed (reviewed behaviour, not a regression to work
  around by loosening the bound).
- **Still open from before (unchanged by this review):** native
  Task 4 ceremony/export, controller 6 phase failures + latency
  diagnosis, Section A/B/C items, installer/monitor, operator
  Confirm/`committed_native`, real Observe ≥ 2 days + rollover +
  accepted setup on the FINAL build, C1–C8, final freeze/review/
  certificate, user Live decision, Telegram only with separate
  permission. Overall status stays
  CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.

---

*Reviewer note on evidence discipline: every number in §7–§8 was
computed or re-run on this machine from the 2c8e290 tree or from
GitHub MCP responses quoted there (including real diffs of
`ClockProducer.mqh`, `ClockProducerCases.mqh`,
`ControllerCases.mqh`, and `clock_producer.py` against the remote
2c8e290 blobs); every Windows figure in this report is quoted from
the implementer's/baseline reports and labelled as reported, never
re-verified here. Nothing in this report claims a native run, a
Windows run, or a Python pass beyond the runs in §8.*
