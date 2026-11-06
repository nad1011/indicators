# ROUND36: moving proof catch-up

## Authorized scope

Operator approved retaining evidence-only replay progress across service
publications, an EA Timer of 100 ms, bounded replay per callback and adopting
only a fresh fully verified current frame. Freshness remains 3000 ms; marker,
challenge, policy, proof and manual Live confirmation remain required. Telegram
is disabled. Preserve all earlier uncommitted work.

Production MT5 is closed for native tests. Actual ROUND34 build adoption h.bin
was confirmed at journal record 850; stopped tip is 867. Do not repeat h.bin or
the historical clock/policy ceremony. Do not reset or delete the journal,
policy, proof/head or accepted checkpoint. ROUND35's publication fix is included
but its earlier native results do not certify this new source closure.

## Cause and correction

Previously each new service sequence/head reset the adoption phase. A long
proof stream with an empty accepted checkpoint repeatedly restarted replay;
with an accepted checkpoint, fresh publications could starve phase 2. A one
second Timer could not reliably catch a stream publishing each second.

The controller now retains a pinned proof target separately from the latest
scoped service frame. Each slice validates current marker/runtime/quote using
the latest frame while proof work continues against the pinned target. A
verified old target is evidence only: if publication advanced, continue replay
to the latest target before staging any checkpoint. Exact frame digest equality,
verified coverage and proof-head equality are required before journal commit.
Changed/reused sequence refuses. A process-marker change resets the attempt and
cursor; replay errors discard the cursor. The already verified accepted head can
skip redundant phase-1 replay. Python BoundedAdoption mirrors these rules.

EA uses EventSetMillisecondTimer(100). Tick's existing 250 ms throttle remains.
Service-file refresh remains at 1000 ms. Replay remains one batch / at most 256
decoded records per slice. Higher Timer frequency still needs observation of
CPU and callback latency in the actual terminal; tests are not that observation.

## Regression design and evidence in progress

Native ClockCatchupCases uses the actual Controller.Timer, producer, local
service reader, proof store and journal. Monotonic observation time is real;
market epoch and HTTP dates are synthetic. It exercises both an empty accepted
head and a cold controller with a populated accepted checkpoint, with 18 initial
quote batches, a new frame each second and consumer calls at 100 ms. No orders
are sent. An expired later frame must not change accepted service authority.
Four assertions increase integration 108 to 112, total 3875 to 3879; services
remain 389 and controller remains 429. Registry reflects added assertions.

The pre-fix native moving-empty case reproduced starvation: seven publications,
69 Timer calls, no adoption. The populated fixture initially reused an existing
controller object and refused broker-driver configuration; a fresh controller
object now models a real restart. Those fixture failures are not production
defects. Initial patched moving cases printed adoption after four publications
and 45 calls. Those results were subsequently WITHDRAWN: the helper's local
AZCatchupResult lacked explicit scalar initialization. In particular, populated
printed the same counters within only about 1.4 wall seconds, consistent with
reused success flags skipping its loop. Independent review confirmed the MQL
implicit complex-struct constructor does not initialize these scalar members.
Both moving cases must be rerun after explicit field initialization. No build
was installed on these results. The full integration run also needed an older
marker fixture updated because its
assumption of an unconditional phase-1 pending call no longer held with a cached
accepted head. No assertion or production marker gate was removed.

Python regression uses a 60-batch initial backlog because its cursor traverses
the proof differently from native; this forces multiple publication changes
while replay is pending. Focused catchup/adoption/Section B: 53 passed. An
independent read-only reviewer also ran those 53 tests and found no material
production issue; no reviewer edits or native runs.

## Final verification and installation, November 4

All result flags/counters and the fixture's quote/reply/frame structures were
explicitly zero-initialized. Both actual moving cases then ran through replay:
empty took 45 Timer calls and four publications; populated took 46 calls and
four publications. Both verified the exact fresh descendant, no obsolete
intermediate service commit, stale-frame rejection and zero mock sends.

Final serial native runs on build 6230, all compile 0 errors / 0 warnings:

| Suite | Assertions | Accepted nonce |
| --- | ---: | --- |
| clock_integration | 112/112 | d0073b8ac7154a53a46bed3f29b3c28e |
| services | 389/389 | 4a12ea0eed6048dfaf9744dbd637068f |
| controller | 429/429 | 08119ee5dd394fcf9a9b540c47cd2ab3 |

Manifests are in `.tmp/round14-validation/round36-final-{integration,services,controller}02/`.
Their complete source_hashes maps match each other and current source. Summary
artifact hashes, observed counts and protected-environment hashes were checked
independently in `.tmp/round36-final-verification.json`. Private demo tool
restore hashes also match their retained backups. These are affected suites,
not a new full native matrix or release certificate.

