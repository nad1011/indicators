# ROUND18 Item 2 — INDEPENDENT REVIEW (production wiring)

**Role:** Item 2 INDEPENDENT REVIEWER (did not implement this item; no subagents used).
**Tree:** `~/workspace/az03/5e67416/` only (base `5e67416250fd8e42281a8410da4912f6b2930775`).
**Reviewed report:** `docs/handoffs/2026-10-28-az03-native/continuation/round18-item2-report.md`
(claims re-checked from source, not taken from the report).

## VERDICT: PASS WITH LIMITATIONS

The four wiring items are genuinely present at production call sites in source, and
every re-run count the implementer claimed reproduced exactly. Three Important
findings (F1–F3) and two Minor findings (F4–F5) are recorded below; none is graded
Critical, and none is a fail-closed, stale-descriptor, lease-revival, or
boundary-ordering break in the primary paths — those paths all verify. The findings
qualify, but do not overturn, the wiring: the report overstates two routes
(F1, F3), and one fail-closed seam survives by design of the retained legacy path
(F2). Item 3 is **not blocked** by this review, provided F1–F3 are carried as
recorded limitations and the report's overstated sentences are corrected before
any return handoff reuses them.

**Native compilation cannot be proven here — stated explicitly.** No MT5 /
MetaEditor / PowerShell / Wine / runner / private state exists on this machine.
All 17 new native asserts remain **NOT RUN**. PASS here means code-level correct
with Windows native observation still owed, never "works on MT5". No push, no
Live, no production EA attach or AlgoTrading change, no migration commit, no real
Telegram send, no real trade/SLTP, no trust-key action was performed by this
review. No guard was loosened by this review; no native case is marked passed.

## (a) CANDIDATE CEREMONY — verified, with F1 and F2

**Genuine production path (verified).** The real EA route is:
`mt5/Experts/AZ03.mq5:26` `OnChartEvent` → `Controller.mqh:1062` `ChartEvent` →
`Panel.ChartEvent` (Review → `ReviewFile` → `Stage`) → `Controller.mqh:1080-1085`
(`object=="AZ03.Review"`) → `PublishStagedClockCandidateRequest` (`Controller.mqh:756`)
→ `PublishClockCandidateRequest` (`Controller.mqh:766`) → `Panel.PublishCandidateRequest`
(`Panel.mqh:95-98`) → `AZPublishCandidateRequest`. This is a real production path,
not a test-only branch: a failed Review returns early (no publish), a non-clock
review publishes nothing (action check at `Controller.mqh:1083`), and a failed
publication returns false to the EA program (which prints the error).

**Map selection and expiry (verified).** `Controller.mqh:766-782`:
`clock_lease_policy` uses the current configuration clock map
(`m_state.value.controls.configuration.clock`); `clock_recovery` uses the proposal's
own historical map (`request.recovery_proposal.historical`). Request id is
`candidate-<GetTickCount64()>-<challenge nonce>` and expiry is publication uptime
+ 60000 ms in both cases. `Panel.mqh:124-138` `PublishStagedCandidateRequest`
duplicates this construction (see F1).

**Published gate runs first (verified).** `Controller.mqh:489-498`
`ClockCandidateCheck`: the published gate via `AZVerifyPublishedCandidateRequest`
(`ClockProvisioning.mqh:363-380`) runs before the legacy
`FileIsExist → return true` line. Absent file with a published digest →
`operating_candidate_absent`; digest mismatch → `operating_candidate_digest`
(also non-hex64 published digest → `operating_candidate_digest`). Full candidate
validation still runs after the gate.

**Service Step acquisition (verified).** `Services/Loop.mqh:1089-1092`: once per
config pass, only `if(!m_candidate_acquired && FileIsExist(...))` does Step attempt
`AcquireClockCandidateRequest`; homes without a request file take no action, and a
failed attempt only records `m_last_error` and retries at the next config pass.
`AcquireClockCandidateRequest` (`Loop.mqh:927-941`) is fail-closed on absence
(`operating_candidate_absent`), then checks binding, clock action, and uptime
expiry, and reads back via `AZReadCandidateRequestFile` (byte-identical artifact
required). The legacy absent-returns-true behaviour does **not** leak into service
acquisition: that method has no legacy branch.

