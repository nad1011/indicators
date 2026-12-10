# ROUND18 Item 1 report — compile blockers only (implementer)

- Base: local tree `~/workspace/az03/5e67416/` only (commit
  `5e67416250fd8e42281a8410da4912f6b2930775`, branch
  `feature/az03-native-mql5`, repo `nad1011/indicators`). No older tree
  touched. No push, no Live, no production EA attach, no migration commit,
  no real Telegram send, no real trade/SLTP, no trust-key action, no guard
  loosened, no runner modified, no include stripped, no assertion disabled,
  no compile acceptance loosened.
- Scope: exactly the two compile blockers that rejected the guarded native
  integration invocation on Windows (MetaEditor 6230, 3 errors / 0
  warnings), plus the four whitespace-only findings from Windows
  `git diff --check` on received content. Nothing else changed.
- **Native compilation is still UNPROVEN on this machine.** This machine has
  no MT5/MetaEditor/PowerShell/Wine/runner/private state, so no native case
  is marked passed — all native cases remain NOT RUN. Windows must re-run
  the guarded invocation
  (`.tmp\round14-validation\run-native.ps1 -Suite clock_integration -Tag round17-integration01`)
  on this source to confirm the 3 errors are gone.

## Fix (a) — `mt5/Tests/AZ03/ClockProducerCases.mqh:586`, error 199

Actual signature, verified in-tree at
`mt5/Include/AZ03/OperatingClock.mqh:2147`:

```mql5
bool Configure(CAZFileProofStore &store,const string home,const AZBinding &binding,AZError &error)
```

Four parameters: store, home, binding, error. The failing call passed
three (store, home, error) — the binding was missing.

Before (line 586):

```mql5
   bool pb_w_bad=pb_writer.Configure(pb_wstore,pb_rel_bad,error);
```

After (line 586):

```mql5
   bool pb_w_bad=pb_writer.Configure(pb_wstore,pb_rel_bad,binding,error);
```

The binding value is NOT invented: it is the same `binding` already in
scope in this function — declared at line 156
(`AZBinding binding; AZCPBinding(binding);` inside
`AZClockProducerCases()`, which starts at line 154) and already used by
the two neighbouring writer-Configure calls on lines 585 and 592:

```mql5
   bool pb_w_good=pb_wstore.Configure(pb_re_home,error) && pb_writer.Configure(pb_wstore,pb_re_home,binding,error);
   bool pb_w2_writer=pb_w2_store && pb_writer2.Configure(pb_wstore2,pb_rel_bad,binding,error);
```

Test intent preserved, not weakened: the home argument is unchanged
(`pb_rel_bad`, the 173-character relative home that the 258-unit path
bound refuses), the writer was previously configured good on
`pb_re_home`, and the assertion on line 589 is untouched:

```mql5
   AZAssert(pb_w_good && !pb_w_bad && !pb_w_begin,"path_bound_writer_failed_reconfigure_invalidates");
```

So the test still exercises a failing reconfiguration (overlimit home)
and still asserts the failure (`!pb_w_bad`) plus the resulting writer
invalidation (`!pb_w_begin`). The only change is arity: the call now
matches the 4-parameter signature, so the refusal comes from the path
bound as designed instead of from a compile-time arity error.

## Fix (b) — `mt5/Tests/AZ03/ClockIntegrationCases.mqh:909`, errors 256 + 200

Before (line 909):

```mql5
   bool scvals=scpair && scproducer.Coverage(sccov,error) && scproducer.Head(schead) && scproducer.Lease(scleases);
```

After (line 909):

```mql5
   bool scvals=scpair && scproducer.Coverage(sccov,error) && scproducer.Head(schead) && scproducer.Lease(sclease);
```

One character-class change only: `scleases` → `sclease`, the identifier
declared on the immediately preceding line 908:

```mql5
   AZClockCoverage sccov; AZClockProofHead schead; AZClockLease sclease;
```

Every other use in the surrounding block is `sclease` (lines 911, 915,
916, 918, 940, 941, 944, 950, 954), confirming `sclease` is the intended
variable and `scleases` was a typo with no other declaration anywhere
(grep for `scleases` across `mt5/` now returns zero hits; before the fix
its single hit was line 909 itself).

### Error 200 is a secondary diagnostic, not a third bug — line-level reasoning

1. Error 256 (`undeclared identifier 'scleases'`) is the primary fault:
   no variable named `scleases` exists in this scope.
2. The callee signature, verified in-tree at
   `mt5/Include/AZ03/Services/ClockProducer.mqh:176`, is:

   ```mql5
   bool Lease(AZClockLease &lease) { if(!m_has_lease) return false; lease=m_lease; return true; }
   ```

   The parameter is `AZClockLease &` — a reference parameter, which can
   only bind to an existing variable (an lvalue) of that type.
3. Because `scleases` does not resolve to any variable, there is nothing
   for the reference parameter to bind to, so the compiler additionally
   reports error 200 (`parameter passed as reference, variable
   expected`) on the same line, for the same argument.
4. No third defect is indicated: the other arguments on line 909
   (`sccov`, `schead`) are declared on line 908 and of the exact types
   `Coverage`/`Head` expect; the corrected argument `sclease` is a
   declared `AZClockLease` variable, i.e. exactly the type the reference
   parameter requires. Correcting the name therefore removes both
   diagnostics together. This is stated as a derivation from the code,
   not as a compilation result, because compilation cannot run here.

## Whole-tree grep verification

- `scleases` in `mt5/`: zero occurrences after the fix (one before,
  line 909 only).
