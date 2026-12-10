# ROUND16 Section A — INDEPENDENT REVIEW

Reviewer: Section A independent reviewer (single worker; review only, no
fixes implemented, no subagents). Base `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`,
branch `feature/az03-native-mql5`, repo `nad1011/indicators`, local tree
`~/workspace/az03/2c8e290/` only. No push, no Live enablement, no production
EA attach, no migration commit, no real Telegram send, no `gpt-6-astra`.
This review read the implementer's report
(`continuation/round16-sectionA-report.md`), `CONTINUE-HERE-ROUND16.md` §A,
the ROUND14 clock-integration repair plan, and the ROUND14 Task C / Task D /
Task A reviews (I-2, F2, I2 background) before verifying anything.

## Verdict: PASS WITH LIMITATIONS

Section A is accepted at code level with the minor, explicitly listed
limitations below. None of them hides an unimplemented authorization path,
a loosened check, a wrong count, or fabricated evidence: every headline
number in the implementer's report was recomputed independently from the
encoders and the case files and matches exactly, the lease restoration is
strict in both languages, and the 768 decision is honestly left OPEN with
no limit changed. No Critical or Important finding was found.

Standing limits (not findings against the implementer — they are the
standing condition of all Linux-side work):

- All 16 new native asserts (12 provisioning, 4 integration) are NOT RUN
  on this machine (no MT5/MetaEditor/PowerShell/Wine/runner/private
  state). They must never be reported as passed.
