# Round 3 — independent state-vector regeneration

Date: 2026-10-28. Worktree: `.worktrees/az03-native`, branch
`feature/az03-native-mql5`, base `cb4d27f`.

## Finding and provenance

The ROUND2 missing-import claim does not reproduce in this Windows checkout
with `PYTHONPATH=src;tests;scripts`. The original independent generator exists
at tracked `tests/az03_native_state_vectors.py`. `git log --all --follow` traces
it to `6adc87967e90e98a474394fb4647227edc86b9e3`; it has no later changes.
It remains unchanged in this fix. The earlier Linux import failure was
environment/snapshot-specific; its exact cause cannot be established here.
It was not evidence that this Git history lacked the original module.

The reproduced failure was a fixture discrepancy. The reviewed inventory
already includes `AZMigrationCheckpoint`, matches the actual `AZState`
serialization closure, and needs no edits. The original generator assigns
nondefault sentinels to its migration fields. The temporary regeneration script
instead reread the shipped fixture, imported the production codec parser, and
assigned a default migration checkpoint. Thus the original independent oracle
did not match the temporary header. The temporary wire digest was
`b306384eef84b26612f72bfe0485f14edd16c126223c03aa24b2d450fdf4353d`
at 38,877 encoded bytes; these are serialized payload bytes, not header length.

## Changes

- Regenerated `mt5/Tests/AZ03/StateVectors.mqh` using the unchanged original
  generator and existing reviewed inventory. The migration fields now carry
  nondefault sentinels, including Unicode, NULL/empty text, true, and distinct
  int64 values above 2^53. `AZState.event_sequence` and `published_sequence`
  advance by 18 under the original global-index sentinel algorithm because
  migration appears before `AZState` in the inventory. The migration field
  remains the final serialized `AZState` member.
- Replaced `scripts/regenerate_az03_state_vectors.py` with a thin invocation
  of that original generator. It writes UTF-8 bytes with stable LF newlines
  and does not read the old fixture or import production codec/parser code.
  The existing offline state test still checks the inventory against current
  `Types.mqh`, `StateCodec.mqh` against its production generator, and the
  entire native fixture against the independent oracle.
- Added a behavioral CLI regression: an isolated tree contains only script,
  original generator and reviewed inventory. With no production codec/source
  and no shipped fixture, it must recreate byte-identical output. Replacing
  that output with garbage must also regenerate the same bytes.

No production native header, fixture inventory, financial/account state or
strategy setting changed. The parent explicitly authorized and coordinated
the native test fixture update before its exact-source native runs.

## RED and GREEN evidence

Commands use `C:\Dev\indicators\.venv\Scripts\python.exe` from this worktree
and `PYTHONPATH=src;tests;scripts`.

1. Baseline `-m pytest tests/test_az03_native_state.py -q`:
   **1 failed, 1 passed, 1 skipped**. Failure was the complete fixture equality
   assertion, with temporary default migration versus genuine sentinel output.
2. After fixture regeneration, the new isolated CLI regression against the old
   script: **1 failed, 2 passed, 1 skipped**. Expected failure was its dependency
   on absent production `az03_native.replay_codec`.
3. After thin-script replacement:
   `-m pytest tests/test_az03_native_state.py tests/test_az03_mt5_state.py -q`:
   **5 passed, 1 skipped in 2.11s**. The sole skip is the existing explicitly
   opted-in native state integration test; it was not enabled or weakened.
4. `-m ruff check scripts/regenerate_az03_state_vectors.py
   tests/test_az03_native_state.py`: **All checks passed**.
5. Direct script invocation regenerated the same frozen header again;
   `git diff --check` on the three changed code/fixture files passed.

Whole-tree pytest is assigned to the parent after the concurrent work reaches
its final source freeze. This report makes no full-tree or native execution
claim. No MetaEditor/MT5 invocation, orders, installation, live activation,
Telegram or financial research was performed in this task.

## Frozen identities

Independent encoded `AZState`: **39,128 bytes**, SHA-256
`21c9849269499b7e6a629115e80d3a125a1f70526c9b360d3b2ecc40d127d3b2`.

The new native header intentionally differs from the temporary ROUND2 header;
it now equals the genuine independent generator byte-for-byte. The earlier
requirement to reproduce the temporary default fixture was investigated as a
real discrepancy, not hidden with overrides or default migration exceptions.

| File | SHA-256 of working file bytes |
| --- | --- |
| `mt5/Tests/AZ03/StateVectors.mqh` (UTF-8 LF, frozen for parent native runs) | `e0031894fa1c7e0ffa7e2bc5e1c6e5d93e9a1979d300952b4c76c45ed0fa25a9` |
| `tests/az03_native_state_vectors.py` (unchanged original) | `afbe2452b153b7416dd31816e73fde03161928be711eba4138856ef4e3e80ac7` |
| `tests/fixtures/az03_native_full_state_fields.json` (unchanged) | `c4c99870d6209e27d02834063cd288bd0244b41615ac575258857654acab2540` |
| `mt5/Include/AZ03/Types.mqh` (unchanged) | `fd5d6a13638bb1779d80a84a6bbf4fc012a44911aa5dad832a68d102f4c637d0` |
| `mt5/Include/AZ03/StateCodec.mqh` (unchanged) | `fe664ec1ff9cc5d86f6308305e0abfd01ca746cba73f0be04a4e988b30fad77c` |
| `scripts/regenerate_az03_state_vectors.py` | `308366e13c05b2b83af1a9973a7d793513afca8ca750ac9c76909917b6a5e4f1` |
| `tests/test_az03_native_state.py` | `46005742ec87fbb4ac35eadbf291d23ef458a6c29a5b46d73522ee9b4b09f9d4` |

Native oracle execution and whole-tree regression remain separate evidence.
This fix restores offline independence; it does not certify native release,
real Observe coverage or activation eligibility.
