# ROUND23 Item 1 — Services candidate fixtures reuse an occupied home: FIX

Base: remote head `1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`. Work done only in
the local tree `~/workspace/az03/1e3f488/`; no older tree touched.
**No push** (per task). No production logic, guard, registry, or runner
changed. No Python file touched.

## Review-fix (comment/report correction only, no logic change)

Independent review returned FAIL on one Important and two Minor
citation findings; the code fix itself was judged sound and is
untouched. Corrected here, all citations re-verified by reading the
cited lines in this tree:

- **I-1 corrected:** §1 steps 4-5 and the comment at
  `ServiceRuntimeCases.mqh:110-115` now state the first failure as
  `ownership_reconciliation_required` at `Acquire`
  (`Ownership.mqh:156-159`, reached via the `&&` chain at
  `ServiceDeliveryCases.mqh:38`), with `journal_create`
  (`Journal.mqh:207`) as the second barrier only; both are cleared
  by the fresh home. The previous wording, which claimed `Configure`
  reached `Journal::Create` and failed there, is removed.
- **M-1 corrected:** §2.1 now cites the comment as lines 105-117,
  `producer.Configure(magic)` as line 121, and the config write as
  line 122 (heading and §6 ranges updated to 118-122 and 105-122).
- **M-2 checked, NOT applied as stated:** re-reading
  `Loop.mqh` in this tree shows line 1580 is
  `snapshot=m_snapshot; return true;` — the snapshot assignment
  and the `return true` share line 1580, and line 1581 is only the
  closing brace. Changing the citation to 1581 would therefore
  introduce a false citation, so §2.4 keeps 1580 and now states
  explicitly that both statements share that line. This discrepancy
  is flagged for the reviewer rather than silently "corrected".
- No logic line, assertion, magic, guard, production file, registry
  value, or Python file changed in this review-fix; the only code
  diff is inside the comment block at lines 110-115.

## 1. Root-cause trace (all paths read in full before editing)

The candidate block lives in `AZOperatingLoopCases()` in
`mt5/Tests/AZ03/ServiceRuntimeCases.mqh`. The positive case runs first
and provisions its home, publishes a candidate request, runs five Loop
Steps, and publishes `clock-candidate-result.bin`. The four negatives
then each call the same home helper. There is no cleanup of
`journal.bin` or `clock-candidate-result.bin` between cases, and the
retained native fixture keeps both files in that home.

Failure chain, step by step:

1. `ServiceRuntimeCases.mqh:105` (before fix) — `AZR20CandidateHome`
   always called `producer.Configure("9821", error)` (line 108).
   The positive case (line 531) and all four negatives (lines 579,
   595, 611, 627) therefore shared one home.
2. `ServiceDeliveryCases.mqh:14-40` — `CAZServiceProducer::Configure(magic)`
   fixes `root = "AZ03-T/" + AZ03_RUN_NONCE + "/"` and
   `binding = {server="delivery-fixture", login="1", symbol="NAS100",
   magic}`. The owner directory is derived from that binding.
3. `Ownership.mqh:11-66` — `AZStorageDirectory(root, binding, directory)`
   returns `directory = root + SHA256(server, login, symbol, magic) + "/"`.
   Within one suite run the nonce/root and the other binding fields are
   constant, so **magic is the only differentiator**: same magic
   `9821` means the same owner directory, i.e. the same home, for all
   five cases.
4. `ServiceDeliveryCases.mqh:38` — `Configure` chains
   `m_owner.Configure(root) -> m_owner.Acquire(binding) ->
   m_journal.Configure(root, binding, owner) -> m_journal.Create(state)`,
   joined by `&&`, so evaluation short-circuits at the FIRST failure:
   `Acquire` runs before `Journal::Configure`/`Create` are ever reached.
5. First barrier — ownership, not journal: on a re-provisioned home
   `owner.bin` exists with status ACTIVE (the helper producer's
   destructor only closes the handle, never releases —
   `Ownership.mqh:133-134`), so `Acquire` returns
   `ownership_reconciliation_required` (`Ownership.mqh:156-159`:
   `if(status!=0) { ... return AZFail(error,
   "ownership_reconciliation_required",...) }`). `Configure`
   therefore returns false and `AZR20CandidateHome` returns false
   before any journal call. Second barrier — journal:
   `Journal.mqh:205-212` — `CAZJournal::Create` refuses unless the
   journal is absent (guard at line 207: `if(m_name=="" ||
   FileIsExist(m_name,FILE_COMMON) || state.journal.sequence!=0)
   return AZFail(error,"journal_create",...)`). It would fail next
   with `journal_create` if ownership were reconciled, but it is NOT
   the failure that occurred and NOT the helper error code. A fresh
   magic clears both barriers (fresh owner directory: no `owner.bin`,
   no `journal.bin`).
