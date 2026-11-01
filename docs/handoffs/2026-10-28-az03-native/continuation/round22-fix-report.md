# ROUND22 fix report — two common-harness compilation defects (test-only)

Base: remote head `7d9d882407c8a4402b67bdc760848d5d9e3a8513` on
`feature/az03-native-mql5`, verified via `list_commits` before editing
(parent `dbce25631`). New tree `~/workspace/az03/7d9d882/` copied from
`~/workspace/az03/5d8ec832/` (the F-TD1 tree); no older tree touched.
Overlaid Windows documents, each fetched from remote at `7d9d882` and
blob-verified against the remote SHA:

- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND22.md` —
  `ef11b1dd7c587a7b013c10fba909a59f630dc7a0` (matches the handoff's
  expected blob).
- `docs/handoffs/2026-10-28-az03-native/continuation/round21-windows-review.md` —
  `0fb95c906b38615ab1f58edb1cf45532f8ce1be7`.
- `docs/handoffs/2026-10-28-az03-native/continuation/round21-windows-results.json` —
  `5391c2534e84a48f3db9a303a3ca8ac379e40441`.

Windows result being fixed (from the ROUND22 handoff): EA and service
compile 0/0 on MetaEditor 6230, full Windows Python 3010 passed / 22
skipped / 0 failed, F-TD1 focused rerun 50 passed — but the common native
harness has 2 compile errors, so native has NOT RUN and the closure is
not handover-ready. Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`;
Live disabled; operating-home recovery stays incomplete.

## Defect 1 — missing `AZError&` argument (compiler error 199)

File: `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`, line 536, inside
`void AZOperatingLoopCases()` (starts line 386).

Declaration (`mt5/Include/AZ03/OperatingClock.mqh:472`):

```mql5
bool Challenge(AZClockChallenge &challenge,AZError &error)
```

Before:

```mql5
AZClockChallenge r20_rt_ch; r20_rt.Init(r20_binding,1,error); r20_rt.Challenge(r20_rt_ch);
```

After:

```mql5
AZClockChallenge r20_rt_ch; r20_rt.Init(r20_binding,1,error); r20_rt.Challenge(r20_rt_ch,error);
```

Why this is correct and semantics-preserving: the in-scope `error` is the
function's `AZError` parameter, already passed to the immediately preceding
`r20_rt.Init(...)` call on the same line and used throughout the fixture.
Every other `Challenge` call site in the tree passes `error` as the second
argument, including four call sites in `ClockIntegrationCases.mqh`
(624, 818, 848, 1120) that likewise ignore the return value, and the two
production call sites in `Controller.mqh` (427, 835). On the success path
`Challenge` fills the challenge fields and leaves `error` untouched; on
the failure path (`operating_runtime_uninitialized`) it fails via `AZFail`
— but `Init` has just succeeded on the same line, so the fixture's
challenge/error behavior is unchanged. No `AZAssert` added, removed, or
altered.

## Defect 2 — redeclared `inputs2` (compiler error 125)

File: `mt5/Tests/AZ03/ClockIntegrationCases.mqh`, inside the single
function `string AZClockIntegrationCases()` (starts line 232; no other
function definition between lines 232 and 1508).

Existing declarations in that function: `inputs` (line 247, used at
257–258, 335) and `inputs2` (line 365, used at 367, 434, 493 — the
restart fixture/binding). The new ROUND20 block redeclared the same name
at line 1464, with its uses at line 1480.

Before (line 1464):

```mql5
CAZServiceInputs inputs2;
```

After (line 1464):

```mql5
CAZServiceInputs inputs3;
```

Before (line 1480):

```mql5
bool r20_init_ok=r20_dec2_ok && inputs2.Configure(home2,b2,error) && controller2.Init(AZCITimerRoot(),b2,az_controller_build,az_controller_reference,error,GetPointer(broker2),GetPointer(rates2),GetPointer(inputs2),false);
```

After (line 1480): both uses renamed to `inputs3` (`inputs3.Configure(...)`
and `GetPointer(inputs3)`); nothing else on the line changed.

