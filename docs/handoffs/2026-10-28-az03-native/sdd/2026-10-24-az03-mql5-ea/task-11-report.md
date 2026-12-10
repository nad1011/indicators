# Task 11 implementation evidence

Base: `71a7323b542149f2a18016c75681b1c28ef2f7d7`; worktree `C:/Dev/indicators/.worktrees/az03-native` only. Controller owns independent review. No account orders, user terminal controls, research or deployment.

## Decisions and implementation

- Controller approved `CAZMutableState` class holder in Execution.mqh, preserving shared mutable AZState semantics without an unsupported MQL struct pointer. Transactions stage copied state, commit+Stamp then publish to holder.
- Controller approved narrowly scoped execution-stage readiness arguments, binding the current Enter stack token to exact prepared entry, saved plan digest, owner generation and postcommit sequence. Generic paths default empty and still block unresolved intents. Restart never reconstructs token.
- Preserve immutable saved plan; post-save Snapshot+Size and final post-Check capture/native conversions must agree. Only snapshot observation uptime (`observed_msc`) is excluded from material comparison; server/quote clocks and all executable prices, account/margin/orders/positions/spec/policy fields stay exact. Clock/calendar/feed evidence is never timestamp-renewed.
- Ordinary CAZNativeBroker execution stays off. Separate compile/run `execution_tester` capability checks MQL_TESTER, custom nonce symbol, approved private demo/root, forbidden evaluation mismatch and immutable CommonFiles `AZ03-Test/<nonce>/execution-capability.txt` hash. Connected bootstrap only creates nonce custom-symbol fixtures; orders run inside simulation.
- Add exact native order/deal identity, stable position identifiers, saved plan/risk and SLTP request fields; full AZState codec + separately hand-extended inventory + independent stdlib byte oracle regenerated. Strategy ReplayCodec unchanged.
- Per-target AZStopImprovementReady governs stop amendments, including raw entry-unready snapshots. Task12 strategy/adoption stays deferred.

## Recorded TDD / native milestones

All run directories are `.tmp/az03-native-tests/<nonce>/`; compile logs, binaries, source closure and private journals retained. Counts below are actual native assertions, including rejected runs, not registry assumptions.

- `4289a867aaf94be7ab700ac9030d9f98`: initial execution RED34/11, compiler0/0. Original registry39 caused additional evidence rejection; original artifacts unchanged.
- `2380234db11c49a690c8cdbe9938b8c6`: accepted execution GREEN34/0, compiler0/0.
- `db48f9c5c90c4044b0e7187f0fd01ca1`: expanded77/1. Fake Send erroneously overwrote second native order result701; corrected fixture, preserving failure.
- `824fdb68c82d4fd7951da7ad6e1dfe7b`: execution_tester RED2/1, compiler0/0, guard stub and zero API calls.
- `ea5d7ad86bc9435a8dc3af07cb2e9cf2`: tester8/3. Actual Profit/Margin succeeded; custom symbol lacked explicit SL/TP order mode, genuine OrderCheck/Send rejected InvalidStops. Explicit custom-only spec corrected.
- `7147973aeefd495db9082589fd8c7fd9`: tester9/1. Actual OrderCheck returned true/retcode0. Fixture expectation required10009; changed to true AND0or10009. False Check still rejects.
- `614d0a0e493048839b81a31b17a965ef`: accepted tester GREEN21/0 compiler0/0. Actual Profit/Margin/Check/Send,8 calls,2 protected FOK simulated entries and native SL/TP exits.
- `1de99978048b4118a6b663ed18712452`: adversarial execution RED103/2 compiler0/0, missing retained order history and unexplained stop change correctly exposed.
- `2999a8b08cb7402bb828a48fe81e3ced`: no-summary runtime failure. New guard used NULL!=empty as presence, falsely treating a new position as previously tracked; dependent test indexed missing position. Exact optional-ID checks corrected to StringLen>0; follow-on indexing guarded. Compile0/0 and rejected-native-journal.log retained.
- `3b5879dd5af8496f95307513851042a7`: accepted execution GREEN110/0 compiler0/0. Includes disk intent-before-send, new-object/disk unknown restart/no resend, account/margin/order/conversion changes, protected FOK, partial fills/exits, duplicate reconciliation, ticket rotation, two disjoint fills/headroom, actual-fill outward2.25TP/price-risk overrun, foreign/manual/binding rejection and raw-entry-unready guarded BE.
- Python guard RED1 then GREEN; execution schema RED2 then GREEN. Latest focused `tests/test_az03_native_execution.py tests/test_az03_native_state.py tests/test_az03_native_risk.py tests/test_az03_native_contracts.py`:114passed4skipped1.35s.

