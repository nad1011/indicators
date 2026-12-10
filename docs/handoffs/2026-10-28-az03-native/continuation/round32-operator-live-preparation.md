# ROUND32 — operator-approved Live preparation

Working branch: `feature/az03-native-mql5`, base
`f72564a4717c8213162c1e58efa2d3350e97bbc5`, plus the local changes described
below. This document does not grant trading permission or certify a release.

## Operator decisions

The user approved an alternative authority path: explicitly click Request Live
and Confirm inside MT5, without the two-day Observe gate or a signed independent
reviewer. The signed release path remains separate. The alternative is labelled
operator-approved / release uncertified; authority is process-local, expires on
restart or after seven days, and requires a fresh confirmation within 60 seconds.

The user also approved a maximum ten-minute initial forward clock assumption,
using the currently independently checked broker offset. This is not historical
offset evidence or a future broker DST rule. After provisioning, the existing
two-source operating clock must renew normally. Offset disagreement, missing
evidence and expired leases still block trading.

Price risk remains USD1,000 per entry (1% of the original USD100,000 account),
with costs additional. TP remains 2.25R. Structural SL, liquidity BE, account
loss limits, aggregate exposure, ownership and regional locks remain enforced.
Telegram remains disabled. Migration Import/Commit and all native confirmations
remain explicit operator actions.

## Changes and review

- `OperatorApproval.mqh`: staged, identity-bound, process-only operator authority.
- `Activation.mqh`, `Controller.mqh`, `Panel.mqh`: a separate operator path with
  honest preview/telemetry and common operational checks. Generic proposals
  cannot grant Live. Failures, Observe, Revoke and shutdown revoke authority.
- `Migration.mqh`: a complete `committed_native` checkpoint is mandatory before
  operator Confirm and on every effective-Live evaluation. Native tests retain
  consumed regions, attempts and byte-exact migration state.
- `Services/Loop.mqh`: candidate acquisition runs independently of the 300-second
  configuration cadence. An actual bound fresh quote refreshes only candidate
  presentation freshness, preserving the original lease, proof and expiry.
- Two further review findings were reproduced by native RED tests: a new Review
  could inherit a failed pair's 60-second retry deadline; and an expired request
  left after Confirm repeatedly contaminated service status. New Review now
  replaces an inactive failed ceremony immediately, while a mid-pair digest
  substitution still refuses. Only the exact authority-loaded initial policy
  request is retired, preserving its file and immutable artifact. Different
  policies and recovery requests retain ordinary transition checks.

Read-only independent review found no further concrete operator/migration defect
after those fixes. Real production positive activation remains an operator test;
Tester evidence cannot prove that the production chart has entered Live.

## Verification

- Original operator RED: 426 assertions, three expected feature failures.
- Initial operator GREEN: 426/426; superseded by the final expanded closure.
- Migration RED: 46 assertions, one expected readiness failure. Final GREEN
  **46/46**, nonce `6041da37607a456baf2f1b41e5392fde` under
  `.tmp/round14-validation/round32-migration-final-green01/`.
- Candidate usability RED: 381 assertions, six expected failures; GREEN381/381.
- Retry/consumption RED: 386 assertions, exactly the two new behavior failures.
- Final services: **386/386**, accepted provenance, nonce
  `d0aa4f4c36594ab7b16f7d1b84804593`, under
  `.tmp/round14-validation/round32-candidate-final-green03/`.
- Full Python: **3,077 passed / 26 skipped** in229.24 seconds. Skips cover
  opt-in native/historical integration, four current-native monitor cases, and
  missing verified replay browser inputs. They are not reported as native passes.
- Scoped Python source checks:93 passed; post-format service checks19 passed.
  Scoped Ruff and `git diff --check` passed.
- Final controller: **429/429**, accepted provenance, nonce
  `8075f0c8354144b7a09fea51ab785231` under
  `.tmp/round14-validation/round32-controller-final-green01/`.
