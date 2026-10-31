# ROUND18 Item 2 — production wiring (report)

**Role:** Item 2 IMPLEMENTER (single worker, no subagents).
**Tree:** `~/workspace/az03/5e67416/` only (base `5e67416250fd8e42281a8410da4912f6b2930775`).
**Status:** IMPLEMENTED IN SOURCE, NOT RUN NATIVELY. All native cases are NOT RUN here and
native compilation is UNPROVEN on this machine (no MT5/MetaEditor/PowerShell/Wine/runner/
private state). Python mirrors were run; they are not Windows/MT5 proof and never imply
release certification. No push, no Live, no production EA attach or AlgoTrading change, no
migration commit (Observe-only), no real Telegram send, no real trade/SLTP, no trust-key
action. No guard was loosened and no test was weakened (see "Guard check" below).
Item 1 is closed and was not redone; no Item 1 file was touched except where Item 2
genuinely required it — none did (the Item 2 files below are disjoint from the Item 1
compile fixes).

## Summary

All four source-level findings are now wired at production call sites, not left as callable
helpers. The verdict for each sub-item is **WIRED IN SOURCE, WINDOWS-PENDING**: the code
path exists and is tested in Python mirrors plus new native regression cases, but every
new native case is NOT RUN until Windows compiles and runs the suites on the frozen source.

- (a) Candidate ceremony: Review → publish → service acquire → Confirm gate → result
  publication, with an explicit legacy-vs-production distinction and fail-closed production
  acquisition.
- (b) Producer restart: `ConfigureProducer` now restores verified retained coverage before
  any new pair, from a fresh cursor, with no lease revived and outage gaps preserved.
- (c) Authority/export repair: `ConfigureProducer` now verifies-or-repairs committed
  authority against the current journal tip at startup; the operator repair step is a
  concrete service method. The journal-absent limitation is **RETAINED-OPEN** (owner:
  Windows lane) with written reasoning below — it is not closed, and standalone fixture
  behaviour is not presented as production authority proof.
- (d) Candidate publication store boundary: the candidate route now refuses BEFORE
  publication on an over-limit resolved home, keeps full SHA256 artifact names, and
  canonical-read-backs both the request file and the artifact. Boundary regression
  (258 accept / 259 refuse) added in both languages.

## (a) Candidate ceremony end-to-end production caller

### The legacy-vs-production distinction (the decision this sub-item required)

- **Legacy Panel-direct path:** no candidate was ever published for the staged action.
  `ClockCandidateCheck` may still return true with no request file, because Panel
  Stage/Confirm itself is the authorization. This is the test-only absent-returns-true
  behaviour, and it stays confined to this legacy path.
- **Production candidate route:** the Panel published a candidate for this staged action.
  The request file **must still be the published file at Confirm time**. Absent =
  deleted-after-publish → refusal `operating_candidate_absent`. Different digest =
  substituted file → refusal `operating_candidate_digest`. The test-only absent-returns-true
  behaviour does **not** leak into production acquisition: `Loop.AcquireClockCandidateRequest`
  refuses on absence with `operating_candidate_absent`.

### Where each step happens (EA program → Controller → Panel → service)

1. **EA program entry (already existing):** `mt5/Experts/AZ03.mq5` `OnChartEvent` forwards
   chart events to `Controller.ChartEvent`.
2. **Review publishes (NEW, `Controller.mqh` `ChartEvent`):** clock actions reach the Panel
   only through `ReviewFile` (the Review button with a local input filename); there is no
   clock button. A successful Review that staged a `clock_lease_policy` or `clock_recovery`
   action now immediately calls `PublishStagedClockCandidateRequest`. Non-clock reviews
   publish nothing; a failed Review publishes nothing (early return). If publication fails,
   the stage is kept in the Panel but the failure is reported to the EA program, so the
   operator retries Review; Confirm can never mistake the failed publication for a
   published candidate (the Panel flag is clear on failure).
3. **Panel publication (`Panel.mqh`):** `PublishStagedCandidateRequest(challenge,
   journal_sequence, owner_generation, journal_digest, historical, digest, error)` builds
   the candidate from the pending staged action — request id
   `candidate-<GetTickCount64()>-<challenge nonce>`, expiry publication uptime + 60000 ms;
   for `clock_lease_policy` the historical map is the supplied current configuration clock
   map, for `clock_recovery` it is the proposal's own historical map; the staged policy
   stays unconfirmed. `PublishCandidateRequest` records the digest and sets
   `m_candidate_published` only on success, clearing both on failure. `Stage()` resets
   both (a new stage supersedes any earlier publication); `Cancel()` resets both;
   `Confirm()` deliberately keeps them, because `Controller.Apply` runs after Confirm and
   must still be able to require the published file. New accessors: `StagedRequest`
   (non-consuming copy of the staged request, for the ReviewFile route) and
   `CandidatePublished(digest)`.