Why the rename is safe: `inputs3` collides with nothing in the function
(grep over the whole file shows only `inputs`, `inputs2`, `inputs3` as
`CAZServiceInputs` names, and `inputs3` occurs only at 1464 and 1480);
the sequential number follows the file's existing `inputs` → `inputs2`
progression. Line 365's `inputs2` and its uses at 367, 434, 493 are
byte-identical to before — the old object still belongs to the earlier
fixture/binding and is not reused by the new block. No `AZAssert` added,
removed, or altered.

## Same-pattern sweep (grep-level inspection only)

(a) `.Challenge(` calls: every call in `mt5/Tests` and in harness-shared
`mt5/Include` was listed and checked against the single declaration at
`OperatingClock.mqh:472` (2 parameters). After the fix, all 8 call sites
take exactly 2 arguments (`challenge,error`): `ClockIntegrationCases.mqh`
624, 818, 848, 1120; `ClockMaintenanceCases.mqh` 179;
`ServiceRuntimeCases.mqh` 536 (fixed); `Controller.mqh` 427, 835
(production, already correct). No other single-argument call exists.
Found-but-unfixed: none.

(b) Redeclarations in the two touched functions: a script extracted
statement-start declarations (`Type name` form, strings stripped, `//`
comments stripped) from `AZOperatingLoopCases()` (lines 386–639) and
`AZClockIntegrationCases()` (lines 232–1508) and flagged any identifier
declared twice. Result: none in either function. A supplementary grep for
declarations hidden behind control statements (`if`/`for`/`while` heads)
found only loop-scoped variables (`for(int i...)`, `for(int ri...)`,
`for(int ti...)`, `for(int qi...)`, `for(int pi...)`, `for(int second...)`
— each scoped to its own loop, so re-use across loops is legal MQL5, not
error 125) and one block-scoped single declaration (`uchar torn_byte[]`
at line 1154, occurring once). No further redeclaration found.

(c) Assert counts (raw `AZAssert(` count, identical with comments
stripped) before and after, both files: `ServiceRuntimeCases.mqh` 175 →
175; `ClockIntegrationCases.mqh` 96 → 96. (96 + 1 harness = 97, matching
the `clock_integration` registry entry; 175 matches the s3 runtime pin.)

LIMITS, STATED EXPLICITLY: this machine has no MetaEditor/MT5, so this
sweep is grep-level inspection only and CANNOT prove the harness
compiles. Windows recompilation at 0 errors / 0 warnings remains the
gate, and further defects may emerge after these two are fixed — the
ROUND22 handoff itself warns of this. No claim is made that the native
suite otherwise passes.

## Verification on Linux

- `suites.json` byte-identical: blob still
  `4db82da2c87bcf54e2e8472278fb2513f17a1281` (sums to 3720). No
  registry, guard, production, or runner file changed.
- Full-tree diff vs the F-TD1 tree (excluding `__pycache__` /
  `.pytest_cache`): exactly the 3 overlaid Windows documents + the 2
  edited test files + this report. Nothing else differs.
- Python targeted set (s2, s3, activation, p4_diag) from the new tree,
  system Python: **50 passed, 0 failed** — the F-TD1 pins still pass
  after these edits.
- Scoped Ruff: no Python file was touched, so no Ruff run applies.
- Side effects: `data/processed/nas100.sqlite` SHA-256 identical before
  and after the test run (`89660043…`); no `-wal`/`-shm` sidecars left.

## Scope and what remains

Changed files: `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` (1 line),
`mt5/Tests/AZ03/ClockIntegrationCases.mqh` (2 lines), plus the 3
overlaid Windows documents and this report. No production file, registry,
guard, runner, or design-owner item (§3 of ROUND21) was touched.
Nothing in this fix blocks the push step. Next gate, Windows lane only:
recompile EA, service, and common harness on build 6230 — stop
immediately if common compilation fails — and only then resume the
guarded serial native matrix and diagnostics per ROUND21 §2. Native
compilation and execution are NOT RUN on Linux.