- Final clock integration: **97/97**, accepted provenance, nonce
  `0bde710aeb4f4729ada335e8001da2c4` under
  `.tmp/round14-validation/round32-clock-integration-final01/`.
- Current native-controller telemetry reaches the read-only monitor:
  **25 passed**, including all four formerly skipped native artifact cases.
- EA, service and common harness compiled with zero errors and zero warnings.
  The four selected suites total **958 passed assertions**. Registry total3838
  derives from prior3788 +23 operator +13 migration +14 service assertions;
  it is not a full3838 runtime-matrix pass claim.

Earlier unsuccessful GREEN attempts are retained. One final test initially
compared an uninitialized native error string; explicit success initialization
in the public poll method resolved that contract. No assertion was removed.

## Storage cleanup

At the user's request, removed1,309 obsolete copies of the three MT5 tool
executables from worktree `.tmp`. Five distinct SHA256 versions remain archived;
all old source snapshots, logs, summaries and provenance files remain. Current
round31/round32 runs, demo tools, provisioning and production MT5 were preserved.

Measured C: free space increased from36,179,054,592 to72,319,819,776 bytes:
**33.66 GiB physically recovered**. The deleted logical lengths are larger and
must not be presented as physical recovery. Git status was unchanged by cleanup.
The then-current services provenance was independently accepted after cleanup.

Local inventory and restoration records:
`.tmp/storage-cleanup-20261102/README.md`, `summary.json`,
`removed-duplicates.jsonl`, and `tools-by-sha256/`.
Old provenance must have any missing tool paths restored from these verified
archives before complete revalidation. Do not delete the archive as cache.

## Remaining operator setup

Installed the retained matching EA/service artifacts after preview and accepted
final native validation. Independent readback verified **all56 installed file
hashes**. The installer backup is
`C:\Program Files\Five Percent Online MetaTrader 5\.az03-native-backups\0270025afceb426f9d3678cea6423c55`.
Production build hash is
`68073ab0a3e9386af9904df5044c7c8c82dd1fa952a9e5cf5d353f4d0bf6bf22`;
reference hash is
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

Reopen production MT5 and attach AZ03 in Observe. Capture fresh account, ledger,
symbol and independent
UTC observations. Construct an unconfirmed configuration with complete historical
warmup coverage and the expressly approved ten-minute forward bootstrap; never
write an externally confirmed operating policy.

The operator attaches the EA in Observe and confirms configuration, the actual
service-produced clock candidate and migration Import/Commit. Verify live
telemetry, calendar/clock and inventory first. Only then may the operator Request
Live and Confirm. No synthetic test trade is required on the evaluation account.

Local setup/installer evidence is under
`%LOCALAPPDATA%\AZ03-Native-Setup\20261102\round32-operator`.
A non-overwriting read-only account/UTC capture helper is prepared at
`../round31-live-prep/capture-fresh.py`; it requires `AZ03_CAPTURE_DIR` pointing
to a new directory. It has not been executed while native tests run.

As of this checkpoint: production EA was removed by the user for testing and the
production terminal remains closed. The new files are installed; no configuration
confirmation, migration, Live authority, account trade, SL/TP change or Telegram
delivery has been performed. Fresh bootstrap configuration is deliberately not
published before the operator is ready, because its approved lifetime is10minutes.
All code changes remain local and uncommitted; no push was requested this turn.

## Actual operator continuation, November 3

The user attached the installed EA, confirmed Observe and confirmed the local
configuration. Real telemetry identified `az03-operator-20261103/v1`, the expected
installed build/reference, flat native inventory, reconciled broker history and
a current flat-ledger daily baseline. The delivery-disabled network service
acquired real Cloudflare/Google UTC and the weekly calendar. No migration or Live
confirmation has been observed.

