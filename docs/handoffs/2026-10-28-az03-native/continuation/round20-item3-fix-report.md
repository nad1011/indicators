# ROUND20 Item 3 — FAIL-review fix note (C1 + I2 + remaining findings)

- **Role:** ROUND20 Item 3 fix worker (fix-only after a FAIL review; single worker, no subagents).
- **Tree:** `~/workspace/az03/d4f497c/` only. Older trees untouched.
- **Review fixed:** `docs/handoffs/2026-10-28-az03-native/continuation/round20-item3-review.md`
  (verdict FAIL — 1 Critical, 4 Important, 3 Minor).
- **Implementer report:** `docs/handoffs/2026-10-28-az03-native/continuation/round20-item3-report.md`
  — **NOT rewritten.** Every report-wording correction below lives in this fix note,
  which acts as the dated addendum to that report's §5/§6. No history in the
  implementer report was altered, and no previous report was overwritten.
- **Status of this closure:** code-level fixes + Python mirror alignment only.
  **All native cases are NOT RUN on this Linux machine** (no MT5 / MetaEditor /
  PowerShell / Wine / runner / private state) and **compilation is unproven here**.
  Nothing below is Windows/MT5 proof or release certification. Overall AZ03 status
  stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
- **Hard rules kept:** no push, no Live enablement, no production EA attach, no
  migration commit (Observe-only), no real Telegram send, no guard loosened, no
  private content in any file written. F1, F2a, F2b-as-a-rule and F3 logic were
  **not reworked** — the review confirms them and this fix touches only the
  C1 flip, the I2 mirror alignment, and comments/docstrings for those two changes.

## 1. CRITICAL C1 — FIXED in code (native + Python mirror)

### The defect (as reviewed)

`AZClockRecoveryStageWithCheckpoint` staged the unconfirmed proposal policy
(`OperatingClock.mqh:2554`, `candidate_checkpoint.policy = new_policy`) and Apply's
`clock_recovery` branch never flipped it — unlike the authorization branch, whose
`staged.policy.confirmed = true` at `Controller.mqh:592` is the only production
confirmed-flip in the tree. After the journal commit, Apply unconditionally exports
via `AZPublishAuthorizedPolicy` (`Controller.mqh:759` pre-fix numbering), which
refuses with `operating_policy_unconfirmed` when `!checkpoint.policy.confirmed`
(`ClockProvisioning.mqh:546`, before any file write), and Apply then poisons and
returns false. Deterministic consequences: `clock_recovery_confirm_success` fails
on its `recovered` conjunct, new assert `:912` fails on its `tip2.policy.confirmed`
conjunct, and the poisoned controller fails both no-mutation asserts on error CODE
(the poison guard returns `control_unconfirmed_or_expired` before the stale/pending
guards are reached).

### Native fix — exact prescribed placement

**File:** `mt5/Include/AZ03/Controller.mqh`, Apply, `clock_recovery` branch.

Before (pre-fix line numbers):

- `:641` `AZClockRecoveryProposal proposal=request.recovery_proposal;` (local copy)
- `:642-643` self-confirm refusal (`if(proposal.policy.confirmed)` → `clock_recovery_self_confirm`)
- `:647` `if(!ClockCandidateCheck(request,"clock_recovery",proposal.policy,error)) return false;`
- `:655` `if(!AZClockRecoveryStageWithCheckpoint(...)) return false;` — staged from
  unconfirmed proposal bytes.

After (current line numbers; the flip shifted later lines by +14):

- `:647` `ClockCandidateCheck` call — unchanged, still sees the unconfirmed proposal bytes.
- `:648-660` new comment recording the C1 rationale (quoted in substance: flip after
  `ClockCandidateCheck` and after the self-confirm refusal, before staging, so the
  staged checkpoint policy, new lineage policy, transition digests and lineage root
  all derive from confirmed bytes consistently; the stored/authorized policy is not
  touched; the authorization flip at `:592` is unchanged).
- `:661` **`proposal.policy.confirmed=true;`**
- `:669` `AZClockRecoveryStageWithCheckpoint` call — unchanged call, now staged from
  confirmed proposal bytes.

What was deliberately NOT changed, per the prescription:

- The stored/authorized policy itself was not flipped (`proposal` is a local copy of
  the request struct; flipping it cannot reach the stored policy or the journal tip
  of any earlier commit).