4. **Controller production routes (`Controller.mqh`) — CORRECTED by ROUND18 Item 3
   (Item 2 finding F1):** `StageClockCandidate(request, error)` is NOT a production
   route: it has zero callers and is an available-but-unwired API (`Stage()` then
   `PublishClockCandidateRequest()`, if ever wired). Likewise
   `Panel.PublishStagedCandidateRequest` is test-only (its only caller is the native
   integration test); the two candidate-construction sites
   (`Controller.mqh:766` vs `Panel.mqh:124`) can drift, and that structural risk
   stays carried with the service/EA owner. The REAL production route is
   ChartEvent → `PublishStagedClockCandidateRequest(error)` (the ReviewFile path,
   current configuration clock map for a lease policy) → `PublishClockCandidateRequest`
   → `Panel.PublishCandidateRequest`. Bare `Stage()` remains the legacy
   in-memory-only path. If publication fails, the stage is still held but the flag
   is clear, so Confirm treats any file left behind as an ordinary present candidate
   (validated in full) or, if no file exists and no publication was attempted, as the
   legacy path; a failed publication now sets the attempted-publish latch (Item 3 (g)),
   so absent-after-failed-publish refuses instead of falling back to legacy.
   ReviewFile alone never publishes.
5. **Confirm gate (`Controller.mqh` `ClockCandidateCheck`):** the published gate runs first
   via `AZVerifyPublishedCandidateRequest` (new, `ClockProvisioning.mqh`): requires a full
   lowercase hex64 published digest; absent file → `operating_candidate_absent`; read via
   `AZReadCandidateRequestFile`; digest mismatch → `operating_candidate_digest`. The caller
   still runs full candidate validation after this gate; the gate only proves the file on
   disk is the file that was published.
