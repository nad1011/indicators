# Task 9 native durable state implementation

Base: a9d970a76903231eb2537ec8138bb858509f9c2c. Requirements read first: task-9-brief.md, task-9-handoff.md, global-constraints.md and shared-contracts.md; current Task8 interfaces/report only. No prior replay or account run repeated. Implementation is confined to this worktree. No orders, account actions, Live, deployment, original checkout/reference/Pine/database/research edits.

## Milestone 1: feature RED and scope

Using test-driven-development and verification-before-completion. Added native `state` suite and Python opt-in observation consumer. Initial feature RED deliberately reports each missing boundary (regions/restart/full-state/faults/ownership/feed handoff) as a failed native assertion, before implementing production code. Command:

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite state -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task9-native-red.txt
```

Actual RED nonce e30581e6a6164746b887d441c5ce2f7e: compiler 0 errors/0 warnings; native case_count7/failed6, exactly the six missing feature boundaries. The ordinary state validator rejected it (`accepted:false`, exit1); no failed run was accepted. Immutable journal/compile/provenance remain under that nonce; native summary is in its exact CommonFiles fixture namespace. Before invocation, read-only process inventory found no terminal64.exe, metatester64.exe, python or pythonw process. No user process stopped or reconfigured. Existing protected-root guards remain unchanged.

Controller permits focused production StateCodec.mqh/BinaryIO.mqh, offline state_codec.py generator, independent member inventory and minimal parser roots parameter preserving default ReplayCodec behavior. Journal owns durability; codec does not confer execution authority.

Controller permits bounded owned StateLockHelper.ps1 with exact nonce/reparse guards to test real Windows CommonFiles exclusion both directions. This will prove the OS cross-process exclusion mechanism, not two connected MT5 terminals end-to-end. Terminal-local CAS and durable orphan/reconciliation refusal remain native acceptance requirements. No additional credentialed terminal/root authorized or needed.

## Milestone 2: core implementation, native tests pending

Added typed full original live setup, durable campaign interval/evidence/entered clock and journal schema/sequence/owner generation. Full AZState codec includes all feed and pure checkpoints, execution arrays, optional payloads, NULL/empty UTF8 and exact signed64/doubles. Static full-member inventory is independently exercised by a Python stdlib byte oracle with nonempty nested sentinel values (27680bytes), separate from the encoder parser. The original five-root ReplayCodec output and interfaces remain unchanged.

Regional predicates preserve campaign-region precedence, inclusive overlap against every live position, evidence reuse refusal after exit, and strict original structure/broken/protected/evidence clocks. Journal core appends payload/checksum, flushes, appends commit marker/sequence, then flushes; Load validates the whole chain before publishing caller state. Ownership holds a real exclusive CommonFiles handle and terminal-global CAS, persists generation and ACTIVE/CLEAN marker with checksum; ACTIVE refuses recovery regardless of heartbeat age. Broker reconciliation remains a fail-closed seam for later tasks. Focused actual disk/fault/contending tests are being wired; none of this paragraph claims native GREEN.

## Milestone 3: actual disk assertions and scoped diagnosis

Focused Python codec coverage: `PYTHONPATH=src;tests;scripts C:/Dev/indicators/.venv/Scripts/python.exe -m pytest -q tests/test_az03_native_state.py tests/test_az03_native_replay.py -k 'codec or full_state'`: 2passed/4deselected0.11s. Fixture five-root codec generation stays exact.

First core compile nonce b844e521e3b24d24b9d75a1ab39de55e rejected with12errors/0warnings: MQL forbids ArrayCopy for object-containing region structs, and `vector` is a reserved MQL type. Replaced with explicit typed assignment and `fixture_bytes`; no runtime proof claimed. Native registry count corrected to actual52.

Core native nonce6a0e734c5e7a45b6b5bf7e62f31cfdcf: compiler0errors/0warnings,52assertions/4failures. Region predicates, independent27680byte sentinel digest, exact full-state disk reopen,6actual disk fault stages, corrupt refusal, feed failed-write/no-ack, pendingcommit/ack/persistack,391lifetime revisions and actual feed Restore passed. Failures: helper final ready file read raced its writer; clean restart rejected temporary global existence, causing two dependent restart checks to fail. Guarded helper result itself proved `helper_refused:true` with actual process19644.

Atomic helper readiness publication fixed the race. Diagnostic nonce2560ee9f43e843e7ba022216997c9391 had52assertions/3failures: both actual cross-process lock directions now pass. Exact native restart error `owner_local_contended`, native4502 proves GlobalVariableTemp reports an existing temporary key even after successful clean release. Corrected to create the key only when absent, then always CAS existing zero. A focused state rerun is pending; failed runs remain rejected. No broad replay/full regression repeated.

Storage behavior: codec budgets each snapshot to64MiB and each UTF8 string to1MiB; these are explicit technical limits, not position policy. Append journal has no lifetime record/event/byte ceiling. Each Load/Commit rereads the complete append chain and therefore grows with history; no speculative compaction added. Disk-full/write/flush/allocation failure fails closed. Task13 timing must assess storage growth; it cannot assume constant-time Load.

## Milestone 4: accepted first GREEN, current scoped hardening

Command `& .\scripts\test_az03_mql5.ps1 -Suite state -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task9-native-core-green.txt` accepted nonce d0cf8b1aef90486ea7f5351808be18bd,52assertions/0failures/compiler0errors0warnings. Exact protected metadata before/after hash abef30b50833c1d998e003a9cfe48608a8e784d08eb37877d39b89e371bfda99; helperPID16880; remaining private agents0. Both Windows CommonFiles cross-process directions passed. Accepted provenance contains immutable state journals and helper result/source snapshot. No two-connected-terminal claim.

Covering Python command `PYTHONPATH=src;tests;scripts C:/Dev/indicators/.venv/Scripts/python.exe -m pytest -q tests/test_az03_native_state.py tests/test_az03_native_contracts.py tests/test_az03_native_runner.py tests/test_az03_native_replay.py`: initially55passed/7skipped2.54s; after named-boundary result validation56passed/7skipped2.44s. Result validator genuine assertion RED `.tmp/task9-result-assertion-red.txt`:1failed/2deselected0.08s, then GREEN1passed/2deselected0.06s. An initial missing-import diagnostic is separately retained in task9-result-red.txt, not counted as the assertion RED. Scoped Ruff now passes.

Journal proves bound committed byte preservation and execution ledger identity, not pure strategy semantic validity. The all-member sentinel is deliberately arbitrary and not an executable checkpoint. Actual component Restore owns feed/pure semantic checks; state tests separately exercise a real CAZFeed restored from its durably saved real checkpoint. Tasks10-13 own broker reconciliation/execution and full integration. No successful codec roundtrip authorizes a trade.

Self-review added current-source native checks for Tester rejecting production/escaping namespaces, a complete checksum-valid foreign journal Load, existing caller cursor preserved on corrupt Load, and bounded element allocation/decoder reuse. Current suite count58; the accepted52assertion run predates these amendments. Pending final focused proof. Controller flagged O(history) steady-state Commit; proposed minimal persistent exclusive journal handle plus cached exact size/tail/sequence, full-chain startup Load and explicit Close. Awaiting ruling; no compaction, rotation or deletion proposed.

## Milestone 5: approved session cursor and genuine native RED/GREEN

Controller approved the narrow session amendment before implementation. Added native assertions for actual external writable-file refusal and duplicate writable session refusal. Command:

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite state -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task9-native-session-red.txt
```

