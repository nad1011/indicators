# ROUND23 Item 6 — Integration Loop → candidate → Confirm still fails: Defect 1 FIXED at code level, Defect 2 WITHDRAWN, Windows proof pending

Base: remote head `1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`. Work done only in
the local tree `~/workspace/az03/1e3f488/`; no older tree touched.
**No push** (per task). **No production file changed.** No Python file
touched. No guard, freshness rule, linkage check, or Loop publication
requirement weakened. Native is **NOT RUN** on this Linux machine (no
Windows/MT5/MetaEditor/PowerShell/Wine/runner/private state), so the
three assertions below are **not claimed passing** — Windows must rerun
the `clock_integration` suite to prove closure.

## 0. Disposition

**Defect 1 FIXED at code level; Defect 2 WITHDRAWN (not a defect in
this block; `fake_symbol` kept only as a harmless generalization);
diagnostics sound; overall item DONE pending Windows verification
(once this report correction is accepted).** This is not a
DIAGNOSTIC-CARRY: one fixture defect (Defect 1) is proven by code
reading (not inferred from the combined assertions), repaired in the
fixture only, and stage diagnostics are added so the rerun shows
exactly which stage first fails if anything still fails. It is also
not a closed FIXED until Windows reruns `clock_integration`: the
Confirm-time validation of a Loop-produced result (cursor replay,
segment coverage, freshness/quote windows — §6) has never executed,
because publication never happened on the ROUND22 run. The rerun is
the proof, not this report.

### Review-fix (report correction only — no code changed)

An independent review of the original report returned FAIL on report
errors only (code and diagnostics judged sound; no code change is
strictly required to close the FAIL — keeping
`fake_symbol = b2.symbol` is strictly more general than reverting
to a hardcode). What had to change is the report, and this
corrected version does so, each correction verified by re-reading
the cited code:

- **F1 (Critical) — Defect 2 withdrawn:** the old derivation of
  `b2.symbol = AZ03-FIXTURE` is false; the actual chain gives
  `NAS100` (§2.1, §3.2), so the hardcoded-`NAS100` check would
  pass and no `operating_source_binding` barrier exists in this
  block. `fake_symbol` is kept only as a harmless generalization.
- **F2 (Important) — Defect 1 is server-only:** the old
  services-config text mismatches `b2` on server only; login,
  symbol, and magic already matched (§3.1). Defect 1 and its fix
  stand unchanged.
- **M1 — Line citation drift:** the `ParseConfig` binding check
  is `Loop.mqh:483`, not 497–498 (function starts :455).
- **M2 — 96-vs-97 wording:** not a gap, no registry-owner action
  needed; 96 literal + 1 harness assertion = registry 97 under
  the established convention (§6).
- **M3 — Diagnostic staleness on skipped steps:** a
  short-circuited Step's printed `loop_last_error` is stale from
  the prior Step and must not be attributed to that step (§4).

Note: the in-code comments at `ClockIntegrationCases.mqh:93-97`
and `:1462-1477` still carry the old wording (server+symbol
difference, a Defect 2 `operating_source_binding` barrier).
This report-only correction does NOT edit them — no code file
is touched — and their wording is superseded by this report
(§3.1, §3.2). Their stale wording must not be quoted as the
current account; aligning them is left to a future
code-touching round.

Explicit statement required by the task: **positive candidate services
assertions passing does NOT prove this integration path works.** The
services candidate cases (ServiceRuntimeCases) publish and validate
candidate files through the service producer directly; they never run
the Loop's config reload, the Loop's acquisition/linkage gate, the
Loop's candidate-producer pair, or the controller's Confirm against a
Loop-produced result. The integration path failed while the services
path passed, which is exactly why this item exists.

## 1. The failure as recorded (ROUND22)

Suite `clock_integration`: 97 summary cases, 3 failed, all three in
the ROUND20 Item 1 block of `AZClockIntegrationCases()`:

- `round20_candidate_loop_published`
- `round20_candidate_confirm_commits_policy`
- `round20_candidate_result_unchanged_after_confirm`

Windows diagnostics for the run show only
`stage=clockint_candidate_start` followed 266 ms later by
`stage=clockint_cases_complete` — no stage print inside the block, so
no prerequisite or Loop Step failure was visible. The three
assertions are combined conjuncts, so the failing conjunct was
unproven from the evidence alone. The trace below is therefore built
from code reading, and each claimed failure is tied to an exact
code path.