- `Lease(*leases)` pattern in `mt5/`: zero occurrences.
- `CAZClockProofWriter.Configure` arity audit (balanced-paren parser, not
  a naive comma count, so `AZAssert(...)` wrappers do not inflate the
  count): all 21 writer-Configure calls in the two touched files now
  take exactly 4 arguments — zero non-4-argument calls, including the
  fixed line 586.
- Whole-tree proof-writer-name `.Configure` audit (26 calls): the only
  non-4-argument hits are different classes with their own signatures,
  not `CAZClockProofWriter`, and are out of scope / not touched:
  `CAZBrokerSessionsWriter m_writer` (9 args,
  `mt5/Include/AZ03/BrokerSessionsDriver.mqh:249`) and `CAZObserveWriter`
  (5/6 args, `mt5/Tests/AZ03/ObserveCases.mqh:36,59`). No other
  `CAZClockProofWriter.Configure` call in the tree has the wrong arity.
- No similar misspelled lease identifier was found; the other
  `Lease(...)` call sites in the file use their own correctly declared
  variables (`lease`, `slease`, `klease`).

## Re-read confirmation of both fixed regions

- Producer region (lines 578–593, re-read in full after the fix): the
  store-level failed-reconfigure assert, the writer-level comment
  ("Failed writer reconfigure invalidates the writer as well, and a
  writer Configure itself refuses a relative overlimit home"), the good
  configure, the fixed bad configure, the `Begin`, and the
  `path_bound_writer_failed_reconfigure_invalidates` assert are all
  intact and mutually consistent. The following
  `path_bound_writer_relative_overlimit_refused` block (line 592, already
  4-argument) is unchanged.
- Integration region (lines 905–920, re-read in full after the fix): the
  producer configure, the two `PairStep` calls, the declarations, the
  fixed `Lease(sclease)` call, and the frame construction consuming
  `sclease.observed_server` / `sclease.pair_uptime_msc` / `sclease` are
  all intact; `scvals` still gates the candidate publish, and the
  `sectionC_candidate_validate_pass` assert is unchanged.

## suites.json — unchanged (no new asserts)

This item adds no new assertion, so `mt5/Tests/AZ03/suites.json` is
NOT modified and no literal+1 harness update applies. Verified counts
after the fix: `clock_producer` 85, `clock_integration` 71,
`expected_failures` 0 for both, registry total 3650 — identical to the
baseline values read before editing. The 3650 total remains a prediction
until Windows observes it.

## Whitespace-only fixes (content change forbidden here — whitespace only)

| File | Finding | Fix |
| --- | --- | --- |
| `docs/handoffs/2026-10-28-az03-native/continuation/round16-sectionC-review.md` | lines 281 and 588 trailing space | trailing space stripped on exactly those two lines |
| `docs/handoffs/2026-10-28-az03-native/continuation/round16-taskP1P3-path-review.md` | line 453 trailing space | trailing space stripped on exactly that line |
| `tests/test_az03_native_sectionC.py` | blank line(s) at EOF (file ended `...\n\n\n`, 589 lines) | trailing blank lines removed; file now ends with a single `\n` after the last code line (`fresh.restore_from_coverage(verified, writer.head)`) |

Verification after the fixes (scan of exactly those files):

- `grep -n ' $'` on each of the three files: no trailing-space lines
  remain in any of them (the stripped lines now end `,`, `;`, and `:`
  respectively, with no trailing whitespace).
- `tests/test_az03_native_sectionC.py` tail bytes end with a single
  `\n`; no blank line at EOF remains.
- No other line in any of the three files was touched; the Python change
  is EOF whitespace only, so no test logic changed.

## Python / Ruff results (touched Python file only)

- Focused test run: `python3 -m pytest tests/test_az03_native_sectionC.py -q`
  → **28 passed in 0.37 s, 0 failed.**
- Scoped Ruff: `python3 -m ruff check tests/test_az03_native_sectionC.py`
  → **All checks passed!** (bare `ruff` is not on PATH on this machine;
  the module invocation was used instead.)
- No failure occurred, so no pre-existing/environmental classification
  was needed and no scope expansion was performed.

## Files changed (complete list — 5 files)

1. `mt5/Tests/AZ03/ClockProducerCases.mqh` — line 586 only:
   `Configure(pb_wstore,pb_rel_bad,error)` →
   `Configure(pb_wstore,pb_rel_bad,binding,error)`.
2. `mt5/Tests/AZ03/ClockIntegrationCases.mqh` — line 909 only:
   `Lease(scleases)` → `Lease(sclease)`.
3. `docs/handoffs/2026-10-28-az03-native/continuation/round16-sectionC-review.md`
   — trailing spaces removed on lines 281 and 588 only.
4. `docs/handoffs/2026-10-28-az03-native/continuation/round16-taskP1P3-path-review.md`
   — trailing space removed on line 453 only.
5. `tests/test_az03_native_sectionC.py` — trailing blank line(s) at EOF
   removed only.

No runner, registry, suite count, guard, limit, or production file was
modified.

## Explicit statements for the return

- Native compilation is **still unproven on this machine** (no
  MT5/MetaEditor/PowerShell/Wine/runner/private state). The two fixes
  address the exact diagnostics Windows reported (error 199 arity,
  errors 256 + 200 on one line) by the signatures and declarations
  verified in-tree, but only a Windows MetaEditor run can confirm the
  guarded integration invocation now compiles.
- All native cases remain **NOT RUN**; no native case is claimed passed.
- Next step for Windows: re-run the guarded invocation
  (`.tmp\round14-validation\run-native.ps1 -Suite clock_integration -Tag round17-integration01`)
  on this source and report the compiler result before any runtime
  assertion count is claimed.