Nonce56e874364e4949299295f4b2aecf99a6:60assertions/3failures/compiler0errors0warnings. The two new writer/session assertions failed against the prior close-after-every-append implementation. One helper readiness read also raced rename-handle release; its independently retained helper result still recorded actual OS refusal. Fixture reader now retries opening/reading the completed signal within a bounded2seconds; it does not change ownership behavior or weaken guards.

Implemented a retained real journal read/write handle with FILE_SHARE_READ only; every other writer and deletion/replacement is denied. Full startup Load verifies the complete chain while this handle remains held. Ordinary Commit checks exact cached file size, previous record start/sequence/generation/digest and commit marker under the same handle. It appends header/payload, flushes, appends commit marker/sequence and flushes again. Only then does it publish the new cursor/cache. Write/flush/tail/size fault poisons the session, preserves committed cursor and forbids retry/ack; Close plus a full Load is needed. Close/destructor releases the journal handle; ownership remains an independent CommonFiles+terminal-global mechanism, with no TTL recovery authority.

Scoped session GREEN command changed only output name to `.tmp\task9-native-session-green.txt`: accepted d348b670bfb94d0085a5bc543a8e2fd5,60assertions/0failures/compiler0errors0warnings. Added actual held-handle size/tail corruption and five poisoned failed-commit retry/cursor assertions to existing six write/flush/marker fault stages. Frozen pre-NULL proof command output `.tmp\task9-native-final.txt`: accepted fa2ed8ed25224d5eaf3b2ff2d17fef80,67assertions/0failures. No original research/Task8 replay repeated.