## 2. Integration path trace (each stage, file/line, what it requires)

All line numbers are in this tree. The block lives in
`mt5/Tests/AZ03/ClockIntegrationCases.mqh`, `AZClockIntegrationCases()`,
ROUND20 Item 1 block (now lines ~1440–1562).

### 2.1 Fixture setup (prerequisites, all before the Loop runs)

- Controller fixture: `AZControllerFixture(broker2, unused2, setup2,
  ready2, "9798")` (`ControllerCases.mqh:83-86`: copies the
  binding and ONLY overrides magic to `9798`), via
  `AZRiskFixture` (`RiskCases.mqh:14`, binding taken at :19
  from `AZRiskBinding()`), which is `AZStateBinding("9010")`
  with the symbol overridden to `NAS100`
  (`RiskCases.mqh:8`; `AZStateBinding` at `StateCases.mqh:6`
  defaults the symbol to `AZ03-FIXTURE`, but that default does
  not survive the Risk override). The resulting binding `b2`
  is **server `fixture-<nonce>`, login `1`, symbol `NAS100`,
  magic `9798`**. This is the binding the controller, the owner
  home, the policy, the config, and the Loop all share. Note
  the symbol: it is `NAS100`, not `AZ03-FIXTURE` — and
  `AZ03-FIXTURE` appears nowhere in `ClockIntegrationCases.mqh`,
  `ControllerCases.mqh`, or `RiskCases.mqh` (grep-confirmed),
  while the R20 block takes `b2=unused2.value.envelope.binding`
  at `ClockIntegrationCases.mqh:1480-1481` with no symbol
  override (grep confirms no `b2.symbol=` anywhere in that
  file).
- Owner home: `AZStorageDirectory(AZCITimerRoot(), b2, home2, error)`
  — short root `AZ03-T/<32-hex nonce>/`, resolved home 105
  relative characters (proven by the Timer block's own assertion at
  old line 596: short-root home length 105, inside the 258 bound).
- Services config written to `home2 + "az03-services.config"`.
- Clock map written to `home2 + "clockmap.bin"` and read back; the
  policy's `historical_digest` is the digest of the **decoded**
  map, so the Loop's later `ReloadClockMap` digest must match it
  byte-for-byte.
- Policy `ci_policy2`: id `policy-1`, config
  `native-fixture-config` / `v1`, build/reference
  `az_controller_build` / `az_controller_reference`,
  `confirmed=false`, binding `b2`.
- Config `ci_config2`: id/version `native-fixture-config` / `v1`,
  clock = decoded map, economics/anchor from the broker fixture,
  binding `b2`.

### 2.2 Controller stages (proven pattern — the Timer block passes these)

The Timer block in the same file (old lines 240–266) runs the
identical Init → Stage configuration → Confirm → Stage policy →
Confirm chain with magic `9799` and passes on Windows. The R20
block differs only in that its policy Confirm goes through the
candidate ceremony instead of the legacy path. So the controller
stages below are not the prime suspects; they are listed because
the new diagnostics cover them anyway.

| Stage | Code | Requires |
| --- | --- | --- |
| Init | `controller2.Init(AZCITimerRoot(), b2, …)` (`Controller.mqh:419`); publishes the EA challenge file at `Controller.mqh:428` (`AZPublishClockChallenge`) | Owner acquire, journal create, runtime Init; challenge file in `home2` |
| cfg_stage | `controller2.Stage(r20_cfg, error)` → `Panel.Stage` (`Panel.mqh:67`) | Binding match, action `configuration`, server epoch in window |
| cfg_confirm | `controller2.Confirm(error)` → `Panel.Confirm` + `Apply` (`Controller.mqh:577` config branch, lines 692–737) | Bound versioned build/clock/economics/complete flat ledger evidence; `AZManagementExecutionResolved`; then `ConfigureRuntime` |
| pol_stage | `controller2.Stage(r20_pol, error)` | Binding match, action `clock_lease_policy`, still in the 60 s Panel window (broker server epoch 1767672000 throughout) |
| pub_req | `controller2.PublishStagedClockCandidateRequest(error)` (`Controller.mqh:821` → `PublishClockCandidateRequest`, lines 832–847 → `Panel.PublishCandidateRequest`, `Panel.mqh:111` → `AZPublishCandidateRequest`, `ClockProvisioning.mqh:333`) | Staged clock action; current runtime challenge; 258-unit capacity preflight; request file + artifact read-back. Produces `clock-candidate-request.bin` with `expires_uptime_msc = GetTickCount64() + 60000`, challenge = controller runtime challenge, policy = staged (unconfirmed) policy, binding `b2` |