- The authorization flip at `Controller.mqh:592` is byte-unchanged (verified by grep).
- `AZPublishAuthorizedPolicy`'s refusal semantics at `ClockProvisioning.mqh:546`
  are byte-unchanged (verified by grep) — the export still refuses any genuinely
  unconfirmed committed policy; it now succeeds on this path because the committed
  policy is genuinely confirmed.
- No gate was loosened: the 2000 ms agreement (`OperatingClock.mqh:567`), 3000 ms
  freshness (`:533-534`), 600 s lease span, 600/300/3000 policy limits, 258 bound and
  all other guard constants are untouched. `AZClockLeasePolicyValid` does not check
  the `confirmed` flag, so the flip cannot trip staging validation, and no code after
  staging re-checks the proposal against the candidate-file digest (that check lives
  entirely inside the already-completed `ClockCandidateCheck`).
- Assert `ControllerCases.mqh:912`
  (`round20_item3_recovery_checkpoint_lineages_committed`, including its
  `tip2.policy.confirmed` conjunct) is **unchanged** — verified by grep at line 912,
  text identical to the reviewed version. It was not edited to dodge the failure.
  The flip also covers candidate-mode recovery Confirms, since both Panel-direct and
  candidate-mode paths funnel through this same Apply branch.

### Why Apply now succeeds where it poisoned before, and why the no-mutation asserts now see the right code

- **Confirm success:** `StageWithCheckpoint` now copies the confirmed proposal policy
  into `candidate_checkpoint.policy` and into the new lineage's policy, and computes
  the transition digest and lineage root from confirmed policy bytes. The journal
  commit therefore stores a confirmed policy-2 tip, so the post-commit
  `AZPublishAuthorizedPolicy` export passes its `:546` confirmed check, Apply does
  not poison, and `controller.Confirm` returns true — satisfying
  `clock_recovery_confirm_success` (`:910`) and the `:912` tip assert (exactly 2
  lineages `[policy-1, policy-2]`, distinct ids, `tip2.policy.id == "policy-2"`,
  `tip2.policy.confirmed`).
- **No-mutation asserts:** because the successful Confirm no longer poisons the
  controller, the later stale branch reaches `Now` and refuses with
  `operating_quote_stale` (`:935`, with state-digest equality), and the pending-order
  branch reaches its guard and refuses with `clock_recovery_guard` (`:940`, with
  state-digest equality) — instead of both failing on the poison guard's
  `control_unconfirmed_or_expired`. The refusals themselves still return before any
  trailer write or journal commit, so the no-mutation properties are unchanged.

### Python mirror — C1(2)

**File:** `src/az03_native/service_contracts.py`, `recovery_confirm` (`:3224`).

- Before: a successful confirm returned a deepcopy with only
  `operating_capability = True`; checkpoint policy and new lineage policy stayed
  unconfirmed.
- After (`:3248-3251`): on the same successful-confirm path (gates unchanged —
  full-flat, no pending order, staged lease unchanged, lease inside its half-open
  600 s window), the committed copy additionally sets
  `committed["checkpoint"]["policy"]["confirmed"] = True` and, when lineages exist,
  `lineages[-1]["policy"]["confirmed"] = True` (the new lineage; prior lineages are
  never touched). The docstring records the mirror rationale. Refusal paths raise
  before any flip, so a refused confirm still commits nothing.
- Noted for the re-reviewer (not changed — outside the prescribed C1(2) scope):
  the stage-computed transition proof digest is not recomputed inside
  `recovery_confirm`; natively the transition digest is computed inside
  `StageWithCheckpoint` from the already-flipped bytes, so the native committed
  transition digest binds the confirmed policy digest while the Python mirror's
  staged transition proof still binds the pre-confirm policy digest. No existing
  test asserts on that binding, and no change was made to it here.

## 2. IMPORTANT I2 — FIXED: Python already-triple aligned to the native scalars

### Before / after legs

Native rule (unchanged — verified, `OperatingClock.mqh:2493-2494`):

```
already = (last.policy.generation == checkpoint.policy.generation
           AND last.coverage.sequence == checkpoint.coverage.sequence
           AND last.proof_head.last_sequence == checkpoint.proof_head.last_sequence)
          OR (pd == hd)
```