Full Windows Python: **3101 passed, 26 skipped**, 213.89 seconds, log
`.tmp/round36-full-python-final.log`. Following the native-fixture-only scalar
initialization fix, affected Python checks: **78 passed, 3 skipped**. Scoped
Ruff and git diff --check pass. Completed pytest temporary directories were
later deleted to recover disk space; their result logs remain.

Retained installer preview and Apply both passed. EA/service installed hashes
were verified. Build is
`d9242a48a3054081e24b6a4d9a7f3fa785be4e356e8bb78fe6e808d2a8a8b83d`,
reference remains
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
Journal/policy/authority/proof-head hashes stayed exact through installation
and proposal preparation. Native journal tip remains 867.

Prepared **i.bin**, an unconfirmed identity-only configuration proposal from
that actual tip. All nonbuild configuration bytes, 18 historical rows and
confirmed operating policy remain exact. It grants no Live authority and does
not confirm any clock. Private record is in the November 4 setup directory,
`current-build-adoption.private.json`; no private contents are copied here.

## Actual next steps

Operator attaches AZ03 to NAS100 M5 with the existing round32 Observe Inputs,
reviews/confirms **i.bin**, then starts AZ03Network. Do not reconfirm h.bin or
any old clock file. Check fresh telemetry, exact build adoption, service v2,
accepted operating proof progress, clock renewal and terminal CPU/callback
latency. Historical feed coverage across the outage, current baseline and
migration readiness still require actual verification; never backfill the
outage or infer historical UTC from today's offset. Live remains disabled and
requires separate manual Request Live/Confirm after actual readiness exists.

During this round the operator also authorized repo cleanup. Eight completed
pytest temporary trees were deleted; 266 identical old MT5 tool copies now use
hard links, all five canonical hashes verified and every artifact path kept.
NAS100 archival reports received transparent lossless NTFS compression, retaining
their names and file contents. Active native/demo tools, source, Git metadata,
private setup, reports and account data were retained. Observed C: free space
increased from about 8.43 GiB to 46.51 GiB; unrelated PC activity can affect this
net figure. Cleanup records: `.tmp/cleanup-round36-final.json`,
`.tmp/cleanup-tool-dedup-record.json`, `.tmp/cleanup-completed-pytest-round36.json`.
Explorer's logical folder Size still counts each hard-link path separately;
physical allocated storage is reduced.

No commit/push performed. No release certification claimed.

## Actual operator adoption and startup follow-up

Operator confirmed i.bin and started AZ03Network. Actual committed configuration
event is journal record **872**. Independent journal decoding at tip 1132
verified the exact installed build, confirmed configuration, all nonbuild bytes
identical to record 867 and unchanged confirmed policy digest. Requested mode
is Observe and the account snapshot is flat. Do NOT repeat i.bin or any clock
ceremony even if the configuration health component retains an old waiting label.

The read-only monitor had exited during the idle interval; it was restarted
hidden on port 8780. API now reads actual valid/fresh committed native telemetry.
The service publishes v2, echoes its current disk process marker, and extends
proof (observed 1691 records / 299 coverage rows). Adoption was still blocked:
accepted operating head remained zero / service sequence 20, UTC was null.
Real frame-age samples also crossed the unchanged 3000 ms limit between some
publications, so freshness refusals must remain visible.

Source-proven startup defect remains OPEN: Controller.BindClockObservationSource
reads the disk marker once and supplies SetMarker to the native observation
source. That source's ProcessMarker returns its cached marker. Drive rebinds
only while ObservationSourceBound is false. Starting/restarting AZ03Network
after EA configuration therefore leaves the independent observation source
holding the previous service marker, even though Timer reads the new marker.
Accept then refuses operating_runtime_marker. No code fix or new build is
claimed for this defect.

A bounded operational check is pending: keep AZ03Network running, remove and
reattach only AZ03 on NAS100 M5 with the existing Observe Inputs. This creates
a fresh EA challenge and binds the currently running service marker; then
verify actual fresh-pair publication, proof catch-up and UTC before any Live
request. User was asked to report when the panel returns. No further clock or
configuration confirmation was requested. Current evidence is local
`.tmp/round36-actual-adoption.private.json` and the monitor/native telemetry.


## ROUND37 continuation

After the operator reattached the EA with the service still running, telemetry
changed from `operating_runtime_marker` to `operating_runtime_challenge`.
Source inspection confirmed the service never refreshed the frozen EA challenge.
See [ROUND37](round37-restart-handshake.md) for the paired restart repair and
quote-only frame synchronization regression. No repeated clock confirmation is
required to correct these code defects.