### 2.3 Loop Configure

`r20_loop2.Configure(AZ_DELIVERY_DISABLED, cloud, google, calendar,
NULL, NULL, NULL, home2, b2, source, error)`
(`Services/Loop.mqh:837` overload → base `Configure` at line 694):

- Root reconstructed from `home2` must reproduce `home2` exactly;
  all three transports non-null; delivery disabled.
- Fresh home: no `service-state.json` / `service.bin`, so
  `m_config` is **not** loaded here — it is loaded only by the
  Step config block (§2.4) or from a prior publication.
- Publishes the Loop process marker (`Loop.mqh:826`,
  `AZPublishClockProcessMarker`) with a fresh Loop service
  instance. This marker file is what candidate linkage (§2.5)
  later compares against the Loop's instance.

### 2.4 Loop Step 1 — config block, acquisition, candidate step

`CAZServiceLoop::Step` (`Loop.mqh:1317`). Step 1 (server
1767672000) enters the config block (`now_server >= m_next_config`
= 0) and, in order:

1. `ReloadConfig` (`Loop.mqh:1317` block → `ReloadConfig` →
   `ParseConfig`, `Loop.mqh:455`): reads `az03-services.config`.
   `ParseConfig` line 483 is the gate that matters:
   `if(!AZServiceBindingMatches(parsed.binding, m_binding))
   return AZFail(error, "service_config_binding", …)` where
   `AZServiceBindingMatches` (`Services/Transport.mqh:97`)
   compares **all four** fields (server, login, symbol, magic).
   On failure `config_ok=false`, so `m_next_config =
   now_server + 60` (1767672060) — Steps 2 (2001) and 3 (2002)
   will **not** rerun the config block, and `m_config` stays
   unloaded.
2. Operating-policy reload: `clock-policy.bin` absent at this
   point, so nothing loads; `m_operating_policy_loaded` stays
   false (required later by `ConfigureCandidateProducer`).
3. **Request acquisition** (`Loop.mqh:1360`): if a request file
   exists and nothing is acquired yet,
   `AcquireClockCandidateRequest` (`Loop.mqh:950`) runs. It
   requires the file present, binding equal to the Loop binding,
   a clock action, and unexpired uptime. It does **not** depend
   on `config_ok`, so acquisition still runs even when the
   config reload failed.
4. Action selection: `CandidateWorkDue()` (`Loop.mqh:1141`) is
   true (acquired, unpublished, producer unconfigured), so the
   Step's single request slot becomes the candidate action.
5. `CandidateProducerStep` (`Loop.mqh:1175`) →
   `ConfigureCandidateProducer` (`Loop.mqh:1080`) →
   `VerifyCandidateLinkage` (`Loop.mqh:1018`). In order, linkage
   requires: acquired request; file re-read with digest equal
   to the acquired digest; request id match; request shape;
   binding; clock action; unexpired; **`m_config.loaded`** and
   policy config id/version equal to the loaded config
   (`operating_candidate_config` if not — precision: that code
   is the expected one only if the earlier linkage gates at
   `Loop.mqh:1021-1033` — digest, id, shape, binding, action,
   expiry — pass first; publication failure itself is certain
   regardless of which linkage code fires); clock-map reload
   with digest equal to the policy's historical digest
   (`operating_candidate_history`); challenge file equal to
   the request challenge (`operating_candidate_challenge`);
   process-marker file equal to the Loop service instance
   (`operating_runtime_marker`). Any linkage failure here is
   **terminal**: `CandidateProducerStep` calls
   `ClearCandidateAcquisition()`, so the acquisition is gone
   and no pair or publication follows.
6. Only if linkage passes: candidate producer Configure
   (requires a non-operating home, a bound observation source,
   store/writer Configure, writer Begin under the candidate
   lineage), then one `PairStep` (`ClockProducer.mqh:289`):
   first call sends the cloudflare request (quote before/after
   from the observation source, Date header parsed), stages
   `stage=0` (pair in progress). A `PairStep` failure calls
   `FailPair` (`ClockProducer.mqh:146`): pair count reset and a
   **60 s retry uptime armed** — during that wait
   `CandidateWorkDue()` is false, so later Steps do not run
   candidate work at all.

### 2.5 Loop Steps 2 and 3

