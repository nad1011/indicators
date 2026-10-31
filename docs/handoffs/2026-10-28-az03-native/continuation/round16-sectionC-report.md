# ROUND16 Section C report — native ceremony / export / load (code only)

- Base: `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`, branch
  `feature/az03-native-mql5`, repo `nad1011/indicators`.
- Work tree only: `~/workspace/az03/2c8e290/` (no `.git` metadata; scope
  proof at push time must be a blob-SHA comparison, as in ROUND13/ROUND14).
- Status: **CODE ONLY. NOT release-ready. NOT native acceptance. NOT
  Windows/MT5 proof.** Every native assert added here is **NOT RUN** on
  this Linux machine (no MT5, MetaEditor, PowerShell, Wine, runner, or
  private state) and native **compilation is UNPROVEN** here. The only
  mechanical native sanity performed is brace/paren/bracket balance
  (comments and string literals stripped), which is **not** compilation.
- Hard rules kept: NO push; NO Live enablement; NO production EA attach;
  NO migration commit (Observe-only); NO real Telegram send (stays
  disabled); NO guard loosened (258 path bound, 600/300/3000 clock
  limits, 2000 ms agreement, `release_producer_unavailable` refusal,
  Tester-only EffectiveLive, 1 GiB/record/batch limits, USD 1000/order
  risk budget, TP 2.25R, structural SL, liquidity BE, regional locks,
  daily 3%, floor 90000, buffer 200). Trust pin stays EMPTY; the
  unsigned activation capability is never wired as-is.
