# ROUND14 Task A / C1b — INDEPENDENT REVIEW

Date: 2026-10-30. Reviewer: independent reviewer for Task A / C1b ONLY
(single worker, no subagents). Scope: the implementer's report
`round14-taskA-c1b-report.md` and the nine files it names, against the
repair plan (`docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`,
Task 1 C1b section), the 1b brief/preflight in
`docs/handoffs/2026-10-28-az03-native/continuation/round14-implementation/`,
and the existing headers. Repo `nad1011/indicators`, branch
`feature/az03-native-mql5`, base `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`,
local tree `~/workspace/az03/1fee133/`.

## Verdict: FAIL (one Critical registration defect; codecs themselves verified)

The C1b codecs, frozen bytes, authority separation, and Python vectors
all verify independently (see §2). But the native suite as wired cannot
compile when invoked, so the 60 native cases are not merely
WINDOWS-PENDING — they are currently unrunnable. That is a registration
defect under the review's verdict rule, so the verdict is FAIL, not
PASS WITH LIMITATIONS. The fix is small and touches no codec (see F1),
but Task B must wait for it plus a Windows recompile/run of the suite.
Nothing in this review was fixed by the reviewer: no source, test, or
registry file was modified, and nothing was pushed. (Pytest caches
created by this review's own test runs were removed afterwards.)
Live stays disabled. All 60 native cases are NOT RUN — none is called
passed here.

## 1. Findings

### F1 — Critical — harness calls a void cases function in a string expression

- `mt5/Tests/AZ03/ClockProvisioningCases.mqh:146`:
  `void AZClockProvisioningCases()`.
- `mt5/Experts/AZ03Harness.mq5:220-221`:
  `#ifdef AZ03_CLOCK_PROVISIONING_SUITE` /
  `extra_cases=","+AZClockProvisioningCases();`
- Every other harness suite block calls a string-returning function
  (e.g. `AZContractCases`, `AZObserveCases`, `AZBrokerSessionsCases`,
  `AZBrokerSessionsDriverCases` — all declared `string`), and the
  harness summary JSON at `AZ03Harness.mq5:232-235` interpolates
  `extra_cases` as `,"fragment"` after `actual_native_version`.
  A void function cannot be used as an expression operand in MQL5, so
  MetaEditor compilation fails exactly when
  `AZ03_CLOCK_PROVISIONING_SUITE` is defined — i.e. exactly when the
  Windows runner invokes this suite (`scripts/test_az03_mql5.ps1:248`
  maps `clock_provisioning` to that define). Without the define the
  file compiles unused and the defect is silent, which is presumably
  how it survived re-reading.
- Expected: a string-returning cases function, mirroring
  `AZObserveCases` (`mt5/Tests/AZ03/ObserveCases.mqh:42,135`), returning
  a JSON fragment such as
  `"clock_provisioning":{"passed":<az_failures==before>}`. A bare
  signature change returning `""` is NOT sufficient: it would leave
  `extra_cases=","` and produce invalid summary JSON
  (`...,"actual_native_version":N,}`).
- Effect: the implementer's claim that the harness block "mirrors the
  existing suite blocks" is wrong in this one respect, and the §6
  statement that the suite is "WINDOWS-PENDING" understates the
  problem: the suite cannot run at all until F1 is fixed and the
  harness recompiles. This blocks Task B (see §5).

### F2 — Important (pre-existing, not introduced by C1b) — absent-optional encoding divergence is real and also breaks cross-decoding

- Python `src/az03_native/service_contracts.py:489-491`
  (`_enc_optional_text`): emits `Bool(present)` and emits the `Text`
  field only when present. Its decoder (`:494-497`) consumes no `Text`
  bytes when absent.
- Native `mt5/Include/AZ03/StateCodec.mqh:15-20`
  (`AZStateCodeAZOptionalText`): always encodes `Bool(present)` AND
  `Text(value)`, so an absent optional with empty value still emits
  4 zero bytes, and its decoder always reads a `Text`.
- Consequence, stronger than "not byte-identical": a native-encoded
  absent optional misaligns a Python decode (Python stops after the
  Bool and parses the 4 zero bytes as the next field), and a
  Python-encoded absent optional misaligns/fails a native decode
  (native reads the next field's bytes as a Text length). Any real
  candidate request/result/descriptor carrying an absent optional
  (envelope `utc` absent, map `evidence_id` absent) is therefore not
  cross-language decodable today.
- The implementer's workaround is sound for C1b fixtures only: both
  C1b fixtures use present optionals (envelope utc
  `2026-01-01T00:00:00+00:00`, evidence_id `ev-1`), and §2 below
  confirms those fixtures are byte-identical across languages.
  Judgement: this needs an explicit design decision before Task 4/5,
  because either fix changes frozen bytes (change the Python encoder
  to always emit the Text, or change the native encoder to omit it —
  both alter existing encodings and digests, and the native side is
  the frozen one). It does not block Task B from starting on
  present-optional paths, but Task B cannot be accepted as complete
  for general maps (absent optionals) until the decision is made, and
  Task 4 Stage/Confirm and Task 5 certification, which consume these
  bytes across languages, must not proceed on the assumption that
  absent-optional sidecars round-trip.

### F3 — Minor — native "python_bytes_exact" cases check length only for result and authority

- `mt5/Tests/AZ03/ClockProvisioningCases.mqh`: the
  `c1b_candidate_request_python_bytes_exact`,
  `c1b_candidate_result_python_bytes_exact`,
  `c1b_policy_authority_python_bytes_exact`, and
  `c1b_transition_descriptor_python_bytes_exact` cases compare only
  `ArraySize(reencoded)==ArraySize(python_*)`, not bytes. For request
  and descriptor this is covered natively by the SHA256 digest asserts
  (`fbd67e…`, `d9d0fd…`); for result and authority there is no native
  digest assert, so native byte-identity for those two payloads is not
  self-pinned by the suite. This review's independent comparison (§2)
  establishes byte-identity for all four, so this is a test-strength
  gap, not a codec defect. The Windows lane should strengthen the
  result/authority cases to a byte comparison (or digest asserts)
  when F1 is fixed.

### F4 — Minor — candidate-result codec does not constrain frame lease binding/identity (both languages, by parity)

- Native `AZProvisioningCandidateResultValid`
  (`ClockProvisioning.mqh`) and Python `_validate_candidate_result`
  (`service_contracts.py:1513-1555`) check frame binding, map binding,
  status, sequence 1, zero coverage, and fresh instances/pair, but
  neither checks the frame lease's binding or lease/policy identity.
  The plan's result contract does not explicitly require a lease check,
  and the report discloses the analogous coverage/proof-head binding
  looseness as a deliberate Task 4 caller-context decision. Recorded
  so Task 4 does not mistake codec acceptance for lease validation;
  not a plan violation and not blocking.

### F5 — Minor — `staged_state_digest` is nonempty-only, not hex64 (both languages, by parity)

- Native `ClockProvisioning.mqh` (candidate-request validation) and
  Python `_validate_candidate_request` require only a nonempty
  string. The plan does not specify a hex64 shape for this field, so
  this is parity, not a violation. Task 4 may tighten it if the
  staged state digest is defined as a SHA256.

### Observations (not findings)

- Expiry is positivity-only in both languages, with the Stage-uptime
  + 60000 ms basis documented in comments, not enforced. This matches
  the preflight's parent ruling (the request carries no Stage-issued
  field; exact Stage-lifetime verification is Task 4). The fixture
  expiry 560000 equals challenge issuance 500000 + 60000, which is
  consistent with — but does not prove — a Stage uptime of 500000.
- `src/az03_native/fixtures.py` evidence validation has no
  `clock_provisioning` define check (contrast the per-suite checks at
  `:306-341` for contracts/feed/…/observe/broker_sessions). The
  summary `case_count` (must be exactly 60) is therefore the only
  evidence-validation signal that the suite define was used; the
  Windows lane must confirm the runtime count, not just acceptance.
- Adjacent string literals in the native hex vectors and the
  `ArrayCopy(cut, …)` truncation idiom are used without precedent in
  other test files, but adjacent literals have precedent in
  `AZ03Harness.mq5:126,234`, and both idioms will be settled by the
  Windows compile after F1 is fixed; neither is claimed defective
  here.
- Method limit: this tree carries no `.git` metadata, so a diff
  against base `1fee133` was impossible. "Only the nine files changed"
  and "previous suite counts preserved" were therefore verified by
  inspection (C1b symbols occur only in the nine named files;
  `suites.json` sums as in §3) and by the frozen-byte recomputation
  in §2, not by a diff. A pushing agent must still run its own git
  diff before any push.

## 2. Codec verification against the plan (independent re-checks)

Field order, wrapper names, and digest definitions were checked
against the repair-plan text and the 1b brief, not the implementer's
summary. All match:

- Candidate request, wrapper `az03-clock-candidate-request-v1`,
  payload order binding; request_id, action (`clock_lease_policy` /
  `clock_recovery` only); full `AZClockChallenge`; staged journal
  sequence, staged owner generation, expires uptime; staged state
  digest; historical `AZClockMap`; `AZClockLeasePolicy` with
  `confirmed=false`. `request_digest = SHA256(exact payload)`
  (native `AZProvisioningCandidateRequestDigest`, Python
  `candidate_request_digest`). Shape rules verified in both languages:
  nonempty id, staged owner == challenge owner, nonnegative
  sequence/owner, positive expiry, historical/policy/challenge
  bindings == request binding, fixed policy limits 600/300/3000 and
  7200/10800 offsets via `AZClockLeasePolicyValid`
  (`OperatingClock.mqh:418-427`), policy `historical_digest` == exact
  historical-map digest.
- Candidate result, wrapper `az03-clock-candidate-result-v1`,
  payload binding; request_id, request_digest; `AZServiceSnapshot`
  via existing `AZServiceCodeV2`. Shape rules verified:
  `clock_status="candidate"`, evidence-local sequence 1, zero rows /
  row proof records / chain digests, frame map binding == result
  binding, fresh instances/challenge, pair uptime positive, produced
  >= pair. Native case proves normal `AZServiceClock`
  (`ServiceInputs.mqh:118-122`, requires `clock_status=="ready"`)
  rejects the candidate frame, and Python proves a candidate-result
  file is not decodable as service-v2.
- Policy authority, wrapper `az03-clock-policy-authority-v1`,
  payload binding; authorization sequence, authorization owner
  generation; authorization record digest, policy digest. Shape:
  sequence positive, owner generation nonnegative, both digests
  lowercase hex64. `policy_digest` is SHA256 of the exact confirmed
  policy payload (see frozen pin below).
- Transition descriptor, raw content-addressed bytes, NO wrapper:
  payload binding; request_digest; old authorization sequence; old
  authorization record digest; `AZClockRecoveryProposal`; 
...[truncated 4155 chars]