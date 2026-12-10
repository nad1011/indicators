# ROUND25 Item 2 — Four carried Item 5 recovery evidence gaps

Date: 2026-11-02 (Asia/Bangkok). Tree: `~/workspace/az03/f7b0490/`
(base remote head `f7b0490`, branch `feature/az03-native-mql5`).
Scope: **Item 2 only.** Item 1 (ROUND20 clock-integration timing) is
CLOSED and was not touched: no change to
`mt5/Tests/AZ03/ClockIntegrationCases.mqh`, its ROUND20 block, its
timing prints, or the Item 1 report. No push. No other tree touched.

**Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
This machine has no MT5/MetaEditor/PowerShell/Wine/runner/private
state, so the 6 new native asserts below are **PREDICTIONS until
Windows re-runs them** — they are never reported as native PASS.
The 4 new Python mirror tests DID run here and pass (see §6).

## Explicit non-conflation

This item does **not** settle the carried post-authorization
policy-2 / operating-home design issue, and must not be conflated
with it. The ROUND24-verified policy-1 Timer fix (controller
recovery Timer policy-1 mismatch, CLOSED) is also distinct from
this item: what was passing there was the recovery Confirm itself
and its state-digest neighbors. Those passes did not prove the four
gaps below, because (i) a state digest never reads the journal
record chain back, (ii) an authorization record digest is a
different value from a state digest, and (iii) file-existence
checks never decode export contents. Operating-home recovery
stays refused fail-closed; nothing here touches it.

## What the gaps are, in the code's own terms

The recovery ceremony is native Controller `clock_recovery`
Stage/Confirm (`mt5/Include/AZ03/Controller.mqh`, Apply):
guards (Observe/flat/resolved) → `AZClockRecoveryStageWithCheckpoint`
→ explicit runtime-anchor check → `Now` against the bound quote →
journal commit with trailer → `AZPublishAuthorizedPolicy`
(policy file first, authority descriptor LAST) from the committed
journal tip (`m_journal.Sequence()`, `m_owner.Generation()`,
`m_journal.Digest()`). "Authorization record digest" in this
report means exactly that tip value: the SHA256 of the last
committed journal payload returned by
`AZReadCommittedOperatingCheckpoint` (sequence/generation/digest
triple), which is also the descriptor's
`authorization_record_digest`. All new native asserts live in the
existing genuine recovery fixture
`AZControllerClockRecoveryCases()` in
`mt5/Tests/AZ03/ControllerCases.mqh` (genuine journal-authorized
recovery: policy-1 authorized, Timer-accepted operating frame,
policy-2 recovery Confirm committed — not a synthetic fixture).
No synthetic fixture is presented as genuine proof anywhere here.

## Per-gap fixture, property, and mutation check

### (a) Journal sequence invariance for REFUSED stale operations

- Fixture: after the successful policy-2 recovery Confirm, the
  existing generation-3 stale proposal (candidate lease observed
  700 s before the bound quote) is staged and confirmed a second
  time. The second attempt is independent: Panel `Stage` resets
  the staged request and `Confirm` consumes it, and the first
  refusal happens at `Now`, before any trailer staging or commit,
  so no poisoned/staged state carries over.
- Before the second attempt the test captures the full
  `journal.bin` bytes (new helper
  `AZControllerReadJournalBytes`, see §5) and
  `controller.State().journal.sequence`. After the refusal it
  captures both again.
- Assert
  `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical`
  (ControllerCases.mqh:1050): refusal code
  `operating_quote_stale`, both journal reads succeed, byte
  arrays equal via `AZProvisioningBytesEqual`, sequences equal.
  Byte equality, not length equality: a same-length rewrite with
  different bytes fails.

### (b) Authorization record digest invariance for REFUSED operations

- Same shape as (a), on both code paths, because the guard path
  and the quote path refuse at different points (guard before any
  quote/`Now` check; quote at `Now`), so one path's proof cannot
  stand in for the other's.
- Stale variant, assert
  `round25_item2_stale_refusal_leaves_authorization_record_digest_identical`
  (ControllerCases.mqh:1053): tip sequence, owner generation and
  record digest from `AZReadCommittedOperatingCheckpoint` are
  identical before/after, and still equal the recovery tip
  (`tip2_seq`, `tip2_digest`).
- Pending variant: the pending order (ticket `555`, installed by
  the existing pending setup, still installed at this point) is
  kept in place, the same stale proposal is staged/confirmed
  again, and assert
  `round25_item2_pending_refusal_leaves_authorization_record_digest_identical`
  (ControllerCases.mqh:1076) requires the same tip triple
  invariance with refusal code `clock_recovery_guard`. Its
  companion journal-bytes assert is
  `round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical`
  (ControllerCases.mqh:1073). The existing order-clear runs after
  these asserts, unchanged.

### (c) Exported POLICY contents decoded and validated

- Fixture: immediately after the successful recovery Confirm and
  its tip read (`tip2`), i.e. on the files Confirm itself
  exported — not hand-published output.
