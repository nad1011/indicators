# ROUND33: candidate proof replay after policy confirmation

Current continuation: [ROUND34 empty-second recovery](round34-empty-second-recovery.md).
ROUND33 installation/build adoption succeeded, but real operation exposed the
native subsecond empty-step defect documented and repaired in ROUND34. Do not
reinstall the older ROUND33 binaries or repeat its g.bin confirmation.

Status: source repair tested in Python and isolated Windows MT5; production
binaries installed and independently hash-verified. Manual build adoption is
confirmed in the actual journal; operating recovery remains pending. Live and
Telegram remain disabled. No release
certificate, migration Import/Commit, order or SL/TP change is claimed.

## Reproduced defect

The operator successfully confirmed the clock extension and policy. Real native
authorization was independently checked against the journal before this repair.
The service then failed with `operating_replay_lineage` when it reloaded that
confirmed policy. Do not ask the operator to repeat the expired clock ceremony.

The retained seven-record pair was written under the exact unconfirmed policy
digest. Confirmation correctly changes the policy's `confirmed` bit, which also
changes its full digest and lineage ID. Replaying the unchanged prefix against
the confirmed lineage therefore failed. The retained journal, authorization,
proof batches and head were preserved throughout diagnosis and repair.

## Repair

- Recognize the exact first policy's unconfirmed preimage as candidate evidence
  before any active lease is installed. Full policy hashing is unchanged.
- Validate its lease structurally and recompute the pair from retained HTTP and
  quote evidence. Candidate evidence never installs an active lease and cannot
  contribute a step/coalesce or operating coverage.
- Close this initial alias once the first active lease is present. Foreign
  build/reference/configuration/generation identities still refuse.
- Restore a candidate-only prefix as an empty active view from the verified
  cursor, retaining its head and restoring no lease.
- Following verified restore, a new independently acquired lease may seed after
  the finite historical bootstrap expires. Only a subsequent advancing quote
  creates coverage. No row fills the outage, and fresh homes still require the
  original historical-overlap check.

Python mirrors and native producer/replay use the same initial-handoff rule.
The eight added native assertions change clock_producer from 85 to 93 and the
registry total from 3838 to 3846. The approved identity-only upgrade adds eleven
native integration assertions (97 -> 108), bringing the final registry total
to 3857. Three Python total-count pins track these actual additions;
controller count remains 429.

## Verification

Regression RED after fixture correction: three failures with the reproduced
lineage error, four passes. GREEN: seven new Python tests pass; the combined
candidate/producer/adoption selection passes 80 tests.

Full Windows Python: **3087 passed, 26 skipped**, 211.26 seconds. Earlier full
run had three stale total-count pins; those failures were retained in the
original log and corrected only after the eight native assertions were observed.
Subsequent import sorting changes no behavior; the 80-test selection and scoped
Ruff passed again. `git diff --check` passes.

Guarded, serial isolated private-demo native runs, terminal build 6230:

| Suite | Observed assertions | Run nonce |
| --- | ---: | --- |
| clock_producer | 93 | d42f28e81ba94498b413d4961c43e7dc |
| services | 386 | b664bc2d59e044689b50c1de1cab849f |
| clock_integration | 97 | cfbcd7e810b54c68b9b6b234e47c4036 |
| controller | 429 | ad82f2d767464801964be21dfebdf455 |

The table above describes the initial clock-fix closure, before the approved
upgrade implementation below. It is not substituted for the final closure's
evidence. On the final native closure, clock_integration passed **108/108**
(nonce `204f7a7b1ba1447da51cc563caade6a1`) and services passed **386/386**
(nonce `5b44c0d85f34433f82567880e4f4e751`). Final controller passed **429/429**
(nonce `4931ce47001d4b34b23fc8ba3ea4c70e`) and clock_producer passed **93/93**
(nonce `8a5f4404e4764a39b00ca6be7a0e2312`). All four manifests have identical
source_hashes, zero compile errors/warnings and accepted guarded runs on 6230.
The final full Windows Python run passed **3088 tests, 26 skipped**, 223.71s;
retained log: `.tmp/round33-accepted-python.log`. This supersedes the earlier
3087-test run above after addition of the candidate-lease borrowing regression.

Completed runs have zero assertion failures and compile with zero errors and
zero warnings. Evidence is under `.tmp/round14-validation/round33-*`, with
`latest-<suite>.json`, retained summary/journal artifacts and provenance. The
runner validates source hashes and protected production metadata; its wrapper
restores the isolated demo tools and independently checks their hashes.

An initial bare-runner attempt compiled successfully but did **not** execute:
the tester refused because the account was unspecified. It is not native test
evidence. The accepted runs use the existing private demo descriptor and its
isolated terminal; no production account testing or trade occurred.

Read-only replay of the actual production proof under the patched confirmed
lineage returned READY: seven retained records, zero coverage rows, no active
lease. Policy/head bytes were unchanged. Private result is retained in the
November 3 setup directory as `round33-retained-proof-replay.private.json`.
This is Python replay evidence, not proof that a new native operating frame has
been accepted in production.