where `pd`/`hd` are `AZOperatingPolicyDigest` (SHA256 of the full
`AZOperatingEncodePolicy` encoding, covering every `AZClockLeasePolicy` field —
confirmed by the reviewer, no aliasing gap, not touched).

Python mirror before (`service_contracts.py`, `recovery_stage`):

```
(last["policy"] == old_policy
 AND last["coverage"] == checkpoint["coverage"]
 AND last["proof_head"] == checkpoint["proof_head"])
OR policy_digest(last["policy"]) == policy_digest(old_policy)
```

— full-dict equality, strictly narrower than the native triple: same generation /
coverage sequence / head sequence with policy bytes differing (e.g. only the
`confirmed` flag) is already-true natively but appended in the old mirror. This
corner matters after C1: flipping only a checkpoint policy's confirmed flag must
not make the next recovery diverge between native and mirror.

Python mirror after (`service_contracts.py:3127-3134`):

```
triple_match = (last_policy["generation"] == old_policy["generation"]
                AND last_coverage["sequence"] == checkpoint["coverage"]["sequence"]
                AND last_head["last_sequence"] == checkpoint["proof_head"]["last_sequence"])
if (triple_match
        or policy_digest(last["policy"]) == policy_digest(old_policy)):
```

— the same three legs with the same scalar semantics as native; the `pd == hd`
leg is unchanged. Missing/non-dict components fail closed into the append path
(`triple_match` requires all three components to be dicts), never into a match.

### Proof

- The existing mirror test
  `test_round20_item3_recovery_installed_lineage_not_duplicated`
  (`tests/test_az03_native_service_contracts.py:1115+`) passes in the focused run
  (see §5), as does the whole `test_az03_native_service_contracts.py` file except
  the 3 environmental powershell failures.
- Discriminating ad-hoc check (run, not persisted as a test file, so no suite or
  assert count changes): a checkpoint whose installed lineage policy differs from
  the checkpoint policy ONLY in the `confirmed` flag, with identical generation,
  coverage sequence and proof-head last sequence, stages exactly
  `[installed, new]` (2 lineages) under the new mirror — the old mirror appended a
  third lineage. The same ad-hoc run confirmed `recovery_confirm` flips exactly the
  committed checkpoint policy and the new (last) lineage policy, leaving the prior
  lineage's policy untouched.

## 3. Every other Important / Minor finding — disposition

### I1 — Timer-accept attribution to F2a: CORRECTED (wording, in this note) — Windows confirmation still required

- **Disposition: report-wording correction, no code change.** The implementer
  report's §3 row for `clock_recovery_timer_accepts_operating_frame` is amended
  here to **"attribution unproven"**: F2a is correct and harmless for this batch
  (single `Advance` walks/folds one genesis batch in one call; a quote record in
  learn mode becomes active and folds without lease structural checks; coverage is
  empty on both sides; `ProvesCoverageAdvance` is trivially true with committed
  head sequence 0), but the reviewer traces no learn-mode blocker for the
  quote-only batch, so F2a may not be this assert's fix at all (e.g. an
  Accept-freshness timing failure on a slow run would survive F2a untouched).
- **Windows ask (see §4):** confirm Timer acceptance (sequence 1); if it still
  fails, diagnose from the Item 2 replay diagnostic prints (manifest vs chain-end
  vs phase-0 codes) rather than assuming F2a. This item is carried as a
  Windows-confirmation item, not a code defect fix.

### I3 — Operating-home authorization strands the checkpoint: CARRIED-OPEN — owner: design owner

- **Disposition: carried-OPEN, no code change by this fix worker** (a fix here
  would be a design decision, not a silent edit — exactly as the review requires).
- **Corrected consequence statement (amending report §5.2 in this note):**
  `AZClockPolicyAuthorizable` permits a generation+1, different-offset authorization
  on an operating home (`OperatingClock.mqh:2642-2645`), and Apply then stages
  `m_operating` with the policy replaced but the old lineages carried
  (`Controller.mqh:590`, `:592`) and no new lineage appended. A subsequent policy-2
  frame's records bind the lineage-2 id, which no retained lineage matches, so
  cursor fold refuses with `operating_replay_lineage` (`OperatingClock.mqh:1512`).
  Until the design decision lands, operating-home authorization is **not merely
  "unappended" — it strands the checkpoint**.
