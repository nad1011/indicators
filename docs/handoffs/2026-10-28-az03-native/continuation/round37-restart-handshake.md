# ROUND37 — EA/service restart handshake and quote-only publication

Continuation of the authorized operating-clock repair. Live and Telegram remain
disabled. This is an affected-suite repair, not release certification.

## Actual failure and root causes

ROUND36 was installed and the operator confirmed `i.bin`. The journal confirmed
the new build; repeating build or clock confirmation was not a remedy.
With the EA started before the service, actual telemetry refused
`operating_runtime_marker`. Reattaching the EA while the service kept running
changed the refusal to `operating_runtime_challenge`.

The EA native observation source cached the marker read during binding. It could
never observe a later service instance. The service froze the consumer challenge
at producer configuration and never reread it during ordinary operation, so it
could never answer a restarted EA. Separately, quote-only producer polls updated
proof and produced uptime but the loop synchronized only polls that added a
coverage step. Seed and same-second observations could leave the frame stale.

## Repair

- EA observation binds to its validated owner directory and rereads the committed
  marker on every runtime check. Missing, malformed or foreign markers refuse;
  there is no cached fallback. The service's own static process-marker mode is
  retained.
- Each service Step reads the complete current challenge before operating work
  and again after potentially blocking HTTP, before publication. Changes to any
  challenge field invalidate ephemeral lease/pair state. A new pair is required;
  an old lease is never relabelled.
- Producer reconfiguration clears process-local authority before validation.
  The writer retains and re-verifies committed proof. Restored coverage is kept;
  outages receive no invented rows.
- Every successful continuity poll synchronizes proof/head/produced uptime,
  including seed and same-second polls. This grants no extra coverage and does
  not change pair age, expiry, the 3-second freshness bound or quote checks.

Risk remains USD 1,000 entry-to-SL, with costs separate. TP, structural SL,
liquidity BE and manual Live confirmation are unchanged.

## Verification record

- RED: `round37-red-services01`, nonce
  `3baf332e2d9242b693c8d6c2bbdf5139`: compile 0/0; 9 behavioral failures.
- Initial GREEN: `round37-green-services01`, nonce
  `f5f85c1af7784862956d0f73d27e9623`: 408/408 accepted.
- Extended fixture corrections: a new restart home initially collided with an
  existing candidate-negative home; changed its magic to an unused value. The
  staged restart test also now permits the scheduler's due calendar action
  before the next clock request. No scheduler fairness rule was changed.
- Extended services first passed 414/414 at `round37-final-services03`, nonce
  `2ea812c69ddf4a43a192887523718bfd`.
- Integration exposed a legacy fixture explicitly relying on Configure retaining
  an old lease/view across the new EA challenge. Corrected the fixture to restore
  previously verified coverage after Configure, then acquire a fresh pair
  (`renewal=false`). All 112 assertions, proof counts and outage checks remain.
  Independent review confirmed this does not hide a production defect.
- Final services: `round37-final-services04`, nonce
  `d4b585f9eb174de492907f64394058da`: 414/414 accepted, compile 0/0.
- Final producer: `round37-final-producer02`, nonce
  `42e17ff126234a0da55f36989dcb9d0c`: 108/108 accepted, compile 0/0.
- Final integration: `round37-final-integration02`, nonce
  `a8b1c5b9382541dcb176df20293c29d6`: 112/112 accepted, compile 0/0.
- New runtime assertions: 25; runtime source sites 203. Services total 414;
  registry aggregate 3904. Existing other-suite counts are unchanged.
- Read-only independent code review found no important defect in the final
  repair. It specifically checked challenge changes inside HTTP, session reset,
  marker refusal and retained proof/candidate behavior.
- Scoped Python: 87 passed, 3 skipped. Full Windows Python on final source:
  3101 passed, 26 skipped, 169.93 seconds, `.tmp/round37-full-python-final02.log`.
  Scoped Ruff and `git diff --check` passed.
- Final controller: `round37-final-controller01`, nonce
  `ce5f2007a3ef49229e3d411478a61942`: 429/429 accepted. EA and harness compile 0/0.
- `.tmp/verify-round37.py` independently checked all retained artifact hashes,
  summary nonces/counts, protected-before/after equality, current source hashes,
  and identical complete native source maps across all four final runs. It also
  checked the five actual production protected files remained unchanged.
  This is four affected suites, not the full native matrix.

Evidence stays under `.tmp/round14-validation/round37-*`; actual binding/protected
hash records remain private. Intermediate failed test runs are retained as
diagnostics and must not be represented as accepted evidence.

## Remaining actual verification

Installer preview and Apply succeeded, with installed EA and service hashes
independently matched to their accepted retained artifacts. Build:
`3aa3800dd837ae20be63d4353b2bda1d4f1063ca9e147d6cbc0c47130e93f4f8`.
Reference remains unchanged.

Prepared a new identity-only proposal (`j.bin`) from actual journal tip 1357;
all non-build configuration bytes are identical, and journal/policy/authority/
proof head stayed byte-for-byte unchanged. `i.bin` is already confirmed.
The operator must confirm `j.bin` in MT5. Do not confirm old clock files.
MT5 was reopened after all native runs stopped and demo tools were restored.
The operator was asked to attach AZ03 to NAS100 M5, confirm `j.bin`, then start
AZ03Network with the existing Telegram-disabled configuration.

The operator confirmed `j.bin` and started AZ03Network. Read-only decoding of
the committed journal at tip 1401 verified the configuration is confirmed for
this build and all non-build configuration bytes equal the pre-upgrade tip 1357.
Telemetry is running the installed build in Observe. Twelve consecutive direct
frame observations had matching current process marker and consumer challenge;
the former marker/challenge refusal is not the current blocker.

Actual clock readiness is still false. At 452 retained coverage rows, committed
quote observations are about 4.7–4.9 seconds apart, and new service frames arrive
roughly 3 seconds old, then age beyond freshness. Status reports
`operating_observation_gap` / `operating_runtime_freshness`. No freshness bound
was increased and no policy/proof reset was attempted. A 512-row native codec
publication benchmark is being prepared/run as ROUND38 to locate the cost.
The operator removed the EA, stopped the service and exited MT5 for that lane.

ROUND38 isolated and repaired large-frame publication cost; see
[round38-large-frame-publication.md](round38-large-frame-publication.md) for
the RED/GREEN benchmark and subsequent verification status.

Do not infer actual clock readiness from fixture results. Historical warmup,
outage coverage and other entry gates still need their own real evidence.