**F1 (Important) — `StageClockCandidate` is NOT a production route, despite the
report's wording.** The report calls `StageClockCandidate` (`Controller.mqh:744`)
"**the** production Panel route for clock actions". A whole-tree grep finds
**zero** callers of `StageClockCandidate` — no EA, service, or test call site.
The genuine production route is the ChartEvent → `PublishStagedClockCandidateRequest`
route above. Likewise `Panel.PublishStagedCandidateRequest` (`Panel.mqh:124`) has
exactly one caller, the new integration test
(`ClockIntegrationCases.mqh:1008`); production Controller code builds the candidate
itself and calls `Panel.PublishCandidateRequest`, never the Panel staged method.
Consequence: (i) the ROUND18 finding-1 class ("defined but no production call
site") is substantially but not completely closed — `PublishClockCandidateRequest`
now has a genuine production caller, but two publication entry points remain
callerless/duplicated; (ii) the two request-construction sites
(`Controller.mqh:766` vs `Panel.mqh:124`) can drift (today they agree on id/expiry
and on the lease/recovery map rule). Owner: service/EA owner — either wire
`StageClockCandidate` to a real caller or correct the report to name the
ChartEvent route as the production route and mark `StageClockCandidate` and
`Panel.PublishStagedCandidateRequest` as available-but-unwired APIs; do not carry
the "the production route" sentence into the return handoff uncorrected.

**F2 (Important) — failed-publication seam: absent can still pass via legacy
after a reported failure.** `Panel.PublishCandidateRequest` (`Panel.mqh:95-98`)
clears the published flag on failure, and `Controller.mqh:1080-1085` keeps the
stage on publication failure ("the operator retries Review"). But nothing at
Confirm time distinguishes "never published" from "publish attempted and failed":
after a failed publish the flag is clear, so `ClockCandidateCheck` falls through
to the legacy `FileIsExist → return true` branch when no file exists, and a
subsequent bare Panel Confirm succeeds with no candidate file. The operator does
get an explicit error (ChartEvent returns false, `AZ03.mq5` prints it), so this
is not silent in the sense of unreported — but it is fail-open at the gate: the
only thing standing between a failed publication and a candidate-less Confirm is
operator discipline, not code. The same applies to `StageClockCandidate`'s
failure path (stage held, flag clear). Note the boundary of this seam: an EA
restart does **not** widen it, because the pending stage itself is in-memory
(`Panel.mqh:78-84` Confirm requires `m_pending`), so no Confirm can follow a
restart without a fresh Stage. Also, a stale file left by an earlier publication
does not pass silently: with flag clear and a file present, full validation runs
(policy-digest equality, result file, replay), so a mismatched stale file
refuses. Owner: ceremony-design owner — decide explicitly: either accept the
legacy fallback after failed publish as designed (and say so), or add an
"attempted-publish" latch that refuses Confirm until re-Review or Cancel. Until
decided, the ceremony must not be described as fully fail-closed.

**Absent/substituted sweep (otherwise clean).** No other path found where an
absent or substituted request passes silently: published-flag gate refuses both;
service acquisition refuses absent; present-file-without-flag runs full
validation (strength of that validation depends on carried-open Section C M1 —
replayed vs claimed coverage equality — which Item 2 did not change; see
Limitations).

## (b) PRODUCER RESTART — verified

**Order (verified).** `Services/Loop.mqh:828-909` `ConfigureProducer`: policy/map
check → journal verify-or-repair (see (c)) → challenge read/binding → proof
store/writer `Configure` → single lineage → writer `Begin` → producer `Configure`
→ **restore block (lines ~892-908) → `m_producer_configured=true` (line 909)**.
The restore block runs before any pair (first pair can only come from
`OperatingProducerStep` → `PairStep`, which requires `m_producer_configured`)
and before the configured flag.

**Fresh homes (verified).** `if(m_proof_writer.HasHead())` guards the block; a
fresh home skips it and proceeds to `m_producer_configured=true`.

**Failure paths (verified, not just happy path).** Every restore failure returns
before line 909, so `m_producer_configured` stays false and
`OperatingProducerStep` (`Loop.mqh:1008`) retries `ConfigureProducer` on the next
clock Step. `RestoreViewFromCursor` (`Services/ClockProducer.mqh:216-222`)
requires cursor READY output and head equality with the writer head;
`RestoreView` (`ClockProducer.mqh:224-276`) validates binding/history/generation,
row/proof/digest alignment, row validity, and re-derived coverage digest
**before** copying anything into the view, and refuses on a live lease or a
non-empty view — so a failed restore leaves no partial view and a retry is safe.
Retained rows are preserved exactly (direct cursor coverage, never rebuilt);
no lease is revived (`m_has_lease` refusal, gap set true, coalesce group
emptied, last quote cleared); the outage gap is never backfilled (first
post-pair step starts a new group); a wrong-policy/generation head refuses via
unknown lineage in the cursor. The Step-level behaviour is consistent:
`Step` returns true at the end (`Loop.mqh` Step tail) even when the pair step
fails, so the services restart test's "Step succeeds but no pair" shape is real,
not an artefact.

## (c) AUTHORITY/EXPORT REPAIR — verified, with F3

**Verify-then-repair-once-then-re-verify (verified).**
`ClockProvisioning.mqh:564-573` `AZVerifyOrRepairCommittedPolicyAuthority`:
first `AZVerifyCommittedPolicyAuthority` against the current tip; only on failure,
`AZRepairPolicyExportFromJournal` (`ClockProvisioning.mqh:537-544`, tip-only
source via `AZReadCommittedOperatingCheckpoint`, which verifies the whole chain
and takes only the tip); then exactly one re-verification; `repaired` is true
only when the repair path produced the passing verification. Called from
`ConfigureProducer` (`Loop.mqh:857-862`) only when `journal.bin` exists, setting
`m_operating_policy_journal_verified=true` on success.

**Stale descriptor (verified).** An ordinary commit preserves the trailer but
advances sequence/record digest, so the old descriptor fails with
`operating_policy_stale` (`ClockProvisioning.mqh` tip check) and is then
**replaced** from the tip and re-verified — never accepted as-is. **Repair
failure:** `AZVerifyOrRepair...` returns false → `ConfigureProducer` returns
false → producer unconfigured. **Config-change-after-commit:** repair publishes
the same policy, so the config link still fails on re-verification (code comment
and `AZVerifyCommittedPolicyAuthority` config check, `ClockProvisioning.mqh`
descriptor verification). **Corrupt journal:** repair itself fails via the
checkpoint reader. **Revoked/superseded export:** repaired to the CURRENT tip
policy, never restored to the superseded one (tip-only source). **Repair is
never a Confirm:** `AZRepairPolicyExportFromJournal` writes no journal record,
stages no policy, and takes no caller bytes — only re-exports the committed tip.

**F3 (Important) — `Loop.RepairPolicyExport` is unwired; the report's service-
program claim is false.** `Loop.RepairPolicyExport` (`Loop.mqh:974-976`) is a
public method with **zero** callers: `mt5/Services/AZ03Network.mq5` calls only
`g_loop.Step` (lines 67, 73) and never `RepairPolicyExport`. The report sentence
"The service program calls it at startup before the first acquisition" is
inaccurate. What actually executes at startup is `ConfigureProducer`'s
automatic verify-or-repair sequence (plus a service restart re-running it) —
which does satisfy the ROUND18 brief's "how the service safely starts/restarts"
requirement. But there is no operator trigger (no button, CLI, or service-
program call) for the standalone step, so "documented executable operator step"
currently means "documented callable method + automatic startup path", not an
operator-invokable step. Owner: service owner — either wire a real trigger or
correct the report to describe the automatic path as the executable path and
`RepairPolicyExport` as an unwired callable.

**RETAINED-OPEN journal-absent limitation — justified, not an evasion.**
Assessment: the reasoning holds. (1) Tightening would brick genuine standalone
homes in-tree: the services restart test home is journal-absent by design, and
the implementer's design correction (original loop homes carry a producer event
journal with no operating trailer, which correctly refuses) shows the topology
is not uniform. (2) The closure condition is explicit and testable:
confirmation on the real service host that the service home IS the EA owner
directory (which always carries `journal.bin`), after which the else-branch at
`Loop.mqh:862` must refuse instead of setting the flag false. (3) The
limitation is labelled, not hidden, in code (`Loop.mqh:839-856` comment and
member comment), in the report, and in the native restart test, which asserts
`!OperatingPolicyJournalVerified()` as the documented descriptor-only outcome
(`ServiceRuntimeCases.mqh:246`). Descriptor-only loads are never presented as
journal-tip proof in any of these places. It remains open, owned by the Windows
lane, and Item 2's (c) is therefore complete only in the "explicitly retain"
sense the ROUND18 brief allowed ("close or explicitly retain").