Clock Review/Confirm did **not** complete. At local00:44:18 the Experts log
reported startup refusal `broker_driver_configuration` and terminal journal
reported failed initialization/removal of AZ03. No candidate request, confirmed
policy or authority export exists. Latest EA telemetry remains at UTC17:44:13
November2 and must not be treated as current health. The aggregate driver guard
does not identify which predicate failed; retained component state across an
input-triggered reinitialization is a hypothesis, not a proven root cause.

The terminal was subsequently closed. On continuation November3 it was reopened
for actual operator setup. It started the disabled-delivery network service and
loaded Position Sizer; AZ03 is not yet verified attached. The user has been asked
to attach AZ03 with the existing Observe set, without pressing Review or Live.
No ownership files, journal, consumed regions or attempts have been reset.

A fresh read-only capture at UTC12:44:19 November3 independently verified the
binding, zero positions/orders, stable103-deal ledger, balance/equity100050.98,
Cloudflare/Google UTC agreement and current UTC+2 broker offset. Local evidence:
`%LOCALAPPDATA%/AZ03-Native-Setup/20261103/capture-20261103T124418Z/`.

Local configuration-only helper `prepare-clock-append.py` constructs an
**unconfirmed** forward append from the original staged configuration and a
fresh independent session diagnostic. All9 original clock rows, NY rows and
non-clock configuration fields remain identical; the proposed map has12 rows.
The original historical assumption is not rewritten or extended backward.
Readback-verified input proposals were staged as
`inputs/clock-extension-20261103-evening.bin` and
`inputs/clock-policy-20261103-evening.bin`. The active service clock map has not
been overwritten. Their finite bootstrap ends at broker epoch1793717658
(local19:54:18 November3); **refresh evidence/proposals before use if expired**.
These files grant no authority and have not been confirmed. Telegram remains
disabled. No source or installed binary was changed during this continuation.

Next: verify actual successful EA attachment first. If initialization still
fails, diagnose that refusal before asking for further panel actions. Otherwise
the user confirms the forward clock append, the matching service map is staged,
and the user reviews/confirms the fresh two-source clock candidate. Only after
real operating-clock health is verified should migration Import/Commit and the
explicit operator Live sequence resume.

### Successful reattachment and current clock review

The user reattached AZ03 successfully on November3. Actual telemetry is now
owner generation4, the expected installed build/configuration, requested and
effective Observe, flat inventory. This proves this attachment succeeded; it
does not prove the earlier reinitialization refusal is fixed.

The first forward append was actually confirmed: event
`control-clock_extension-349` records `native confirmed clock_extension`.
Its matching service map was published only after that native event. Policy
Review/Confirm then failed at local20:05:43 with `clock_unavailable server epoch
outside evidenced intervals`, after its finite bootstrap expired at20:05:28.
The service did produce an actual two-source candidate request/result, but no
confirmed policy or authority file exists. Do not report the policy as accepted.

Fresh capture UTC13:07:39 November3 retains flat inventory and stable ledger.
The next proposal preserves all12 already-confirmed rows and appends to14.
Unconfirmed inputs: `clock-extension-2007.bin` and `clock-policy-2007.bin`.
The matching service map was deliberately prepositioned while fresh telemetry
proved Observe/flat/no intents and no policy authority, preserving a readback-
verified backup and validating the exact old prefix. This does not grant
authority; the operator must confirm the extension before the matching policy.
Both steps were presented together to avoid another inter-step delay.

Current private record:
`%LOCALAPPDATA%/AZ03-Native-Setup/20261103/current-clock-maintenance-2007.private.json`.
Evidence directory `capture-20261103T130737Z/forward-clock-append` in that setup
folder. Bootstrap ends local20:17:39 November3. If expired, acquire new actual
evidence; never extend the finite assumption or rewrite a consumed row. When
building again, the original prefix must come from the latest **actually
confirmed** native configuration; service-map prepositioning is not confirmation.
At this checkpoint the user has not yet reported the two2007 confirmations.

### Migration path correction

