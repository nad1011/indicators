> Latest Windows continuation (29 October 2026): see
> [ROUND3 handoff](../handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND3.md)
> and its source-bound results. The Linux results below are historical;
> they do not describe the new Windows verification or grant release approval.

# AZ03 native validation — actual results (2026-10-28 continuation)

This document records only results actually produced. Saved
proofs from earlier sessions are labelled as saved, not rerun.
Nothing here claims Live certification. **Live stays DISABLED.**

## Results actually run on this Linux VM (continuation)

- Task 13 (scoped, current HEAD source):
  `pytest tests/test_az03_native_controller.py
  tests/test_az03_native_contracts.py
  tests/test_az03_native_management.py -q`
  => **58 passed, 3 skipped** (skips are native opt-in tests).
  Scoped Ruff on `contracts.py` and the controller test => passed.
- Services S1–S3: service-contracts pytest => **11 passed**;
  scoped Ruff => passed. Native services suite NOT run;
  real Telegram delivery NOT performed (needs explicit user
  authorisation).
- Monitoring M1–M3: telemetry/monitor-service/monitor-web/
  monitor-browser/monitor-install pytest => **19 passed**;
  scoped Ruff => passed. Real browser run and PowerShell
  installer execution NOT run.
- Task 14: migration + legacy-ownership pytest => **6 passed**;
  scoped Ruff => passed; legacy files parse. Native
  MigrationCases and the installer `.ps1` NOT run. No cutover
  performed; `committed_native` not reached.
- Task 15: certificate pytest => **4 passed**; release-CLI
  smoke with zero observation days => `pending`, exit 2,
  `live_activation_allowed: false`.
- Task 8 M1 fix (Task 15 triage): comparator pytest =>
  **18 passed**, including the new malformed JSON-array row test.
  Scoped Ruff => passed.

## Saved proofs (not rerun here, not presented as new runs)

- Native controller nonce
  `8dbb335ddfac434fb60fc71c31a6ab50`: 165 assertions,
  0 errors, accepted, 61 source hashes checked.
- Task 8 full parity (earlier, rejected invocation context):
  129,092 M5 / 10,887 H1 closes, 29 synthetic cases, no
  unexplained differences — diagnostic parity only, not a
  release certificate.

## Pending / blocked (certificate status: pending)

1. Full pytest at final frozen source — blocked: full repo
   checkout, research/data dependencies and MT5 opt-in tests
   are not available on this VM.
2. Native execution 197, management 403, services,
   MigrationCases — blocked: no Windows MT5/MetaEditor lane
   here; guarded runner `scripts/test_az03_mql5.ps1` must run
   there. Task 8 M2 runner fix is code-only until that lane
   dry-runs the `.ps1`.
3. Same-broker native Observe for at least 2 complete server
   trading days, one rollover, one accepted setup — blocked:
   no private demo binding or terminal on this VM. Partial
   days, restart gaps and synthetic data do not count.
4. Real browser monitor test and PowerShell installer
   execution — blocked: Windows lane only.
5. Real Telegram delivery test — blocked: needs explicit
   user authorisation.

## Fixed parameters preserved throughout

TP 2.25R; structural SL buffer max(tick, 0.25 original ATR);
price risk <= 100 USD plus fees/swap/slippage; no numeric
position cap; regional one-fill/new-structure locks; BE with
separate earlier close > 1R then sweep/rejection 6 contiguous
candles, body >= 0.25 original ATR. Manual orders: explicit
consent and SLTP only, keep TP/volume, no entry/close/partial.
No evaluation/demo orders for testing. No gpt-6-astra use.