## (d) STORE BOUNDARY — verified

**Order (verified).** `AZPublishCandidateRequest` (`ClockProvisioning.mqh:333-350`):
(1) encode + digest, full lowercase hex64 enforced; (2)
`AZOperatingProofHomeCapacity(home,error)` at line 338 **before any publication**
— over-limit refuses with nothing written (no request file, no artifact);
(3) request file published, then read back via `AZReadCommittedBinary` and
byte-compared, mismatch → `operating_publish_readback` before any artifact
publication; (4) artifact published at `clock-proof/artifacts/<full 64-hex
digest>` via `AZPublishRawArtifact`, never truncated; (5) final canonical
verification via `AZReadCandidateRequestFile` (wrapped file + artifact
identity), digest mismatch → `operating_publish_readback`. No write-then-check
ordering bug exists on this route.

**Raw-artifact read-back (verified).** `AZPublishRawArtifact`
(`ClockProvisioning.mqh:281-307`): after `FileMove`, re-opens the published
path, reads the bytes, byte-compares with the payload; unavailable/mismatch →
`operating_publish_readback`. The capacity preflight stays with the caller, as
documented; a home without a trailing separator fails closed via
`AZOperatingResolvedProofHome` (separator required).

**Genuine boundary regression (verified, not a fit claim).** The capacity bound
is 258 resolved UTF16 units (`OperatingClock.mqh` `AZOperatingProofPathCapacity`:
`n+86>258` refuses, i.e. resolved home 172 → destination 258 accepts, 173 → 259
refuses). Native tests (`ClockProvisioningCases.mqh:524,531`): over-limit
(resolved 173) refuses with `operating_path_capacity` and neither the request
file nor the full-digest artifact exists; at-limit (resolved 172) publishes with
a hex64 digest, both files exist, and read-back round-trips with the same digest
and request id `req-1`. Python mirrors the same 172/258 vs 173/259 pattern for
absolute and relative homes (`clock_adoption.py:545+`,
`test_az03_native_round18_item2.py:394,416`). This is a real at/over-boundary
regression adapted to this route.