Review identified an additional real installation issue: `apply_observe` had no
way to forward the existing guard's explicit root option, and its default is
ProgramData, whereas this MT5 actually exposes Common Files under the user's
Roaming profile. Added optional `native_root` to the Python API and
`--native-root` to the CLI. It passes through the existing binding/namespace/
staging guards; default behavior and all import/commit/Live gates remain.
Use the exact observed Common Files owner directory for this installation.

Two new behavior tests first failed on the unsupported API argument, then
passed with the change. Migration suites: **67 passed,1 skipped**, including
an actual isolated CLI subprocess proving explicit-root staging without creating
a native commit receipt. The skip is an opt-in native integration assertion,
not a claimed native pass. Ruff import formatting was corrected afterward;
scoped Ruff and diff check must be checked again before any final completion
claim. No native source or installed binary changed in this continuation.

Read-only validation confirmed the original migration artifact remains valid,
all4 archived source files are byte-identical to the legacy home, all2 consumed
regions and2 attempts remain, and the legacy home is still unfenced. No actual
migration staging, Import/Commit, Live authorization or Telegram delivery yet.

### Unaccepted candidate retirement and file Review diagnosis

The user reported both2007 confirmations. Independent checking found only the
extension committed (event `control-clock_extension-618`, actual map14 rows).
Policy Confirm failed `operating_candidate_request`: the retained result named
the earlier1955 request. Python replay of the actual7-record head under the new
request failed `operating_replay_lineage`; replay under its original immutable
request succeeded with exactly quote/http/lease records and zero coverage rows.
All631 native journal records were checksum/sequence/binding verified and none
contained an operating trailer. No policy, authority or transition export existed.

The user stopped AZ03Network; actual service and terminal logs confirm Stop at
local20:25:38. Local maintenance helper
`%LOCALAPPDATA%/AZ03-Native-Setup/20261103/archive-unaccepted-clock-candidate.py`
rechecked Observe/flat, actual binding, no authority, all journal records and the
original candidate replay before retiring the unused mutable head/request/result
pointers. Full backup, duplicate pointer bytes, all immutable proof files,
original snapshot, journal bytes and SHA inventory were retained in
`abandoned-clock-candidate-20261103T132903Z` under that setup directory. Immutable
proof files remain unchanged in the native root as well. No trade state or
operating authority was reset or created. This is an explicit local maintenance
action on an unused bootstrap attempt, **not** a permanent code fix or a general
procedure for resetting an authorized operating stream.

Fresh capture UTC13:29:23 produced an unconfirmed14-to16-row append and matching
policy, staged as `clock-extension-2029.bin` / `clock-policy-2029.bin`. Its
matching service map was prepositioned in Observe. The finite window expired
local20:39:23. The user restarted AZ03Network at20:32:13 but reported inability
to Review. Actual logs show `local_input_absent` and `panel_confirmation_expired`;
no2029 extension commit or policy authority has been observed. Both exact input
files exist at the expected owner directory. Private screenshot
`panel-2033.private.png` shows the expected policy filename in the chart input.

Readback-verified byte-identical short aliases `a.bin` (2029 extension) and
`b.bin` (2029 policy) are in inputs. **Current pending user action is diagnostic
only:** manually type `a.bin`, Enter, click Review local evidence; do not Confirm
the expired payload. The purpose is to distinguish filename/edit completion
from a native path/read failure before another timed setup attempt. A bounded
Windows kernel-file trace was started and stopped; it captured no matching
input-file opens during its interval. No tracing session remains active.
Private evidence: `review-file-open.etl` and `review-file-open.xml`.

A subsequent capture UTC13:38:50 could not regenerate the historical diagnostic:
November3 NQ correlation for+2h was0.9645229, below the helper's unchanged>0.99
criterion; alternatives were near zero. Preparation refused before emitting
new configuration, and the criterion was **not** lowered or bypassed. Preserve
that failed attempt. Fresh setup needs resolved file Review and historical
evidence meeting the declared method, or an explicitly reviewed replacement.
Do not use the failed capture as an accepted historical clock map.