6. Each negative gates everything downstream on home success, so the
   failure cascades and the refusal under test is never exercised:
   - Stale challenge: `r20c_pub = r20c_home_ok && AZPublishCandidateRequest(...)`
     is false, hence `r20c_conf` false, `r20c_s1` false, `r20c_tamper`
     false, and the combined assert
     `round20_candidate_stale_challenge_refused` (line 593) fails on
     its setup conjuncts — not on a wrong refusal.
   - Wrong marker, substituted digest, expired: identical cascade
     through `r20m_*` (line 609), `r20d_*` (line 625), `r20e_*`
     (line 638). For the expired case, `r20e_s1` is itself gated on
     `r20e_conf`, so it too was false before any Step ran.
7. This matches the ROUND22 evidence: the services suite reported
   exactly these four combined assertions failed
   (`round22-windows-results.json` / `round22-windows-diagnostics.json`),
   while the positive candidate assertions in the same block passed —
   the positive case is the one that occupies the home.

The defect is therefore purely in the fixture: the negatives were
written as "each on a fresh home" (comment above line 579) but the
helper gave them the positive case's home. No guard, production path,
or refusal logic is implicated.

## 2. Fix: distinct homes per case (preferred approach)

Distinct homes were chosen over deleting `journal.bin` /
`clock-candidate-result.bin` between cases, because the task notes that
cleanup of a retained journal is itself error-prone (the journal
session denies deletion while held, and a half-cleaned home would leave
stale proof artifacts), and because the fixture's own convention
already parameterizes the home by magic: `AZOperatingLoopProvision`
(`ServiceRuntimeCases.mqh:223`) takes a magic for exactly this
isolation purpose, and every other Loop provision in this file uses a
distinct magic (9814, 9815, 9816, 9817, 9818, 9819, 9836, plus 9810 and
9863 in the delivery cases).

### 2.1 Helper signature and body — `ServiceRuntimeCases.mqh:118-122`

Before (lines 105-109):

```mql5
bool AZR20CandidateHome(string &home,AZBinding &binding,AZClockMap &map,AZClockLeasePolicy &policy,AZClockChallenge &challenge,AZError &error)
{
   CAZServiceProducer producer;
   if(!producer.Configure("9821",error)) return false;
   if(!AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic=9821\nconfig_id=cfg-cand\nconfig_version=1\n")) return false;
```

After (lines 118-122, plus an explanatory comment at lines 105-117):

```mql5
bool AZR20CandidateHome(const string magic,string &home,AZBinding &binding,AZClockMap &map,AZClockLeasePolicy &policy,AZClockChallenge &challenge,AZError &error)
{
   CAZServiceProducer producer;
   if(!producer.Configure(magic,error)) return false;
   if(!AZServiceWrite(producer.home+"az03-services.config","server=delivery-fixture\nlogin=1\nsymbol=NAS100\nmagic="+magic+"\nconfig_id=cfg-cand\nconfig_version=1\n")) return false;
```

Line 121 is `producer.Configure(magic,error)` and line 122 is the
config write. Everything else in the helper is byte-identical: same clock-map write
at server 1767672000, same policy (`policy-cand`, `cfg-cand`/`1`,
unconfirmed, generation 1, offset 10800, 600/300/3000 limits), same
challenge (`ea-cand` / `nonce-cand`, owner generation 1, issued
uptime 1000). The config magic now always interpolates the same magic
as the binding, so `Loop.Configure`'s home/binding check
(`Services/Loop.mqh:694-712`, `AZStorageDirectory` recomputation must
equal the home) still passes for every case. The "magic="+magic
concatenation is the same pattern `AZOperatingLoopProvision` already
uses at line 225.

### 2.2 Call sites — `ServiceRuntimeCases.mqh`

| Case | Before | After |
| --- | --- | --- |
| Positive, `round20_candidate_home_provisioned` (line 544) | `AZR20CandidateHome(r20_home, ...)` | `AZR20CandidateHome("9821", r20_home, ...)` — unchanged home |
| Stale challenge (line 594) | `AZR20CandidateHome(r20c_home, ...)` | `AZR20CandidateHome("9841", r20c_home, ...)` |
| Wrong marker (line 610) | `AZR20CandidateHome(r20m_home, ...)` | `AZR20CandidateHome("9842", r20m_home, ...)` |
| Substituted digest (line 626) | `AZR20CandidateHome(r20d_home, ...)` | `AZR20CandidateHome("9843", r20d_home, ...)` |
| Expired (line 642) | `AZR20CandidateHome(r20e_home, ...)` | `AZR20CandidateHome("9844", r20e_home, ...)` |

