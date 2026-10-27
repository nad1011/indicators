# Task 4 ? native closed H1 continuity and observed trend

Status: implemented and verified; ready for independent review. Base: `f891ed32bd478d4c57de5be4e631e67c1f75e73d`.
Workspace: `C:/Dev/indicators/.worktrees/az03-native`, branch `feature/az03-native-mql5`.

## Implementation and interfaces

- Added `ObservedCalendar.mqh`, `H1Context.mqh`, and `Trend.mqh`. `CAZH1.Configure`, `Step`, `Context`, `Save`, and `Restore` use the typed central contracts. `AZState.h1` retains both active/pending zones, original formation/respect bars/clocks/IDs, closure signature counts, the previous two bars, ATR ranges/exponents/prior numerator, EMA20/50 and observed-hour count.
- Added `ContextAt(consumer_m5_close,...)` solely as a causal consumer-clock guard: context appears at its closed H1 clock or later. It adds no blanket age/staleness filter. Injected positive observed gaps reach the observed calendar unchanged; no inferred bars or future closure schedule.
- Preserved reference operation order: closure handling, prior ATR14 calculation before current true-range append, active invalidation, pending invalidation/first-touch consumption, new formations, opposite/continuity handling, pending replacement, then snapshot. Pending12h and active24h deadlines remain strict `>` from ORIGINAL formation. Equality at far edge holds. Failed first touches consume pending context.
- Price gates parse canonical Python-compatible float lexemes into checked, adaptively scaled int64 decimal units. The middle body >=0.5 prior ATR compares to the exact numerator/28 lattice threshold. ATR diagnostics reproduce Decimal precision28 ROUND_HALF_EVEN strings with inherited range exponents; zones persist their original numerator/scale/exponent. No global epsilon or binary ATR decision substitution. At most19 integer digits make Decimal28 division rounding smaller than any nonzero lattice gap; an exact lattice equality terminates.
- Unsupported decimal magnitude/precision/overflow returns an explicit error; Step stages and rolls back state and clears emitted decisions on failure. Restore validates before assignment. Native UTC observations must roundtrip at whole-second resolution; fractional clocks are rejected rather than silently truncated. Existing MT5 feed uses whole-second epochs.
- Trend uses floating `previous + 2/21*(close-previous)` and `previous + 2/51*(close-previous)`, seeded from the first close, in reference order. EMA survives gaps; eligibility starts at100 OBSERVED hours, not100 contiguous hours.
- Added only optional H1 fields/definitions to existing decision/state wire contracts. Exact int64 ATR numerators/ranges and closure counts use decimal STRING wire lexemes to preserve values above2**53. Portable schema patterns reject embedded numeric substrings. Native structs keep checked integer arithmetic. Durable serialization/writing belongs to later persistence work.

## Frozen oracle and input binding