- Step 2 (2001): config block skipped (`m_next_config` 2060 or
  2300). If Step 1 completed a pair's first request,
  `CandidateWorkDue()` is true (pair in progress) and Step 2
  runs the second `PairStep` (google request) → pair completes
  → `BuildCandidateResult` (`Loop.mqh:1110`, frame marked
  `candidate`, evidence-local sequence 1, zero coverage, lease/
  head from the producer) → `PublishClockCandidateResult`
  (`Loop.mqh:985`, gated on the acquired request id/digest and
  candidate-result shape) writes `clock-candidate-result.bin`
  and sets `m_candidate_published=true`.
- Step 3 (2002): if already published, `CandidateProducerStep`
  returns true immediately; otherwise it continues the pair /
  retry logic above. Three Steps suffice only if Step 1
  acquires + configures + stages, and Step 2 completes the
  pair; any terminal failure in Step 1 or a retry-armed pair
  failure strands Steps 2–3 by design (config cadence / retry
  gating), which is why one early failure kills all three
  assertions with a fast (266 ms) block.

### 2.6 Confirm

`controller2.Confirm(error)` → `Panel.Confirm` + `Apply`
(`Controller.mqh:577` clock_lease_policy branch):

1. `ClockCandidateCheck` (`Controller.mqh:503`): published
   digest gate (`AZVerifyPublishedCandidateRequest` — file
   must be the published file, else `operating_candidate_absent`
   / `operating_candidate_digest`); action match; staged
   policy digest equal to candidate policy digest
   (`operating_candidate_policy`); result file read; proof
   store Configure; process-marker read; **fresh bound quote
   required** (`operating_service_runtime` if
   `!m_account.quote_ready`); then `AZValidateClockCandidate`
   (`ClockProvisioning.mqh:408`).
2. `AZValidateClockCandidate`: request/result shape and
   linkage, request digest equality, map-digest equality,
   request expiry against runtime uptime, then
   `CAZClockRuntime::ValidateCandidate`
   (`OperatingClock.mqh:594`): candidate status, sequence 1,
   zero coverage, current challenge echo, marker equals frame
   service instance, **pair/produced freshness**
   (`now - produced_uptime_msc <= 3000`, pair within 600 s,
   produced >= pair >= marker start), proof-head shape, lease
   structure, lease half-open window, and **quote agreement**
   (`|quote_utc - derived| <= 2000` and `derived - quote_utc
   <= 3000`, where `derived = observed_utc*1000 +
   (now - pair_uptime)`). Then candidate-lineage presence,
   cursor replay to READY over the candidate proof head,
   verified-head equality, and replayed candidate-segment
   coverage equality with the frame coverage.
3. Only after all that: Observe/flat/resolved guards
   (`clock_lease_policy_guard`), build/reference match,
   `AZClockPolicyAuthorizable`, journal trailer commit, then
   post-commit `AZPublishAuthorizedPolicy` exports
   `clock-policy.bin` + `clock-policy-authority.bin`
   (descriptor last). Confirm leaves the result file untouched
   (evidence stays candidate-shaped), which is what the third
   assertion checks.

## 3. Failure analysis — one proven fixture defect (Defect 1); Defect 2 withdrawn

### 3.1 Defect 1 (first failure on the ROUND22 run): services config binding mismatch

Pre-fix fixture text (old line 1465):

```
server=delivery-fixture, login=1, symbol=NAS100, magic=9798
```

Loop binding `b2` ( §2.1):

```
server=fixture-<nonce>, login=1, symbol=NAS100, magic=9798
```

Only the server differs — login, symbol, and magic already
matched — so Step 1's `ReloadConfig` refuses with
`service_config_binding` (`Loop.mqh:483`). The text was
copied from the services tests (`ServiceDeliveryCases.mqh:36`,
`ServiceRuntimeCases.mqh:122`), where the binding genuinely is
`delivery-fixture` / `NAS100` — but this block's Loop binding is
the controller binding, not the delivery binding. Consequences,
each following from the code cited in §2.4:

- `m_config` never loads (fresh home, no prior publication).
- Acquisition still runs (it does not depend on `config_ok`),
  so the candidate action is selected — and then
  `VerifyCandidateLinkage` refuses with
  `operating_candidate_config` (its `m_config.loaded` check
  precedes the map/challenge/marker checks — precision: that
  code is the expected one only if the earlier linkage gates
  at `Loop.mqh:1021-1033` — digest, id, shape, binding,
  action, expiry — pass first; publication failure itself is
  certain regardless of which linkage code fires), which is
  terminal:
  `ClearCandidateAcquisition()` runs, the pair never starts,
  and Steps 2–3 cannot re-acquire (config block next due at
  1767672060, after both Steps).
