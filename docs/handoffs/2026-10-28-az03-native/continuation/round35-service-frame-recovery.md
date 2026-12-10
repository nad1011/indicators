# ROUND35: producer frame identity and moving-proof review

Status: service-frame fix implemented; affected services, controller and clock
integration native suites verified on identical source closures. Not installed. Live/Telegram
remain disabled; no migration, order, SL/TP change or release certificate.

## Verified operator action

The operator confirmed h.bin and started AZ03Network. Actual journal record 850
first carries the confirmed ROUND34 build. At stopped journal tip 867, all
nonbuild configuration bytes still equal record 846, and the confirmed policy
digest remains `7468bae2372af12234f51388cf7ba38cd16ba2bfb8c65803851edf24609d2630`.
Do not ask for h.bin or the clock ceremony again.

Service proof advanced from 956 to 1566 records, including independently acquired
leases with nonempty consumer and nonce. Nevertheless service.bin remained v1 at
sequence 22, and fresh EA telemetry had no UTC. The actual operating checkpoint
still has an empty accepted proof head, zero coverage rows, one lineage and
accepted operating-service sequence 20. EA stayed Observe and account was flat.

The user removed AZ03, stopped AZ03Network and exited MT5 for this test lane.
Private read-only inventory: November 4 setup `round35-frame/runtime-before.private.json`.

## Publication defect and fix

`CAZServiceLoop::SyncOperatingFromProducer` copied the lease, coverage, head and
uptimes but omitted the frozen consumer/nonce. `BuildSnapshot` supplied these
empty members to `AZServiceOperatingFrame`; its validation refused and silently
retained the v1 frame. This was not failed configuration adoption or bad clock
evidence.

The fix copies both identity fields from the acquired producer lease after the
head/coverage reads succeed. The legacy acquisition already performed the same
assignment. No offset, policy, proof, freshness or trade gate changes.

Three new services assertions exercise the actual observation-source loop:

- First pair request cannot grant an operating frame.
- Completed pair publishes a ready frame echoing the frozen consumer and nonce.
- Advancing post-pair coverage reaches service.bin and loads through the EA's
  actual `CAZServiceInputs::LoadOperating` reader.

The restart fixture accepts an optional magic for an independent test home;
existing callers retain their previous default. Registry follows actual added
assertions: services 386 + 3 = **389**, total 3872 + 3 = **3875**. Python count
pins follow those additions; no failure expectation was weakened.

## Verification

- First test attempt had a test-only wrong class name and did not compile;
  corrected to the existing `CAZServiceInputs` before RED was accepted as a
  behavioral reproduction.
- Behavioral native RED: **389 assertions, 2 failures**, compile 0/0. Failures
  are exactly `producer_loop_pair_publishes_frozen_challenge_frame` and
  `producer_loop_advancing_coverage_reaches_service_bin`. Registry still held
  386; runner correctly refused this diagnostic run.
- Native services GREEN: **389/389**, build 6230, compile 0/0, accepted nonce
  `1e3d13e807a244dab40c8f5aaf787732`. Private demo tools restored and independently
  hash-checked. Evidence: `.tmp/round14-validation/round35-frame-green01/`.
- Native controller: **429/429**, compile 0/0, accepted nonce
  `8ae3913b9a8b4f2da8587e9a78a1750f`; private demo tools restored/hash-checked.
- Native clock_integration: **108/108**, compile 0/0, accepted nonce
  `5f7d6086f83c42bf8bcff56524873a5f`; private demo tools restored/hash-checked.
  All three final source_hashes maps are identical, verified independently.
  Record `.tmp/round35-final-verification.json`. These are affected suites,
  not a new full native matrix. No terminal remains running after this lane.
- Focused Python: **63 passed, 3 skipped**.
- Full Windows Python: **3099 passed, 26 skipped**, 209.48 seconds.
  Log `.tmp/round35-full-python.log`. Scoped Ruff and git diff --check passed.
- Independent read-only reviewer found no material issue in this sync fix or
  its new tests. No reviewer edits or native runs.

## Separate P1: continuously advancing frames

The review found a further progress defect before reinstall: Controller's
`TimerOperatingReplay` resets its phase whenever a fresh frame changes sequence
or head. With the actual empty accepted head, each one-second publication can
cause `CAZClockReplayCursor::Advance` to restart scratch replay. A multi-batch
stream can therefore remain pending indefinitely. With a nonempty checkpoint,
the same phase reset can starve phase 2 by repeatedly returning to phase 1.

This conclusion follows native control flow; it is not a completed native
moving-frame reproduction. A separate read-only Python cursor diagnostic used
285 actual retained advancing heads: zero READY results during advancement;
holding the final head fixed subsequently reached READY after 774 additional
calls. That diagnostic creates no native authority and does not establish native
callback performance. Script `.tmp/round35-moving-replay-probe.py`; private
result `round35-frame/moving-replay-probe.private.json`.

Do not reinstall solely on the service GREEN result. Pinning an old frame alone
is insufficient because runtime freshness remains three seconds. Proposed
bounded correction: retain evidence-only proof progress across publications,
use a 100 ms Timer for bounded catch-up, and adopt only a newly verified fresh
frame after the unchanged marker/challenge/lease/quote checks. Moving-frame
regressions must cover both empty and nonempty accepted checkpoints and verify
that stale frames never gain authority. The operator subsequently approved this
bounded design. Implementation and moving-stream verification continue in
`round36-moving-proof-catchup.md`; the ROUND35 evidence above remains tied to
its earlier source closure and is not the installation gate for ROUND36.

No commit/push requested or performed. Preserve all earlier uncommitted work.