Exact frozen manifest: `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
All121 frozen snapshot files still match their manifest hashes. Current reference comparison has exactly one mismatch: the authorized native runner extension `scripts/test_az03_mql5.ps1`; every strategy/indicator/reference Python byte remains exact.

The exporter imports the exact frozen `indicators.h1_fvg_continuity.timeline` and `indicators.trend_structure.trend_timeline` in a fresh isolated `-I -B` interpreter. It validates every snapshot byte before import and verifies all17 loaded indicators modules live inside the frozen snapshot and its manifest. It rejects incomplete/changed references and output inside the frozen tree. It implements input construction and serialization, not expected strategy logic.

Generation command (actual final export):
```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv/Scripts/python.exe scripts/export_az03_native_reference.py h1 .tmp/az03-native-reference-final .tmp/task4-vectors-final
```
Output:25 fixtures,864 closed H1 observations. Complete inputs and frozen context/decision/trend outputs: `.tmp/task4-vectors-final/h1-vectors.json`.
Generated header: `mt5/Tests/AZ03/H1ExpectedVectors.mqh`, 764543 bytes, SHA256 `7a489e1123636f080a42825a2fd6447f25aff6fb48b246ec4f1940ec16c72a03`.
Vector JSON SHA256: `920dd2fd28470740a96d29cd712fe7bd20932f1c335246f3366a740340b600b9`. The generated header embeds the frozen manifest hash and is checked byte-for-byte by deterministic regeneration in the focused Python test.

The native vector loader supplies independent closed observations to the production `CAZH1` engine. Expected strings/EMA values are used only by assertions. Report `cases` are serialized from actual `Context`/decision results; no expected timeline is copied into actual observations. The restart path destroys the engine and restores a fresh instance at each fixture midpoint. It compares the uninterrupted and restored context/decision streams and snapshots, including closure counts, original ATR lineage, range exponents, previous OHLC/UTC, EMA and observed counts.

Discrete directions, reasons, allowed flags, formation/respect clocks/IDs, closure evidence, OHLC evidence, and exact ATR strings compare exactly. Only EMA20/50 diagnostic raw values allow explicit absolute tolerance1e-12; every direction decision remains exact. Independent Python comparison of the actual final native summary against all25 complete frozen timelines also passes; raw output `.tmp/task4-final-h1-verification.log`.

Frozen reference function hashes:
- `src/indicators/h1_fvg_continuity.py`: `8fafcd94781be4b5a7384f1415b5b2776ece61639c0d221eaea6834fa47e1d7e`
- `src/indicators/trend_structure.py`: `bbdbf9df98bf9b48e314f02e1c6e34eeb1e3583c40f179df6ba8173dfe72035c`
- `src/indicators/calendar.py`: `59f543a6d0b4353c3cfa36d0da1ca61ff2faf17b8d5ffce9aff6c2c8580a1ac9`
- `src/indicators/domain.py`: `2401dc77ce6731aafe84f980a15d3a2ca22019668f099c94b3f438a888cea8f8`

## TDD and retained raw native RED proof

Every native H1 invocation used this exact command; nonces below identify the immutable invocation:
```powershell
& ./scripts/test_az03_mql5.ps1 -Suite h1 -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
```
Compiler6230/runtime6283; each retained RED compiled with zero errors and zero warnings and ran actual Tester assertions. `h1.expected_failures` was always0. Failed ordinary runs were correctly rejected by the evidence gate; their registry expectations were never changed to accept failures.

| Native RED nonce | Failed / assertions | Actual defect caught |
|---|---:|---|
| `b250501708eb4fca8a3df01c0b745c00` |72/101|Empty production H1 stub vs full frozen continuity/trend evidence; genuine feature failure, not compile failure.|
| `92554c9e751b4efb83e9208e0c2411af` |5/115|Stale successful ContextAt error and accepted impossible prior-ATR readiness; accepted corruption caused following snapshot failures. Fixed explicit error clearing and ATR observed-count lineage validation.|
| `a323885ecb4649aab3a91e049084f7bf` |1/116|Fractional UTC was truncated; fixed whole-second roundtrip validation.|

For EACH nonce, raw compile/log/source/binary/provenance remain under `.tmp/az03-native-tests/<nonce>/`: `compile.log`, `native-journal.log`, `native-summary-retained.json`, `provenance.json`, `compile-portable/MQL5/Experts/`, and `toolchain/`. Original failed proof hashes were reverified, and run-local failed artifacts/source snapshots were marked read-only. `.tmp/task4-evidence-inventory.json` gives full artifact/compiled-input SHA256 bindings and retained summary hashes without rewriting original provenance.

Python RED/GREEN: `python -m pytest tests/test_az03_native_h1.py -q` initially failed for missing exporter, later failed for write-inside-reference/incomplete-oracle/schema omissions, and final portable-regex RED caught `bad1` as an erroneously accepted substring. Focused final GREEN below covers all corrections.

Implementation diagnostics retained: initial MQL compile `8e5a835a928c40e9adb764024b8d5033/compile.log` rejected reserved parameter name `input`; corrected to `observation`. A native iteration exposed an unset identity end-token string; it is explicitly empty now. `20a6083c9e414652832a503816712e3f` and subsequent diagnostic runs remain raw. A source-edited-during-diagnostic run was not accepted as current proof; final proof uses frozen current sources.

## Current native GREEN and deliberate RED

Current complete source/include binding is accepted for ALL five suites; the final schema-only pattern correction does not change any native compiled source. No current H1/contracts/feed proof was repeated after it.

| Suite | Nonce | Assertions / failed |
|---|---|---:|
| `h1` | `4fa8aaebaad94aec980ba743cece1165` |116/0|
| `contracts` | `4b6aa8e2d1f64b84a3b8d650e797a38a` |93/0|
| `feed` | `25da8b1d7d12439a994cf16f97a23a04` |72/0|
| `smoke` | `b6edb4d31e784089a90f409f135ce595` |1/0|
| `smoke-red` | `fcbae9fc63c74be8a8279cdbd5a98a79` |1/1|

The current smoke-red has exactly the expected deliberate1 failure; its evidence is accepted and the runner returns nonzero with `Native assertion failure propagated: 1 (RED)`. Ordinary H1/contracts/feed/smoke all expect and observe failed0.

Commands for the current accompanying native proofs:
```powershell
& ./scripts/test_az03_mql5.ps1 -Suite contracts -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
& ./scripts/test_az03_mql5.ps1 -Suite feed -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
powershell -NoProfile -ExecutionPolicy Bypass -File ./scripts/test_az03_mql5.ps1 -Suite smoke -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
powershell -NoProfile -ExecutionPolicy Bypass -File ./scripts/test_az03_mql5.ps1 -Suite smoke-red -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
```
Raw companion outputs: `.tmp/task4-native-{contracts,feed,smoke,smoke-red}.log`. For each current nonce the same run-local raw paths listed above retain the full source closure, compiler/runtime binary snapshots, original journals, retained summary and provenance. Private authenticated MetaQuotes-Demo root only; no auth material was copied, no evaluation account/order API used, and no order/live activation occurred.

Current H1 artifact hashes:
- `binary`: `b4e6a2344156bc96dad1dc6f7b97d0cb4a0a9fbbd59bc2cc38588c7f526057f8`
- `journal`: `ab42868660134469aa02abb62b25c05428fa0bbd6d02277ac7933e31261e3895`
- `compile_log`: `fc5c0ba9e15a0f8c9662e50bba35402d66bf62483406a26a480f73a80058b324`
- `terminal_binary`: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`
- `compiler_binary`: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`

## Coverage

| Fixture family | Evidence |
|---|---|
| Continuity long/short, prefix |Original respected protection survives same-direction pending formation; confirmed replacement; no future prefix rewrite.|
| First-touch failure and old active |Touch is consumed once; later reclaim never retries; old active protection remains when valid.|
| Opposite formation / active far break / replacement never revives |Opposite qualified formation cancels active even with far edge holding; active failure clears pending first; replaced context is not revived.|
| Active/pending expiry |Strict24h/12h boundaries from original formation; exact boundary and first bar beyond it asserted in full timelines.|
| Gap/touch tick, half-ATR body, far-edge exact vs just below |Decimal comparisons preserve discrete equality decisions and original prior-ATR ordering.|
| Daily and weekly recurring closure, unknown closure |Unknown breaks reset active/ranges; third observed matching signature recognizes causally; pending always clears; recurring state survives restart. Actual recurring list `[false,false,true]`.|
| Warmup99/100, flat EMA, EMA through a gap |Observed-hour count, exact directions/clocks, floating diagnostics, first eligible observed hour100.|
| Restart / error guards |Fresh midpoint engine Restore per fixture, clean pre-first-bar Restore, no-future consumer guard, malformed/unmapped/overlapping input, impossible ATR/count/symbol checkpoint, checked overflow rollback and clean continuation.|

## Python/full-suite verification and self-review

Focused final command:
```powershell
.venv/Scripts/python.exe -m pytest tests/test_az03_native_h1.py tests/test_az03_native_contracts.py tests/test_az03_native_runner.py -q
.venv/Scripts/python.exe -m ruff check src/az03_native/fixtures.py scripts/export_az03_native_reference.py tests/test_az03_native_h1.py
```
Final focused result:57 passed,4 skipped in2.86s; Ruff `All checks passed!`. Raw `.tmp/task4-focused-final.log`, `.tmp/task4-scoped-ruff.log`.

Full suite commands (integration environment variable unset; authorized native gates run separately above):
```powershell
.venv/Scripts/python.exe -m pytest -q *> .tmp/task4-full-pytest.log
.venv/Scripts/python.exe -m pytest tests/test_az03_mt5_web.py::test_manual_be_uses_same_origin_authenticated_route -q *> .tmp/task4-web-isolated-recheck.log
.venv/Scripts/python.exe -m pytest -q *> .tmp/task4-full-pytest-recheck.log
```
Initial full suite:2016 passed,8 skipped,1 failure in38.88s. Exact failure: `tests/test_az03_mt5_web.py::test_manual_be_uses_same_origin_authenticated_route` raised `ConnectionAbortedError [WinError 10053]` from the host socket before the expected HTTP401 response. No legacy source was edited. Isolated same test passed in1.06s. Justified full retry:2017 passed,8 skipped in38.61s. Preserve the initial failure and both recheck logs. Five default skips are native opt-in wrappers covered by the current manual native proof set; the other three are optional S04 browser replay checks needing the absent verified local replay export.

The full retry preceded the final schema-only portable-regex correction; the final focused57/4 run covers that correction and its failing boundary regression. Native source bytes/proofs remained unchanged. No third full or repeated financial/native H1 run was needed.

Self-review read production/native tests, contract/exporter diffs and deterministic expected payload binding. Scope is the named H1 files plus necessary additive types/schema/native registry/runner/exporter/test wiring. Source include closure and immutable RED hashes revalidated; `git diff --check` clean. No known correctness issue remains within injected whole-second H1 observations and the explicit checked arithmetic range.

## Limitations and unchanged constraints

- This is synthetic injected CLOSED-H1 parity, not proof of a native100-H1 feed history, historical broker UTC mapping, exchange market-data validity, real feed parity, or live execution. Task3 feed remains responsible for native completion/clock acquisition; later execution/persistence work must honor failure results and durably encode typed checkpoints.
- Checked integer decimal arithmetic explicitly rejects unsupported magnitude/precision/overflow. Whole-second native clocks explicitly reject fractional UTC. These are representational error boundaries, not additional strategy filters or silent price/time transformations.
- Test runtime remains the user-authenticated isolated private DEMO root. No credentials/auth copy, evaluation account APIs, orders, Telegram delivery, installation, live activation, account backtest, Pine/DB/research edit, or new financial research run.
- TP2.25, structuralSL/liquidityBE/risk1%, source identities and all account/regional/admission rules are untouched. No subagents were used.

## Scoped files

Complete evidence inventory: `.tmp/task4-evidence-inventory.json` (all artifact/current compiled-input/source hashes; key oracle and native hashes above).

- Native implementation: `mt5/Include/AZ03/{ObservedCalendar,H1Context,Trend}.mqh`.
- Additive contracts: `mt5/Include/AZ03/Types.mqh`, `contracts/az03-native-v1.schema.json`.
- Native tests/payload/registry: `mt5/Tests/AZ03/{H1Cases,H1ExpectedVectors}.mqh`, `suites.json`.
- Native harness/runner: `mt5/Experts/AZ03Harness.mq5`, `scripts/test_az03_mql5.ps1`.
- Readonly exporter and tests: `src/az03_native/fixtures.py`, `scripts/export_az03_native_reference.py`, `tests/test_az03_native_h1.py`.
- This report. No generated binary/raw market archive is committed.

Commit: 10e9e0a - feat: port closed H1 continuity and opening trend context. Exactly13 scoped files committed; post-commit worktree clean. Report remains local in the intentionally ignored .superpowers directory.

## Fix round 1 — two Important review findings (2026-10-26)

Base `10e9e0a`; six scoped tracked files changed. Both findings verified against the actual implementation before edits. No additional feature or research change.

1. `H1Context.mqh` now compares UTC instants at the continuity boundary and between retained formation bars. Every clock still passes existing whole-second UTC validation. Restore preserves original evidence spellings and IDs; no clock rewrite or zero-duration closure is introduced. All related H1 equality checks were inspected: the remaining observed/formation/respect clock checks already compare epochs.
2. `h1_zone.middle_prior_atr_exact` remains required but now accepts numeric string OR null. The existing native empty sentinel denotes unavailable ATR and serializes to null; an explicit `"0"` remains measured zero. Added a Types comment documenting that existing distinction. No invented ATR, zone ID, reference decision, or expected vector was substituted.

Native regressions use the existing frozen `continuity_long` input, save immediately after index16 with a pending qualified FVG, restore separately after changing (a) the last retained close and (b) a formation-bar close to valid `Z` spelling, then compare every remaining decision/context with the unchanged frozen outputs. Test serialization canonicalizes equivalent UTC spellings only for comparison. Exact IDs, reasons, allowed flags and evidence values remain asserted. The ordinary h1 registry increases116 to118 assertions; expected_failures stays0.

The Python contract regression takes a real frozen `atr_warmup` formation decision, wraps its evidence in the complete typed wire record, and validates JSON roundtrip with null ATR and unchanged formation ID. Transport-only binding/bar metadata are supplied by the test, and frozen rule metadata is omitted because it is not a zone wire property. It separately checks a numeric `"0"`, and rejects empty string, malformed numeric strings and numeric0.

### Genuine RED, minimal GREEN, and raw evidence

Python RED/GREEN command:
```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_h1.py::test_warmup_formation_decision_contract_preserves_absent_atr_and_real_zero -q
```
RED:1 failed, `decision.h1.formation: no declared alternative`; raw `.tmp/task4-fix1-python-red.log`. After only the nullable field fix:1 passed in1.03s; raw `.tmp/task4-fix1-python-green.log`.

Every h1/contracts/feed invocation used:
```powershell
& ./scripts/test_az03_mql5.ps1 -Suite <suite> -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
```
Smoke and deliberate RED used the equivalent external PowerShell invocation:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./scripts/test_az03_mql5.ps1 -Suite <smoke-or-smoke-red> -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
```