Magic choice: 9841-9844 are unused as producer/Loop-provision magics
anywhere in the delivery-fixture namespace (occupied: 9810, 9814-9819,
9821, 9836, 9863). The only other `9841` substring in the tree is
inside SHA hex strings in `OrderBlockExpectedVectors.mqh`, not a magic.
9822-9826 were deliberately avoided although their migration bindings
differ (different server/symbol/root, so no true collision), to keep
the new magics unambiguously fresh. The negatives comment (lines
589-591) now names the magics explicitly. No other call site of
`AZR20CandidateHome` exists (verified by grep: definition + these five
calls only).

### 2.3 Why independent state is correct, and why semantics are preserved

- A fresh magic gives a fresh binding hash, hence a fresh owner
  directory: `journal.bin` is absent, so `Journal::Create`'s guard
  passes; the config, clock map, challenge, request, and (for the
  positive case only) result files are per-case. No shared file can
  make one case's setup depend on another case's outcome or order.
- Binding/configuration fields are consistent across cases: server,
  login, symbol, config id/version, policy id, map, and challenge
  fields are identical; only the magic (and therefore the directory)
  differs, which is precisely the isolation variable the fixture
  convention already uses. Each case's request, challenge, marker,
  and Loop are all built from that case's own binding, so no
  cross-case binding mismatch is introduced.
- No negative requirement, error expectation, or assert was changed:
  the four combined assertions, their expected codes, and every
  `!FileIsExist(home+"clock-candidate-result.bin")` no-result check
  are untouched. Nothing was reworded to hide failed setup — setup
  itself was fixed.

### 2.4 Per-negative setup trace after the fix (read, not run — see §5)

Common setup for each negative (fresh home): `producer.Configure`
succeeds (absent journal) → config written with matching magic →
clock map written, read back, digested → unconfirmed policy and
challenge published (`AZPublishClockChallenge` overwrites via the
committed-file FileMove path, `ServiceInputs.mqh:115-121`) →
`AZPublishCandidateRequest` succeeds (`ClockProvisioning.mqh:333+`,
committed write + byte read-back + artifact). `Loop.Configure`
(`Loop.mqh:694+`, source overload) verifies home/binding and
publishes that Loop instance's own process marker (`Loop.mqh:824-826`).

- **Stale challenge (`round20_candidate_stale_challenge_refused`,
  9841):** Step 1's config block acquires the request
  (`Loop.mqh:1358-1364` → `AcquireClockCandidateRequest`,
  `Loop.mqh:950-968`: binding, action `clock_lease_policy`, and
  expiry all pass) and the candidate Step stages the pair
  (`CandidateProducerStep`, `Loop.mqh:1175+`;
  `ConfigureCandidateProducer` → `VerifyCandidateLinkage`,
  `Loop.mqh:1019+`, passes while challenge/marker match). The test
  then republishes the challenge with nonce `nonce-tampered`.
  Step 2's `CandidateProducerStep` re-verifies linkage before any
  pair step and refuses with `operating_candidate_challenge`
  (`Loop.mqh:1045`); `ClearCandidateAcquisition` sets
  `CandidateFailed`, no result is published, and the fresh home
  contains no `clock-candidate-result.bin`. All assert conjuncts
  (`home_ok && pub && conf && s1 && tamper && LastError ==
  operating_candidate_challenge && CandidateFailed &&
  !CandidatePublished && !FileIsExist(result)`) are now satisfiable.
- **Wrong marker (`round20_candidate_wrong_marker_refused`, 9842):**
  identical through Step 1; the test then publishes a foreign marker
  (`svc-foreign`). Step 2 linkage refuses with
  `operating_runtime_marker` (`Loop.mqh:1048`), terminally, with the
  same no-result outcome.
- **Substituted digest (`round20_candidate_substituted_digest_refused`,
  9843):** identical through Step 1; the test republishes the
  request as `req-cand-sub`, which succeeds (committed-file overwrite
  + read-back in `AZPublishCandidateRequest`) and yields a new digest.
  Step 2 linkage re-reads the request file and refuses with
  `operating_candidate_digest` (`Loop.mqh:1024`), terminally, with
  the same no-result outcome.