- Assert `round25_item2_exported_policy_decodes_to_committed_policy`
  (ControllerCases.mqh:996): `clock-policy.bin` is read through
  `AZReadCommittedBinary` (`az03-clock-policy-v1` wrapper, so a
  flipped payload byte already refuses on the wrapper checksum),
  decoded with `AZOperatingCodeAZClockLeasePolicy` to end-of-
  payload, and required to be **byte-identical** to the
  re-encoded journal-tip policy (`AZOperatingEncodePolicy(tip2.policy)`),
  with fields `id == "policy-2"`, `confirmed`, `generation == 2`,
  `historical_digest == new_map_digest`,
  `config_id/version == configured.controls.configuration.id/version`,
  binding equal to the fixture binding, build/reference hashes
  equal to the bound build/reference, and limits
  `offset_seconds == 10800`, `max_lease_seconds == 600`,
  `renew_seconds == 300`, `max_observation_gap_msc == 3000`
  (these are equality checks on the committed policy's own limit
  fields, not guard changes — see §7).

### (d) Exported AUTHORITY contents decoded and validated

- Fixture: same post-Confirm point as (c).
- Assert `round25_item2_exported_authority_links_match_committed_tip`
  (ControllerCases.mqh:1008): `clock-policy-authority.bin` is read
  through `AZReadCommittedBinary`
  (`az03-clock-policy-authority-v1` wrapper), decoded with
  `AZProvisioningCodeAZClockPolicyAuthority` to end-of-payload,
  and required to name the tip exactly:
  `authorization_sequence == tip2_seq`,
  `authorization_owner_generation == tip2_gen`,
  `authorization_record_digest == tip2_digest`,
  `policy_digest == AZOperatingPolicyDigest(tip2.policy)`,
  binding equal to the fixture binding and to the tip policy
  binding — **plus** a full
  `AZVerifyCommittedPolicyAuthority(home, binding, config_id,
  config_version, new_map_digest)` pass, which additionally binds
  config and history links and refuses absent/torn/foreign/stale/
  revoked exports. A descriptor naming any other tip is stale or
  revoked and refuses there.

## Mutation checks (non-vacuity)

- Python mirrors (executed, §6): a temporary mutation of the new
  test file — flipping the (c) expected policy id from
  `"policy-1"` to `"policy-9"` — made
  `test_round25_item2_exported_policy_decodes_to_committed_policy`
  FAIL (1 failed), after which the file was restored
  byte-identically (SHA-256 before and after:
  `fbd8671301206f5805d9c6cc373bb6fcdb3f224f5bf8af68041189b06d76a691`)
  and all 4 new tests pass again. A separate tamper probe against
  the mirror functions caught every tamper: journal-identity
  comparison caught a flipped record digest, an incremented
  sequence, and a tampered trailer policy; policy-digest linkage
  caught `id="policy-2"`; authority verification refused
  incremented sequence, flipped record digest, and incremented
  owner generation.
- Native asserts (NOT runnable on Linux — stated, not fudged):
  their non-vacuity is structural and Windows-owed. The (a)
  check is byte equality of the whole journal file, not a length
  or sequence-only check; the (c) check is byte equality against
  an independently re-encoded tip policy plus field checks, and
  the wrapper checksum refuses a flipped payload byte before
  decoding; the (d) check reuses the committed-authority verifier
  whose torn/stale/revoked refusals are already proven by the
  existing provisioning/section-C tests. A native tamper run
  (flip one exported-policy byte / one descriptor sequence value
  and confirm the new assert fails) is listed as a recommended
  Windows-side check in §8, not claimed here.

## Files changed (line references are post-change)

1. `mt5/Tests/AZ03/ControllerCases.mqh` — new helper
   `AZControllerReadJournalBytes` (line 860, asserts nothing,
   writes nothing); 6 new straight-line asserts in
   `AZControllerClockRecoveryCases()` at lines 996, 1008, 1050,
   1053, 1073, 1076. The recovery function contains no loops, so
   each literal assert executes exactly once. No production file
   changed; no guard line changed (see §7).
2. `mt5/Tests/AZ03/suites.json` — controller registry only
   (see §5).
3. `tests/test_az03_native_sectionC.py` — 4 new Python mirror
   tests at lines 632, 666, 685, 717 (see §6); added
   `hashlib`/`json` imports for the independent digest
   recomputation. No production mirror (`src/az03_native/`) file
   changed: the mirror already had the needed
   `confirm_policy` / `export_authorized_policy_with_descriptor` /
   `verify_authorized_policy` / `OperatingJournal` semantics.
4. `tests/test_az03_native_controller_p4_diag.py` — count pins
   338 → 344 and 3720 → 3726 (lines 74, 76).
5. `tests/test_az03_native_activation.py` — count pin
   338 → 344 (line 341) and reconciliation comment updated
   (lines 332–339) to the new formula (see §5).

Not changed: `mt5/Tests/AZ03/ClockIntegrationCases.mqh` (Item 1
closed), any production `mt5/Include/` file, any operating-home
code, any latch/768/stored-head/48 h decision, the trust pin
(stays EMPTY — no fixture key created or pinned), and no earlier
report (this file is new; nothing was rewritten).