- **Required decision (design owner):** append (with coverage/head semantics for
  the new lineage) vs refuse authorization on an operating home (e.g.
  `clock_recovery_required`, as bare extension already does).
- **Interim rule:** the Windows lane must not treat operating-home authorization as
  working. This does not block the C1 fix: the recovery test in scope uses a
  non-operating home.

### I4 — Windows confirmation ask (§6) incomplete: CORRECTED — extended ask in §4 of this note

- **Disposition: fixed as a wording/ask correction in this note** (the implementer
  report itself was not rewritten; §4 below is the extended §6).
- **(a) Export-content verification (new):** no native assert checks export-file
  content — Confirm returning true only implies `AZPublishAuthorizedPolicy` did
  not fail. The Windows lane must verify `clock-policy.bin` carries policy-2 bytes
  and the authority descriptor matches the journal tip (e.g.
  `AZVerifyCommittedPolicyAuthority` against policy-2) after a successful recovery
  Confirm. This check is also the direct Windows confirmation that C1 landed: a
  pre-C1 build cannot produce a confirmed export at all.
- **(b) Journal-identity confirmation for no-mutation asserts (new):** the
  stale/pending asks previously said "committed digest byte-identical", but the
  tests assert STATE-digest equality (`AZClockStateDigest`), not journal sequence /
  record-digest identity. The Windows lane must confirm BOTH state-digest equality
  AND journal sequence/record-digest unchanged across each refusal.

### M1 — Lifecycle §5 understates the ROUND19 JSON evidence: CORRECTED (evidence statement, in this note) — carry itself unchanged

- **Disposition: wording/evidence correction, no code change.** The 11 carried-OPEN
  lifecycle disposition is **not touched** (carry JUSTIFIED per the reviewer; owner
  assignment — Windows lane first for per-assert evidence, then controller owner —
  is correct).
- **Strengthened evidence statement (this note supersedes the report's §5 reasoning
  for these items):** the ROUND19 JSON already localizes the cascade start. The
  `p4_summaries.round19-p4-fullorder01.cases.startup_schedule` values are
  `tick_calls = 2, timer_calls = 0, max_feed_work = 0`: the startup loop
  (`ControllerCases.mqh:512-522`) increments ticks once before the loop and once
  per iteration, and increments timers only after a Timer call — so the loop broke
  at the **first iteration's Tick, before any Timer**, via the
  `Print("Task13 first startup failure ...")` path (`ControllerCases.mqh:514`). The
  report's "26 × 8 = 208" capacity arithmetic is irrelevant to the actual failure
  mode (and understates capacity: each iteration has two Drive opportunities, Tick
  plus Timer's internal Tick).
- **Cascade mechanics (strengthening, not inventing, a fix):** a Step failure
  poisons (`Controller.mqh:380`, Step loop); poisoned Ticks fail at the Drive guard;
  poisoned Applies fail at the Apply guard (`Controller.mqh:543-546` region) — hence
  Pause, Observe, empty-rates and freshly-closed failures; and a poisoned Shutdown
  SKIPS the owner release (`Controller.mqh:1217`: release only `if (!m_poisoned)`),
  so the fresh restart controller's `Init` fails on owner contention — hence both
  restart asserts. The asserts that PASSED (duplicate-bar, tick-never-loads,
  timer-absent via the 250 ms Tick throttle, observe-stops, restart-never-restores)
  are all consistent with this poisoned-controller picture.
- **Conjunct separations the report missed:** the idle assert's failing conjunct is
  most likely `current_component`, not the feed comparison — poisoned Drives return
  before `Status("account", ...)` (`Controller.mqh:365`), so the health account
  component's `last_server` goes stale during the idle loop, while the feed-epoch
  conjunct cannot move without a commit (`CaptureFeed`, `Controller.mqh:272-287`,
  mutates only a copy and commits only on non-epoch content change) — and the
  companion journal-sequence assert PASSED, which rules out a committing feed change.
  The daily assert's failing conjunct is identified by the same summary:
  `daily_baseline_missing.eligible_be_allowed = false`, i.e. the `az_controller_be`
  conjunct, consistent with cascade (backfill unprocessed → management not ready)
  rather than an independent daily defect.
- **Remaining unknown, precisely:** the first loop Tick's Step error code (the
  `pass=0` print). If it shows an already-poisoned guard
  (`controller_storage_or_startup`), the poison predates the loop and the pre-loop
  Tick is the suspect instead. The narrowed Windows ask is in §4.

