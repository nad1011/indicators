# Task 10 implementation report

Base: `6adc87967e90e98a474394fb4647227edc86b9e3`. Task9 approval and 74/0 native proof read. Scope is the named broker/risk/readiness/daily interfaces, fixture broker/native risk cases and minimal typed/schema/runner validation wiring. No Task11 execution tests or account orders.

## Durable milestones

- Read brief first, then handoff/global/shared contracts and the focused approved specification section7. Read implementer prompt, TDD (including test-quality reference), verification-before-completion. No subagents; no model selection changes.
- Preserve current strategy, frozen Python/reference/Pine/databases, original checkout changes and reviewed Task9 state fields/codecs. Use typed injected clock/calendar/ledger/official evidence, never network acquisition or timestamp-only renewal. Production adapter stays disarmed; ordinary fixture testing never enables it.
- Native RED/GREEN, exact commands, current source proof, default regression, self-review and commit will be appended below as executed. No completion claim is made by this initial milestone.

## Initial native RED

`& .\scripts\test_az03_mql5.ps1 -Suite risk -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task10-risk-red.txt`

First compile identified reserved MQL keyword `input` in the new contract scaffolding; renamed it `inputs`, then reran the same command. This compile correction is not the RED claim. Genuine native RED nonce `95872f170e364027bf99e7bda0fc4975`: compiler0 errors/0 warnings, native summary37assertions/14failures. Named failures include50point volume/price-risk/additional84costs,109point floor, explicit BUY/SELL enums, nondecimalstep, valid admission, aggregate manual admissions, management without daily, flat-midnight ledger and official exposure evidence. The runner correctly rejects failed native evidence (exit1). All artifacts and actual assertion journal are retained under that nonce; no account order adapter was instantiated/enabled.

## Second RED and first GREEN milestone

The same guarded native command with output `.tmp\task10-risk-prefix-red.txt` produced nonce `ff96017fa1e24a0caab67a012fa8f033`: **62assertions/3failures**, compiler0/0. Expected failed behaviors: `failed_fresh_native_quote_is_explicit_error`, `mutated_price_risk_proof_denies`, `native_history_prefix_automatically_extends_without_external_current_hash`. Fixed by an explicit fresh Quote call, complete sized-plan digest and production-used ledger-prefix validator. An intermediate37-case run found one fixture snapshot needed resealing after its intentional balance change; this was corrected without weakening immutable snapshot checks.

`& .\scripts\test_az03_mql5.ps1 -Suite risk -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task10-risk-green2.txt` returned **62/0**, compiler0errors/0warnings, `accepted:true`, nonce `76fe6d10d9b449679196445c0fea57f9`. This is an intermediate proof; schema/types wiring changes follow and final current-source proof is still required.

Controller ruled the authoritative Summer rule is **0.97*max(exact starting balance,exact starting equity)** (`docs/az03-mt5-bot.md:179-181`); implementation/tests use it. Only exact official B/E is supported, with no inferred remaining-loss upper-bound path or invented measured midnight equity. Controller also approved trusted complete PREFIX acquisition: an injected initial/previous ledger anchor is retained unchanged; native History acquires two identical checked captures through a fixed inclusive server-second cutoff, validates unchanged prefix and rechecks account/tickets/quotes/economics against its last immutable Snapshot. New full digests are acquired automatically, never demanded externally at every cutoff. Daily then reconciles all cash and current position identifiers. Integration owns persistence/trust upgrades; HistorySelect success alone never creates completeness.

Python native-observation validator test was observed RED with missing `validate_risk_cases`, then GREEN1/1 with integration skip. New real wire records were observed RED (`undeclared record kind`) before schema extension. Focused schema/contracts/state run reached50passed/3skipped with one failure: the existing type parser rejects `ulong` even outside the state root. New execution uptime fields are being represented as signed64 `long`; no saved state-root member has changed and no codec/inventory/oracle regeneration is planned.

## Final focused correction before freeze