## Installation dependency found during review

The installed configuration identifies the old exact EA build. The patched
native source must receive its own honest new build identity. Existing Init
returns failure on a build mismatch, so it cannot display the panel needed to
review a replacement configuration. Also, the normal configuration action
requires current historical-map coverage even though its bootstrap has expired.
Neither editing the old header nor externally rewriting the journal is valid.

Bounded design presented for operator approval: on an otherwise identical
account/reference with an older build, open the panel in Observe with runtime
trading unavailable. Permit a manual configuration Review/Confirm that changes
only the build identity when the account is flat and execution is resolved.
Compare all remaining configuration bytes exactly; preserve the authorized
clock checkpoint, policy, proof, state and original expiries. No old lease is
revived, no historical mapping is extended, and no Live authority is restored.
New operating acquisition and later operator Live confirmation remain separate.

The operator explicitly approved this bounded design in chat. It is now
implemented in Controller/ClockMaintenance and tested in the native integration
suite: initial RED 108 assertions / five failures, followed by GREEN 108/108.
One intervening fixture failure came from changing the simulated server day
without updating snapshot.day; the test fixture was corrected and no production
snapshot validation was relaxed. Changed risk bytes, changed clock bytes, open
exposure, Review without Confirm and a changed reference are all tested.
Confirmed build adoption retains the original clock checkpoint/policy and
original clock/economics expiry; a literal restart retains Observe.

The proposal preparer reads and verifies the actual journal, mechanically
decodes/re-encodes its entire state byte-for-byte, and changes only the build
identity and unconfirmed proposal flag. It stages the short local input `g.bin`;
it never writes the native journal or authors clock authority. The proposal was
prepared from actual journal tip 836 and the verified compiled build.

The operator removed the EA and exited MT5 for testing. The native lane has now
finished; production can reopen for the manual identity-only confirmation.

## Installation and manual continuation

On 2026-11-03 15:58 UTC the existing installer completed preview and Apply,
using final-controller01 and final-services01 retained manifests. The initial
preview refused the worktree's junction-based default Python path; supplying
the real interpreter path resolved this without changing the installer guard.
Independent post-install inspection verified all **56** installed file hashes,
the honest build header, unchanged protected journal/policy/authority/proof-head
bytes, and the staged g.bin hash. Originals remain in the installer's backup.

New build:
`6b7d228cda25b35b2e7d9b99f3dafc33c71d22e16e494ab3703da60ba5110815`.
Private installation record: November 3 setup `round33-operator/installation-verification.json`.
No configuration confirmation, service attachment or Live authority was performed
by the installer. Telegram remains disabled.

The operator attached AZ03 and confirmed `g.bin`. Read-only decoding of the actual
journal tip **845**, owner generation **7**, verified configuration.confirmed,
the new build identity and requested Observe. The checkpoint policy digest remains
`7468bae2372af12234f51388cf7ba38cd16ba2bfb8c65803851edf24609d2630`.
This adopts only build identity; existing clock authorization is retained without
renewal. Actual service acquisition/adoption must still be checked. A subsequent
NAS100 M1 startup logged `broker_driver_configuration`; M5 telemetry stopped
advancing after confirmation. Operator clarification about the active chart is
pending; do not treat stale component labels as a failed configuration Confirm.
The lengthy outage has no fabricated operating coverage: inspect feed readiness
and any unmapped historical rows rather than assuming the unit tests prove recovery.

## Independent review follow-up

A read-only reviewer found a material Python mirror issue: an active-ID step
could borrow the candidate lease from the replay lease lookup even though that
lease was never installed as active. A new hash-valid adversarial regression
returned READY before the fix (RED: one failure, seven passes). Candidate leases
are now excluded from coverage lookup. Frozen leases remain available to the
mirror's existing historical-segment replay; removing those too caused two
ROUND20 segment regressions, so that overbroad change was corrected.

Candidate/producer/adoption/ROUND20-segment selection passes **85 tests**. The
reviewer independently reran twelve focused tests and confirmed the exploit is
closed and frozen-segment behavior preserved. Native replay already excluded
candidate leases from active lookup and needed no additional source change.
No other material ROUND33 findings were reported. Actual production acquisition,
renewal and older ROUND32 authority changes were outside that review's scope.

## Remaining route to Live

1. Final controller/producer/integration/services and full Python are verified.
2. The approved build-adoption dependency is implemented and tested.
3. Honest new binaries are installed; manually confirm only the required new
   configuration identity, preserving existing clock authorization.
4. Verify actual service acquisition, EA Timer adoption, renewal, UTC, calendar,
   same-day baseline and feed readiness. Do not assume the code tests establish
   those production facts or backfill unobserved clock intervals.
5. Stage the real migration using fresh flat Observe telemetry; preserve both
   consumed regions and both attempts. User Import/Commit remains necessary.
6. Verify receipt/fence and final readiness, then user Request Live/Confirm in
   MT5. Price risk USD1000, costs additional, TP2.25R; Telegram stays disabled.

No commit/push was requested or performed. Earlier uncommitted ROUND32 source
and private immutable evidence remain intact.