Native ordinary-suite RED nonce `5b78280b575346ef847f85777b7fafa2`:118 assertions, exactly2 failures, compile0 errors/0 warnings. Failed names are `h1_restore_mixed_utc_pending_contiguous_no_false_closure` and `h1_restore_mixed_utc_formation_edges_compare_instants`. The evidence gate rejected the run; expected_failures was never relaxed. Raw `.tmp/task4-fix1-native-h1-red.log` and its run-local journal/compile/source/binary/provenance are retained. This RED occurred before production edits, rather than being simulated by altering expected results.

Fresh final compiled-source proofs:

| Suite | Nonce | Assertions / failed | Evidence |
|---|---|---:|---|
| h1 | `b1e2962f41984262aa1988632e792705` |118/0|accepted|
| contracts | `f5891a3253c74a718acad5406d27c597` |93/0|accepted|
| feed | `33ba727cae5945e7984aaceb614f1075` |72/0|accepted|
| smoke | `e2a82b0ffa134cf8bffd8f04e6920978` |1/0|accepted|
| smoke-red | `3502a81aadda43de9efeae0da4553906` |1/1|accepted deliberate RED; runner exits1|

Raw final runner outputs: `.tmp/task4-fix1-native-{h1-green,contracts,feed,smoke,smoke-red}.log`. Smoke-red explicitly reports `Native assertion failure propagated: 1 (RED)` after `accepted:true`.