`stage-actual-migration.py` in the private setup folder is prepared and syntax
checked only, **not executed**. It verifies actual confirmed policy/authority
against native journal proof, fresh Observe/flat/clock/baseline telemetry and
fresh complete native ledger before calling `apply_observe` with the actual
observed Common Files root. Native Import/Commit remains manual. Live and
Telegram remain off; no migration fence/import/commit has occurred.

### Short filename result and next finite bootstrap

The operator reported that manually entering `a.bin` allowed Review. The
native log at local21:03:49 records `configuration_evidence`, consistent with
the expired2029 proposal; it does not prove that proposal was accepted or that
the original longer-filename problem is resolved.

Fresh capture UTC14:05:44 passed the unchanged historical diagnostic. The
forward append was built from the **actually confirmed14-row** configuration,
retaining its exact prefix and all non-clock fields, and produces16 rows.
Inputs `c.bin` (extension) and `d.bin` (policy) were staged byte-identically.
The matching committed service map was prepositioned only after checking actual
Observe/flat/connected telemetry, no activation latch, no policy/authority,
and no mutable candidate/head pointers. The previous service map is backed up
under the new capture's `forward-clock-append` directory. No proof or trading
state was retired in this step. Native confirmation remains pending.

Private capture: `capture-20261103T140542Z`; staging record:
`current-clock-maintenance-2105.private.json`, both under the November3 setup
directory. Bootstrap ends UTC14:15:44 / local21:15:44 November3. The operator
was asked to type each short filename manually, press Enter, Review/Confirm
`c.bin`, then Review `d.bin`, wait15 seconds and Confirm before that deadline.
Do not Confirm expired inputs or claim the candidate, policy, operating clock,
migration or Live is accepted until the actual native artifacts prove it.

### Correction from complete native state readback (local21:22)

The earlier statement that the2029 extension remained unconfirmed is superseded.
Complete journal verification and mechanical decoding of records618,733 and735,
with byte-exact full-state re-encoding, establish that record733 **did confirm
the2029 extension**: configuration confirmed, strategy configured,16 rows,
coverage end1793720363, no operating trailer. Record735 in owner generation5
retains that same configuration. The proposal under the132922Z capture matches
the actual confirmed configuration exactly except for its confirmation flag.
Health component `configuration_missing` was retained old health evidence,
not proof that the current configuration lost its confirmation.

Consequently `c.bin` was prepared from an outdated14-row base and Confirm at
local21:14:00 correctly refused `clock_extension_bounds`. The policy Review
then correctly refused `operating_candidate_history` because its historical
digest described the rejected append. The user did act within the approved
window; expiry was **not** the initial cause of this failed attempt. Later
retries at21:17 also encountered expiry. No candidate head or operating policy
was created. The operator was informed of the preparation error.

Terminal logs show AZ03 removed at21:10:52 for Position Sizer, then reattached
at21:13:46. Keep AZ03 attached during provisioning; another EA on the same
chart replaces it and changes the process-local challenge/owner generation.
No trade was observed; Position Sizer logged a canceled trade dialog.

The local maintenance pointer was corrected only after exact journal/proposal
comparison; its old contents were backed up. Fresh capture UTC14:22:26 passed
the unchanged diagnostic. Its forward append preserves the actual16-row
prefix, all non-clock fields, and extends to18 rows with fresh evidence.
Inputs `e.bin` / `f.bin` and matching service map were staged in Observe/flat,
without policy/authority/candidate/head pointers. The previous service map is
backed up. Private record `current-clock-maintenance-2122.private.json`; capture
`capture-20261103T142225Z`. Finite bootstrap ends local21:32:26 November3.
The operator must Review/Confirm extension `e.bin`, then Review policy `f.bin`,
wait15 seconds and Confirm. Verify actual journal/export/runtime artifacts;
user clicking Confirm alone is not evidence of acceptance. Live/Telegram off;
no migration staging, fence, Import or Commit.

