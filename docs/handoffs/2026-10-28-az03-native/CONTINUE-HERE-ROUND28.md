# CONTINUE-HERE-ROUND28 — ROUND27 Task D whole-return review (Windows-lane-first)

Date: 2026-11-02 (Asia/Bangkok). Tested source: local tree
`~/workspace/az03/3f5c321b/` (base remote head `3f5c321b`, parent
`cb11d424`, branch `feature/az03-native-mql5`, repo
`nad1011/indicators`).

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Live/real
Telegram remain disabled.** ROUND27 is closed at code level only
on Linux. No push was made and none is pre-authorized for
ROUND27. Start here; the Windows lane runs first, in the order
below. Nothing in this handoff is native proof, release
certification, or a Live readiness claim: no native suite ran on
this closure on Linux (this machine has no MT5/MetaEditor/
PowerShell/Wine), and every registry total below is a code
recount prediction until Windows re-runs it.

## What ROUND27 did (verified by Task D, not re-done here)

- **Item 1 — FIXED (code-plausible; Windows proof owed).**
  The ROUND26 compile blocker is fixed with a 1-line
  insertion-only change at `mt5/Tests/AZ03/ControllerCases.mqh:1052`:
  `r25_gen_after` inserted between `r25_seq_after` and
  `r25_dig_after` in the `AZReadCommittedOperatingCheckpoint`
  call. Task D re-verified: full `mt5/` sweep = 1 declaration +
  8 real calls + 1 prose comment mention, exactly 1 short
  before, 0 short after; the six ROUND25 Item 2 assertions are
  byte-identical, exactly once each; `suites.json` is
  byte-identical (controller 344 / total 3726); production and
  guards untouched. Review verdict: **ACCEPT WITH LIMITATIONS**
  (the one limitation — the Item 1 report §5 wording "no other
  file was changed" omitting 4 regenerated `__pycache__/*.pyc`
  files plus the 2 Step-0 docs — is closed by a dated Task D
  addendum appended to the Item 1 report; §§1–6 untouched). No
  fix worker is needed for Item 1.
- **Item 2 — DIAGNOSTIC-CARRY (scratch package, Windows may run
  as-is).** The ROUND25 Item 3 §7 temporary diagnostic package
  is exactly 2 new files (see §5 below), 13 hunks, every
  insertion marked `// SCRATCH-R27DIAG`, zero release files
  modified, no `SCRATCH` string under `mt5/`, §7 coverage
  complete at phase level. Review verdict: **ACCEPT WITH
  LIMITATIONS** — limitations L1–L4 in §5 below travel with the
  package and must appear in the Windows return. **The 30,000 ms
  fixture-only bound is NOT ratified, no production bound is
  set, and the package's results do NOT constitute a latency
  acceptance.**
- **Task D recount: NO change — controller 344, total 3726**
  (literals 1721 + harness 22 + loop-derived 1983). Warning for
  quoters: summing `case_count + expected_failures` gives 3727;
  the extra 1 is `smoke-red`'s expected failure, not a case.
- **Task D Python (Linux, venv): targeted 83 passed / 1 skipped
  / 0 failed; full 2871 passed / 104 failed / 36 skipped /
  22 errors, 0 genuine failures** (76 + 22 manifest-related,
  11 PowerShell, 15 missing research modules, 1 MetaTrader5,
  1 windll — all environmental; see the Task D review §5).
  Linux/Python success is NOT native compile proof.
- **No Python file changed in ROUND27** (Item 1, Item 2, and
  Task D combined), so there is no changed-Python Ruff scope;
  Ruff 0.17.3 over the four targeted files passes.
