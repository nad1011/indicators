# AZ03 operating clock design — proposed, approval pending

Date: 2026-10-30. Scope: Task 1 design gate and the separately approved Task 2.
This is not clock implementation authority or an applicable configuration.
Independent design re-review and explicit user approval are required before
changing clock behavior. Task 1 and rollout milestone A remain incomplete.
Task2 was approved2026-10-30 and implemented separately in `1fc2e3f`; Telegram
remains off. Clock design fix round1 addresses I1/I2/I3/M1 only.

## Evidence and present blockers

The retained ROUND11 proposal expires at **2026-10-30T06:55:08Z**. Keep its
original bytes, historical rows and `ready_to_apply=false`. Its historical
correlation is not a future clock rule.

A read-only capture at **2026-10-30T08:35:46.837613Z** matched the bound MT5
account and build6230. It found **0 positions and 1 order**, 2500 M5 bars,
128 H1 bars, 101 deals and 106 historical orders. Two independently requested
UTC references passed the existing duration/cache/local-check rules. The quote
was approximately 10800 seconds ahead of machine UTC. The quote changed across
the rates read, so this is diagnostic evidence, not a synchronized native feed
observation, startup attestation or certified ledger projection. Capture SHA256:
`64266e340ed90098d9d68cf24b6625fb00f4ddbe8646a562e7a62e395fa1ad9b`.
Raw binding, account, orders, economics, rates and history remain private under
`%LOCALAPPDATA%/AZ03-Native-Setup/20261030/task1-readonly-083545/`.

Official sources retrieved on 2026-10-30:

| Source | Published statement | What it does not establish |
| --- | --- | --- |
| [Market Trading Hours](https://the5ers.com/faqs/market-trading-hours/), updated June10,2026 | EET; GMT+2 winter, GMT+3 summer | Exact start/end instants or a jurisdiction's DST calendar |
| [Chart time zone](https://the5ers.com/faqs/why-does-my-chart-show-a-different-time-zone/), updated June9,2026 | MT5/cTrader server GMT+2 standard, GMT+3 daylight time | Dated operating intervals for this bound server |
| [Official chart FAQ API](https://wp.the5ers.com/wp-json/wp/v2/faqs/8627), modified `2026-06-09T14:55:38` GMT | Same standard/daylight wording | A dated broker transition schedule |

Raw pages, headers, acquisition times, official WordPress searches for daylight,
server time and summer time, failed retrievals and extracted visible text are in
`%LOCALAPPDATA%/AZ03-Native-Setup/20261030/task1-official-clock/`.
Market-hours raw SHA256:
`b01d8b22cfe30d36f8fdd579de5f7bfde93ec07a44c06d8449dc4ffd898f05da`;
chart FAQ API SHA256:
`7eae590e62c1fa22a32934db6c04361fb85398bedd7746e693372b076a749f9c`.
An article update date is not an offset interval. Searches found no dated broker
operating interval; this is a bounded search conclusion, not proof none exists.
Neither EU nor New York transition dates may be substituted.

Current blockers: the pending order violates the existing complete-flat
maintenance gate; the gap after the old proposal's endpoint has no approved
continuous mapping; no usable new proposal has been prepared; the operating model
below requires amended-design re-review and is unapproved/unimplemented. No order should be canceled by this
task. Fresh economics and a complete reconciled ledger must be captured again at
the eventual configuration ceremony.

## Options and recommendation

1. Prefer dated official broker intervals if subsequently supplied. Use finite
   rows covering warmup, actual Confirm and the intended operating window. Keep
   explicit gaps; renew through existing Observe/full-flat Review/Confirm before
   expiry. This needs no automatic map extension.
2. Recommended alternative for review: an immutable historical map plus a
   separately authorized **operating clock lease**, with a durable observed
   coverage journal. This introduces a bounded inference from fresh independent
   UTC and continuously observed bound quotes. It is a new explicit operating
   assumption, not historical evidence or broker DST certification.
3. Retain bounded historical-only behavior and stop rollout until dated evidence
   arrives. Extending TTL or setting `verified=true` does not solve coverage.

Approve option2 only if its bounded inference, same-offset refresh with exposure,
new wire/state version and conservative outages are acceptable. Option2 alone
does not solve today's historical bootstrap gap or pending order.

## Fixed invariants

USD1000 price risk based on original100k; costs additional;
TP2.25/structuralSL/liquidityBE/regions/multiple positions/daily3%/floor90000/
buffer200/aggregate guards unchanged. Keep `AZClockMap`, `AZClockAppend` and
`AZServiceClock`; the old historical-only entry points retain their exact rules.
The frozen reference, migration artifact, consumed UTC timestamps, consumed
regions, attempts, completed-close watermark and original quality flags remain.
No clock proof grants Live authority. No service/EA attachment, trading, SLTP,
Telegram delivery or production installation follows from approving a document.

## Historical map and explicit authorization

`AZLocalConfiguration.clock` remains the operator-confirmed historical map.
Its exact binary digest binds every lease. `clock_extension` retains all existing
guards: requested Observe, confirmed configuration, complete reconciled flat
account (including orders and native state), resolved intents/manual amendments,
unchanged non-clock configuration and byte-identical historical prefix.

Add a separate native Review/Confirm action `clock_lease_policy`. It authorizes
only one current offset and the finite limits below, bound to configuration
ID/version, build/reference, historical-map digest and a new policy generation.
Initial authorization and any changed offset/policy require the same existing
Observe/full-flat/resolved guard. Confirm rechecks a freshly acquired lease at
the actual fresh bound quote; Stage success does not imply Confirm success.
Changing an offset never modifies a consumed historical row.

Bootstrap must supply independently reviewed finite historical evidence through
all required warmup endpoints, successor opens and the migration watermark.
The first accepted operating quote must overlap that mapping consistently. A
post-gap live sample cannot bridge the gap retrospectively. If no overlap can be
proved, refuse initialization rather than begin with incomplete warmup. The
current capture is insufficient for this bootstrap; no operational readiness is
claimed.

## Acquisition, lease and renewal

Use the two existing HTTPS UTC sources: Cloudflare trace and Google generate_204.
Keep expected statuses200/204, no cached response (`Age` absent/0, no cache HIT),
each request <=3000ms and <=2000ms source disagreement after projecting both
samples to the same monotonic observation. Keep at most one HTTP request per
service Step. Sample a fresh tick of the exact bound symbol before and after
each request; raw broker time is never machine UTC or an assumed DST rule.

At policy authorization, exactly one candidate offset from `{7200,10800}` must
fit both UTC references and quote midpoints within2000ms; ambiguous/no candidate
refuses. These candidates come from official wording, not an inferred calendar.
The lease's accepted offset must equal the operator-authorized offset; acquisition
never adopts a different offset automatically.

Lease validity is half-open: observed UTC <= now UTC < expires UTC, with
`expires_utc=observed_utc+600`. Renew every300 seconds; after a failed request
retry after60 seconds while a previous still-valid lease may remain valid. A
failed refresh never changes that previous lease's original expiry. HTTP Date
rounding is included in the2000ms tolerance. A machine-clock jump cannot renew
anything. Within one process, use a monotonic clock anchored at acquisition for
elapsed time, and compare each fresh bound quote to its predicted UTC+offset.

Poll the bound quote each service Step (target1 second). Require monotonic elapsed
between observations <=3000ms and quote time no more than3000ms behind the
anchored UTC estimate. Repeated ticks do not advance coverage. A backwards quote,
offset disagreement >2000ms, a skipped observation >3000ms, a stale quote, an
expired lease or a monotonic discontinuity ends continuation and blocks new
entries and new time-dependent strategy processing. These deliberately strict
limits may interrupt thin markets; no availability is promised by this design.
A system stall or blocked network Step exceeding this limit must create a gap,
not fabricate the missing interval.

The lease predicts at most600 seconds of unchanged offset; it does not prove
the broker cannot change time between samples. Continuous quote/elapsed checks
detect observed discontinuities and bound that inference. A broker change and
reversal entirely between observations is outside this evidence's resolution.
This limitation must remain visible in operating/release evidence.

## I1 — EA runtime freshness, including a frozen quote/publication

`CAZClockRuntime` is a process-local object owned by the EA, never a restored
state field or caller-supplied UTC. Its production elapsed source is
`GetTickCount64()` (Windows uptime milliseconds, common to service and EA on the
same host). Tests inject a fake monotonic source only through the harness.
Machine UTC is not a freshness input. A lower uptime counter invalidates the
context; elapsed anchors are never portable across a reboot or process restart.

On EA Init, create a fresh unpredictable `consumer_instance` and challenge nonce;
publish a committed `clock-challenge.bin` containing binding, owner generation,
consumer instance, nonce and issued uptime. Do not reuse either from disk.
On service Init, before any usable publication, atomically write
`clock-process.bin` containing a fresh `service_instance` and start uptime.
The service must echo the current challenge in a new frame only after a new
two-source pair begun after that challenge. This handshake binds the process
instances, not a new signing identity or release authority.

Every operating service frame carries `service_instance,consumer_instance,
challenge_nonce,produced_uptime_msc,pair_uptime_msc,proof_head_sequence,
proof_head_digest` and the lease/coverage. Read the process marker before and
after reading the frame; mismatch/change refuses. On every Confirm, readiness
and send-time check, read current uptime and require all of:

- Current process/challenge/owner binding matches the local runtime and frame;
  a newly observed service instance invalidates the old context immediately.
- `0 <= uptime-produced_uptime_msc <= 3000`, and the EA has run the freshness
  check within3000ms of its previous successful check; equality is allowed,
  larger elapsed time starts an uncovered gap and requires a fresh pair.
- `0 <= uptime-pair_uptime_msc < 600000`. Derive UTC milliseconds solely as
  `lease.observed_utc*1000 + uptime-pair_uptime_msc`, anchored to that pair's
  normalized UTC. The lease's half-open UTC expiry must also hold.
- A current native bound quote agrees with that anchored UTC plus authorized
  offset within2000ms and is no more than3000ms stale. It cannot reset either
  elapsed timer. A repeated frame or quote never updates produced/pair times.

An unchanged frame and frozen quote therefore fail after3000ms even if their
saved broker/UTC epochs remain inside the lease; they also fail at600000ms.
An absent/stopped service is detected within this3000ms bound, not at the instant
its process stops. A service restart invalidates on its committed startup marker
or frame-age bound, whichever is observed first. EA-only restart starts with no
authority and a new challenge; service-only restart needs a new instance/pair
echoing that challenge. Neither restarts lease duration or fills an outage.

`CAZClockRuntime.Accept` validates the actual committed frame, marker, challenge
and proof head; only it can install an in-memory anchor. `Now` reads uptime and
the current bound quote again, checks these limits, and returns derived UTC.
Confirm/readiness/send call `Now` independently without cached success. A source
sequence/digest check remains necessary but cannot replace this runtime check.
The service publishes fresh quote/proof frames on each valid Step even without
a new UTC pair; it cannot refresh `pair_uptime_msc` before a successful renewal.
Here `proof_head_sequence/proof_head_digest` name the embedded head's
`last_sequence/last_digest`, not extra duplicate wire fields. Frame and lease
pair uptime and all instance/challenge fields must match exactly.

## Durable coverage and bar semantics

Each contiguous valid quote observation advances an append-only coverage segment
`[server_from,server_until)` and its equal-length UTC image, carrying the policy
generation, offset and lease proof IDs. Its upper bound is the last actually
validated quote second+1, never the future lease expiry. Adjacent same-offset
segments can coalesce only while retaining a digest of their proof chain. A lease
gives a bounded permission to observe; it does not pre-create future bar history.

Construct a temporary effective mapping from the original map plus committed
observed segments. Keep this derived view distinguishable from configuration
bytes. Validate all server/UTC overlaps: original intervals win only if exact
mapping agrees; conflicting overlap refuses the whole extension. Gaps remain
uncovered. Repeated wall time with two UTC images is ambiguous and refused.
No new generation can backtrack below the durable consumed UTC watermark.

Before a completed M5/H1 bar is consumed, its open, nominal close and observed
successor open must all have unique mappings in that effective view. The entire
bar span must be continuously covered; equal endpoint offsets alone do not
bridge an internal gap. Require mapped close-open exactly300/3600 seconds and
mapped successor >=close, with the existing native-successor observation rule.
A developing H1's future close remains unnecessary; use its actually observed
open for availability. Never delay/replace a source signal with a later entry:
if required evidence was unavailable at its normal source-close decision, record
the unavailable decision and keep it unavailable rather than replaying it as a
new current signal. Raw bars/flags are retained.

The controller accepts a service generation and its new coverage into its normal
durable transaction **before** any corresponding feed/strategy watermark advances.
Persist historical digest, policy generation, accepted lease/coverage sequence,
previous digest, complete covered intervals, proof head and last accepted
server/UTC watermarks, using the retained records below. Do not prune coverage
needed by checkpoints, accepted evidence or replay. Bound persisted segments
at512; exhaustion blocks until an explicit reviewed archival procedure exists.
Do not silently drop rows or reset scope.

On restart, validate the entire hash/prefix chain and restore exact watermark,
regions, attempts and coverage. Monotonic anchors do not survive process restart:
the old lease cannot authorize new observations even before its nominal expiry.
Require a fresh two-source pair and current quote. Previously consumed mappings
remain valid; the outage is uncovered. Continuing after an uncovered restart gap
requires independently evidenced historical append through existing full-flat
maintenance using the cross-digest recovery transaction below, or remains
blocked. No endpoint-only inference fills a lost sample.

## I2 — Retained proof records, replay and coalescing

Durably retain actual record preimages under the existing bound Common Files
home, in `clock-proof/`. A digest alone never substitutes for these records.
Each `AZClockProofRecord` uses canonical native BinaryIO field order:
`binding; long sequence; string lineage_id,kind,previous_digest;
uchar payload[]; string digest`. Payload is the exact typed encoding below;
`digest=SHA256` of all preceding fields, including its length-prefixed payload,
excluding only `digest`. Sequence starts1 per bound proof stream and advances
globally across service/policy/history generations; previous digest is empty
only for record1. No service restart resets it. No JSON normalization is involved.

Allowed payloads and exact field order:

- `quote`: `AZClockQuoteProof`: string symbol; longs
  `server_msc,observed_uptime_msc,active_lease_record`; doubles `bid,ask`.
  Each continuity observation retains its actual values; repeated ticks can be
  recorded but cannot advance coverage. `active_lease_record=0` is allowed only
  for before/after HTTP acquisition quotes; it cannot authorize a coverage step.
- `http`: `AZClockHttpProof`: string source; int status; strings
  `response_headers,response_body_sha256`; longs `request_start_uptime_msc,
  request_end_uptime_msc`; `AZClockQuoteProof before,after`. Retain raw response
  body in an immutable content-addressed artifact and require its SHA256 match.
  Reparse actual Date/cache headers and reconstruct normalized pair tolerance.
- `lease`: `AZClockLeaseProof`: complete lease; longs
  `cloudflare_http_record,google_http_record`. Each reference resolves to an
  earlier retained record/artifact with exact binding and current instances.
- `step`: `AZClockStepProof`: longs `from_quote_record,to_quote_record,
  lease_record`; `AZClockRow row`. Validate every observation gap and expiry,
  monotonic/UTC progression and unique offset; a step cannot span a renewal
  without splitting at a retained quote valid under both adjacent leases.
- `coalesce`: `AZClockCoalesceProof`: string `prior_coverage_digest`; ordered
  long `step_records[]`; `AZClockRow row`. Reconstruct every step in order;
  require contiguous server/UTC spans and identical offset. Coalescing changes
  only the index/view, retains every old row/preimage/lease, and never fills gaps.
- `transition`: the immutable cross-digest record specified under I3.

Commit batches of1..256 records using committed binary wrapper
`az03-clock-proof-batch-v1`, stored as immutable
`clock-proof/<first>-<last>-<last_digest>.bin`. A committed proof-head manifest
`az03-clock-proof-head-v1` points to the last batch by name/SHA256. Each batch
payload encodes binding, first/last sequence, previous batch name/SHA256 and
ordered complete records; only the first batch has empty previous fields.
Replay follows these immutable links back to the accepted prefix, then validates
records in ascending order. Retain every head under its content-addressed SHA256
as well as updating the latest committed head pointer. A frame points to that
exact retained manifest/head, never a directory's latest file by name. The
manifest digest hashes its canonical fields excluding its own digest.
Each record <=64KiB; retain <=1048576 records and <=1GiB
including raw HTTP bodies. Capacity exhaustion blocks new coverage, without
pruning original evidence or issuing a false readiness result. All committed
batch/head/frame encodings must also fit their existing1MiB wrapper limit;
check before writing, split batches within256records, and block rather than
emit an oversized frame. A compact linked head prevents a growing list of all
proof filenames from entering every service frame.

The service order is: flush immutable proof batch/artifacts; commit proof-head
manifest; publish the referencing service frame. Controller order is: resolve
that exact head and validate all new records against the accepted prefix; run
structural coverage append; replay step/coalesce proofs to reconstruct the exact
proposed coverage; atomically commit checkpoint/coverage/proof head; only then
advance feed/strategy state. The replay API consumes retained records explicitly;
`AZClockCoverageAppend` alone proves structure, not observed continuity.
On restart replay the complete retained prefix in batches of<=256 records per
Timer with capability blocked until complete. Missing body/batch/interior link,
changed preimage, invalid sequence or corrupt coalescing input refuses capability
while preserving broker reconciliation and the former durable state.

Crash before publication leaves unconsumed immutable evidence. A publication
whose evidence/head is incomplete is refused. A crash after publication before
controller commit revalidates the same prefix without advancing twice. After
controller commit, restart must find and replay its exact recorded head; a newer
head cannot silently replace missing older artifacts. These records provide
local evidence integrity, not new cryptographic trust or release authority.

## I3 — Atomic full-flat recovery across historical-map digests

When operating coverage exists, a bare `clock_extension` must refuse with
`clock_recovery_required`; use explicit Review/Confirm `clock_recovery` instead.
Historical-only `clock_extension` and pure `AZClockAppend` retain their old rules.
`AZClockRecoveryProposal` contains the proposed historical map, next lease policy,
fresh candidate pair/lease and immutable proof head. It requires the existing
Observe/complete-flat/resolved guard, unchanged non-clock configuration and
`AZClockAppend(old_historical,new_historical)` success. Pending order remains a
blocker. No live sample may fill the outage; the new historical rows must carry
independently reviewed finite evidence through that gap.

Maintain `AZClockLineage` records containing the complete original historical
map, policy and immutable proof-head/coverage under their original digest and
generation. Never rewrite or discard their bindings. Effective view overlays all
retained lineage coverage and the current historical map; every overlap must map
identically over its full interval, including consumed bar spans/endpoints and
watermark. Compare intervals by all boundary partitions, not sampled endpoints.
Conflicting appended historical mapping refuses the entire recovery, including
if it agrees at the last watermark but conflicts with an earlier operating bar.

At Stage construct the candidate effective view from old lineages plus proposed
new history; restore feed/strategy into locals and verify original retained
bars, regions, attempts and watermark. Next policy generation is prior+1 and
binds only new observations to the new historical digest. The fresh candidate
pair is evidence only, not active authority; at Confirm recheck current runtime
challenge, actual quote, candidate expiry, full-flat state and all comparisons.
Stage freezes the proposed map/policy bytes. Confirm may refresh only the
candidate pair/lease/proof head with a newer prefix matching those exact bytes;
it cannot change the approved interval or offset. Runtime `Accept` installs only
an elapsed-time anchor and does not confirm policy or advance the controller's
accepted service cursor. It may inspect the fresh staged candidate frame for
this validation; normal `AZServiceClock` still rejects its unconfirmed/different
map policy. The candidate frame therefore provides freshness for Confirm without
granting precommit readiness or erasing the prior service sequence floor.

Create `AZClockTransitionProof` in this exact order: binding; string
`old_lineage_root,new_lineage_root,old_historical_digest,new_historical_digest`;
longs `old_policy_generation,new_policy_generation,old_proof_sequence`;
strings `old_proof_digest,new_policy_digest,candidate_lease_digest,
preserved_state_digest,consumed_mapping_digest`. `preserved_state_digest` covers
non-clock configuration, feed/strategy raw bars and timestamps, consumed regions,
attempts, service sequence floor, completed-close watermark and collection ID.
`consumed_mapping_digest` canonically commits to sorted boundary-partition
server/UTC pairs for all consumed operating spans; replay recomputes it.
The new lineage root hashes the old root, new map/policy digests and preserved
mapping digest (excluding the transition's own digest to avoid circularity).

Flush the candidate map/policy/preimages and transition proof before a **single
controller state transaction** installs: new configuration clock; old lineages
unchanged; new active lineage/policy; transition/proof head; restored derived
strategy/feed view; original watermark/regions/attempts/collection identity and
unchanged accepted service sequence floor. Policy confirmation and historical
append are parts of that one native-confirmed action; never publish an
intermediate state with an obsolete active policy binding. Reject/failed commit
leaves former durable state byte-identical and new capability blocked.

After successful commit require a fresh matching service frame with sequence
strictly above the retained floor and current consumer challenge before new
operating capability. The precommit candidate and old-map frame cannot satisfy
this gate. Old proofs remain replayable under their own historical digests; only
new observations use the new digest/generation. Crash before transition-proof
commit or before controller commit leaves old state; orphan artifacts confer no
authority. Crash after controller commit restores the complete new state/lineage,
replays the transition, invalidates process anchors and waits for a fresh pair;
it neither rolls back the sequence floor nor claims outage continuity.

## Exposure, expiry and costs

Same-offset lease refresh is a new, explicitly approved validation-only capability
that may run with positions/orders. It changes neither historical map nor policy,
configuration, stop, target, lots, account anchor or collection identity. It never
calls `clock_extension`. Thus the existing full-flat append guard is retained;
approval must expressly include this narrower refresh capability with exposure.
Changed offset, unknown gap, policy change or disputed history still requires
Observe/full-flat Review/Confirm. Exposure cannot override that requirement.

At expiry/discontinuity, block entries and new clock-dependent BE/strategy actions.
Keep broker-side SL/TP intact. Keep independent broker reconciliation, read-only
telemetry and existing broker-enforced protection running; no emergency close,
stop widening or invented UTC is authorized. Surface exposure+clock-blocked status
for operator action. A restart with exposure may remain blocked indefinitely;
never clear it by remapping history or auto-closing positions.

Economics remains separately versioned and checked on actual current entry
valuation. A lease or clock recovery cannot renew swap, spread, commission,
conversion, daily baseline or BE cost reserve. Keep actual account costs and
ledger reconciliation; fresh runtime clock evidence is not fresh economics.

## Proposed API and wire boundary

Create `mt5/Include/AZ03/OperatingClock.mqh`; keep existing historical helpers.
Proposed exact public entry points:

```cpp
bool AZClockLeaseValidate(const AZClockLease &lease,const AZClockLeasePolicy &policy,
                         const AZClockMap &historical,CAZClockRuntime &runtime,
                         const AZQuote &current_quote,AZError &error);
bool AZClockCoverageAppend(const AZClockCoverage &original,const AZClockCoverage &proposed,
                           const AZClockMap &historical,AZError &error);
bool AZClockProofReplay(const AZClockProofHead &head,IAZClockProofStore &store,
                       const AZClockLineage &lineages[],AZClockCoverage &replayed,
                       AZError &error);
bool AZOperatingView(const AZClockMap &historical,const AZClockLineage &lineages[],
                     AZClockMap &effective,AZError &error);
bool AZClockRecoveryStage(const AZState &original,const AZClockRecoveryProposal &proposal,
                         IAZClockProofStore &store,CAZClockRuntime &runtime,
                         AZState &candidate,AZError &error);
bool AZServiceClock(const AZServiceSnapshot &service,const AZLocalConfiguration &configuration,
                    const AZOperatingClockCheckpoint &checkpoint,CAZClockRuntime &runtime,
                    const AZQuote &current_quote,AZError &error);
```

`CAZClockRuntime` public methods are
`bool Init(const AZBinding &binding,const long owner_generation,AZError &error)`,
`bool Accept(const AZServiceSnapshot &frame,const AZClockProcessMarker &marker,
AZError &error)` and `bool Now(const AZClockLease &lease,const AZQuote &quote,
long &utc_msc,AZError &error)`. All read current production uptime internally;
`Init` creates the challenge, `Accept` checks its committed echo and original
pair/frame uptimes, `Now` re-reads the process marker and enforces I1. Private
runtime fields: binding, owner generation, consumer instance/challenge, accepted
service instance/marker digest, pair/frame/last-check uptime and normalized pair
UTC; initialized/anchored flags. No codec/save/restore is provided for this class.

`IAZClockProofStore.ReadBatch(name,bytes,error)` and
`ReadArtifact(sha256,bytes,error)` return the exact immutable committed bytes;
`AZClockProofReplay` hashes, decodes and checks every record/preimage under I2.
`AZClockRecoveryStage` performs I3's pure candidate construction; Controller
Confirm repeats it against fresh account/runtime and commits once.
The proof-store methods have exact native signatures
`virtual bool ReadBatch(const string name,uchar &bytes[],AZError &error)` and
`virtual bool ReadArtifact(const string sha256,uchar &bytes[],AZError &error)`;
the latter also resolves retained content-addressed head manifests.

The existing four-argument `AZServiceClock` remains historical-only; callers must
select the new overload explicitly. Historical `AZClockMap` and its codec are
unchanged. A service snapshot retains the exact confirmed historical map, plus
the lease/coverage payload; it must not masquerade a derived view as that map.

Define new structs in `Types.mqh`, in the field order listed here:

- `AZClockLeasePolicy`: binding; strings `id,config_id,config_version,build_hash,
  reference_hash,historical_digest`; long `generation`; int `offset_seconds,
  max_lease_seconds,renew_seconds,max_observation_gap_msc`; bool `confirmed`.
  Enforce fixed limits600/300/3000, not operator-tunable grids.
- `AZClockLease`: binding; strings `id,policy_id,historical_digest,source_id,
  source_version,previous_digest,service_instance,consumer_instance,challenge_nonce`;
  long `policy_generation,sequence,observed_server,observed_utc,expires_server,
  expires_utc,pair_uptime_msc`; int `offset_seconds`; strings
  `cloudflare_sample_digest,google_sample_digest,quote_sample_digest`.
- `AZClockCoverage`: binding; strings `historical_digest,previous_digest,digest`;
  long `policy_generation,sequence`; ordered `AZClockRow rows[]` and parallel
  longs `row_proof_records[]` pointing to step/coalesce records and strings
  `proof_chain_digests[]` (one per row). Reject mismatched array lengths.
- `AZClockProofHead`: binding; long `first_sequence,last_sequence`; string
  `last_digest,last_batch_name,last_batch_sha256`; longs
  `retained_record_count,retained_byte_count`; string `manifest_digest`.
  This is a compact link to immutable preimages, not alternate authority.
- `AZClockLineage`: string `id,historical_digest`; complete `AZClockMap historical`;
  complete `AZClockLeasePolicy policy`; complete `AZClockCoverage coverage`;
  complete `AZClockProofHead proof_head`; string `transition_digest`.
- `AZOperatingClockCheckpoint`: policy; last accepted lease; coverage; proof head;
  ordered `AZClockLineage lineages[]`; string `lineage_root`; longs
  `last_server,last_utc,accepted_service_sequence`. Restored data cannot restore
  runtime anchors; the fresh runtime object's unanchored state enforces restart.
  While active, the final lineage's policy/coverage/head must equal these active
  fields byte-for-byte; recovery freezes that old lineage and appends a new one.
- `AZClockProcessMarker`: binding; string `service_instance`; long
  `started_uptime_msc`. `AZClockChallenge`: binding; long `owner_generation`;
  strings `consumer_instance,nonce`; long `issued_uptime_msc`.
- `AZClockRecoveryProposal`: complete `AZClockMap historical`; complete
  `AZClockLeasePolicy policy`; complete `AZClockLease candidate_lease`; complete
  `AZClockProofHead proof_head`.

Append to service-v2's old snapshot fields, in order: strings
`service_instance,consumer_instance,challenge_nonce`; longs
`produced_uptime_msc,pair_uptime_msc`; complete lease, coverage and proof head.
The existing service sequence retains its config scope/floor. Proof records,
payloads, marker and challenge use the exact typed formats specified above;
wire wrappers are `az03-clock-process-v1` and `az03-clock-challenge-v1`.
Read/write wrappers keep the existing committed length/SHA256/marker discipline.

Use explicit new committed service wrapper `az03-service-v2`; old v1 remains
decodable for historical-only operation and cannot grant operating capability.
Use source version `az03-clock-lease-v1` for the new acquisition semantics; do
not relabel old `az03-clock-v1` proof. Append the operating checkpoint after the
current final migration field using an explicit versioned optional state trailer;
old complete state loads with operating capability absent, never by catching a
truncated trailer. Test old state exact re-encoding and unknown/partial trailers.
Keep old migration projection encoding unchanged. Update native/Python codec
consumers, installer validation and proof evaluators explicitly before emitting
v2 evidence. Every new frame is bound to current source/build/reference and actual
native owner/configuration; monotonic sequence+previous digest prevent rollback.

## Task 2 — separately approved and implemented, Telegram off

The user approved this isolated behavior2026-10-30. Commit `1fc2e3f` implements
it; the controller records native services324assertions/0failures. This approval
and validation do not approve the pending clock model. The contract below is
retained as the boundary for later clock integration; no Task2 source is changed
by this design fix.

Add enum `AZDeliveryMode { AZ_DELIVERY_DISABLED=0, AZ_DELIVERY_TELEGRAM=1 }` and
service input `InpDeliveryMode=AZ_DELIVERY_DISABLED` in `AZ03Network.mq5`.
Pass the mode explicitly as the first parameter to `CAZServiceLoop.Configure`;
all callers/tests must choose a mode. Disabled may use NULL delivery pointers;
clock/calendar transports and bound home remain mandatory.

Disabled startup must never configure `api.telegram.org`, load/reload Telegram
credentials, configure a Telegram session or claim/ack outbox events. Disabled
Step skips `Outbox.Next` and `Telegram.DeliverAt` entirely. Preserve local event
creation/telemetry and existing outbox bytes. Publish `delivery_mode=disabled`
and `outbox=disabled` in versioned status; this is not an event acknowledgment.
Clock/calendar publication, stop, fairness, sequence/digest checkpoint and restart
recovery continue without a bot token. Reloading a file cannot enable delivery;
only explicit operator service mode plus separately authorized provisioning may
enable Telegram. Enabled mode preserves existing credential/binding validation,
delivery claims/retries/acks, at most one HTTP request per Step and transport
limits. Tests must count zero Telegram configure/HTTP/credential/claim/ack calls
with disabled mode and pending outbox events, including restart and file reload.
The default change has its separate approval; real Telegram remains off.

## Required acceptance tests and remaining gate

Native behavioral tests must establish: a Stage-valid proposal expires before
Confirm and is refused; exact half-open600-second expiry; calendar publication
cannot refresh lease; same-offset renewal with exposure leaves map/configuration,
risk and guards byte-identical; offset change with valid exposure is refused;
offset change never remaps consumed UTC; invalid source/cache/skew is refused;
M5/H1 open/close/successor and internal uncovered gap refusal; repeated wall time
refusal; sample loss/stall and resume cannot bridge; restart retains watermark
and invalidates process anchor; old/partial state trailers; lost/torn frame and
replay refusal; economics expiry remains blocked; stopped service cannot renew.
Additionally test I1: frozen identical frame+quote while uptime advances past
3000ms and600000ms; no elapsed reset on duplicate ingestion; EA-only/service-only
restart, process marker race, old challenge echo and machine-clock jumps. Test
I2: replay coalesced coverage across at least3renewals from retained records;
missing raw body/interior batch, changed quote preimage and skipped sequence;
crashes after evidence/head/publication/controller commit without double consume.
Test I3: successful full-flat restart-gap recovery after consumed operating M5/H1
bars, including first normal decision after recovery; an earlier conflicting
overlap despite equal final watermark; rejection state byte equality and crash
before/after every transition-proof/controller commit boundary. Preserve regions,
attempts, collection ID and service sequence floor in every case.

Self-review: options, explicit uncertainty, bootstrap gap, exposure policy,
continuous spans, runtime freshness, replay preimages, cross-digest recovery and
state/wire compatibility are specified. No operating-clock code is approved or
implemented here. The implementation subplan is
`docs/superpowers/plans/2026-10-30-az03-operating-clock-implementation.md`.
Independent review may reject or amend this design. User approval must identify
the selected clock option and same-offset refresh-with-exposure rule. Task2's
separate approval/implementation does not satisfy that gate.