- Native compilation is UNPROVEN here.
- This review is code review + Python mirror evidence only. It is NOT
  Windows/MT5 proof, NOT native acceptance, and NOT release
  certification. Overall status remains
  `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.
- Scope-proof caveat: this tree carries no `.git` metadata, so the
  reviewer could not diff Section A against base `2c8e290` blob by blob.
  Scope was instead verified by reading every changed region, grepping
  for loosening patterns (`equivalent`, legacy-encoder callers, guard
  constants), and reconciling the full `suites.json` chain
  (3586 → 3604 → 3610 → 3626). No out-of-scope edit was found by those
  checks, but a blob diff at push time (with a separate go-ahead) remains
  the stronger scope proof, as in ROUND13/ROUND14.

## 1. (a) F2 absent optional-text sidecar contract — VERIFIED, genuinely resolved

- Native was already canonical and is unchanged: `StateCodec.mqh:15-20`
  (`AZStateCodeAZOptionalText` always encodes `Bool` + `Text`), and
  `StateCodec.mqh:696+` (`AZStateCodeAZClockMap`) field order matches
  the Python `_enc_clock_map` exactly (envelope, id, longs, offset,
  verified, evidence_id, map_version, rows, ny_rows). The frozen
  reference bytes are untouched: the present-map digest
  `effc5d99…` is pinned in the pre-existing native descriptor fixture
  (`ClockProvisioningCases.mqh:137`) and the new Section A assert
  (`ClockProvisioningCases.mqh:446`) pins the same value.
- Python canonical encoder now literally matches native:
  `service_contracts.py:489-498` (`_enc_optional_text` always emits
  `Bool + Text`). Recomputed independently from the Python encoder
  (not from the report):
  - absent `(False, "")` = 8 zero bytes, SHA-256
    `af5570f5a1810b7af78caf4bc70a660f0df51e42baf91d4de5b2328de0e83dfc` ✓
  - present `(True, "ev-1")` SHA-256
    `fc43c8fccdb5d5104e540534ed846326283f02e93d0dd0abd1d3a58fa1235aef` ✓ (unchanged)
  - present-both map (exact `AZProvMap` fixture values) SHA-256
    `effc5d99678fe7f086593cb1324a3b9c2bc7b0849c8622390d0c62fd9c29a07c` ✓ (unchanged)
  - absent-both map length 243, SHA-256
    `2e8ed8dd2a1508a7f8f5ad6f516291938eb19012f4dc86d813592462b6490fea` ✓
  - legacy absent-both map length 235; canonical − legacy = 8 = exactly
    2 × 4 omitted Text-length bytes ✓
- Bidirectional vectors: Python (`tests/test_az03_native_sectionA.py`,
  all passing on re-run) covers single absent, single present, nested
  map in all four absent/present combinations, legacy migration,
  canonical trailing refusal (`binary_trailing`), canonical truncated
  refusal (`binary_truncated`), and legacy trailing refusal. Native
  (`ClockProvisioningCases.mqh:395-446`, NOT RUN) covers single
  absent/present + decode round-trips, absent trailing, absent
  truncated, nested absent-both digest/length/decode round-trip, and
  present-map digest unchanged — 10 asserts, straight-line, no loops.
  See Minor M3 for the one native coverage gap (mixed combos).
- Old Python format preserved/versioned with a real migrate path:
  `_enc/_dec_optional_text_legacy` and public
  `encode/decode_clock_map_legacy` (`service_contracts.py:511-530`,
  `592-655`) reproduce the pre-ROUND16 format. The legacy encoder is
  reachable only through `encode_clock_map_legacy`; no production path
  uses it — `encode_service_snapshot` uses the canonical
  `_enc_clock_map`, and the only other references are the new tests
  and docstrings. Migration is tested and works:
  legacy-decode → canonical re-encode == canonical bytes ✓.
  Canonical decode of legacy absent-both bytes raises
  `ValueError: binary_text_size` ✓ (recomputed, not just asserted).
  See Minor M4 for the provenance caveat.
- Negative control confirmed: the old Python encoder's bare-Bool
  absent form is exactly what the legacy functions now preserve, so
  the divergence is explained, not merely renamed.

## 2. (b) Lease I-2 exact same-head committed lease equality — VERIFIED, strict

- Native restoration is exactly in the equality path and nowhere else:
  `OperatingClock.mqh:2410-2415` — inside
  `AZClockCoverageEqual(service.coverage, checkpoint.coverage)`, after
  the head check (gated on `checkpoint.proof_head.last_sequence > 0`),
  `service.lease.id != checkpoint.lease.id` →
  `operating_service_lease` with the adoption-first message. The
  lease-id check occurs exactly once in native code (line 2414); the
  historical-only overload in `ServiceInputs.mqh:139` is a separate
  function and untouched. The comment at `OperatingClock.mqh:2405-2409`
  explicitly declines any equivalent-lease approval.
- Controller post-commit checks are untouched and still strict:
  `Controller.mqh:774-776` still requires coverage equality, head
  digest/sequence equality, `m_operating.lease.id != staged.lease.id`,
  quote readiness, and fresh `Now` — verified by reading, line 775
  exact.
- The implementer's "load-bearing" analysis is correct: `Now`
  (`OperatingClock.mqh:536-539`, `567`) checks service/consumer/
  nonce/pair fields, source, 600 s span, and 2000 ms quote agreement,
  never `lease.id` — so without the restored check, a structurally
  valid, runtime-fresh renewed lease against the same committed
  coverage/head would have passed for direct Observe/Driver callers
  and same-sequence repeats. The restoration closes exactly that path.
- Python mirror is faithful: `_coverage_equal`
  (`service_contracts.py:3221-3235`) mirrors `AZClockCoverageEqual`
  (digest, sequence, policy generation, historical digest, rows,
  proof references, chain digests; missing fields mean "not equal",
  fail-closed into the append/refusal path). `service_clock_operating`
  (`service_contracts.py:3235-3295`) checks head (`:3285`) before
  lease (`:3289`) in the equality branch, exactly as native, and
  non-equal coverage still follows the append path (`:3290-3292`).
  This also closes the ROUND14 Task C review I-3 mirror gap for this
  path. The pre-existing broker-driver operating test (empty coverage,
  no checkpoint lease) is unaffected because its coverage is not
  equal under `_coverage_equal` — confirmed by the passing re-run.
- Cases behave as claimed (Python, passing on re-run): valid same-head
  reuse returns derived UTC `1699989200000`; changed lease id only →
  `operating_service_lease`; changed proof-head digest →
  `operating_service_head`; changed proof-head sequence →
  `operating_service_head`; changed coverage digest →
  `operating_coverage*` refusal (not silently appended); actual
  renewal against the OLD checkpoint → `operating_service_lease`;
  renewal with grown head against the OLD checkpoint →
  `operating_service_head` (head-before-lease ordering, both
  languages); the same renewed frame against a checkpoint updated to
  the new lease AND new head → passes with `1699989200000`.
  Native (`ClockIntegrationCases.mqh:481-502`, NOT RUN) adds the
  missing same-coverage/different-lease test the ROUND14 reviews
  demanded: changed lease refused (`operating_service_lease`),
  changed digest refused, changed sequence refused, and
  renewal-after-checkpoint-update passes — 4 straight-line asserts.
  The pre-existing `new_fresh_frame_same_coverage` case above them
  remains the valid same-head reuse case.
- No loosening smuggled in: no equivalent-lease code exists anywhere
  (the only `equivalent` mention in the changed native/Python files
  is the comment declining approval); no defaulting (a missing
  checkpoint lease in Python fails closed to `operating_service_lease`
  at `service_contracts.py:3288-3289`, stricter than native's struct
  default); no path accepts a different lease against the same head
  in the equality branch. The one adjacent path that takes a different
  lease — the non-equal-coverage append branch — is pre-existing
  ROUND14 design, not Section A, and is recorded as Informational I1
  below, not as a Section A defect. Consequently there is NO
  equivalent-lease proposal in this change for the reviewer to
  approve-or-return-OPEN: the strict restoration was implemented
  instead, which is the option the ROUND14 Task D review offered
  alongside approval, and it needs no equivalent-lease decision.

## 3. (c) Capacity / wrapped-head 768 decision — VERIFIED, honestly OPEN

Recomputed independently from the actual encoders (via
`measure_capacity_components` plus direct `_enc_proof_head` /
`encode_proof_head` / `_wrap_committed` calls and hand arithmetic —
all match):

| Component | Claimed | Recomputed |
|---|---|---|
| Raw (unwrapped) head payload | 350 | 350 ✓ |
| Wrapped (stored) head | 817 | 817 ✓ (28+4+704+68+13; direct wrap also 817) |
| Ordinary quote+step batch | 1906 | 1906 ✓ (≤ 4096) |
| 1024-reference coalesce record | 8612 | 8612 ✓ |
| 48 h groups / segments / record bound | 169 / 424 / 355572 | 169 / 424 / 355572 ✓ (169 = ceil(172800/1024); segments = 168+1+255; record bound formula recomputed) |
| 48 h total, plan (768) reading | 974716928 | 974716928 ✓ (= 172800×(4096+768)+134217728) |
| 48 h total, wrapped reading | 983184128 | 983184128 ✓ (= 172800×(4096+817)+134217728) |
| Reserve remaining, wrapped | 90557696 | 90557696 ✓ (= 1073741824 − 983184128) |
| Reserve-use estimate | 12696834 | 12696834 ✓ (< 134217728 reserve) |

- The decision is genuinely returned OPEN: 817 > 768 under the
  stored-head reading, so the plan's 768 figure FAILS there; the new
  Python test asserts `raw_head_wrapped > 768` as a recorded spec
  failure, not a bound pass, and the native measurement case
  (`ClockProvisioningCases.mqh:447-475`, NOT RUN) asserts wrapped
  817 / raw 350 plus a decode round-trip. No limit was changed to
  hide the overrun: 1 GiB, record (1048576), batch (4096), and
  segment (512) limits are asserted, not edited — the pre-existing
  capacity test (`tests/test_az03_native_clock_producer.py:539`)
  still asserts only `raw_head <= 768`, and Section A did not touch
  it to make 817 fit. No retained evidence was deleted or pruned
  (the capacity tests contain no deletion; the 817 figure is a
  fixture measurement, and the report correctly notes a
  production-binding bound must carry margin above 817, not equal
  it). The 768 figure was NOT silently redefined as "unwrapped":
  the plan total 974716928 is retained as the arithmetic consequence
  of 768, alongside the wrapped total. Options (A) raise the
  stored-head bound with production margin and re-derive the total,
  or (B) change the head format, remain OPEN with the design owner.
- Note the report's phrase "817 is a lower bound for production
  bindings" (fixture binding texts are short) is correct and
  important: option (A) must not set the bound to exactly 817.

## 4. (d) Counts — VERIFIED mechanically

Literal `AZAssert(` occurrences recounted by script, stripping `//`
comments (no commented-out asserts, no multi-assert lines, no block
comments in these files; all new Section A asserts are straight-line,
so literal count = runtime count for them):

| Suite | Literal asserts | + harness | Registry | Claimed |
|---|---|---|---|---|
| clock_provisioning | 72 | +1 | 73 | 73 ✓ |
| clock_integration | 56 | +1 | 57 | 57 ✓ |
| clock_producer | 77 | +1 | 78 | 78 ✓ (unchanged) |

`suites.json` sums to 3626 by direct summation ✓ (= 3610 + 12 + 4).
No other suite value changed silently: every other suite matches the
Task 1 baseline as amended by P1P3 (producer 74, integration 53) and
P2P4 (producer 78, controller 334) — smoke 1, smoke-red 1, contracts
135, feed 72, h1 118, ifvg 253, strategy 578, order_block 431, state
103, risk 112, replay 13, execution 234, execution_tester 64,
controller 334, management 403, services 348, migration 33, observe
52, broker_sessions 133. Python test count also verified: the new
file contains exactly 13 test functions (6 F2 + 5 lease + 2 capacity).

## 5. (e) Scope / guards — VERIFIED (spot-checked constants, no loosening found)

Spot-checked present and unchanged in value: 258 path bound
(`clock_producer.py:78` `PATH_CAPACITY_UNITS = 258`); 600/300/3000
clock limits (`OperatingClock.mqh:576-578` policy-limits check,
`537-538` 600 s lease span); 2000 ms agreement
(`OperatingClock.mqh:567`); `release_producer_unavailable`
(`Controller.mqh:450`); Tester-only EffectiveLive
(`Controller.mqh:173-182`: `MQL_TESTER` + `AZ03-Test/` + verified
activation); 1 GiB / record / batch limits (see §3);
USD1000/order economics (capital 100000 in `Risk.mqh`, 1% risk
discipline, TP 2.25R at `Risk.mqh:55`, daily 3% / floor 90000 /
buffer 200 at `Risk.mqh:76`). No guard constant in any file Section
A touched was loosened; Section A's native edit is confined to the
equality block (`OperatingClock.mqh:2405-2415` plus its comment).
Secret/binary scan over the changed files and the implementer's
report: no credential values, private bindings, journal/ledger
contents, account data, keys, or binaries. The only `.tmp` mention
in the report is a path reference to a missing Windows reference
artifact in the observe-failure explanation, not included output.
No `gpt-6-astra` model selection is involved in this review.

## 6. Re-runs by the reviewer (exact counts)

All run from the tree root with `PYTHONPATH=src`; Ruff 0.17.3:

| Run | Reviewer result | Implementer claim |
|---|---|---|
| NEW `tests/test_az03_native_sectionA.py` | 13 passed | 13 passed ✓ |
| Section A + P2P4 8-file set + broker_driver (10 files) | 199 passed, 1 skipped (pre-existing) | 199 passed, 1 skipped ✓ |
| Section A + service_s3 + control_pack | 69 passed | 69 passed ✓ |
| C1b subset (`-k c1b`, service_contracts + control_pack) | 7 passed, 84 deselected | 7 passed, 84 deselected ✓ |
| Full `tests/test_az03_native_service_contracts.py` | 44 passed, 3 failed | 44 passed, 3 failed ✓ |
| `tests/test_az03_native_observe.py` | 35 passed, 17 failed | 35 passed, 17 failed ✓ |
| Scoped Ruff (service_contracts, clock_producer, sectionA test, service_contracts test) | All checks passed | All checks passed ✓ |

Failure classification (all environmental, none an assertion on
Section A code, none a Section A regression):

- service_contracts 3 failures: every failure's error is
  `FileNotFoundError: 'powershell'` — the tests shell out to
  PowerShell (`test_az03_native_service_contracts.py:189,226`),
  which does not exist on this Linux machine. They touch no
  optional-text, lease, or capacity code.
- observe 17 failures: every failure's error is
  `FileNotFoundError: '.tmp/az03-native-reference-final/manifest.json'`
  (partial tree, no Windows reference artifacts). No observe code
  was touched by Section A.
- The 1 skip in the 199-run is pre-existing (not in the new files).

A full-pytest pass is NOT claimed by the implementer and is NOT
claimed here (the full suite remains environmentally blocked on this
partial tree, as recorded in the ROUND14/ROUND16 baselines).

## 7. Findings

Severity scale: Critical / Important = blocks acceptance (wrong
contract, loosened check, wrong count, fabricated evidence). Minor =
does not block acceptance. None of the findings below is Critical or
Important.

### M1 — Minor, non-blocking: Python mirror lacks native's empty-coverage proof-refs refusal in the equality branch

- Evidence: native `OperatingClock.mqh:2417-2419` refuses empty
  coverage carrying proof references AFTER the equality/append
  branches; Python `service_contracts.py:3277-3295` has no equivalent
  check in the equality branch (its empty-coverage refusal at
  `:3292-3293` runs only on the non-equal path). So a
  coverage-equal empty coverage with proof refs passes the Python
  mirror where native refuses.
- Why non-blocking: `service_clock_operating` is used only by tests
  (broker_driver, service_contracts, sectionA tests — verified by
  grep; no production caller in `src/`), and reaching the case
  requires a malformed committed checkpoint (service == checkpoint).
  It is a mirror-divergence edge case, not an authorization-path
  loosening: the authoritative native path is correct.
- Fix (optional, mechanical; no full re-review needed if this is the
  only change): add the empty-coverage proof-refs refusal after the
  equality branch in `service_clock_operating`, mirroring native
  `:2417-2419`, plus one Python test. Owner: whoever next touches the
  Python mirror (Section B worker or design owner if they prefer it
  tracked).

### M2 — Minor, non-blocking: native trailing-byte case proves detection, not codec refusal

- Evidence: `ClockProvisioningCases.mqh:425`
  (`sectionA_absent_optional_trailing_refused`) asserts decode
  succeeds AND `!trailing_rio.End()` — i.e. the trailing byte is
  detectable via the caller's `End()` check, while the codec itself
  does not refuse it. Python `decode_clock_map` does refuse trailing
  bytes via `reader.end()` (`service_contracts.py:633-638`).
- Why non-blocking: the native map-level decode case
  (`:443-445`) does assert `End()`, and the trailing byte is
  therefore detectable at every level where a complete value is
  decoded; the case name only slightly overstates what the single
  codec function does. No production path was found that consumes a
  bare optional without an end check.
- Fix (optional, wording only; no re-review needed): rename the case
  to `sectionA_absent_optional_trailing_detected` or add a comment
  stating refusal is by the caller's `End()` check. Owner: Windows
  lane (confirm on the real run that no consumer ignores `End()`).

### M3 — Minor, non-blocking: native mixed absent/present combos not asserted

- Evidence: native Section A cases cover absent-both and
  present-digest, plus single-option cases, but not the two mixed
  combinations (absent utc + present evidence_id, and vice versa).
  Python covers all four combinations
  (`test_az03_native_sectionA.py:66-73`).
- Why non-blocking: both optionals pass through the identical
  `AZStateCodeAZOptionalText` function, so mixed combos exercise no
  new code path; the Python four-combination vectors plus the native
  absent-both/present pins are adequate cross-language evidence.
- Fix (optional): two additional native asserts on mixed maps.
  Owner: Windows lane, only if it wants the symmetry pinned natively.

### M4 — Minor, non-blocking: legacy vs canonical bytes carry no in-band version tag

- Evidence: legacy and canonical clock-map bytes share the same
  envelope version (`az03-native-v1`); they are distinguished only
  by which decoder the holder chooses (`decode_clock_map` vs
  `decode_clock_map_legacy`), not by any field in the bytes.
- Why non-blocking: migration by provenance is documented, the
  migrate path is tested, and misdirected canonical decode of the
  fixture legacy bytes refuses loudly (`binary_text_size`,
  recomputed). The residual is theoretical, not demonstrated:
  canonical-decode-of-legacy refusal is proven for the fixture, not
  for every conceivable legacy payload (a misaligned length field
  could in principle be small with valid UTF-8 bytes, though
  subsequent fields would then almost surely fail on size/trailing/
  truncation). The safe rule — migrate by provenance, never by trial
  decode — is already stated in the code comments and the report.
- Owner: holder of retained sidecars / Windows lane (OPEN item 5
  below). No code change is required for Section A acceptance.

### M5 — Minor, non-blocking (Windows-pending): native renewal Accept timing is boundary-equal

- Evidence: `ClockIntegrationCases.mqh:490` sets the renewed
  snapshot's `produced_uptime_msc=15600` while the test uptime was
  set to 15600 at `:477`; `crt.Accept` at `:501` therefore runs at
  an exact-equality boundary. The implementer's report already flags
  this for re-confirmation on the real runner.
- Why non-blocking: it is a Windows-run question, not a Linux
  code defect — the case cannot be evaluated here either way, and
  the Python renewal case (grown head + checkpoint update) already
  passes. Related coverage note: the native renewal case updates
  only the checkpoint lease (the frame's head did not grow), while
  the Python renewal case covers the grown-head adoption; together
  they cover both shapes, but a native grown-head renewal assert
  does not exist.
- Owner: Windows lane (OPEN item 2 below).

### I1 — Informational, non-blocking, pre-existing (NOT a Section A defect): append branch takes a new lease with grown coverage

- Evidence: `OperatingClock.mqh:2417` (`AZClockCoverageAppend`
  branch) does not check lease-id or head-vs-coverage consistency;
  a digest-valid grown-coverage frame with a new lease can pass
  `AZServiceClock` without a checkpoint update. This branch is
  ROUND14 code, untouched by Section A (Section A only added the
  check inside the equality branch).
- Why recorded: the task asked whether any path accepts a different
  lease against the same head. Strictly: same head + same coverage
  is now refused (fixed); same head + digest-valid grown coverage
  via the append branch is theoretically passable, but that frame
  carries genuinely new coverage records (digest chain, immutable
  prefix, sequence advance, row validity all enforced by
  `AZClockCoverageAppend`, `:621-680`), not a mere lease swap, and
  the growth path is where a new lease is expected. The reviewer
  does not judge this a deviation from the plan's equality wording
  (which governs same-coverage frames), but the design owner may
  wish to note it. No Section A action required.

## 8. OPEN items (with owners) — carried, not closed by this review

1. **Wrapped-head 768 decision — owner: design owner / Windows lane.**
   Options (A) raise the stored-head bound with production-binding
   margin (not merely to 817) and re-derive the 48 h total, or (B)
   change the head format. Either needs the owner's explicit written
   decision. This review approves neither option; it verifies only
   that the failure is honestly recorded and no bound was changed.
2. **All 16 new native asserts — owner: Windows lane.** Require MT5
   compile + run; until then WINDOWS-PENDING, not passes. Includes
   re-confirming the M5 boundary-equal Accept timing and confirming
   no consumer ignores `End()` after a bare-optional decode (M2, M5).
3. **Services fixture migration — owner: services owner.** Carried
   OPEN from P1P3; untouched here. The 258 bound was never loosened.
4. **6 controller phase failures + ~299 s latency gap — owner:
   Windows lane (diagnostics owed).** Carried OPEN from P2P4;
   untouched here; no Windows diagnostics were fabricated.
5. **Retained legacy Python sidecars — owner: holder of retained
   sidecars / Windows lane.** Old absent-optional bytes must be
   migrated (legacy decode → canonical re-encode, by provenance,
   never by trial decode — see M4) before native consumption. New
   bytes are canonical; no new legacy bytes may be produced.
6. **Registry I-4 convention — owner: Windows lane.** `suites.json`
   continues the literal+1-harness convention (as in P1P3/P2P4);
   before claiming any clock suite passes, the Windows lane must
   correct the registry to the OBSERVED runtime `case_count`, per
   the ROUND14 I-4 note. This is fail-closed (validator rejection),
   not a Section A error.
7. **Everything else from ROUND14/ROUND16 remains as previously
   recorded** (native Task 4 ceremony/export, real Observe ≥ 2 days
   + rollover + accepted setup on the FINAL build, trust ceremony
   C1–C8, final freeze/review/certificate, user Live decision,
   Telegram only with separate permission, push only with separate
   go-ahead). Section A closes F2, I-2 (strict restoration), and the
   I2 recomputation; it does not close those gates, and the return
   status remains `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

## 9. What a fix worker would need (if the minors are ever fixed)

- M1: one check + one test in `service_contracts.py` (mechanical).
- M2: a case rename or comment in `ClockProvisioningCases.mqh`
  (wording only).
- M3: two optional native asserts (mechanical, Windows-run to confirm).
- M4, M5, I1: no code change for Section A acceptance; owner
  decisions / Windows-run confirmations only.
- No full re-review is needed if a future fix is purely
  mechanical/registry/wording as above. Any change to the equality
  logic, the canonical encoder, or any guard/limit would need a
  fresh review of that change.
