# ROUND23 Item 3 — Strategy seed failure + fatal array access: diagnosis, instrumentation, repair

Date: 2026-11-01. Tree: `~/workspace/az03/1e3f488/` (base remote head
`1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`). No older tree
touched. **No push** (per task). No runner timeout touched — this is
NOT a timeout fix (see §7). Live disabled; nothing here enables Live,
attaches an EA, commits a migration, or sends a Telegram message.

**Native is NOT RUN on this Linux machine** (no Windows/MT5/MetaEditor/
PowerShell/Wine/runner/private state). Nothing below is a native PASS
claim. Windows must rerun the strategy suite to prove closure (§8).

## 1. The failure as recorded (ROUND22, both runs)

Both the standard 55 s matrix run (`round22-matrix-strategy01`) and the
separately approved 600 s diagnostic (`round22-diagnostic-strategy600`)
ended identically (`round22-windows-results.json`,
`round22-windows-diagnostics.json`):

- 486 journal assertions, exactly 4 failed:
  `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`,
  `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`.
- Fatal: `array out of range in 'StrategyCases.mqh' (332,48)`,
  followed by critical error / tester stopped (OnInit failed), no
  summary. The 600 s wrapper exit −1 records a cancelled summary wait,
  not a second verdict.
- Guard diagnostics immediately before the fatal (both runs):
  variants 0–4 `ready=true`, variants 5 and 6 `ready=false`,
  `target_restore=false`, `clean_restore=false`, `seed_index=-1`, and
  bad/good retry errors `strategy_input`.
- The 10 ROUND20 Item 4 isolated assertions, the 17 corrupt-restore
  variants and the lifecycle section were never reached: the fatal
  sits in corrupt variant 0, which runs before them.

Journal-count check that the fixture section itself passed: 486 =
464 fixture asserts (29 fixtures × 16: checked_steps + 14 stage
asserts + restart) + 21 guard asserts (7 variants × 3) + 1 harness
assert. So `AZRunStrategy` for fixture 8 (all 18 bars) passed, while
`AZStrategySeed(8,17)` (bars 0–17) returned false. That asymmetry is
the puzzle §2 resolves by elimination plus one code-path defect.

## 2. Seed-failure trace — what is proven, what is predicted

### 2.1 Proven from the Windows evidence + code reading

`AZStrategySeed` (before this change,
`mt5/Tests/AZ03/StrategyCases.mqh:159-171`) is:

```cpp
bool ok=strategy.Init(spec,map,error); int pointer=0;
for(int i=0;i<=stop && ok;i++)
{ /* supply H1 with utc_close <= bars[i].utc_close; */
  ok=strategy.Step(bars[i],supplied,ds,ps,error); }
return ok && strategy.Save(saved,error);
```

- **Init cannot be the failing stage.** Guard variants 0–4 call the
  identical `AZStrategySeed(8,-1)` — same fixture, spec and
  `AZFixtureClock()` map — and return `ready=true`. Init does not
  depend on `stop`. So Init succeeds for fixture 8.
- **Save cannot be the failing stage after successful steps.** `Save`
  (`mt5/Include/AZ03/Strategy.mqh:253-258`, before change) fails only
  when the strategy is unconfigured, which successful Steps exclude.
- **Therefore a Step in i = 0..17 fails.** When it does, the loop
  stops, `Save` is short-circuited (`ok && Save`), and `saved` stays
  the caller's default state: `strategy.index = -1` (default ctor,
  `Types.mqh` `AZStrategyCheckpoint() { configured=false; index=-1;
  segment=0; }`), `strategy.map.rows` empty, `configured=false`.
  That single fact explains every downstream symptom, and it is why
  this is NOT a clean-Restore defect: `Restore` on a default state
  must fail; the subsequent target/clean Steps on unconfigured
  objects must fail with `strategy_input`
  (`Strategy.mqh:237`: `!m.strategy.configured ||
  !AZM5BarValid(...)` → `strategy_input`); the guard rollbacks pass
  vacuously (default text == default text); and the corrupt loop's
  `corrupt.strategy.map.rows[0]` (old line 332) indexes an empty
  array → fatal.
- **The exact failing step index and error code were never logged.**
  That is instrumentation gap, not a mystery in the guard data: the
  guard loop reuses one `AZError error` and its own Restore/Step
  calls overwrite the seed error before `strategy_guard_diag` prints.
  No ROUND22 artifact contains a seed-stage error. Any report naming
  a step index/code from ROUND22 data alone would be fabrication.

