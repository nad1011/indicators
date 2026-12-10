# ROUND39 — retained-frame codec diagnostic and simplification request

No ROUND39 production fix or installation. Live and Telegram remain disabled;
the operator removed the EA, stopped the service and closed MT5 for this lane.

## Actual evidence

After reattachment to NAS100 M5, the EA owner heartbeat and telemetry resumed.
The operating frame had grown to 1389 coverage rows and about 424 KB wrapped.
Thirty-second sampling found current marker/challenge matches throughout but
frame ages 1766–6922 ms and maximum observation interval 5187 ms. Quote-only
proofs advanced while coverage stopped growing, consistent with the producer's
gap/seed cycle. Freshness was not relaxed and no proof was deleted.

File modification timing localized substantial delay after proof-head commit
and before service.bin publication. Small JSON checkpoint/status files contain
no coverage; repeated full coverage/frame encodes needed direct measurement.

After MT5 closed, a frozen actual frame (1403 rows, 427702 wrapped bytes) was
copied to a private, hash-bound InputPack. A temporary services-only diagnostic
decoded/re-encoded it and published/read copies only in a nonce tester directory.
It never adopted the frame as authority and never accessed trading adapters.

`round39-profile-services01`, nonce `c31ed612dd234c07a7d116d3b865c067`:
services 420/420 accepted, compile 0/0. Diagnostic source differs from final
ROUND38 and is not final-source release evidence. Timings in milliseconds:

| Phase | Pass 0 | Pass 1 |
| --- | ---: | ---: |
| Unwrap input | 9 | 9 |
| Typed decode | 1 | 1 |
| Snapshot copy | 0 | 0 |
| Coverage encode/digest | 367 | 339 |
| Full-frame encode | 396 | 384 |
| Full-frame digest | 411 | 417 |
| Full-frame publication | 413 | 476 |
| Typed read | 20 | 19 |

Both passes decoded and roundtripped exactly. The normal loop encodes coverage
at sync, the full frame for comparison, again for publication and again for its
final digest. These costs accumulate before its one-second sleep. The prior
512-row publisher benchmark alone did not characterize this larger loop.
Exact per-primitive ArrayResize in BinaryIO is a hypothesis needing its own
controlled comparison, not yet a proven repair.

## State preserved

Temporary diagnostic code was removed and the original ServiceRuntimeCases.mqh
bytes independently matched its pre-diagnostic backup. Registry remains unchanged.
Five protected production files matched the post-shutdown baseline afterward.
No production source was changed or installed in this diagnostic turn. Private
inputs and hash records stay in .tmp and must not be committed as public fixtures.

## Latest user steering

The user asked to simplify the entire bot and MT5 UI, retaining correct AZ03
strategy behavior. Further legacy clock repairs were deferred while preparing
the concrete proposal:
`docs/superpowers/specs/2026-11-04-az03-simple-ea-design.md`.
This is a design proposal, not an implemented replacement or Live permission.
