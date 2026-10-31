# ROUND18 — return to the implementation machine after Windows review

Start here and read `continuation/round17-windows-validation.md` and
`continuation/round17-windows-evidence-summary.json`. These describe actual
Windows work on commit **9d3a5981a22439051d4f5dc54710bd4ffc6dd1f5**, parent
`2c8e2909afedfbe9aaba58f49827a68fdd8e427a`.

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.** No release certificate,
native runtime acceptance, new production installation, migration commit,
Observe acceptance, Live enablement or Telegram send occurred in this round.

## Device ownership

The user explicitly assigned this Windows machine **review and Windows/MT5
testing only**. The other machine owns all product fixes, fixture changes,
diagnostic instrumentation and implementation. Do not send an implementation
task back to Windows because it lacks a Linux execution proof: return the
finished source and fixtures with honest NOT RUN native labels. Windows then
executes them on the exact frozen source.

No source, fixture, runner, registry or configuration was changed here. Only
review/evidence/handoff documents and the rollout checkpoint are new.

## Actual results

| Check | Result |
| --- | --- |
| Git receive | Fast-forward to `9d3a598`; parent and all five reported blob prefixes match |
| Full Windows Python | **2958 passed, 22 skipped, 0 failed**, 224.18 s, exit 0 |
| Ruff, ROUND16-changed Python | PASS |
| Actual EA compile, build 6230 | **0 errors / 0 warnings**; compile only, not deployed/run |
| Actual service compile, build 6230 | **0 errors / 0 warnings**; compile only, not deployed/run |
| Native integration invocation | **Compile rejected: 3 errors / 0 warnings** |
| Native runtime assertions | **NOT RUN** on this closure |
| Observed registry counts / proof acceptance | Pending; 3650 remains a prediction |
| Installer / monitor / operator / Observe / trust | Not attempted after the compiler blocker |

The 22 Python skips include opt-in native lanes and browser artifacts. A full
Python pass does not mean the MQL5 harness compiles or the native gates passed.

## First work: repair the actual compile blockers

The guarded integration command was:

```powershell
& .tmp\round14-validation\run-native.ps1 -Suite clock_integration -Tag round17-integration01
```

MetaEditor reported:

1. `mt5/Tests/AZ03/ClockProducerCases.mqh:586`: `error 199: wrong parameters count, 3 passed, but 4 requires`.
   The negative reconfiguration call is
   `pb_writer.Configure(pb_wstore,pb_rel_bad,error)`, while the actual signature
   is `Configure(CAZFileProofStore&, const string, const AZBinding&, AZError&)`.
   Preserve the failed-reconfiguration regression's intent; fix its API call.
2. `mt5/Tests/AZ03/ClockIntegrationCases.mqh:909`: `error 256: undeclared identifier 'scleases'`.
   The declared lease is `sclease`; the `Lease(...)` call names `scleases`.
3. The same line also produces `error 200: parameter passed as reference, variable expected`.
   This is a secondary diagnostic from item 2, not evidence of a third independent bug.

The common harness includes these case files even for other selected suites.
Running another suite without repairing the source cannot produce its observed
count. Do not strip the includes, disable assertions, loosen compile acceptance
or modify the runner to hide these errors. Windows stopped native execution at
the compiler blocker as required by ROUND17.

## Finish source integration before describing the return as code-complete

These are source-level findings, not missing Windows infrastructure:

1. **Candidate ceremony still has no end-to-end production caller.**
   `CAZController.PublishClockCandidateRequest` is defined but has no production
   call site. The normal Panel Review/Stage/Confirm route does not invoke it.
   `Services/Loop.mqh` has no reader/acquisition/result-publication path for
   `clock-candidate-request.bin`; only a test publishes
   `clock-candidate-result.bin`. `ClockCandidateCheck` returns true when the
   request file is absent. Consequently the optional file helper is not proof
   that normal native authorization acquires and validates fresh candidate
   evidence. Complete the approved operator/service path and its tests; keep
   initial and recovery behavior, current challenge, deadlines and fail-closed
   evidence requirements explicit. Do not fabricate result files externally.
2. **Producer restart restoration is a helper, not a production restore.**
   `RestoreViewFromCursor` is called only in `ClockIntegrationCases.mqh`;
   `RestoreView` likewise has only test callers. Real
   `CAZServiceLoop.ConfigureProducer` still does writer `Begin(...)`, producer
   `Configure(...)`, then sets `m_producer_configured=true` without restoring
   verified retained coverage. Wire the verified cursor output into service
   startup before a new pair. Preserve retained rows, force a new pair and
   challenge, preserve outage gaps and never revive a lease. Keep existing
   method-level hardening; this finding is about the missing caller.
