# CONTINUE-HERE-ROUND29 — Windows gates pass; prioritize production Live and monitoring

Date: 2026-11-02 (Asia/Bangkok). Tested source: `3c916020a794dec55496530791fc8ed3b47bd499`, branch `feature/az03-native-mql5`.

**Software verification PASS on this source. Production Live is still unimplemented/disabled; this is not a release certificate.** This Windows return changes documentation only. No product, fixture, registry, tracked runner, account configuration, ownership, trust or trading state was changed.

## Latest user steering takes priority

During this run the user said:

> ko cần phải quá chặt chẽ nếu các function cơ bản đã hoạt động thì tôi ưu tiên là sẽ live và monitor trước

Prioritize a usable production Live path and monitor. Do not make deeper callback instrumentation or another diagnostic-package round the critical path. The Windows machine remains responsible for review and Windows/MT5 testing; the other machine implements source changes. Do not silently treat this preference as proof of unperformed Observe, signing or release ceremonies. If acceptance policy is simplified, record the actual policy and user decision honestly rather than generating a passing historical certificate.

## Concrete blocker to Live: production activation is not wired

This is executable code, not merely a pending paperwork gate:

- `mt5/Include/AZ03/Controller.mqh`, `EffectiveLive()` at lines 188–198: the return requires `MQLInfoInteger(MQL_TESTER)` and an `AZ03-Test/` root, in addition to verified activation/account/configuration checks. It therefore cannot return true in a normal terminal.
- `InstallActivationEvidence()` at lines 462–466 independently refuses outside Tester with `release_producer_unavailable`. The reader in `Activation.mqh` is dormant and does not supply a production activation producer.
- Consequently a requested Live mode, successful compile, green Tester suite, or passing Python tests cannot enable production entries. Fixture diagnostics containing `mode=Live` concern synthetic Tester state only.

**Next implementation task:** finish a deliberate operator-controlled production activation path and its actual monitoring/startup flow. Keep account/config/build binding, current clock/calendar, execution ownership, original SL/TP/BE behavior, risk sizing, aggregate exposure/margin, daily and total-loss protections. Do not simply remove `MQL_TESTER` and declare Live ready; activation needs a real producer/consumer and explicit operator authorization. Review the operating-clock path as part of wiring this capability; a legacy-only veto must not silently prevent an otherwise valid operating lease from working.

Return the exact production activation interface, changed source and tests, plus a short Windows deployment/monitor checklist. Linux cannot claim native compile/runtime proof. Windows should then verify the changed closure and carry out the concrete local checks, rather than start another open-ended diagnostic cycle. No evaluation-account test order is authorized by this return.

## Fresh Windows evidence

MetaEditor **6230**, SHA-256 `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`.

| Check | Actual result |
| --- | --- |
| EA compile | 0 errors / 0 warnings |
| Network service compile | 0 errors / 0 warnings |
| Common harness compile | 0 errors / 0 warnings |
| Affected integration | 97 cases / 0 failures |
| Affected controller | 344 cases / 0 failures |
| Full serial native matrix | **22 accepted suites / 3726 observed cases** |
| Unexpected matrix failures | **0** |
| Current-source proof revalidation | **24 accepted / 0 rejected**, including both affected reruns |
| Full Windows Python, after matrix | **3014 passed / 22 skipped / 0 failed**, exit 0, 162.94 s |

`smoke-red` intentionally has one assertion failure and wrapper exit 1; its expected RED proof is accepted. It is already one of the 3726 cases, not an extra case. The two affected reruns are excluded from the matrix total. Native runtime windows were unchanged: controller 600 s, replay 1800 s, other suites 55 s. Wrapper duration includes setup/compile/teardown.