## (e) COUNTS AND SCOPE — verified where verifiable

**Current counts (verified by this reviewer).** `suites.json` sums to **3667**;
`clock_provisioning` 81, `clock_integration` 77, `services` 354 — matching the
report. Literal `AZAssert(` recount (plain grep, same convention as the report):
provisioning 80, integration 76, services file `ServiceRuntimeCases.mqh` 157,
`ClockProducerCases.mqh` 84, `ControllerCases.mqh` 185 — matching the report's
literal figures (80/76/157/84/185). **17 new native asserts exist and are
counted:** 5 provisioning (`round18_candidate_*`, `round18_published_candidate_*`),
6 integration (3 repair + 2 Panel + 1 startup-order), 6 services (restart block)
— all found by name grep, all labelled NOT RUN / WINDOWS-PENDING in comments.

**Baseline caveat (not a finding against the implementer, but a limit of this
review).** The tree carries no `.git` metadata, so the claimed baselines
(provisioning 76, integration 71, services 348, total 3650) and the deltas
(+5/+6/+6/+17) **cannot be independently re-verified from this tree**; only the
current values and the 17 new asserts were verified. The services suite total
(354) additionally aggregates several case files, of which only
`ServiceRuntimeCases.mqh` was literally recounted; the +6 therefore rests on the
other services files being unchanged, which is likewise unverifiable in-tree.
Push-time diff against remote head `5e67416` remains required (report
limitation 5, endorsed).

**Scope / guards / weakening.** A whole-tree grep for `ROUND18 Item 2` markers
hits only the report's listed files (4 production `.mqh`, 3 native test files,
2 Python modules, the new Python test) plus `__pycache__` artefacts (see F5).
No previous report was found carrying Item 2 markers, and no file outside Item
2's scope carries Item 2 changes. No guard constant was changed in the reviewed
code (258 bound, 600/300/3000 limits, 60000 ms candidate expiry is new, not a
loosening); existing asserts were not altered in the reviewed blocks — the one
noted behaviour change (an existing Section C candidate-publish assert now runs
through the capacity-checked, read-back-verified path) is a strengthening.
These "unchanged" claims share the no-baseline caveat above and are stated as
"no evidence of change found in review", not as diff-proven.