### 2.2 Traced cause (production invariant defect, stated explicitly)

`CAZStrategy` (`mt5/Include/AZ03/Strategy.mqh`):

- Line 172 (before and after): `AZClockMap m_effective; bool
  m_use_effective;` — the flag selects the map used for NEW H1 bars.
- Line 182 (`Advance`): `AZClockMap use_map=m_use_effective ?
  m_effective : next.strategy.map;` — every new H1 bar is then
  validated with `AZMapTime(...,use_map,...)`, and a mapping failure
  returns `strategy_h1` (`Strategy.mqh:184-189`).
- Lines 221–233 (`Init`, before change): Init validates the map,
  configures the four modules, sets `m=next` and clears `m_stages` —
  **but never assigns `m_use_effective`**.
- Lines 246–251 (`SetOperatingView`): the ONLY writer of the flag
  (sets it `true` with a derived effective map).
- Restore (before change, ending `m=s; ...; return true;`): likewise
  never assigns the flag, so a stale `true` from a previous life of
  the same object survives Restore.
- `AZMapTime` (`Clock.mqh:24-...`): a default (unverified, row-less)
  map fails at once (`clock_unverified` / `clock_unavailable`).

So: **if `m_use_effective` reads true on entry to a Step, `Advance`
maps every supplied H1 bar against the default unverified row-less
`m_effective` instead of the checkpoint map, the first such bar fails,
and the Step fails with `strategy_h1` — even though `Init` returned
true.** At seed step i = 0 the supplied list already contains 106 H1
bars (all of fixture 8's H1 with utc_close ≤ bars[0].utc_close), so
the predicted first failure is **step i = 0, error `strategy_h1`**.
That prediction is consistent with all Windows symptoms (ready=false
from the very first step, seed_index −1, empty map rows) and with
`AZRunStrategy` passing: it steps a heap object whose flag reads
false, while the seed's object reads the flag differently.

Honest limits on this claim (read before treating it as closed):

- Linux cannot observe the runtime value of the flag, so the
  i = 0 / `strategy_h1` prediction is a **traced prediction, not an
  observed Windows fact**. The seed-stage prints in §3 are the
  confirmation mechanism: if the Windows rerun shows
  `stage=step i=0 ok=0 error=strategy_h1`, the effective-map cause is
  confirmed; if it shows a different step/code, that print — not this
  prediction — is the proven first failing stage, and it must be
  fixed before closure is claimed.
- Counter-evidence considered: `ClockMaintenanceCases.mqh:54-70`
  steps a stack `CAZStrategy` successfully (its suite passed in
  ROUND22). Stack allocation alone therefore does not explain the
  failure; the flag value depends on prior stack/object history at
  the seed's allocation site. The Init/Restore reset in §4 removes
  that dependence regardless of what the value was, which is why it
  is the repair rather than a change of allocation in the fixture.
- No other Step-path state is left unwritten by Init: `Step` reads
  only `m.strategy` (set by Init), `m_use_effective`/`m_effective`
  (this defect), and module checkpoints (set by Init). There is no
  static/global state in the strategy module path (checked:
  `static` / time / symbol-info calls absent from Strategy, H1,
  Liquidity, Ifvg, OrderBlock, Opening, M5Protection, S04Regions).

Per task rule 6 this is therefore reported explicitly as a **genuine
product defect proven by code path** (Init/Restore do not establish
state that Step reads), not a fixture-only defect — but a minimal
invariant restoration, not a change to any strategy decision logic:
no guard, no validation, no price/region/structure rule is touched.

## 3. Diagnostics added (all nonsecret, all bounded)

No prices, setup ids, bindings, server/login/account data, paths or
key material appear in any new print: only fixture/stop/step indices,
booleans, error codes, array sizes and the saved index. Step prints
are bounded by fixture size and occur only in seed calls (test code),
never in a production tick loop.

### 3.1 `AZStrategySeed` — `StrategyCases.mqh:169-186` (was :159-171)

- `stage=init` (line 174): `fixture, stop, ok, error` — the Init
  result and its error code, captured before any Step can overwrite
  it. (Distinguishes an Init failure from a Step failure on sight.)
- `stage=step` (line 181, one line per Step): `fixture, i, ok,
  error, supplied` — the first line with `ok=0` is the first failing
  seed stage, with its error code and the number of H1 bars supplied
  to that step.
- `stage=done` (line 184): `fixture, stop, ready, error, seed_index,
  bars, history, map_rows` — the final outcome. When the seed fails,
  `Save` is short-circuited, so this line shows the default
  `seed_index=-1`, `history=0`, `map_rows=0` that previously had to
  be inferred from the guard diag.
- Semantics unchanged: `bool ready=ok && strategy.Save(saved,error);
  ...; return ready;` preserves the original short-circuit.

### 3.2 Guard + corrupt prints — `seed_error` captured before overwrite

- Guards loop (line 285 capture, line 326 print): `seed_error` is
  captured immediately after `AZStrategySeed` returns and added to
  `strategy_guard_diag`, so the guard line now shows the seed error
  alongside `ready/target_restore/clean_restore` instead of only the
  downstream `strategy_input` errors.
- Corrupt loop (line 345 capture, line 400 print): the per-variant
  print now carries `ready, seed_error, built, map_rows, history,
  pivots, selected, opening_ranges, ifvg_previous` in addition to
  `rejected/unchanged/continued` (the last two sizes were added by
  the review-minor fix below, so a `built=0` on v2/v8 shows which
  size failed).
  `built=0` with `ready=0` is the visible signature of an unseeded
  fixture; `built=1` for all 17 variants is the signature of a
  properly seeded corrupt run.

## 4. Repair

### 4.1 Production invariant: `Strategy.mqh` Init + Restore

Init (lines 232–245, after change; reset at line 245):

```cpp
m=next; AZStrategyStages empty; m_stages=empty;
// ROUND23 Item 3: Init must establish the whole Step invariant. ...
m_use_effective=false; return true;
```

Restore (line 358, after change; previously `m=s; ...; return
true;` with no flag assignment):

```cpp
m=s; AZStrategyStages empty; m_stages=empty;
// ROUND23 Item 3: same invariant as Init above — ... a stale flag
// from a previous life of this object must not survive Restore.
m_use_effective=false; return true;
```

Why this changes no correct flow: the only legitimate `true` writer
is `SetOperatingView`, and ConfigureRuntime re-applies it after
Restore/Init only when an operating view is present —
`Controller.mqh:176-178` (the only production `SetOperatingView`
call on `m_strategy` is inside `if(m_operating_present)`, after
Restore/Init); when absent, no re-application occurs and `false`
is the correct map selection. `Feed.Configure`
(`Feed.mqh:293`) already resets its own `m_use_effective=false` on
exactly the same principle. Test flows (guards, corrupt, lifecycle,
ReplayStream) never call `SetOperatingView` and must use the
checkpoint map, which is what `false` selects.

### 4.2 Fixture guard: corrupt loop — `StrategyCases.mqh:345-392`

Before (old lines 330–348): the seed result was used only via
`loaded`, and all 17 corruptions were applied unconditionally,
including old line 332 `corrupt.strategy.map.rows[0].offset_seconds
=3600;` on a possibly empty array.

After: a `corrupt_built` precondition (lines 366–372) gates the whole
mutation block (lines 373–392), whose 17 mutation lines are otherwise
unchanged:

- `corrupt_built = ready` for every variant, plus a size check for
  each dynamically-sized array the variant touches: v0 `map.rows>0`,
  v1 `history (n)>0`, v2 `opening.ranges>0`, v5 `pivots>0`, v8
  `ifvg.previous>0`, v9–13/15/16 `selected>0`.
- No size check needed for v3 (`opening.windows` is a fixed array
  of 3, `Types.mqh:433`; the mutation index is `windows[0]`),
  v4/v6/v7/v13 (scalars: day, index, ema20,
  last_close) or v14 (resize only) beyond the seed itself.
- The three assert formulas (`rejected`, `unchanged`, `continued`,
  lines 393–399) are **untouched**. When unseeded, `corrupt==saved`,
  so `rejected` fails loudly instead of fataling, and the suite
  continues to the next variant, the isolated assertions and the
  lifecycle section. When seeded, every precondition is true
  (fixture 8 seeds 18 history bars, 1 map row, 14 opening ranges, at
  least 1 pivot, 1 selected setup, non-empty ifvg previous), so the
  built corruption is identical to the pre-change corruption.

Also checked and left alone (proven safe, not assumed): guard-loop
variant 0's `bad_h1[ArraySize(bad_h1)-1]` (old line 276) does not
depend on the seed — `supplied` is built from the 108 H1 bars, the
first of which closes well before `bars[0]` closes, so it is
non-empty; corrupt-loop `bars[17]` (line 395) is safe because
`AZStrategyVector(8,...)` always fills 18 bars regardless of seed
outcome; isolated blocks index no seeded array (Restore fails
gracefully on a default state), so they only needed the fatal
removed in front of them.

### 4.3 What was NOT changed (preservation)

- All 7 guard variants, all 17 corrupt variants and all 10 ROUND20
  Item 4 isolated assertions are preserved verbatim: no variant
  deleted, skipped, or weakened; no assert formula altered; no guard
  weakened; no production strategy decision logic changed.
- No runner timeout changed; no new timeout proposed (§7).
- No Python file touched, so no Python mirror update was due: the
  Init/Restore flag reset changes no mirrored vector, count or
  observable output for any correct flow.

## 5. Assert counts + suites.json disposition

Method: literal `AZAssert(` occurrences, comments stripped
(`//...` and `/*...*/` removed), before vs after, per file touched.

| File | Before | After | Delta |
|---|---|---|---|
| `mt5/Tests/AZ03/StrategyCases.mqh` | 27 | 27 | 0 |
| `mt5/Include/AZ03/Strategy.mqh` | 0 | 0 | 0 |

Executed-count derivation for the strategy suite (unchanged, since
no assert was added, removed, or moved into/out of a loop):

- Fixtures: 29 × (1 checked_steps + 14 stage + 1 restart) = 464
- Guards: 7 × 3 = 21; corrupt: 17 × 3 = 51; isolated: 10
- Lifecycle forged: 4 × 5 = 20; lifecycle valid: 7 × 3 = 21
- Harness assert: 1
- **Total: 588 = `suites.json` `strategy.case_count`.**

`mt5/Tests/AZ03/suites.json` is **byte-identical and untouched**:
git blob SHA-1 still `4db82da2c87bcf54e2e8472278fb2513f17a1281`,
SHA-256 still
`ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`
(matching the ROUND22 registry hash). No suites.json edit was made
or needed, and no count was adjusted to meet a Python pin.

## 6. Python verification (Linux)

- `tests/test_az03_native_strategy.py`: 1 skipped (the native-runner
  parity test — correctly skipped without MT5), 2 errors that are
  **pre-existing and unrelated to this change**: both fail at fixture
  setup with `FileNotFoundError: .../.tmp/az03-native-reference-final/
  manifest.json`; this tree has no `.tmp/` directory at all, and the
  change touches no Python, vector or fixture file.
- `tests/test_az03_native_controller_p4_diag.py` +
  `tests/test_az03_native_activation.py`: **31 passed** — including
  the suites-total check (3720) and the controller count check,
  corroborating the untouched `suites.json`.
- `tests/test_az03_native_state.py`: **7 passed, 1 skipped**.
- No Python file was touched, so scoped Ruff had no scope (nothing
  to run); no Python mirror was updated (none was due, §4.3).
- `data/processed/nas100.sqlite` SHA-256 unchanged before/after:
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`;
  no `-wal`/`-shm` sidecars present after the runs, so no restore
  was needed.

## 7. Timeout — explicitly not part of this fix

The 600 s run reproduced the identical fatal at the identical line;
a longer timeout cannot fix an array-out-of-range on an unseeded
fixture, and no timeout value, wrapper setting or runner file was
changed. The Windows rerun in §8 should use the **standard guarded
runner invocation**; the 600 s diagnostic wrapper must not be mistaken
for a fix or a gate.

## 8. Windows verification still owed (closure criteria)

Native rerun of the strategy suite on Windows/MT5 is required; none
of the following is established by this Linux work:

1. Rerun the strategy suite (standard guarded runner, not the 600 s
   diagnostic wrapper) and confirm it completes with a summary (no
   fatal, no tester-stopped).
2. Read the new `strategy_seed_stage` lines: `stage=init ok=1` for
   every seed, then either all `stage=step ok=1` through the stop
   index, or — if any step still fails — the first `ok=0` line's
   step index and error code, which becomes the proven first failing
   stage and must be addressed before closure. If the first failure
   is `i=0 error=strategy_h1` on the pre-fix build but disappears on
   this build, the §2.2 effective-map cause is confirmed.
3. Confirm the 4 previously failing assertions now pass:
   `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`,
   `strategy_bad_step_rejected_6`,
   `strategy_bad_step_valid_retry_6`, with guard diags showing
   `ready=true` and a non-`strategy_input` seed error (empty).
4. Confirm all 10 ROUND20 Item 4 isolated assertions execute and
   pass, all 17 corrupt variants execute with `built=1` and pass
   (`rejected/unchanged/continued`), and the lifecycle section
   executes and passes.
5. Confirm the executed strategy count is 588 against `suites.json`
   (unchanged blob `4db82da2...`).
6. Only after 1–5 pass may this item be called closed. If step 2
   shows a different first failing stage, this item is NOT closed
   by the Init/Restore reset alone: report that stage/code and keep
   the corrupt guard (which still prevents the fatal) while the new
   stage is diagnosed.

## Review-minor-fix (independent review PASS WITH LIMITATIONS, three Minors corrected)

No logic, assertion, variant, guard, timeout, registry or Python
change was made by this fix. Conclusion unchanged; the reset logic
itself is untouched.

- **M-1 (wording, report §4.1 + code comments):** the unqualified
  claim that ConfigureRuntime re-applies the operating view after
  every Init/Restore is now conditional. `Strategy.mqh:239-244`
  (Init comment) and `:350-357` (Restore comment) now read, in
  substance: ConfigureRuntime re-applies it after Init/Restore only
  when an operating view is present (`Controller.mqh:176-178`, the
  only production `SetOperatingView` call on `m_strategy`, inside
  `if(m_operating_present)` after Restore/Init); when absent,
  `false` is the correct map selection. Report §4.1 now states the
  same conditional form. Comment growth moved the resets to
  `Init` line 245 and `Restore` line 358; §4.1 and the file list
  below cite the new numbers.
- **M-2 (wording, report §4.2):** v3 no longer says
  `opening.windows[3]`; it now reads "`opening.windows` is a fixed
  array of 3, `Types.mqh:433`; the mutation index is `windows[0]`"
  (verified: `Types.mqh:433` declares `AZOpeningWindow windows[3];`
  and the v3 mutation is `corrupt.strategy.opening.windows[0]`).
  The identical phrase in the `StrategyCases.mqh:357` code comment
  was left alone: M-2's scope was the report.
- **M-3 (print completeness, test file only):** the corrupt print at
  `StrategyCases.mqh:400` now carries two added fields, array sizes
  only, same nonsecret class as the existing fields:
  `" opening_ranges=",ArraySize(saved.strategy.opening.ranges)` and
  `" ifvg_previous=",ArraySize(saved.ifvg.previous)`. No prices,
  setup ids, bindings, server/login/account data, paths, key
  material, or `error.message` was added. Guard logic, the `built`
  flag computation and all assertions are untouched, so a `built=0`
  on v2/v8 now shows which size failed. §3.2 above lists the full
  print field set.
- Verification after the fix: comment-stripped `AZAssert` counts
  still StrategyCases 27, Strategy.mqh 0; `suites.json` still
  byte-identical, blob `4db82da2c87bcf54e2e8472278fb2513f17a1281`;
  scoped Python sanity set rerun after the fix:
  `test_az03_native_strategy.py` +
  `test_az03_native_controller_p4_diag.py` +
  `test_az03_native_activation.py` + `test_az03_native_state.py` =
  **38 passed, 2 skipped, 2 errors** — identical in kind to §6: the
  2 errors are the same pre-existing `.tmp/.../manifest.json`
  `FileNotFoundError` fixture-setup failures, unrelated to this
  wording/print-only change. Native still NOT RUN on this machine.

## Files changed (this tree only, no push)

- `mt5/Tests/AZ03/StrategyCases.mqh` — seed instrumentation (§3.1,
  lines 169–186), guard `seed_error` (lines 285, 326), corrupt-loop
  `corrupt_built` guard + extended print (lines 345–400).
- `mt5/Include/AZ03/Strategy.mqh` — `m_use_effective=false` in
  `Init` (line 245) and in `Restore` (line 358).
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item3-report.md`
  — this report.
- Untouched: `mt5/Tests/AZ03/suites.json` (blob
  `4db82da2c87bcf54e2e8472278fb2513f17a1281`), all guards/variants/
  isolated assertions, all Python files, all runner timeouts.