After signed64 uptime fields and native wire schemas, focused `pytest -q tests/test_az03_native_risk.py tests/test_az03_native_contracts.py tests/test_az03_native_state.py` returned **51passed/3skipped0.78s**. Existing independent full-state bytes, inventory and generated codec remain exact without modification.

Added the required complete deposits/withdrawals/fees/swaps reconciliation, cutoff/account mismatches, stale quote/NULL economics and owned BE improvement with no daily baseline. The native command with output `.tmp\task10-risk-lineage-red.txt` produced genuine RED nonce `a5106ad94f4d4c37bd443e735905352b`: **73assertions/1failure**, compiler0/0. The named failure `same_direction_close_is_invalid_native_lineage` showed that a close with the same direction as its opening was incorrectly accepted by the ledger. Daily reconstruction now retains each identifier's original direction and validates every open/close plus the current native identifier direction. Native totals/property reads explicitly inspect error results; failures cannot become empty valid inventory. This is the last named correctness change before self-review/freeze, not an expansion to other task suites or account actions.

## Self-review and source freeze

Self-review covered native BUY/SELL mapping, min/max/step/directional volume-limit flooring, price-risk vs separate reserves, current liquidation-to-stop calculations, all manual/bot positions, native account vs per-ticket margin maximum, accrued-swap exclusion, fixed2.25 target/outward tick rounding, original stop immutability and original regional policy. It also covered disarmed Tester-inaccessible production API, failed-read outputs, exact prefix retention, inclusive server-second/deal-millisecond semantics, complete cash/identifier/direction reconciliation, official midnight evidence and per-capability input/clock/calendar/ownership/reconciliation guards. New signed uptime observations must be positive; source policy allocation errors and spread mismatches fail closed.

One concrete schema issue was found: the existing offline validator applies object `required` only with explicit `type:object`. The new optional-native-bundle condition originally lacked that type. Added a regression test and observed **RED: DID NOT RAISE ValueError** for a partial native snapshot, then added explicit object types/properties to those new condition branches only. Final scoped command `pytest -q tests/test_az03_native_risk.py tests/test_az03_native_contracts.py tests/test_az03_native_state.py tests/test_az03_native_runner.py` returned **58passed/5skipped2.74s**. `ruff check src/az03_native/fixtures.py tests/test_az03_native_risk.py` and `git diff --check` passed. Initial Ruff two style findings were corrected. No existing validator/legacy strategy was weakened.

Implementation source is now frozen for final native73-case proof and one default full regression. No old native suite/Task8 replay will be rerun without a concrete changed-contract reason.

## Final verification