## Remaining before handoff

Finish adversarial callbacks/events and independently reconstructed raw tick provenance validation, focused self-review, restore existing-file newline conventions, fresh frozen native execution/execution_tester/state/risk proofs, scoped tests/Ruff, final default full suite ONCE, frozen-reference/database checks, named-file commit and final report. Earlier native GREEN evidence predates these remaining edits.

## Additional integration findings (in progress)

- `a0ed95fb9e6f4ee28b7d54a0243c94bf` native126/3 RED exposed missing once-only durable fill/partial-exit/full-exit events. Added transactional event publication.
- `b4e32861c57b4271abdf16bd49873e03` native127/1 RED exposed consumed-region receipt-time error; now maps earliest proven native fill epoch through supplied clock before consuming, preserving original structure clocks.
- Controller approved minimal single-loop `AZLedgerCoherent` extraction from DailyLimits and `AZSizeFromSnapshot` extraction from Risk. Existing AZSize remains acquisition wrapper. AZDailyLimit gains source_id/official provenance outside AZState closure; entries refresh only actual ledger references, preserving original verified baseline/source/method/expiry. Unrelated account/manual cash-volume mismatches remain entry-only blockers; owned BE still requires fresh owned lineage/protection.
- `9de8bdb0d04a44c2aa6c26c304bcdf50` native138/5 RED: cash/manual-volume gaps and refreshed-uptime hidden Snapshot mismatch. `ea9102f0bb7e4902adb4871d2c8dbcd5` accepted GREEN138/0 compiler0/0 fixes all. Snapshot comparison still excludes only observed_msc.
- `d2fd0c2536864d1d89628733431ec763` native139/2 RED exposed Amend lacking fresh owned native history; public amendment now reconciles exact owned native lineage before per-target stop-improvement proof. No unrelated cash/baseline BE gate added.
- Controller required actual native Snapshot/History producer proof and preferred real CAZExecutor integration. Tester-only guarded ledger configuration added, with immutable known-flat100000 deposit anchor and distinct direct9401/executor9402 magics. Ordinary lanes stay disarmed/NAS100 constraints unchanged.
- `50ed97e315ce4840aa0f8c0063bba412` native9/2 RED: MT5 shifted Dec31 request toJan1 because fixture data beganDec31. Authorized execution_tester-only Dec30 synthetic warmup (same4320M1/17280ticks), independent stdlib tick oracle/date/model manifest updated; ordinary fixture remainsDec31. No production clock claim.
- `95f823fe254f44598be6e964f4eaf724` native45/2 and `5d27403d4f3d474ba87dc44487207cdc` native46/3, compiler0/0: actual Dec31 deposit1/100000, hedge mode2, flat no-request phase, raw Snapshot/anchored History and simulated SL/TP exits confirmed. Second synchronous fill appears in raw live positions before HistorySelect publishes its deal; same cutoff dual capture is insufficient financial completeness. Keep waiting/deny new entry until subsequent callback produces complete cash/volume proof. First direct midnight entry also correctly required official baseline; fixture now trades strictly after Jan1midnight, preserving conservative rule.
- Native executor reached sizing and returned size_conversion; exact CalcProfit argument/result diagnostics are pending. No conversion algorithm changed without evidence. Third native position remains unproved until this is resolved and final native test passes.
- Full default suite has NOT yet run in Task11. Current final verification/commit remains pending.


## Final verification and handoff

The earlier in-progress notes above are historical. Task11 implementation and final verification are complete; controller independent review follows the named-file commit.

- Actual native minlot failure diagnosed in `ffb60cf698914676ae0b56ca436031eb`: custom min setter returned false/error5308 because default max was still1e-8; max/step setters succeeded. Bootstrap now sets max before min, checks all results/native errors and exact properties. No sizing or margin algorithm was changed. Raw/captured min.01/max100/step.01/contract100/tick.01/CFDmode2 are bound to retained bootstrap provenance and immutable runner capability.
- Correctly provisioned native tight structure reaches the genuine aggregate_margin_headroom denial; retained as an explicit control. Separately predeclared feasible test structure uses2price units/ATR.5 before setup construction, with no saved-plan mutation. The prior `7eb7bcc8b6b54b6699e35b7fd24915da` pretester rejection was a wrong expected CFD enum3; retained native bootstrap shows2. No guard was relaxed.
- `6fc8b27827df47af9d364aeb93281470` functional57/0 remained unaccepted due obsolete registry/summary expectations. Final tester asserts pending preservation once at completion; callback count does not change assertion count. Immediate missing-deal raw inventory waits, and subsequent complete cash/volume proof precedes progress. No entry is replayed or source deadline extended.

