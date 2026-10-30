# Task 1 independent operating-clock design review

Review date: 2026-10-30. Scope: the proposed design snapshot, not the full branch,
ROUND11 completion, product implementation, operator confirmation or release.

Reviewed package: `task-1-design-review.diff`, SHA256
`6ff4d5df20ae4be405d73e69df8307888e2be89e99ecc6c575e0c93f4da8b234`.
Finding locations below refer to
`docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md` in that package.

## Verdicts

- **Spec compliance: needs amendments before the design gate can pass.** Task 1
  expressly permits a separately reviewed operating-lease alternative. The draft
  preserves the immutable historical specification's core guards in prose:
  Observe/full-flat historical maintenance, unchanged historical prefix,
  independent economics, fixed USD1000 price risk, retained state and no implicit
  deployment/Live authority. The new refresh-with-exposure capability is clearly
  proposed as a separate exception requiring explicit authorization. It is not
  already authorized by the historical specification.
- **Design quality: changes requested.** The conservative model is credible, but
  its exact API/wire/checkpoint contract does not yet specify three necessary
  mechanisms below. Safe indefinite blocking is described; a recoverable operating
  implementation still needs these mechanisms.
- **Findings: 0 Critical, 3 Important, 1 Minor.** No implementation, actual
  configuration confirmation or release is approved by this review. Task 1 remains
  incomplete for the separately disclosed evidence, baseline and implementation
  work; this review does not judge that unfinished work complete or deficient.

## Important findings

### I1. Specify a consumer-side monotonic freshness contract

**Location:** design:119-135, 214-223, 237-245.

The service is required to detect a stale quote, expired lease, process restart
and observation gaps using a monotonic anchor. The exact lease/checkpoint fields
carry server/UTC epochs and a restart flag, but no specified runtime clock context
or service-process identity. Both proposed validators instead receive
`now_server` and `now_utc` without defining the trusted source of the latter in
the consuming EA. The service's process-local anchor does not automatically
exist in the EA. A sequence and digest establish ordering, not elapsed freshness.

This matters when a stopped service leaves its last complete publication behind
and the bound quote stops changing. Deriving `now_utc` from that frozen quote or
the saved lease keeps both arguments inside the lease indefinitely; deriving it
from machine UTC violates the proposed clock-jump rule. The bounded coverage
prevents mapping a later uncovered quote, but does not itself expire a frozen
current quote or a reused publication. The draft does not define which mechanism
the consuming validator must use to reject this case.

**Minimal fix:** define the trusted EA runtime freshness context and its API
input: monotonic source, anchoring/receipt rules, acceptable publication age,
binding to the current service process and invalidation on either process
restart. Keep process-local anchors out of restored authority. Define how
Confirm, readiness and send-time revalidation obtain UTC from that context;
neither caller-supplied machine time nor a frozen broker tick may stand in for
elapsed time. Add tests with an unchanged service frame and frozen quote while
monotonic time advances beyond both the observation-gap and lease limits, plus
EA-only and service-only restarts and machine-clock jumps.

**Necessary code check performed:** `ServiceInputs.mqh:44` validates the existing
proof using broker `now`; `Controller.mqh:45` derives current UTC from the map;
`Controller.mqh:521-533` accepts unchanged-sequence identical publications. These
historical behaviors are not alleged bugs in this design-only review. They show
why the new overload needs an explicit replacement freshness path.

### I2. The promised full proof-chain replay lacks a retained record format

**Location:** design:145-150, 170-184, 237-257.

The design promises to validate the entire hash/prefix chain after restart and
allows adjacent coverage to coalesce. Its exact coverage representation retains
rows, one proof-chain digest per row, a previous digest and the final digest;
the checkpoint retains only the last accepted lease. It does not specify where
the preceding leases, quote observations, chain links or coalescing preimages
are durably retained. A digest commits to missing records but cannot reconstruct
or validate them. In particular, the last lease cannot establish that a long
coalesced interval was observed under all earlier valid leases without gaps.
`AZClockCoverageAppend(original, proposed, historical, error)` also has no
specified proof-record input from which to check that stronger claim.

**Minimal fix:** define an append-only retained evidence record/journal (or
explicit immutable referenced artifacts) with canonical encoding, sequence and
previous-digest semantics, quote/monotonic observations, lease transitions,
coalescing validation and bounds. Require its durable commit before coverage can
authorize feed progress. Distinguish the structural coverage-append check from
the proof-validation check and name their caller/order. Missing proof artifacts
must fail closed while preserving reconciliation. Test restart from coalesced
coverage spanning multiple renewals, missing/interior-corrupt links, and crashes
between evidence, service publication and controller checkpoint commits. No
new cryptographic identity or user signing key is needed for this correction.

### I3. Define the historical-append transition after operating coverage exists

**Location:** design:82-94, 170-184, 188-194, 237-245.

The stated recovery route for a restart gap is the existing full-flat historical
append. Every policy, lease and coverage object is bound to the exact historical
map digest. An accepted append necessarily changes that digest, while retained
feed/strategy bars may already depend on operating segments beyond the old
historical endpoint. The design does not define the transaction that preserves
those old proofs, validates the appended map against all consumed operating
timestamps, restores the runtime view and authorizes the next policy generation.
Simply retaining the checkpoint leaves its digest binding obsolete; rewriting
old proof bindings would falsify their original provenance. Discarding them would
violate the retained-state invariant.

