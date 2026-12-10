# ROUND20 Item 3 — Independent review: controller startup / service / recovery

- **Role:** ROUND20 Item 3 independent reviewer (did NOT implement; single worker, no subagents).
- **Tree:** `~/workspace/az03/d4f497c/` only. Older trees untouched.
- **Reviewed report:** `docs/handoffs/2026-10-28-az03-native/continuation/round20-item3-report.md`
  (claims re-verified against code, not trusted).
- **Verdict: FAIL**

## Verdict

**FAIL** — F1, F2a, F2b and F3 are sound as far as they go, and the suites
arithmetic and focused Python results reproduce exactly. But the item's
headline recovery claim is false as coded: the recovery Confirm path is
still terminally broken by a defect the implementer missed (Critical C1
below), so `clock_recovery_confirm_success`, the new assert
`round20_item3_recovery_checkpoint_lineages_committed`, and (as a
consequence) both no-mutation asserts cannot pass on Windows as delivered.
The fix is narrow and is specified exactly in C1's required action, but
until it lands the item must not be reported as "25 addressed in code".

**All native cases are NOT RUN here and compilation is unproven here** —
code-level review only, not Windows/MT5 proof. Nothing in this review is
release certification. Overall AZ03 status stays
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

## 1. F1 common-cause claim — CONFIRMED for all 21

The claim holds, and it holds rigorously, not just plausibly. I verified
it against the ROUND19 evidence file, not just the report: the controller
attempt `round19-p4-fullorder01` in
`docs/handoffs/2026-10-28-az03-native/continuation/round19-windows-results.json`
(334 observed, 36 failed) lists exactly the 36 assert names the report
disposes of — no controller failure is omitted and none is added.

Mechanism, re-traced end to end:

- Timer scope (`mt5/Include/AZ03/Controller.mqh:992-995`): `scope_failed`
  covers same-sequence-different-body (`reused`, line 994) and lower
  sequences (`staged.sequence < accepted.service_sequence`). A repeat
  frame (same sequence and digest) passes scope but is excluded from the
  new commit by the strict `>` test.
- The new commit (`Controller.mqh:1105-1106`, comment 1085-1104) commits
  `service_sequence` + `service_digest` (the already-computed
  `AZServiceDigestAny(staged)` V1 digest) exactly when
  `staged.sequence > accepted.service_sequence`, mirroring the operating
  path commit at `Controller.mqh:1037`. Commit failure returns false.
- Capability is genuinely separate: non-operating readiness uses
  `AZServiceClock(m_service, ...)` (`Controller.mqh:376`), i.e. the
  in-memory frame, so capability conjuncts (`ready.clock.id`) were
  already correct before the fix while every committed-state conjunct
  was false (floor stuck at the configuration-reset value).

Representative traces (one per group; the same structure covers the rest):

- Calendar (9): `AZControllerClockCases` (`mt5/Tests/AZ03/ControllerCases.mqh:423+`)
  asserts `state.controller.service_sequence==mode+1` and
  `state.controller.service_digest==digest` for modes 0–8. Pre-fix the
  committed values never left reset, so all nine conjunctions failed on
  the sequence/digest conjuncts alone; post-fix each scope-passing frame
  commits `mode+1` in order. Capability-rejected frames (absent, stale,
  map-changed, expired, unconfirmed/untrusted version, future image)
  pass scope (scope does not check clock status) and advance the floor
  while granting no clock — exactly what the asserts require.
- Service (9): sequence-10 commit, then corrupt (absent service loads
  nothing, floor stays 10), different-body (`reused` scope refusal),
  future (`produced_server` scope refusal), lower (floor scope refusal),
  newer 11, restart replay of 10 against persisted 11, sequence 12 with
  expiry preserved (the F1 commit copies `m_state.value` and changes
  only sequence/digest), and the confirmed-configuration scope reset
  (sequence reset to 0 at `Controller.mqh:711-714`, then sequence-1
  frame commits 1). Each assert contains a committed-sequence/digest
  conjunct that was false pre-fix and true post-fix, with all other
  conjuncts already true via unchanged paths.