Frozen final native proofs, all accepted against the same current51-file source closure, compiler0errors/0warnings, protected metadata unchanged and0remaining private agents:

| Suite | Nonce | Assertions/failures |
|---|---|---|
| execution | `a10f8ec1aecd45bbbd2d438e42ae1614` |139/0|
| execution_tester | `f2c7f65bcea14be086c2a4d3d5dabb2f` |58/0|
| state | `de440eb896494c248df5c8f98363ad81` |75/0|
| risk | `f7675f29bfb54a0eb3955ef34c372bed` |110/0|

The native tester proves8direct API calls,2protected simulated fills with native SL/TP exits,8raw Snapshot/7anchored History probes, actual hedge mode2,1observed missing-history wait, retained native margin denial, and one successful CAZExecutor Enter plus next-tick Reconcile. Exact order/ticket/stable identifiers,1attempt/1consumed region/1opened event and98.98USD saved native PRICE risk are preserved. Native costs are a separately declared zero-cost fixture. The third protected executor position remains open when simulation stops; its eventual exit is not claimed. Clock/feed/calendar inputs are injected execution fixtures, not production strategy/feed/time certification.

Final focused Python:121passed/6skipped3.32s. Scoped Ruff and `git diff --check` passed. Default full pytest ran ONCE: **2111passed/17skipped45.11s,exit0**, no failures (`.tmp/task11-default-full-once.log`). All four immutable native artifacts revalidate against current sources in `.tmp/task11-final-native-proof.json`; controller separately verified `.tmp/task11-controller-proofs.json`. No old replay/native suite was rerun.

Newly persisted execution fields pass independent full-member inventory/stdlib byte oracle and fresh-object/disk recovery with literal assertions. ReplayCodec remains byte-identical to HEAD. Existing schema/registry/generated files retain HEAD newline conventions; hand-written native files retain LF.

Read-only integrity: frozen121/121 exact; worktree120/121 matches older frozen manifest, with authorized native runner difference. Original checkout has outside-worktree differences from that older manifest at runner and indicators `__init__.py`/`fvg.py`/`strategies.py`; origin/timing unverified, preserved without writes/resets/stash. Original recent DB remains hash5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9. WAL/SHM are present; only current hashes/presence are recorded, not an unsupported unchanged claim (`.tmp/task11-current-database-files.json`).

No account orders, Live activation, user-terminal controls, source-reference/Pine/database/research changes, services or network delivery. Ordinary native adapter stays disarmed; actual sends are only in explicitly guarded tester/custom-symbol simulation. Production trusted-anchor/clock/calendar/economics/cutover prerequisites remain for later integration; Task12 owns BE strategy/adoption.

Implementation commit: **cb7da474047251d0853cd454513aa25afd90e796** (`feat: execute and reconcile native multi-position AZ03 orders`), exactly17named files. Postcommit working tree is clean. All four accepted native proofs revalidate against committed51-file source bytes (`.tmp/task11-postcommit-proof.json`); no tests/native runs repeated. Status **DONE**, ready for controller independent review.


## Fix round1/5: both Important findings

Base `cb7da474047251d0853cd454513aa25afd90e796`. Both findings in task-11-review.md were verified against the existing code before implementation. No subagents, account requests, terminal controls, research, Live or services/outbox work.

1. Expected SL/TP now comes only from the saved original request or exact confirmed durable SLTP amendments. An unexplained first-capture SL/TP change, or later TP change after a confirmed actual-fill correction, creates a durable `protection_conflict/unknown` intent. It retains expected requestedSL/TP, actual observedSL/TP, native ticket/stable identifier/order, observation time and snapshot digest. Proven fill/attempt/region and its committed event survive; trusted current_stop is not replaced by the unexplained stop. The blocker denies further entry/management and survives a fresh journal/object restart. Explicit Reconcile clears it only on exact restored expected protection. No overwrite/close/naked/partial-close fallback is issued. Legitimate original-target-to-actual-fill outward2.25TP correction remains covered.
2. Newly proven native order/deal evidence now produces the opened and fully closed transitions even if no live position was ever captured. Stable distinct event IDs and existing durable entry.position_id/last_event_id markers prevent duplicate publication across out-of-order callbacks and disk restart. Events publish only after the whole state commit succeeds; failed pre-write commit leaves the original intent and no public event, then fresh recovery regenerates both. Event money is native opening cash and cumulative native position cash for close/volume; saved price risk remains separately in owned state. Event times come from mapped actual deal clocks, preserving native millisecond time, exact order/stable-position/deal IDs and reason.

