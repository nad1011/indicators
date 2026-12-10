# ROUND34: subsecond proof repair and retained-proof compatibility

Status: implementation, four affected native suites and full Python verification
complete. New binaries installed and independently hash-verified; manual build
adoption was confirmed and verified. Actual runtime recovery exposed the separate
service-frame identity defect described below. Live/Telegram remain disabled. No migration Import/Commit, order,
SL/TP change or release certificate is claimed.

## Actual failure and approved scope

ROUND33 build adoption was confirmed by the operator and verified at journal tip
845. After an accidental M1 attachment removed AZ03, the operator reattached the
bound Observe set to NAS100 M5. Clock acquisition then exposed a second defect:
the native sender emitted `observed-second-v1` empty steps when two distinct
millisecond ticks fell inside the same second. The Python sender already treated
these as quote-only observations; the replay correctly refused empty coverage.

The operator stopped AZ03Network on November 3 and subsequently closed MT5. No
terminal was running at the start of the November 4 guarded test lane.

Stopped real proof: 956 records, 480 quotes, 6 HTTP, 3 leases, 466 steps and one
coalesce. Empty step sequences: 49, 527, 782, 848, 908. Two occur inside the old
coalesced group; three remain in its tail. Do not remove, reset, rewrite or
relabel the proof head, batches, policy or journal.

The operator explicitly approved prevention plus bounded compatibility: verify
every original quote, lease, lineage, digest and timing constraint; recognize
only the exact empty observed-second-v1 spans as evidence granting no coverage;
retain the original proof and continue from newly observed evidence.

## Changes

- Native producer: ticks in one server second commit quote evidence only.
  Coverage starts only after the next second advances. Pair age is not renewed.
- A quote-only handoff after lease renewal retires the old lease after the batch
  commits, so the next step references the newly seeded lease.
- Native/Python cursors retain verified empty preimages internally, allowing
  exact reconstruction of old coalesce prior digests. Public coverage and
  per-lineage coverage exclude every empty row.
- A coalesce accepts its exact canonical prior digest or its exact retained
  legacy prior digest. Neither path creates mapping for an empty span or outage.
- General row validation stays strict. Empty compatibility requires exact +1
  coordinates, advancing millisecond quotes in the same second, the correct
  offset/UTC mapping and all existing lease/lineage/timing checks.
- No historical map extension, policy expiry change, journal rewrite or clock
  authority is created externally. The old static replay implementation remains
  strict; this compatibility belongs to the production incremental cursor.

## Verification so far

- Initial Python RED: 2 failures `operating_row_invalid`, 6 passes.
- Initial native RED: 105 assertions, 8 failures, compile 0 errors/0 warnings.
  Registry still held 93 at that point, so the runner rejected the run. Raw
  failure evidence is diagnostic, not accepted native evidence.
- First GREEN: native 105/105. Independent review then found the renewal handoff
  issue and a Python empty-row coordinate acceptance mismatch.
- Both findings reproduced: native renewal RED 108 assertions/1 failure,
  compile 0/0; Python malformed-coordinate RED 1 failure/10 passes. Native RED
  registry still held 105 and the run was correctly rejected.
- Both issues fixed; focused Python selection **96 passed**, scoped Ruff clean.
- Final native clock_producer **108/108**, build 6230, compile 0/0, accepted
  guarded run nonce `a5db0c6fc0df4262bc6467b4c79b0217`. Private demo tools restored
  and independently hash-checked.
- Final services **386/386**, compile 0/0, accepted guarded run nonce
  `300dbc2ce84c4af6b34dd4200983094a`; private demo tools restored.
- Final controller **429/429**, compile 0/0, accepted guarded run nonce
  `0c7f4c82537c44b5bb667fecb842dffc`.
- Final clock_integration **108/108**, compile 0/0, accepted guarded run nonce
  `1f1df6edb0a34514bb5cb5e118b5deaf`. All four final native source_hashes maps
  are identical. This is the affected suite selection, not a new full-matrix run.
- Reviewer independently ran 43 Python tests and ten additional coalesce
  boundary probes, including 255/256/257 and 511/512/513 steps. No remaining
  material ROUND34 findings reported. Review made no edits/native runs.

Registry change is based on straight-line assertions and observed native counts:
clock_producer 93 + 12 compatibility/prevention + 3 renewal = **108**;
total 3857 + 15 = **3872**. Controller stays 429, services 386, integration 108.
The three Python registry pins follow those actual additions.

The first full Python run finished with 3098 passes, 26 skips and one failure:
the source-count test read only ClockProducerCases and missed its new include's
15 assertions. It now reads both explicitly wired case files, checks that their
include/helper calls exist, and counts actual AZAssert calls plus the common
runtime assertion. Registry values were not reduced. Runner tests passed
25/3-skipped. The final full Windows Python run passed **3099 tests, 26 skipped**
in 164.64 seconds. Retained log: `.tmp/round34-accepted-python.log`. Scoped Ruff
and `git diff --check` are clean.

Read-only recovery diagnostic on the actual stopped proof returned READY over
all 956 records: 208 public rows, 479 mapped seconds, zero empty coverage rows.
The journal/policy/authority/head hashes remained unchanged. This is Python proof
verification, not native runtime recovery or permission to trade. Private
inventory/result: November 4 setup `round34-empty-span/`.

## Remaining work

1. Final affected native/Python verification is complete; evidence is retained
   in `.tmp/round14-validation/round34-*` and `.tmp/round34-accepted-python.log`.
2. The existing installer preview/Apply completed November 4 03:15 UTC; all
   **56** installed hashes and the honest build header were independently
   verified, and journal/policy/authority/proof-head bytes remained unchanged.
   Backup plan and verification are recorded privately in November 4 setup
   `round34-operator/installation-verification.json`.
3. Identity-only input **h.bin** is prepared from journal tip **846** for build
   `47e7023b8640669f552e276cceb09c6eb9b244442177aaead741ac0522fb3d67`.
   All nonbuild configuration bytes are identical. The operator confirmed it
   in MT5 November 4; first confirmed new-build record is **850**, independently
   decoded from the actual journal. The confirmed policy digest remains
   `7468bae2372af12234f51388cf7ba38cd16ba2bfb8c65803851edf24609d2630`.
   Never re-confirm clock
   merely to work around a code bug.
4. Verify actual operating acquisition/adoption/renewal and current UTC. Evaluate
   the outage's missing historical mapping honestly; new proof cannot backfill
   unobserved hours. Verify feed, calendar and the current daily baseline.
5. Stage migration from fresh flat Observe telemetry only once its prerequisites
   hold. Preserve both consumed regions and both attempts. Import/Commit and
   Request Live/Confirm remain manual. Telegram stays disabled.

After the operator confirmed h.bin and started AZ03Network, the monitor published
fresh new-build Observe telemetry, but UTC remained unavailable. Actual proof
advanced from 956 to 1566 records and carried fresh leases with nonempty consumer
and nonce; `service.bin` remained v1 at sequence 22. Code tracing found that
`SyncOperatingFromProducer` omitted the frozen consumer/nonce used by
`AZServiceOperatingFrame`, whose failure silently retained the historical frame.
This is a separate publication defect, not a failed h.bin confirmation or a reason
to repeat the clock ceremony. November 4 private record:
`round35-frame/runtime-before.private.json` (journal tip 867, exact nonbuild
configuration bytes and policy checked). The operator then removed AZ03, stopped
the service and exited MT5 for the next native test lane. The local read-only
monitor remains at `http://127.0.0.1:8780/`.

No commit/push requested or performed. Older uncommitted ROUND32/33 work remains.