6. **Service acquisition (`Services/Loop.mqh`):** `AcquireClockCandidateRequest(request,
   digest, error)` is fail-closed on absence (`operating_candidate_absent` — here "no
   request" means the operator ceremony was lost, not that no ceremony exists). A present
   request must be bound to this service, carry a clock action, have its retained artifact
   byte-identical (via `AZReadCandidateRequestFile`), and not be expired against system
   uptime (`GetTickCount64()` is machine uptime, comparable across EA and service processes
   on the same host). Only a successful acquisition arms result publication.
   **Production Step hook (NEW, `Loop.mqh` `Step` config block, file I/O only):** once per
   config pass, if a request file is present and not yet acquired, Step attempts acquisition;
   on failure the service keeps its historical path and retries at the next config pass
   (the operator re-publishes by re-Reviewing if the request expired). Homes without a
   request file take no action here at all.
7. **Result publication (`Services/Loop.mqh` `PublishClockCandidateResult`):** requires an
   acquired request; the result must name the acquired request id and digest, share its
   binding, and pass `AZProvisioningCandidateResultValid` (candidate status, evidence-local
   sequence 1, zero coverage); then publishes `clock-candidate-result.bin` via
   `AZPublishCommittedFile`. It does **not** mint a result from a ready frame (a ready frame
   fails shape validation) and never fabricates result files. **Retained limitation:** the
   candidate frame itself still comes from the producer candidate mode, which remains OPEN
   (Section C limitation L5). Until that mode exists, this publication path is wired and
   gated but cannot be fed a valid candidate frame from ordinary ready production, by
   design — Step does not call it, and no external fabrication is permitted. Owner: service
   owner.

### Initial AND recovery behaviour

Initial (lease policy) and recovery paths share the same route: the Review→publish step uses
the proposal's own historical map for `clock_recovery` and the current configuration clock
map for `clock_lease_policy`; the current challenge is read from `clock-challenge.bin` at
publication time and the 60000 ms expiry is publication uptime + 60000 ms in both cases.
A recovery candidate that expires before Confirm refuses at the gate exactly like an
initial one; the operator re-Reviews to republish.

## (b) Producer restart restoration as a production restore

`Loop.mqh` `ConfigureProducer` was rewritten in the relevant part (order otherwise
preserved):

1. Policy/map loaded check (unchanged). 2. Journal authority sequence (see (c)).
3. Challenge read and binding check (unchanged). 4. Proof store `Configure`, proof writer
`Configure` (unchanged). 5. Single lineage built from the operating policy (unchanged).
6. Writer `Begin(lineages)` — verifies the retained prefix and installs the retained head
(unchanged). 7. Producer `Configure(...)` with the fresh service instance and the challenge
frozen from `clock-challenge.bin` (unchanged).
8. **NEW restore block, before any pair and before `m_producer_configured=true`:** if
`m_proof_writer.HasHead()`, take the retained head, drive a fresh `CAZClockReplayCursor`
with `Advance()` in a loop (guard 1,000,000, same shape as candidate validation) until
READY, then call `m_producer.RestoreViewFromCursor(cursor, retained_head, error)`. A fresh
home (no retained head) skips the restore. On any restore failure `m_producer_configured`
stays false, so the producer is unusable until the next `ConfigureProducer` attempt; the
writer head is untouched by the failure.

Guarantees preserved by `RestoreView`/`RestoreViewFromCursor` (not re-implemented): retained
rows preserved exactly; the producer holds no lease at restore (restore refuses if one ever
exists) and is in gap with an empty coalesce group, so the next pair is a NEW pair under the
fresh challenge; the outage gap between the last retained row and the next fresh-pair step is
never backfilled; a retained head under a different policy/generation refuses (unknown
lineage), so a policy change cannot silently restore under the wrong policy and needs the
recovery path. Deliberate double verification at startup, documented in code: the writer
exposes no verified coverage, and only the cursor's READY output may restore, so the cursor
re-verifies the retained prefix the writer `Begin` just verified.

New Loop read-only accessors (tests and observability; they expose no lease revival):
`ProducerConfigured()`, `ProducerHasLease()`, `ProducerGap()`, `ProducerCoverage(coverage,
error)` (fails with `operating_producer_config` if not configured, otherwise delegates to
`m_producer.Coverage`).

Python mirror (`clock_producer.py`): `startup_restore_producer(fresh_producer, writer,
store, lineages)` — if `writer.head` has `last_sequence` 0, returns `None` (fresh home,
restore skipped); otherwise drives a fresh `ReplayCursor` via `reset_and_verify` then
`advance` (guard 100000) to READY, takes `ready_coverage()`, calls
`fresh_producer.restore_from_coverage(verified, head)`, and then asserts lease is `None`
and gap is `True`, failing with `operating_producer_restore` otherwise. It verifies nothing
from the store beyond what the cursor's READY already proved;
`restore_from_coverage` re-derives the coverage digest and refuses a mismatch.

## (c) Authority/export repair operational

### Why the stale case arises

An ordinary commit preserves the committed trailer but advances the journal sequence and
record digest (verified in `Journal.mqh` `Commit()`), so the old descriptor becomes stale
(not revoked: the tip still authorizes the same policy). Exports were previously refreshed
only on an operating policy/recovery Apply, so any ordinary later commit left the old
descriptor stale against `AZVerifyCommittedPolicyAuthority`, which requires the current
journal tip.

### Startup/restart sequence (NEW, `Loop.mqh` `ConfigureProducer`)

`ConfigureProducer` now calls `AZVerifyOrRepairCommittedPolicyAuthority` when `journal.bin`
exists, sets `m_operating_policy_journal_verified=true` and `m_operating_policy_repaired`
(observability only, accessor `OperatingPolicyRepaired()`) on success. The sequence is:
verify against the current journal tip; if (and only if) that fails, repair from the journal
tip via `AZRepairPolicyExportFromJournal` and verify again, exactly once. `repaired` is true
only when the repair path produced the passing verification; false on a first-try pass and
on every refusal. The helper returns true only after a full `AZVerifyCommittedPolicyAuthority`
pass against the tip.

Safety properties (documented in code): repair is not a Confirm and fabricates nothing —
its only source is the journal tip, so a torn, stale, foreign, or revoked export is replaced
by the tip-authorized export, never by caller bytes; a config-change-after-commit still
refuses on re-verification (repair publishes the same policy, so the config link still
fails); a corrupt journal still refuses (repair itself fails); a revoked export is repaired
to the CURRENT policy, never restored to the superseded one. Committed authority is never
relaxed and a stale descriptor is never accepted — it is replaced and re-verified.

### Callable repair method (CORRECTED: not an operator-invokable step)

`Loop.mqh` `RepairPolicyExport(error)` is a callable repair method — CORRECTED by
ROUND18 Item 3 (Item 2 finding F3): it is NOT an operator-invokable step. The service
program never calls it (it calls only `Step`); there is no operator trigger (button, CLI,
or service-program call) for this standalone step. The executable repair path in reality
is `ConfigureProducer`'s AUTOMATIC verify-or-repair sequence at startup, which a service
restart re-runs. `RepairPolicyExport` wraps `AZRepairPolicyExportFromJournal(m_home,
error)` and is available for a future service owner to wire to a real trigger. It
re-exports the ALREADY committed journal tip and nothing else; a home with no journal tip,
or a corrupt tip, refuses.

Python mirrors (`clock_adoption.py`): `operator_repair_export(journal)` →
`export_authorized_policy_with_descriptor(journal)`; `service_startup_policy(journal,
exported_policy, exported_authority, *, allow_descriptor_only=False)` → returns
`(policy, repaired, mode)` where mode is `"verified"`, `"repaired"`, or
`"descriptor_only_retained_open"`. Mirror caveat documented in code: config is bound in the
mirror only through exact policy == trailer-policy equality, so the mirror re-verification
passes exactly when the tip policy equals the repaired policy.

### Journal-absent acquisition limitation: RETAINED-OPEN (owner: Windows lane)

**Decision: retained-open, not closed.** Reasoning, written in `ConfigureProducer()` and in
the `m_operating_policy_journal_verified` member comment: tightening journal-absent homes
to refuse would brick standalone/test homes and any deployment whose journal lives outside
the service home, and the production-home equality (service home IS the EA owner directory,
which always carries `journal.bin`) is still unconfirmed on the real host. Closure
condition: confirmation of that equality on the real service host, after which the
else-branch must refuse instead of setting the flag false. Until then, descriptor
verification plus binding/config/map linkage is the journal-absent gate, and it must never
be presented as journal-tip proof. Standalone fixture behaviour is not proof of the
production authority gate. This supersedes no earlier claim: the limitation was carried open
as Section C L4 and remains open here.

## (d) Candidate artifact publication store boundary

`ClockProvisioning.mqh` changes, consistent with the 258 resolved-UTF16-unit bound (the
P1 store/writer fix did not cover this route):

- `AZPublishRawArtifact()` now does a canonical read-back, inlined (because
  `AZReadRawFile` is defined below it in the file): after `FileMove`, it re-opens the
  published path, reads the bytes, and byte-compares with the payload; on
  unavailable/mismatch it fails with `operating_publish_readback`. A publication the store
  reports as successful but whose final bytes differ (the build-6230 FileMove truncation
  behaviour on over-limit paths) is a failed publication, never a success; the caller must
  not use the returned name/digest. The path-capacity preflight stays with the caller,
  which knows the resolved home.
- `AZPublishCandidateRequest()` rewritten with deliberate boundary order:
  1. Encode + digest; digest must be a full lowercase hex64 (`AZOperatingIsHex64`).
  2. `AZOperatingProofHomeCapacity(home, error)` **before any publication** — an over-limit
     home refuses with nothing written (no request file, no artifact).
  3. Publish `clock-candidate-request.bin` via `AZPublishCommittedFile`, then read it back
     via `AZReadCommittedBinary` and byte-compare; mismatch → `operating_publish_readback`
     before any artifact publication.
  4. Create `clock-proof` / `clock-proof/artifacts` directories, publish the artifact at
     `clock-proof/artifacts/<full 64-hex digest>` via `AZPublishRawArtifact` (never
     truncated to fit).
  5. Final canonical verification via `AZReadCandidateRequestFile` (wrapped file + artifact
     identity); digest mismatch on read-back → `operating_publish_readback`. A failed
     read-back is a failed publication even though files may remain on disk: the caller
     must not use the digest, and the home is torn until repaired.
  The capacity preflight requires the home to end with a separator, consistent with the
  writer preflight; all homes in the codebase end with a separator via `AZStorageDirectory`.

Python mirror (`clock_adoption.py`): `publish_candidate_request_checked(request, files, *,
home, common_data_path=None)` — `files` is an in-memory home (path → exact bytes); `home`
is the resolved-home string for the capacity preflight (absolute home, or relative home
resolved against `common_data_path`). Order mirrors native: canonical-JSON payload, SHA256
digest (must be hex64), `proof_home_capacity(home, common_data_path)` **before any write**
(refusal leaves `files` unchanged), write request file + artifact under the full digest,
then `_readback_candidate_files` byte-comparison before returning the digest.
`_readback_candidate_files` requires request file and retained artifact to both equal the
published payload bytes exactly, else `operating_publish_readback`.
`acquire_candidate_request(files, *, home, binding)`: absent file →
`operating_candidate_absent` (fail-closed); otherwise JSON-decode, SHA256 digest, read-back
check, binding match, action must be `clock_lease_policy` or `clock_recovery`; returns
`(request, digest)`. Only an acquired pair arms result publication.
`published_candidate_gate(files, *, home, published_digest)`: if `published_digest` is not
None, the file must be present (`operating_candidate_absent` otherwise) and its digest must
equal the published digest (`operating_candidate_digest` otherwise), returning `(request,
digest)`; if `published_digest` is None, returns `None` only when no file exists (legacy
path), and returns `(request, digest)` for the caller's full validation when a file is
present without a published digest — never silently passed.
`publish_candidate_result_checked(files, *, home, acquired, result)`: requires a non-None
acquired pair; result must name that request id and digest and share its binding; frame
must have `clock_status == "candidate"`, `sequence == 1`, and empty `coverage_rows`, else
`operating_candidate_coverage`; writes `clock-candidate-result.bin` and read-back compares.
It does not mint a result from a ready frame.

## Files changed (all under `~/workspace/az03/5e67416/`)

Production code:

- `mt5/Include/AZ03/ClockProvisioning.mqh` — raw-artifact read-back, candidate publication
  boundary order, `AZVerifyPublishedCandidateRequest`,
  `AZVerifyOrRepairCommittedPolicyAuthority`.
- `mt5/Include/AZ03/Panel.mqh` — published flag/digest, Stage/Cancel reset, Confirm
  retention, `StagedRequest`, `CandidatePublished`, `PublishStagedCandidateRequest`.
- `mt5/Include/AZ03/Controller.mqh` — published gate in `ClockCandidateCheck`,
  `StageClockCandidate`, `PublishStagedClockCandidateRequest`, Review→publish wiring in
  `ChartEvent`.
- `mt5/Include/AZ03/Services/Loop.mqh` — candidate members, `ConfigureProducer`
  verify-or-repair + restore block, Step config-block acquisition hook,
  `AcquireClockCandidateRequest`, `CandidateRequestAcquired`,
  `PublishClockCandidateResult`, `RepairPolicyExport`, `OperatingPolicyRepaired`,
  producer read-only accessors, retained-open member comment.
- `src/az03_native/clock_adoption.py` — `operator_repair_export`,
  `service_startup_policy`, `publish_candidate_request_checked`,
  `_readback_candidate_files`, `acquire_candidate_request`, `published_candidate_gate`,
  `publish_candidate_result_checked`.
- `src/az03_native/clock_producer.py` — `startup_restore_producer`.

Native tests (all NOT RUN):

- `mt5/Tests/AZ03/ClockProvisioningCases.mqh` — `AZProvPadRelative` helper (no asserts
  inside) + 5 asserts.
- `mt5/Tests/AZ03/ClockIntegrationCases.mqh` — (c) 3 asserts, (a) Panel 2 asserts,
  (b) startup-order 1 assert.
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — `CAZRuntimeFakeObservationSource` (no asserts
  inside), `AZRound18RestartHome` helper (no asserts inside) + 6 asserts.

Python tests:

- `tests/test_az03_native_round18_item2.py` — new, 14 tests.

Registry:

- `mt5/Tests/AZ03/suites.json` — updated (see below).

No previous report was modified. No tree other than `~/workspace/az03/5e67416/` was touched.

## Production call-site evidence (grep, verified at report time)

Zero production callers remaining for any wired helper would be a FAIL of this work. None
remains at zero:

- `PublishClockCandidateRequest` (defined `Controller.mqh:766`) — CORRECTED by
  ROUND18 Item 3 (F1): its production caller is
  `Controller.PublishStagedClockCandidateRequest` (`Controller.mqh:759`) via the
  EA-program entry `Controller.ChartEvent` (`Controller.mqh:1080-1085`,
  `object=="AZ03.Review"`). `Controller.StageClockCandidate` (`Controller.mqh:747`)
  is an unwired wrapper with zero callers, not a production caller, and
  `Panel.PublishStagedCandidateRequest` is test-only; the production call chain is
  ChartEvent → `PublishStagedClockCandidateRequest` →
  `PublishClockCandidateRequest` → `Panel.PublishCandidateRequest`
  (`Panel.mqh:97`) → `AZPublishCandidateRequest`.
- `RestoreViewFromCursor`: production caller `Loop.ConfigureProducer` restore block
  (`Services/Loop.mqh:907`); `RestoreView` is called by `RestoreViewFromCursor` itself plus
  native test callers (`ClockProducerCases.mqh`, `ClockIntegrationCases.mqh`).
- `AZRepairPolicyExportFromJournal` (defined `ClockProvisioning.mqh:537`) —
  CORRECTED by ROUND18 Item 3 (F3): its production caller is
  `AZVerifyOrRepairCommittedPolicyAuthority` (`ClockProvisioning.mqh:568`), itself called
  by `Loop.ConfigureProducer` (`Services/Loop.mqh:859`) at startup. `Loop.RepairPolicyExport`
  (`Services/Loop.mqh:976`) also calls it but is itself unwired (zero callers), so it is
  not a production caller chain.
- `AZPublishCandidateRequest`: production caller `Panel.PublishCandidateRequest`
  (`Panel.mqh:97`), reached by the ChartEvent Review wiring via
  `PublishStagedClockCandidateRequest` (the `StageClockCandidate` route is unwired;
  see the corrected bullet above).
- Service acquisition in production: `Loop.Step` config block
  (`Services/Loop.mqh:1089`) attempts `AcquireClockCandidateRequest` when a request file
  is present and not yet acquired; result publication's production trigger awaits the
  producer candidate mode (Section C L5, retained-open — see Limitations).

## Test evidence

### Native — NOT RUN (all 17 new asserts, WINDOWS-PENDING)

- `ClockProvisioningCases.mqh` — 5 new asserts: helper `AZProvPadRelative` grows a pad
  segment under a tester root until the resolved home is exactly a target UTF16 length.
  `round18_candidate_overlimit_refuses_before_publication`: resolved 173 (artifact
  destination 259) → publish fails with `operating_path_capacity`, resolved length 173,
  digest length 64, and neither `clock-candidate-request.bin` nor
  `clock-proof/artifacts/<digest>` exists. `round18_candidate_atlimit_publishes_full_digest_with_readback`:
  resolved 172 (destination 258) → publish succeeds, digest is hex64, request file and
  full-digest artifact file exist, `AZReadCandidateRequestFile` round-trips with the same
  digest and request id `req-1`. `round18_published_candidate_gate_pass`,
  `round18_published_candidate_substituted_refused` (digest `0`*64 →
  `operating_candidate_digest`), `round18_published_candidate_deleted_refused` (after
  `FileDelete` of the request file → `operating_candidate_absent`).
- `ClockIntegrationCases.mqh` — 6 new asserts. (c) block, immediately after
  `clockint_policy_confirmed`: an ordinary Pause commit via `controller.Stage` +
  `controller.Confirm` (stages no operating trailer).
  `round18_ordinary_commit_makes_export_stale` (Pause confirmed, then
  `AZVerifyCommittedPolicyAuthority` fails with `operating_policy_stale`),
  `round18_startup_repairs_stale_export_from_tip`
  (`AZVerifyOrRepairCommittedPolicyAuthority` succeeds with `repaired == true`),
  `round18_repaired_export_verifies_against_new_tip` (full tip verification passes again).
  This block runs before the challenge/marker/writer/Timer steps; repair re-publishes the
  same policy with a new descriptor, which the later Timer adoption does not depend on (it
  uses the journal trailer, not the export files). (a) Panel block, after the Section C
  candidate/restore blocks, using `CAZPanel` configured on the candidate home `schome`
  with `visible=false` (skips chart-object calls):
  `round18_panel_staged_candidate_published` (Stage a `clock_lease_policy` action, then
  `PublishStagedCandidateRequest` succeeds, `CandidatePublished` returns true with the same
  digest, request file exists, `AZReadCandidateRequestFile` round-trips with the same digest,
  action `clock_lease_policy`, policy id `policy-1`),
  `round18_panel_new_stage_clears_published_flag` (staging a `Pause` action afterwards
  makes `CandidatePublished` return false). (b) production-startup-order block, same
  location — the exact `ConfigureProducer` restore order at component level (the Loop method
  itself is exercised in the services suite):
  `round18_production_startup_restore_preserves_rows_without_lease` (fresh writer `Begin`
  on the gap-stream home `ghome`, fresh producer `Configure` under service instance
  `svc-ci-2` and a fresh challenge, fresh cursor driven to READY via `AZCIReplay`, then
  `RestoreViewFromCursor`; asserts READY, restored, coverage equals `gcov`,
  `!HasLease()`, and `Gap()` true).
- `ServiceRuntimeCases.mqh` — 6 new asserts. Helper `CAZRuntimeFakeObservationSource`
  (implements `IAZClockObservationSource`; `Quote` always fails with
  `operating_source_tick`, `UptimeMsc` returns 0, `ProcessMarker` fails):
  `ConfigureProducer` only stores the source pointer during Configure/restore and calls
  `Quote` only later during `PairStep`, so a never-quoting source proves the restore path
  without ever establishing a pair. Helper `AZRound18RestartHome(home, binding, rows, error)`
  provisions a fresh standalone home with magic `9819` via `AZOperatingLoopProvision`,
  drives one legacy operating pair through it (Steps at `t0 = 1767672000` and `t0+1`, same
  Date-header pattern as the existing loop cases), requires `OperatingLeaseValid()` and
  exactly 1 coverage row, and returns the home/binding/row count. The local producer — and
  with it its journal session, which denies deletion while held — is destroyed on return,
  so the caller may delete `journal.bin`. **Design correction made during implementation:**
  the first draft restarted a loop on the original `AZOperatingLoopCases` home, but that
  home's journal is a producer event journal created by `CAZServiceProducer.Configure`
  (owner directory = loop home) and carries **no operating trailer**, so
  `ConfigureProducer`'s journal-tip verification and repair would both refuse with
  `operating_policy_authority_absent` — correctly fail-closed, but useless as a restore
  test. The helper home plus journal deletion gives a genuine journal-absent standalone
  home instead. Do not "fix" this by weakening the journal-tip check. Restart block inside
  `AZOperatingLoopCases`, after `operating_loop_proof_flushed_before_publication`:
  `round18_restart_home_provisioned`, `round18_restart_journal_absent_home`
  (`FileDelete(home + "journal.bin")` succeeds and the file no longer exists),
  `round18_restart_loop_configured` (new `CAZServiceLoop` with the fake observation source,
  delivery disabled, fake transports reused), `round18_service_acquisition_absent_refused`
  (`AcquireClockCandidateRequest` before any Step fails with `operating_candidate_absent`),
  `round18_restart_producer_restored_without_lease` (after one Step at `t0`, which runs
  `ConfigureProducer` through `OperatingProducerStep` then fails the pair at the
  never-quoting source: `ProducerConfigured()` true, `!ProducerHasLease()`,
  `ProducerGap()` true, and `!OperatingPolicyJournalVerified()` — the retained-open
  descriptor-only behaviour, documented as such),
  `round18_restart_producer_coverage_preserved` (`ProducerCoverage()` rows equal the
  retained row count, 1).

Literal `AZAssert(` recount (comment/string-stripping script, same method as the baseline):
provisioning 75 → 80 (+5), integration 70 → 76 (+6), services 151 → 157 (+6),
clock_producer 84 → 84 (0), controller 185 → 185 (0). The services +6 relies on the new
asserts being straight-line and executed exactly once per suite run (see Limitations).

### Python — RUN, exact counts

- New file `tests/test_az03_native_round18_item2.py`: **14 passed, 0 failed, 0 skipped**
  (5 (a) + 3 (b) + 4 (c) + 2 (d)). Coverage: (a) publish→acquire→result end-to-end,
  service acquisition absent refusal, published gate absent/substituted refusal and legacy
  `None`, result without acquisition refusal, result from a ready frame refusal, result
  with wrong digest refusal, torn-artifact acquisition refusal; (b) production startup
  restore (retained rows, lease `None`, gap `True`, second restore refusal), fresh home
  returns `None`, wrong-policy restore refusal; (c) ordinary-commit stale → startup
  repaired `True`, verifies, same policy, commit count advances only by the ordinary commit
  (not by repair), superseded export repaired to the CURRENT policy, operator repair is not
  a Confirm (commit count unchanged), journal-absent default refusal vs explicit
  `allow_descriptor_only=True` returning mode `"descriptor_only_retained_open"`; (d)
  absolute-home 172/258 accept vs 173/259 refuse with `files` unchanged, relative-home
  172/173 via the same padding approach, full hex64 digest and full-digest artifact name,
  corrupted artifact refusing at acquisition.
- Focused regression set (new file + Section C, clock_adoption, sectionB,
  clock_producer, clock_producer_extra, coalesce_digest_p2, controller_recovery_p2p4,
  operating_certification, path_bound_p1p3, controller, sectionA, broker_driver):
  **251 passed, 1 skipped, 0 failed** — exactly the Section C review's 237 focused tests
  plus the 14 new ones; the 1 skip is pre-existing.
- Scoped Ruff on the touched Python files (`src/az03_native/clock_adoption.py`,
  `src/az03_native/clock_producer.py`, `tests/test_az03_native_round18_item2.py`):
  **all checks passed**.
- The full pytest suite was NOT run and is NOT claimed: it remains environmentally blocked
  on this partial tree (missing legacy `test_h1_m5` modules), and the stale activation
  accounting test expecting 332 vs registry 334 predates this work. No failure in the
  focused set was classified as unrelated-scope; there were none.

### Brace/paren/bracket balance (NOT compilation)

With a proper string/comment scanner, all seven touched `.mqh` files balance exactly
(`ClockProvisioning.mqh` 519/519, 50/50, 45/45; `Panel.mqh` 138/138, 24/24, 1/1;
`Controller.mqh` 920/920, 157/157, 87/87; `Services/Loop.mqh` 766/766, 151/151, 86/86;
`ClockProvisioningCases.mqh` 385/385, 14/14, 69/69; `ClockIntegrationCases.mqh` 941/941,
42/42, 218/218; `ServiceRuntimeCases.mqh` 715/715, 19/19, 76/76). **Balance is NOT
compilation and proves nothing about MT5 acceptance.**

## suites.json before/after (baseline re-verified before editing)

| Suite | Before | After | Delta |
|---|---|---|---|
| clock_provisioning | 76 | 81 | +5 |
| clock_integration | 71 | 77 | +6 |
| services | 348 | 354 | +6 |
| clock_producer | 85 | 85 | 0 |
| controller | 334 | 334 | 0 (no controller asserts added, deliberately — controller uses executed-count semantics) |
| **Total** | **3650** | **3667** | **+17** |

The 3667 total is a **prediction** until Windows runs the suites and reports observed
counts. The services +6 assumes straight-line single execution of the new asserts; the
integration +6 and provisioning +5 use the literal+1 harness convention.

## Guard check

No guard constant was changed and no test was weakened: 258 bound, 600/300/3000 limits,
2000 ms agreement, `release_producer_unavailable`, Tester-only EffectiveLive, 1 GiB/record/
batch limits, USD1000/order, TP 2.25R, structural SL, liquidity BE, regional locks, daily
3%, floor 90000, buffer 200 — all untouched. Existing asserts were not altered; one
existing Section C candidate-publish assert now runs through the capacity-checked,
read-back-verified publication path, which is a strengthening, not a weakening. No
private bindings/journal/ledger/account/credential/key/binary/`.tmp` content appears in
this report.

## Limitations explicitly retained, with owners

1. **Native compilation unproven, all 17 new native cases NOT RUN** (owner: Windows
   operator). Windows must run the guarded native invocation and the new suites on the
   exact frozen source and report compiler results and observed counts before any runtime
   count is claimed. 3667 is a prediction until then.
2. **Producer candidate mode still OPEN** (owner: service owner; Section C limitation L5).
   `PublishClockCandidateResult` is wired and gated, but no producer candidate mode exists
   to mint a valid candidate frame; a ready frame is refused by design. Result publication
   must not be presented as a complete candidate-production path, and Step deliberately
   does not call it.
3. **Journal-absent acquisition RETAINED-OPEN** (owner: Windows lane). Closure condition:
   confirmation on the real service host that the service home IS the EA owner directory.
   Until then, descriptor-only loads must never be described as journal-tip proof.
4. **Section C M1 not fixed here** (owner: whoever next touches candidate validation):
   native `AZValidateClockCandidate` still does not compare replayed coverage to the
   frame's claimed (empty) coverage. Item 2 did not change candidate validation itself.
5. **No baseline diff available in this tree** (owner: parent/coordinator at push time):
   the tree carries no `.git` metadata, so the changed-file set must be confirmed by a
   push-time diff against remote head `5e67416` before any push. No push has been made or
   authorised in this task.
6. **Services registry convention caveat:** the services +6 relies on the new asserts being
   straight-line and executed exactly once per suite run; Windows observed counts are the
   authority, not this arithmetic.
7. **Integration (c) test caveat:** the Pause-commit repair block assumes the fixture
   controller's Pause Confirm commits an ordinary state (no operating trailer staged) and
   that the fixture account snapshot timing matches the config/policy confirms that already
   pass in the same block; WINDOWS-PENDING like every other new native assert.
8. **Integration (b) test caveat:** the integration startup block drives the
   `ConfigureProducer` restore order at component level; the Loop method itself is exercised
   only in the services restart block. Both are NOT RUN.
9. **ChartEvent publish-failure behaviour (new, by design):** a failed Review-time
   publication keeps the stage and reports failure to the EA program; the operator must
   retry Review. This is fail-closed (no published flag, no Confirm-time pass), but the
   retry step is operator action, not automatic.
10. **Step acquisition retry cadence:** acquisition is attempted once per config pass
    (300 s, or 60 s after a config failure), not on every Step; an expired request therefore
    refuses until the operator re-Reviews. This is the documented recovery path, not a
    silent retry of a stale candidate.

## Windows must do (explicit)

Windows must, on the exact frozen source: compile the EA and service (0 errors / 0 warnings
is the prior bar, not a result claimed here); run the guarded native invocation; run the
new suites and report observed counts per suite and total against the 3667 prediction;
confirm the Review→publish→acquire→Confirm flow end-to-end on a real home; and confirm or
refute the journal-absent closure condition (limitation 3) on the real service host.
Until those results exist, this item is code-complete only, and no release, Observe
acceptance, or Live claim follows from it.