**Minimal fix:** specify one full-flat recovery transition, including the order of
historical append, effective-view restore and policy confirmation. Preserve old
coverage under its original immutable historical digest/policy record, check
every newly overlapping consumed mapping for equality, and explicitly bind only
new observations to the new digest/generation. Define whether multiple lineage
records or a reviewed transition record carries this relation. Failures leave
the former state intact and capability blocked. Add a successful restart-gap
recovery test after operating bars were consumed, a conflicting append test and
crash/restart tests at each commit boundary. Preserve regions, attempts, service
sequence and collection identity.

**Necessary code check performed:** `ClockMaintenance.mqh:7-34` changes the
confirmed map through a bounded prefix-preserving append;
`Controller.mqh:439-448` installs it as the saved strategy map;
`Feed.mqh` Restore validates retained original bar timestamps using its configured
map. The unchanged historical helpers cannot by themselves express the proposed
cross-digest operating-coverage transition.

## Minor findings

- **M1 — evidence path typo, design:22-23.** The retained directory is
  `%LOCALAPPDATA%/AZ03-Native-Setup/20261030/task1-readonly-083545/`, not
  `task1-readonly-083546/`. The actual `capture.private.json` SHA256 matches
  `64266e340ed90098d9d68cf24b6625fb00f4ddbe8646a562e7a62e395fa1ad9b`.
  The retained redacted summary agrees with the stated counts and unstable
  quote. Correct the reference without renaming or recapturing the evidence.

The referenced implementation subplan was absent during the initial reads; the
controller subsequently confirmed it had been created. Its contents are outside
this design snapshot review, and its existence is not an approval of implementation.

## Focused risk checks and preserved strengths

- **Bootstrap and Confirm:** appropriately refuses retrospectively bridging the
  current gap, requires warmup/open/close/successor/watermark coverage and checks
  actual Confirm freshness. No executable proposal exists, and the disclosed
  pending order blocks initial/full-flat maintenance. These are explicit open
  gates, not defects to bypass. Before implementation acceptance, demonstrate the
  concrete configuration-then-policy ceremony using genuinely overlapping finite
  historical evidence and an expiring Stage proposal. Never cancel the order as
  a review side effect.
- **Bar boundaries and missed decisions:** unique endpoint mapping plus continuous
  full-span coverage is materially stronger than equal endpoint offsets. Keep
  the existing developing-H1 availability rule. The implementation must define a
  durable unavailable-decision record keyed to the original source decision and
  its actual feed/stabilization cutoff; recovery must not turn catchup bars into
  current entry opportunities. Test M5 and H1 independently, including an internal
  gap with equal endpoint offsets and the first bar after recovery.
- **Exposure:** historical/policy changes remain Observe/full-flat/resolved;
  only separately authorized same-offset validation refresh can run with exposure.
  Clock loss leaves broker SL/TP and independent reconciliation intact. Blocking
  BE and possibly remaining blocked with exposure are explicit consequences that
  must appear in operator guidance. No automatic close or stop widening is implied.
- **Finite independent dependencies:** the lease extends neither finite NY rows,
  calendar evidence, daily-baseline evidence nor economics. Bootstrap and release
  checks must report the earliest applicable end and the renewal route for each.
  `Readiness.mqh:93-107` checks NY and calendar separately, while the current
  calendar acquisition in `Services/Loop.mqh:592` uses the historical map. The
  new implementation must explicitly choose the committed operating view for
  legitimate current-time consumers without relaxing those separate expiries.
- **Wire/persistence compatibility:** explicit v2 service framing, distinct source
  version, unchanged historical codec/projection and refusal of partial/unknown
  trailers are sound requirements. Required acceptance must exercise actual
  native/Python readers, installer/proof validators and persisted restart artifacts;
  prose alone does not certify their compatibility.
- **Optional delivery:** the separate Task 2 contract is usable and appropriately
  defaults to disabled: no token, Telegram setup, outbox claims or acknowledgments.
  Preserve local event creation and existing outbox bytes. Test the native
  `AZ03Network.mq5` entry point as well as injected loop mocks, both delivery modes,
  restart/reload, invalid enum values and null-pointer validation. Explicit enabled
  mode must retain its existing delivery guards; no real Telegram request is
  authorized by these tests or this review.

Approval status supplied by the controller before report finalization: the user
approved the Task 2 disabled-delivery proposal, with Telegram remaining off. The
clock proposal has not been approved. This review adds no further authorization.

## Evidence and review limits

Read the task brief, global constraints, immutable provisioning design and design
diff. Targeted native reads were limited to clock helpers, live-proof ingestion,
maintenance/restore, service acquisition/publication, readiness and network
startup where necessary to assess a specific contract. No baseline tests were
rerun. No source/index/HEAD/production file was changed, no network call was made,
and no trade, Telegram action, operator identity or signing key was created.

The two retained official raw hashes match the proposal. Their visible EET /
GMT+2 winter / GMT+3 summer wording supports the stated limited conclusion; it
does not establish dated transitions. The diagnostic capture hash/summary was
checked locally, but no synchronized native observation, account reconciliation
or historical market-data certification is asserted here. Only this report was
written. Re-review the amended design before implementation approval.