- `CandidatePublished()` stays false → assertion 1 fails;
  `r20_confirm` short-circuits on it → assertion 2 fails; no
  result file exists → assertion 3 fails.

This is proven, not inferred: the two bindings are both
constructible from the tree, and `ParseConfig`'s four-field
comparison is unconditional. The Timer block passing does not
contradict it — the Timer block writes no services config and
runs no Loop.

### 3.2 Defect 2 WITHDRAWN as a repaired barrier in this block: live-source symbol hardcode (old account retracted)

The old account — that `b2.symbol` was `AZ03-FIXTURE`, so the
hardcoded-`NAS100` check in `CAZR20CILiveSource::Quote` would
have refused the pair once Defect 1 was fixed — is FALSE, and
is withdrawn. The actual chain (§2.1) gives `b2.symbol =
NAS100`. The candidate producer quotes with the Loop binding
(`ConfigureCandidateProducer` passes `m_binding` at
`Loop.mqh:1096`; `PairStep` calls `m_source.Quote(m_binding,
…)` at `ClockProducer.mqh:303,307`), whose symbol is `NAS100`
— so the hardcoded-`NAS100` live-source check would PASS, not
refuse. The general `FailPair` mechanism is real
(`ClockProducer.mqh:146` arms a 60 s retry; `:303` routes a
`Quote` failure through it), but no symbol mismatch occurs in
this block, so no `operating_source_binding` refusal from
Defect 2 is expected on the rerun — and none is listed in the
Windows verification expectations (§10) or the §3.4 shortlist.

What remains is a harmless generalization, kept, not a repair:
the `fake_symbol` code (`ClockIntegrationCases.mqh:101-107`,
mirroring `CAZCIFakeSource.fake_symbol` at :42-50, set from
`b2.symbol` at :1525 before Loop Configure (:1529, Configure
call :1531) and before any Step) still refuses any non-bound
symbol, but in this block it sets `NAS100` — exactly the
default — so it is a no-op generalization, NOT a repair of a
proven barrier. The old "next barrier, masked behind Defect 1"
framing, and the old claim that Defect 2 was invisible on
ROUND22 because the pair never ran, are both retracted: the
pair never ran because of Defect 1 alone, and Defect 2 would
not have blocked it afterwards.

### 3.3 What was ruled out (and why)

- **Controller Init / config / policy stages:** the Timer
  block runs the identical chain and passes; the new
  diagnostics cover these stages anyway, so a surprise here
  will be visible rather than assumed away.
- **Challenge / marker files:** controller Init publishes the
  challenge file (`Controller.mqh:428`) from the same runtime
  that Publish reads; Loop Configure publishes the marker file
  with the Loop's own instance (`Loop.mqh:826`). Both linkage
  comparisons are therefore satisfiable — subject to the
  rerun's prints.
- **Map digest:** the map is written and read back before
  policy construction, and the Loop reloads the same file, so
  the digest comparison is satisfiable — subject to the rerun.
- **Capacity:** the short-root home is 105 relative
  characters (Timer block assertion); the candidate artifact
  destination fits the 258 bound on the reporting machine.
- **No product defect is claimed.** Nothing in this trace
  shows Loop, Controller, Panel, producer, or validation logic
  misbehaving: every refusal above is the guard doing exactly
  what its code says against fixture inputs that do not match
  the bound binding. Production is untouched, per the task.

### 3.4 Ranked shortlist if the rerun still fails (in check order)

The diagnostics (§4) are ordered so the first `ok=false` line
is the answer; if publication still fails, the expected order
of investigation is:

1. `step1 loop_last_error=operating_candidate_config` (or a
   config code) — config/map/challenge/marker linkage, §2.4.5.
2. `step1/step2` with a pair code (`operating_pair_disagreement`,
   `operating_offset_ambiguous_or_unauthorized`,
   `operating_request_enclosure`) — pair fit, §2.4.6/§6. No
   `operating_source_binding` expectation from Defect 2: in
   this block the bound symbol is `NAS100` (§3.2), so that code
   would only fire for a genuinely non-bound symbol, which does
   not occur here.