- Return status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`
  (ROUND14 correction stands; this round does not inherit or restore
  ROUND13's code-complete status).

## 1. Files changed

### Native (MQL5) — implementation

| File | What changed |
|---|---|
| `mt5/Include/AZ03/OperatingClock.mqh` (2581 lines) | New `CAZClockRuntime.CurrentUptime()` accessor (test-uptime aware) and read-only `ValidateCandidate(frame, marker, quote, utc_msc, error)`: binding, `candidate` status, sequence 1, zero coverage rows/refs/digests, challenge echo, marker binding/service-instance match, monotonicity, produced ≥ pair, pair ≥ marker start, now ≥ produced, now−produced ≤ 3000, now−pair < 600000, proof-head hex64 + sequence ≥ 1, lease structure (frame-matching fields, lease-v1 source, offset 7200/10800, 600 s spans, positive observed, sequence ≥ 1), lease window, quote agreement (≤ 2000 ms, derived−quote ≤ 3000, positive bid/ask). Mutates NOTHING: no anchor, pair/produced, last-check, gap, or max-uptime field is written. A validated candidate still grants no readiness. |
| `mt5/Include/AZ03/Services/ClockProducer.mqh` (548 lines) | `RestoreView` hardened (Section B M1): refuses on a non-empty view (`ArraySize(m_view_rows)>0` → `operating_producer_restore`, fresh-view-only, mirroring the Python fresh rule) and validates every restored row with `AZClockRowValid` before digest re-derivation. New `RestoreViewFromCursor(cursor, head, error)`: takes the cursor's `VerifiedCoverage` output DIRECTLY (never re-serialized/rebuilt), requires `VerifiedHead` == supplied head, then calls `RestoreView`. This is the only production wiring path for restore. |
| `mt5/Include/AZ03/ClockProvisioning.mqh` (523 lines) | Section C ceremony block (before `#endif`): `AZPublishCandidateRequest` (wrapped request via `AZPublishCommittedFile` + raw artifact under `clock-proof/artifacts/<digest>`, created dirs), `AZReadCandidateRequestFile` (recomputed digest + retained artifact bytes must be byte-identical to the payload, else `operating_candidate_artifact`), `AZReadCandidateResultFile`, `AZValidateClockCandidate` (shape → request/result linkage → request digest → expiry BEFORE frame freshness → runtime `ValidateCandidate` → candidate lineage presence → cursor `Advance` loop to READY, guard 1,000,000 → `VerifiedHead` equality → `VerifiedCoverage` buildable; commits nothing), `AZVerifyPolicyAuthorityDescriptor` (binding, confirmed, config only when a loaded config identity is supplied, history only when `map_digest` non-empty, policy-digest match, sequence > 0 + hex64 record digest; owner generation deliberately NOT checked here — it is a journal property owned by the journal-tip check), `AZReadCommittedOperatingCheckpoint` (read-only streaming `journal.bin` reader: tag `0x415A30334A4E4C31`, sequence increment, generation monotonic, length bounds, 64-byte digest, payload SHA-256, `0x415A3033434F4D31` COMMITTED marker with `committed==sequence`; keeps ONLY the last record, decodes its trailer, takes no ownership, writes nothing, never searches backward), `AZPublishAuthorizedPolicy` (publishes `clock-policy.bin` FIRST, then the authority descriptor LAST, so a crash leaves either no new descriptor or the complete new pair, never a new policy file under an old descriptor), `AZRepairPolicyExportFromJournal` (journal-tip read + publish; NOT another Confirm, fabricates no record), `AZVerifyCommittedPolicyAuthority` (policy + authority file reads; absent file → `operating_policy_authority_absent`, other read failures → torn, distinguished via `local_input_absent`; codec decode; descriptor verification; journal-tip read; checkpoint-digest ≠ authority-digest → revoked; sequence/generation/record-digest ≠ tip → stale; checkpoint policy bytes ≠ file policy bytes → torn; checkpoint policy must be confirmed). Refusal order matches the Python mirror: absent → torn → foreign → stale → revoked. |
| `mt5/Include/AZ03/Controller.mqh` (1057 lines) | Added `#include "ClockProvisioning.mqh"`. Section B M2 in `TimerOperatingReplay`: the completion freshness recheck (marker byte-identity + `Now` on current bound quote) now runs for EVERY frame reaching completion, advancing and repeat alike; only trailer staging differs (advancing → stage + `m_replay_needs_commit=true`; repeat → stage nothing, commit nothing). `Timer` repeat (`else`) branch: no commit, no `MarkAccepted` (already accepted), but the marker-after check still runs and poisons on mismatch. New `ClockCandidateCheck(request, action, policy, error)`: absent candidate-request file → true (legacy Panel-direct path unchanged); present → request file + artifact read, action match, staged-policy digest == candidate-policy digest, result file read, store configure, marker read, quote-ready check, lineage array = operating lineages (if present) + candidate lineage descriptor (id from staged policy, history, policy, empty coverage with binding, proof head from result frame), then `AZValidateClockCandidate`. Wired at the start of the `clock_lease_policy` branch and, after the self-confirm check, in the `clock_recovery` branch (before `StageWithCheckpoint`). After the operating-commit adoption block in `Apply`, unconditional authorized-policy export publish using post-commit `m_journal.Sequence()`, `m_owner.Generation()`, `m_journal.Digest()`; on publish failure sets `m_poisoned=true` and returns false, mirroring the migration-publication pattern. New `PublishClockCandidateRequest(request, error)`: builds the candidate request from the runtime challenge (`m_clock_runtime.Challenge`), journal sequence/generation, `GetTickCount64()+60000` expiry, journal digest as staged-state digest, current config clock + staged policy for `clock_lease_policy` (or proposal history/policy for `clock_recovery`), request id `"candidate-<tick>-<nonce>"`, then `m_panel.PublishCandidateRequest`. |
| `mt5/Include/AZ03/Panel.mqh` (125 lines) | Added `#include "ClockProvisioning.mqh"` and `PublishCandidateRequest(request, digest, error)` delegating to `AZPublishCandidateRequest(m_directory,...)`. Panel `Stage` itself is unchanged (still in-memory only); publication is the separate explicit step. |
| `mt5/Include/AZ03/Services/Loop.mqh` (1120 lines) | Added `#include "../ClockProvisioning.mqh"`. New member `m_operating_policy_journal_verified` (constructor init `false`, accessor `OperatingPolicyJournalVerified()`). `ReloadOperatingPolicy`: after existing checks, now requires the authority descriptor file (absent → `operating_policy_authority_absent`; decode failure → torn) and verifies it via `AZVerifyPolicyAuthorityDescriptor` with the loaded config identity if loaded (else empty) and loaded map digest if loaded (else empty). Refuses BEFORE any acquisition. `ConfigureProducer` (acquisition gate): when `journal.bin` exists in the home, requires `AZVerifyCommittedPolicyAuthority` (full tip check) and sets the verified flag true; otherwise sets it false (see §3, limitation L4). |

### Native — tests (all NOT RUN, Windows-pending)