**F5 (Minor) — `__pycache__` artefacts.** `src/az03_native/__pycache__/` and
`tests/__pycache__/` `.pyc` files contain Item 2 strings (they are test-run
artefacts, partly regenerated by this review's own re-runs). They must be
excluded from any push diff; they are not source changes.

## (f) OPEN-ITEM HONESTY — accurately stated, and it qualifies "end-to-end"

**Verified as stated.** `Step` does not call `PublishClockCandidateResult`:
the only occurrences in `Loop.mqh` are the definition (line 956) and comments
stating Step never mints a result from an ordinary ready frame; `AZ03Network.mq5`
does not call it either. `PublishClockCandidateResult` itself is correctly
gated (requires an acquired request, matching request id/digest/binding, and
`AZProvisioningCandidateResultValid` shape: candidate status, sequence 1, zero
coverage — a ready frame fails shape validation by design). The report states
this openly as limitation 2 (owner: service owner; Section C L5 still open) and
does not hide it.

**Grading of "end-to-end" (explicit).** The ceremony is end-to-end **for the
authorization leg only**: Review → publish → service acquire → Confirm gate is
a real, wired, fail-closed (subject to F2) chain in production code. It is
**not** end-to-end for candidate production: no producer candidate mode exists
to mint a valid candidate frame, so `PublishClockCandidateResult` can never be
fed a valid frame from ordinary production, and the report's summary chain
"Review → publish → service acquire → Confirm gate → result publication"
overstates the last link. The result-publication link is wired and gated but
dangling. This does not overturn the verdict, but the return handoff must not
repeat the summary chain without the L5 qualifier.

## RE-RUN COUNTS (independent, this review)

- New file `tests/test_az03_native_round18_item2.py`: **14 passed, 0 failed,
  0 skipped** — matches the claim exactly.
- Focused regression set (new file + sectionC, clock_adoption, sectionB,
  clock_producer, clock_producer_extra, coalesce_digest_p2,
  controller_recovery_p2p4, operating_certification, path_bound_p1p3,
  controller, sectionA, broker_driver): **251 passed, 1 skipped (pre-existing),
  0 failed** — matches the claim exactly.
- Scoped Ruff (`python3 -m ruff check` on `clock_adoption.py`,
  `clock_producer.py`, `test_az03_native_round18_item2.py`): **all checks
  passed**. (Note: bare `ruff` binary is not on PATH in this environment;
  `python3 -m ruff` works and is what was run.)
- Full pytest was not run and is not claimed (environmentally blocked partial
  tree, as the report states). Native suites were not run (no MT5 here).

## FINDINGS SUMMARY

| # | Grade | Finding | Owner |
|---|---|---|---|
| F1 | Important | `StageClockCandidate` has zero callers; report's "the production Panel route" wording is wrong. Real route is ChartEvent → `PublishStagedClockCandidateRequest`. `Panel.PublishStagedCandidateRequest` is test-only; two construction sites can drift. | Service/EA owner |
| F2 | Important | Failed-publication seam: stage kept, flag clear, later bare Confirm passes via legacy absent path. Operator gets an explicit error, so not unreported — but the gate itself does not distinguish failed-publish from never-published. Needs an explicit design decision (accept legacy fallback, or add an attempted-publish latch). | Ceremony-design owner |
| F3 | Important | `Loop.RepairPolicyExport` has zero callers; report's "service program calls it at startup" is false. Executable path in reality is `ConfigureProducer`'s automatic verify-or-repair. Wire a trigger or correct the report. | Service owner |
| F4 | Minor | Python mirror diverges from native on journal-absent default: mirror refuses by default and needs explicit `allow_descriptor_only=True` to model native's descriptor-only branch (`clock_adoption.py:485+`). Native's riskier default is therefore tested only via opt-in flag, not as the default path. | Item 2 / mirror owner |
| F5 | Minor | `__pycache__` artefacts carry Item 2 strings; exclude from any push diff. Baselines/deltas unverifiable in-tree (no `.git`); push-time diff against `5e67416` required. | Parent/coordinator at push time |

No Critical findings. No finding asserts a guard was loosened, a test weakened,
a lease revived, a stale descriptor accepted, or a boundary check ordered after
a write — the primary paths for all four were verified fail-closed in source.

## LIMITATIONS WITH OWNERS (carried, not closed by this review)

1. **Native compilation unproven; all 17 new native asserts NOT RUN; 3667 is a
   prediction until Windows observes counts** (owner: Windows operator).
2. **Producer candidate mode still OPEN (Section C L5); result publication is
   wired/gated but dangling, so the ceremony is end-to-end for authorization
   only** (owner: service owner).
3. **Journal-absent acquisition RETAINED-OPEN**; closure needs real-host
   confirmation that the service home IS the EA owner directory, after which
   `Loop.mqh:862` else-branch must refuse (owner: Windows lane).
4. **Section C M1 still open** (native candidate validation does not compare
   replayed coverage to the frame's claimed coverage); present-file full
   validation strength depends on it (owner: whoever next touches candidate
   validation).
5. **F1–F3 corrections** to the Item 2 report before its sentences are reused in
   a return handoff (owners per table above).
6. **Services +6 and suite deltas rest on the unverifiable-in-tree baseline**
   (see (e)); Windows observed counts are the authority.