- Extension (3): `AZControllerClockExtensionCases`
  (`mt5/Tests/AZ03/ClockMaintenanceCases.mqh:574+`) — sequence-7 commit
  with collection preservation, sequence-8 commit with capability grant,
  restart persistence of 8 with 0 sends. Same structure as above.

No over-attribution found in the 21. Lifecycle-neutrality also holds for
the asserts: the lifecycle function never asserts on
`service_sequence`/`service_digest`, and the one lifecycle Timer call
that loads a service frame (calendar-fixture sequence 1) commits before
the idle snapshot, so F1 changes no lifecycle assert outcome.

## 2. F2a lineage install — CONFIRMED, with one correctly-scoped gap

Verified at `mt5/Include/AZ03/Controller.mqh:590-615`:

- When `m_operating_present`, `staged = m_operating` (line 590): existing
  lineages are carried unchanged — no duplicate, no loss.
- When NOT `m_operating_present`, exactly one lineage is installed
  (lines 611-615) from the CONFIRMED policy bytes
  (`staged.policy.confirmed = true` is set at line 592, before the
  lineage id is computed at line 611): id via `AZClockLineageId`,
  `historical_digest` from the policy, `historical` = current
  configuration clock, `policy` = confirmed policy,
  `coverage.binding` / `proof_head.binding` = request binding with empty
  coverage and empty proof head (sequence 0), `transition_digest = ""`.
  `staged.lineage_root` is left empty; no root is invented.
- Timer adoption preserves the installed lineage: `adopted = m_operating`
  (`Controller.mqh:926-929`) with only coverage / proof head / lease /
  `accepted_service_sequence` updated, so the installed lineage survives
  adoption with its policy bytes intact — which is what makes F2b's
  `pd == hd` rule fire (see §3).
- No other Apply path installs lineages the old way: the
  configuration / `clock_extension` branches install none (bare
  extension on an operating home refuses with
  `clock_recovery_required`); `ClockCandidateCheck`'s lineage
  construction (`Controller.mqh:530-534`) builds validation-only
  lineages for candidate-mode checks, not committed checkpoints; the
  recovery branch's lineage handling is `StageWithCheckpoint` itself,
  governed by F2b.

The deliberately-NOT-done operating-home append is correctly scoped as
a design-owner decision, not a silent gap in this fix — but see
Important I3: the report understates its consequence.

## 3. F2b already-rule — CONFIRMED as a rule; mirror NOT exact (see I2)

Verified at `mt5/Include/AZ03/OperatingClock.mqh:2474-2494`:

- Before: `already` required generation + coverage-sequence +
  proof-head-sequence equality only, while `pd`/`hd` were computed but
  unused. After Timer adoption advances the checkpoint head (proof head
  sequence 0 → 1 for the quote-only fixture), the old triple stops
  matching and recovery would append a duplicate old lineage.
- After: `already` is also true when `pd == hd` (line 2494). A different
  policy still falls through to the old-lineage append (line 2498).

Aliasing / false-distinction reasoning, checked against the encoder:

- `AZOperatingPolicyDigest` (`OperatingClock.mqh:301-302`) is SHA256 of
  the full `AZOperatingEncodePolicy` encoding, and the encoder
  (`OperatingClock.mqh:149-156`) covers EVERY `AZClockLeasePolicy`
  field (binding, id, config id/version, build hash, reference hash,
  historical digest, generation, offset/limits, `confirmed`). Two
  distinct policies can therefore share a digest only via a SHA256
  collision — no omitted-field aliasing exists. The comment at
  `OperatingClock.mqh:303-308` states the same binding.
- False distinction: the only in-flow byte change that could split an
  otherwise-identical lineage is the `confirmed` flag, and in this flow
  both sides carry confirmed bytes consistently (authorization installs
  a confirmed lineage; adoption copies `m_operating` unchanged). No
  legitimate field change splits `pd == hd` here.