| File | Before → after (literal `AZAssert(` calls, comments stripped) |
|---|---|
| `mt5/Tests/AZ03/ClockProvisioningCases.mqh` (495 lines) | 72 → **75** (+3: `sectionC_policy_authority_descriptor_valid`, `..._torn_refused`, `..._foreign_refused`, reusing `AZProvPolicy`/`AZProvAuthority`/`AZProvBinding`/`AZProvMap`/`AZClockMapDigest`). Descriptor linkage only, NOT journal-tip linkage (standalone provisioning homes carry no journal). |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` (978 lines) | 62 → **70** (+8, see §2 task (1)/(6)). No asserts inside loops, so literal count = runtime count. |
| `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` (484 lines) | No assert count change. New `AZRuntimeWritePolicyAuthority(home, policy)` helper + a call to it in `AZOperatingLoopProvision` right after `AZRuntimeWriteClockPolicy`, so existing operating Loop tests provision a descriptor. The helper's comment states it proves descriptor linkage only, NOT journal-tip linkage (standalone service homes carry no `journal.bin`). **Bug fixed during this round (see §4).** |
| `mt5/Tests/AZ03/suites.json` | Registry = literal asserts + 1 runtime harness assert per suite. `clock_provisioning` 73 → **76**, `clock_integration` 63 → **71**, all other 20 suites unchanged (including `clock_producer` 85 and `controller` 334). **New suites total: 3639 → 3650** (22 suites, mechanical recount verified by script: comment-stripped `AZAssert(` counts + 1 per suite, summed over all 22 `case_count` values). |
| `mt5/Tests/AZ03/ControllerCases.mqh` | **Deliberately NOT touched.** The controller suite registry is 334 but `ControllerCases.mqh` contains only 185 literal `AZAssert(` calls, so the suite aggregates more than that file; adding asserts there would break registry reconciliation. Controller export wiring is instead covered negatively on the Windows run (the existing `clock_recovery_policy_authorized` Confirm will now fail if export publishing fails) plus Python descriptor tests. |

### Python

| File | What changed |
|---|---|
| `src/az03_native/clock_adoption.py` (805 lines) | `OperatingJournal`: added `commit_count` (journal sequence of latest commit), `record_digest` (digest of committed state+trailer pair), `owner_generation`. Record digest uses a new `_digest_any` helper (bytes → hex before canonical JSON) because full state contains a `bytes` migration blob that plain JSON digesting rejects (bug found and fixed during this round). `stage_candidate` now also stores `binding` from the policy. `confirm_policy` hardened (no safe defaults): account must be a dict with `positions` and `orders` keys present and empty, `resolved` present and exactly `True`, `binding` present and equal to staged binding — missing fields refuse with `operating_candidate_account_incomplete`, never default to flat/resolved/bound. Added: monotonic check (`confirm_uptime >= stage_uptime_msc`, else `operating_candidate_clock_jump`); non-future produced check (`produced <= confirm_uptime`); explicit lease required (dict, offset == policy offset, `observed_utc` positive int, binding if present must match); `consumed_digest` must be lowercase hex64; optional consumed-mapping recompute; optional runtime/quote/marker wiring (`runtime.now` called, quote+marker required when runtime given, refusal propagates, no commit); optional store replay. New helpers: `consumed_mapping_digest(view_rows)`, `check_consumed_mapping(consumed_regions, view_rows)` (native F-C5 rule: entered UTC inside a view row span, or equal to last row's `utc_until`), `validate_candidate_proof(candidate, store, lineages, proof_head)` (drives `ReplayCursor` to READY in bounded slices, refuses on forged head/error, requires ≥ 1 record under the candidate lineage and every such record's kind in `("quote", "http", "lease")` — step/coalesce under a candidate lineage refuses; missing store/lineages/proof_head refuses), `export_authorized_policy_with_descriptor(journal)` (policy + descriptor naming `authorization_sequence=commit_count`, `authorization_owner_generation`, `authorization_record_digest`, `policy_digest`), `verify_authorized_policy(journal, authority, policy)` (refusal order absent → torn → foreign → stale → revoked; absent = no trailer/descriptor; torn = authority digest ≠ supplied policy bytes or trailer checksum fails; foreign = binding mismatch; stale = sequence/record-digest/generation ≠ current journal tip; revoked = authority self-consistent with the file policy but the trailer authorizes a different policy), `repair_export_from_authority(journal, authority, policy)` (verify-only re-export, NOT another Confirm, fabricates no record). `BoundedAdoption.timer_step`: phase-0 marker consistency strengthened (attempt-start marker must also name the frame's service instance; binding checked only when the frame carries one — frames from `producer._frame_dict()` carry no `binding` key, and an unguarded check broke existing adoption tests before this fix). Repeat rule per §3 decision D1. |
| `src/az03_native/service_contracts.py` (3476 lines) | Section A review M1 fix (mechanical, as assigned): after the equality/append branches in `service_clock_operating`, an unconditional check now refuses empty coverage carrying proof references (`operating_service_coverage`), mirroring native `OperatingClock.mqh:2417-2419`. The pre-existing broker-driver operating test (empty coverage, no refs) is unaffected. |
| `tests/test_az03_native_sectionC.py` (589 lines, NEW) | 28 test functions (see §2 task (7)). |
| `tests/test_az03_native_clock_adoption.py` (1032 lines) | Updated, not rewritten: all 7 `confirm_policy` call sites now pass a complete account via a new `_account(orders=None)` helper (`positions=[]`, `orders`, `resolved=True`, `binding=dict(BINDING)`), because the old fixtures relied on the unsafe `resolved` default. Refusal tests (stale, replaced challenge, pending order) still test their intended refusal. |

## 2. Tasks (1)–(7) with evidence

### (1) Panel candidate-request publication + native candidate validation (real producer, file store, replay cursor)

- **Native (NOT RUN):** Panel `PublishCandidateRequest` → `AZPublishCandidateRequest`
  (wrapped request + raw artifact). `Controller.ClockCandidateCheck` gates
  both the `clock_lease_policy` branch and the `clock_recovery` branch
  (after self-confirm): absent request file → legacy path unchanged;
  present-but-invalid candidate is never silently skipped.
  `AZValidateClockCandidate` validates against the real file store and
  replay cursor, never caller summaries.
- **Native asserts (NOT RUN):** `sectionC_candidate_publish_read_digest`
  (publish via `AZPublishCandidateRequest`, read back, request id + digest
  match); `sectionC_candidate_artifact_torn_refused` (artifact bytes
  rewritten → read refuses, then re-published for later asserts);
  `sectionC_candidate_validate_pass` (full `AZValidateClockCandidate` on
  the pair-only candidate, `scutc == observed_utc*1000 + 1000`);
  `sectionC_candidate_tampered_challenge_refused` (frame challenge nonce
  changed → `operating_candidate_challenge`);
  `sectionC_candidate_stale_expiry_refused` (runtime uptime advanced past
  `expires_uptime_msc` → `operating_candidate_stale`; expiry is checked
  BEFORE frame freshness);
  `sectionC_candidate_coverage_refused` (stepped frame relabelled
  candidate → `operating_candidate_coverage`).
  The candidate stream is a REAL pair-only producer run: `Configure` +
  two `PairStep` calls, NO polls, so coverage is genuinely zero rows and
  the head is genuinely published; the policy is an UNCONFIRMED copy
  (producer `Configure` accepts unconfirmed policy — verified in-tree),
  so the candidate lineage id matches the producer's records. Runtime
  uptime is `pair_uptime + 1000`, marker `service_instance="svc-ci"` with
  `started_uptime_msc = pair_uptime − 1000`, quote
  `server_epoch = lease.observed_server`, bid 999 / ask 1000 (derived vs
  quote UTC differ by exactly 1000 ms, inside the 2000 ms agreement).
- **Python (RUN, passing):** candidate proof replay on a genuine
  pair-only producer stream; forged-head refusal; step-under-lineage
  refusal (via `_advance_producer`, not just queued quotes — an earlier
  version only queued quotes and produced no step records, and was
  corrected); missing-store refusal. See §5 counts.
- **Limitation (honest, not overclaimed):** the native cursor API
  exposes no record enumeration, so the step/coalesce-under-candidate-
  lineage kind gate is enforced in the Python mirror and at producer
  write time, not re-checked record-by-record natively. The native
  cursor verifies lineage membership and head. This is OPEN (service
  owner / Windows lane) — see §3 L7.

### (2) Initial AND recovery Confirm independently rechecking

- **Native (NOT RUN):** `ClockCandidateCheck` runs in BOTH branches
  (initial `clock_lease_policy` and recovery `clock_recovery`), and the
  operating-commit adoption block in `Apply` publishes the authorized
  export only after commit. `ValidateCandidate` rechecks binding,
  challenge, expiry, lease, quote, and marker from live evidence, not
  from the candidate's own claims; coverage must be empty and the
  cursor replay must reach READY with `VerifiedHead` equal to the
  frame's proof head.
- **Python (RUN, passing):** `confirm_policy` rechecks current binding,
  complete flat account (positions AND orders), `resolved` exactly
  `True`, unique offset via the explicit lease, candidate expiry via
  runtime/quote wiring, challenge (existing refusal tests retained),
  consumed-mapping content (recompute), and ACTUAL proof records
  (store replay via `validate_candidate_proof`). Caller summary
  digests are never accepted as proof: `consumed_digest` is recomputed
  from view rows when supplied, and a tampered digest refuses.
- Evidence: focused Python run §5 (237 passed, 1 pre-existing skip).

### (3) Commit policy/trailer ONCE, then export committed authority; repair without another Confirm

- **Native (NOT RUN):** `AZPublishAuthorizedPolicy` publishes
  `clock-policy.bin` FIRST, then the authority descriptor LAST (crash
  leaves either no new descriptor or the complete new pair, never a
  new policy file under an old descriptor). `AZRepairPolicyExportFrom
  Journal` re-reads the journal tip and re-publishes; it is NOT
  another Confirm and fabricates no record. Controller `Apply`
  publishes the export unconditionally after the operating commit and
  poisons + returns false on publish failure.
- **Python (RUN, passing):** export descriptor roundtrip + restart-
  repair test: export after a commit, delete the exported files,
  restart from journal state, repair from the journal tip, and verify
  the repaired export matches. This is the GENUINE journal-authorized
  recovery test for task (7) (see below). Crashes before commit
  (no trailer → absent refuses) and after commit/export (tip still
  authorizes repair) are covered by the absent/stale/revoked matrix.
- **Not claimed:** no native crash-recovery run exists; the native
  journal-tip path runs on the Windows lane with a real journal.

### (4) Service policy loading verifying committed authority + exact links

- **Native (NOT RUN):** `Loop.ReloadOperatingPolicy` requires the
  authority descriptor file and verifies it before any acquisition;
  an operator file with `confirmed=true` alone is INSUFFICIENT
  (descriptor absence → `operating_policy_authority_absent`, decode
  failure → torn, binding/config/history/policy-digest mismatch →
  refusal). `Loop.ConfigureProducer` additionally requires full
  journal-tip verification (`AZVerifyCommittedPolicyAuthority`) WHEN
  `journal.bin` exists in the home.
- **Python (RUN, passing):** full matrix — absent, roundtrip +
  restart-repair, torn, foreign, stale (ordinary later commit advances
  the tip), revoked (later Confirm supersedes the policy). Refusal
  order absent → torn → foreign → stale → revoked, matching native.
- **Native asserts (NOT RUN):** descriptor valid / torn / foreign in
  `ClockProvisioningCases.mqh` (descriptor linkage only; journal-tip
  linkage is Python-mirror + Windows-lane, as standalone homes carry
  no journal).

### (5) Python Confirm requirements + native/Python refusal alignment

- Complete bound account state: missing `positions`, missing `orders`,
  missing `resolved`, `resolved=False`, missing `binding`, foreign
  binding all refuse with `operating_candidate_account_incomplete`
  (never default to safe). Explicit lease required (dict, offset ==
  policy offset, positive-int `observed_utc`, binding if present must
  match). Non-future monotonic time: non-monotonic confirm →
  `operating_candidate_clock_jump`; future produced refuses.
  Runtime/source quote: refusing runtime blocks with no commit;
  runtime-without-quote refuses. Real store replay: see task (1).
  Consumed-mapping partitions recomputed (pass; tampered digest
  refuses; uncovered region refuses).
- Native/Python refusal semantics aligned on: candidate status,
  coverage, challenge, expiry-before-freshness, lease structure,
  quote agreement, descriptor absent/torn/foreign/stale/revoked,
  empty-coverage-with-proof-refs (Section A M1, both languages).
  Documented residual divergence (M6, see §3 L6): the Python mirror
  receives both markers from its caller, so it proves marker
  consistency, not the fresh-disk-read freshness the native Timer
  gets from `AZReadClockProcessMarker`; a caller fabricating two
  equal markers is outside what the mirror can prove.

### (6) Carryovers owned by Section C

- **Section B M1 — DONE (both languages).** Native:
  `RestoreViewFromCursor` passes cursor `VerifiedCoverage` output
  DIRECTLY into `RestoreView` (never re-serialized/rebuilt), with
  `VerifiedHead` == supplied head required; `RestoreView` hardened
  (fresh-view-only + `AZClockRowValid` per row). Python:
  cursor READY coverage passed directly into `restore_from_coverage`
  on a fresh producer after a bounded `begin_step` writer-head
  restore; second restore onto the now-non-empty view refuses.
  Native asserts (NOT RUN): `sectionC_restore_from_cursor` (gap
  stream — intact, no batch/artifact deletion touched it — replayed
  to READY via `AZCIReplay`, fresh producer with writer `Begin` to
  the same head restores via `RestoreViewFromCursor`, coverage
  digest compared) and `sectionC_restore_from_cursor_nonempty_refused`.
- **Section B M2 — DONE, with a justified decision (both languages).**
  Decision D1: a repeat frame = same coverage digest AND same lease
  id AND same head AND same accepted service sequence → ready,
  completion marker + `Now` recheck still runs, but NO trailer
  staging, NO journal commit, checkpoint unchanged. A same-coverage
  frame at the SAME sequence with a different lease/head blocks with
  `operating_service_lease`. A same-coverage frame with an ADVANCING
  sequence is a fresh frame: it commits (updating lease/head/service
  cursor without mutating coverage), per the plan's equality case.
  This was corrected mid-round after the existing test
  `test_new_fresh_frame_same_coverage` failed under an earlier
  over-broad "any same-coverage = no commit" rule. Native: the
  completion freshness recheck now runs for EVERY frame reaching
  completion; only trailer staging differs. Python: repeat-frame
  no-commit test, repeat changed-lease blocked test, and
  marker_before instance mismatch blocked test all pass.
- **Section B M6 — ALIGNED except the documented mirror limitation
  (L6 above).** Caller-supplied `marker_before` check and the
  always-commit vs sequence-advance gate are aligned by decision D1
  (repeat = no commit in both languages; advancing = commit in both).
  The remaining divergence is explicitly returned OPEN with
  justification (mirror cannot prove fresh disk reads) — not silently
  papered over.
- **Section A M1 — DONE (mechanical).** Python mirror now refuses
  empty coverage carrying proof references in the equality branch,
  mirroring native. Pre-existing broker-driver operating test
  unaffected.

### (7) Tests for real request/store/Confirm/export/load paths, crashes, replayed/forged candidates

- **Real paths (Python, RUN):** 28 tests in
  `tests/test_az03_native_sectionC.py`: Confirm no-safe-defaults (6),
  non-monotonic confirm, future produced, missing lease, lease offset
  mismatch, runtime/quote wiring (3), consumed-mapping recompute (3),
  candidate proof replay (genuine pair-only stream, forged head,
  step-under-lineage, missing store), export descriptor matrix
  (absent / roundtrip+restart-repair / torn / foreign / stale /
  revoked), synthetic-successor test, repeat-frame no-commit, repeat
  changed-lease blocked, marker_before instance mismatch blocked,
  Section A M1 refusal, cursor-output-into-restore (2).
- **Genuine journal-authorized recovery test:** the
  `repair_export_from_authority` restart test — export deleted,
  journal state retained, repair re-authorized by the journal tip.
  This is the genuine test; it passes.
- **Synthetic fixture labelled for exactly what it is:** the
  caller-retained successor fixture test is labelled in-test as NOT
  genuine journal-authorized recovery (a caller-retained dict with no
  journal refuses) and must NEVER be presented as one.
- **Native tests (NOT RUN):** 11 new asserts (3 provisioning
  descriptor + 8 integration candidate/restore). Crash before/after
  commit/export on the native side is covered only by the journal
  lifecycle asserts already in the integration suite plus the new
  export-publish ordering (policy first, descriptor last); no native
  crash run exists — Windows lane.
- **Reproduction note:** before this round, candidate validation used
  hand-built dicts and no native candidate channel existed; the
  reproduction for the gap was the absence itself (no
  `AZValidateClockCandidate`, no `PublishCandidateRequest`, no
  descriptor/journal-tip gate in `Loop`, unsafe `resolved` default in
  Python `confirm_policy`). Each is now addressed in code as above;
  native proof awaits the Windows run.

## 3. Design decisions and limitations (carried in code, not hidden)

- **D1 — repeat-frame rule:** see §2 task (6), M2.
- **D2 — candidate lineage naming deviation (documented in code).**
  The repair plan's `candidate-<request_digest>` lineage id requires
  a producer candidate mode that does not exist yet (service-side
  OPEN, L5). Native candidate validation therefore binds records to
  the lineage id of the UNCONFIRMED staged policy
  (`lineage-<generation>-<policy_digest>`), which no confirmed
  active policy can alias because confirmed bytes digest differently.
  Python `validate_candidate_proof` takes the caller-supplied actual
  lineage id and enforces the kind gate on real store bytes; its
  test states explicitly that the Python producer has no candidate
  mode.
- **D3 — Controller Apply candidate gating:** if no
  `clock-candidate-request.bin` exists in the owner directory, the
  pre-existing Panel-direct path runs unchanged. If one exists, it
  MUST validate — a present-but-invalid candidate is never silently
  skipped.
- **L4 — Loop journal gate (deliberate, documented limitation).**
  `ReloadOperatingPolicy` always requires the authority descriptor.
  `ConfigureProducer` additionally requires full journal-tip
  verification WHEN `journal.bin` exists in the home; when no journal
  exists (standalone service test homes), acquisition proceeds on
  descriptor verification with
  `m_operating_policy_journal_verified=false`. Rationale recorded in
  code: the production service home IS the EA owner directory
  (AZ03Network uses the same `AZStorageDirectory("AZ03-Native/",
  binding)` root), so production acquisition always journal-verifies.
  Tightening journal-absent homes to refuse is returned OPEN with
  the Windows lane until that deployment home equality is confirmed
  on the real service host.
- **L6 — Python mirror marker limitation (M6 residual):** see §2
  task (5). Returned OPEN with justification, not closed by fiat.
- **Mid-Timer race:** the marker-after check runs and poisons on
  mismatch, but the race itself (swap between the final marker read
  and the `m_service` assignment, one assignment wide, no
  deterministic harness trigger) remains code-reviewed only — Windows
  lane (L8).

## 4. Bug found and fixed during this round (not in the plan)

- `AZRuntimeWritePolicyAuthority` (`ServiceRuntimeCases.mqh`) set the
  record digest via `AZOperatingRuntimeHex("test-authority-record")`.
  But `AZOperatingRuntimeHex` repeats its argument 64 times, so it
  returns a valid 64-hex string ONLY for a single hex-character
  argument; with the 19-character argument it produced a 1216-
  character non-hex string, which
  `AZProvisioningPolicyAuthorityValid` (hex64 requirement) would
  refuse at encode time, so `AZOperatingLoopProvision` would return
  false and break operating Loop tests on the Windows run.
  **Fix applied:** argument changed to a single hex character
  (`AZOperatingRuntimeHex("e")`); the helper comment notes the
  fixture record digest is a format placeholder, not a journal claim.
  This fix is itself NOT RUN (same Windows-pending caveat as all
  native asserts) and must be confirmed on the Windows run.

## 5. Verification (exact counts)

- **Focused Python set** (from tree root, `PYTHONPATH=src:tests`):
  `tests/test_az03_native_sectionC.py`,
  `test_az03_native_clock_adoption.py`,
  `test_az03_native_sectionB.py`,
  `test_az03_native_clock_producer.py`,
  `test_az03_native_clock_producer_extra.py`,
  `test_az03_native_coalesce_digest_p2.py`,
  `test_az03_native_controller_recovery_p2p4.py`,
  `test_az03_native_operating_certification.py`,
  `test_az03_native_path_bound_p1p3.py`,
  `test_az03_native_controller.py`,
  `test_az03_native_sectionA.py`,
  `test_az03_native_broker_driver.py`:
  **237 passed, 1 skipped (pre-existing), 0 failed, 0 errors.**
  Earlier partial runs: 68 passed, then 65 passed + 3 failures, all
  fixed (repeat rule, step-test setup, lease fixture fields).
- **Scoped Ruff** on `src/az03_native/clock_adoption.py`,
  `src/az03_native/service_contracts.py`,
  `tests/test_az03_native_sectionC.py`,
  `tests/test_az03_native_clock_adoption.py`:
  **all checks passed** (fixes during the round: one I001 import-sort
  fix, E501 line-length fixes via the `_account()` helper, three F401
  unused-import removals).
- **Full pytest is NOT claimed** (full suite remains environmentally
  blocked on this partial tree, as recorded in ROUND14/ROUND16
  baselines).
- **Native brace/paren/bracket balance** (comments + string literals
  stripped) on all 9 touched `.mqh` files: **0 imbalance on every
  file**. This is NOT compilation and NOT a pass claim.
- **Secret/binary scan** over all changed files and this report: no
  credential values, private bindings, journal/ledger contents,
  account data, keys, or binaries. Only pre-existing fixture
  references (a redacted placeholder in an unrelated rotation test,
  `journal.bin` path strings in code) and synthetic fixture values.
  No private data is included in this report.
- **Native asserts: 0 run, 0 passed, 0 failed here.** All 11 new
  native asserts + all reworked Timer/restart blocks are
  WINDOWS-PENDING.

## 6. OPEN items (with owners — carried, never closed silently)

- **L1 — All new native asserts + reworked Timer/restart blocks:**
  Windows lane (MT5 compile + run; WINDOWS-PENDING, not passes).
  Includes confirming the native call-count bounds, the marker-block
  timing inside the 3000 ms window, and that no consumer ignores
  `End()`-style checks (carried Section A M2/M5 notes).
- **L2 — Wrapped-head 768 decision:** design owner / Windows lane
  (817 > 768, no limit changed).
- **L3 — Services fixture migration:** services owner (258 bound never
  loosened).
- **L4 — Loop journal-absent tightening:** Windows lane (refuse
  acquisition when no `journal.bin` exists, once deployment home
  equality is confirmed on the real service host).
- **L5 — Native service-side candidate acquisition mode (producer
  candidate mode for literal `candidate-<request_digest>` lineage
  naming):** service owner; validation currently binds to the
  unconfirmed-policy lineage id (decision D2).
- **L6 — Python mirror fresh-disk-read limitation (M6 residual):**
  mirror proves marker consistency, not fresh disk reads; native
  Timer provides the fresh read. Documented, not hidden.
- **L7 — Native per-record kind gate for candidate lineage
  (step/coalesce under candidate lineage re-checked record-by-record
  natively):** open; currently enforced in the Python mirror and via
  cursor lineage/head verification natively.
- **L8 — Marker-after mid-Timer race deterministic trigger:**
  Windows lane (code-reviewed only).
- **L9 — 6 controller phase failures + ~299 s latency gap:**
  Windows lane (diagnostics owed).
- **L10 — Registry I-4:** Windows lane must correct `suites.json`
  to OBSERVED runtime counts before claiming any clock suite passes
  (the registry in this tree is literal + harness, not observed).
- **L11 — Retained legacy Python sidecars (absent-optional):**
  holder of retained sidecars / Windows lane.
- **L12 — Section B review carryovers:** M3 (native failed-commit
  poisons vs Python clean retry — documented behaviour difference,
  no code change required), M4 (`BeginScratch` does not clear
  accepted cursor state), M5 (Advance empty-head comment wording),
  I1 (service startup still full-replays via `Begin`; bounded
  startup is API-only until a production caller drives `BeginStep`
  per Step), I2/I3 — as recorded in the Section B review.
- **Everything else from ROUND14/ROUND16 as previously recorded:**
  real Observe ≥ 2 days + rollover + accepted setup on the FINAL
  build, trust ceremony C1–C8, final freeze/review/certificate, user
  Live decision, Telegram only with separate permission, push only
  with separate go-ahead.

## 7. What Section C does NOT claim

- Not release-ready. Not native acceptance. Not Windows/MT5 proof.
- No native case is marked passed. No code review or Python mirror
  test is presented as Windows/MT5 proof or release certification.
- Live stays disabled; production stays Observe-only; migration is
  not committed; no real Telegram send; no push made by this round.