3. `step2/step3` with `published=false, failed=false` and an
   empty last error — retry/cadence stranding (pair retry
   uptime or config cadence), not a new refusal.
4. `confirm` code (`operating_runtime_freshness`,
   `operating_quote_stale`, `operating_candidate_proof_head`,
   `operating_candidate_coverage`, `operating_replay_error`) —
   Confirm-time validation of a Loop-produced result, §6.
5. Any `init/cfg_*/pol_*/pub_req` failure — controller-side
   surprise; the Timer block passing makes this least likely.

## 4. Diagnostics added (all nonsecret, bounded)

File: `mt5/Tests/AZ03/ClockIntegrationCases.mqh`, R20 block,
lines 1500–1559 (comment 1500–1509, captures 1511–1548, prints
1549–1559). Mechanism: the shared `error` value is reset before
each stage call and its code captured immediately after, so
each printed code belongs to that stage alone; a stage skipped
by a failed prerequisite prints `ok=false` with an empty code
(a skipped step's printed `loop_last_error` is stale from the
prior Step — see the note at the end of this section), and the
prerequisite's own line names the failure. Prints carry
booleans and error codes only — no binding, server, login,
account, key, digest, path, or message payload — one line per
stage, printed once before the assertions (not per tick).

| Print (prefix `AZ03 item6 stage=`) | Captures |
| --- | --- |
| `init` | Init ok + code |
| `cfg_stage` | Config Stage ok + code |
| `cfg_confirm` | Config Confirm ok + code |
| `pol_stage` | Policy Stage ok + code |
| `pub_req` | Publish-request ok + code + request-file existence |
| `loop_configure` | Loop Configure ok + code |
| `step1` | Step ok + code + Loop last error + acquired + published |
| `step2` | Same as step1 |
| `step3` | Same as step1 + candidate-failed flag |
| `confirm` | Confirm ok + code + policy-file + authority-file existence |
| `after_read` | Result-file read ok + code |

The Loop per-Step last error is the acquisition/linkage
signal: Step stores the candidate error in `m_last_error`
(`Loop.mqh:1429`) on candidate failure and clears it on
candidate success, while a terminal linkage refusal clears the
acquisition inside the Step — so `acquired=false` after Step 1
together with a linkage code identifies the linkage gate
without any new production accessor. Diagnostic-staleness note
(M3): Loop Step sets only `m_last_error` on candidate failure,
not the out-param `error.code` (`Loop.mqh:1429`), so a step's
printed `code=` is empty on candidate failure (the
`loop_last_error` is the signal, as stated above); but a
short-circuited Step's printed `loop_last_error` is stale from
the prior Step (the Step never ran, so `LastError()` still
holds the previous value). The first `ok=false` still
identifies the failing stage; Windows readers must NOT
attribute a skipped step's `loop_last_error` to that step.
The three assertions themselves are unchanged in meaning
(see §5).

## 5. Repair applied (fixture only) — Defect 1 repair plus the kept Defect 2 generalization

### 5.1 Services config built from the Loop binding (line 1485)

Before:

```
bool r20_svc_cfg=AZServiceWrite(home2+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9798\nconfig_id=native-fixture-config\nconfig_version=v1\n");
```

After:

```
bool r20_svc_cfg=AZServiceWrite(home2+"az03-services.config","server="+b2.server+"\nlogin="+b2.login+"\nsymbol="+b2.symbol+"\nmagic="+b2.magic+"\nconfig_id=native-fixture-config\nconfig_version=v1\n");
```

Why this preserves every requirement: `ParseConfig` now
matches all four binding fields, so `ReloadConfig` loads
`m_config` with id/version `native-fixture-config` / `v1` —
exactly the policy's id/version, so the linkage config check
passes without touching any guard. The values contain no
`=`/newline/control characters (server is `fixture-<32 hex>`,
login `1`, symbol `NAS100`, magic `9798`), and all six
required fields are still present. The Loop still publishes
only through its real candidate pair; nothing is hand-published.

### 5.2 Live-source symbol set to the Loop binding (lines 101–107, 1525) — kept as a harmless generalization, NOT a Defect 2 repair

Before: `CAZR20CILiveSource` hardcoded `binding.symbol !=
"NAS100"` refusal; the block never set a symbol.

