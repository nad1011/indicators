# Round 3: native Observe writer

This implements the missing MT5 writer for `az03-observe-v1`. It does not
activate Live, install or attach an EA, import/commit a migration, send a
notification, place an order or supply genuine forward observation.

## Runtime ownership and evidence

`mt5/Include/AZ03/Observe.mqh` runs inside the existing serialized Controller
ownership session. Its output directory is the owner's binding-derived
`observe/` directory; a caller cannot supply a different evidence directory.
The writer requires current-generation committed Controller state, requested
Observe mode, exact confirmed configuration/build/reference/binding, a complete
connected broker snapshot, current native service clock evidence against the
confirmed map, and `committed_native` migration evidence. Missing evidence
refuses collection and is visible in the `observe_collection` telemetry
component. Native snapshots now include `config_id` and `config_version`.

Files are `manifest.json`, `manifest.commit.json` and `records.jsonl`, plus
the immutable `migration.receipt.json` and `migration.receipt.commit.json`
archive. The first verified native migration receipt bytes are preserved in
the archive; its SHA256 becomes the manifest's permanent migration receipt
identity. Republishing the current migration receipt on a new ownership
generation does not change that identity. The archived and current receipts
must retain identical binding/build/checkpoint/original commit/source/artifact/
reference/projection identity. Current receipt publication sequence/generation
are checked separately against the owned state. The independent Python
migration adapter still audits the actual journal payload and receipt binding;
this native writer is not a release certificate.

JSON uses Python's sorted-key, ASCII-escaped canonical representation, including
short control escapes, Unicode UTF16 escapes and surrogate pairs. Each LF-ended
record repeats the identity and current clock proof references and carries its
SHA256 and predecessor SHA256. The native implementation reconstructs and
checks every canonical record on recovery. Unknown/duplicate/changed fields,
wrong identities, malformed chains and torn bytes refuse without repair.

The Controller's Timer starts or resumes collection and emits 60-second
heartbeats. A continuously observed adjacent server-day boundary emits a
rollover; an outage or late callback cannot manufacture one. Lost evidence or
late heartbeats become explicit gaps when fresh evidence returns. Unclosed
restart emits `gap` then restarted `start`; clean restart emits restarted
`start`. A trailing committed gap can recover with restarted `start`.
An uncertain append freezes that writer instance until full recovery.

Accepted setups come only from the Controller after its `setup_selected`
event and strategy state commit, within the existing fresh-close eligibility
window and after the startup cutoff. Backfill cannot qualify. Setup identities
are idempotent across chain recovery. Shutdown attempts `stop` using a fresh
broker snapshot and current clock proof; absence leaves an unclosed session,
whose restart interval becomes a gap. No machine UTC inference is used.

## Validation record

The first native RED invocation used the deliberately nonfunctional writer
interface: nonce `65ed7b3a89a9465194309b45db909f65`, 36 assertions,
19 failed, compile 0 errors/0 warnings, protected roots unchanged. Root retains
the provenance under `.tmp/round3-native-observe-red/`.

The focused retained-artifact reader tests were observed RED (2 failures for
the missing reader), then GREEN (2 passed, 1 native integration test skipped).
The combined writer/runner/controller Python scope passed 18 tests with four
native integration skips. Scoped Ruff passed. Final native execution and
literal-byte cross-language verification are pending the root's serialized
native invocation; these initial counts are not a final acceptance statement.

The `observe` native suite retains fixed nonce-scoped `observe-fixture/` files
through the existing guarded runner. `validate_observe_artifacts()` verifies
the fixed retained paths, exact hashes and canonical record bytes, then invokes
the production Python `_verify_chain`. The integration assertion additionally
checks all record kinds, one accepted setup, the archived receipt digest, and
that this short synthetic fixture fails real coverage requirements.

All fixture timestamps, rollovers and setups are explicitly synthetic. Two
complete genuine broker trading days, a genuine rollover and a genuine
accepted setup remain external prerequisites. The production Live guards
remain unchanged.

## Windows follow-up (coordinator, 29 October)

Expanded native suite: **50 assertions**, including real ownership release and
new-generation reacquisition, gap append followed by failed resume append,
trailing-gap recovery, and three malformed migration provenance fixtures.
RED nonce `4052afeb4b8b4ae9a8fd541dbad67150` had50 assertions/6 failures,
compile0/0 and unchanged protected metadata. Each wrong-reference/bad-artifact-
hash/empty-source fixture was incorrectly able to create receipt/manifest files.
The Gate now checks complete migration source/artifact/projection/archive hash
provenance and exact reference before any file publication.

GREEN nonce `ca1bbcc9461447839c1f3ed319794d90`: 50/0, compile0/0, runner accepted.
Final frozen-closure evidence is in `round3-windows-results.json`. Literal native
manifest/JSONL bytes also pass the production Python canonical chain verifier,
including all six record kinds, Vietnamese Unicode/control escaping, one setup
and original archived receipt digest. The synthetic short chain correctly fails
real Observe coverage. No forward observation or release approval is claimed.