Each nonce retains `.tmp/az03-native-tests/<nonce>/{provenance.json,native-summary-retained.json,native-journal.log,compile.log}`, all compiled source inputs under `compile-portable`, and runtime/compiler binary snapshots. Artifact and compiled-input hashes were rechecked before copying each summary byte-for-byte to its run-local retained path. Run-local evidence files, including ordinary RED source snapshots, are now read-only; original provenance records are unchanged.

Complete fresh inventory: `.tmp/task4-fix1-evidence-inventory.json`, SHA256 `44e348adc256bac34acdfd5be4465affdbbcd876a8d3e67d0a1255479c431bfc`. It records every source/artifact/compiled-input/provenance/retained-summary hash, including ordinary RED and all five current proofs. Verification command:
```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv/Scripts/python.exe .tmp/task4-fix1-inventory.py
```
Raw `.tmp/task4-fix1-evidence-check.log`. Actual production evidence validation accepts all five final proofs. Independent final-summary comparisons against all25 frozen timelines pass: exact decision/context evidence and IDs, EMA tolerance unchanged at1e-12. All121 frozen snapshot files and the unchanged generated header remain hash-exact. Old native proofs remain archived; the table above supersedes their current-source status.

### Covering checks, self-review and limits

```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_h1.py tests/test_az03_native_contracts.py tests/test_az03_native_runner.py -q
.venv/Scripts/python.exe -m ruff check tests/test_az03_native_h1.py
git diff --check
```
58 passed,4 skipped in5.88s; scoped Ruff clean; diff-check clean. Raw `.tmp/task4-fix1-focused.log` and `.tmp/task4-fix1-scoped-ruff.log`. Skips are opt-in native wrappers covered by the fresh manual native gates. An initial covering command named nonexistent `tests/test_az03_native_feed.py` and collected no tests (exit4); it was corrected to the existing covering set above. No full suite was repeated, per the controller's explicit bounded verification instruction.

Self-review checked the complete six-file diff, both epoch comparison sites and their input validation, native regressions against untouched frozen outputs, null versus numeric-zero contract behavior, registry expected0, current evidence acceptance, ordinary RED retention, and original frozen hashes. No remaining correctness issue identified in these two fixes. Existing limitations remain: synthetic injected closed-H1 parity does not certify native100-H1 acquisition, historical broker UTC mapping, durable checkpoint encoding, market data, or live feed/execution parity.

Private authenticated DEMO fixture tests only; no financial run, Pine/reference/database edit, evaluation-account order/API, Live activation, installation, Telegram, subagent, or model selection. The report remains local in the intentionally ignored `.superpowers` directory.

Fix commit: `91ffb3fe84e74622517269ae66fdd6482ab58e1c` — `fix: preserve H1 UTC continuity and unavailable warmup ATR`. Exactly6 scoped files committed; post-commit tracked worktree clean.