After (unchanged code; corrected framing): the class gains a
`fake_symbol` field defaulting to `"NAS100"` (preserving its
behavior for any other use — it has no other use in the tree,
verified by grep), and the block sets
`r20_src.fake_symbol = b2.symbol;` before Configure. The check
still refuses any symbol other than the fixture's bound
symbol. But because `b2.symbol` is `NAS100` in this block
(§3.2), the assignment sets exactly the default: this change
is a no-op generalization here, not the repair of a proven
barrier, and the rerun does not depend on it. This mirrors the
existing `CAZCIFakeSource.fake_symbol` pattern. No production
observation source is involved — this is a test double only.

### 5.3 What was deliberately NOT changed

- No production Loop/candidate/Controller/Panel/producer/
  validation file touched.
- No guard, freshness (3000 ms), expiry (60 s), linkage,
  digest, capacity, or coverage check weakened or bypassed.
- No result file hand-published; the assertions still require
  the real Loop pair (`CandidatePublished()` from the Loop
  object, captured before Confirm as `r20_published`) and the
  real controller Confirm plus its policy/authority exports.
- The three assertions keep their names, conjuncts, and
  order (lines 1560–1562). Two evaluation-order-preserving
  adjustments only: `CandidatePublished()` is captured into
  `r20_published` after Step 3 (before Confirm — the Loop is
  untouched by Confirm, so the value is identical to the
  original pre-Confirm evaluation), and the two
  `FileIsExist` checks are captured into booleans after
  Confirm (files do not change between Confirm and the
  assertions). No assertion was added, removed, or reworded.

## 6. Residual risks the rerun must still close (honest limits)

These are not defects found in code; they are stages that have
never executed for a Loop-produced result and that depend on
live timing, so only the Windows rerun can settle them:

- **Confirm freshness (3000 ms):** `ValidateCandidate`
  requires `now - produced_uptime_msc <= 3000`, where
  produced uptime equals pair uptime at pair completion.
  Confirm runs immediately after Step 3 in the fixture, and
  the ROUND22 candidate section took 266 ms, so a prompt run
  passes — but a slow Tester run between pair completion
  (Step 2) and Confirm could fail with
  `operating_runtime_freshness`. The 3000 ms guard must not be
  weakened to accommodate a slow run; if it bites, the
  fixture's Step/Confirm sequencing (not the guard) is what
  needs revisiting.
- **Quote agreement (~2000 ms):** the broker quote
  (server 1767672000, offset 10800 → quote UTC 1767661200)
  agrees with the pair-derived UTC (≈1767661198 + Confirm
  delta) only while the Confirm delta stays small; the
  fixture comment already notes this tightness. Failure
  would surface as `operating_quote_stale` on the `confirm`
  line.
- **Pair fit vs live Step gaps:** `NormalizeAndFit` requires
  the two HTTP requests' normalized disagreement ≤ 2000 ms,
  which for the scripted Dates (00:59:56/57) means the Step 1→
  Step 2 request gap must stay under ~3000 ms; prompt Steps
  give ≈1000 ms. A stalled Step 2 would surface as
  `operating_pair_disagreement` on the `step2` line.
- **Confirm cursor replay:** replay to READY under the
  candidate lineage plus segment-coverage equality has never
  run for this result; failure would surface as
  `operating_replay_error` / `operating_candidate_proof_head`
  / `operating_candidate_coverage` on the `confirm` line.
- **Count note (untouched; NOT a gap, no registry-owner action
  needed):** literal comment-stripped `AZAssert(` tokens in
  this file count 96 (see §7), while `suites.json` pins
  `clock_integration` at 97 and Windows observed 97 summary
  cases. Ruling: 96 + 1 harness assertion = registry 97 under
  the established convention — `mt5/Experts/AZ03Harness.mq5:
  171-172` adds the common `actual_native_version` assertion,
  and `tests/test_az03_native_runner.py`
  (`test_clock_registry_includes_common_runtime_assertion`)
  asserts `case_count == body.count("AZAssert(") + 1`; the
  same pattern holds for sibling suites (provisioning 80→81,
  producer 84→85). The 1-count difference predates this item,
  is not caused by it (zero assertions added/removed), and is
  deliberately **not** "fixed" by moving the pin — there is
  nothing to flag to the registry owner.

## 7. Assert counts + suites.json disposition

Method: comment-stripped count (`/* */` and `//` removed,
then count `AZAssert(` tokens) for every native file touched.

| File | Before | After |
| --- | --- | --- |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | 96 | 96 |