- **Expired (`round20_candidate_expired_refused`, 9844):** the
  request carries `expires_uptime_msc = GetTickCount64()-1`.
  Step 1's config block attempts acquisition and the expiry check
  refuses with `operating_candidate_stale` (`Loop.mqh:960-961`);
  `CandidateRequestAcquired()` stays false and `LastError()` is set
  to that code. The rest of Step 1 does not overwrite it on success
  (first clock sample only sets `collecting`; `PublishIfChanged`,
  `Loop.mqh:668+`, touches `LastError` only on failure), and `Step`
  returns true at `Loop.mqh:1580` — the snapshot assignment and the
  `return true` share that line (`snapshot=m_snapshot; return true;`).
  So `home_ok && pub && conf && s1
  && !CandidateRequestAcquired && LastError ==
  operating_candidate_stale && !FileIsExist(result)` is now
  satisfiable. Note the pre-fix failure here was also purely setup:
  `s1` was gated on `conf`, which was gated on `pub`, which was
  gated on `home_ok` — all false because of the occupied journal.

Residual note for the Windows lane: the positive case keeps magic
9821, so its home is unchanged from ROUND22 (where its assertions
passed). If a future rerun ever reuses a run nonce with retained
Common files, the positive home would collide with itself across
runs exactly as before this change; that is runner-nonce behavior,
not something this item changes, and it did not occur in ROUND22.

## 3. Assert counts and registry disposition

- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`, comment-stripped
  `AZAssert(` count (block and line comments removed before
  counting; one comment-only mention at old line 381 excluded):
  **before 175, after 175 — unchanged.** No assert was added,
  removed, or renamed; the helper itself contains no asserts.
- `mt5/Tests/AZ03/suites.json` is **byte-identical and untouched**:
  git blob hash still `4db82da2c87bcf54e2e8472278fb2513f17a1281`,
  SHA-256 still
  `ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`,
  services count still 372, registry total still 3720. No count pin
  was moved, and no Python expectation was adjusted.
- No Python mirror changes: no native behavior mirrored by Python
  changed (fixture-only change), so no Python file was touched and
  no Ruff run was required for this item.

## 4. Python verification (Linux)

Scoped pytest, all in the tree:

```
python3 -m pytest tests/test_az03_native_service_s2.py \
  tests/test_az03_native_service_s3.py \
  tests/test_az03_native_round20_item1.py \
  tests/test_az03_native_round18_item2.py \
  tests/test_az03_native_round18_item3.py \
  tests/test_az03_native_controller_p4_diag.py -q
```

Result: **65 passed in 0.77 s, 0 failed.** This covers the service
S2/S3 count tests, the ROUND20 candidate-item test, the ROUND18
restart tests that read `ServiceRuntimeCases.mqh`, and the
registry-total (3720) test. No test expectation was changed to obtain
this result.

Side-effect check: `data/processed/nas100.sqlite` SHA-256 before and
after the run is unchanged
(`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`),
and no `-wal`/`-shm` sidecars exist, so no restore was needed.

## 5. Explicit limit: native NOT RUN on Linux

This Linux machine has no Windows, MT5, MetaEditor, PowerShell, Wine,
runner, or private state. **No native suite was run here, and nothing
in this report claims a native PASS.** The fix was verified by
reading the full setup path for each negative (§2.4) and by the
Python/source checks in §4. In particular, MQL compilation of the
edited file cannot be proven from Linux.

**Windows must rerun the services suite on the returned head and
confirm all four negatives pass** —
`round20_candidate_stale_challenge_refused`,
`round20_candidate_wrong_marker_refused`,
`round20_candidate_substituted_digest_refused`,
`round20_candidate_expired_refused` — together with the unchanged
positive candidate assertions, before this item is closed. If any
negative still fails on Windows, its combined assertion still does
not log individual conjuncts, so the Windows lane should report
which conjunct (home, publish, configure, Step 1, tamper/swap/
republish, final error/state) failed rather than re-asserting the
fixture theory.

## 6. Files changed

- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` only:
  helper definition/comment lines 105-122 (comment + signature + magic
  parameter + config interpolation; review-fix comment correction at
  lines 110-115), positive call site line 544,
  negative call sites lines 594, 610, 626, 642, negatives comment
  lines 587-591.
- `docs/handoffs/2026-10-28-az03-native/continuation/round23-item1-report.md`
  (this report).
- Deliberately unchanged: production code, guards, `suites.json`,
  the runner, all Python files, and all four negative assertions
  (names, expected codes, and no-result checks).
