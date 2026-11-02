# CONTINUE-HERE-ROUND26 — ROUND25 Task D handoff

Date: 2026-11-02 (Asia/Bangkok). ROUND25 closure: local tree
`~/workspace/az03/f7b0490/` (base remote head `f7b0490`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`). **This closure
is NOT pushed.** There is no ROUND25 push pre-authorization (unlike
ROUND23), so the push decision is **OUTSTANDING** and needs a separate
go-ahead with prompt GitHub approval-card action. Do not push on the
strength of this handoff alone.

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Live and real
Telegram remain disabled.** No native suite ran on the Linux machine
(no MT5/MetaEditor/PowerShell/Wine/runner/private state), so every
registry total below is a code recount, i.e. a PREDICTION until
Windows re-runs it. Never reuse this closure's native proof for
changed source, and never present Linux code review or Python mirrors
as native/Windows/MT5 proof or release certification.

## What ROUND25 did (Linux only)

- **Item 1 (CLOSED on Linux):** fixed the ROUND24 blocking failure
  causally in the fixture only — `ClockIntegrationCases.mqh` ROUND20
  block: pair ticks/Dates shifted so the new lease observation is
  1767661199 (quote lead 1000 ms, inside the 2000 ms guard), plus
  per-stage timing stamps and two `AZ03 item6 timing` prints. Guards,
  freshness, expiry, coverage, and replay rules untouched; no
  assertion added/removed/reworded; no sleep; no registry lowered.
  Counts unchanged by Item 1: clock_integration 96 literal + 1
  harness = 97.
- **Item 2 (CLOSED on Linux):** closed the four carried Item 5
  recovery evidence gaps with 6 new straight-line native asserts in
  `ControllerCases.mqh` (lines 996, 1008, 1050, 1053, 1073, 1076) +
  4 new Python mirror tests in `tests/test_az03_native_sectionC.py`
  (pass on Linux) + count pins updated. Registry: controller
  338 → 344, total 3720 → 3726. No production file changed; no guard
  line changed.
- **Item 3 (disposition UNDETERMINED):** analysis only, no code
  changed. The ~25–26 s P4 tick-2 latency is neither proven to be a
  defect nor proven to be expected work (per-operation wall cost
  ~0.3–0.6 s is inferred from aggregates, not measured per
  operation). The design owner must decide on the §6 question in
  `round25-item3-report.md` (see step 4 below). Task D applied the
  re-reviewer's three one-line corrections to that report (M1: §6
  question now states "14 readiness preparations (17 with the
  inferred Step branch)"; M2: Journal Load citation now
  `Journal.mqh:156-204`; M3: both `EnterBatch` adds qualified with
  "on completion" plus the `ReconcileOne`-failure partial-count
  branch noted in §3.2). No other earlier report was edited.
- **Task D (this handoff's source):** independent recount of all 22
  suites (1721 literal + 22 harness + 1983 loop-derived = 3726,
  matching `suites.json`; no registry correction needed), targeted
  Python (199 passed / 1 skipped / 3 environmental PowerShell
  failures, 0 genuine), full venv Python (2871 passed / 104 failed /
  36 skipped / 22 errors, 0 genuine — all environmental, see
  `round25-taskd-review.md` §3), scoped Ruff on the 3 changed Python
  files (all checks passed), resolution matrix, inventory freeze,
  and sqlite restoration (see below). Full detail:
  `continuation/round25-taskd-review.md`;
  status: `continuation/round25-return-status.json`;
  final tree hash: `continuation/round25-final-tree-hash.md`.

## Windows lane — do these IN ORDER

### Step 1 — Recompile FIRST (before any count claim)

MetaEditor compile of the EA, the network service, and the common
harness (including `ClockIntegrationCases.mqh` and
`ControllerCases.mqh`) at **0 errors / 0 warnings**. Nothing below
may be claimed on a closure that has not recompiled clean. If
compilation fails, return the errors verbatim; do not patch guards,
fixtures, or registry values to make it compile.

### Step 2 — Item 1 rerun: clock_integration (97 cases)

1. Rerun `clock_integration` with the full per-case outcome, not
   only a total. Registry expectation: 97 = 96 literal `AZAssert(` +
   1 harness common assertion.
2. `round20_candidate_confirm_commits_policy` must pass with real
   Confirm **and** both export files present: the stage print must
   read `stage=confirm ok=true policy_file=true
   authority_file=true`.
3. Return BOTH new timing lines verbatim (with numeric fields filled
   in), in addition to (not instead of) the unchanged stage lines:
   - `AZ03 item6 timing loop_conf_ms=… step1_ms=… step2_ms=…
     step3_ms=… step2_to_confirm_ms=… confirm_ms=…
     pair_to_confirm_lo_ms=… pair_to_confirm_hi_ms=…`
   - `AZ03 item6 timing pair_ok=… lease_obs_utc=…
     lease_obs_server=… lease_offset=… pair_uptime=…
     quote_server=… quote_utc=… derived_lo=… derived_hi=…
     diff_lo=… diff_hi=…`
4. **How to judge the timing lines (do not assume 1199):** judge by
   the PRINTED `lease_obs_utc` and `diff_lo`/`diff_hi`, not by
   assuming the 1199 anchor. The 1199 anchor holds only for a Step 1
   to Step 2 gap D ≲ 1995 ms; at D ≈ 1995–2000 ms the anchor flips
   to 1767661200 and a prompt delta still passes; at the freshness
   edge (delta = 3000 ms) `diff` is exactly 2000 ms — a boundary
   pass, not a comfortable margin and not a refusal. Only a printed
   `diff > 2000` (either bound), or a non-prompt `pair_to_confirm`
   pair, indicates a real problem — not the lease value 1199 vs
   1200 by itself. If the assertion fails again, return the full
   stage lines plus both timing lines verbatim; do not substitute
   hand-published output, widen the guard, remove an assertion,
   lower a registry value, or add an unexplained sleep.

### Step 3 — Item 2 rerun: controller (344 cases)

1. Rerun the **controller** suite on this closure and confirm all 6
   new asserts pass BY NAME:
   `round25_item2_exported_policy_decodes_to_committed_policy`,
   `round25_item2_exported_authority_links_match_committed_tip`,
   `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical`,
   `round25_item2_stale_refusal_leaves_authorization_record_digest_identical`,
   `round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical`,
   `round25_item2_pending_refusal_leaves_authorization_record_digest_identical`,
   with no other controller regression.
2. Reconcile the registry to observed counts: controller observed
   must equal **344** and the full-matrix total **3726**; any
   mismatch is a registry/count discrepancy to report, not a value
   to force.
3. Re-run the full Windows Python suite on this closure (the 4 new
   mirror tests plus the updated pins are part of it).
4. Recommended (not required for the count claim): a native tamper
   run — flip one byte of the exported policy payload and one
   descriptor sequence value on a scratch home and confirm the
   (c)/(d) asserts fail — to close the native non-vacuity proof the
   Linux machine cannot execute (Item 2 review minor M2: the mirror
   tamper probe was unpreserved).

### Step 4 — Item 3: design-owner decision + (conditional) instrumentation

1. **Design owner decision required** on the §6 question in
   `continuation/round25-item3-report.md` (quotable verbatim there,
   as corrected by M1–M3): do you (A) accept the traced operation
   counts as expected work on this fixture — 9 journal commits, 14
   readiness preparations on the management-only floor (17 with the
   inferred Step branch), 45 full-state digests in total on that
   floor (53 with the Step branch), 54 full-state operations in
   total on that floor (62 with the Step branch), and 2
   full-journal Load/scan passes over ~19–22 records (95 / 103
   including those scans), plus the `EnterBatch` open item of
   4-or-9 digests per setup on completion (§3.2, unprinted and
   therefore not included in the 53 / 62 / 103 Step-inclusive
   totals), on top of a ~4,793–5,046 ms baseline Drive — with the
   ratified bound that a P4 tick 2 on this fixture shape must not
   exceed 30,000 ms and the controller suite must remain inside its
   600 s runner window, or (B) direct a diagnostic instrumentation
   item first (per-phase Drive elapsed prints, journal byte size
   per sequence, Step setups count, and Step entry outcome, as
   specified in §7 of that report) before any acceptance, on the
   grounds that the per-operation wall cost (~0.3–0.6 s per
   full-state operation, inferred not measured) is not yet proven
   to be code cost rather than Tester environment cost? If neither
   option fits, state the bound you will accept and the evidence
   you require. **No latency acceptance is claimed by the Item 3
   report, no guard or timeout is changed, and a live-production
   callback bound is NOT set by this decision** — it covers only
   this Tester fixture measurement.
2. If the owner chooses (B) — or chooses (A) but wants the
   production question answered later — run the §7 diagnostic item:
   temporary diagnostic build (per-phase `GetMicrosecondCount`
   elapsed prints bracketing CaptureFeed, Step loop, initial
   Reconcile, Drive Refresh, bot phase, between Reconcile, manual
   phase, final Reconcile, FlushStatus; plus journal byte size and
   sequence per phase), P4 fixture prints (tick-2 Step setups count
   AND Step entry outcome — allowed vs denied, and at which check —
   plus the in-Step Refresh result), affected controller rerun
   under the existing 600 s window (no timeout change). Return: the
   per-phase elapsed table for all four P4 tick-2 invocations, the
   journal byte size at sequences 15 and 24, the Step setups count,
   the Step entry outcome, and the suite wrapper time. This
   diagnostic build is a separate item with its own review; any
   permanent production print needs separate approval.
3. No other Windows rerun is required by the Item 3 disposition. In
   particular: no native rerun is needed to confirm the Item 3 §3
   counts (they are code counts plus printed sequence/send/server
   values), and no rerun of Items 1–2 is implied by Item 3.

### Step 5 — Required full checks on the resulting closure

After steps 1–4, run on the closure Windows actually ran (not on this
closure's Linux numbers): the full native matrix, current-source
proof revalidation, and full Windows Python. **Never reuse this
closure's native proof for changed source.** If any step changes
source, the affected gates — and the matrix/proof/Python checks —
must be re-run on the new closure, and a new handoff written.

### Step 6 — Standing gates (each needs its own separate authorization)

Real installer run, real monitor run, operator Import/Commit, real
Observe for at least two full server trading days plus rollover and
accepted setup on the FINAL build, trust ceremony C1–C8, final
freeze + independent final review + signed certificate, the user's
Live decision, and (only with separate permission) a real Telegram
send. None of these is performed or newly authorized by ROUND25.
Real Telegram remains a separate permission. Native Observe 52/52 is
synthetic only.

## Carried items Windows must not lose

- **Operating-home policy-2 / lineage (design owner):** whether a
  second lineage may be appended to retained lineages on an
  operating home, and the transition-commit method for the policy-2
  recovery. Untouched by ROUND25. Operating-home recovery stays
  refused fail-closed. Code change alone by the Windows lane must
  not settle it.
- **Latch Q1–Q3 ratification / L6–L7 behavior (ceremony-design
  owner):** design ratification + a Windows L6/L7 end-to-end run.
  L6/L7 behavior is not inferred from L5 success.
- **768 / stored-head / 48 h budget with real binding margin (design
  owner):** design ratification + a Windows run with real binding
  margin. No policy was silently selected in ROUND25.
- **Item 2 review minors (carried from the Task D brief; no
  `round25-*-review.md` file exists in this tree):** M1 generation
  anchoring asymmetry; M2 unpreserved tamper probe (see step 3.4);
  M3 mirror/native generation wording — Python mirror generation
  and native generation must not be conflated when Item 2 results
  are quoted.
- **Item 1 review limitations:** I2 anchor/delta
  Windows-interpretation note (step 2.4 above); I3 native proof
  owed (Item 1 is Linux-only evidence until the step 2 rerun
  returns).

## Push note (for the parent, not an action by Windows)

The push-time file set is: the 6 ROUND25 source files
(`ClockIntegrationCases.mqh`, `ControllerCases.mqh`, `suites.json`,
`test_az03_native_sectionC.py`,
`test_az03_native_controller_p4_diag.py`,
`test_az03_native_activation.py`) plus the 3 item reports, the 3
Task D deliverables in `continuation/` (review, return-status,
final-tree-hash), and this handoff. The 3 Step-0 overlaid Windows
docs (`CONTINUE-HERE-ROUND25.md`, `round24-windows-results.json`,
`round24-windows-diagnostics.json`) are already on remote at
`f7b0490` and must NOT be presented as new work. The push-time
remote diff against base `f7b0490` remains owed (this tree has no
`.git` metadata, so no git diff can be produced from it). Push
requires the user's separate go-ahead; the GitHub approval card
must be approved promptly in the app.

## Evidence and preservation

- Item reports: `continuation/round25-item1-report.md`,
  `continuation/round25-item2-report.md`,
  `continuation/round25-item3-report.md` (M1–M3 corrected).
- Task D review: `continuation/round25-taskd-review.md` (counts,
  Python targeted + full with classification, Ruff, resolution
  matrix, inventory freeze, sqlite disclosure, Windows-owed list,
  status reasoning).
- Return status: `continuation/round25-return-status.json`
  (status `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`,
  `live_enabled` false; its tree hash is the NOT-FINAL pre-write
  hash — the authoritative post-write hash is in
  `continuation/round25-final-tree-hash.md`).
- `data/processed/nas100.sqlite` was restored byte-identical to the
  baseline (SHA-256
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`)
  after Task D's full Python run mutated it; no `-wal`/`-shm`
  sidecars remain. Do not publish private demo authorization,
  generated RunBinding headers, raw journals, credentials, or
  private bindings.

Risk stays **1000 USD price loss per trade (1% of original 100000
USD)**; fees/swap/deviation are separate. TP 2.25R, structural SL,
liquidity/rejection BE, regional locks, multiple-position support
and account guards are unchanged. No strategy optimization or
financial research rerun occurred.