This supersedes the earlier O(history)-every-Commit note. Startup Load remains O(history); ordinary append checks a constant-size tail plus the bounded current snapshot, with no accumulated record/event ceiling. Append history is retained; no rotation, compaction or deletion was added. Disk growth and startup latency remain Task13 operational assessment items.

## Milestone 6: concrete NULL permission bug and final exact native proof

Before committing, self-review found a concrete MQL semantic issue: default NULL differs from explicit empty. New permission checks using `!= ""` could accept NULL original priority/structure/IDs, even while the binary codec correctly retained NULL. Added seven native cases before fixing the boundary: four NULL original execution evidence cases and three NULL attempt/intent/consumed-evidence IDs.

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite state -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task9-native-null-red.txt
```

Genuine RED nonce456dd98560aa4fc4957f6f33e5b23b14:74assertions/7failures/compiler0errors0warnings, exactly the seven added NULL refusal assertions. Replaced only new execution-boundary emptiness checks with StringLen. The binary codec still preserves NULL/explicit-empty distinction; original pure strategy modules and reviewed ReplayCodec bytes remain unchanged.

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite state -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task9-native-null-green.txt
```

Final accepted native nonce **d4bbc2869f3b4a4f95542f543e3d4b90**: **74assertions/0failures/compiler0errors0warnings**. Runtime5.0.0.6283/compiler5.0.0.6230; helperPID5320; remaining private agents0. Protected installed metadata before/after is identical: abef30b50833c1d998e003a9cfe48608a8e784d08eb37877d39b89e371bfda99. Account/bootstrap/root guards unchanged. Read-only process inventory immediately before the final test found no user terminal/tester; no user process was controlled.

Final evidence retains34state artifacts and9standard artifacts, including actual immutable owner/journal files, helper protocol/result/source snapshot, native summary/journal, compiled inputs and toolchain snapshots. `.tmp/task9-final-source-audit.json` records every current native source hash exactly matching accepted compiled source; every state-artifact hash was rechecked. Fresh read-only evidence verification:

```powershell
$env:PYTHONPATH='src;tests;scripts'
& 'C:/Dev/indicators/.venv/Scripts/python.exe' scripts/export_az03_native_reference.py verify .tmp/az03-native-tests/d4bbc2869f3b4a4f95542f543e3d4b90/provenance.json .
# {"accepted": true}, exit0
```

The fixed full-state inventory has44structs/379members, audited against Types. The test byte oracle uses independent Python struct.pack, populated nested/fixed/dynamic arrays and NULL/empty/UTF8/large signed64 values; expected27680byte digest matches actual native encoding. Symmetric encode/decode equality is additional evidence, not its sole oracle. Actual production file roundtrip preserves full feed/pure checkpoints, two original live setup/tickets, two consumed intervals, attempts, uncertain intents, binding and sequencing. The arbitrary sentinel tests byte fidelity only; it is not claimed executable. Actual CAZFeed Restore separately passed. Pure component semantic Restore and later broker/order reconciliation remain explicit boundaries.

## Final default regression: original failures retained, scoped fixes, one authorized rerun

First default run after the initial source freeze:

```powershell
$env:PYTHONPATH='src;tests;scripts'
Remove-Item Env:AZ03_NATIVE_INTEGRATION -ErrorAction SilentlyContinue
Remove-Item Env:AZ03_REPLAY_INTEGRATION -ErrorAction SilentlyContinue
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m pytest -q *> .tmp\task9-full-regression.txt
```

Actual result: **2041passed/15skipped/4failed45.93s**, exit1. Failures were:

- `tests/test_az03_native_h1.py::test_h1_checkpoint_contract_keeps_exact_lineage_and_rejects_missing_fields`
- `tests/test_az03_native_ifvg.py::test_ifvg_checkpoint_schema_retains_gap_floor_and_rejects_missing_evidence`
- `tests/test_az03_native_timepack.py::test_feed_checkpoint_wire_preserves_original_flags_and_volume_journal`
- `tests/test_az03_mt5_web.py::test_mutations_require_token_and_same_origin[override0]`

The first three prior fixtures supplied partial wire state and lacked newly required full roots/journal metadata. Controller explicitly directed minimal fixture updates preserving the stronger state schema and every nested assertion. A test-only schema-placeholder helper now fills unrelated required sections; it is expressly not executable Restore evidence. No production contract was weakened. The fourth failure was observed localhost `ConnectionAbortedError: [WinError10053]`; its host/writer/root cause is not proven, and legacy web code was not changed.

Authorized scoped correction/check command:

```powershell
$env:PYTHONPATH='src;tests;scripts'
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m pytest -q tests/test_az03_native_h1.py::test_h1_checkpoint_contract_keeps_exact_lineage_and_rejects_missing_fields tests/test_az03_native_ifvg.py::test_ifvg_checkpoint_schema_retains_gap_floor_and_rejects_missing_evidence tests/test_az03_native_timepack.py::test_feed_checkpoint_wire_preserves_original_flags_and_volume_journal 'tests/test_az03_mt5_web.py::test_mutations_require_token_and_same_origin' *> .tmp\task9-regression-scoped-fixes.txt
# 6passed2.13s, exit0 (all three web parameters included)
```

Controller authorized exactly one additional default full run because the first failed and concrete schema/NULL changes followed it. Same default command above, output `.tmp\task9-full-regression-final.txt`: **2044passed/15skipped/1failed40.71s**, exit1. Sole remaining failure is `tests/test_az03_mt5_web.py::test_mutations_require_token_and_same_origin[override2]`, again observed localhost ConnectionAbortedError/WinError10053. All Task9/native schema tests pass. No further broad/web retry or legacy code change followed; the repeated failure is retained for controller triage. This is not an all-green default regression claim.

Final scoped Ruff command:

```powershell
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m ruff check src/az03_native/state_codec.py src/az03_native/replay_codec.py src/az03_native/fixtures.py tests/az03_native_state_vectors.py tests/test_az03_native_state.py tests/test_az03_native_h1.py tests/test_az03_native_ifvg.py tests/test_az03_native_timepack.py
# All checks passed!
git diff --check
# exit0
```

## Final self-review, scope and concerns

Reviewed native file ownership/lifetimes, session invalidation, whole-chain transactional Load, owner generation/sequence lineage, durable feed ack ordering, original campaign/evidence clocks, all live overlaps, nonempty execution evidence, codec member closure and exact default ReplayCodec generation. The two genuine issues found (steady-state full-chain reread and NULL permission checks) received focused native RED/GREEN. Final source is frozen and accepted native source hashes remain exact.

Changed22explicit task files: contracts schema; Harness; Types; Journal/Ownership/Regions/BinaryIO/StateCodec; StateCases/StateVectors/suites; native runner/StateLockHelper; fixtures/replay_codec/state_codec Python; test state oracle/inventory/state test; three existing wire fixture tests. No broad add, source reference/database/Pine/EA strategy behavior edit, research/account/order action or deployment. TP2.25/structural SL/liquidity BE/100USD planned-price-risk rules remain untouched; sizing is outside Task9.

Status **DONE_WITH_CONCERNS**, ready for controller independent review. Concerns/limits: final default suite has the one retained observed localhost failure above; startup journal validation grows with complete retained history; per-snapshot64MiB/string1MiB are explicit technical budgets; real Windows cross-process exclusion was proven, not two connected MT5 terminals end-to-end. ACTIVE/corrupt/foreign owner state remains fail-closed for broker reconciliation in Tasks10-11; no recovery permission was fabricated. FileFlush and native fault injection are actual MQL/disk evidence, not a hardware power-loss experiment. Pure semantic Restore/production execution release evidence remains for later tasks.

Implementation commit: **6adc879** (`feat: persist native multi-position state and structural locks`),22explicit named files only. `git diff --cached --check` passed immediately before commit; `git status --short` is empty afterwards. The accepted final provenance was reverified against the committed current sources and again returned `accepted:true`, exit0. Report/evidence remain local handoff artifacts, outside the implementation commit.