## Count reconciliation (derived, never forced)

Native recount method: comment-stripped literal `AZAssert(`
counts in the touched function, plus the fact that the recovery
function has no loops and the helper asserts nothing.

| Suite | Old | New | Delta |
| --- | ---: | ---: | ---: |
| controller | 338 | 344 | +6 straight-line recovery asserts (13 → 19 literals in `AZControllerClockRecoveryCases`) |
| all other suites | unchanged | unchanged | 0 |
| **Total** | **3720** | **3726** | **+6** |

Python-pin reconciliation: the activation-test formula was
237 direct executed + 96 subfunction + 4 Item 3 + 1 harness
= 338; it is now + 6 ROUND25 Item 2 straight-line asserts
= 344 (343 + 1 harness). `suites.json` controller
`case_count` 338 → 344; every other suite untouched; total
3720 → 3726. No registry value was lowered to fit an
observation, and no assertion was weakened or removed.

## Test results (Linux, system python3 3.12.3 + pytest 9.2.0)

- New Python mirror tests only:
  `pytest -q tests/test_az03_native_sectionC.py -k round25` →
  **4 passed, 28 deselected**.
- Targeted set (every Python file touched, plus the
  recovery/controller/clock mirror files):
  `sectionC`, `clock_adoption`, `clock_producer`,
  `clock_producer_extra`, `controller`, `controller_recovery_p2p4`,
  `round18_item2`, `round18_item3`, `round20_item1` →
  **159 passed, 1 skipped, 0 failed**. The 1 skip is
  `tests/test_az03_native_controller.py:386`, a guarded native
  fixture lane — environmental (native-only lane, not a pass),
  not a failure, and not one of the new tests.
- Pin/count files: `sectionC`, `clock_adoption`,
  `controller_p4_diag`, `activation` together → **104 passed**.
- Scoped Ruff: `python3 -m ruff check` on the three changed
  Python test files → **All checks passed!** (ruff 0.17.3).
- Native suites: **NOT RUN** on this machine (no MT5/MetaEditor).
  The 6 new asserts and the 344/3726 registry values are
  predictions until Windows re-runs them. No skipped native test
  is reported as PASS anywhere in this report.
- `data/processed/nas100.sqlite` was not mutated by any test run
  in this item: SHA-256 after all runs is
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`,
  identical to the given baseline, and no `-wal`/`-shm`
  sidecars exist. No restore was needed, and none is claimed.

## Guards, design questions, and other hard constraints — compliance

- Guard lines touched: **none**. No bound in
  `OperatingClock.mqh` (2000 ms agreement / 3000 ms staleness),
  `Controller.mqh` (recovery/Observe/flat guards), or any other
  production file was edited. The `3000` literal inside the new
  (c) assert is an equality check on the committed policy's own
  `max_observation_gap_msc` field, not a guard bound; likewise
  `10800/600/300` are field checks, not limits set by this item.
  No `Sleep(` was added (the one `Sleep(1000)` in
  ControllerCases.mqh is pre-existing, line 547, outside the
  recovery function); no assertion was weakened or removed.
- No policy was silently selected on the still-open design
  questions (latch Q1–Q3/L6–L7, 768/stored-head/48 h budget):
  they stay design-owned and are untouched here.
- No fixture key created or pinned; trust pin stays EMPTY.
  `gpt-6-astra` was not selected for anything.
- No push, no Live, no EA attach, no migration commit, no real
  Telegram send.

## Windows-owed rerun (exact)

1. Recompile EA, network service, and common harness (MetaEditor
   6230 or current) — 0 errors / 0 warnings required before any
   count claim.
2. Rerun the **controller** suite on this closure and confirm all
   6 new asserts pass by name:
   `round25_item2_exported_policy_decodes_to_committed_policy`,
   `round25_item2_exported_authority_links_match_committed_tip`,
   `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical`,
   `round25_item2_stale_refusal_leaves_authorization_record_digest_identical`,
   `round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical`,
   `round25_item2_pending_refusal_leaves_authorization_record_digest_identical`,
   with no other controller regression.
3. Reconcile the registry to observed counts: controller observed
   must equal **344** and the full-matrix total **3726**; any
   mismatch is a registry/count discrepancy to report, not a
   value to force.
4. Re-run the full Windows Python suite on this closure (the
   4 new mirror tests plus the updated pins are part of it).
5. Recommended (not required for the count claim): a native
   tamper run — flip one byte of the exported policy payload and
   one descriptor sequence value on a scratch home and confirm
   the (c)/(d) asserts fail — to close the native non-vacuity
   proof this Linux machine cannot execute.

## Left out / could not do on Linux

- Native execution of the 6 new asserts (needs Windows/MT5):
  owed per §8, not claimed.
- Native tamper proof (same reason): structural argument only,
  per §4.
- Nothing else in Item 2 was left out: all four gaps (a)–(d)
  have genuine native asserts plus Python mirrors in this item.
  The policy-2/operating-home design question remains open and
  design-owned, as stated above.