- The Python mirror's `pd == hd` leg itself matches exactly
  (`src/az03_native/service_contracts.py:3111-3119`). The mirror's
  TRIPLE leg does not match the native triple (see I2), and the new
  mirror test (`tests/test_az03_native_service_contracts.py:1115+`)
  genuinely exercises the new leg: installed proof head sequence 0 vs
  checkpoint proof head sequence 1 makes both triples false, so the
  `[installed, new]` result depends on `pd == hd` in both
  implementations. The test passes in the focused run (§7).

## 4. F3 fixture margin — CONFIRMED (legitimate fix, gates untouched)

Verified from the runtime gate code, not the report's prose:

- `Now` (`mt5/Include/AZ03/OperatingClock.mqh:544-568`):
  `derived = observed_utc*1000 + (now - pair_uptime_msc)`,
  `quote_utc = quote.server_epoch*1000 - offset*1000`, refuse with
  `operating_quote_stale` when `|quote_utc - derived| > 2000`.
- Old fixture: candidate observation = quote image + 1 s, so
  `derived - quote_utc = 1000 + (now - pair)`. Refusal as soon as
  post-build elapsed time exceeds 2000 ms (1001 ms throttle wait +
  Timer/Stage work over ~999 ms). New fixture
  (`ControllerCases.mqh:904-905`, observation AT the quote image):
  `derived - quote_utc = now - pair`, i.e. the post-throttle work
  allowance is restored to ~1999 ms instead of ~999 ms. (Wording
  precision, Minor M3: the "full 2000 ms budget" is the post-throttle
  work allowance; the agreement gate itself is unchanged.)
- No gate was weakened: the 2000 ms agreement (`OperatingClock.mqh:567`),
  3000 ms freshness (`OperatingClock.mqh:533-534`), 600 s lease span,
  and 600/300/3000 policy limits (`OperatingClock.mqh:629-630`) are all
  untouched — F3 changes only fixture observation values and a comment.
- No-mutation properties are genuinely asserted, not merely refusal
  codes: the stale branch (`ControllerCases.mqh:935`) checks
  `error.code == "operating_quote_stale"` AND state-digest equality
  across the refusal, and the pending branch (`ControllerCases.mqh:940`)
  checks `clock_recovery_guard` AND state-digest equality. Code trace
  confirms both refusals return before any trailer write or journal
  commit (stale: `Now` failure at `Controller.mqh:670`, before trailer
  encode at line 674; pending: guard at `Controller.mqh:648-652`,
  before `StageWithCheckpoint`). The stale derivation (candidate − 700 s,
  `ControllerCases.mqh:929`) is unchanged.
- Honesty note endorsed: the F3 timing contribution remains inferred
  from gate arithmetic, not measured on Windows — the implementer states
  this plainly, and the Windows re-run must still confirm the
  per-assert codes.

## 5. Recovery end-to-end proof — STRUCTURE SOUND, PRODUCT NOT (see C1)

What the new asserts prove, if the product satisfied them:

- `round20_item3_policy_checkpoint_lineage_installed`
  (`ControllerCases.mqh:838`): reads the committed journal tip via
  `AZReadCommittedOperatingCheckpoint` and asserts exactly 1 lineage,
  `lineages[0].policy.id == "policy-1"`, `policy.id == "policy-1"`,
  `policy.confirmed`. This is sound — authorization flips confirmed at
  `Controller.mqh:592`, so this assert should pass.
- `round20_item3_recovery_checkpoint_lineages_committed`
  (`ControllerCases.mqh:912`): asserts exactly 2 lineages
  `[policy-1, policy-2]`, distinct lineage ids, `policy.id == "policy-2"`.
  Combined with the adjacent `clock_recovery_confirm_success` assert
  (`ControllerCases.mqh:910`: `recovered && rows == new_map.rows &&
  sends == 0`) and the Timer-accept assert
  (`ControllerCases.mqh:899`: `service_sequence == 1`), this proves
  committed-journal content, which is strictly stronger than a
  gate-shape (error-code-only) test.
