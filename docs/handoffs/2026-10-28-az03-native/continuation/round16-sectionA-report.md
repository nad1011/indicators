# ROUND16 Section A — IMPLEMENTER report

Base `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`, local tree
`~/workspace/az03/2c8e290/` only. No push, no Live enablement, no
production EA attach, no migration commit (Observe-only), no real
Telegram send (stays disabled), no guard/limit loosened, no
`gpt-6-astra`. All native cases added here are **NOT RUN** on this
Linux machine (no MT5/MetaEditor/PowerShell/Wine/runner/private
state); native compilation is **unproven** here and the cases are
**WINDOWS-PENDING**. Code review and Python mirror tests are **not**
Windows/MT5 proof and **not** release certification. Overall status
remains `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Section A is
**not** release-ready. Previous reports and old evidence are
preserved; nothing was overwritten or silently recategorised.

## 1. Files changed (before → after)

| File | Change |
|---|---|
| `src/az03_native/service_contracts.py` | (a) `_enc_optional_text` now always emits `Bool + Text` (canonical, native-identical); `_dec_optional_text` always consumes `Text`; legacy encoder/decoder + legacy envelope/map codecs + public `encode/decode_clock_map` and `encode/decode_clock_map_legacy` added. (b) `_coverage_equal` added; `service_clock_operating` now mirrors the native equality path (head + lease-id checks, see §3). No other behavior changed. |
| `src/az03_native/clock_producer.py` | Docstring notes only (F2 note updated to resolved; `history_digest` note updated). No code behavior changed. |
| `tests/test_az03_native_service_contracts.py` | Comment only at `_c1b_map` (F2 note updated to resolved). No test logic changed. |
| `tests/test_az03_native_sectionA.py` | NEW. 13 Python tests for (a), (b), (c). |
| `mt5/Include/AZ03/OperatingClock.mqh` | (b) `AZServiceClock` equality path: lease-id equality restored (new `operating_service_lease` refusal) + comment rewritten. No other code changed. |
| `mt5/Tests/AZ03/ClockProvisioningCases.mqh` | +12 `AZAssert` calls (10 for (a), 2 for (c)). Literal count 60 → 72. |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | +4 `AZAssert` calls (all for (b)). Literal count 52 → 56. |
| `mt5/Tests/AZ03/suites.json` | `clock_provisioning` 61 → 73; `clock_integration` 53 → 57; **suite total 3610 → 3626**. `clock_producer` unchanged at 78. Counting convention reaffirmed: registry = literal asserts + 1 runtime harness assert per suite (provisioning 72+1=73, integration 56+1=57, producer 77+1=78 — all mechanically recounted from non-comment `AZAssert(` occurrences). |

Explicitly UNCHANGED: native generated `StateCodec.mqh` (frozen),
`Controller.mqh` (its post-commit check already includes lease-id
equality — verified at the `m_operating.lease.id != staged.lease.id`
check, ~line 775 — so it needed no edit), all guard/limit constants
(258 path bound, 600/300/3000 clock limits, 2000 ms agreement,
`release_producer_unavailable` refusal, Tester-only EffectiveLive,
1 GiB / record / batch limits, USD1000/order, TP 2.25R, structural
SL, liquidity BE, regional locks, daily 3%, floor 90000, buffer 200).

## 2. Task (a) — Absent optional-text native/Python sidecar compatibility (ROUND14 F2): RESOLVED as a real contract

### Reproduction (before this change)
- Python `_enc_optional_text((False, ""))` produced 4 bytes (bare
  `Bool(false)`); native `AZStateCodeAZOptionalText` always produced
  8 bytes (`Bool(false) + Text("")`). A native-encoded absent
  optional misaligned a Python decode, and a Python-encoded absent
  optional misaligned/failed a native decode — not merely
  byte-different. This was reproduced on Linux after the fix as a
  negative control: canonical-decoding legacy bytes raises
  `ValueError: binary_text_size` (see Python test
  `test_sectionA_legacy_bytes_migrate_by_legacy_decode_then_canonical_encode`).

### Resolution (contract, not a note)
- **Canonical encoding (new, both languages):** `Bool(present) +
  Text(value)` always. Absent canonical bytes are exactly 8 zero
  bytes (SHA-256
  `af5570f5a1810b7af78caf4bc70a660f0df51e42baf91d4de5b2328de0e83dfc`);
  present bytes are unchanged (e.g. `(True, "ev-1")` SHA-256
  `fc43c8fccdb5d5104e540534ed846326283f02e93d0dd0abd1d3a58fa1235aef`).
  The Python encoder is now literally the native encoder; the native
  encoder and all frozen reference bytes are untouched.
- **Decoder (canonical):** always reads the `Text`, returning
  `(present, value)` verbatim (native struct semantics; canonical
  producers write `""` for absent, so canonical absent decodes to
  `(False, "")` and round-trips byte-identically).
- **Old Python format preserved/versioned:** `_enc_optional_text_legacy`
  / `_dec_optional_text_legacy` and
  `encode/decode_clock_map_legacy` reproduce the pre-ROUND16 Python
  format (Text omitted when absent) for reading retained old
  sidecars only. No production encoder path uses it. Migration is
  explicit and tested: legacy-decode, then canonical re-encode yields
  exactly the canonical bytes. Legacy bytes must never be sent to
  native as-is when any optional is absent.
- **Present-path continuity:** the present-both map digest is
  unchanged at
  `effc5d99678fe7f086593cb1324a3b9c2bc7b0849c8622390d0c62fd9c29a07c`
  — the same value already pinned in the native descriptor fixture
  — proving the present path (and the frozen C1b vectors) moved by
  zero bytes. C1b subset re-run: 7 passed, 84 deselected (see §5).

### Vectors (bidirectional, absent/present/nested/trailing)
- Python (`tests/test_az03_native_sectionA.py`, all passing): single
  absent (8 zero bytes), single present (unchanged), nested map with
  envelope `utc` + map `evidence_id` in all four absent/present
  combinations round-tripping through `encode/decode_clock_map`,
  absent-both canonical length 243 vs legacy 235 (difference exactly
  2 × 4 omitted Text-length bytes), legacy migration, canonical
  trailing-byte refusal (`binary_trailing`), canonical truncated-byte
  refusal (`binary_truncated`), legacy trailing refusal.
- Native (`ClockProvisioningCases.mqh`, sectionA_* cases, NOT RUN):
  absent 8-zero-byte digest, absent decode round-trip, present bytes
  unchanged + decode round-trip, absent trailing refused
  (`!io.End()`), absent truncated refused (decode fails), nested
  absent-both map digest
  `2e8ed8dd2a1508a7f8f5ad6f516291938eb19012f4dc86d813592462b6490fea`
  (computed by the Python canonical encoder from the exact native
  `AZProvMap` fixture values with both optionals absent), nested
  absent-both native length 243 + decode round-trip with both
  optionals absent and 2 rows, present-map digest unchanged
  (`effc5d99…` above). The native digest/length values are
  cross-language asserts for the Windows run, not Linux results.

### Consequence carried forward (not hidden)
Retained old-Python absent-optional sidecars are still not
native-decodable; they must be migrated (legacy decode →
canonical re-encode) before native consumption. That migration duty
is recorded as OPEN in §6, owned by whoever holds retained sidecars
/ the Windows lane. No new legacy bytes may be produced.

## 3. Task (b) — Exact same-head committed lease equality restored (ROUND14 I-2): RESTORED (strict)

### What was wrong
ROUND14 removed lease-id equality from the runtime-taking
`AZServiceClock` equality path (`OperatingClock.mqh`), leaving only
coverage equality, head equality (when set), structural lease
binding, and runtime `Now` freshness. Timer's own post-commit check
(`Controller.mqh` ~775) already kept lease-id equality, so
adopted-C exactness was intact — but later `AZServiceClock` calls
(Observe, BrokerSessionsDriver direct callers, same-sequence repeats)
could accept a structurally valid, runtime-fresh renewed lease
against the same committed coverage/head without Timer adoption.
`Now` does not check the lease id (verified by reading
`CAZClockRuntime::Now`: it checks service/consumer/nonce/pair
fields, source, span, and quote agreement, never `lease.id`), so
the removal was load-bearing for those callers.

### Restoration (native + Python mirror)
- Native `AZServiceClock`: inside the coverage-equal branch, after
  the existing head check, added:
  `service.lease.id != checkpoint.lease.id` →
  `AZFail(error, "operating_service_lease", "adopted frame lease must
  equal the committed active checkpoint lease; a renewal must go
  through Timer adoption first")`. Controller post-commit checks
  were already strict and are untouched.
- Python `service_clock_operating` (this also closes the ROUND14
  Task C review I-3 mirror gap for this path): new `_coverage_equal`
  mirrors native `AZClockCoverageEqual` (digest, sequence, policy
  generation, historical digest, rows field-for-field, proof
  references, chain digests; missing fields mean "not equal", fail
  closed into the append/refusal path). When coverage equals the
  checkpoint coverage, the mirror now checks head equality (only
  when the checkpoint head `last_sequence > 0`, exactly as native)
  with `operating_service_head`, then lease-id equality with
  `operating_service_lease`. Non-equal coverage still follows the
  existing append path. The pre-existing broker-driver operating test
  (empty coverage, no checkpoint lease) is unaffected because its
  coverage is not equal under `_coverage_equal`.
- **No equivalent-lease loosening was self-approved.** No
  equivalent-lease proposal is submitted with this change: the
  renewal case is answered by the adoption-first order (below), not
  by loosening. If the design owner ever wants an equivalent-lease
  contract, it remains a separate proposal for the independent
  reviewer to approve-or-return-OPEN.

### Tests (changed ID, changed proof fields, valid reuse, actual renewal)
- Python (passing): valid same-head reuse returns derived UTC
  `1699989200000`; changed lease id only → `operating_service_lease`;
  changed proof-head digest → `operating_service_head`; changed
  proof-head sequence → `operating_service_head`; changed coverage
  digest → `operating_coverage*` refusal (not silently appended);
  actual renewal: new lease id against the OLD checkpoint →
  `operating_service_lease`; new lease id + grown head against the
  OLD checkpoint → `operating_service_head` (head is checked before
  lease in both languages); the same renewed frame against a
  checkpoint updated to the new lease AND new head (i.e. after Timer
  adoption) → passes with derived UTC `1699989200000`.
- Native (`ClockIntegrationCases.mqh`, NOT RUN, after the existing
  `new_fresh_frame_same_coverage` valid-reuse case): same-head
  changed lease id refused (`operating_service_lease`); same-head
  changed proof-head digest refused (`operating_service_head`);
  same-head changed proof-head sequence refused
  (`operating_service_head`); renewal-after-checkpoint-update passes
  (frame accepted by the runtime, then `AZServiceClock` against the
  checkpoint updated to the renewed lease passes). Note the native
  renewal case proves adoption-first semantics (checkpoint update →
  pass); it does not validate lease-id *format* — structural checks
  never validated id format, before or after this change.
- Behavior consequence, stated plainly: direct Observe/Driver
  callers and same-sequence repeats that previously passed
  `AZServiceClock` with a renewed lease against an un-updated
  checkpoint will now refuse until Timer adoption updates the
  checkpoint. That is the intended strict behavior, and it is
  fail-closed (a readiness refusal, not an unsafe acceptance).

## 4. Task (c) — Wrapped-head 768 capacity decision + 48 h retained-byte estimate: RECOMPUTED, decision returned OPEN (not silently redefined)

### Recomputation from actual encodings (all values reproduced on Linux)
Measured with `measure_capacity_components()` (fixture binding
`round14-fixture/1/NAS100/1`, batch name `v2-<64 zeros>.bin`,
retained counts 1048576 / 1073741824):

| Component | Value | How derived |
|---|---|---|
| Raw (unwrapped) head payload | 350 bytes | `len(_enc_proof_head(full))`: binding texts 39 + longs 16 + last_digest text 68 + batch-name text 75 + batch-SHA text 68 + retained longs 16 + manifest text 68 = 350 |
| Wrapped (stored) head | 817 bytes | Wrapper: fmt text (4+24)=28 + int 4 + hex text (4+2×350)=704 + digest text (4+64)=68 + marker text (4+9)=13 → 28+4+704+68+13 = 817; confirmed by `len(encode_proof_head(head)[0])` and by direct `_wrap_committed` |
| Ordinary quote+step batch | 1906 bytes | ≤ 4096 ✓ |
| 1024-reference coalesce record | 8612 bytes | — |
| 48 h groups / segments / record bound | 169 / 424 / 355572 | 169 = ceil(172800/1024); segments = (169−1)+1+255 = 424 ≤ 424 ≤ 512; record bound 355572 < 1048576 ✓ |
| 48 h total, plan (768) reading | 974716928 | 172800×(4096+768)+134217728 |
| **48 h total, wrapped reading** | **983184128** | **172800×(4096+817)+134217728** |
| Reserve remaining, wrapped reading | 90557696 | 1073741824 − 983184128 |
| Reserve-use estimate | 12696834 | < reserve 134217728 ✓ |

The reported values (350 unwrapped / 817 wrapped / 983184128 total)
are **verified exactly**; the plan total 974716928 is the arithmetic
consequence of the 768 figure, not of the stored bytes.

### Corrected decision (recorded, not self-approved)
- **The plan's 768 figure FAILS under the stored-head reading:
  817 > 768.** The existing Python capacity test asserted only
  `raw_head ≤ 768` plus `total_wrapped < 1 GiB`, so it never
  enforced the stored-head bound — that gap is now explicit in the
  new Section A capacity tests, which assert the measured 817 and
  that 817 > 768 as a recorded spec failure, not as a bound pass.
- **768 is NOT silently redefined as "unwrapped".** That redefinition
  would have hidden the failure; it is rejected here. Two options
  are returned OPEN to the design owner (see §6):
  (A) raise the stored-head bound — to a value derived with
  production-binding margin, not merely to the fixture's 817 (817 is
  fixture-specific: head size varies with binding text lengths, so a
  bound of exactly 817 would be fixture-tight); the 48 h total must
  then be re-derived from that bound (at 817 it is 983184128, still
  under 1 GiB by 90557696, so feasibility stands without touching
  the 1 GiB / record / batch limits);
  (B) change the head/wrapper format to fit 768 (a frozen-bytes
  change requiring owner approval and revalidation).
- **No limit was changed to hide an overrun.** 1 GiB, record, and
  batch limits are untouched; no retained evidence was deleted or
  pruned; the capacity tests assert limits (batch ≤ 4096, record
  bound < 1048576, segments ≤ 424, total_wrapped < 1 GiB) without
  deleting anything.
- Native measurement case (`ClockProvisioningCases.mqh`, NOT RUN):
  `AZOperatingEncodeProofHead` on the exact measure-fixture head
  asserts wrapped size 817 and raw payload size 350 plus a decode
  round-trip with retained counts intact. This gives the Windows run
  a native-side pin of the same numbers.

## 5. Verification (exact counts)

Commands run from the tree root (`PYTHONPATH=src python3 -m pytest -q …`;
Ruff: `python3 -m ruff check <changed Python files>`):

| Run | Result |
|---|---|
| NEW `tests/test_az03_native_sectionA.py` (13 tests) | **13 passed, 0 failed** |
| Section A + P2P4 8-file set + broker_driver (adoption, producer, producer_extra, coalesce_digest_p2, controller_recovery_p2p4, operating_certification, path_bound_p1p3, controller, broker_driver) | **199 passed, 1 skipped (pre-existing), 0 failed** — includes the P2P4 125 passed / 1 skipped exactly |
| Section A + service_s3 + control_pack | **69 passed, 0 failed** |
| C1b subset (`-k c1b` on service_contracts + control_pack) | **7 passed, 84 deselected** — frozen present vectors unchanged |
| Full `tests/test_az03_native_service_contracts.py` | 44 passed, **3 failed — all pre-existing/environmental**: `test_provisioner_writes_native_plaintext_with_owner_only_acl` and `test_provisioner_rejects_invalid_input_without_changing_existing_state` [×2] fail with `FileNotFoundError: 'powershell'` (no PowerShell on this Linux machine). They shell out to PowerShell and touch no optional-text, lease, or capacity code; unrelated to this change. |
| `tests/test_az03_native_observe.py` | 35 passed, **17 failed — all pre-existing/environmental**: every failure is `FileNotFoundError: '.tmp/az03-native-reference-final/manifest.json'` (partial tree, no Windows reference artifacts). No observe code was touched; no failure is an assertion on Section A code. |
| Scoped Ruff on `service_contracts.py`, `clock_producer.py`, `test_az03_native_sectionA.py`, `test_az03_native_service_contracts.py` | **All checks passed!** (2 errors found on first run were mine and were fixed before finalizing: one E501 long line in the new legacy map encoder, one I001 import sort in the new test file; final run is clean.) |
| Secret scan over all changed files (patterns for password/key/token/secret/private-key material) | **No credential values, private bindings, journal/ledger contents, account data, keys, binaries, or local .tmp output found.** The only matches are pre-existing code identifiers (`import secrets`, a Telegram-token redaction helper, and a field-name set containing the word `token`) — not secret values. |

Native asserts added: provisioning +12, integration +4 (see §1).
**Native asserts are NOT RUN** (no MT5/MetaEditor here) and must
never be reported as passed; native compilation is unproven here.
A full-pytest pass was not claimed (the full suite is
environmentally blocked on this partial tree, as recorded in the
ROUND14/ROUND16 baselines); only the focused runs above are claimed.

## 6. OPEN items (with owners) — carried, not closed by this report

1. **Wrapped-head 768 decision — owner: design owner / Windows lane.**
   Options (A) raise the stored-head bound with production-binding
   margin and re-derive the 48 h total, or (B) change the head format.
   Either needs the owner's explicit written decision; this report
   self-approves neither, and no bound was changed.
2. **All new native cases (16 asserts: 12 provisioning, 4
   integration) — owner: Windows lane.** Require MT5 compile + run;
   until then they are WINDOWS-PENDING, not passes. This includes
   re-confirming the native renewal Accept timing in the integration
   block (produced_uptime 15600 at test uptime 15600) on the real
   runner.
3. **Services fixture migration — owner: services owner.** Carried
   OPEN from P1+P3; untouched here. The 258 bound was never loosened.
4. **6 controller phase failures + ~299 s latency gap — owner:
   Windows lane (diagnostics owed).** Carried OPEN from P2+P4;
   untouched here; no Windows diagnostics were fabricated.
5. **Retained legacy Python sidecars — owner: holder of retained
   sidecars / Windows lane.** Old absent-optional bytes must be
   migrated (legacy decode → canonical re-encode) before native
   consumption. New bytes are canonical; no new legacy bytes may be
   produced.
6. **Everything else from ROUND14/ROUND16 remains as previously
   recorded** (native Task 4 ceremony/export, real Observe ≥ 2 days
   + rollover + accepted setup on the FINAL build, trust ceremony
   C1–C8, final freeze/review/certificate, user Live decision,
   Telegram only with separate permission, push only with separate
   go-ahead). Section A closes F2, I-2 (strict restoration), and the
   I2 recomputation; it does not close those gates, and the return
   status remains `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.

## 7. What the independent reviewer should check first

- That the canonical Python encoder is exactly the native encoder
  (Bool + Text always) and that no frozen native byte or C1b vector
  moved (present digest `effc5d99…` unchanged; C1b 7 passed).
- That the lease-id restoration is in the equality path only, that
  Controller post-commit strictness is untouched, and that the
  renewal story (adoption updates checkpoint lease+head together)
  is the only renewal path — with no equivalent-lease loosening
  smuggled in.
- That the 768 decision is genuinely left OPEN (no bound, test
  bound, or limit was edited to make 817 fit 768) and that the
  983184128 total is the wrapped-head figure, not a redefinition.
- That all 16 new native asserts are treated as NOT RUN until the
  Windows lane executes them, and that the suites.json total 3626
  matches the mechanical recount (72+1, 56+1, 77+1 for the three
  clock suites).