No other native file touched. The 11 new `Print` lines add
zero assertions. **Therefore `mt5/Tests/AZ03/suites.json` is
byte-identical and NOT updated**: SHA-256
`ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`,
git blob SHA-1 `4db82da2c87bcf54e2e8472278fb2513f17a1281`
(unchanged, as required). Brace/paren/bracket balance of the
edited file verified 0/0/0. No MQL compiler exists on Linux,
so this is a text-level check only, not a compile claim.

## 8. Python verification (Linux)

No Python file touched, so no Python mirror changed and no
scoped Ruff run was required (Ruff scope = files touched =
none). Clock-area Python tests run:

- `tests/test_az03_native_sectionC.py`,
  `tests/test_az03_native_round20_item1.py`,
  `tests/test_az03_native_clock_producer.py`,
  `tests/test_az03_native_clock_adoption.py`: **117 passed**.
- `tests/test_az03_native_runner.py` (count/mirror-adjacent,
  includes the `clock_integration` case): 18 passed, 3
  skipped, **7 failed — all environmental**: each fails with
  `FileNotFoundError: 'powershell'`, i.e. the Windows-only
  runner binary absent on Linux. No runner, Python, or
  registry file was touched by this item, so these failures
  cannot be caused by it; they are reported here, not hidden.
- Combined run of all five files: 135 passed, 7 failed
  (powershell), 3 skipped.

Database side effect check: `data/processed/nas100.sqlite`
SHA-256 before and after the test runs is identical
(`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`),
no `-wal`/`-shm` sidecars present — nothing to restore.

## 9. Files changed (this tree only, no push)

1. `mt5/Tests/AZ03/ClockIntegrationCases.mqh`:
   - Lines 93–99: live-fake comment (symbol parameterization
     rationale).
   - Lines 101–107: `CAZR20CILiveSource` gains `fake_symbol`
     (default `"NAS100"`) used in its `Quote` binding check.
   - Lines 1462–1479: R20 block comment documenting the
     fixture defects and the diagnostics. NOTE (report-only
     correction): this in-code comment still carries the old
     wording — "differs in server and symbol" and a Defect 2
     `operating_source_binding` barrier — which this corrected
     report supersedes (§3.1, §3.2). The comment itself is NOT
     edited by this report-only correction (no code file is
     touched); aligning its wording is left to a future
     code-touching round, and its stale wording must not be
     quoted as the current account.
   - Line 1485: services config built from `b2` fields.
   - Lines 1500–1562: stage error-code capture + 11
     diagnostic prints + the three unchanged assertions
     (with `r20_published` / file booleans captured as
     described in §5.3).
   - Line 1525: `r20_src.fake_symbol = b2.symbol;`.
2. This report:
   `docs/handoffs/2026-10-28-az03-native/continuation/round23-item6-report.md`.

Production files, `suites.json`, the runner, and all Python
files: untouched.

## 10. Windows verification still owed (closure criteria)

Windows must, on the returned head containing this change:

1. Recompile the common harness (0 errors / 0 warnings,
   MetaEditor 6230 or current) and rerun the
   `clock_integration` suite with the guarded runner.
2. Confirm all three assertions pass:
   `round20_candidate_loop_published`,
   `round20_candidate_confirm_commits_policy`,
   `round20_candidate_result_unchanged_after_confirm`,
   with the suite summary still at 97 cases.
3. Report the `AZ03 item6 stage=…` journal lines. Closure
   requires the expected stage pattern, not just green
   assertions: `init/cfg_stage/cfg_confirm/pol_stage/
   pub_req` ok=true with empty codes and `request_file=true`;
   `loop_configure` ok=true; `step1` ok=true with
   `acquired=true` (pair in progress); `step2` ok=true with
   `published=true`; `step3` ok=true with `published=true,
   failed=false`; `confirm` ok=true with empty code and both
   files true; `after_read` ok=true. Any `ok=false` line
   reopens this item at that stage per the shortlist in §3.4
   — do not re-mark it by editing the fixture to skip the
   stage.
4. If `confirm` fails on freshness/quote timing (§6) despite
   a published result, report the exact code and the
   Step-to-Confirm elapsed time; that is a fixture-sequencing
   question, not a license to weaken the 3000 ms / 2000 ms
   guards.

Until (1)–(3) are satisfied, this item stays DONE-pending-
Windows-verification (Defect 1 fixed at code level, Defect 2
withdrawn, diagnostics sound — once this report correction is
accepted), and the overall status remains
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Live
stays disabled; no migration commit, EA attach, operator
Import/Commit, C1–C8 step, or real Telegram send is authorized
by this item.
