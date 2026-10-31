# ROUND15 focused clock authority audit

Read-only source review of dcab4df relative to 1fee133. No tests, native runs, production operations, source edits, or subagents. AGENTS.md, ROUND15 handoff, round14 repair plan, operating-clock specification read. Status remains CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.

## Findings

### High: service policy loading does not fail closed on missing journal authority

`mt5/Include/AZ03/Services/Loop.mqh:243–254` reads only `clock-policy.bin`, decodes/validates policy, checks `confirmed`, binding, map and config. It never reads the new policy-authority descriptor or verifies its committed journal record. `ClockProvisioning.mqh:216–238` supplies descriptor codecs, not authorization integration. `Loop.mqh:890` calls this loader if the policy file exists; missing file after a successful load preserves last-good policy (`:886–887`). An operator-provided confirmed policy can therefore activate the service producer without authority evidence. Missing descriptor is not a service-boundary refusal. This does NOT by itself prove an EA/Live bypass: the Controller independently requires its committed operating policy and replay gates.

Task: load policy only through a journal-authorized export, verify descriptor binding, sequence, owner generation, record digest, policy digest and current committed checkpoint. Define revocation/stale export behavior explicitly and test absent/torn/stale/foreign descriptor and failed export repair without re-Confirm.

### High: native initial policy Confirm still omits candidate ceremony

`Controller.mqh:486–505` enforces Observe/full-flat/resolved, build/reference and policy authorizability, then sets confirmed=true and stages a trailer. It has no candidate request/result, store replay, unique-offset fit, candidate quote/expiry check or consumed-mapping content verification. `Panel.mqh:64–70,80–85` only stages/Confirms typed control evidence; it publishes no candidate request. Repository search found no `ValidateCandidate` entry point in native include code. Recovery has stronger checks (`Controller.mqh:534–554`), but does not fill initial policy ceremony. No native authorized-policy export writer was found; authority appears only in codecs.

Task: implement request publication and candidate evidence store validation before initial/recovery authorization; commit once, then export from committed authority. Keep all missing-evidence cases blocked. Exercise real producer/store paths rather than hand-built summaries.

### High: newly wired Timer uses unbounded complete-prefix replay

`Controller.mqh:700–709` constructs a new cursor per adoption and calls `ResetAndVerify` on the incoming head, then `:721–725` constructs another cursor and fully verifies the previous head. `OperatingClock.mqh:1658–1684` explicitly walks and folds the entire prefix in one unbounded call; only `Advance` is incremental. Thus this production path does not implement the specification's <=256-record work per Timer; it can replay the retained chain repeatedly for each adoption. The 100000 guards do not bound the initial full replay. Large histories can stall reconciliation/Timer and exceed the 3000 ms freshness window; no measured runtime claim is made here.

Task: retain a cursor/pending head across Timer calls, cap per-call replay work, keep capability blocked until READY, recheck fresh account/quote/marker at eventual commit. Add multi-batch restart and subsequent-adoption tests with observed work counts.

### High: Python Confirm accepts incomplete evidence/account summaries

`src/az03_native/clock_adoption.py:145–204` has no store/runtime/current-quote inputs and cannot independently replay or validate candidate evidence. At `:165` future produced uptime is not rejected (negative age passes); `:176–179` missing positions/orders appear flat and absent resolved defaults True; `:180` any non-None consumed digest passes; `:186` lease may be absent. It sets policy confirmed and commits. Docstring `:150–151` delegates replay to caller without carrying a validated result. This is an actual mirror authorization weakness, not an assertion that production native calls this Python helper.

Task: require complete bound fresh account, Observe/resolved state, explicit valid lease, monotonic time bounds, runtime/source quote and replay evidence; recompute mapping digest and compare full partitions. Test missing fields, future frame, forged/missing head/body and offset ambiguity as refusals before commit/export.

### Important: restart restores writer head but not producer coverage view

`Loop.mqh:803–809` calls writer Begin then producer Configure. `OperatingClock.mqh:1942–1952` verifies and saves the retained head but discards its local replay cursor/coverage. `Services/ClockProducer.mqh:159–174` Configure binds dependencies but does not restore m_view_rows/proofs/digests; Coverage at `:183–189` serializes only those arrays. Python likewise initializes `_view=[]` at `clock_producer.py:1410` even with a resumed writer. New proof head includes old evidence while newly published coverage omits old rows. Controller's full replay/equality check (`Controller.mqh:710–713,734`) refuses adoption. Availability failure is fail-closed at that gate, not proof loss or permission to backfill outage.

Task: restore verified retained view and coalescing/proof metadata from exact writer head, while invalidating runtime anchors and requiring fresh process/challenge pair. Test restart -> fresh pair -> publish -> Timer adopts, preserving old rows and uncovered gap.

### Important: lease equality removal is not justified by renewal alone

`OperatingClock.mqh:2278–2285` equal-coverage path checks head digest/sequence but explicitly removes lease-id equality. Structural validation (`:513–521`) and Now (`:466–499`) bind policy/process/pair/quote freshness, not equality with the committed lease or a proof-record lease. Runtime Accept binds process fields (`:427–430`) without retaining complete lease bytes. This permits the helper to validate a same-process/pair structurally valid differing lease against unchanged coverage/head. Controller post-commit retains ID equality (`Controller.mqh:775`); therefore no claim of an established end-to-end production exploit follows. A real renewal introduces lease proof/head growth, so the comment that renewal changes ID does not establish why equal-head lease identity should differ.

Task: restore equality in the equal committed-head path, preferably canonical complete lease equality, or explicitly specify and prove permitted equivalent leases. Add same-coverage/same-head/different-ID and altered lease-proof digest tests, alongside Observe/Driver same-sequence reuse. Do not loosen Timer's post-commit check.

### Important, pre-existing: absent optional text is not byte compatible

Native generated `StateCodec.mqh:15–19` always emits Bool+Text even if present=false. Python `service_contracts.py:489–497` emits only Bool and consumes no Text when absent. A native absent optional shifts subsequent Python fields or leaves trailing bytes; Python absent optional can truncate/shift native decoding. New sidecars embed envelopes/maps using these codecs, extending exposure, but the underlying mismatch predates this diff. Present-only vectors cannot validate the absent case.

Task: choose canonical encoding without silently changing frozen StateCodec/reference. Version an affected sidecar or align its Python codec to frozen native bytes with explicit compatibility treatment; add bidirectional absent/present/trailing-byte vectors for candidate request/result and nested maps/envelopes.

## Safe next sequence

1. Resolve byte/lease identity contracts; preserve archived bytes and report any changed digest pins explicitly.
2. Implement bounded production replay and verified restart view restoration.
3. Implement complete native candidate Confirm and committed-authority export/loading; close Python mirror omissions.
4. Run targeted negative/native integration and independent review on the resulting source. Production, Live, Telegram and migration remain separate gates; this audit grants none.
