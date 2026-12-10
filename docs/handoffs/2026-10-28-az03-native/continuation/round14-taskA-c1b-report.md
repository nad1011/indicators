# ROUND14 Task A / C1b — candidate/export/transition sidecar codecs report

Date: 2026-10-30. Worker: Task A / C1b implementer (single worker, no subagents).
Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`,
base commit `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`.
Local tree: `~/workspace/az03/1fee133/`. Status: **CODECS ONLY, NOT RUN
natively, NOT release certification, NOT authority.** Live stays disabled.

## 1. What was done, and what was NOT done

Implemented C1b exactly as scoped: pure candidate request / candidate result /
policy-authority / transition-descriptor codecs, Python mirrors, and codec
tests. Built on the existing C1a raw-v2 record encoding (length-prefixed
`uchar payload[]` Octets, wrappers `az03-clock-proof-batch-v2` /
`az03-clock-proof-head-v2`, fixed 71-char batch basename
`v2-<SHA256(complete wrapped batch)>.bin`, 259-UTF16-unit path preflight)
and on the explicit refusal of the old `Text(payload_hex)` prototype with
`operating_proof_prototype_version`. C1a was not redone.

NOT implemented, by design (see §7 for the pending list):

- No journal authority reader/export behavior, no Panel Stage wiring, no
  Controller Confirm wiring, no readiness grants, no candidate-as-operating
  readiness. No file, journal, HTTP, controller, trading, or account calls
  exist in `ClockProvisioning.mqh`.
- No authority behavior was implemented to satisfy any ceremony test, and
  no ceremony test was weakened, stubbed, or marked with an xfail
  placeholder. All eight Task 4 ceremony tests are recorded pending in §7.
- No change to trading rules, risk (USD1000/order on original 100000),
  TP 2.25R, SL, BE, regional locks, daily 3%, floor 90000, buffer 200,
  historical map, legacy codecs, StateCodec, migration bytes, frozen
  evidence, the 600/300/3000 policy limits, or the full-flat Confirm
  requirement. `clock-policy-v1` payload bytes are exactly
  `AZOperatingEncodePolicy` of a confirmed policy, unchanged; a native
  case pins its digest and length (§4).
- Nothing was pushed, merged, force-pushed, or PR'd. No Live, MT5,
  Telegram, production attach, migration commit, or private-state handling
  occurred. No private values appear in this report or in any new file.

## 2. Files changed / created

Created:

- `mt5/Include/AZ03/ClockProvisioning.mqh` — C1b sidecar types and codecs.
- `mt5/Tests/AZ03/ClockProvisioningCases.mqh` — native codec cases
  (function `AZClockProvisioningCases()`), NOT RUN (see §6).

Modified:

- `mt5/Tests/AZ03/suites.json` — one new registry entry (see §6).
- `mt5/Experts/AZ03Harness.mq5` — execution wiring only: include of the
  new cases file plus an `AZ03_CLOCK_PROVISIONING_SUITE` block, mirroring
  the existing suite blocks. This is not a second registration; the
  registry entry lives only in `suites.json`.
- `scripts/test_az03_mql5.ps1` — one line mapping suite name
  `clock_provisioning` to `AZ03_CLOCK_PROVISIONING_SUITE`, mirroring the
  existing suite mappings, so the Windows runner can actually invoke it.
- `src/az03_native/service_contracts.py` — C1b codec section (challenge /
  recovery-proposal encoders, request / result / authority / descriptor
  encode, decode, wrapped-file, and digest helpers).
- `src/az03_native/control_pack.py` — thin delegating provisioning
  entrypoints only. `ACTIONS` is unchanged; no candidate action was added.
- `tests/test_az03_native_service_contracts.py` — six C1b tests appended.
- `tests/test_az03_native_control_pack.py` — one C1b delegation test
  appended.

No other file in the tree was modified. Pytest/Ruff caches created during
the runs were removed afterwards.

## 3. Codec schemas implemented (byte order)

General byte discipline (both languages, matching existing BinaryIO):
little-endian primitives; `Int` = 4-byte LE, `Long` = 8-byte LE, `Bool` =
`Int` 0/1, `Double` = 8-byte LE, `Text` = `Int` LE byte-length + UTF-8 bytes
(`-1` = NULL, never produced by these codecs), `Octets` = `Int` LE length +
exact raw bytes. Existing nested codecs keep their frozen field order
(`AZStateCodeAZBinding`, `AZStateCodeAZClockMap`,
`AZOperatingCodeAZClockLeasePolicy`, `AZOperatingCodeAZClockChallenge`,
`AZOperatingCodeAZClockRecoveryProposal`,
`AZOperatingCodeAZClockTransitionProof`, `AZServiceCodeV2`).
Committed wrappers keep the frozen form `Text(format)`,
`Int(payload_size)`, `Text(lowercase payload hex)`,
`Text(SHA256(payload))`, `Text("COMMITTED")`, complete wrapper ≤ 1 MiB.
Digests are lowercase hex64 SHA256. Decoders require complete input
(`io.End()` / reader end) and refuse partial, trailing, unknown-wrapper,
unknown-action, and malformed bytes.

### Candidate request — `clock-candidate-request.bin`

Wrapper `az03-clock-candidate-request-v1`. Payload, exact order:

1. `AZBinding binding`;
2. `string request_id, action` (`action` exactly `clock_lease_policy` or
   `clock_recovery`);
3. `AZClockChallenge challenge` (all existing fields);
4. `long staged_journal_sequence, staged_owner_generation,
   expires_uptime_msc`;
5. `string staged_state_digest`;
6. `AZClockMap historical`; `AZClockLeasePolicy policy` with
   `confirmed=false`.

`request_digest = SHA256(exact payload)`. Shape rules enforced by the
codec: nonempty request id; staged owner equals challenge owner;
staged sequence/owner nonnegative; expiry positive; historical-map
envelope binding, policy binding, and challenge binding all equal the
request binding; policy passes the fixed-limits check (600/300/3000,
offset 7200/10800, hex64 build/reference/historical digests) and its
`historical_digest` equals the exact historical-map digest.
Expiry basis: Stage uptime + 60000 ms, NEVER challenge issuance + 60000.
The request carries no Stage-issued field and the codec holds no Stage
uptime, so exact Stage-lifetime verification is NOT done here; it stays
Task 4 (see §8). `request_id` freshness per native Stage and fixation for
that Stage are likewise Task 4 caller rules, not codec rules.

### Candidate result — `clock-candidate-result.bin`

Wrapper `az03-clock-candidate-result-v1`. Payload, exact order:
`AZBinding binding; string request_id, request_digest; AZServiceSnapshot
frame` encoded with existing `AZServiceCodeV2`. Shape rules: frame
binding equals result binding; `clock_status="candidate"`; frame
sequence is evidence-local 1 (it never advances the accepted service
floor); coverage has zero rows, zero row proof references, and zero chain
digests; frame instances/challenge nonempty, pair uptime positive,
produced uptime ≥ pair uptime; frame map envelope binding equals the
result binding. A candidate result file is not `service.bin`: a native
case proves `AZOperatingUnwrapCommitted(..., "az03-service-v2")` refuses
it, and a native case proves normal `AZServiceClock` rejects the
candidate frame (status is not `ready`). Lease acquisition sequence is
not reset by the evidence-local frame number; the codec does not
constrain it.

### Policy authority — `clock-policy-authority.bin`

Wrapper `az03-clock-policy-authority-v1`. Payload, exact order:
`AZBinding binding; long authorization_sequence,
authorization_owner_generation; string authorization_record_digest,
policy_digest`. Shape rules: binding valid, authorization sequence
positive, owner generation nonnegative, both digests lowercase hex64.
`policy_digest` is SHA256 of the exact confirmed policy payload. The
authority file is a lookup descriptor shape only: decoding it does NOT
prove the referenced journal transaction exists, is latest, or authorizes
those policy bytes — that caller-context check is Task 4 (see §8).

### Transition descriptor — raw content-addressed bytes, NO wrapper

Payload, exact order: `AZBinding binding; Text(request_digest);
Long(old_authorization_sequence); Text(old_authorization_record_digest);
AZClockRecoveryProposal proposal; AZClockTransitionProof transition`.
Its SHA256 is the record's `lineage_id` suffix:
`transition-<descriptor_sha256>`. Shape rules: binding valid, both
digests lowercase hex64, old authorization sequence positive, proposal
history/policy/lease/head bindings all equal the descriptor binding,
proposal policy unconfirmed with fixed limits and exact historical-map
digest, and the transition's `new_policy_digest`,
`new_historical_digest`, and `candidate_lease_digest` exactly equal the
proposal policy digest, historical-map digest, and candidate-lease
digest respectively. No new transition payload field was added. A valid
descriptor with no matching committed controller transaction remains
evidence-only by construction here; activating it is Task 4 work, not
something this codec does.

### Reused, not changed

Raw-v2 proof record/batch/head codecs, `clock-policy-v1` confirmed
policy payload bytes, service-v2 snapshot codec, and all legacy codecs
are reused unchanged. The native cases re-pin the C1a raw-v2 record
vector (digest `9a735fca1da47b23ddc8a8a08528b0acc26e14ae87e335cb16f58ce22c0ed68d`,
exact bytes as in `RawProofCodecCases.mqh`) and the prototype head-v1
refusal (`operating_proof_prototype_version`).

## 4. Cross-language fixture vectors (independent bytes)

Shared fixture values (both languages): binding
fixture/`1`/`NAS100`/`9713`; map id `clock-1`, rows
1699996400–1700000000 and 1700000000–1700003600 at offset 10800,
envelope utc present `2026-01-01T00:00:00+00:00` (see §8 for why present);
policy `pol-1`/`cfg-1`/`1`, build `a`×64, reference `b`×64, generation 1,
600/300/3000; challenge owner 7, consumer `ea-1`, nonce `nonce-1`,
issued 500000; request `req-1` / `clock_lease_policy`, staged sequence 42,
staged owner 7, expiry 560000, staged digest `c`×64.

Python-mirror payloads (verified byte-identical to the hex embedded in
the native cases by a balanced-paren re-extraction check):

| Payload | Bytes | SHA256 |
| --- | --- | --- |
| Candidate request | 787 | `fbd67e738aa81da9674c08e3d891b609e2402e3493a100a5532dfa8087c5ff93` |
| Candidate result | 1321 | (payload hex embedded; result digest not separately asserted) |
| Policy authority | 186 | (payload hex embedded) |
| Transition descriptor | 2216 | `d9d0fdf9bc16ccbc6b36df2d074c28a18f04e3e97a6f9f721af6558157dc62cc` |
| Confirmed policy payload | 289 | `7c899ffe0f208a30bbd3e4de92e56796b640258a1c2d8c8885a1cb5b2c03a323` |

Supporting digests: historical map
`effc5d99678fe7f086593cb1324a3b9c2bc7b0849c8622390d0c62fd9c29a07c`;
unconfirmed policy
`075d2d7aedaa46a577a892355a3a0f345a26517f3607acbf71a15e29044c993f`;
candidate lease
`214b17ed4448f29c728a4bc124a2b87082a5f6801c8b4fd517612e335060d7c0`.
Native cases assert native encode length and digest against these
values and decode the Python hex for all four payloads, so the positive
vectors are independent bytes, not self-encoding oracles.

## 5. Python test evidence (this machine only)

Focused files only, from the tree root with `PYTHONPATH=src`
(`python3 -m pytest -q tests/test_az03_native_service_contracts.py
tests/test_az03_native_control_pack.py`). A full-pytest pass was NOT
attempted: the Task 1 baseline established it is environmentally blocked
on this partial tree (missing out-of-scope test files/tools), and that
remains true; see §9.

- RED run (tests written first, implementation absent), `-k c1b`:
  **6 failed, 1 passed, 84 deselected.** The 6 failures were missing
  behavior (`ImportError` / missing codec functions). The 1 pass was the
  confirmed-policy-bytes regression pin, which uses only the pre-existing
  lease-policy encoder and is not new behavior.
- GREEN run (after implementation), `-k c1b`:
  **7 passed, 84 deselected.**
- Full focused-file run (both touched files, no `-k` filter):
  **87 passed, 4 failed.** The 4 failures are pre-existing and
  environmental, unrelated to C1b: missing
  `contracts/az03-native-v1.schema.json` (outside the fetch scope) and
  missing `powershell` (Windows-only provisioner tests). Their failure
  text names those missing external resources; no C1b code path is
  involved. They are NOT claimed as passes.

### Scoped Ruff (default rules; no project Ruff config exists in this tree)

Command: `python3 -m ruff check src/az03_native/service_contracts.py
src/az03_native/control_pack.py tests/test_az03_native_service_contracts.py
tests/test_az03_native_control_pack.py`.

- Before cleanup: 12 errors. Two were mine (unused local `challenge` in
  the manual-bytes test; unsorted import block in the transition test)
  and both were fixed, not suppressed.
- After cleanup: **10 errors, all pre-existing outside C1b code**
  (TRY004 at `service_contracts.py:372`, SIM102 at `1149`, RUF007 at
  `2320`, SIM102 at `2818`/`2820`, PLW1510 at control-pack test `223`
  and service-contracts tests `189`/`226`, RUF059 at `532`/`1263`).
  No `--fix` was applied and no tree-wide lint was chased; the Task 1
  baseline's 461 default-rule tree-wide count is a different measurement
  and is not compared with this scoped result. This is NOT a claim of a
  Windows scoped-Ruff pass under the project's own config.

## 6. Native suite registration and execution status

- `suites.json`: new entry `clock_provisioning` with `case_count` **60**,
  `expected_failures` 0. The 60 is the static count of `AZAssert(`
  occurrences in `ClockProvisioningCases.mqh` (loop-free cases, so the
  static count should equal the runtime count; Windows must confirm).
- Total: **3413 → 3473 cases**. Every previous suite count is preserved
  (contracts 135, controller 329, state 103, services 348, and all
  others unchanged).
- Native execution: **WINDOWS-PENDING for all 60 cases.** This Linux
  machine has no MT5/MetaEditor/PowerShell/Wine. The MQL files were
  verified only by careful re-reading: brace/paren balance checked
  programmatically (ClockProvisioning 29/29 braces, 243/243 parens;
  ClockProvisioningCases 12/12 braces, 279/279 parens), field order
  checked against the repair plan and the 1b brief, and every identifier
  checked against the existing headers (`AZStateCodeAZBinding`,
  `AZOperatingCodeAZClock*`, `AZServiceCodeV2`, `AZClockLeasePolicyValid`,
  `AZClockMapDigest`, `AZOperatingPolicyDigest`,
  `AZOperatingLeaseDigest`, `AZServiceClock`, `AZLocalConfiguration`,
  `AZOperatingWrap/UnwrapCommitted`, `AZBinaryDigest`, `AZFail`,
  `AZBindingValid`/`AZBindingSame` via `ServiceInputs.mqh` →
  `Journal.mqh` → `Ownership.mqh`). No native compile or run is claimed.
- Windows-lane note: `src/az03_native/fixtures.py` evidence validation
  has no `clock_provisioning`-specific define check, and
  `certificate.py` `MINIMUM_CASES` has no entry for it (default minimum
  1 applies), so registry validation should accept the new suite — but
  the Windows lane must confirm the runtime count is exactly 60 with 0
  failures and that evidence validation accepts the new suite's compiled
  inputs before treating the suite as accepted.

## 7. Task 4 ceremony tests EXPLICITLY LEFT PENDING

None of these was implemented, stubbed, or weakened. Each needs the
dependency named beside it; codec shape alone cannot satisfy any of them.

| Ceremony test | Blocked by (dependency) |
| --- | --- |
| `candidate_stage_no_authority` | Task 4 Stage implementation: a staged candidate must demonstrably grant no authority/readiness (needs real Stage + readiness checks, not codec bytes). |
| `policy_confirm_requires_fresh_candidate` | Task 4 Confirm: fresh-candidate validation, full-flat/resolved guards, current-challenge recheck at actual Confirm. |
| `candidate_replaced_challenge_refused` | Task 4 Stage/Confirm: challenge replacement/supersession invalidation against the live request. |
| `candidate_stage_valid_confirm_stale_refused` | Task 4 Confirm: exact Stage-lifetime check (Stage uptime + 60000) and staleness refusal at Confirm time. |
| `candidate_pending_order_refused` | Task 4 Confirm: pending-order guard (full-flat includes no pending order). |
| `policy_export_requires_committed_journal` | Task 4 journal authority reader/export: export only after a successful journal commit; latest-committed-tip verification. |
| `policy_same_ids_wrong_build_reference_refused` | Task 4 latest-policy reader: confirmed configuration/build/reference verification against the committed checkpoint, not the descriptor alone. |
| `policy_export_crash_repair_no_reconfirm` | Task 4 deterministic crash repair: re-export from an already committed checkpoint/authorization record without a new Confirm. |

## 8. Contract-refinement concerns found

One genuine pre-existing divergence was found and is flagged here for
independent review; it was NOT silently fixed, because either fix would
change frozen bytes:

- **Absent-optional encoding divergence.** Python `_enc_optional_text`
  omits the text field entirely when `present` is false, while native
  `AZStateCodeAZOptionalText` always encodes `Text(value)` (so an absent
  optional with empty value still emits 4 zero bytes). An absent-optional
  fixture is therefore NOT cross-language byte-identical today. C1b
  fixtures deliberately use a present envelope utc value so the native
  and Python vectors in §4 are exactly comparable. Resolving the
  divergence (changing either encoder) is a frozen-bytes decision for
  independent contract review, outside C1b scope; it is recorded here
  rather than papered over.

Explicit statement on the remaining items: no other refinement in this
task changes who can authorize policy, admits candidate readiness,
changes a frozen existing encoding, or weakens full-flat/bootstrap
checks. The following are deliberate codec boundaries, not authority
changes, and need no additional approval beyond the existing C1b scope
because they grant nothing:

- Codec expiry check is positivity-only; exact Stage uptime + 60000
  verification stays Task 4 (the request carries no Stage-issued field,
  and challenge issuance may differ from Stage uptime).
- The candidate result codec cannot match a result against a live
  request/challenge (no request body is carried in result bytes); that
  matching is a Task 4 caller-context check.
- A format-valid authority descriptor decodes even if its
  `policy_digest` matches no committed policy; latest-checkpoint
  verification is Task 4.
- Candidate-result coverage/proof-head bindings are not constrained by
  the codec, for mirror parity with the Python empty coverage/head
  fixtures (which carry empty bindings); tightening them is a Task 4
  caller decision.
- No UNAPPROVED schema change was encountered: no part of this task was
  stopped for approval, because nothing implemented here alters
  authorization, readiness, frozen encodings, or guard strength.

## 9. Complete remaining pending list

- **Native compile/run: WINDOWS-PENDING** — all 60 new
  `clock_provisioning` cases, plus every suite in §6, on final bytes.
  No native result in this report is locally executed.
- **Repair Task 2**: real per-request bound acquisition (bound quote
  around EACH HTTP request, raw body retention, monotonic renewal;
  production tick plumbing gap: AZ03Network never calls SetBoundQuote).
- **Repair Task 3**: continuous coverage, immutable global writer,
  bounded replay, present-empty vs absent empty204 proof, bounded paths
  incl. future staging, cursor verification of skipped publications.
- **Repair Task 4**: actual service-file-to-Timer adoption, evidence-only
  Stage + real fresh/full-flat/resolved Confirm, committed-journal policy
  authority/export, deterministic crash repair, the 2 Controller clock
  fixtures with gap-preserving behavior, and all eight ceremony tests
  in §7.
- **Repair Task 5**: truthful store-backed Python evidence certification.
- **Repair Task 6 (Windows lane)**: compile/run current final bytes,
  inspect real local inputs, installer/monitor and operator actions;
  fresh runtime defects require fix/review/retest, not weakened tests.
- **Trust ceremony C1–C8**: requires a real independent reviewer/key
  owner/channel; the production trust pin remains EMPTY; no fixture key
  was created or pinned.
- **Real Observe** on the FINAL build: ≥ 2 complete broker trading days
  + rollover + a real accepted setup. (Also outstanding: dated broker
  operating intervals — the FAQ gives only GMT+2/+3, no dated
  transition.)
- **Operator MT5 steps**: fresh bound config with valid historical
  warmup/successors, migration Import/Commit, authentic
  `committed_native` receipt (never fabricated), monitor install/run
  (real).
- **Release evaluation and Live decision**: separate user decision; Live
  stays off. Telegram stays disabled absent separate permission.
- **Push**: separate go-ahead required; nothing in this task was pushed.
- **Return status**: stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`
  until all implementation and source reviews are genuinely complete.

## 10. Integrity statement

- Only the nine files in §2 were created or modified. No source file
  outside that list was touched; caches were removed after the runs.
- Nothing was pushed, merged, or force-pushed. No PR was created. No
  Live action, MT5 run, Telegram send, production attach, migration
  commit, or private-state handling occurred.
- No authority behavior was implemented in C1b: `ClockProvisioning.mqh`
  contains pure codecs and shape validation only, with no file, journal,
  HTTP, controller, Panel, trading, or account calls.
- Native results are WINDOWS-PENDING ONLY. This machine cannot run MT5,
  and no native execution is claimed from it.