### M2 — Item 3 suites baseline (3704) not independently verifiable in-tree: LIMITATION RETAINED, no fix-worker action

- **Disposition: limitation, not a defect; no action for this fix worker** (per the
  review's required action). The +4 controller delta and the 3708 sum are verified
  (see §5); "no other suite changed BY ITEM 3" still rests on the implementer's word,
  not on a recomputable diff, because no base snapshot or git metadata exists in
  this tree.
- **Coordinator action (carried):** retain the pre-Item-3 `suites.json` (or a
  base-tree hash) with future items so registry deltas are diffable. This fix adds
  no native asserts, so it does not change the registry question either way.

### M3 — F3 wording precision ("full 2000 ms budget"): CORRECTED (wording, in this note only)

- **Disposition: wording correction, no code change.** Precisely, the at-quote move
  restores **~1999 ms of post-throttle work allowance** (elapsed allowance 3000 ms
  vs 2000 ms for the agreement check); the agreement gate itself (2000 ms,
  `OperatingClock.mqh:567`), the 3000 ms freshness gate, the 600 s lease span and
  the 600/300/3000 policy limits are unchanged. The report's §2 F3 phrase "the full
  2000 ms budget" is therefore corrected here to "~1999 ms of post-throttle work
  allowance against the unchanged 2000 ms agreement gate".
- **Deliberate non-change:** the fixture header comment in `ControllerCases.mqh`
  (`:801`, "the budget is the full 2000 ms") was intentionally left byte-unchanged.
  The review requires no code action for M3, and editing that comment would shift
  every later line number — including assert `:912` — for no behavioural gain. The
  correction lives in this note instead. No re-review is needed for M3 alone.

## 4. Extended §6 Windows ask (implementer report §6 + review I4 + C1 + I1 + M1)

The Windows lane must confirm, per item (all still NOT RUN on this machine):

- **F1 groups (21):** unchanged from report §6 — each assert's committed
  sequence/digest matches the §3 table (calendar `mode+1`; service floor 10/11/12;
  extension 7/8) AND capability (`ready.clock.id`) is 0 for capability-rejected
  frames and > 0 for good frames.
- **Recovery (4):** Timer acceptance (sequence 1) — with the I1 caveat that its
  attribution to F2a is unproven; if it still fails, diagnose from the Item 2 replay
  diagnostic prints, not from F2a. Confirm success (new map rows, sends 0, journal
  tip lineages exactly `[policy-1, policy-2]`). Stale refusal code
  `operating_quote_stale` with state-digest equality AND journal sequence /
  record-digest unchanged before/after. Pending-order refusal code
  `clock_recovery_guard` with state-digest equality AND journal sequence /
  record-digest unchanged before/after.
- **Recovery export content (new, I4(a) + C1):** after a successful recovery
  Confirm, verify `clock-policy.bin` carries policy-2 bytes and the authority
  descriptor matches the journal tip (e.g. `AZVerifyCommittedPolicyAuthority`
  against policy-2). A pre-C1 build cannot pass this check.
- **New asserts (4):** confirm all four execute and pass; any failure is a new
  defect, not a fixture adjustment, unless the Windows log proves the expectation
  itself wrong. Assert `:912` must pass with its `tip2.policy.confirmed` conjunct
  intact as written.
- **Lifecycle (11):** per assert, the failing conjunct and the error code, with
  priority on the narrowed ask — the first-loop-Tick Step error code (the `pass=0`
  / "Task13 first startup failure" print), plus the failing conjunct for the idle
  assert if it still fails after the startup root is fixed. Do not re-litigate the
  P4 management phases: they are not the failing group.
- **Operating-home authorization (I3, interim rule):** do not treat as working
  until the design owner decides append vs refuse; report any
  `operating_replay_lineage` refusal on a policy-2 frame after an operating-home
  authorization as the known strand, not as a new defect.

## 5. Verification

### Files touched (2 only)

| File | Change |
|---|---|
| `mt5/Include/AZ03/Controller.mqh` | C1 flip + comment only (`:648-661`). Authorization flip `:592` unchanged; no guard constant touched. |
| `src/az03_native/service_contracts.py` | I2 triple alignment (`:3127-3134`); C1 `recovery_confirm` flip (`:3248-3251`) + docstring. |

`ControllerCases.mqh` was examined and deliberately left untouched (1075 CRLF lines,
`AZAssert` literal count still 188, assert `:912` text unchanged).
`OperatingClock.mqh` (native F2b rule), `ClockProvisioning.mqh` (export refusal),
`suites.json` and the implementer report were not edited.

### Focused Python tests — exact counts

Command: `PYTHONPATH=src python3 -m pytest` over the 8 focused files from the Item 3
report (`test_az03_native_service_contracts.py`, `test_az03_native_round20_item1.py`,
`test_az03_native_sectionC.py`, `test_az03_native_clock_producer.py`,
`test_az03_native_clock_producer_extra.py`,
`test_az03_native_controller_recovery_p2p4.py`,
`test_az03_native_clock_adoption.py`, `test_az03_native_controller.py`).

- **176 passed, 3 failed, 1 skipped** — identical to the pre-fix baseline (review §8)
  and to the implementer report's counts.
- The 3 failures are the same pre-existing environmental powershell failures, all in
  `test_az03_native_service_contracts.py`, all `FileNotFoundError: 'powershell'`
  (Windows ACL provisioning shelled out on a Linux machine):
  `test_provisioner_writes_native_plaintext_with_owner_only_acl` and
  `test_provisioner_rejects_invalid_input_without_changing_existing_state[True-False]`
  / `[False-True]`. No failure is attributable to this fix.
- The new mirror test `test_round20_item3_recovery_installed_lineage_not_duplicated`
  passes, as does `test_operating_recovery_stage_and_confirm_expiry_and_flat`
  (verified explicitly: 2 passed for the `-k "round20_item3 or
  operating_recovery_stage_and_confirm"` selection).
- Full pytest is NOT claimed (standing environmental block on missing legacy
  `test_h1_m5` modules). Focused results are not Windows proof.

### Ruff — scoped to the touched Python file

Command: `python3 -m ruff check src/az03_native/service_contracts.py` (no `ruff`
binary is on PATH). Result: **all checks passed**.

### Suites totals — confirmation (unchanged by this fix)

No native asserts were added, removed or edited, so no registry update was needed
or made. Verified by recomputation from the current tree:

| | Count |
|---|---|
| controller | **338** |
| clock_integration | 96 |
| services | 372 |
| clock_producer | 85 |
| **Total (22 suites)** | **3708** |

This matches the pre-fix baseline (controller 338, total 3708) exactly. The M2
baseline caveat (pre-Item-3 3704 not independently verifiable in-tree) is
unchanged and retained.

### Guard / refusal-semantics confirmation (grep + file inspection)

- Authorization flip `Controller.mqh:592` unchanged.
- Export refusal `ClockProvisioning.mqh:546` (`operating_policy_unconfirmed`)
  unchanged.
- Assert `ControllerCases.mqh:912` unchanged.
- Native already-rule `OperatingClock.mqh:2493-2494` unchanged.
- No guard constant loosened (no guard line edited in either touched file).

## 6. Explicit statements

- F1 (Timer non-operating floor commit), F2a (exactly-one lineage install),
  F2b-as-a-rule (native `pd == hd` rule) and F3 (gate arithmetic, no-mutation via
  state-digest equality) logic was **not reworked** by this fix. The only native
  behavioural change is the C1 confirmed flip; the only Python behavioural changes
  are the I2 triple alignment and the C1 confirm flip.
- All native cases — new, changed and pre-existing — remain **NOT RUN** here;
  compilation is unproven here. The C1 and I2 fixes are code-level and mirror-level
  only until the Windows lane re-runs and confirms §4.
- The 11 carried-OPEN lifecycle items keep their disposition (JUSTIFIED carry,
  Windows lane first, then controller owner); only their evidence statement was
  strengthened (§3 M1). I3 stays carried-OPEN with the design owner. M2 stays a
  retained limitation for the coordinator.
- No push, no Live, no EA attach, no migration commit, no real Telegram send, no
  guard loosening, and no private content was introduced by this fix.