- **Sqlite fixture restored:** the full Python runs mutated
  `data/processed/nas100.sqlite` timestamps (see the Task D
  review §9); it was restored byte-identical from the ROUND25
  tree copy (SHA-256
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`),
  no `-wal`/`-shm` sidecars remain.

## Resume Windows in this order

### 1. Recompile EA, service, and common harness FIRST — 0/0, stop at any further compilation defect

Compile `Experts\AZ03.mq5`, `Services\AZ03Network.mq5`, and the
common harness in MetaEditor (6230 or as available). Require
**0 errors / 0 warnings on all three.** If any compilation
defect appears — including any defect other than the fixed
1052 call — **stop there and return its diagnostic; do not
proceed to suites.** No old binary, ROUND24/ROUND26 native
result, or previous closure's proof may be reused. The fixed
call to confirm in the compiled source is:

```cpp
bool r25_tip_read2=AZReadCommittedOperatingCheckpoint(controller.Directory(),r25_tip_after,r25_seq_after,r25_gen_after,r25_dig_after,error);
```

### 2. Run `clock_integration` — 97 cases, real Confirm, both exports, both timing lines

Run `clock_integration` with the unchanged guarded runner.
Require **97 observed cases**; require real Confirm `ok=true`,
both policy/authority exports, and the two `AZ03 item6 timing`
lines. **Read the actual lease observation and delta bounds
from the printed values — never assume the anchor is
1767661199.** The ROUND25 pair anchor at lease UTC 1767661199
holds only when D ≲ 1995 ms; judge the run from the printed
`lease_obs_utc` / `diff_lo` / `diff_hi`, not from the anchor.
No hand-published replacement, sleep, or widened
freshness/quote bound.

### 3. Run controller — 344 cases, the six Item 2 assertions by name

Run controller. Require **344 observed cases**, no regression
in both management orders / recovery neighbours, and all six
new assertions passing **by name**:

- `round25_item2_exported_policy_decodes_to_committed_policy`
- `round25_item2_exported_authority_links_match_committed_tip`
- `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical`
- `round25_item2_stale_refusal_leaves_authorization_record_digest_identical`
- `round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical`
- `round25_item2_pending_refusal_leaves_authorization_record_digest_identical`

The fourth assertion is the one directly downstream of the
fixed 1052 call: it can only pass if `r25_gen_after` was
actually populated by the after-read. Preserve failures and
return their diagnostics.

### 4. On the resulting source closure: full serial native matrix, current-source proof revalidation, full Windows Python

On the resulting source closure (not on `cb11d424`, not on any
earlier closure), run the full serial native matrix, compare
summaries with registry **3726**, revalidate current-source
proofs, and run full Windows Python. The Linux Python result
above (2871 / 104 / 36 / 22, environmental) does not transfer
to this closure and is not a substitute for the Windows run.

### 5. The §7 scratch diagnostic run — on its OWN separate closure (after steps 1–4, or in parallel only if it cannot contaminate the release closure)

Build a scratch diagnostic closure by copying the ENTIRE
release closure to a sibling directory OUTSIDE the release tree
and outside any repository checkout that could be pushed, and
apply
`continuation/round27-item2-diagnostic-patch.md` there only,
following `continuation/round27-item2-diagnostic-package.md`
§5 exactly. **Never apply the patch to the release tree, never
copy a scratch file back, never commit or push the scratch
closure, and discard the whole scratch directory after the
run** (then re-verify the release tree: only the two package
documents present, no `.mqh` containing `SCRATCH-R27DIAG`,
`suites.json` still controller 344 / total 3726).

Limitations L1–L4 (carried verbatim from the Item 2 review;
they are part of this handoff, not footnotes):

- **L1 — stale line citations.** Journal encode 240–242 →
  actually 236–238, flush 253 → 252, success 255–257 → 255 only;
  ExecutionCases DurableIntent 22–31 → 17–30;
  ManagementCases:48 "invalid typed manual request" → "invalid
  typed manual send"; R-1 signature anchor truncated.
  **Applier instruction: match anchors by VERBATIM TEXT, not by
  cited line number alone.**
- **L2 — discrimination residuals G1–G7.** Commit residual,
  ReconcileOne entry-check residual, CaptureFeed residual, Step
  residual, EnterBatch digest count partial, other residuals,
  manual_phase not-ready code reads "none". **Windows return
  must include phase/commit residuals and an explicit "data
  does not discriminate, gap named" statement if named splits
  do not account for a phase total.**
- **L3 — wording.** save_commit_ms description, fixture_scan
  persisted= field, manual_phase not-ready code.
- **L4 — C-3 template expansion.** Applier must expand suffixes
  exactly and verify 0/0 before running.

Scratch run requirements (package §5.3): compile 0/0 in the
scratch closure first (a scratch compile failure is a package
defect to report back, not a release defect); run the affected
controller suite only under the 600 s runner window, no timeout
change, no new runner flags; record the exact runner
invocation; harvest every `r27diag ` line plus the existing
`p4 phase tick` / `p4 phase` health/state lines and the suite
wrapper time; return per-phase tables, per-commit splits,
Prepare count + splits, Step/entry/Refresh lines, fixture-scan
lines, journal bytes at tick-2 entry/exit sequences, and the
wrapper time — with any unmeasured row listed explicitly as
**MISSING** with its reason. Return a ranked statement of
which phase/sub-operation dominates tick 2 and which dominates
the baseline — or an explicit statement that the data does not
discriminate, with the gap named. **Do NOT declare the 30,000 ms
proposal accepted, do NOT set any production bound, and do NOT
present scratch timings as production timings** (Tester
environment only, fixture shape only).

### 6. Never reuse this closure's native proof for changed source

Any source change after a Windows run invalidates that run's
proof for the new closure. A new closure needs its own
recompile, matrix, proof, and Python — this is a standing rule,
not a ROUND28 novelty.

## Design-owner decision still open (not settled by ROUND27)

The Item 3 §6 question from ROUND25 remains **UNDETERMINED**:
after the §7 scratch measurements return, the design owner must
choose explicitly — **(A) ratify with a bound, (B) instrument
further, or an alternative** — and record that decision, its
evidence, and its scope in the follow-up return. A fixture-only
result must not be presented as a production bound, and a later
disposition must not be silently declared accepted or silently
widened. The §7 package's §7 open questions (dominating-phase
disposition, spread-even disposition vs the §6 criterion,
baseline-Drive disposition, snapshot-window fragility) also
remain with the design owner.

## Carried OPEN items (do not settle by code change alone)

- Operating-home policy-2 transition/lineage — design owner.
- Legacy acquisition policy — design owner.
- Latch Q1–Q3 / L6–L7 — design owner.
- 768 / stored-head / 48 h budget, with actual binding margin —
  design owner.
- Native execution of everything on this closure — Windows lane
  (steps 1–4 above).
- Full matrix / proof / Python on the final closure — Windows
  lane (step 4 above).

## Standing gates (each needs its own separate go-ahead)

Real installer/monitor, operator Import/Commit, final-build
Observe for at least two full server trading days plus rollover
and an accepted setup, C1–C8, final freeze, final review,
certificate, and the user's Live decision remain pending. This
return performs or newly authorizes none of them. Real Telegram
still requires its own permission.

## Inventory note for any future push (no push is authorized by this handoff)

If ROUND27 is ever pushed, the push manifest must include
**class (a) only** — `mt5/Tests/AZ03/ControllerCases.mqh`
(line 1052) plus the report docs (Item 1 report with Task D
addendum, Task D review, return-status JSON, final-tree-hash
note, this handoff) — and must **EXCLUDE class (b)**, the two
§7 scratch package documents
(`continuation/round27-item2-diagnostic-package.md`,
`continuation/round27-item2-diagnostic-patch.md`), which are
not release content. Class (c) Step-0 docs
(`CONTINUE-HERE-ROUND27.md`, `round26-windows-results.json`)
are already on remote at `3f5c321b` and are not ROUND27 changes.
Cache noise (4 regenerated `__pycache__/*.pyc` files,
`.pytest_cache` nodeids) is excluded from the inventory and the
hash. Full inventory: `continuation/round27-taskd-review.md`
§8; authoritative final tree hash:
`continuation/round27-final-tree-hash.md`.

No trust change, migration commit, evaluation-account trading /
SLTP request, real Telegram send, or new financial research
occurred. Do not publish private demo bindings, RunBinding
headers, credentials, or raw private journals. Risk remains
**1000 USD price loss per trade (1% of original 100000 USD)**,
costs separate, TP 2.25R, structural SL, liquidity/rejection
BE, regional locks, multiple positions, and account guards
unchanged.
