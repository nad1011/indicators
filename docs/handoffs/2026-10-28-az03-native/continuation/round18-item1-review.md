# ROUND18 Item 1 — INDEPENDENT REVIEW (compile blockers)

## Verdict: PASS WITH LIMITATIONS

All three claimed fixes are code-level correct on re-check from source.
No finding blocks Item 2 on compile-fix correctness. This is **not** a
compilation proof and **not** a native pass:

- Native compilation is **UNPROVEN** on this machine (no MT5/MetaEditor/
  PowerShell/Wine/runner/private state). All native cases remain **NOT RUN**;
  no native case is marked passed here.
- A PASS here means only "code-level correct, Windows guarded invocation
  still owed": Windows must re-run
  (`.tmp\round14-validation\run-native.ps1 -Suite clock_integration -Tag round17-integration01`)
  on this source and report the compiler result before any runtime count
  is claimed.
- Scope limitation L2 below (no baseline diff available in this tree)
  is the reason this is PASS WITH LIMITATIONS rather than clean PASS.

Reviewer role: independent reviewer only. This review did not implement
the item and did not spawn subagents. Local tree only:
`~/workspace/az03/5e67416/` (base
`5e67416250fd8e42281a8410da4912f6b2930775`). No older tree touched.
No push, no Live, no production EA attach, no migration commit, no real
Telegram send, no real trade/SLTP, no trust-key action, no guard loosened,
no Astra model selected.

## Claim (a) — ClockProducerCases.mqh:586, error 199 — VERIFIED

- Signature verified in-tree at
  `mt5/Include/AZ03/OperatingClock.mqh:2147`:
  `bool Configure(CAZFileProofStore &store,const string home,const AZBinding &binding,AZError &error)`
  — exactly 4 parameters (store, home, binding, error), as claimed.
- Fixed line verified at `mt5/Tests/AZ03/ClockProducerCases.mqh:586`:
  `bool pb_w_bad=pb_writer.Configure(pb_wstore,pb_rel_bad,binding,error);`
  — now 4 arguments, matching the signature.
- Binding is in scope and not invented: declared at line 156
  (`AZError error; AZBinding binding; AZCPBinding(binding);` inside
  `AZClockProducerCases()`) and already used by the neighbouring
  writer-Configure calls on lines 585 and 592, both also 4-argument with
  `binding`. No new binding semantic is introduced.
- Test intent intact: the home argument is unchanged (`pb_rel_bad`, the
  173-character relative home — line 566 pads to 173 via
  `AZPathPadRelative`), and the line-589 assertion is present verbatim:
  `AZAssert(pb_w_good && !pb_w_bad && !pb_w_begin,"path_bound_writer_failed_reconfigure_invalidates");`
  The test still exercises a failing reconfiguration on an overlimit home
  and still asserts failure plus writer invalidation; only arity changed,
  so the refusal path is now the path bound as designed rather than a
  compile-time arity error.

## Claim (b) — ClockIntegrationCases.mqh:909, errors 256 + 200 — VERIFIED

- Fixed line verified at `mt5/Tests/AZ03/ClockIntegrationCases.mqh:909`:
  `bool scvals=scpair && scproducer.Coverage(sccov,error) && scproducer.Head(schead) && scproducer.Lease(sclease);`
- Declaration verified on the immediately preceding line 908:
  `AZClockCoverage sccov; AZClockProofHead schead; AZClockLease sclease;`
  Surrounding uses are `sclease` (lines 911, 915, 916, 918, 940, 941, 944,
  950, 954 — spot-checked in the re-read regions), confirming `scleases`
  was a typo.
- Error-200 secondary-diagnostic reasoning HOLDS on the code: the callee
  signature verified in-tree at
  `mt5/Include/AZ03/Services/ClockProducer.mqh:176` is
  `bool Lease(AZClockLease &lease) { ... }` — a reference parameter, which
  can only bind to an existing variable (lvalue) of that type. Since
  `scleases` resolves to no variable (see grep below), the compiler
  reporting error 200 alongside error 256 on the same line is the
  expected secondary diagnostic, not evidence of a third defect. The
  corrected argument `sclease` is a declared `AZClockLease` variable,
  exactly the type the reference parameter requires, so one name fix
  removes both diagnostics together. This is a derivation from the code,
  not a compilation result — compilation itself remains unproven here.
- Other `Lease(...)` call sites in the file use their own correctly
  declared variables (`lease` line 243, `slease` line 464, `klease`
  line 506); no similar misspelling was found.

## Claim (c) — Whitespace-only fixes — VERIFIED AS FAR AS CURRENT STATE CAN SHOW (see L2)