3. **Authority/export repair remains unoperational.**
   `AZRepairPolicyExportFromJournal` has no production caller or documented
   executable operator path. `AZVerifyCommittedPolicyAuthority` requires the
   current journal tip, while exports are refreshed only on an operating
   policy/recovery Apply. An ordinary later commit makes the old descriptor
   stale (the mirror explicitly tests this). Define and test how the service
   safely starts/restarts after ordinary commits and repairs failed exports.
   Do not relax committed authority or accept a stale descriptor. Also close
   or explicitly retain the existing journal-absent acquisition limitation;
   standalone fixture behavior is not proof of the production authority gate.
4. **Candidate artifact publication bypasses the repaired store boundary.**
   `AZPublishCandidateRequest` uses `AZPublishRawArtifact`, which performs raw
   FileMove with overwrite, no resolved-home capacity check and no canonical
   read-back. Thus the P1 store/writer fix does not cover this new publication
   route. Review and repair it consistently; include a boundary regression
   that refuses before publication, retains full SHA256 names and validates
   the final bytes. This is a source finding, not a newly reproduced native
   truncation on this closure. Existing production homes may fit; that does
   not validate the helper at its supported boundary.
5. **Known unfinished work stays open.** Section C M1 replayed/frame coverage
   equality and recovery candidate tests; the wrapped-head 768/48-hour design
   decision with real binding margin; services long-root fixture compatibility;
   and the detailed ROUND17 residual list still need implementation decisions
   on the implementation machine. A callable helper alone does not close an
   operational requirement. Make the bounded writer/service startup decision
   explicit; production still calls the single-shot `Begin` convenience.

Do not restart the entire historic plan. Read the relevant ROUND16 section
reviews for the specific carried findings, resolve them, and report exact
remaining limitations. No additional strategy research or parameter changes.

## P4 diagnostics: provide runnable fixtures for Windows

The current closure never reached runtime, so the old six phase failures and
the roughly 299-second local-input delay are **unretested**, not fixed and not
reproduced on this closure. The returned fixtures still print only an aggregate
phase line. Supply a reproducible diagnostic fixture/selector for both the
standalone local-input case and full preceding-case order. Record, without
secrets:

- both Tick return/error/health reasons and management gate inputs;
- per-ticket SLTP send counts, History-advance consumption and strategy Step errors;
- Init return/error, service Load return/error, elapsed wall/monotonic time;
- service.bin presence/size immediately before and after the delayed operation.

Keep the actual implementation under test, nonce isolation, strict account
fence and no production API requests. Do not infer an infinite loop or replace
the unchanged Load algorithm without evidence. Windows will run the fixture;
the other machine implements any diagnosis-driven repair.

## Path arithmetic: use the correct base

On this Windows machine:

| Measurement | UTF16 units |
| --- | ---: |
| `TERMINAL_COMMONDATA_PATH` equivalent, without trailing separator | 58 |
| Above plus `\Files\` | 65 |
| Short Timer owner home, relative | 105 |
| Short Timer artifact destination | **65 + 105 + 86 = 256** |
| Original long-root artifact destination | **65 + 108 + 86 = 259** |

The short Timer root fits the 258 bound by arithmetic. The long root must
refuse; the services fixture decision remains open. ROUND17's Common <=60
threshold refers to **Common data**, not Common Files. Do not subtract the
seven-unit `\Files\` twice or treat 65 as a failure against that threshold.
No runtime path-bound result was obtained after the compile rejection.

## Return contract

Return one frozen commit with:

1. Compile-call repairs, completed production wiring, native regressions and
   diagnostic selectors; no guard weakening or hidden test skips.
2. Concise resolution matrix for the findings above and carried ROUND17
   source/spec items. Any incomplete implementation must remain CODE_INCOMPLETE.
3. Full Python result from a complete checkout, or exact environmental failure
   classification. Native counts remain predicted until Windows observes them.
4. Native cases marked NOT RUN on the machine without MT5; no borrowed proof
   acceptance or release claims. Keep literal counts, loop counts and observed
   counts distinct.
5. A short next-Windows checklist: compile; guarded serial native matrix;
   observed counts/proof revalidation; P4 diagnostics; full Python; then any
   authorized installer/monitor work after the gates pass.

No product fix was applied in this Windows return. The compile-only binaries,
raw logs and private binding remain local under `.tmp`; never publish them or
private production state. The sanitized ledger and source hashes are shareable.

Standing constraints: Live/Telegram disabled; no production attach, AlgoTrading
change, real trade/SLTP, migration Import/Commit or trust-key action by an agent.
Risk USD1000 entry-to-SL price loss, costs separate; TP2.25R, structural SL,
liquidity BE, regions, multiple positions, daily3%, floor90000, buffer200 and
aggregate guards unchanged. No Astra models, guessed DST, evidence pruning or
manufactured receipts. Operator Observe/migration/trust/release gates remain
separate from source and fixture completion.