- What it does NOT prove: `ValidateCandidate` is not exercised on this
  path — correctly, since `ValidateCandidate` belongs to the Item 1
  candidate ceremony and this test uses the legacy Panel-direct
  Stage/Confirm path (ClockCandidateCheck absent-file path returns true
  without it). Export-file content is also not asserted anywhere (see I4).

Windows must still confirm (implementer's §6 list, extended by I4):
Timer acceptance sequence 1; Confirm success with new map rows and
sends 0; stale refusal `operating_quote_stale` with digest identical;
pending-order refusal `clock_recovery_guard` with digest identical; all
four new asserts executing and passing. That list is incomplete as
written — see I4.

## 6. The 11 carried-OPEN lifecycle items — CARRY JUSTIFIED, with stronger evidence than the report cites

Adjudication: **justified**. No fabricated fix was invented, the owner
assignment (Windows lane first for per-assert evidence, then controller
owner) is correct, and the report does not overstate what was done for
these 11 (all rows say OPEN). My own diagnosis STRENGTHENS the cascade
hypothesis with evidence the report did not use, and narrows the
remaining unknown to a single error code:

- The ROUND19 JSON already localizes the cascade start. The
  `p4_summaries.round19-p4-fullorder01.cases.startup_schedule` values
  are `tick_calls = 2, timer_calls = 0, max_feed_work = 0`: the startup
  loop (`ControllerCases.mqh:512-522`) increments ticks once before the
  loop and once per iteration, and increments timers only after a Timer
  call — so the loop broke at the FIRST iteration's Tick, before any
  Timer, via the `Print("Task13 first startup failure ...")` path
  (`ControllerCases.mqh:514`). The report's "26 × 8 = 208" capacity
  arithmetic is irrelevant to the actual failure mode (and understates
  capacity: each iteration has two Drive opportunities, Tick plus
  Timer's internal Tick).
- Poison mechanics then explain the downstream failures without new
  defects: a Step failure poisons (`Controller.mqh:380`, Step loop),
  poisoned Ticks fail at the Drive guard, poisoned Applies fail at the
  Apply guard (`Controller.mqh:543-546` region) — hence Pause, Observe,
  empty-rates and freshly-closed failures — and a poisoned Shutdown
  SKIPS the owner release (`Controller.mqh:1217`: release only `if
  (!m_poisoned)`), so the fresh restart controller's `Init` fails on
  owner contention — hence both restart asserts. The asserts that
  PASSED (duplicate-bar, tick-never-loads, timer-absent via the 250 ms
  Tick throttle, observe-stops, restart-never-restores) are all
  consistent with this poisoned-controller picture.
- The idle assert's failing conjunct is most likely
  `current_component`, not the feed comparison: poisoned Drives return
  before `Status("account", ...)` (`Controller.mqh:365`), so the health
  account component's `last_server` goes stale during the idle loop,
  while the feed-epoch conjunct cannot move without a commit
  (`CaptureFeed`, `Controller.mqh:272-287`, mutates only a copy and
  commits only on non-epoch content change) — and the companion
  journal-sequence assert PASSED, which rules out a committing feed
  change. The report's §5 reasoning addresses only the feed comparison
  and misses this separation.
- The daily assert's failing conjunct is identified by the same
  summary: `daily_baseline_missing.eligible_be_allowed = false`, i.e.
  the `az_controller_be` conjunct, consistent with cascade (backfill
  unprocessed → management not ready) rather than an independent daily
  defect.

Remaining unknown, precisely: the first loop Tick's Step error code
(the `pass=0` print). The Windows ask must target that code
specifically; if it shows an already-poisoned guard
(`controller_storage_or_startup`), the poison predates the loop and the
pre-loop Tick is the suspect instead. See Minor M1 for the required
report amendment. The cascade hypothesis is therefore supported, not a
cover — but the report understates how much the existing JSON already
proves.

## 7. Suites arithmetic — CORRECT as predictions (with one unverifiable baseline)

Recomputed from the current tree:

- `AZAssert(` literal counts: `ControllerCases.mqh` 188 (report's
  185 → 188 ✓), `ClockMaintenanceCases.mqh` 92 (report's 91 → 92 ✓;
  the raw `AZAssert` token count is 95 because three comment lines
  mention "AZAssert" without a call paren — the call count is 92).
- `suites.json` sum over all 22 suites = **3708**; controller = **338**,
  clock_integration = 96, services = 372, clock_producer = 85. The
  controller/total delta (+4) is exactly accounted for: each new assert
  is straight-line and executes exactly once per controller-suite run —
  `ControllerCases.mqh:478` (clock cases, not in a loop), `:838` and
  `:912` (recovery cases, straight-line), and
  `ClockMaintenanceCases.mqh:637` (extension cases, straight-line after
  the restart block). `ClockMaintenanceCases` DOES execute inside the
  controller suite: `AZControllerCases()` (`ControllerCases.mqh:1072`)
  calls `AZControllerClockExtensionCases()`, which is the only caller
  of that function — the new ClockMaintenance assert does not execute
  in any other suite, so no other suite grows.
- CRLF: `ControllerCases.mqh` is fully CRLF (1075/1075 lines);
  `ClockMaintenanceCases.mqh` is LF, as the report states. Spot checks
  found no existing-assert text edits around the new asserts.
- Limitation (Minor M2): Item 3's claimed baseline (total 3704) is not
  independently verifiable in this tree (no git metadata, no base
  snapshot). Services 372 and clock_integration 96 differ from Item 2's
  reported 368/95, which is consistent with a 3704 intermediate baseline
  (3699 + 5) but the intermediate baseline itself is not in-tree, so
  "no other suite changed BY ITEM 3" rests on the implementer's word,
  not on a recomputable diff. The +4 controller delta and the 3708 sum
  themselves are verified.

## 8. Focused re-run + Ruff — REPRODUCED EXACTLY

Command: `PYTHONPATH=src python3 -m pytest` over the 8 focused files
named in the report (`test_az03_native_service_contracts.py`,
`test_az03_native_round20_item1.py`, `test_az03_native_sectionC.py`,
`test_az03_native_clock_producer.py`,
`test_az03_native_clock_producer_extra.py`,
`test_az03_native_controller_recovery_p2p4.py`,
`test_az03_native_clock_adoption.py`, `test_az03_native_controller.py`).

- **176 passed, 3 failed, 1 skipped** — exactly the report's counts.
- The 3 failures are genuinely environmental and unrelated:
  `test_provisioner_writes_native_plaintext_with_owner_only_acl` and
  `test_provisioner_rejects_invalid_input_without_changing_existing_state[True-False]`
  / `[False-True]`, all failing with `FileNotFoundError: 'powershell'`
  (Windows ACL provisioning shelled out on a Linux machine).
- The new test
  `test_round20_item3_recovery_installed_lineage_not_duplicated` passes,
  as do the recovery / adoption / controller / sectionC / round20-item1 /
  clock-producer tests in the set.
- Ruff (scoped to the three touched Python files, via
  `python3 -m ruff` since no `ruff` binary is on PATH): **all checks
  passed**.
- Full pytest is NOT claimed and was not run (standing environmental
  block on missing legacy `test_h1_m5` modules). Focused results are
  not Windows proof.

## 9. Guard audit + scope audit — PASS, with noted limits

- No guard constant was loosened in the Item 3 diff: F1 adds a commit,
  F2a adds a lineage, F2b adds an OR clause, F3 changes fixture
  observation values only; the 2000/3000/600 gates, 600/300/3000 policy
  limits, 258 bound, 1 GiB/record/batch limits, risk/TP/SL/BE rules and
  Tester-only EffectiveLive live in files or lines Item 3 did not
  touch.
- Item 1 files untouched: Item 1's files are `Services/Loop.mqh`,
  `Services/ClockProducer.mqh`, `ServiceRuntimeCases.mqh`,
  `ClockIntegrationCases.mqh`, `clock_producer.py`,
  `clock_adoption.py`, `test_az03_native_round20_item1.py` — none is in
  Item 3's changed set, and Item 1's 11 + 3 `round20_candidate_*`
  asserts are still present in their files. `suites.json` is shared
  with Item 1/2 by nature; see M2 for the baseline caveat.
- Item 2 functions untouched: `TimerOperatingReplay` diagnostics
  (`Controller.mqh:900` print, `OperatingClock.mqh:1871` manifest print)
  and the `Advance` scratch-reset guard (`OperatingClock.mqh:1880-1890`)
  are present with their Item 2 comments intact; Item 3 edited
  different functions in the same files (Timer non-operating branch,
  Apply policy branch, `StageWithCheckpoint` already-check).
- No private content introduced: new values are synthetic fixture data
  only (policy ids `policy-1`/`policy-2`, computed digests, fixture
  epochs/uptimes). No previous report was overwritten; this review is a
  new file and no source/test file was edited by the reviewer.

## Findings

### Critical

**C1 — Recovery Confirm can never succeed: the committed recovery
policy is never flipped to confirmed, so the post-commit export refuses
and poisons the controller.**

Evidence chain (each link verified in code):

1. `AZClockRecoveryStageWithCheckpoint` sets
   `candidate_checkpoint.policy = new_policy`
   (`mt5/Include/AZ03/OperatingClock.mqh:2554`) with no confirmed flip,
   and the new lineage likewise carries the unconfirmed proposal policy
   (line 2551). The Panel-direct proposal is unconfirmed by design
   (Panel preview: "UNCONFIRMED until Confirm").
2. Apply's recovery branch (`mt5/Include/AZ03/Controller.mqh:642-676`)
   never flips it either — unlike the authorization branch, which
   explicitly sets `staged.policy.confirmed = true`
   (`Controller.mqh:592`). An exhaustive search finds that line 592 is
   the ONLY production `.policy.confirmed = true` assignment in the
   tree.
3. After the journal commit, Apply unconditionally exports the
   committed authority (`Controller.mqh:759`):
   `AZPublishAuthorizedPolicy(...)` refuses with
   `operating_policy_unconfirmed` when `!checkpoint.policy.confirmed`
   (`mt5/Include/AZ03/ClockProvisioning.mqh:544-546` — the check fires
   before any file write, so it fails deterministically regardless of
   filesystem), and Apply then sets `m_poisoned = true` and returns
   false (`Controller.mqh:759`).
4. Consequences, all deterministic: `controller.Confirm` returns false,
   so `clock_recovery_confirm_success` (`ControllerCases.mqh:910`)
   fails on its `recovered` conjunct even with F2a/F2b/F3 perfect; the
   new assert `round20_item3_recovery_checkpoint_lineages_committed`
   (`ControllerCases.mqh:912`) fails on its `tip2.policy.confirmed`
   conjunct (the journal tip carries the unconfirmed policy-2 bytes);
   and the poisoned controller then fails the stale assert
   (`ControllerCases.mqh:935`) and the pending assert
   (`ControllerCases.mqh:940`) on error CODE, not on mutation: the
   Apply poison guard returns `control_unconfirmed_or_expired` before
   either guard is reached, instead of `operating_quote_stale` /
   `clock_recovery_guard`.

This alone invalidates the report's disposition of 3 of the 4 recovery
asserts ("FIXED (code) by F2 + F3"). At most the Timer-accept assert is
addressed by F2a (and see I1: even that attribution is unproven).

**Required action (fix worker, exactly):**

1. In `Controller.mqh` Apply, `clock_recovery` branch, AFTER
   `ClockCandidateCheck` (so the candidate-file digest check still sees
   the unconfirmed proposal bytes) and BEFORE
   `AZClockRecoveryStageWithCheckpoint`, set the LOCAL proposal copy's
   policy to confirmed (`proposal.policy.confirmed = true`; `proposal`
   is already a local copy at `Controller.mqh:641`). This makes the
   staged checkpoint policy, the new lineage policy, the transition
   digests and the lineage root all derive from confirmed bytes
   consistently — do NOT flip only `staged.policy` after staging, which
   would leave the transition proof and lineage root bound to
   unconfirmed bytes and the new lineage policy unconfirmed.
2. Mirror the confirmed state in Python: `recovery_confirm` in
   `src/az03_native/service_contracts.py` must set the committed
   checkpoint policy AND the new lineage policy to confirmed, and the
   focused Python set must still pass (it includes
   `test_az03_native_round20_item1.py`, so Item 1's candidate path is
   covered; the Apply-level flip covers both Panel-direct and
   candidate-mode recovery Confirms since both funnel through Apply).
3. Do NOT weaken assert `ControllerCases.mqh:912`: its confirmed
   conjunct is the CORRECT expectation of the intended design and
   becomes true once (1) lands. Re-run the focused Python set + Ruff
   after the change.
4. Extend the report's §6 Windows ask with the export-content check in
   I4 before the re-run.

### Important

**I1 — Timer-accept attribution to F2a is plausible but NOT proven;
the implementer traces no failing step for the quote-only batch.**

The assert (`ControllerCases.mqh:899`) has a single conjunct
(`service_sequence == 1`) produced by the operating-path commit
(`Controller.mqh:1037`) after a successful `TimerOperatingReplay`.
My trace finds no learn-mode blocker for this batch: a single
`Advance` call walks and folds one genesis batch in the same call
(`OperatingClock.mqh:1905-1976`); a quote record in learn mode becomes
active and folds without lease structural checks
(`OperatingClock.mqh:1448`, `1514-1518`); coverage is empty on both
sides; `ProvesCoverageAdvance` is trivially true with committed head
sequence 0. F2a is correct and harmless here, but the report does not
identify which step failed in ROUND19 for this assert, so F2a may not
be its fix at all (e.g. an Accept-freshness timing failure on a slow
run would survive F2a untouched).

**Required action:** Windows re-run must confirm Timer acceptance, and
if it still fails, the fix worker must diagnose from the Item 2 replay
diagnostic prints (manifest vs chain-end vs phase-0 codes) rather than
assuming F2a; amend the report's §3 Timer row to "attribution
unproven" until then.

**I2 — Python mirror already-rule does NOT match the native rule
exactly (triple leg differs).**

Native: `(generation AND coverage.sequence AND proof_head.last_sequence)
OR pd == hd` (`OperatingClock.mqh:2493-2494`). Python:
`(full policy dict AND full coverage dict AND full proof_head dict
equality) OR pd == hd` (`service_contracts.py:3118-3120`). Full-dict
equality is strictly narrower: same generation / coverage sequence /
head sequence with policy bytes differing (e.g. only the `confirmed`
flag) is already-true natively but appends in Python. The new mirror
test does not discriminate the legs (both triples are false there).
This matters for C1's fix: flipping only the checkpoint policy's
confirmed flag would make the NEXT recovery diverge (native triple
true, Python appends).

**Required action:** align the Python triple leg to the native scalars
(generation, coverage sequence, proof-head last sequence) or prove the
corner unreachable in all states reachable after C1's fix; keep the
`pd == hd` leg as is; re-run the focused set.

**I3 — Operating-home authorization currently succeeds while leaving
a policy/lineage mismatch Timer will refuse; the report's "design
decision" note understates this.**

`AZClockPolicyAuthorizable` permits a generation+1, different-offset
authorization on an operating home (`OperatingClock.mqh:2642-2645`),
and Apply then stages `m_operating` with the policy replaced but the
old lineages carried (`Controller.mqh:590`, `592`) and no new lineage
appended. A subsequent policy-2 frame's records bind the lineage-2 id,
which no retained lineage matches, so cursor fold refuses with
`operating_replay_lineage` (`OperatingClock.mqh:1512`). Until the
design decision lands, operating-home authorization is not merely
"unappended" — it strands the checkpoint.

**Required action (design owner, not the Item 3 fix worker):** decide
append (with coverage/head semantics for the new lineage) vs refuse
authorization on an operating home (e.g. `clock_recovery_required`,
as bare extension already does); until decided, the Windows lane must
not treat operating-home authorization as working, and the report's
§5.2 must state the strand consequence.

**I4 — Windows confirmation ask (§6) is incomplete in two places.**

(a) No native assert checks export-file content: Confirm returning true
implies `AZPublishAuthorizedPolicy` did not fail, but nothing verifies
`clock-policy.bin` carries policy-2 bytes or that the authority
descriptor matches the journal tip. (b) The stale/pending ask says
"committed digest byte-identical", but the test asserts STATE-digest
equality (`AZClockStateDigest`), not journal sequence / record-digest
identity — the latter is implied by "no commit before refusal" but is
never asserted.

**Required action:** extend §6 to require (a) Windows verification of
export content against the tip (e.g. `AZVerifyCommittedPolicyAuthority`
against policy-2) after a successful recovery Confirm, and (b)
confirmation of both state-digest equality AND journal
sequence/record-digest unchanged across each refusal.

### Minor

**M1 — Lifecycle §5 understates the evidence already in the ROUND19
JSON (carry itself is justified; see §6).**

The report does not use `tick_calls = 2 / timer_calls = 0` (first-Tick
localization), the poison → Shutdown-release → restart-init link, the
idle assert's conjunct separation (failing conjunct most likely
`current_component`, not the feed comparison), or the daily summary's
`eligible_be_allowed = false` (the `be` conjunct). The Windows ask
should target the first-Step error code specifically (see §6).

**Required action:** amend report §5 with the §6 localization and
narrow the Windows ask to: first-loop-Tick Step error code, plus the
failing conjunct for the idle assert if it still fails after the
startup root is fixed. No code change.

**M2 — Item 3's suites baseline (3704) is not independently
verifiable in-tree (limitation, not a defect).**

See §7. The +4 controller delta and the 3708 sum are verified; "no
other suite changed by Item 3" cannot be recomputed without the base
snapshot.

**Required action:** none for the fix worker; the coordinator should
retain the pre-Item-3 `suites.json` (or a base-tree hash) with future
items so registry deltas are diffable.

**M3 — F3 wording precision ("full 2000 ms budget").**

Precisely, the at-quote move restores ~1999 ms of post-throttle work
allowance (elapsed allowance 3000 ms vs 2000 ms for the agreement
check); the gates themselves are untouched (verified, §4).

**Required action:** none (code); optionally tighten report §2 F3
wording. No re-review needed for this item alone.

## What the fix worker must change (FAIL closure checklist)

1. C1(1): confirmed flip of the local proposal policy copy in Apply
   `clock_recovery`, after `ClockCandidateCheck`, before
   `StageWithCheckpoint`.
2. C1(2): Python mirror confirmed-state alignment in
   `recovery_confirm` (checkpoint policy + new lineage policy).
3. I2: Python already-triple alignment to native scalars (or a proof
   the corner is unreachable after C1).
4. I4: report §6 extended with export-content verification and
   journal-identity confirmation for no-mutation asserts.
5. Re-run: focused 8-file Python set (must return to 176 passed /
   3 environmental powershell failures / 1 skipped, plus the new mirror
   test) and scoped Ruff on the touched Python files.
6. Re-review: this reviewer (or a fresh reviewer) re-checks C1's fix
   and the amended §6 before any Windows re-run is claimed as
   confirmation. Design-owner I3 and Windows-lane lifecycle evidence
   (M1) proceed in parallel and do not block the C1 fix itself.

No push, no Live, no EA attach, no migration commit, no Telegram send
was performed or is authorized by this review.