Final native command, after the source freeze:

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite risk -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task10-risk-final.txt
```

Actual output: `accepted:true`; **73assertions/0failures**, compiler **0errors/0warnings**, nonce **037f1f021c9a428f99359348f1b7ac3d**. Provenance `.tmp/az03-native-tests/037f1f021c9a428f99359348f1b7ac3d/provenance.json` retains the actual native summary, compiler log/binary, invocation journal, complete compiled inputs and runtime/compiler binary snapshots. The summary observes **2.00lots/100.00USD price risk/84.00USD separate reserve** and **0.91lots for109points**. The complete current49-file native source closure was independently revalidated with `validate_native_evidence`, using this nonce and its invocation start timestamp; `.tmp/task10-final-proof.json` records **acceptedtrue,failed0,case_count73,compile0/0,source_count49,remaining_private_agent_count0**. An initial ancillary proof command omitted `PYTHONPATH` and failed to import the offline validator; adding the documented `PYTHONPATH` produced this accepted result without changing source or invoking MT5 again. Controller separately validated the same current proof in `.tmp/task10-controller-proof.json`.

One default full regression, after the freeze:

```powershell
$env:PYTHONPATH='src;tests;scripts'
Remove-Item Env:AZ03_NATIVE_INTEGRATION -ErrorAction SilentlyContinue
Remove-Item Env:AZ03_REPLAY_INTEGRATION -ErrorAction SilentlyContinue
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m pytest -q *> .tmp\task10-full-regression.txt
```

Actual result: **2048passed/16skipped41.35s,exit0**. No failure or warning was reported. Opt-in native gates remain skipped in ordinary pytest; the separate risk invocation above supplies fresh native proof. No broad retry, old native suite, Task8 replay or legacy web edit was performed. The earlier Task9 observed Win10053 failures remain historical evidence; this result does not identify or claim to fix their cause.

Final scoped hygiene commands:

```powershell
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m ruff check src/az03_native/fixtures.py tests/test_az03_native_risk.py
git diff --check
```

Both passed. The final native signed-time comparison warnings encountered during prefreeze compilation were corrected; the final compiler0/0 evidence above is warning-free. Source remained unchanged through final proof, default regression and commit preparation.

## Delivered behavior and files

- `Broker.mqh`: exact `IAZBroker` interface; sole production `CAZNativeBroker` boundary; bound connected USD hedge/NAS100/magic; checked native snapshots, quotes, explicit BUY/SELL `OrderCalcProfit`/`OrderCalcMargin`, native request/check/send/history methods. Production adapter is disarmed with no Task10 arming method and cannot configure in Tester. Read failures clear outputs and return explicit errors; coherent captures are bounded to two reads and disagreements wait.
- `Risk.mqh`: floors native min/max/nondecimal-step/directional-volume-limit sizes against100USD PRICE loss. Costs/future financing/deviation remain extra reserves, verified against current per-symbol economics. Stops are never moved for volume. Plans freeze original setup/quote/snapshot/economics/money by digest. Admission sums current executable liquidation-to-active-stop exposure, every future reserve and every ticket margin, using conservative balance/equity and max(native account margin,sum native ticket margins). Accrued swap is not reserved twice. Pending/unknown/unprotected/unsupported exposure denies entries. No numeric position cap was introduced;32positions and last-ticket margins are exercised. Original regional locks and fixed2.25TP semantics remain.
- `Readiness.mqh`: independently checks binding, immutable snapshot/full state identity, source input freshness/stability, explicit broker/dated NY mapping rows, calendar coverage/events, ownership generation, reconciliation/ticket identities and unresolved intents. Entry additionally requires current economics/daily baseline. Timestamp-only renewal cannot replace any missing payload. Missing/expired daily evidence does not block independently guarded eligible owned BE; Observe and unresolved ownership/amendments still block amendments.
- `DailyLimits.mqh`: exact server-day midnight separate from mapped New York source days and synthetic replay clocks. Complete trusted-prefix/native interval/cash/deal-position identifier and direction reconciliation, including deposits/withdrawals/fees/swaps. Flat NOW cannot prove flat midnight. Any boundary exposure requires exact same-account/day official The5ers B/E evidence, even while online. Floor is0.97*max(exact starting balance,exact starting equity); total floor90000 and buffer200 are fixed. Missing/expired/foreign/unreconciled daily evidence blocks entries.
- `FakeBroker.mqh`, `RiskCases.mqh`: fixture-only conversion/read failures and73native assertions, including the specified monetary examples, both directions, volume rules, manual/account aggregation, native-prefix acquisition, cash/lineage mismatches, official rules, independently guarded BE and disarmed production adapter boundary.
- Minimal integration: `Types.mqh`, `contracts/az03-native-v1.schema.json`, `AZ03Harness.mq5`, `suites.json`, `test_az03_mql5.ps1`, `src/az03_native/fixtures.py`, `tests/test_az03_native_risk.py`. Three new wire roots (`broker_history`,`daily_limit`,`readiness`) and complete typed supporting evidence. Legacy wire forms remain readable; partial native bundles are rejected and runtime permission requires complete native evidence. Existing `AZState` root, generated state codec, independent oracle/inventory and reviewed fixtures were unchanged and passed.

## Limits and scope

Native proof executes the real MQL risk/daily/readiness algorithms with `IAZBroker` fixtures. It compiles and exercises the disabled production boundary, but **does not query a broker account/history or invoke production OrderCalcProfit/Margin/OrderCheck/OrderSend end-to-end**. That runtime/execution integration remains later-task validation; no claim of broker executability, fill behavior or exact boundary sampling is made. The trusted initial/previous complete ledger prefix must come from independently established/cutover/persisted evidence. Native history extends it automatically; persistence of a newly validated anchor belongs to integration. Native HistorySelect is provider synchronization evidence, not independent market/account-history truth. Missing/changed/rotated prefix, unsupported reversal/close-by/unknown cash types, record/property errors and capture/snapshot disagreement all fail closed.

Only exact official starting B/E evidence is supported here. An official remaining-loss inference would need to preserve its distinct conservative upper-bound origin; it is not silently labeled exact equity. Clock/calendar network acquisition belongs to the later native service task; this implementation consumes typed injected proofs and includes no WebRequest or blanket verified shortcut. Calendar/clock/current cost proof expiry remains a real prerequisite. Future swap/deviation reserves are explicit conservative policies, not historical broker certification or a permanent42USD/lot constant.

No original Python/reference strategy, pure MQL strategy, Pine, database, research/account replay, evaluation account, user terminal/bot controls, account test orders, deployment or Live activation was changed or used. There were no subagents/reviewers. The controller performs independent review after this report. No unresolved implementation defect was found in the final self-review; the runtime limits above remain explicit release prerequisites.

Implementation commit: **53a22ddbe66cb7b9da42c2cf700c8e5075ef8dd9** (`feat: add native price-risk sizing and aggregate account guards`). Exactly13named task files committed; `git diff --cached --check` passed before commit, and postcommit `git status --short` was empty. No `git add .` was used. This local report/evidence stays outside the implementation commit, matching the prior handoff convention. Status **DONE** for Task10, ready for the controller's independent review, with the explicit later-task runtime/release prerequisites above.

## Review fix round1 — durable progress

Read the complete Task10 review, original brief/handoff and receiving-code-review skill. Verified I1/I2/I3 and minor4 against current source. Controller approved a narrow protected injected-read seam into the actual production capture-pair producer; no public arming capability or native account reads are introduced. Raw inventory will remain complete with per-position quote/spec/valuation errors, while entry policy/valuation readiness is separate from target-specific owned BE prerequisites. No `AZState` closure changes are required.

I2 focused TDD: `$env:PYTHONPATH='src;tests;scripts'; & 'C:/Dev/indicators/.venv/Scripts/python.exe' -m pytest -q tests/test_az03_native_risk.py -k any_native_bundle *> .tmp\task10-fix1-bundles-red.txt` produced **27failed/4passed/3deselected0.27s**. Every declared new field is a separate trigger case; nonempty nested economics/position/order values are included, and each wholly legacy and complete native form is also validated. Changed only the new bundle conditions to `anyOf` over every member's required-presence branch. The same command with `.tmp\task10-fix1-bundles-green.txt` then passed all31trigger cases. Native producer I1/I3 and exact cash-reconciliation M4 RED/GREEN follow below.

### Shared native producer RED/GREEN

`& .\scripts\test_az03_mql5.ps1 -Suite risk -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json *> .tmp\task10-fix1-native-red.txt` compiled0errors/0warnings and produced genuine **RED110assertions/27failures**, nonce **943a7156b5a240f3b700de12491ac32a**. The shared production capture pair was already behind injected raw reads, while the old unconditional valuation behavior remained. Failures covered lost raw inventory/BE under expired fee/swap policy, native margin failure, unsupported or unprotected manual exposure, unrelated quote failure, entry-only tick-value failure, missing native4802 integer-error detail, and M4's exact `daily_cash_mismatch` assertions (which initially still reached `snapshot_invalid`). The protected seam did not enable Configure/Check/Send or read any native account/history.

Implemented I1: Snapshot now separates complete raw account/ticket/identifier/SL/TP/volume inventory from `entry_ready` plus `entry_error`; positions retain independent `quote_ready`,`spec_ready`,`valuation_ready` and their explicit errors. All status/error/spec fields participate in the immutable digest. Raw inventory acquisition failure still returns false with cleared output and explicit error. Expired/unavailable entry economics or valuation returns complete raw inventory with entry denied, never a zero-risk substitute. `AZSize` and `AZAdmission` require `AZEntrySnapshotValid`; denial is `entry_snapshot_unready` with the underlying evidence retained in Snapshot. Owned stop improvement checks that target's bound/fresh executable quote and current tick/point/digits independently of fee/swap/lot/margin conversion. Original entry/SL/ATR, active protection, ownership, source data/time/calendar/news, reconciliation and unresolved-amendment/Observe guards remain required. No new state persistence or execution permission was introduced.

Implemented I3: checked `Integer` wrapper calls the protected raw integer read seam and returns `broker_symbol_integer` with symbol, property key and the native code on failure. The actual shared producer test injects4802 and observes it in the target's `spec_error`; it is not a FakeBroker prebuilt result. Implemented M4: reseal each changed balance before reconciliation, preserve the ledger, assert exact `daily_cash_mismatch` for both deposit and withdrawal; restore/reseal before the following fee case.

Same native command with output `.tmp\task10-fix1-native-green1.txt` returned **GREEN110assertions/0failures,compiler0/0,acceptedtrue**, nonce **a25fd97939b246d8abf4e539f15f06c9**. Its immutable retained provenance/summary/actual journal/compiled closure is under `.tmp/az03-native-tests/a25fd97939b246d8abf4e539f15f06c9/`. The110 total comprise prior73 plus37 shared-producer assertions. Mode0 retains a healthy complete raw account and ready entry valuations; modes1/2/3/4/5/9 retain every real fixture ticket and block entries while permitting the eligible owned BE. Underlying entry evidence respectively records `broker_economics` (expired policy), `broker_margin` (4756), `broker_economics` (unsupported foreign costs), `broker_exposure` (unprotected manual stop), `broker_quote` (4302), and `broker_symbol` (entry tick-value4303). Modes6/7 retain raw inventory but block that target for missing management spec/quote; mode6 asserts `broker_symbol_integer` with4802, mode7 preserves quote failure. Mode8 cannot read raw inventory and returns false/`broker_positions`4701 with `complete=false`. These are injected boundary failures exercising the same producer used by native Snapshot, not real broker calls or production certification.

Focused `pytest -q tests/test_az03_native_risk.py tests/test_az03_native_contracts.py tests/test_az03_native_state.py` returned **86passed/3skipped0.95s**. I2 now includes all35triggers after the four actual raw/entry component fields were added; nested/sibling additions and truly legacy nested plan costs are covered. All old independent state codec/member/oracle checks pass without modifying `AZState`, codecs, inventory or reviewed state fixtures. Schema retains original CRLF formatting/order outside the four conditions and actual new evidence fields; there is no whole-file reindent. Source is frozen after focused self-review; no broad full suite, old native suite or Task8 replay is being repeated.

### Final fix verification and commit

```powershell
$env:PYTHONPATH='src;tests;scripts'
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m pytest -q tests/test_az03_native_risk.py tests/test_az03_native_contracts.py tests/test_az03_native_state.py tests/test_az03_native_runner.py *> .tmp\task10-fix1-scoped-final.txt
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m ruff check tests/test_az03_native_risk.py
git diff --check
```

Actual final result: **92passed/5skipped2.68s,exit0**; Ruff and diff checks passed. The three newly introduced long Python lines were wrapped before this final check. Only Python test formatting/explicit nested-cost coverage followed the110/0 native run; native source stayed frozen. After commit, the existing `validate_native_evidence` was called against current49-file sources and retained nonce `a25fd97939b246d8abf4e539f15f06c9`, using its recorded start-minus1second freshness floor. `.tmp/task10-fix1-final-proof.json` reports **acceptedtrue,110/0,compiler0/0,source_count49,remaining_private_agent_count0**. No additional MT5 invocation or broad full regression was performed.

Fix commit **3c0837c6ebe16902c416469efa508a6a0a89ad59** (`fix: separate native entry valuation from owned stop guards`), exactly9named files. Cached diff check passed; postcommit status was empty. Original implementation/reference/Pine/databases/user terminals were untouched. No state-root, codec, inventory, independent oracle or protected-runner changes. Review findings I1/I2/I3/M4 are addressed; production API/runtime validation remains Task11. Integration must use **per-target `AZStopImprovementReady`** for an amendment; `AZManagementReady` checks only shared capability prerequisites. Typed injected clock/calendar/official evidence and trusted history-prefix prerequisites remain unchanged. Status **DONE**, ready for scoped independent rereview.

## Review fix round2 ? N1 wire failure representation

Base `3c0837c6ebe16902c416469efa508a6a0a89ad59`. Read the complete fix1 review; I1/I2/I3/M4 remain addressed. Fixed N1 only, in `contracts/az03-native-v1.schema.json` and `tests/test_az03_native_risk.py`. Account quote and per-ticket quote/spec now use canonical JSON `null` only when the matching readiness flag is false and the matching component error has nonempty code and message. False plus populated/stale data is rejected. Ready payloads and standalone quote/spec retain the unchanged strict definitions, including nonempty identifiers/bindings. Outer native bundles remain all-or-none; wholly legacy records remain valid. Original CRLF formatting/order is preserved. No validator/native implementation or generic contracts sampler change was needed.

Normative native-to-wire projection is documented in contextual schema `$comment` fields: select the wire payload by `quote_ready`/`spec_ready`, never by an empty-ID/binding heuristic. False projects the raw native component to JSON `null`; true projects its full strict payload. Native structs and digest contents remain unchanged. No serializer implementation is included in this round. Tests cover existing producer failure modes7/5/6 (account quote, unrelated manual quote and target management spec), matching-error/ready-null/junk/stale rejection, strict ready/standalone validation, and preserved independently ready owned-ticket inventory when an unrelated manual quote fails.

Focused TDD command (same selection for RED/GREEN):

```powershell
$env:PYTHONPATH='src;tests;scripts'
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m pytest -q tests/test_az03_native_risk.py -k 'unavailable_native or component_failure or unrelated_manual or standalone_components' *> .tmp/task10-fix2-red.txt
# After the schema fix, use .tmp/task10-fix2-green.txt for output.
```

Genuine RED: **6failed/18passed/38deselected0.21s**. Old schema rejected all three valid null failure snapshots and the preserved-owned-ticket scenario, while accepting two stale failure payloads. GREEN: **24passed/38deselected0.11s,exit0**. Final scoped regression after Python line wrapping:

```powershell
$env:PYTHONPATH='src;tests;scripts'
Remove-Item Env:AZ03_NATIVE_INTEGRATION -ErrorAction SilentlyContinue
Remove-Item Env:AZ03_REPLAY_INTEGRATION -ErrorAction SilentlyContinue
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m pytest -q tests/test_az03_native_risk.py tests/test_az03_native_contracts.py tests/test_az03_native_state.py tests/test_az03_native_runner.py *> .tmp/task10-fix2-scoped-final.txt
& 'C:/Dev/indicators/.venv/Scripts/python.exe' -m ruff check tests/test_az03_native_risk.py
git diff --check
```

Final result: **116passed/5skipped2.89s,exit0**; Ruff and diff checks passed. Current-source validation of retained native nonce **a25fd97939b246d8abf4e539f15f06c9** used `validate_native_evidence`, suite `risk`, its exact nonce and recorded start-minus1second freshness floor. Latest-risk and immutable provenance were equal. `.tmp/task10-fix2-final-proof.json` records **acceptedtrue,110assertions/0failures,compiler0/0,source_count49,remaining_private_agent_count0**. No MT5 invocation or broad suite was repeated. Native API/runtime evidence remains Task11; target-specific stop-improvement guards, typed independent evidence and trusted history-prefix prerequisites remain unchanged. Original checkout/reference/Pine/databases/user terminals, account/order APIs and execution/Live controls were untouched. Ready for controller scoped independent rereview.

Fix round2 commit: **71a7323b542149f2a18016c75681b1c28ef2f7d7** (`fix: represent unavailable native wire components canonically`). Exactly the two named schema/test files were committed; cached diff check passed and postcommit `git status --short` was empty. Status **DONE** for N1, ready for scoped controller rereview.
