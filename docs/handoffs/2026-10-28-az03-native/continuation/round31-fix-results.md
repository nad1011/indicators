# ROUND31 fixes — Windows verification complete; deployment pending

The seven recovery failures reported in [ROUND31](../CONTINUE-HERE-ROUND31.md)
now pass. Native activation telemetry reaches the read-only monitor, including
expiry warnings and stale/failed-request handling. This report supersedes that
handoff's failure status for these fixes; it does not certify a production release.

The user explicitly requested implementation on this machine after the earlier
Windows-only review restriction. Tested base: `9d316c7c629472fd9dddf602457db1c818b58ee1`.
[Machine-readable evidence](round31-fix-results.json) binds the tested modified
files by SHA256 because the test runs preceded the final commit.

## Fixes

- Initialize fresh `AZOperatingClockCheckpoint` values explicitly. The full
  controller suite previously manufactured a second lineage on first recovery;
  narrow isolation passed with empty inputs. The constructor removes dependence
  on uninitialized checkpoint state. The exact offending pre-fix scalar was not
  captured, so no narrower field-level cause is claimed.
- Keep the native account observation provider out of `MQL_TESTER`. The recovery
  fixture's Stage succeeded but Confirm read the real demo account against its
  synthetic binding and returned `operating_source_account`. Production still
  binds its native provider and retains identity, quote and freshness guards.
- Publish activation installed/staged/latched state, native reason and expiry in
  committed telemetry. Publication does not reevaluate clock authority or grant
  Live. Python derives warning duration from the same snapshot's broker epoch.
- Display activation and expiry in the real monitor. Invalid, old or stale data
  shows `unknown`; a hung HTTP request aborts after five seconds and releases the
  next poll. The warning threshold defaults to 300 seconds and is configurable.

## Verification

MetaEditor **5.0.0.6230** compiled EA, companion service and common harness with
**0 errors / 0 warnings** each. The guarded serial matrix completed on the same
native source: **22 suites, 3,788 assertions, zero unexpected failures**. Its one
intentional `smoke-red` failure was expected. All 22 proofs were independently
revalidated against current source; controller observed **406/406**, including
the seven former failures and all 57 production activation seam assertions;
clock integration observed **97/97**. The registry increased by five actual new
assertions, not by weakening prior expectations.

Full Windows Python: **3,081 passed, 22 skipped, 172.90 seconds**. Four opt-in tests
validated current-source Controller-produced committed snapshots through the
actual Python monitor adapter. Browser tests cover expired/stale activation and
hung requests; the hung-request test failed before its fix. Telemetry and monitor
integration tests also observed RED before implementation. Scoped Ruff and
`git diff --check` passed. Independent review's two findings (hung requests and
missing Controller-to-monitor evidence) were addressed and rechecked.

All guarded runs restored/hash-checked the demo tools. Production installed
metadata remained equal. No MT5 test processes remained after the matrix. The
research database was restored after Python test side effects and its original
SHA256 is preserved in JSON. Raw journals, private bindings and binaries remain
in ignored local storage. Narrow diagnostic runs are excluded from final proof.

## Next practical step

The code fixes and Windows matrix are complete. Continue with the existing
production provisioning/installation procedure, then validate actual native
telemetry and activation Review/Confirm, staged/latch and expiry transitions in
the production terminal before deciding Live. Tester fixture Live status is not
evidence of real-account operation. Trust provisioning and operator Import/Commit
remain deployment work; this fix performs neither. Deferred scratch callback
diagnostics remain deferred and no latency bound was ratified.

Use [the monitor guide](../../../az03-native-monitor.md) for the launch command
and warning setting after the actual telemetry root and binding are provisioned.
The legacy dashboard shortcut does not automatically become the native monitor.

Price risk remains **USD1,000 per trade** (1% of original USD100,000 capital), with
costs separate. TP2.25R, structural SL, sweep/rejection BE and account/exposure
guards are unchanged. No production installation, account orders, migration
commit, Live activation or Telegram send was performed.