History alone does not prove a never-observed position ticket. Such events explicitly use ticket_basis=order with the actual native triggering order ticket and a separate position_id; captured positions retain ticket_basis=position. Neither form creates an amendable position from an event. New event fields are outside AZState and preserve legacy wire encoding. Three intent fields (observed_sl, observed_tp, snapshot_digest) required full codec/inventory/oracle regeneration and literal disk checks. Independent inventory remains46structs,16intent fields; stdlib oracle34,238bytes SHA256d2f43903364ca548b8b4e663a6d30f41a97fe27a82f74f3280c569db162845e2. ReplayCodec stays unchanged.

TDD evidence (all rejected artifacts preserved): wire RED2failed/5passed/1skip for absent execution-event bundle/protection proof; state-inventory RED1failed before regeneration. Native initial RED `a031a136419a48f9abc4729dc55ec1d2`173/11 and `403e321e33e64ee0bd7ef2afc78a10d3`175/12 also exposed new fixture clock/fault setup mistakes: corrected server-vs-source-UTC history clocks and used clean pre-write rejection for recoverable publication failure. Journal partial/corrupt-write refusal was not weakened. Valid behavioral RED `6fed9add36a14aa9a99cf57f94f969e1`175/10 proves both findings; first functional GREEN `3c5c91f7e64048d9bb60ecc83c8da35c`191/0 remained unaccepted against old139registry. Final controls add committed quarantine-event and fresh-disk missed-event checks, yielding197assertions.

Actual focused command, PYTHONPATH=src;tests;scripts:

```
C:/Dev/indicators/.venv/Scripts/python.exe -m pytest tests/test_az03_native_execution.py tests/test_az03_native_state.py tests/test_az03_native_risk.py tests/test_az03_native_contracts.py tests/test_az03_native_runner.py -q
123 passed, 6 skipped in 3.16s
```

Raw output `.tmp/task11-fix1-focused-final2.log`. The intermediate focused run retained122passed/6skipped/1failed: generic all-fields fixture used short string1 for new SHA256 snapshot digest; its literal fixture now supplies64hex characters. Digest grammar was preserved, with added malformed-digest denial controls. Scoped Ruff for the two changed Python tests and git diff --check passed. All12changed files retain HEAD newline conventions. No full-suite or old replay repeat was performed; the earlier2111passed full result remains historical base evidence.

Fresh native commands used `./scripts/test_az03_mql5.ps1 -Suite <suite> -RunRoot C:/Dev/indicators/.worktrees/az03-native/.tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json`, serialized. Only execution_tester additionally used `-ExecutionTestTrading`. Every command returned accepted:true/exit0 and its passed-nonce line:

| Suite | Nonce | Assertions/failures | Raw output |
|---|---|---|---|
| execution | `08d636ff2c33422c89a7dcc88166a883` |197/0|`.tmp/task11-fix1-final-execution.log`|
| execution_tester | `dd240154f3a648f19cc1cd2fa0e8ae67` |58/0|`.tmp/task11-fix1-final-execution-tester.log`|
| state | `5d884bfeaff64b938a56db188da9d5f8` |75/0|`.tmp/task11-fix1-final-state.log`|
| risk | `71646fe822b94361bf9451e72f5033e1` |110/0|`.tmp/task11-fix1-final-risk.log`|
| contracts | `8c1959c851ad441a8f13f0571558dfee` |93/0|`.tmp/task11-fix1-final-contracts.log`|

Contracts was a covering legacy-wire check because Wire changed. All five immutable proofs independently revalidated against the same current51-file native closure, compiler0errors/0warnings, protected metadata unchanged, zero remaining private agents (`.tmp/task11-fix1-final-native-proof.json`). All original simulation/nonce/custom-symbol/private binding/manifest guards remain intact. Native integration still proves the protected third position only while open; eventual exit/production inputs/cutover are not claimed. Internal Reconcile event outbox integration remains Task13, not implemented here.

Read-only `.tmp/task11-fix1-reference-integrity.json`: frozen121/121 exact; sole worktree difference against older frozen reference remains the previously authorized runner; original recent DB hash5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9. No source-reference/Pine/database/strategy changes. Risk100USD price, structural stops, fixedTP2.25, liquidityBE and regional locks remain preserved.

Fix round1 commit: **9307147e92249357e25dfbca657d64c19b49cb70** (`fix: reconcile protection conflicts and missed native exits`), exactly12named files. Working tree clean; all five accepted proofs revalidate against committed51-file source bytes (`.tmp/task11-fix1-postcommit-proof.json`). No additional runs. Status **DONE**, ready for scoped independent rereview.