### Actual native clock authorization accepted (local21:29)

After the operator confirmed `e.bin` and `f.bin`, independent artifact checking
verified confirmed policy bytes, matching policy digest in authority, exact
authorization record digest and owner generation in the validated native
journal, and the same policy in the actual operating checkpoint trailer.
Authorization journal sequence779, owner generation5; subsequent checked head
sequence810 retains one operating lineage. The historical digest matches the
staged18-row proposal. The local current-maintenance record was advanced only
after these checks. Private evidence `clock-authorization-2129.private.json`.

This proves policy authorization, not yet a working operating frame or renewal.
At the first subsequent monitor read the clock health was waiting with
`operating_service_source`, UTC absent, and baseline not current. AZ03Network
still presented its last historical service frame. Its policy reload is on
the normal300-second configuration cadence. Wait for and verify actual
operating adoption and fresh UTC before migration. Do not retire/reset any
proof stream now that real operating authority exists. No native restart,
migration staging/fence, Import/Commit, Live or Telegram occurred in this step.

### Confirmed runtime defect: candidate-to-operating replay

AZ03Network did reach the scheduled policy reload (next configuration time
advanced by300 seconds). Actual service status sequence21 then reported
`operating_replay_lineage`; clock health returned blocked and UTC remains absent.
This is a code defect after successful authorization, not another failed
operator confirmation or merely a slow reload.

Read-only replay of the actual candidate request/result and immutable seven
proof records established the cause: quote/http/quote/quote/http/quote/lease
replays READY under the unconfirmed candidate policy; the identical policy
with only `confirmed=true` replays ERROR `operating_replay_lineage`. Every
record's lineage matches the unconfirmed policy digest and differs from the
confirmed digest. `ConfigureCandidateProducer` writes the candidate using
`AZClockLineageId(request.policy)`; `ConfigureProducer` later verifies that same
global retained head using only the confirmed policy lineage. Confirm correctly
exports a confirmed policy and checkpoint, so these two namespaces cannot match.

No production code was changed for this diagnostic. Preserve all records,
candidate request/result, authority and journal. This is now an authorized
home: the earlier unused-candidate pointer retirement procedure is forbidden.
Do not normalize policy digests, relabel existing records, silently clear a head,
or pretend the candidate lease creates operating coverage. The repair must
retain the immutable proof chain, distinguish candidate evidence from active
leases, retain exact full-policy binding, reject foreign/candidate coverage,
and prove the full candidate -> Confirm -> producer -> Timer path in native
tests. Also inspect empty-view restore and the first post-pair overlap guard:
getting past the lineage error alone does not prove a usable initial operating
frame or restart after historical bootstrap expiry. Migration/Live remain
blocked. The operator should not be asked to repeat timed clock confirmations
while this source defect remains.

### ROUND33 source repair and deployment dependency

The candidate-to-confirmed replay defect now has Python/native regression
coverage. The immutable candidate prefix is retained as evidence only, with no
active lease/coverage; a new independent pair is required after verified restore.
Read-only replay of the actual seven-record production prefix returns READY
with zero coverage and no active lease. No journal, policy, head or batch was
rewritten. See [ROUND33 repair and verification](round33-candidate-operating-handoff.md)
for current test evidence and limitations.

The operator removed the EA and completely exited MT5 for this native lane.
Production remains closed, unmodified, Live/Telegram disabled. The new source
must not be installed using the old build identity. Review found the existing
Init rejects an old-build configuration before the panel can review a new one;
normal configuration validation also requires historical coverage of now after
the bootstrap has expired. A bounded design for manual identity-only build
adoption in Observe was approved by the operator, preserving every other
configuration byte and all existing clock authorization/proof. It now passes
the native integration regression, including expiry and literal restart.
Final build validation/installation remain pending; no native deployment or
new timed clock ceremony has been performed. Current detail is in ROUND33.