Native source closure SHA-256: `7a14debf6647d6793433100f431927bed3d07528b07113c76f4d06dd8778f33d`.
Registry blob remains `2e9d6e644aaebe8be59fe1e82201db4d8a3aa362` (controller 344 / total 3726).
Reference manifest remains `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

Machine-readable evidence:

- [round28-windows-results.json](continuation/round28-windows-results.json): compile/log hashes, each suite/count/outcome, current-source proofs, Python, candidate timings, controller coverage, preservation and scratch disposition.
- [round28-windows-diagnostics.json](continuation/round28-windows-diagnostics.json): sanitized diagnostics and named assertion results from each current invocation. Daily native logs are cumulative; extraction isolates each invocation by its harness start and nonce completion.

All six ROUND25 Item 2 assertions passed by name in both controller invocations:

- `round25_item2_exported_policy_decodes_to_committed_policy`
- `round25_item2_exported_authority_links_match_committed_tip`
- `round25_item2_stale_refusal_leaves_journal_bytes_and_sequence_identical`
- `round25_item2_stale_refusal_leaves_authorization_record_digest_identical`
- `round25_item2_pending_refusal_leaves_journal_bytes_and_sequence_identical`
- `round25_item2_pending_refusal_leaves_authorization_record_digest_identical`

Both integration invocations used real Confirm, returned `ok=true`, retained both export files and printed both timing lines. Retained candidate bytes were independently decoded. In these actual runs, the quote led lease observation by 1000 ms and the printed pair-to-Confirm interval was 32–32 ms, producing `diff_lo=diff_hi=968 ms`. The exact internal validation timestamp is not logged; these are the printed before/after bounds, not an assumed epoch or production latency guarantee. Step 3's deliberately injected `service_calendar_http` error was nonfatal and does not invalidate the successful publication/Confirm.

## Callback measurements and deferred scratch defect

Release-fixture P4 measurements, milliseconds:

| Invocation | Order | First drive | Tick 1 | Tick 2 |
| --- | ---: | ---: | ---: | ---: |
| affected | 0 | 4255.599 | 4440.558 | 23541.900 |
| affected | 1 | 4541.652 | 4598.545 | 24112.173 |
| matrix | 0 | 4512.832 | 5021.859 | 24526.659 |
| matrix | 1 | 4775.968 | 4337.841 | 22724.193 |

These are synthetic Tester fixture measurements. Summary startup `max_callback_ms` is not a global maximum across management phases. The proposed 30000 ms fixture-only bound remains **unratified**; no production bound is established.

The two excluded scratch documents were downloaded privately from the links supplied by the user. Their bytes were not added to this commit:

- Package SHA-256: `2507baa81b7836968d2d6e60f24f20bd925229988c9c21807eaa6dfcfd48c301`.
- Patch SHA-256: `11d7b2b285e62e4332c999e68a723fd5220550281e4cfecfe5bf63500c6357a8`.

All 13 hunks were applied to a disposable complete tracked-tree copy outside any Git checkout; exactly seven intended native files differed, registry unchanged. L1 text anchors were scoped to their enclosing function. C-3 suffixes were expanded exactly (L4), and the manual-phase print followed the complete `if/else` statement so its `else` remained attached.

**Scratch EA compile failed before any runtime**, on the supplied E-1 insertion:

```text
Execution.mqh(547,28) : error 219: illegal assignment use
Result: 1 errors, 0 warnings
```

The inserted `double r27_last_equal_ms=-1; // SCRATCH-R27DIAG` is inside `CAZExecutor`, whereas the patch describes it as file-scope. MetaEditor rejects the inline member initializer. This is a package compile defect, not a release-source defect. Per package instructions, stop at that compile failure: service/harness compile and scratch controller runtime were NOT RUN. No local source/package fix, timeout change or latency acceptance was made.

Scratch compile-log SHA-256: `f2afdd909aabdab635700fd113a89f952e32e269dadccb87ea0a7cd1f698a8c1`.

L2/G1–G7 and L3 caveats carry unchanged: phase/commit residuals, Prepare/Step/entry/Refresh/fixture scans, byte sizes, Timer-internal drives and dominant sub-operation rankings are **MISSING because scratch compilation failed**. Data does not discriminate between the suspected mechanisms. No missing row means zero cost. Under the latest user steering, repair/rerun this package later if needed; it is not the next implementation priority.

Both disposable scratch directories were verified absent after the user explicitly authorized cleanup. Compiler evidence was retained separately. Release `.mqh` files contain zero `SCRATCH-R27DIAG` markers. The source release was never patched.

## Preservation and remaining local deployment work

- Current native sources match the pre-run compile snapshot byte for byte. Product/tests/registry/tracked runner unchanged. Installed/evaluation metadata before/after matched in every accepted proof.
- Isolated demo terminal/tester original hashes restored. No terminal/tester/editor process remained after matrix and Python.
- Python's known research-DB timestamp side effect was restored. Windows baseline `data/processed/nas100.sqlite` SHA-256 remains `bd9cd1a67dcf43df1c18aa75ab7cc52123ea9d7afc60aea6e7dd4690a21baac4`; no financial research rerun.
- Private demo bindings, generated RunBinding headers, credentials, raw account journals and the scratch package/source are excluded from this return.
- No actual installer/apply, native attach, migration Import/Commit, production monitor launch, trust provisioning, Live enable, real Telegram send or real-account order/SLTP request occurred.

The following still require real local work after production activation is implemented: current bound configuration/economics/clock, one execution owner and migration state, installer/build identity, actual monitor/liveness, then the user's explicit activation. Do not substitute Tester proof for those facts. Existing design items (operating-home lineage/policy-2, legacy acquisition, latch questions and stored-head/768/48 h budget) must be triaged for their actual impact on this activation path, not automatically turned into another unconditional sequence of rounds.

The old rollout still describes Observe ≥2 server trading days, C1–C8, freeze/review/certification. Those have not occurred. The user now prioritizes Live and monitoring; the implementation owner must reconcile the activation acceptance policy with that steering explicitly. Do not fabricate evidence or report the old gates completed.

Risk remains **1000 USD price loss per trade (1% of original 100000 USD)**, costs separate, TP 2.25R, structural SL, sweep/rejection BE, regional locks, multiple positions and account guards unchanged. Real Telegram remains off and separately authorized.

Documentation-only commits do not change the tested native closure. Any later release source change requires its own compile and appropriate native/proof/Python checks; scratch-only document changes do not invalidate proof for unchanged release source.