- `grep -c ' $'` on each of the three files returns 0 trailing-space
  lines in all three.
- Claimed stripped lines now end exactly as reported: line 281 of
  `round16-sectionC-review.md` ends `,`; line 588 ends `;`; line 453 of
  `round16-taskP1P3-path-review.md` ends `:` — all with no trailing
  whitespace.
- `tests/test_az03_native_sectionC.py` tail bytes end with a single
  `\n` after `fresh.restore_from_coverage(verified, writer.head)`; no
  blank line at EOF remains. File is 587 lines, consistent with the
  report's 589-before minus trailing blank lines.
- Caveat (L2): without a baseline diff in this tree, "no other line
  touched" cannot be byte-proven here; it is supported by current-state
  inspection (no residual trailing whitespace, correct endings, EOF
  shape) plus the implementer's file list, not by an independent diff.

## Claim (d) — Scope, suites.json, greps — VERIFIED (with L2 caveat)

- `scleases` across `mt5/`: **0 occurrences** (independent grep).
- Wrong-arity writer-Configure: independent balanced-paren audit of
  `.Configure(` calls in the two touched files finds all
  `CAZClockProofWriter` calls at exactly 4 arguments — 15 in
  `ClockProducerCases.mqh` (including fixed line 586) and 6 in
  `ClockIntegrationCases.mqh`, totalling 21 as claimed; zero non-4-argument
  writer calls. Spot-checked beyond the two files, the other
  proof-writer Configure calls are also 4-argument:
  `ControllerCases.mqh:797` (`rec_writer`) and `Services/Loop.mqh:837`
  (`m_proof_writer`). The remaining non-4-argument `.Configure` hits in
  the two files are different classes with their own signatures
  (file stores at 2 args, producer Configure at 10 args), not
  `CAZClockProofWriter`, and are out of scope.
- `suites.json` unchanged in counts: `clock_producer` case_count 85,
  `clock_integration` case_count 71, both `expected_failures` 0, and the
  summed registry total is **3650** — matching the claimed values. No new
  assertion was added, so no registry change was required. The 3650 total
  remains a prediction until Windows observes it.
- Files the implementer claims changed (5): the two `.mqh` fixes above,
  the two review-doc whitespace fixes, and the Python EOF fix. Current
  state is consistent with that list, and `suites.json` carries an older
  timestamp than the item edits, consistent with it being untouched.
  However, per L2, the absence of any runner/harness/guard/production
  modification cannot be byte-proven from this tree alone.

## Independent re-runs (this review, not the implementer's numbers)

- `python3 -m pytest tests/test_az03_native_sectionC.py -q`
  → **28 passed in 0.16 s, 0 failed.** Confirms the implementer's
  "28 passed" count (elapsed time differs, as expected; count matches).
- `python3 -m ruff check tests/test_az03_native_sectionC.py`
  → **All checks passed!**
- No native case was run or marked passed; native compilation was not
  attempted (no MT5/MetaEditor on this machine).

## Findings

No Critical, Important, or Minor correctness findings against the
compile fixes themselves. All graded items below are limitations, not
defects in the fixes.

## Limitations (with owners)

- **L1 — Native compilation unproven (owner: Windows operator).**
  MetaEditor build 6230 must re-run the guarded integration invocation
  on this source and report the compiler result. Until then, errors 199,
  256, and 200 are addressed by signature/declaration evidence only.
  This limitation alone blocks any claim that the integration invocation
  "compiles"; it does not block Item 2, which is gated on compile-fix
  correctness, but Item 2's own return must still not claim a native
  compile pass without that Windows result.
- **L2 — No baseline diff available in this tree (owner: parent/coordinator
  at push time).** This tree carries no `.git` metadata and no pristine
  baseline copy, so the "exactly 5 files changed" scope claim and the
  "whitespace-only, no other line touched" claim could not be verified
  by byte-diff against base `5e67416`; they were verified by
  current-state inspection (line contents, greps, counts, endings, EOF
  shape, timestamps) as documented above. The push-time diff against
  remote head `5e67416` must confirm the file set before push.
- **L3 — 3650 remains a prediction (owner: Windows operator).**
  Registry arithmetic checks out (85 + 71 within a 3650 sum), but no
  observed native count exists on this closure.

## Conclusion

Item 1's two compile fixes and four whitespace fixes are correct at code
level on independent re-check. **Verdict: PASS WITH LIMITATIONS (L1–L3
above).** No compile-fix correctness finding blocks Item 2. Windows
guarded-invocation re-run (L1) and push-time diff confirmation (L2)
remain owed before any compile or scope claim is stated unconditionally.
